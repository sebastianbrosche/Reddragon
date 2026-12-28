"""
King's Grace and the Sovereign's Whim for HOLM (Wave F).

Players have two paths to hidden meta-knowledge (Alchemical Dud tooltips and
progressive spell/skill help tiers):
  1. Grind raw Mastery the disciplined way (80 to 90%+ unlocks everything).
  2. Humor the Sovereign of Valenholm's rotating eccentric whims to build
     King's Grace (char.db.sovereign_favor, 0 to 100), lowering mastery reveal
     thresholds by up to 35% and unlocking cheeky Sovereign whispers.

Catalog lives in data/sovereign_whims.json so it scales cleanly into the hundreds.
"""

import json
import os
import random
import time

DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "sovereign_whims.json",
)

CONF_ACTIVE_WHIM = "wavef_active_sovereign_whim"
DEFAULT_MAX_FAVOR = 100
DEFAULT_MAX_DISCOUNT = 35

_CACHE = None


def load_catalog(force=False):
    global _CACHE
    if _CACHE is not None and not force:
        return _CACHE
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    except Exception:
        _CACHE = {
            "version": 1,
            "max_favor": DEFAULT_MAX_FAVOR,
            "max_mastery_discount": DEFAULT_MAX_DISCOUNT,
            "whims": [],
        }
    return _CACHE


def all_whims():
    return list(load_catalog().get("whims", []))


def find_whim(whim_id):
    q = str(whim_id or "").strip().lower()
    for w in all_whims():
        if w.get("id", "").lower() == q or w.get("action", "").lower() == q:
            return w
    return None


def _conf(key, default=None, value=None, set_=False):
    try:
        from evennia.server.models import ServerConfig
        if set_:
            ServerConfig.objects.conf(key, value=value)
            return value
        return ServerConfig.objects.conf(key, default=default)
    except Exception:
        return value if set_ else default


def ensure_active_whim():
    """Return the active Sovereign's Whim dict, seeding one if unset."""
    whims = all_whims()
    if not whims:
        return None
    cur_id = _conf(CONF_ACTIVE_WHIM, default=None)
    if cur_id:
        found = find_whim(cur_id)
        if found:
            return found
    chosen = whims[0]
    _conf(CONF_ACTIVE_WHIM, value=chosen["id"], set_=True)
    return chosen


def rotate_active_whim(whim_id=None):
    """Rotate the Sovereign's active whim (called on Three-Moon reboot or tests)."""
    whims = all_whims()
    if not whims:
        return None
    if whim_id:
        target = find_whim(whim_id)
        if target:
            _conf(CONF_ACTIVE_WHIM, value=target["id"], set_=True)
            return target
    cur_id = _conf(CONF_ACTIVE_WHIM, default=None)
    pool = [w for w in whims if w.get("id") != cur_id] or whims
    chosen = random.choice(pool)
    _conf(CONF_ACTIVE_WHIM, value=chosen["id"], set_=True)
    return chosen


def get_favor(char):
    """Return character's King's Grace favor (0..100)."""
    if char is None:
        return 0
    raw = getattr(char.db, "sovereign_favor", 0)
    try:
        val = int(raw or 0)
    except Exception:
        val = 0
    max_f = int(load_catalog().get("max_favor", DEFAULT_MAX_FAVOR))
    return max(0, min(max_f, val))


def set_favor(char, value):
    if char is None:
        return 0
    max_f = int(load_catalog().get("max_favor", DEFAULT_MAX_FAVOR))
    clamped = max(0, min(max_f, int(value)))
    char.db.sovereign_favor = clamped
    return clamped


def effective_mastery_bonus(char):
    """
    Return the mastery percentage discount granted by King's Grace (0..35).
    At 100 favor, lowers reveal thresholds by 35%.
    """
    favor = get_favor(char)
    if favor <= 0:
        return 0
    max_f = max(1, int(load_catalog().get("max_favor", DEFAULT_MAX_FAVOR)))
    max_disc = int(load_catalog().get("max_mastery_discount", DEFAULT_MAX_DISCOUNT))
    return int(round((favor / float(max_f)) * max_disc))


def effective_mastery(char, raw_mastery):
    """Return raw_mastery + King's Grace bonus (capped at 100)."""
    raw = max(0, min(100, int(raw_mastery or 0)))
    return min(100, raw + effective_mastery_bonus(char))


