"""
HOLM Necromancer sub-branch skills and spells (Ossuary):
Bone Mage, Necroscope, Voodooist, Dreadlord, Embalmer, Scourge,
Stygian Sorcerer, Blood Brother and Lords of Undeath.

Calls into world.necromancer ONLY through its existing public functions
and never modifies the core necromancer or necro_upkeep modules.
"""

import random

from evennia.contrib.game_systems.cooldowns import CooldownHandler

OSSUARY_GUILD = "Ossuary"

# ------------------------------------------------------------------ prose pool (20+ lines, no dashes, no color)
NECRO_SUB_LINES = (
    "Cold ash settles over the room like patient snow.",
    "Dry bone clicks in quiet agreement.",
    "The grave does not hurry, and neither do you.",
    "A thin draft smells of cellar dust and old iron.",
    "Something pale answers from the far side of the veil.",
    "Your fingers chill until the chant catches.",
    "The dead are poor company, yet remarkably punctual.",
    "A grey thread pulls tight between corpse and caster.",
    "Marrow remembers what the living try to forget.",
    "You speak softly, and the shadows lean in.",
    "The air tastes faintly of salt and burial linen.",
    "An unseen ledger marks another borrowed breath.",
    "Even the dust on the floor seems to stand at attention.",
    "A hollow rattle echoes once and goes still.",
    "Death is mostly paperwork, once you learn the forms.",
    "Cold focus binds loose bone to stubborn will.",
    "A faint chill crawls up the target's spine.",
    "The Ossuary approves of tidy work.",
    "Old quiet settles over fresh wounds.",
    "Nothing stays buried forever if you ask properly.",
)


def _pick(pool, rng=None):
    return (rng or random).choice(pool)


def _sk(desc, style="passive", aliases=None):
    return {
        "kind": "skill",
        "origin": "main",
        "style": style,
        "cost": 0,
        "desc": desc,
        "aliases": list(aliases or []),
    }


def _sp(desc, cost, style, low, high, chant, flourish, aliases=None, element="unholy"):
    return {
        "kind": "spell",
        "origin": "main",
        "style": style,
        "cost": cost,
        "low": low,
        "high": high,
        "chant": chant,
        "flourish": flourish,
        "element": element,
        "desc": desc,
        "aliases": list(aliases or []),
    }


def _cd(char):
    return CooldownHandler(char, db_attribute="necro_sub_cooldowns")


def _check_cd(char, key, seconds):
    cd = _cd(char)
    left = cd.time_left(key, use_int=True)
    if left and left > 0:
        return False, "You must wait %d more seconds before using %s." % (left, key)
    cd.add(key, seconds)
    return True, ""


