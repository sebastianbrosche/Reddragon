"""
Bloodmancer Playable Sub-Guild (Necromancer + Witch Prestige Path) and
Plant-and-Return Map Juicing (Blood Graffiti Lure + Hydra Potion) for HOLM (Wave F).

12 playable Bloodmancer skills & spells:
  1. extract blood (bleed corpse)      - harvests tiered blood vials from corpses
  2. inscribe lure (blood graffiti)    - plant-and-return room juicing + Apex over-juice
  3. blood curse (inscribe curse)      - Holy Dread room curse, breakable by Paladin purify
  4. corpse rite (demon ritual)        - plant-and-return (or kill/catalyst accelerated) Blood Demons
  5. crimson tether                    - links caster & target (leech + 25% damage redirect)
  6. hemorrhage                        - stacking bleed dealing damage when target attacks/moves
  7. blood boil                        - AoE blood detonation across all hostiles in room
  8. sanguine pact                     - sacrifices HP to surge SP & +30% spell power
  9. arterial lance                    - piercing spike scaling with missing HP
 10. coagulate                         - hardens blood into crimson carapace (+armor)
 11. exsanguinate                      - finisher on low-HP/bleeding foes, auto-harvests superior vial
 12. crimson distillation              - Alchemist synergy crafting Sanguine Elixirs

Plus Hydra Potion plant-and-return monster multiplication (3 mutated copies + World Memory Apex).
"""

import json
import random
import time

from evennia.objects.models import ObjectDB
from evennia.utils import delay as ev_delay
from evennia.utils.create import create_object

ELIGIBLE_PARENT_GUILDS = frozenset({
    "ossuary", "necromancer", "coven of mind", "witch", "psychic", "inquisitor of dusk",
})

HOLY_GUILDS = frozenset({"paladin", "dawnweaver", "cleric"})
HOLY_KEYWORDS = ("paladin", "angel", "seraph", "priest", "cleric", "templar", "holy", "crusader", "acolyte")
ABYSSAL_KEYWORDS = ("demon", "devil", "fiend", "lich", "vampire", "dragon", "abyssal", "wraith", "elder")

CONF_ROOM_JUICE = "wavef_room_juice_memory"
OVERJUICE_APEX_THRESHOLD = 3
JUICED_MOB_CAP = 8

BLOOD_TIERS = {
    "beast_blood": {"name": "vial of beast blood", "power": 1, "aliases": ["beast blood", "blood vial", "blood"]},
    "veteran_blood": {"name": "vial of veteran blood", "power": 2, "aliases": ["veteran blood", "blood vial", "blood"]},
    "abyssal_blood": {"name": "vial of abyssal blood", "power": 3, "aliases": ["abyssal blood", "blood vial", "blood"]},
    "holy_blood": {"name": "vial of holy blood", "power": 3, "aliases": ["holy blood", "blood vial", "blood"]},
}

BLOODMANCER_SKILLS = (
    "extract blood",
    "inscribe lure",
    "blood curse",
    "corpse rite",
    "crimson tether",
    "hemorrhage",
    "blood boil",
    "sanguine pact",
    "arterial lance",
    "coagulate",
    "exsanguinate",
    "crimson distillation",
)


def _conf(key, default=None, value=None, set_=False):
    try:
        from evennia.server.models import ServerConfig
        if set_:
            ServerConfig.objects.conf(key, value=value)
            return value
        return ServerConfig.objects.conf(key, default=default)
    except Exception:
        return value if set_ else default


def load_juice_memory():
    raw = _conf(CONF_ROOM_JUICE, default=None)
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_juice_memory(data):
    _conf(CONF_ROOM_JUICE, value=json.dumps(data), set_=True)


def reset_juice_memory():
    save_juice_memory({})


def increment_room_juice(room):
    if room is None:
        return 0
    mem = load_juice_memory()
    key = str(room.id)
    count = int(mem.get(key, 0) or 0) + 1
    mem[key] = count
    save_juice_memory(mem)
    return count


def get_room_juice_count(room):
    if room is None:
        return 0
    return int(load_juice_memory().get(str(room.id), 0) or 0)


def is_bloodmancer(char):
    if char is None:
        return False
    sub = str(getattr(char.db, "subguild", "") or "").strip().lower()
    if sub == "bloodmancer":
        return True
    try:
        from world import prestige
        if (prestige.char_class(char) or "").strip().lower() == "bloodmancer":
            return True
    except Exception:
        pass
    return False


def can_join_bloodmancer(char):
    if char is None:
        return False, "No character."
    if is_bloodmancer(char):
        return True, "You already walk the path of the Bloodmancer."
    try:
        from world import prestige
        cls = (prestige.char_class(char) or "").strip().lower()
        if cls in ELIGIBLE_PARENT_GUILDS:
            from world import guild_menu as GM
            guild = prestige.char_class(char)
            gl = GM.guild_level_of(char, guild)
            if gl >= GM.max_level_for(guild):
                return True, "Eligible via %s." % cls.title()
            return False, "Max %s (Guild Level %d / %d) before becoming a Bloodmancer." % (
                guild, gl, GM.max_level_for(guild))
        if char.locks.check_lockstring(char, "perm(Builder)"):
            return True, "Staff access."
    except Exception:
        pass
    return False, (
        "Only Necromancers (Ossuary) and Witches (Coven of Mind) may swear the Bloodmancer oath."
    )


