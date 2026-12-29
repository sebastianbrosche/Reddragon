"""
Reboot Meta engine for HOLM.

Every reboot rolls 2 or 3 hidden world mutators, deterministically from the
reboot_id, so each reboot has its own meta that veterans must rediscover.

The reboot_id and reboot_started_at live in ServerConfig, so reloads keep the
same reboot. The daily world reboot (world/reboot.py) rotates the meta, and a
builder can rotate it by hand with: meta rotate.

The 7-day Reboot Meta S-curve:
  Rush             days 0 to 3.5   softer monsters, fast XP
  Escalation       days 3.5 to 5.5 monsters harden, loot quality climbs
  Harvest Plateau  days 5.5 to 7   loot stays at its peak (no last-minute spike)
  Reckoning        final 12 hours  wild flavour, Anchor Bosses roam
Because the world currently reboots daily, the curve is scaled to the time
between daily reboots unless the meta is left to run for a full week.
"""

import datetime
import hashlib
import random
import time

DAY = 86400.0
WEEK = 7 * DAY

MUTATORS = {
    "heavy_iron": {
        "name": "Heavy Iron",
        "effect": "melee hits deal +15% damage",
        "hint": "Smiths mutter that iron feels heavier this reboot.",
    },
    "thin_veil": {
        "name": "Thin Veil",
        "effect": "spells cost 10% fewer spell points",
        "hint": "Casters say the veil between worlds feels thin.",
    },
    "restless_moons": {
        "name": "Restless Moons",
        "effect": "celestial spell bonuses are +5% stronger",
        "hint": "The three moons seem restless in the night sky.",
    },
    "hungry_steel": {
        "name": "Hungry Steel",
        "effect": "critical hits are 4% more likely",
        "hint": "Blades hum faintly, as if hungry.",
    },
    "trailblazers_grace": {
        "name": "Trailblazer's Grace",
        "effect": "+25% experience on your first kill of each monster species",
        "hint": "Explorers speak of a grace that favours new prey.",
    },
    "thick_hides": {
        "name": "Thick Hides",
        "effect": "beasts and vermin take 10% less damage",
        "hint": "Hunters complain that pelts are tougher than usual.",
    },
}


def _conf(key, default=None, value=None, set_=False):
    from evennia.server.models import ServerConfig
    if set_:
        ServerConfig.objects.conf(key, value=value)
        return value
    return ServerConfig.objects.conf(key, default=default)


def _ensure():
    rid = _conf("reddragon_meta_reboot_id")
    started = _conf("reddragon_meta_started_at")
    if not rid or not started:
        rid = rid or _new_id(1)
        started = started or time.time()
        _conf("reddragon_meta_reboot_id", value=rid, set_=True)
        _conf("reddragon_meta_started_at", value=float(started), set_=True)
        _conf("reddragon_meta_counter", value=int(_conf("reddragon_meta_counter", 1) or 1), set_=True)
    return rid, float(started)


def _new_id(counter):
    stamp = datetime.datetime.now().strftime("%Y%m%d")
    return "R%d-%s" % (counter, stamp)


def reboot_id():
    return _ensure()[0]


def started_at():
    return _ensure()[1]


def rotate(reason="manual"):
    """Start a fresh reboot meta. Old reboot achievements expire automatically."""
    counter = int(_conf("reddragon_meta_counter", 0) or 0) + 1
    rid = _new_id(counter)
    _conf("reddragon_meta_counter", value=counter, set_=True)
    _conf("reddragon_meta_reboot_id", value=rid, set_=True)
    _conf("reddragon_meta_started_at", value=time.time(), set_=True)
    _conf("reddragon_meta_first_blood", value="", set_=True)
    _conf("reddragon_meta_rotate_reason", value=reason, set_=True)
    try:
        from world import dm_persona, chronicle
        dm_persona.clear_override()
        chronicle.archive_on_rotate(rid, dm_persona.active_persona()["name"])
    except Exception:
        pass
    return rid


def mutators():
    rid = reboot_id()
    seed = int(hashlib.sha256(rid.encode("utf-8")).hexdigest()[:12], 16)
    rng = random.Random(seed)
    count = rng.choice([2, 2, 3])
    return rng.sample(sorted(MUTATORS), count)


def has_mutator(slug):
    try:
        return slug in mutators()
    except Exception:
        return False


# ------------------------------------------------------------ curve
def cycle_seconds():
    """Length of one meta cycle: a week, unless daily reboots rotate it sooner."""
    return WEEK


def age_seconds():
    return max(0.0, time.time() - started_at())


def phase_for(days):
    if days < 3.5:
        return "Rush", "Monsters are softer and experience flows fast. Explore and learn this reboot's meta."
    if days < 5.5:
        return "Escalation", "Monsters harden and equipment drop quality climbs sharply."
    if days < 6.5:
        return "Harvest Plateau", "Loot quality stays at its peak. Boss parties pay off now, not only at the end."
    return "Reckoning", "The final stretch. Anchor Bosses stir and rare items wake."


def curve():
    age = age_seconds()
    # Scale: the designed curve spans 7 days. With daily reboots the same shape
    # plays out over the reboot's actual length, so map age onto 7 design days.
    span = cycle_seconds()
    try:
        from world import reboot
        nxt = reboot.next_reboot_at()
        last = reboot.get_state("last_reboot_at")
        if last:
            span = DAY
    except Exception:
        pass
    design_days = min(7.0, age / span * 7.0) if span else 0.0
    name, desc = phase_for(design_days)
    return {
        "age": age,
        "design_days": design_days,
        "phase": name,
        "desc": desc,
        "span": span,
    }