# ------------------------------------------------------------------ All 9 Necromancer sub-branch abilities
NECRO_SUB_ABILITIES = {
    # ---- Bone Mage
    "circle of protection": _sp("Raise a bone-bound circle that softens incoming blows.", 12, "ward", 0, 0, "circulus ossium", "Pale bone sigils ring your boots."),
    "osteology": _sk("Osteology. Stronger bone spells and skeletal minions."),
    "minion control": _sk("Minion control. Steadier command over your undead host."),
    "animate skeletal warrior": _sp("Raise a skeletal warrior from a fresh corpse.", 14, "utility", 0, 0, "surgo bellator", "Ribs and iron pull themselves upright."),
    "animate skeletal mage": _sp("Raise a bone archer or skeletal caster from a corpse.", 16, "utility", 0, 0, "surgo arcus", "Dry knuckles close around pale shafts."),
    "summon vultures": _sp("Call a carrion flock across every foe in the room.", 18, "aoe", 17, 27, "vultures venite", "Dark wings crowd the ceiling and stoop."),
    "regeneration pile": _sp("Burn a corpse into restorative mire for you and your undead.", 14, "heal", 0, 0, "acervus vitae", "Borrowed marrow knits your host."),
    "disjoint bones": _sp("Snap a foe's joints apart, dealing damage and weakening it.", 18, "attack", 22, 34, "luxo ossa", "Every joint in the target pops out of line."),
    # ---- Necroscope
    "dead speak": _sk("Dead speak. Clearer counsel from shades and corpses."),
    "speak with rogue": _sp("Consult a rogue shade for precision and keen senses.", 10, "buff", 0, 0, "loquor furi", "A dry whisper points out every gap in armor."),
    "speak with warrior": _sp("Consult a warrior shade for martial vigor and poise.", 10, "buff", 0, 0, "loquor militi", "An old soldier's cadence steadies your guard."),
    "lethargy of ash": _sp("Store a minion in ash or drag a foe into grave lethargy.", 12, "attack", 8, 14, "torpor cineris", "Heavy grey stillness settles over the target.", aliases=["lethargy of shirija"]),
    "recall minion": _sp("Call a stored undead servant back to your side.", 10, "utility", 0, 0, "revoco servum", "Cold dust gathers into a familiar shape."),
    "return to limbo": _sp("Dismiss an undead servant back into quiet limbo.", 6, "utility", 0, 0, "reddo limbo", "The servant bows once and thins to smoke."),
    "speak with priest": _sp("Consult a priest shade for mending and magic warding.", 12, "heal", 0, 0, "loquor sacerdoti", "A calm grave murmur closes torn skin."),
    "speak with magi": _sp("Consult a mage shade for sharper spells and focus.", 12, "buff", 0, 0, "loquor mago", "Sharp dead insight brightens your chants."),
    "hands of the dead": _sp("Cold hands claw up from the floor under every foe.", 22, "aoe", 22, 34, "manus mortuorum", "Grey fingers break through the flagstones."),
    # ---- Voodooist
    "summon carrion crawlers": _sp("Loose carrion crawlers that chew through a foe's guard.", 15, "attack", 16, 26, "vermes venite", "Pale crawlers spill across the stones."),
    "rotting limbs": _sp("Rot a foe's limbs so its strikes lose weight.", 16, "attack", 16, 24, "putresco artus", "Dark mottling spreads down its arms."),
    "minion information": _sp("Inspect the state, health and upgrades of your undead.", 4, "utility", 0, 0, "nosco servos", "You tally every bone under your command."),
    "combine corpses": _sp("Merge two corpses in the room into one stronger vessel.", 12, "utility", 0, 0, "iungo cadavera", "Two fallen bodies knit into one grim frame."),
    "voodoo curse": _sp("Lay a heavy voodoo curse that weakens and exposes a foe.", 18, "attack", 14, 22, "maledictio nigra", "A dark pinprick lands where it hurts most."),
    "strengthen immunity": _sp("Harden yourself and your undead against blight and magic.", 14, "ward", 0, 0, "firmo corpus", "A dry grave film seals out poison and chill."),
    "vampiric touch": _sp("Drain a foe's vitality with a freezing touch.", 16, "drain", 20, 30, "tactus sanguinis", "Cold fingers draw warmth straight from its chest."),
    "animate zombie": _sp("Raise a tough ghoul or zombie from a corpse.", 16, "utility", 0, 0, "surgo cadaver", "Stiff limbs haul themselves upright."),
    "voodooism": _sk("Voodooism. Stronger curses, decay and carrion magic."),
    # ---- Dreadlord
    "anatomy": _sk("Anatomy. Sharper vital strikes and stronger abominations."),
    "animate abomination": _sp("Raise a stitched abomination tank from a corpse.", 22, "utility", 0, 0, "surgo monstrum", "Heavy stitched muscle lurches upright."),
    # ---- Embalmer
    "mastery of mummification": _sk("Mastery of mummification. Longer preservation and tougher mummies."),
    "animate mummy": _sp("Raise a wrapped mummy guardian from a corpse.", 22, "utility", 0, 0, "surgo mumia", "Dry linen tightens around tireless bone."),
    # ---- Scourge
    "repair undead": _sk("Patch torn bone and sinew on an undead servant.", style="active"),
    "mould body": _sk("Upgrade and reshape an undead servant's frame.", style="active"),
    "scourge endurance": _sp("Harden yourself and your undead against incoming blows.", 14, "ward", 0, 0, "torokaha", "A grim resilience stiffens your host.", aliases=["torokaha"]),
    "scourge ward": _sp("Wrap yourself and your undead in a scourge barrier.", 15, "ward", 0, 0, "parenga", "Grey sigils turn aside stray blows.", aliases=["parenga"]),
    "ethereal bonding": _sp("Bind your focus to your undead host for shared power.", 16, "buff", 0, 0, "vinculum aethereum", "Pale threads link your pulse to your servants."),
    "bond preference": _sk("Set your ethereal bond stance: offense, defense or sustain.", style="active"),
    "scourge blast": _sp("Drive a dark gale of scourge force into a foe.", 18, "attack", 22, 34, "pupuhi", "A sharp black gust slams into the target.", aliases=["pupuhi"]),
    "scourge vitality": _sp("Restore vitality across yourself and every active minion.", 18, "heal", 0, 0, "tauoranga", "Dark vigor runs through bone and flesh alike.", aliases=["tauoranga"]),
    "scourge might": _sp("Empower yourself and your undead to hit harder.", 16, "buff", 0, 0, "kaha o tinana", "Cold strength floods every limb.", aliases=["kaha o tinana"]),
    "scourge intellect": _sp("Sharpen spell power and recover focus.", 16, "buff", 0, 0, "roro", "Your mind clears to a cold, razor edge.", aliases=["roro"]),
    "scourge frenzy": _sp("Unleash a room-wide scourge roar and battle frenzy.", 24, "aoe", 26, 38, "tumatarau", "A bleak war-cry shakes the stones.", aliases=["tumatarau"]),
    # ---- Stygian Sorcerer
    "mind power": _sk("Mind power. Deeper necromantic and stygian spell damage."),
    "animate wraith": _sp("Raise a wraith from a corpse.", 24, "utility", 0, 0, "surgo spectrum", "A pale wraith uncoils from the remains."),
    # ---- Blood Brother
    "animate vampire": _sp("Raise a vampire thrall from a corpse.", 26, "utility", 0, 0, "surgo vampyrus", "Crimson eyes open in the cold dark."),
    "hematology": _sk("Hematology. Stronger life drain and blood recovery."),
    # ---- Lords of Undeath
    "bone fusion": _sp("Fuse bone fragments to fortify yourself and your undead.", 20, "ward", 0, 0, "fusio ossium", "Splintered bone plates lock over your guard."),
    "consume brain": _sp("Consume a corpse's mind for spell points and spell power.", 10, "utility", 0, 0, "edo cerebrum", "Borrowed thought floods back into your head."),
    "mind fusion": _sp("Channel your undead host into a room-wide psychic blast.", 28, "aoe", 30, 44, "fusio mentis", "Every cold mind you command strikes as one."),
    "consume flesh": _sp("Consume a corpse to mend yourself and your undead.", 10, "heal", 0, 0, "edo carnem", "Stolen flesh knits your wounds shut."),
    "consume muscle tissue": _sp("Consume a corpse's sinew for a surge of raw power.", 10, "buff", 0, 0, "edo nervos", "Cold borrowed strength coils in your arms."),
    "lich transformation": _sp("Attempt the final rite of lichdom.", 30, "utility", 0, 0, "fiat lich", "Your heartbeat slows and prepares to stop."),
    "lich status": _sk("Inspect your lich transformation state and bonuses.", style="active"),
}