def join_bloodmancer(char, force=False):
    if not force:
        ok, reason = can_join_bloodmancer(char)
        if not ok:
            return False, reason
    char.db.subguild = "Bloodmancer"
    try:
        from world import prestige
        prestige.ensure(char)
        skills = dict(char.db.mastery or {})
        for sk in BLOODMANCER_SKILLS:
            if sk not in skills:
                skills[sk] = 25
        char.db.mastery = skills
    except Exception:
        pass
    return True, (
        "|rYou cut your palm over the Crimson Altar and swear the Bloodmancer oath!|n\n"
        "You now command 12 Bloodmancer arts: extract blood, inscribe lure, blood curse, "
        "corpse rite, crimson tether, hemorrhage, blood boil, sanguine pact, arterial lance, "
        "coagulate, exsanguinate, and crimson distillation."
    )


def _require_bloodmancer(char):
    if is_bloodmancer(char):
        return True, ""
    try:
        if char.locks.check_lockstring(char, "perm(Builder)"):
            return True, ""
    except Exception:
        pass
    return False, "You must join the Bloodmancer sub-guild first ('bloodmancer join')."


def _find_blood_vial(char):
    for obj in char.contents:
        if getattr(obj.db, "blood_tier", None):
            return obj
    return None


def _find_corpse(room, target_name=None):
    if room is None:
        return None
    q = (target_name or "").strip().lower()
    for obj in room.contents:
        if getattr(obj.db, "is_corpse", False) or "corpse" in (obj.key or "").lower():
            if not q or q in (obj.key or "").lower():
                return obj
    return None


def _room_hostiles(room):
    if room is None:
        return []
    return [
        o for o in room.contents
        if getattr(o.db, "is_monster", False)
        and int(getattr(o.db, "hp", 0) or 0) > 0
        and not getattr(o.db, "is_ally", False)
    ]


def _sp_check_and_spend(char, cost):
    sp = int(getattr(char.db, "sp", 0) or 0)
    if sp < cost:
        return False, "Not enough SP (need %d, have %d)." % (cost, sp)
    char.db.sp = sp - cost
    return True, ""


OWN_BLOOD_MASTERY_LEVEL = 8


def own_blood_power_mult(char):
    """High-tier Bloodmancer mastery: own-blood spells scale live with missing HP at cast time.

    No banking: power is read from current HP at the exact moment of casting.
    At ~10% HP, damage surges up to ~3.2x.
    """
    if char is None or not hasattr(char, "db"):
        return 1.0
    gl = int(getattr(char.db, "guild_level", 0) or 0)
    lvl = int(getattr(char.db, "level", 1) or 1)
    if max(gl, lvl) < OWN_BLOOD_MASTERY_LEVEL and not getattr(char.db, "own_blood_mastery", False):
        return 1.0
    hp = max(1, int(getattr(char.db, "hp", 1) or 1))
    max_hp = max(1, int(getattr(char.db, "max_hp", hp) or hp))
    missing_frac = max(0.0, min(0.95, 1.0 - (hp / float(max_hp))))
    # Convex curve: modest at high HP, devastating near death (10% HP -> ~3.2x).
    return round(1.0 + (missing_frac ** 1.6) * 2.6, 3)


def cap_vs_boss(target, dmg):
    """Prevent own-blood bursts from ever one-shotting equipment/sovereign bosses."""
    if target is None or not hasattr(target, "db"):
        return int(dmg)
    is_boss = bool(
        getattr(target.db, "is_equipment_boss", False)
        or getattr(target.db, "is_boss", False)
        or getattr(target.db, "is_sovereign_boss", False)
        or getattr(target.db, "is_divine_avatar", False)
        or getattr(target.db, "equipment_drops", None)
    )
    if is_boss:
        max_hp = max(1, int(getattr(target.db, "max_hp", 100) or 100))
        return min(int(dmg), max(1, int(max_hp * 0.35)))
    return int(dmg)


def cast_own_blood_surge(char, target):
    """High-tier Bloodmancer mastery spell: unleash an immediate attack fuelled by your own wounds."""
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err, 0
    if target is None or not getattr(target.db, "is_monster", False):
        return False, "Cast Own Blood at a hostile monster.", 0
    ok_sp, sp_err = _sp_check_and_spend(char, 14)
    if not ok_sp:
        return False, sp_err, 0
    ob_mult = own_blood_power_mult(char)
    raw = random.randint(16, 24) * ob_mult * _spell_power_mult(char)
    dmg = cap_vs_boss(target, max(8, int(round(raw))))
    target.db.hp = max(0, int(target.db.hp or 0) - dmg)
    hp_pct = int(round(100.0 * max(1, int(char.db.hp or 1)) / max(1, int(char.db.max_hp or 50))))
    return True, (
        "|RYou draw power directly from your own open wounds (%d%% HP) and tear into %s "
        "for %d own-blood damage!|n" % (hp_pct, target.key, dmg)
    ), dmg