def sovereign_whisper(char, context_kind="tooltip"):
    """Return a cheeky Sovereign whisper line when King's Grace is active."""
    favor = get_favor(char)
    if favor < 25:
        return ""
    if context_kind == "help":
        if favor >= 70:
            return "|Y[King's Grace]|n The Sovereign leans over your shoulder: 'Keep entertaining me and I will tell you all the ugly secrets.'"
        return "|Y[King's Grace]|n A royal whisper fills in the blanks ahead of your study."
    if favor >= 70:
        return "|Y[King's Grace]|n The Sovereign whispers: 'Do the weird thing. You already know you want to.'"
    return "|Y[King's Grace]|n The Sovereign nudges your elbow toward the funny option."


GRACE_COOLDOWN_SECONDS = 12 * 60   # real time between any two King's Grace awards
ACTIVE_GAIN_MIN = 5
ACTIVE_GAIN_MAX = 8
OFF_WHIM_GAIN = 2

_FOOTWEAR_WORDS = ("boot", "shoe", "sandal", "slipper")


def note_equipment_change(char, item, change):
    """Remember deliberate unequips so whims can tell choice from an empty starter slot.

    change is "unequipped" (remove / unwield) or "equipped" (wear / wield).
    """
    if char is None or item is None:
        return
    key = (getattr(item, "key", "") or "").lower()
    slot = str(getattr(item.db, "slot", "") or "").lower()
    category = str(getattr(item.db, "category", "") or "").lower()
    flag = change == "unequipped"
    if slot == "feet" or any(w in key for w in _FOOTWEAR_WORDS):
        char.db.grace_barefoot_by_choice = flag
    if "shield" in key or slot == "shield":
        char.db.grace_shieldless_by_choice = flag
    if category == "weapon" or slot == "weapon":
        char.db.grace_unarmed_by_choice = flag


def _is_footwear(o):
    key = (getattr(o, "key", "") or "").lower()
    slot = str(getattr(o.db, "slot", "") or "").lower()
    return slot == "feet" or any(w in key for w in _FOOTWEAR_WORDS)


def _is_shield(o):
    key = (getattr(o, "key", "") or "").lower()
    slot = str(getattr(o.db, "slot", "") or "").lower()
    return "shield" in key or slot == "shield"


def _is_weapon(o):
    slot = str(getattr(o.db, "slot", "") or "").lower()
    category = str(getattr(o.db, "category", "") or "").lower()
    return category == "weapon" or slot == "weapon"


def _cooldown_blocks(char, action_clean, now):
    last_at = getattr(char.db, "kings_grace_last_award_at", None)
    if last_at is not None:
        try:
            if float(now) - float(last_at) < GRACE_COOLDOWN_SECONDS:
                return True
        except (TypeError, ValueError):
            pass
    # The same whim never pays twice in a row, even after the cooldown.
    if getattr(char.db, "kings_grace_last_whim", None) == action_clean:
        return True
    return False


def record_whim_action(char, action_key, notify=True, now=None):
    """
    Record an eccentric action. If it matches the active Sovereign's Whim,
    grant a rare burst of 5 to 8 favor; if it matches any other known
    eccentricity, grant a modest +2. Awards are rare: at least 12 minutes of
    real time must pass between awards, and the same whim never pays twice in
    a row. Returns (gained: int, new_favor: int, matched_active: bool).
    """
    if char is None or not action_key:
        return 0, 0, False
    action_clean = str(action_key).strip().lower()
    active = ensure_active_whim()
    cur = get_favor(char)
    now = time.time() if now is None else float(now)

    matched_active = bool(active and str(active.get("action", "")).lower() == action_clean)
    gained = 0
    praise = ""
    if matched_active:
        raw = int(active.get("favor_gain", ACTIVE_GAIN_MAX))
        gained = max(ACTIVE_GAIN_MIN, min(ACTIVE_GAIN_MAX, raw))
        praise = active.get("praise", "The Sovereign applauds your eccentric flair.")
    else:
        for w in all_whims():
            if str(w.get("action", "")).lower() == action_clean:
                gained = OFF_WHIM_GAIN
                praise = "The Sovereign smirks mildly at your odd habit (+%d King's Grace)." % OFF_WHIM_GAIN
                break

    if gained <= 0:
        return 0, cur, False

    if _cooldown_blocks(char, action_clean, now):
        return 0, cur, matched_active

    new_favor = set_favor(char, cur + gained)
    char.db.kings_grace_last_award_at = now
    char.db.kings_grace_last_whim = action_clean
    log = list(getattr(char.db, "sovereign_whim_log", None) or [])
    if action_clean not in log:
        log.append(action_clean)
        char.db.sovereign_whim_log = log[-50:]

    if notify and hasattr(char, "msg") and praise:
        char.msg("|Y[King's Grace +%d -> %d/100]|n %s" % (gained, new_favor, praise))
    return gained, new_favor, matched_active


