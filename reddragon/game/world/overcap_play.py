"""
Over-100% mastery in play: trainer deeds and Task Point cap raises (31 Dec 2026).

Sebastian's design: after maxing guild trees, players keep progressing by
raising a skill's maximum above 100% in +5% steps, unlocked by quests (deeds)
or Task Points, then dumping huge amounts of XP into the skill. Each +5%
above 100% gives an accelerating power boost, and the whole thing is a very
long grind.

This module wires the existing pieces into play:
  - world.guild_trees_200: skill_caps, overcap_tp_cost, raise_skill_cap_with_tp,
    grant_quest_skill_cap, overcap_train_xp_cost, mastery_overcap_multiplier.
  - world.guild_mastery.record_skill_deed: the deed ledger for rare skills.
  - world.quest_tp: the Task Point balance the tp command reads (tp_record).

Flow for one skill:
  1. The skill must be trained to its normal ceiling (racial cap, usually 95%
     or 100%).
  2. Unlock the next +5% ceiling step, either by finishing a trainer deed
     (talk trainer deed <skill>, then make the required kills) or by paying
     Task Points (overcap buy <skill>). Steps go 100, 105, 110, 115 and up.
     A ceiling below 100 is first lifted to 100.
  3. Train the skill into the unlocked room with train <skill>. Each +5%
     above 100% costs hundreds of millions of XP, rising 1.6x per step.
"""

import random

from world import guild_trees_200 as G2

STEP = 5
TRAINER_TAG = "holm_mastery_trainer"
TRAINER_KEY = "Mastery Trainer Vael"
TRAINER_ROOM = "Adventurer Guild Entrance"

# Deed trial kills per step index (0 = the step that lifts the ceiling to 100).
DEED_KILLS_BASE = 250
DEED_KILLS_GROWTH = 1.5

# Anchor Boss tier loot marks a boss kill (world.content.loot_economy).
ANCHOR_MIN_LEVEL = 60


def _norm(name):
    return " ".join(str(name or "").lower().replace("_", " ").split())


def raw_mastery(char, key):
    """Stored mastery, not clamped at 100 (prestige.mastery clamps there)."""
    try:
        return int((char.db.mastery or {}).get(key, 0) or 0)
    except Exception:
        return 0


def normal_ceiling(char, key):
    from world import prestige as P

    try:
        return int(P.racial_mastery_cap(char, key))
    except Exception:
        return 95


def skill_cap(char, key):
    """Current trainable ceiling for this skill, including unlocked overcap steps."""
    base = normal_ceiling(char, key)
    caps = getattr(char.db, "skill_caps", None) or {}
    try:
        stored = int(caps.get(_norm(key), 0) or 0)
    except Exception:
        stored = 0
    return max(base, stored)


def next_step(char, key):
    """Ceiling after the next unlock. Below 100 the first unlock lifts it to 100."""
    cur = skill_cap(char, key)
    if cur < 100:
        return 100
    return cur + STEP