def _spell_power_mult(char):
    mult = 1.0
    now = time.time()
    if float(getattr(char.db, "sanguine_pact_until", 0) or 0) > now:
        mult *= 1.30
    if float(getattr(char.db, "sanguine_elixir_until", 0) or 0) > now:
        mult *= 1.40
    return mult


def _spawn_juiced_mob(room, key, level=2, hp=36, dmg_min=3, dmg_max=7, xp=45, is_apex=False, is_demon=False):
    mob = create_object("typeclasses.characters.Character", key=key, location=room)
    mob.db.is_monster = True
    mob.db.level = level
    mob.db.hp = hp
    mob.db.max_hp = hp
    mob.db.dmg_min = dmg_min
    mob.db.dmg_max = dmg_max
    mob.db.xp_reward = xp
    mob.db.monster_id = key.lower().replace(" ", "_")
    mob.db.short_name = key
    if is_apex:
        mob.db.is_apex_predator = True
        mob.db.desc = (
            "An apex predator drawn by repeated blood-juicing. Thick scar-plates and glowing "
            "crimson veins mark it as the realm's answer to unchecked farming."
        )
    elif is_demon:
        mob.db.is_blood_demon = True
        mob.db.desc = "A horned Blood Demon condensed from ritual sigils and freshly spilled gore."
    else:
        mob.db.desc = "A frenzied, blood-drawn creature prowling the juiced stones."
    return mob


# ---------------------------------------------------------------------------
# 1. EXTRACT BLOOD
# ---------------------------------------------------------------------------

def classify_corpse_blood(corpse):
    text = " ".join([
        str(getattr(corpse, "key", "") or ""),
        str(getattr(corpse.db, "mob_key", "") or ""),
        str(getattr(corpse.db, "source_desc", "") or ""),
    ]).lower()
    lvl = int(getattr(corpse.db, "mob_level", 1) or 1)
    if any(k in text for k in HOLY_KEYWORDS):
        return "holy_blood"
    if any(k in text for k in ABYSSAL_KEYWORDS) or lvl >= 12:
        return "abyssal_blood"
    if lvl >= 4:
        return "veteran_blood"
    return "beast_blood"


def extract_blood(char, target_name=None):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err, None
    corpse = _find_corpse(char.location, target_name)
    if corpse is None:
        return False, "There is no corpse here to bleed.", None
    if getattr(corpse.db, "blood_extracted", False):
        return False, "%s has already been bled dry." % corpse.key, None

    tier = classify_corpse_blood(corpse)
    spec = BLOOD_TIERS[tier]
    vial = create_object(
        "typeclasses.objects.Object",
        key=spec["name"],
        aliases=list(spec["aliases"]) + [tier],
        location=char,
    )
    vial.db.blood_tier = tier
    vial.db.blood_power = spec["power"]
    vial.db.reagent_key = "blood"
    vial.db.desc = "A stoppered glass vial filled with thick %s (Tier %d)." % (
        tier.replace("_", " "), spec["power"]
    )
    corpse.db.blood_extracted = True
    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "extract_blood")
    except Exception:
        pass
    return True, "|rYou draw %s from %s.|n" % (spec["name"], corpse.key), vial


# ---------------------------------------------------------------------------
# 2. INSCRIBE LURE (Plant-and-Return Map Juicing + Apex Over-Juice)
# ---------------------------------------------------------------------------

def complete_lure_pop(room_id, blood_power=1):
    room = ObjectDB.objects.filter(id=room_id).first()
    if room is None:
        return []
    room.db.blood_lure_until = 0
    existing = len(_room_hostiles(room))
    room_space = max(0, JUICED_MOB_CAP - existing)
    spawn_count = min(room_space, 2 + int(blood_power or 1))
    spawned = []
    for i in range(spawn_count):
        lvl = 2 + int(blood_power or 1)
        mob = _spawn_juiced_mob(
            room,
            key=random.choice(["blood-frenzied hound", "crimson gutter-stalker", "sanguine scavenger"]),
            level=lvl,
            hp=28 + lvl * 8,
            dmg_min=3 + lvl,
            dmg_max=6 + lvl * 2,
            xp=40 + lvl * 15,
        )
        spawned.append(mob)

    juice_total = increment_room_juice(room)
    if juice_total >= OVERJUICE_APEX_THRESHOLD:
        apex = _spawn_juiced_mob(
            room,
            key="Apex Blood-Warden",
            level=8 + juice_total,
            hp=140 + juice_total * 20,
            dmg_min=10,
            dmg_max=18,
            xp=260,
            is_apex=True,
        )
        spawned.append(apex)
        room.msg_contents(
            "|R[World Memory Over-Juice]|n Repeated blood-juicing has drawn an |wApex Blood-Warden|n into the pack!"
        )
    elif spawned:
        room.msg_contents(
            "|rThe blood-lure graffiti pulses and %d frenzied monsters swarm into the room!|n"
            % len(spawned)
        )
    return spawned