def monster_strength():
    d = curve()["design_days"]
    if d < 3.5:
        return 0.80 + 0.20 * (d / 3.5)
    if d < 5.5:
        return 1.10 + 0.20 * ((d - 3.5) / 2.0)
    return 1.30


def loot_quality():
    d = curve()["design_days"]
    if d < 3.5:
        return 1.0
    if d < 5.5:
        return 1.0 + 0.5 * ((d - 3.5) / 2.0)
    return 1.5


# ------------------------------------------------------------ effects
def melee_mult(char):
    mult = 1.0
    if has_mutator("heavy_iron"):
        mult *= 1.15
    return mult


def beast_taken_mult(target):
    try:
        from world import achievements
        if has_mutator("thick_hides") and achievements.is_beast(target):
            return 0.90
    except Exception:
        pass
    return 1.0


def crit_bonus():
    return 0.04 if has_mutator("hungry_steel") else 0.0


def spell_cost_mult():
    return 0.90 if has_mutator("thin_veil") else 1.0


def celestial_extra():
    return 0.05 if has_mutator("restless_moons") else 0.0


def claim_first_blood(char):
    rid = reboot_id()
    claimed = _conf("reddragon_meta_first_blood", "")
    if claimed:
        return False
    _conf("reddragon_meta_first_blood", value="%s|%s" % (rid, char.key), set_=True)
    return True




def species_first_kill_bonus(char, monster):
    """Species diversity XP bonus: +100% XP on the FIRST kill ONLY of a species this reboot.

    Returns 1.0 on the first kill of a species during the current reboot_id,
    and 0.0 on the second kill onward. Resets cleanly on server reboot.
    """
    try:
        from world import achievements
        species = achievements.first_kill_species(monster)
        rid = reboot_id()
        data = char.db.reboot_species_kills
        if not hasattr(data, "get") or data.get("reboot_id") != rid:
            data = {"reboot_id": rid, "species": []}
        seen = list(data.get("species") or [])
        if achievements.first_kill_seen(species, seen):
            return 0.0
        seen.append(species)
        char.db.reboot_species_kills = {"reboot_id": rid, "species": seen}
        return 1.0
    except Exception:
        return 0.0


def trailblazer_bonus(char, monster):
    """Bonus XP fraction for the first kill of each species this reboot."""
    if not has_mutator("trailblazers_grace"):
        return 0.0
    try:
        from world import achievements
        species = achievements.first_kill_species(monster)
        data = char.db.ach_trail_species
        rid = reboot_id()
        if not hasattr(data, "get") or data.get("reboot_id") != rid:
            data = {"reboot_id": rid, "species": []}
        seen = list(data.get("species") or [])
        if achievements.first_kill_seen(species, seen):
            return 0.0
        seen.append(species)
        char.db.ach_trail_species = {"reboot_id": rid, "species": seen}
        return 0.25
    except Exception:
        return 0.0


def _fmt_age(seconds):
    seconds = int(seconds)
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m = rem // 60
    parts = []
    if d:
        parts.append("%d day%s" % (d, "" if d == 1 else "s"))
    if h or d:
        parts.append("%d hour%s" % (h, "" if h == 1 else "s"))
    parts.append("%d minute%s" % (m, "" if m == 1 else "s"))
    return ", ".join(parts)


def meta_text(char=None, reveal=False):
    rid = reboot_id()
    c = curve()
    started = datetime.datetime.fromtimestamp(started_at())
    bar = "=" * 64
    lines = [bar, " Reboot Meta   (reboot %s)" % rid, bar]
    lines.append("Reboot began: %s (Lisbon time)" % started.strftime("%d %b %Y, %H:%M"))
    lines.append("Reboot age:   %s" % _fmt_age(c["age"]))
    lines.append("Phase:        |Y%s|n  (day %.1f of the 7-day curve)" % (c["phase"], c["design_days"]))
    lines.append("              %s" % c["desc"])
    lines.append("")
    lines.append("The 7-day curve:")
    for label, rng in (("Rush", "days 0 to 3.5"), ("Escalation", "days 3.5 to 5.5"),
                       ("Harvest Plateau", "days 5.5 to 6.5"), ("Reckoning", "final 12 hours")):
        mark = ">" if label == c["phase"] else " "
        lines.append("  %s %-16s %s" % (mark, label, rng))
    lines.append("")
    lines.append("Monster strength: %d%%    Loot quality: %d%%" % (
        int(round(monster_strength() * 100)), int(round(loot_quality() * 100))))
    lines.append("")
    try:
        from world import dm_persona
        p = dm_persona.active_persona()
        if reveal:
            lines.append("Dungeon Master:   |c%s|n (%s)" % (p["name"], p["title"]))
            lines.append("  Active nudge:   %s" % p["nudge_desc"])
        else:
            lines.append(p["mood_hint"])
        lines.append("")
    except Exception:
        pass
    muts = mutators()
    if reveal:
        lines.append("World mutators this reboot (%d):" % len(muts))
        for slug in muts:
            m = MUTATORS[slug]
            lines.append("  |W%s|n: %s" % (m["name"], m["effect"]))
    else:
        lines.append("Rumours of this reboot's world mutators (%d stirring):" % len(muts))
        for slug in muts:
            lines.append("  %s" % MUTATORS[slug]["hint"])
        lines.append("Discover the rest by playing. Every reboot rolls a new meta.")
    lines.append(bar)
    return "\n".join(lines)