# IoM unlock order mapped cleanly across Ossuary guild levels 1..20
OSSUARY_SUB_PLAN = [
    ("circle of protection", 3),
    ("osteology", 3),
    ("minion control", 4),
    ("animate skeletal warrior", 4),
    ("dead speak", 5),
    ("speak with rogue", 5),
    ("animate skeletal mage", 6),
    ("summon carrion crawlers", 6),
    ("speak with warrior", 7),
    ("summon vultures", 7),
    ("rotting limbs", 8),
    ("regeneration pile", 8),
    ("disjoint bones", 9),
    ("lethargy of ash", 9),
    ("recall minion", 9),
    ("return to limbo", 10),
    ("minion information", 10),
    ("speak with priest", 10),
    ("combine corpses", 11),
    ("voodoo curse", 11),
    ("strengthen immunity", 11),
    ("speak with magi", 12),
    ("hands of the dead", 12),
    ("vampiric touch", 12),
    ("animate zombie", 13),
    ("voodooism", 13),
    ("repair undead", 13),
    ("scourge endurance", 14),
    ("mould body", 14),
    ("anatomy", 14),
    ("animate abomination", 15),
    ("scourge ward", 15),
    ("mastery of mummification", 15),
    ("animate mummy", 16),
    ("ethereal bonding", 16),
    ("bond preference", 16),
    ("scourge blast", 16),
    ("scourge vitality", 17),
    ("mind power", 17),
    ("scourge might", 17),
    ("animate wraith", 17),
    ("scourge intellect", 18),
    ("scourge frenzy", 18),
    ("animate vampire", 18),
    ("hematology", 18),
    ("bone fusion", 19),
    ("consume brain", 19),
    ("mind fusion", 19),
    ("consume flesh", 19),
    ("consume muscle tissue", 20),
    ("lich transformation", 20),
    ("lich status", 20),
]