def inscribe_lure(char, delay_seconds=600.0):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err
    room = char.location
    if room is None:
        return False, "You are nowhere."
    vial = _find_blood_vial(char)
    if vial is None:
        return False, "You need an extracted blood vial ('extract blood' on a corpse) to paint lure graffiti."

    power = int(getattr(vial.db, "blood_power", 1) or 1)
    vial_name = vial.key
    vial.delete()

    now = time.time()
    room.db.blood_lure_until = now + float(delay_seconds)
    room.db.blood_lure_caster = char.key
    room.db.blood_lure_power = power

    if delay_seconds and delay_seconds > 0:
        try:
            ev_delay(float(delay_seconds), complete_lure_pop, room.id, power)
        except Exception:
            pass

    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "inscribe_lure")
    except Exception:
        pass

    mins = max(1, int(round(delay_seconds / 60.0)))
    return True, (
        "|rYou paint pulsing blood-lure graffiti across the walls using %s.|n\n"
        "Monsters will converge here in about %d minute(s) (plant-and-return). "
        "Go run another loop and come back with an AoE spell, before another adventurer steals your pack!"
        % (vial_name, mins)
    )


# ---------------------------------------------------------------------------
# 3. BLOOD CURSE (Holy Dread + Paladin Purify Counter)
# ---------------------------------------------------------------------------

def blood_curse(char, duration=300.0):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err
    room = char.location
    if room is None:
        return False, "You are nowhere."
    vial = _find_blood_vial(char)
    if vial is None:
        return False, "You need an extracted blood vial to draw a blood-chalk curse."
    ok_sp, sp_err = _sp_check_and_spend(char, 8)
    if not ok_sp:
        return False, sp_err

    vial.delete()
    room.db.blood_curse_until = time.time() + float(duration)
    room.db.blood_curse_caster = char.key

    # Drive away holy mobs currently in the room
    driven = []
    exits = [o for o in room.contents if getattr(o, "destination", None)]
    for obj in list(room.contents):
        if getattr(obj.db, "is_monster", False):
            name_l = (obj.key or "").lower()
            if any(k in name_l for k in HOLY_KEYWORDS):
                driven.append(obj.key)
                if exits:
                    obj.move_to(exits[0].destination, quiet=True)

    # Warn holy players in the room
    for obj in room.contents:
        if obj is char:
            continue
        try:
            from world import prestige
            cls = (prestige.char_class(obj) or "").strip().lower()
            if cls in HOLY_GUILDS:
                obj.msg(
                    "|R[Holy Dread]|n The blood-chalk curse chills your marrow (-15% combat focus). "
                    "Flee or cast 'purify curse' to shatter the circle!"
                )
        except Exception:
            pass

    extra = ""
    if driven:
        extra = " Holy foes recoil and flee: %s." % ", ".join(driven)
    return True, (
        "|rYou draw a jagged blood-chalk curse across the stone, filling the room with Holy Dread.|n%s"
        % extra
    )


def is_room_blood_cursed(room):
    if room is None:
        return False
    return float(getattr(room.db, "blood_curse_until", 0) or 0) > time.time()


def holy_dread_penalty(char):
    """Return True if char is a holy class standing on blood-cursed ground."""
    if char is None or char.location is None or not is_room_blood_cursed(char.location):
        return False
    try:
        from world import prestige
        cls = (prestige.char_class(char) or "").strip().lower()
        return cls in HOLY_GUILDS
    except Exception:
        return False


def purify_blood_curse(char):
    """Allow a Paladin/Dawnweaver (or ash-and-vinegar pickle) to shatter a blood curse."""
    room = getattr(char, "location", None)
    if room is None or not is_room_blood_cursed(room):
        return False, "There is no active blood-chalk curse here to purify."
    room.db.blood_curse_until = 0
    room.db.blood_curse_caster = None
    room.msg_contents(
        "|Y%s calls down silver-gold flame, burning away the blood-chalk curse and lifting Holy Dread!|n"
        % char.key,
        exclude=[char],
    )
    return True, "|YYou shatter the blood-chalk curse in silver-gold fire! Holy Dread lifts from the room.|n"


# ---------------------------------------------------------------------------
# 4. CORPSE RITE (Demon Ritual, Plant-and-Return or Accelerated)
# ---------------------------------------------------------------------------

