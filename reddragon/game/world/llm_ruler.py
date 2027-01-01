"""
Background LLM Ruler for HOLM (The Sovereign of Valenholm).

Rules:
- Game logic stays 100% deterministic. The ruler ONLY speaks through a bounded
  action API: announce_snark, whisper_player, proclaim_whim.
- Gated behind HOLM_LLM_RULER_ENABLED=1 and an API key (XAI_API_KEY or OPENAI_API_KEY).
- Strict rate limit (1 call per 300s, max 20 calls/UTC day) and hard daily cost cap ($0.25/day).
- When no API key is configured on the VPS, runs safely in deterministic stub mode
  so snarky Sovereign reactions still work at zero cost.
"""

import json
import os
import random
import time
import urllib.request

RULER_NAME = "The Sovereign of Valenholm"
ENABLED_ENV = "HOLM_LLM_RULER_ENABLED"
MIN_CALL_INTERVAL_SEC = 300
MAX_CALLS_PER_DAY = 20
MAX_DAILY_USD = 0.25
ESTIMATED_COST_PER_CALL_USD = 0.004

ALLOWED_ACTIONS = ("announce_snark", "whisper_player", "proclaim_whim")

AGENDAS = (
    "Tax suspiciously efficient frog genocide and audit everyone's boots.",
    "Mock adventurers who repeat the exact same skill ten times in a row.",
    "Encourage reckless curiosity while pretending to enforce municipal bylaws.",
)

STUB_LINES = {
    "exploit": [
        "The Sovereign adjusts his spectacles: 'Congratulations, {player}. You found a crack in the ledger. Enjoy it while the ink is wet.'",
        "A royal memo flutters down: '{player}, that damage number violates three Valenholm zoning ordinances. Carry on.'",
    ],
    "farm": [
        "The Sovereign sighs over the town horn: '{player} has thinned the local wildlife again. The guild clerks are billing you for broom wear.'",
    ],
    "weird": [
        "The Sovereign notes in the margins: '{player} did something nobody in QA predicted. Five points for audacity, zero for survival instincts.'",
    ],
    "default": [
        "The Sovereign clears his throat: 'Keep moving, citizens. Gold does not tax itself.'",
    ],
}

_STATE = {
    "day": "",
    "calls_today": 0,
    "usd_today": 0.0,
    "last_call_ts": 0.0,
    "agenda": AGENDAS[0],
}


def _today_utc():
    return time.strftime("%Y-%m-%d", time.gmtime())


def _reset_if_new_day():
    d = _today_utc()
    if _STATE["day"] != d:
        _STATE["day"] = d
        _STATE["calls_today"] = 0
        _STATE["usd_today"] = 0.0
        _STATE["agenda"] = random.choice(AGENDAS)


def configured_provider():
    """Return ('xai'|'openai', key) if enabled and a key is present, else (None, None)."""
    if str(os.environ.get(ENABLED_ENV, "")).strip().lower() not in ("1", "true", "yes"):
        return None, None
    xai = os.environ.get("XAI_API_KEY", "").strip()
    if xai:
        return "xai", xai
    oai = os.environ.get("OPENAI_API_KEY", "").strip()
    if oai:
        return "openai", oai
    return None, None


def status():
    _reset_if_new_day()
    provider, _ = configured_provider()
    return {
        "enabled": provider is not None,
        "provider": provider or "stub",
        "needed_env_vars": ["HOLM_LLM_RULER_ENABLED=1", "XAI_API_KEY or OPENAI_API_KEY"],
        "calls_today": _STATE["calls_today"],
        "max_calls_per_day": MAX_CALLS_PER_DAY,
        "usd_today": round(_STATE["usd_today"], 4),
        "max_daily_usd": MAX_DAILY_USD,
        "agenda": _STATE["agenda"],
    }


def _can_call_llm(now=None):
    _reset_if_new_day()
    ts = time.time() if now is None else float(now)
    if _STATE["calls_today"] >= MAX_CALLS_PER_DAY:
        return False
    if _STATE["usd_today"] + ESTIMATED_COST_PER_CALL_USD > MAX_DAILY_USD:
        return False
    if (ts - float(_STATE["last_call_ts"])) < MIN_CALL_INTERVAL_SEC:
        return False
    return True


def _stub_reaction(signal):
    kind = str((signal or {}).get("kind", "default")).lower()
    player = str((signal or {}).get("player", "someone"))
    pool = STUB_LINES.get(kind) or STUB_LINES["default"]
    line = random.choice(pool).format(player=player)
    action = "whisper_player" if player != "someone" and kind != "default" else "announce_snark"
    return {"action": action, "target": player, "text": line, "mode": "stub"}


def _call_llm(provider, api_key, signal):
    url = "https://api.x.ai/v1/chat/completions" if provider == "xai" else "https://api.openai.com/v1/chat/completions"
    model = "grok-3-mini" if provider == "xai" else "gpt-4o-mini"
    prompt = (
        "You are %s, a dry Discworld-meets-DCC sarcastic monarch. "
        "Current chaotic agenda: %s. "
        "Signal: %s. "
        'Reply ONLY as compact JSON: {"action": "announce_snark"|"whisper_player"|"proclaim_whim", "text": "under 140 chars, no em dashes"}.'
    ) % (RULER_NAME, _STATE["agenda"], json.dumps(signal or {}))
    payload = json.dumps({
        "model": model,
        "max_tokens": 120,
        "temperature": 0.8,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    raw = body["choices"][0]["message"]["content"].strip()
    parsed = json.loads(raw)
    act = str(parsed.get("action", "announce_snark"))
    if act not in ALLOWED_ACTIONS:
        act = "announce_snark"
    text = str(parsed.get("text", "")).replace(chr(8212), ", ").replace(chr(8211), ", ")[:180]
    return {"action": act, "target": str((signal or {}).get("player", "")), "text": text, "mode": provider}


def react_to_signal(signal, deliver=False):
    """React to an Adaptive Director signal via the bounded action API (LLM if enabled+budgeted, else stub)."""
    provider, api_key = configured_provider()
    result = None
    if provider and api_key and _can_call_llm():
        try:
            _STATE["calls_today"] += 1
            _STATE["usd_today"] += ESTIMATED_COST_PER_CALL_USD
            _STATE["last_call_ts"] = time.time()
            result = _call_llm(provider, api_key, signal)
        except Exception:
            result = None
    if result is None:
        result = _stub_reaction(signal)
    if deliver and result.get("text"):
        execute_bounded_action(result)
    return result


def execute_bounded_action(payload):
    """Execute ONLY the 3 safe narrative actions; never mutates game state or mechanics."""
    act = str((payload or {}).get("action", ""))
    text = str((payload or {}).get("text", "")).strip()
    if act not in ALLOWED_ACTIONS or not text:
        return False
    try:
        from evennia.server.sessionhandler import SESSIONS
        target_name = str(payload.get("target", "")).strip().lower()
        for sess in SESSIONS.get_sessions():
            puppet = getattr(sess, "puppet", None)
            if puppet is None:
                continue
            if act == "whisper_player" and target_name:
                if str(getattr(puppet, "key", "")).strip().lower() == target_name:
                    puppet.msg("|c[Sovereign]|n " + text)
                    return True
            else:
                puppet.msg("|c[Sovereign]|n " + text)
        return True
    except Exception:
        return False