EXISTING_OSSUARY_LEVELS = {
    "spellcraft": 1, "spark": 1, "siphon life": 2, "magic dart": 3,
    "corpse burst": 4, "harm body": 5, "mind rend": 6, "mind sponge": 7,
    "bone ward": 8, "energy field": 9, "grave rites": 10, "magic blast": 11,
    "quick chant": 12, "mana drain": 13, "mind blast": 14, "bone storm": 15,
    "corpse explosion": 16, "mind surge": 17, "soul harvest": 18,
    "death rites": 19, "plague of the crypt": 20,
}


def ordered_ossuary_plan():
    """Return Ossuary ability plan keeping all existing levels intact plus sub-branches in IoM order."""
    out = []
    seen = set()
    for ab, lvl in EXISTING_OSSUARY_LEVELS.items():
        out.append((ab, lvl))
        seen.add(ab)
    for ab, lvl in OSSUARY_SUB_PLAN:
        if ab not in seen:
            out.append((ab, lvl))
            seen.add(ab)
    order = {ab: i for i, (ab, _l) in enumerate(out)}
    out.sort(key=lambda x: (x[1], order[x[0]]))
    return out


def register_into(guilds_mod):
    for key, spec in NECRO_SUB_ABILITIES.items():
        if key not in guilds_mod.ALL_ABILITIES:
            guilds_mod.ALL_ABILITIES[key] = dict(spec)
        if key not in guilds_mod.ALL_ABILITY_ORDER:
            guilds_mod.ALL_ABILITY_ORDER.append(key)
        for al in spec.get("aliases", []):
            guilds_mod.ABILITY_ALIASES.setdefault(al.lower(), key)
    gdata = guilds_mod.GUILDS.get(OSSUARY_GUILD)
    if gdata:
        skills = gdata.setdefault("skills", [])
        for ab, _lvl in OSSUARY_SUB_PLAN:
            if ab not in skills:
                skills.append(ab)


# ------------------------------------------------------------------ Power & defense multipliers
def necro_power_mult(char, key):
    from world import heathen_witch_unraveler as HWU

    mult = 1.0
    if HWU.knows(char, "osteology") and ("bone" in key or "skeletal" in key):
        mult += 0.12 * HWU.mastery(char, "osteology") / 100.0
    if HWU.knows(char, "voodooism") and ("voodoo" in key or "rotting" in key or "carrion" in key):
        mult += 0.12 * HWU.mastery(char, "voodooism") / 100.0
    if HWU.knows(char, "mind power"):
        mult += 0.12 * HWU.mastery(char, "mind power") / 100.0
    if HWU.knows(char, "anatomy"):
        mult += 0.08 * HWU.mastery(char, "anatomy") / 100.0
    if HWU.knows(char, "dead speak") and ("speak" in key or "hands of the dead" in key):
        mult += 0.10 * HWU.mastery(char, "dead speak") / 100.0
    for mkey, bonus in (
        ("shade_rogue", 0.12),
        ("shade_warrior", 0.15),
        ("shade_magi", 0.16),
        ("ethereal_bonding", 0.15),
        ("scourge_might", 0.16),
        ("scourge_intellect", 0.16),
        ("scourge_frenzy", 0.18),
        ("consumed_brain", 0.14),
        ("consumed_muscle", 0.18),
    ):
        if HWU.get_mark(char, mkey):
            mult += bonus
    return mult