def _target_level(target):
    try:
        return int(getattr(target.db, "level", 1) or 1)
    except (TypeError, ValueError):
        return 1


def check_combat_kill_whims(char, target, unarmed=False):
    """Hook called on monster kill to award relevant Sovereign's Whim favor.

    Combat whims need a deliberate, unmistakable act:
    - Barefoot Rat Stomping: the rat must die to bare hands or feet (no weapon
      wielded), and the player must have taken off footwear they still carry.
      A fresh character with empty boot slots swinging an axe never qualifies.
    - Fists Over Steel: no weapon wielded, and either the player put away a
      weapon they carry or the foe is no trivial Level 1 starter.
    - Shieldless Bravado: the player took off a shield they still carry, and
      the foe is above Level 1.
    """
    if char is None or target is None:
        return
    mob_name = (getattr(target, "key", "") or "").lower()
    contents = list(char.contents)
    wielding = any(getattr(o.db, "wielded", False) for o in contents)
    unarmed = bool(unarmed) and not wielding
    level = _target_level(target)

    wearing_boots = any(getattr(o.db, "worn_slot", None) and _is_footwear(o) for o in contents)
    carrying_boots = any(not getattr(o.db, "worn_slot", None) and _is_footwear(o) for o in contents)
    barefoot_by_choice = (
        not wearing_boots
        and carrying_boots
        and bool(getattr(char.db, "grace_barefoot_by_choice", False))
    )
    if "rat" in mob_name and unarmed and barefoot_by_choice:
        record_whim_action(char, "barefoot_rat_kill")

    if unarmed:
        carrying_weapon = any(not getattr(o.db, "wielded", False) and _is_weapon(o) for o in contents)
        chose_unarmed = carrying_weapon and bool(getattr(char.db, "grace_unarmed_by_choice", False))
        if chose_unarmed or level >= 2:
            record_whim_action(char, "unarmed_kill")

    active = ensure_active_whim()
    if active and active.get("action") == "no_shield_kill" and level >= 2:
        wearing_shield = any(getattr(o.db, "worn_slot", None) and _is_shield(o) for o in contents)
        carrying_shield = any(not getattr(o.db, "worn_slot", None) and _is_shield(o) for o in contents)
        if (not wearing_shield and carrying_shield
                and bool(getattr(char.db, "grace_shieldless_by_choice", False))):
            record_whim_action(char, "no_shield_kill")


def render_grace_status(char):
    favor = get_favor(char)
    disc = effective_mastery_bonus(char)
    active = ensure_active_whim()
    lines = [
        "|Y=== King's Grace (Sovereign of Valenholm) ===|n",
        "Current Favor: |w%d / 100|n  (Tooltip & Help mastery threshold discount: |g-%d%%|n)" % (favor, disc),
    ]
    if active:
        lines.append("Current Sovereign's Whim: |c%s|n" % active.get("title", "Unknown"))
        lines.append("  %s" % active.get("hint", ""))
    lines.append(
        "|wRare favor:|n The Sovereign only applauds deliberate eccentric acts, "
        "never an empty starter slot or an ordinary kill. Each whim pays 5 to 8 "
        "(other odd habits +2), at most once every 12 minutes, and the same whim "
        "never pays twice in a row."
    )
    lines.append(
        "|wNote:|n Pure Mastery (80 to 90%+) always unlocks every secret on its own. "
        "King's Grace simply lets showmen unlock meta-hints up to 35% earlier."
    )
    log = list(getattr(char.db, "sovereign_whim_log", None) or [])
    if log:
        lines.append("Eccentricities noticed by the Crown: %s" % ", ".join(log[-8:]))
    return "\n".join(lines)