def _step_index(target):
    return max(0, (int(target) - 100) // STEP)


def tp_cost(target):
    return int(G2.overcap_tp_cost(max(105, int(target))))


def deed_kills_needed(target):
    return int(round(DEED_KILLS_BASE * (DEED_KILLS_GROWTH ** _step_index(target))))


def deed_needs_anchor(target):
    """From 110% upward a deed also needs an Anchor Boss slain during the trial."""
    return int(target) >= 110


def wish_cap_bonus(char, is_spell=False):
    """Return total global cap bonus (+5% lesser, +10% greater, max +15%) from Task Point wishes."""
    if char is None or not hasattr(char, "db"):
        return 0
    raw = getattr(char.db, "tp_record", None)
    wishes = set()
    if isinstance(raw, str) and raw:
        try:
            import json
            data = json.loads(raw)
            wishes = set(data.get("wishes", []) or [])
        except Exception:
            pass
    elif isinstance(raw, dict):
        wishes = set(raw.get("wishes", []) or [])
    bonus = 0
    if is_spell:
        if "lesser_spell_max" in wishes:
            bonus += 5
        if "greater_spell_max" in wishes:
            bonus += 10
    else:
        if "lesser_skill_max" in wishes:
            bonus += 5
        if "greater_skill_max" in wishes:
            bonus += 10
    return bonus


def raise_chosen_skill_cap(char, skill_key, bonus=5, source="gift"):
    """Raise one chosen skill or spell cap past 100 (from gear, quests, events, or gifts)."""
    if char is None or not hasattr(char, "db") or not skill_key:
        return 0
    k = _norm(skill_key)
    caps = dict(getattr(char.db, "skill_caps", None) or {})
    cur = int(caps.get(k, 100) or 100)
    nxt = cur + max(1, int(bonus))
    caps[k] = nxt
    char.db.skill_caps = caps
    log = list(getattr(char.db, "cap_raise_sources", None) or [])
    log.append({"skill": k, "bonus": int(bonus), "source": str(source)})
    char.db.cap_raise_sources = log[-40:]
    return nxt


def overcap_step_multiplier(step_target):
    """Per-step multiplier above 100%: starts ~6.5% dearer at 105, ramps to ~14% by 150, steep from 130 to 140+."""
    t = max(105, int(step_target))
    idx = max(1, (t - 100) // 5)  # 105->1, 110->2, ..., 130->6, 140->8, 150->10
    # Base per-step growth: 6.5% at idx=1 ramping linearly to 14.0% at idx=10 (150%)
    rate = 0.065 + min(9, idx - 1) * (0.075 / 9.0)
    mult = 1.0
    for i in range(1, idx + 1):
        r_i = 0.065 + min(9, i - 1) * (0.075 / 9.0)
        # Steep high-level tax from 130 to 140+ (idx >= 6)
        if i >= 8:
            r_i *= 1.85
        elif i >= 6:
            r_i *= 1.40
        mult *= (1.0 + r_i)
    return mult


def xp_cost_step(char, key, frm, to):
    """XP to train from frm to to, using Sebastian's smooth overcap curve above 100%."""
    frm = int(frm)
    to = int(to)
    if to <= frm:
        return 0
    from world import prestige as P

    total = 0
    if frm < 100:
        total += P.cost_between(frm, min(to, 100), ability=key, char=char)
    if to > 100:
        base_95_100 = max(1, P.cost_between(95, 100, ability=key, char=char))
        cur = max(frm, 100)
        while cur < to:
            nxt = min(to, ((cur // 5) + 1) * 5)
            frac = (nxt - cur) / 5.0
            step_xp = int(round(base_95_100 * overcap_step_multiplier(nxt) * frac))
            total += max(1, step_xp)
            cur = nxt
    return total


def tree_gate(char):
    """Overcap opens only after a complete guild tree is maxed."""
    try:
        for tk in G2.active_main_trees(char):
            if G2.is_tree_maxed(char, tk):
                return True, ""
    except Exception:
        pass
    return False, "Overcap mastery opens only after you max a complete guild tree."


def tp_balance(char):
    from world import quest_tp

    try:
        return int(quest_tp._load(char).get("tp", 0) or 0)
    except Exception:
        return 0


def _spend_tp(char, amount):
    from world import quest_tp

    rec = quest_tp._load(char)
    rec["tp"] = int(rec.get("tp", 0) or 0) - int(amount)
    quest_tp._save(char, rec)


def _set_cap(char, key, value):
    caps = dict(getattr(char.db, "skill_caps", None) or {})
    caps[_norm(key)] = int(value)
    char.db.skill_caps = caps


def _trials(char):
    data = getattr(char.db, "overcap_trials", None)
    return dict(data) if isinstance(data, dict) or hasattr(data, "items") else {}


def _record_deed(char, key, deed, advanced):
    """Log the deed in the guild mastery deed ledger (rare skills advance there)."""
    try:
        from world import guild_mastery as GM

        state = char.db.guild_mastery_state
        if not isinstance(state, dict):
            return
        skill = _norm(key)
        if GM.is_rare_skill(state, skill):
            GM.record_skill_deed(state, skill, deed, note="mastery trainer")
        else:
            state.setdefault("skill_deeds", {}).setdefault(skill, []).append(
                {"deed": deed, "note": "mastery trainer", "advanced": bool(advanced)})
        char.db.guild_mastery_state = state
    except Exception:
        pass


def _check_ready(char, key):
    ok, why = tree_gate(char)
    if not ok:
        return False, why
    cur = raw_mastery(char, key)
    ceiling = skill_cap(char, key)
    if cur < ceiling:
        return False, "Train %s to its ceiling of %d%% before unlocking more." % (key, ceiling)
    return True, ""


def buy_step(char, key):
    ok, why = _check_ready(char, key)
    if not ok:
        return False, why
    target = next_step(char, key)
    cost = tp_cost(target)
    have = tp_balance(char)
    if have < cost:
        return False, "Raising the %s ceiling to %d%% costs %d Task Points. You have %d." % (
            key, target, cost, have)
    _spend_tp(char, cost)
    _set_cap(char, key, target)
    _record_deed(char, key, "task_point_unlock", True)
    trials = _trials(char)
    trials.pop(_norm(key), None)
    char.db.overcap_trials = trials
    return True, "The %s ceiling rises to %d%% for %d Task Points. Train it with train %s." % (
        key, target, cost, key)


def start_deed(char, key):
    ok, why = _check_ready(char, key)
    if not ok:
        return False, why
    target = next_step(char, key)
    trials = _trials(char)
    nk = _norm(key)
    if nk in trials and int(trials[nk].get("target", 0)) == target:
        return False, deed_progress(char, key)
    trials[nk] = {
        "target": target,
        "kills_at_start": int(char.db.kills or 0),
        "anchor": False,
    }
    char.db.overcap_trials = trials
    need = deed_kills_needed(target)
    extra = " Also slay an Anchor Boss while the trial is open." if deed_needs_anchor(target) else ""
    return True, "Vael sets your %s trial: defeat %d foes.%s Then return and type talk trainer finish %s." % (
        key, need, extra, key)


def _trial_kills(char, trial):
    return max(0, int(char.db.kills or 0) - int(trial.get("kills_at_start", 0) or 0))


def deed_progress(char, key):
    trial = _trials(char).get(_norm(key))
    if not trial:
        return "No %s trial is open. Type talk trainer deed %s." % (key, key)
    target = int(trial["target"])
    need = deed_kills_needed(target)
    done = _trial_kills(char, trial)
    text = "%s trial for %d%%: %d/%d foes defeated." % (key, target, min(done, need), need)
    if deed_needs_anchor(target):
        text += " Anchor Boss: %s." % ("slain" if trial.get("anchor") else "not yet")
    return text


def finish_deed(char, key):
    trials = _trials(char)
    nk = _norm(key)
    trial = trials.get(nk)
    if not trial:
        return False, "No %s trial is open. Type talk trainer deed %s." % (key, key)
    target = int(trial["target"])
    if skill_cap(char, key) >= target:
        trials.pop(nk, None)
        char.db.overcap_trials = trials
        return False, "The %s ceiling is already %d%%." % (key, skill_cap(char, key))
    need = deed_kills_needed(target)
    done = _trial_kills(char, trial)
    if done < need:
        _record_deed(char, key, "notable_kill", False)
        return False, deed_progress(char, key)
    if deed_needs_anchor(target) and not trial.get("anchor"):
        _record_deed(char, key, "notable_kill", False)
        return False, deed_progress(char, key)
    _set_cap(char, key, target)
    trials.pop(nk, None)
    char.db.overcap_trials = trials
    _record_deed(char, key, "anchor_boss" if deed_needs_anchor(target) else "mastery_trial", True)
    return True, "Vael marks your deed. The %s ceiling rises to %d%%. Train it with train %s." % (
        key, target, key)


def note_kill(killer, target):
    """Called on monster death. Marks Anchor Boss kills for open trials."""
    if killer is None or target is None:
        return
    trials = _trials(killer)
    if not trials:
        return
    if not _is_anchor_boss(target):
        return
    changed = False
    for trial in trials.values():
        if not trial.get("anchor"):
            trial["anchor"] = True
            changed = True
    if changed:
        killer.db.overcap_trials = trials
        killer.msg("Your mastery trial records the Anchor Boss kill.")


def _is_anchor_boss(mon):
    db = mon.db
    if getattr(db, "anchor_boss", False) or getattr(db, "is_anchor_boss", False):
        return True
    tier = str(getattr(db, "loot_tier", "") or getattr(db, "tier", "") or "").lower()
    if "anchor" in tier:
        return True
    try:
        return bool(getattr(db, "is_boss", False)) and int(getattr(db, "level", 0) or 0) >= ANCHOR_MIN_LEVEL
    except Exception:
        return False


def power_pct(pct):
    """Effective mastery percent for power: accelerating above 100."""
    pct = int(pct or 0)
    if pct <= 100:
        return pct
    return int(round(100.0 * G2.mastery_overcap_multiplier(pct)))


def damage_mult(char, keys=None):
    """Damage multiplier from the best overcap mastery among keys (or all skills)."""
    try:
        m = char.db.mastery or {}
        vals = [int(m.get(k, 0) or 0) for k in keys] if keys else [int(v or 0) for v in m.values()]
    except Exception:
        return 1.0
    best = max(vals) if vals else 0
    if best <= 100:
        return 1.0
    return G2.mastery_overcap_multiplier(best) / (best / 100.0)


def status_lines(char, key=None):
    lines = []
    ok, why = tree_gate(char)
    lines.append("Overcap mastery" + ("" if ok else ": locked"))
    if not ok:
        lines.append(why)
    lines.append("Task Points: %d" % tp_balance(char))
    caps = dict(getattr(char.db, "skill_caps", None) or {})
    if caps:
        lines.append("Raised ceilings: " + ", ".join(
            "%s %d%%" % (k, int(v)) for k, v in sorted(caps.items())))
    if key:
        ceiling = skill_cap(char, key)
        target = next_step(char, key)
        lines.append("%s: %d%%, ceiling %d%%" % (key, raw_mastery(char, key), ceiling))
        lines.append("Next ceiling %d%%: %d TP, or a deed of %d kills%s" % (
            target, tp_cost(target), deed_kills_needed(target),
            " and an Anchor Boss" if deed_needs_anchor(target) else ""))
        if ceiling > raw_mastery(char, key) and raw_mastery(char, key) >= 100:
            lines.append("Train %d%% to %d%%: %s XP" % (
                raw_mastery(char, key), min(ceiling, raw_mastery(char, key) + STEP),
                "{:,}".format(xp_cost_step(char, key, raw_mastery(char, key),
                                           min(ceiling, raw_mastery(char, key) + STEP)))))
        prog = _trials(char).get(_norm(key))
        if prog:
            lines.append(deed_progress(char, key))
    else:
        lines.append("Commands: overcap <skill>")
        lines.append("At Vael: talk trainer deed <skill>")
        lines.append("Or: overcap buy <skill>")
    return lines


# ---------------------------------------------------------------------- trainer

TRAINER_LINES = [
    "Vael turns a page he has clearly read before. 'Ceilings are a suggestion for people who finished their tree.'",
    "Vael looks you over. 'Everyone wants past a hundred. Almost nobody has finished a guild tree. Funny how that works.'",
    "Vael taps the ledger. 'Mastery past the old limit is paid in deeds, Task Points, and a frankly rude amount of experience.'",
    "Vael sighs. 'No, I cannot just sign it. The ledger bites.'",
    "Vael says, 'A hundred percent means you learned the lesson. Past that, you start teaching it to the lesson.'",
    "Vael polishes a brass compass. 'Bring me proof. Preferably proof that fought back.'",
    "Vael says, 'Each five percent past a hundred costs more than the last. That is not a bug. That is the point.'",
    "Vael says, 'Task Points buy the right to try. Experience does the trying.'",
    "Vael says, 'I have seen one student pass a hundred and ten. He now speaks only in percentages.'",
    "Vael says, 'Do not ask for shortcuts. I sold the last one to a dragon, and the dragon returned it.'",
    "Vael says, 'Finish your guild tree first. The ceiling does not negotiate with apprentices.'",
    "Vael says, 'Your skill is not weak. It is just obedient. We can fix that.'",
    "Vael says, 'The Anchor Bosses keep the higher lessons. They are poor sharers.'",
    "Vael says, 'Train slowly. The numbers get large, and so do the monsters.'",
    "Vael says, 'Some call it overcap. I call it the long road with better scenery.'",
    "Vael says, 'You want power that grows faster than the number? Earn the number.'",
    "Vael closes the ledger. 'Come back when your tree is done. I will still be here, unfortunately.'",
    "Vael says, 'Two hundred and fifty Task Points for the first step. Consider it a polite warning.'",
    "Vael says, 'Deeds, not speeches. The ledger cannot read speeches.'",
    "Vael says, 'Past a hundred, every fight is a lesson and every lesson is expensive.'",
    "Vael says, 'I do not raise ceilings for gold. Gold is for people who repair armor.'",
    "Vael says, 'If it were easy, the guild masters would have done it and then bragged.'",
]


def trainer_greeting():
    return random.choice(TRAINER_LINES)


def ensure_trainer():
    """Place the mastery trainer in the Adventurer Guild Entrance (idempotent)."""
    from evennia.objects.models import ObjectDB
    from evennia.utils.create import create_object
    from evennia.utils.search import search_object_by_tag

    room = ObjectDB.objects.filter(db_key__iexact=TRAINER_ROOM).first()
    if room is None:
        return None
    found = search_object_by_tag(key=TRAINER_TAG, category="systems_id")
    npc = found[0] if found else None
    if npc is None:
        npc = create_object("typeclasses.objects.Object", key=TRAINER_KEY, location=room)
        npc.tags.add(TRAINER_TAG, category="systems_id")
    npc.key = TRAINER_KEY
    if npc.location != room:
        npc.move_to(room, quiet=True)
    npc.db.desc = ("A grey-robed scholar with ink on every finger and a ledger "
                   "chained to his belt. He teaches what lies past a hundred percent.")
    for alias in ("trainer", "vael", "mastery trainer", "master"):
        npc.aliases.add(alias)
    npc.db.is_peaceful = True
    npc.db.no_attack = True
    npc.locks.add("get:false();puppet:false()")
    return npc


def is_trainer(obj):
    try:
        return obj is not None and obj.tags.has(TRAINER_TAG, category="systems_id")
    except Exception:
        return False


def _resolve_skill(char, name):
    from world import prestige as P

    key = P.normalize(name)
    if key is None:
        return None, "No skill or spell called '%s'." % str(name)[:24]
    if not P.knows(char, key):
        return None, "You do not know %s." % key
    return key, ""


def try_talk(caller, target, topic=""):
    if not is_trainer(target):
        return False
    words = str(topic or "").strip().split()
    if not words:
        caller.msg(trainer_greeting())
        caller.msg("\n".join(status_lines(caller)))
        return True
    verb = words[0].lower()
    rest = " ".join(words[1:])
    if verb in ("deed", "trial", "finish", "claim", "buy") and rest:
        key, err = _resolve_skill(caller, rest)
        if not key:
            caller.msg(err)
            return True
        if verb in ("deed", "trial"):
            caller.msg(start_deed(caller, key)[1])
        elif verb in ("finish", "claim"):
            caller.msg(finish_deed(caller, key)[1])
        else:
            caller.msg(buy_step(caller, key)[1])
        return True
    if verb in ("progress", "status") and rest:
        key, err = _resolve_skill(caller, rest)
        caller.msg(deed_progress(caller, key) if key else err)
        return True
    key, err = _resolve_skill(caller, " ".join(words))
    caller.msg("\n".join(status_lines(caller, key)) if key else err)
    return True