def complete_corpse_rite(room_id):
    room = ObjectDB.objects.filter(id=room_id).first()
    if room is None:
        return []
    if not getattr(room.db, "corpse_rite_active", False):
        return []
    room.db.corpse_rite_active = False
    room.db.corpse_rite_until = 0

    corpses = [
        o for o in list(room.contents)
        if getattr(o.db, "is_corpse", False) or "corpse" in (o.key or "").lower()
    ]
    count = max(1, min(4, len(corpses)))
    for c in corpses[:count]:
        c.delete()

    demons = []
    for _ in range(count):
        demon = _spawn_juiced_mob(
            room,
            key="Risen Blood Demon",
            level=6,
            hp=85,
            dmg_min=7,
            dmg_max=13,
            xp=120,
            is_demon=True,
        )
        demons.append(demon)
    room.msg_contents(
        "|RThe blood-chalk circle erupts! %d Risen Blood Demon(s) tear free from the corpses!|n"
        % len(demons)
    )
    return demons


def corpse_rite(char, delay_seconds=180.0):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err
    room = char.location
    if room is None:
        return False, "You are nowhere."
    corpses = [
        o for o in room.contents
        if getattr(o.db, "is_corpse", False) or "corpse" in (o.key or "").lower()
    ]
    if not corpses:
        return False, "You need at least one corpse on the ground to begin a Corpse Rite."
    vial = _find_blood_vial(char)
    if vial is None:
        return False, "You need an extracted blood vial to trace the Corpse Rite circle."
    ok_sp, sp_err = _sp_check_and_spend(char, 10)
    if not ok_sp:
        return False, sp_err

    vial.delete()
    room.db.corpse_rite_active = True
    room.db.corpse_rite_until = time.time() + float(delay_seconds)
    room.db.corpse_rite_caster = char.key

    if delay_seconds and delay_seconds > 0:
        try:
            ev_delay(float(delay_seconds), complete_corpse_rite, room.id)
        except Exception:
            pass

    return True, (
        "|rYou trace a Corpse Rite around %d corpse(s).|n The sigils hiss and drink the air. "
        "Blood Demons will rise in %d seconds (feed a fresh kill or Alchemist catalyst to accelerate!)."
        % (len(corpses), int(delay_seconds))
    )


def accelerate_corpse_rite(room, seconds=60.0):
    """Accelerate an active Corpse Rite in room (on fresh kill or catalyst). Pops immediately if <=0."""
    if room is None or not getattr(room.db, "corpse_rite_active", False):
        return False, []
    until = float(getattr(room.db, "corpse_rite_until", 0) or 0) - float(seconds)
    room.db.corpse_rite_until = until
    if until <= time.time():
        demons = complete_corpse_rite(room.id)
        return True, demons
    room.msg_contents("|rThe Corpse Rite flares brighter, shaving %d seconds off the summoning!|n" % int(seconds))
    return True, []


# ---------------------------------------------------------------------------
# 5 to 11. COMBAT SPELLS & SKILLS
# ---------------------------------------------------------------------------

def crimson_tether(char, target):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err
    if target is None or not getattr(target.db, "is_monster", False):
        return False, "Cast Crimson Tether on a hostile monster."
    ok_sp, sp_err = _sp_check_and_spend(char, 7)
    if not ok_sp:
        return False, sp_err
    char.db.crimson_tether_target_id = target.id
    char.db.crimson_tether_until = time.time() + 45.0
    target.db.crimson_tether_caster_id = char.id
    return True, (
        "|rA taut thread of dark crimson links you to %s (45s): 25%% of incoming damage "
        "redirects to them while siphoning their vitality.|n" % target.key
    )