def necro_damage_taken_mult(char):
    from world import heathen_witch_unraveler as HWU

    mult = 1.0
    for mkey, default_dr in (
        ("circle_of_protection", 0.16),
        ("shade_warrior", 0.10),
        ("shade_priest", 0.12),
        ("strengthen_immunity", 0.18),
        ("scourge_endurance", 0.14),
        ("scourge_ward", 0.16),
        ("bone_fusion", 0.18),
    ):
        m = HWU.get_mark(char, mkey)
        if m:
            mult *= 1.0 - float(m.get("dr", default_dr))
    return max(0.45, mult)


# ------------------------------------------------------------------ Active skill commands
def use_active_skill(char, skill_key, target_text=""):
    from world import heathen_witch_unraveler as HWU, necromancer as nec

    if not HWU.knows(char, skill_key):
        return False, "You have not learned %s." % skill_key

    if skill_key == "repair undead":
        return nec.repair(char, target_text)

    if skill_key == "mould body":
        return nec.upgrade(char, target_text)

    if skill_key == "bond preference":
        pref = (target_text or "").strip().lower()
        if pref not in ("offense", "defense", "sustain"):
            cur = getattr(char.db, "scourge_bond_pref", "offense")
            return True, "Bond preference is '%s'. Choose: offense, defense, or sustain." % cur
        char.db.scourge_bond_pref = pref
        return True, "Your ethereal bond preference is now set to %s." % pref

    if skill_key == "lich status":
        if nec.is_lich(char):
            return True, "Lich status: active (+%d%% necromantic spell power)." % int(round(nec.LICH_SPELL_BONUS * 100))
        return True, "Lich status: mortal. Reach level %d to attempt lich transformation." % int(nec.LICH_CHAR_LEVEL)

    return False, "Nothing happens."


# ------------------------------------------------------------------ Spell dispatch
def _heal_minions(char, frac=0.25):
    from world import necromancer as nec

    healed = 0
    try:
        for m in nec.owned_active(char):
            mhp = int(getattr(m.db, "max_hp", 100) or 100)
            m.db.hp = min(mhp, int(getattr(m.db, "hp", mhp) or mhp) + max(10, int(mhp * frac)))
            healed += 1
    except Exception:
        pass
    return healed