def apply_tether_redirect(char, incoming_dmg):
    """Redirect 25% of incoming damage to a tethered monster in the same room."""
    until = float(getattr(char.db, "crimson_tether_until", 0) or 0)
    if until <= time.time():
        return incoming_dmg, ""
    tid = getattr(char.db, "crimson_tether_target_id", None)
    if not tid or char.location is None:
        return incoming_dmg, ""
    target = ObjectDB.objects.filter(id=tid).first()
    if target is None or target.location != char.location or int(getattr(target.db, "hp", 0) or 0) <= 0:
        return incoming_dmg, ""
    redirected = max(1, int(round(incoming_dmg * 0.25)))
    reduced = max(1, incoming_dmg - redirected)
    target.db.hp = max(0, int(target.db.hp or 0) - redirected)
    from world import scuffles
    scuffles.record_player_wound(char, target, "blood")
    # Small leech heal
    char.db.hp = min(int(char.db.max_hp or 50), int(char.db.hp or 0) + max(1, redirected // 2))
    return reduced, "|rYour Crimson Tether shifts %d damage onto %s!|n" % (redirected, target.key)


def hemorrhage(char, target):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err
    if target is None or not getattr(target.db, "is_monster", False):
        return False, "Inflict Hemorrhage on a hostile monster."
    ok_sp, sp_err = _sp_check_and_spend(char, 6)
    if not ok_sp:
        return False, sp_err
    stacks = min(5, int(getattr(target.db, "hemorrhage_stacks", 0) or 0) + 1)
    target.db.hemorrhage_stacks = stacks
    target.db.hemorrhage_until = time.time() + 45.0
    dmg = max(2, int(round((5 + stacks * 2) * _spell_power_mult(char))))
    target.db.hp = max(0, int(target.db.hp or 0) - dmg)
    from world import scuffles
    scuffles.record_player_wound(char, target, "blood")
    from world import combat_prose
    if combat_prose.is_stompable_roach(target):
        return True, combat_prose.format_roach_stomp_hit(target, dmg)
    return True, (
        "|rYou rip open %s's veins for %d damage (Hemorrhage x%d: bleeds on every attack or move)!|n"
        % (target.key, dmg, stacks)
    )


def tick_hemorrhage(target):
    """Apply Hemorrhage bleed damage when target attacks or moves. Returns (dmg, msg)."""
    if target is None:
        return 0, ""
    if float(getattr(target.db, "hemorrhage_until", 0) or 0) <= time.time():
        target.db.hemorrhage_stacks = 0
        return 0, ""
    stacks = int(getattr(target.db, "hemorrhage_stacks", 0) or 0)
    if stacks <= 0:
        return 0, ""
    dmg = stacks * 3
    target.db.hp = max(0, int(target.db.hp or 0) - dmg)
    from world import combat_prose
    if combat_prose.is_stompable_roach(target):
        return dmg, combat_prose.format_roach_stomp_hit(target, dmg)
    return dmg, "|r%s's Hemorrhage (x%d) tears open for %d bleed damage!|n" % (target.key, stacks, dmg)


def blood_boil(char):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err, []
    room = char.location
    hostiles = _room_hostiles(room)
    if not hostiles:
        return False, "There are no hostile targets here to boil.", []
    ok_sp, sp_err = _sp_check_and_spend(char, 12)
    if not ok_sp:
        return False, sp_err, []

    mult = _spell_power_mult(char)
    from world import combat_prose
    if all(combat_prose.is_stompable_roach(m) for m in hostiles):
        lines = ["You lift your boot over the cockroaches."]
    else:
        lines = ["|RYou raise your hands and detonate the blood across the room with Blood Boil!|n"]
    hit_results = []
    for mob in hostiles:
        stacks = int(getattr(mob.db, "hemorrhage_stacks", 0) or 0)
        base = random.randint(10, 16) + stacks * 6
        dmg = cap_vs_boss(mob, max(4, int(round(base * mult * own_blood_power_mult(char)))))
        mob.db.hp = max(0, int(mob.db.hp or 0) - dmg)
        from world import scuffles
        scuffles.record_player_wound(char, mob, "blood")
        extra = " (detonated Hemorrhage x%d!)" % stacks if stacks else ""
        if combat_prose.is_stompable_roach(mob):
            lines.append(combat_prose.format_roach_stomp_hit(mob, dmg))
        else:
            lines.append("  |r%s takes %d boiling blood damage%s.|n" % (mob.key, dmg, extra))
        hit_results.append((mob, dmg))
    return True, "\n".join(lines), hit_results


def sanguine_pact(char):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err
    hp = int(getattr(char.db, "hp", 20) or 20)
    max_hp = int(getattr(char.db, "max_hp", 50) or 50)
    sac = max(4, int(round(max_hp * 0.20)))
    if hp <= sac:
        return False, "You lack enough HP to survive a Sanguine Pact."
    char.db.hp = hp - sac
    max_sp = int(getattr(char.db, "max_sp", 40) or 40)
    sp_gain = max(12, sac * 2)
    char.db.sp = min(max_sp, int(getattr(char.db, "sp", 0) or 0) + sp_gain)
    char.db.sanguine_pact_until = time.time() + 60.0
    return True, (
        "|rYou spill %d HP into a Sanguine Pact, surging +%d SP and +30%% spell power for 60s!|n"
        % (sac, sp_gain)
    )


def arterial_lance(char, target):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err, 0
    if target is None or not getattr(target.db, "is_monster", False):
        return False, "Cast Arterial Lance at a hostile monster.", 0
    ok_sp, sp_err = _sp_check_and_spend(char, 8)
    if not ok_sp:
        return False, sp_err, 0

    c_miss = 1.0 - (float(char.db.hp or 1) / max(1.0, float(char.db.max_hp or 50)))
    t_miss = 1.0 - (float(target.db.hp or 1) / max(1.0, float(target.db.max_hp or 50)))
    missing_scale = 1.0 + max(c_miss, t_miss) * 0.85
    dmg = cap_vs_boss(target, max(5, int(round(random.randint(10, 15) * missing_scale * _spell_power_mult(char) * own_blood_power_mult(char)))))
    target.db.hp = max(0, int(target.db.hp or 0) - dmg)
    from world import scuffles
    scuffles.record_player_wound(char, target, "blood")
    from world import combat_prose
    if combat_prose.is_stompable_roach(target):
        return True, combat_prose.format_roach_stomp_hit(target, dmg), dmg
    return True, (
        "|RAn Arterial Lance skewers %s for %d piercing blood damage!|n" % (target.key, dmg)
    ), dmg


def coagulate(char):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err
    ok_sp, sp_err = _sp_check_and_spend(char, 7)
    if not ok_sp:
        return False, sp_err
    char.db.coagulate_until = time.time() + 60.0
    char.db.coagulate_armor = 4
    return True, "|rSpilled blood hardens across your limbs into a Crimson Carapace (+4 armor mitigation for 60s).|n"


def coagulate_armor_bonus(char):
    if char is None:
        return 0
    if float(getattr(char.db, "coagulate_until", 0) or 0) > time.time():
        return int(getattr(char.db, "coagulate_armor", 4) or 4)
    return 0


def _exsanguinate(char, target):
    ok, err = _require_bloodmancer(char)
    if not ok:
        return False, err, None
    if target is None or not getattr(target.db, "is_monster", False):
        return False, "Use Exsanguinate on a hostile monster.", None
    ok_sp, sp_err = _sp_check_and_spend(char, 10)
    if not ok_sp:
        return False, sp_err, None

    hp = int(getattr(target.db, "hp", 1) or 1)
    max_hp = max(1, int(getattr(target.db, "max_hp", 20) or 20))
    bleeding = int(getattr(target.db, "hemorrhage_stacks", 0) or 0) > 0
    execute_ready = (hp / float(max_hp)) <= 0.35 or bleeding
    base = random.randint(24, 34) if execute_ready else random.randint(8, 13)
    dmg = max(5, int(round(base * _spell_power_mult(char))))
    target.db.hp = max(0, hp - dmg)
    from world import scuffles
    scuffles.record_player_wound(char, target, "blood")

    vial = None
    if target.db.hp <= 0:
        # Auto-harvest superior blood vial!
        tier = "abyssal_blood" if int(getattr(target.db, "level", 1) or 1) >= 6 else "veteran_blood"
        spec = BLOOD_TIERS[tier]
        vial = create_object(
            "typeclasses.objects.Object",
            key=spec["name"],
            aliases=list(spec["aliases"]) + [tier],
            location=char,
        )
        vial.db.blood_tier = tier
        vial.db.blood_power = spec["power"]
        vial.db.reagent_key = "blood"
        return True, (
            "|RYou tear the last drops from %s with Exsanguinate (%d damage), executing it and "
            "condensing a superior %s straight into your hand!|n" % (target.key, dmg, spec["name"])
        ), vial
    return True, "|rExsanguinate drains %s for %d damage.|n" % (target.key, dmg), None


def exsanguinate(char, target):
    from world import combat_prose

    roach = target is not None and combat_prose.is_stompable_roach(target)
    before = int(target.db.hp or 0) if roach else 0
    result = _exsanguinate(char, target)
    if roach and result[0]:
        dealt = max(1, before - int(target.db.hp or 0))
        msg = combat_prose.format_roach_stomp_hit(target, dealt)
        if result[2] is not None:
            msg += "\nYou collect %s." % result[2].key
        return True, msg, result[2]
    return result


# ---------------------------------------------------------------------------
# 12. CRIMSON DISTILLATION (Alchemist + Bloodmancer Synergy)
# ---------------------------------------------------------------------------

def crimson_distillation(char):
    vial = _find_blood_vial(char)
    if vial is None:
        return False, "You need an extracted blood vial to distill a Sanguine Elixir.", None
    power = int(getattr(vial.db, "blood_power", 1) or 1)
    vial.delete()
    elixir = create_object(
        "typeclasses.objects.Object",
        key="Sanguine Elixir",
        aliases=["sanguine elixir", "elixir", "blood elixir"],
        location=char,
    )
    elixir.db.is_sanguine_elixir = True
    elixir.db.elixir_power = power
    elixir.db.desc = (
        "A glowing ruby Sanguine Elixir distilled from monster blood. Drinking it grants +40%% "
        "power for 90s, surges your Blood Bar, and makes nearby predators smell you."
    )
    return True, "|rYou distill the blood vial into a potent Sanguine Elixir!|n (Use 'drink sanguine elixir'.)", elixir


def drink_sanguine_elixir(char, elixir):
    if elixir is None:
        return False, "No Sanguine Elixir to drink."
    try:
        from world import evennia_systems as _sysmod

        cds = _sysmod.cooldowns_of(char)
        if not cds.ready("potion_sanguine_elixir"):
            left = int(cds.time_left("potion_sanguine_elixir", use_int=True) or 0)
            return False, "Your veins are still burning from a Sanguine Elixir. Try again in %ds." % max(1, left)
        cds.add("potion_sanguine_elixir", 90)
    except Exception:
        pass
    elixir.delete()
    char.db.sanguine_elixir_until = time.time() + 90.0
    try:
        char.db.blood_bar = min(100, int(getattr(char.db, "blood_bar", 0) or 0) + 45)
    except Exception:
        pass
    return True, (
        "|RYou down the Sanguine Elixir! Liquid fire floods your veins (+40%% power for 90s, "
        "+45 Blood Bar). Nearby predators turn toward your scent!|n"
    )


# ---------------------------------------------------------------------------
# SYSTEM 2: HYDRA POTION (Plant-and-Return Monster Multiplication)
# ---------------------------------------------------------------------------

def complete_hydra_pop(room_id, mob_key, base_level=2, base_hp=30, base_dmin=2, base_dmax=5, base_xp=40):
    room = ObjectDB.objects.filter(id=room_id).first()
    if room is None:
        return []
    room.db.hydra_incubating_until = 0
    spawned = []
    for i in range(3):
        mob = _spawn_juiced_mob(
            room,
            key="mutated %s" % mob_key,
            level=max(1, int(base_level)),
            hp=max(15, int(round(base_hp * 1.15))),
            dmg_min=max(1, int(base_dmin)),
            dmg_max=max(2, int(base_dmax) + 1),
            xp=max(20, int(round(base_xp * 1.25))),
        )
        spawned.append(mob)

    juice_total = increment_room_juice(room)
    if juice_total >= OVERJUICE_APEX_THRESHOLD:
        apex = _spawn_juiced_mob(
            room,
            key="Apex Hydra-Stalker",
            level=max(6, int(base_level) + 4),
            hp=max(120, int(base_hp) * 3),
            dmg_min=max(8, int(base_dmin) + 5),
            dmg_max=max(14, int(base_dmax) + 8),
            xp=max(220, int(base_xp) * 4),
            is_apex=True,
        )
        spawned.append(apex)
        room.msg_contents(
            "|R[World Memory Over-Juice]|n Three mutated %s burst from the Hydra puddle, followed by an |wApex Hydra-Stalker|n!"
            % mob_key
        )
    else:
        room.msg_contents(
            "|gThe Hydra Potion erupts! Three mutated %s crawl out of the puddle, ready for an AoE harvest!|n"
            % mob_key
        )
    return spawned


def pour_hydra_potion(char, potion_obj, corpse_obj, delay_seconds=600.0):
    if char is None or char.location is None:
        return False, "You are nowhere."
    if potion_obj is None:
        return False, "You need a Hydra Potion."
    if corpse_obj is None:
        return False, "Pour the Hydra Potion onto a fallen corpse in the room."

    room = char.location
    mob_key = (
        getattr(corpse_obj.db, "mob_key", None)
        or (corpse_obj.key or "beast").lower().replace("corpse of ", "").replace("the ", "").strip()
    )
    lvl = int(getattr(corpse_obj.db, "mob_level", 2) or 2)
    base_hp = max(20, lvl * 18)
    base_dmin = max(2, lvl + 1)
    base_dmax = max(4, lvl * 2 + 2)
    base_xp = max(30, lvl * 25)

    potion_obj.delete()
    corpse_obj.delete()

    room.db.hydra_incubating_until = time.time() + float(delay_seconds)
    room.db.hydra_mob_key = mob_key

    if delay_seconds and delay_seconds > 0:
        try:
            ev_delay(
                float(delay_seconds),
                complete_hydra_pop,
                room.id,
                mob_key,
                lvl,
                base_hp,
                base_dmin,
                base_dmax,
                base_xp,
            )
        except Exception:
            pass

    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "pour_hydra_potion")
    except Exception:
        pass

    mins = max(1, int(round(delay_seconds / 60.0)))
    return True, (
        "|gYou pour the Hydra Potion over the corpse of %s.|n The remains dissolve into a bubbling "
        "three-lobed cocoon. Return in about %d minute(s) to find three mutated copies waiting for an AoE clear!"
        % (mob_key, mins)
    )


def room_bloodmancer_lines(room, colored=True):
    """Return active Bloodmancer/Hydra room lines for 'look'."""
    if room is None:
        return []
    now = time.time()
    out = []
    if float(getattr(room.db, "blood_lure_until", 0) or 0) > now:
        rem = int(float(room.db.blood_lure_until) - now)
        line = "[Blood Lure] Fresh crimson graffiti pulses on the stones (%ds until monsters converge)." % rem
        out.append("|r%s|n" % line if colored else line)
    if is_room_blood_cursed(room):
        line = "[Blood Curse] Jagged blood-chalk sigils radiate Holy Dread across this room."
        out.append("|R%s|n" % line if colored else line)
    if getattr(room.db, "corpse_rite_active", False):
        rem = max(0, int(float(getattr(room.db, "corpse_rite_until", 0) or 0) - now))
        line = "[Corpse Rite] A hissing blood circle surrounds the fallen (%ds until Blood Demons rise)." % rem
        out.append("|R%s|n" % line if colored else line)
    if float(getattr(room.db, "hydra_incubating_until", 0) or 0) > now:
        rem = int(float(room.db.hydra_incubating_until) - now)
        mkey = getattr(room.db, "hydra_mob_key", "monster")
        line = "[Hydra Cocoon] A bubbling three-lobed Hydra cocoon pulses on the floor (%s, %ds)." % (mkey, rem)
        out.append("|g%s|n" % line if colored else line)
    return out