def handle_spell(char, key, spec, target_text):
    """Handle all Necromancer sub-branch spells. Returns True if handled."""
    from world import combat_control, heathen_witch_unraveler as HWU, necromancer as nec

    if key not in NECRO_SUB_ABILITIES:
        return False

    # ---- Raise minion bridges -> world.necromancer.raise_minion
    raise_map = {
        "animate skeletal warrior": "skeleton warrior",
        "animate skeletal mage": "bone archer",
        "animate zombie": "ghoul",
        "animate abomination": "abomination",
        "animate mummy": "mummy",
        "animate wraith": "wraith",
        "animate vampire": "vampire",
    }
    if key in raise_map:
        if not HWU._pay(char, key, spec):
            return True
        ok, msg = nec.raise_minion(char, raise_map[key], target_text)
        char.msg(msg)
        return True

    # ---- Minion management bridges -> world.necromancer
    if key == "recall minion":
        if not HWU._pay(char, key, spec):
            return True
        ok, msg = nec.recall(char, target_text)
        char.msg(msg)
        return True

    if key == "return to limbo":
        if not HWU._pay(char, key, spec):
            return True
        ok, msg = nec.release(char, target_text)
        char.msg(msg)
        return True

    if key == "minion information":
        if not HWU._pay(char, key, spec):
            return True
        char.msg(nec.minions_text(char))
        return True

    if key == "lich transformation":
        if not HWU._pay(char, key, spec):
            return True
        ok, msg = nec.lichdom(char)
        char.msg(msg)
        return True

    if key == "lethargy of ash":
        # If target_text matches an owned minion, store it via nec.store; else debuff monster!
        if target_text and nec.find_record(char, target_text) is not None:
            if not HWU._pay(char, key, spec):
                return True
            ok, msg = nec.store(char, target_text)
            char.msg(msg)
            return True
        target, err = HWU.find_monster(char, target_text)
        if target is None:
            char.msg(err)
            return True
        if not HWU._pay(char, key, spec):
            return True
        dmg = int(HWU.caster_power(char, key, 10) * necro_power_mult(char, key))
        HWU.deal(char, target, dmg, key)
        if int(target.db.hp or 0) > 0:
            HWU.set_mark(target, "lethargy", 45, weaken=0.18)
            char.msg("%s slows under a grey ash lethargy (-18%% damage)." % HWU._name(target))
        return True

    # ---- Corpse craft & consume spells
    if key == "combine corpses":
        corpses = nec.room_corpses(char)
        if len(corpses) < 2:
            char.msg("You need at least two corpses here to combine.")
            return True
        if not HWU._pay(char, key, spec):
            return True
        primary, secondary = corpses[0], corpses[1]
        lvl1 = nec.corpse_level(primary)
        lvl2 = nec.corpse_level(secondary)
        new_lvl = lvl1 + max(2, lvl2 // 2)
        primary.db.mob_level = new_lvl
        primary.db.level = new_lvl
        nec.consume_corpse(secondary)
        char.msg("Two corpses knit into one stronger vessel (L%d)." % int(new_lvl))
        return True

    if key in ("regeneration pile", "consume brain", "consume flesh", "consume muscle tissue"):
        corpse = nec.find_corpse(char, target_text)
        if corpse is None:
            char.msg("There is no corpse here to consume.")
            return True
        if not HWU._pay(char, key, spec):
            return True
        nec.consume_corpse(corpse)
        mhp = int(getattr(char.db, "max_hp", 100) or 100)
        msp = int(getattr(char.db, "max_sp", 60) or 60)
        if key == "regeneration pile":
            char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(15, mhp // 4))
            cnt = _heal_minions(char, 0.35)
            char.msg("The corpse dissolves into restorative mire. You and %d servant(s) mend." % cnt)
        elif key == "consume brain":
            gain = max(15, int(msp * 0.35))
            char.db.sp = min(msp, int(getattr(char.db, "sp", 0) or 0) + gain)
            HWU.set_mark(char, "consumed_brain", 180)
            char.msg("Borrowed thought floods back (+%d SP, +14%% spell power for 3 min)." % gain)
        elif key == "consume flesh":
            char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(20, int(mhp * 0.35)))
            cnt = _heal_minions(char, 0.30)
            char.msg("Stolen flesh knits your wounds and %d servant(s)." % cnt)
        else:
            HWU.set_mark(char, "consumed_muscle", 180)
            char.msg("Cold borrowed strength coils in your arms (+18%% damage for 3 min).")
        return True

    # ---- Wards, heals, shade counsels, scourge buffs
    ward_specs = {
        "circle of protection": ("circle_of_protection", 240, 0.16, "Pale bone sigils ring your boots (-16% damage taken)."),
        "strengthen immunity": ("strengthen_immunity", 240, 0.18, "A dry grave film hardens your immunity (-18% damage taken)."),
        "scourge endurance": ("scourge_endurance", 240, 0.14, "Grim endurance stiffens you and your host (-14% damage taken)."),
        "scourge ward": ("scourge_ward", 240, 0.16, "Grey scourge sigils turn aside blows (-16% damage taken)."),
        "bone fusion": ("bone_fusion", 300, 0.18, "Splintered bone plates lock over your guard (-18% damage taken)."),
    }
    if key in ward_specs:
        mkey, dur, dr, msg = ward_specs[key]
        if not HWU._pay(char, key, spec):
            return True
        HWU.set_mark(char, mkey, dur, dr=dr)
        if key == "bone fusion":
            _heal_minions(char, 0.20)
        char.msg(msg)
        return True

    if key == "scourge vitality":
        if not HWU._pay(char, key, spec):
            return True
        mhp = int(getattr(char.db, "max_hp", 100) or 100)
        char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(15, int(mhp * 0.22)))
        cnt = _heal_minions(char, 0.25)
        char.msg("Dark vigor mends you and %d active servant(s)." % cnt)
        return True

    if key in ("speak with rogue", "speak with warrior", "speak with priest", "speak with magi",
               "ethereal bonding", "scourge might", "scourge intellect"):
        if not HWU._pay(char, key, spec):
            return True
        mkey = {
            "speak with rogue": "shade_rogue",
            "speak with warrior": "shade_warrior",
            "speak with priest": "shade_priest",
            "speak with magi": "shade_magi",
            "ethereal bonding": "ethereal_bonding",
            "scourge might": "scourge_might",
            "scourge intellect": "scourge_intellect",
        }[key]
        HWU.set_mark(char, mkey, 240)
        if key == "speak with priest":
            mhp = int(getattr(char.db, "max_hp", 100) or 100)
            char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(12, int(mhp * 0.18)))
        if key in ("speak with magi", "scourge intellect"):
            msp = int(getattr(char.db, "max_sp", 60) or 60)
            char.db.sp = min(msp, int(getattr(char.db, "sp", 0) or 0) + max(8, int(msp * 0.14)))
        char.msg("%s %s" % (_pick(NECRO_SUB_LINES), NECRO_SUB_ABILITIES[key]["flourish"]))
        return True

    # ---- AoE spells
    if key in ("summon vultures", "hands of the dead", "scourge frenzy", "mind fusion"):
        foes = HWU._monsters(char)
        if not foes:
            char.msg("There is no monster here.")
            return True
        if not HWU._pay(char, key, spec):
            return True
        base = {"summon vultures": 19, "hands of the dead": 24, "scourge frenzy": 28, "mind fusion": 32}[key]
        mult = necro_power_mult(char, key)
        if key == "summon vultures" and nec.room_corpses(char):
            mult *= 1.25
        if key == "mind fusion":
            mult *= 1.0 + 0.05 * len(nec.owned_active(char))
        for foe in list(foes):
            dmg = int(HWU.caster_power(char, key, base) * 0.78 * mult)
            HWU.deal(char, foe, dmg, key)
            if key == "hands of the dead" and int(foe.db.hp or 0) > 0:
                HWU.set_mark(foe, "grasping_dead", 40, weaken=0.15)
                if random.random() < 0.25:
                    combat_control.apply_stun(foe, rounds=1, attacker=char)
        if key == "scourge frenzy":
            HWU.set_mark(char, "scourge_frenzy", 60)
        return True

    # ---- Single-target attacks & drains
    target, err = HWU.find_monster(char, target_text)
    if target is None:
        char.msg(err)
        return True
    if not HWU._pay(char, key, spec):
        return True
    base = {
        "disjoint bones": 24,
        "summon carrion crawlers": 18,
        "rotting limbs": 18,
        "voodoo curse": 16,
        "vampiric touch": 22,
        "scourge blast": 24,
    }.get(key, 20)
    dmg = int(HWU.caster_power(char, key, base) * necro_power_mult(char, key))
    dealt = HWU.deal(char, target, dmg, key)
    if int(target.db.hp or 0) > 0:
        if key == "disjoint bones":
            HWU.set_mark(target, "disjointed", 45, weaken=0.15)
        elif key == "summon carrion crawlers":
            HWU.set_mark(target, "carrion_bite", 45, vuln=0.12)
        elif key == "rotting limbs":
            HWU.set_mark(target, "rotting_limbs", 60, weaken=0.18)
        elif key == "voodoo curse":
            HWU.set_mark(target, "voodoo_curse", 60, vuln=0.18, weaken=0.12)
    if key == "vampiric touch":
        frac = 0.50 + (0.15 * HWU.mastery(char, "hematology") / 100.0 if HWU.knows(char, "hematology") else 0.0)
        mhp = int(getattr(char.db, "max_hp", 100) or 100)
        char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(8, int(dealt * frac)))
    return True
