
"""
Way of Steel depth for HOLM (31 Dec 2026).

Way of Steel is stored as Ironbound. Its tree, modelled on the Islands of
Myth Warrior tree:

  Way of Steel (guild levels 1 to 20)
    Oathknight            Knight: offense, dual weapons, extra hits
    Bulwark of the Crown  Defender of the Crown: shields, party protection
    Bloodreaver           Berserker: pain resistance, crits, heavy stun
    Paladin               holy fighter, modelled on the Templar
      Steel Dancer   swords: parry and riposte, extra hits
      Spearbreaker   spears: reach, first strike, bleeding
      Wildlander     axes cleave, maces and hammers stun
      Lashwarden     whips: immobilize and weaken
      Aegis Master   shields: parry and protect the party
      Crown Sovereign  capstone, any weapon

Branch progress lives in char.db.steel_paths ({branch key: level}), so no
stored guild key changes and every existing character keeps working.
Branch skills are learned automatically when the branch level reaches them,
in the Islands of Myth listed order (skill_order.md), including levels that
grant two skills at once.

Stances use Evennia's buffs contrib, cooldowns use the cooldowns contrib.
Stun stays percentage based and goes through combat_control.apply_stun, so
the existing diminishing returns and post-stun immunity apply.

No em dashes or en dashes.
"""

from __future__ import annotations

import random

BASE = "Ironbound"
BASE_DISPLAY = "Way of Steel"
PALADIN = "Paladin"

BRANCH_OPEN_GL = 20
FIRST_MAX = 10
SPEC_MAX = 10
CAP_MAX = 8
SECOND_BRANCH_REQ = 5

FIRST_COST_BASE = 40
SPEC_COST_BASE = 55
CAP_COST_BASE = 110


def _b(name, iom, tier, parent, mx, role, skills, aliases=()):
    return {
        "name": name, "iom": iom, "tier": tier, "parent": parent,
        "max": mx, "role": role, "skills": skills, "aliases": list(aliases),
    }


BRANCHES = {
    "oathknight": _b(
        "Oathknight", "Knight", 2, None, FIRST_MAX,
        "offense, dual weapons and extra hits",
        [(2, "biofeedback"), (4, "strike"), (5, "multiweapons"),
         (6, "whirlwind attack"), (8, "counter dodge"),
         (9, "enhance striking"), (10, "weaponmaster")],
        ["knight", "oath knight"]),
    "bulwark": _b(
        "Bulwark of the Crown", "Defender of the Crown", 2, None, FIRST_MAX,
        "shields, parries and party protection",
        [(1, "weapon skill shield"), (3, "unbalancing blow"), (4, "shield parry"),
         (5, "motion control"), (6, "riposte"), (7, "willpower"),
         (10, "shield deflection"), (10, "defensive stance")],
        ["bulwark", "defender", "defender of the crown"]),
    "bloodreaver": _b(
        "Bloodreaver", "Berserker", 2, None, FIRST_MAX,
        "pain resistance, criticals and heavy stun",
        [(1, "resist pain"), (2, "biofeedback"), (4, "strike"), (4, "body control"),
         (6, "fevered strength"), (7, "ignore pain"), (9, "enhance striking"),
         (10, "berserker rage"), (10, "berserker stance")],
        ["berserker"]),
    "paladin": _b(
        "Paladin", "Templar", 2, None, FIRST_MAX,
        "holy fighter: lay hands, consecrated arms, bane of undead",
        [(1, "tanking"), (1, "attack"), (1, "weapon skill blunt"),
         (3, "weapon skill slashing"), (4, "lay hands"), (5, "doublehit"),
         (6, "shield parry"), (6, "templar rituals"), (6, "consecrate weapon"),
         (8, "consecrate shield"), (10, "faith of the crusader")],
        ["templar", "holy"]),
    "steel_dancer": _b(
        "Steel Dancer", "Blade Dancer", 3, "oathknight", SPEC_MAX,
        "swords: parry, riposte and extra hits",
        [(1, "bladed fury"), (3, "devastating attack"), (4, "endowment of the gods"),
         (5, "advanced whirlwind attack"), (6, "blade dance"), (6, "master of the dance"),
         (7, "singing blade"), (7, "arc of elegance"), (8, "slashing weapons mastery"),
         (8, "cry of the berserker")],
        ["blade dancer", "steeldancer", "boring old fighter", "boring old fighters"]),
    "spearbreaker": _b(
        "Spearbreaker", "Thruster", 3, "oathknight", SPEC_MAX,
        "spears: reach, first strike and bleeding",
        [(2, "impale"), (3, "devastating attack"), (4, "endowment of the gods"),
         (5, "sharpen weapon"), (6, "advanced whirlwind attack"),
         (7, "piercing weapons mastery"), (7, "spearwind thrust"),
         (8, "spot weak point"), (8, "cry of the berserker"), (10, "wrist flick")],
        ["thruster"]),
    "wildlander": _b(
        "Wildlander", "Barbarian", 3, "bloodreaver", SPEC_MAX,
        "axes cleave, maces and hammers stun",
        [(2, "deathblow"), (3, "endowment of the gods"), (4, "devastating attack"),
         (5, "advanced whirlwind attack"), (6, "stunning blow"), (6, "bloodlust"),
         (7, "whirlwind strike"), (8, "blunt weapons mastery"), (8, "cry of the berserker")],
        ["barbarian"]),
    "lashwarden": _b(
        "Lashwarden", "Flogger", 3, "bloodreaver", SPEC_MAX,
        "whips: immobilize and weaken",
        [(1, "lacerate"), (2, "immobilize"), (3, "devastating attack"),
         (4, "endowment of the gods"), (5, "whipping weapons mastery"),
         (6, "advanced whirlwind attack"), (7, "lash of dominion"),
         (8, "lightning whip"), (8, "cry of the berserker"), (10, "entangle")],
        ["flogger"]),
    "aegis_master": _b(
        "Aegis Master", "Shield Master", 3, "bulwark", SPEC_MAX,
        "shields: parry, bash and protect the party",
        [(1, "willpower"), (2, "fighting instinct"), (3, "endowment of the gods"),
         (5, "weapon parry"), (6, "advanced parry"), (6, "enhanced deflection"),
         (7, "double bash"), (8, "shield fighting"), (8, "defenders warcry")],
        ["aegis", "shield master"]),
    "crown_sovereign": _b(
        "Crown Sovereign", "Champion of the Crown", 4, None, CAP_MAX,
        "capstone: any weapon, harder criticals, stun and magic resistance",
        [(2, "crippling blow"), (3, "strike weakness"), (4, "weapon maneuvers"),
         (5, "stun resistance"), (6, "charge"), (6, "champion lore"),
         (8, "champion trance")],
        ["champion", "champion of the crown", "sovereign"]),
}

FIRST_BRANCHES = ("oathknight", "bulwark", "bloodreaver", "paladin")
CORE_FIRST = ("oathknight", "bulwark", "bloodreaver")
SPECIALTIES = ("steel_dancer", "spearbreaker", "wildlander", "lashwarden", "aegis_master")
CAPSTONE = "crown_sovereign"

BASE_ORDER = [
    (1, "attack"), (1, "tanking"), (2, "weapon skill blunt"), (3, "flesh of stone"),
    (4, "honor of the gods"), (5, "weapon skill piercing"), (6, "punch"),
    (8, "weapon skill slashing"), (10, "essence eye"), (10, "weapon skill whipping"),
    (11, "forearm bash"), (14, "doublehit"), (15, "kick"), (17, "dodge"),
    (19, "stun"), (20, "unarmed combat"),
]

SKILL_DESC = {
    "tanking": "Hold the front of the party so physical blows land on you.",
    "weapon skill blunt": "Trained blows with maces, hammers and clubs.",
    "weapon skill piercing": "Trained thrusts with spears and piercing arms.",
    "weapon skill slashing": "Trained cuts with swords and axes.",
    "weapon skill whipping": "Trained lashes with whips and chains.",
    "weapon skill shield": "Use the shield as a weapon: bash and shove.",
    "flesh of stone": "Skin hardens briefly and softens incoming blows.",
    "honor of the gods": "Wounds close a little faster between blows.",
    "punch": "A plain punch for when steel is out of reach.",
    "forearm bash": "A forearm driven into the foe's guard.",
    "kick": "A heavy boot to the knee or belly.",
    "essence eye": "Sense when a skill is about to land.",
    "doublehit": "A chance of a second strike in the same round.",
    "dodge": "Slip aside from blows, harder under a heavy load.",
    "stun": "A chance to leave a foe senseless for a round.",
    "unarmed combat": "Fight well with empty hands.",
    "biofeedback": "Steady breath knits small wounds over a few rounds.",
    "strike": "A committed strike that lands harder than a normal blow.",
    "multiweapons": "Fight with a weapon in each hand.",
    "whirlwind attack": "A spinning follow up that adds another hit.",
    "counter dodge": "Turn a foe's dodge against it.",
    "enhance striking": "Every weapon hit lands a little harder.",
    "weaponmaster": "Better base hits and harder criticals.",
    "unbalancing blow": "A shield driven blow that spoils the foe's footing.",
    "shield parry": "Catch blows on the shield.",
    "motion control": "Move sooner and waste less effort.",
    "riposte": "Strike back right after a parry.",
    "willpower": "Sometimes shake off the aftereffects of a stun.",
    "shield deflection": "Turn aside part of ranged and magic attacks.",
    "defensive stance": "Unlocks the defensive stance: deal and take less damage.",
    "resist pain": "Pain dulls and blows hurt less.",
    "body control": "Strengthens the other Bloodreaver arts.",
    "ignore pain": "For a short while most physical pain is ignored.",
    "berserker rage": "Fury adds extra hits.",
    "berserker stance": "Unlocks the aggressive stance: more criticals, weaker guard.",
    "lay hands": "Spend endurance to heal yourself or a party member.",
    "templar rituals": "Holy rites that steady consecrated arms.",
    "consecrate weapon": "Bless your weapon; it burns undead and demons.",
    "consecrate shield": "Bless your shield against dark blows.",
    "faith of the crusader": "Faith that hardens the holy fighter.",
    "deathblow": "A crushing blow. Never kills outright; it adds heavy damage.",
    "endowment of the gods": "Basic hits restore more endurance.",
    "devastating attack": "Critical hits land even harder.",
    "advanced whirlwind attack": "Another extra hit in the spin.",
    "stunning blow": "A blunt blow with a higher stun chance.",
    "bloodlust": "Power for bludgeons and axes.",
    "whirlwind strike": "A blunt sweep that hits every foe in the room.",
    "blunt weapons mastery": "Mastery of maces, hammers and axes.",
    "cry of the berserker": "Party warcry in the aggressive stance: party criticals.",
    "bladed fury": "A furious flurry of sword cuts.",
    "master of the dance": "Longer and stronger blade arts.",
    "singing blade": "A long lasting boost to sword work.",
    "arc of elegance": "A graceful sword arc that cuts every foe nearby.",
    "slashing weapons mastery": "Mastery of swords and slashing arms.",
    "impale": "A deep spear thrust.",
    "sharpen weapon": "A long lasting edge on the spear.",
    "piercing weapons mastery": "Mastery of spears and piercing arms.",
    "spearwind thrust": "A sweeping thrust that reaches several foes.",
    "spot weak point": "Find the gap in hide, scale or armor.",
    "wrist flick": "A twist of the spear leaves a bleeding wound.",
    "lacerate": "A whip cut that tears.",
    "immobilize": "Wrap the legs and hold the foe for a round.",
    "whipping weapons mastery": "Mastery of whips.",
    "lash of dominion": "A wide lash that strikes every foe nearby.",
    "lightning whip": "A long lasting boost to whip work.",
    "entangle": "Bind the arms and weaken the foe's fighting.",
    "fighting instinct": "Dodge better and suffer fewer enemy criticals.",
    "weapon parry": "Parry with the weapon itself.",
    "advanced parry": "Parry more often.",
    "enhanced deflection": "Deflect more ranged and magic attacks.",
    "double bash": "Two shield bashes in one motion.",
    "shield fighting": "The shield hits harder.",
    "defenders warcry": "Party warcry in the defensive stance: party health.",
    "crippling blow": "Critical hits cripple and hit harder.",
    "strike weakness": "Critical hits come more often.",
    "weapon maneuvers": "Any weapon, much more damage.",
    "stun resistance": "Stuns on you end sooner.",
    "charge": "A fight opener with very high damage.",
    "champion lore": "Improves the Crown Sovereign arts.",
    "champion trance": "Variable partial resistance to magic.",
}


def register_abilities(guilds_mod=None):
    """Add branch skills to the ability catalogue (idempotent)."""
    if guilds_mod is None:
        from world import guilds as guilds_mod
    names = set(SKILL_DESC)
    for spec in BRANCHES.values():
        for _lvl, sk in spec["skills"]:
            names.add(sk)
    for name in sorted(names):
        if name in guilds_mod.ALL_ABILITIES:
            continue
        entry = {"kind": "skill", "origin": "branch", "style": "passive", "cost": 0,
                 "power": 1.0, "desc": SKILL_DESC.get(name, name.capitalize() + ".")}
        guilds_mod.ABILITIES.setdefault(name, dict(entry))
        guilds_mod.ALL_ABILITIES[name] = dict(entry)
        if name not in guilds_mod.ALL_ABILITY_ORDER:
            guilds_mod.ALL_ABILITY_ORDER.append(name)
        guilds_mod.ABILITY_ALIASES.setdefault(name.replace(" ", "_"), name)


def _guilds_of(char):
    out = []
    db = getattr(char, "db", None)
    if db is None:
        return out
    for attr in ("char_class", "guild"):
        v = getattr(db, attr, None)
        if v:
            out.append(str(v))
    for g in list(getattr(db, "main_guilds", None) or []):
        out.append(str(g))
    return out


def is_steel(char):
    """Member of Way of Steel (stored Ironbound) or its Paladin branch."""
    names = {g.strip().lower() for g in _guilds_of(char)}
    return bool(names & {"ironbound", "way of steel", "warrior", "paladin"})


def is_paladin(char):
    return any(g.strip().lower() == "paladin" for g in _guilds_of(char))


def base_guild_level(char):
    try:
        from world import guild_menu as GM
        best = 0
        for g in (BASE, PALADIN):
            if GM.member_of(char, g):
                best = max(best, int(GM.guild_level_of(char, g)))
        if best:
            return best
    except Exception:
        pass
    return max(1, int(getattr(char.db, "guild_level", 1) or 1))


def paths(char):
    raw = getattr(char.db, "steel_paths", None)
    if isinstance(raw, dict) or hasattr(raw, "items"):
        return {str(k): int(v or 0) for k, v in dict(raw).items() if k in BRANCHES}
    return {}


def branch_level(char, key):
    lvl = paths(char).get(key, 0)
    # A Paladin character is on the holy branch from the start.
    if key == "paladin" and lvl <= 0 and is_paladin(char):
        return max(1, min(FIRST_MAX, base_guild_level(char) // 2))
    return lvl


def resolve_branch(text):
    t = " ".join(str(text or "").lower().replace("_", " ").split())
    if not t:
        return None
    for key, spec in BRANCHES.items():
        names = [key.replace("_", " "), spec["name"].lower(), spec["iom"].lower()] + spec["aliases"]
        if t in names:
            return key
    for key, spec in BRANCHES.items():
        names = [key.replace("_", " "), spec["name"].lower()] + spec["aliases"]
        if any(n.startswith(t) for n in names):
            return key
    return None


def has_skill(char, skill):
    for key, spec in BRANCHES.items():
        lvl = branch_level(char, key)
        if lvl <= 0:
            continue
        for need, sk in spec["skills"]:
            if sk == skill and need <= lvl:
                return True
    if is_steel(char) and any(s == skill for _l, s in BASE_ORDER):
        need = min(l for l, s in BASE_ORDER if s == skill)
        return base_guild_level(char) >= need
    return False


def join_check(char, key):
    """None if char may join the branch, else a refusal line."""
    if key not in BRANCHES:
        return "No such branch. Type branch to see the paths."
    if not is_steel(char):
        return "Only followers of the Way of Steel walk these paths."
    data = paths(char)
    if data.get(key, 0) > 0 or (key == "paladin" and is_paladin(char)):
        return "You already walk the path of %s." % BRANCHES[key]["name"]
    spec = BRANCHES[key]
    if spec["tier"] == 2:
        gl = base_guild_level(char)
        if gl < BRANCH_OPEN_GL:
            return "%s opens at Guild Level %d in the Way of Steel (you are %d)." % (
                spec["name"], BRANCH_OPEN_GL, gl)
        return None
    if spec["tier"] == 3:
        parent = spec["parent"]
        if branch_level(char, parent) < FIRST_MAX and not (
                parent == "oathknight" and branch_level(char, "paladin") >= FIRST_MAX):
            return "%s needs %s at level %d." % (spec["name"], BRANCHES[parent]["name"], FIRST_MAX)
        others = [b for b in FIRST_BRANCHES if b != parent]
        if not any(branch_level(char, b) >= SECOND_BRANCH_REQ for b in others):
            return "%s also needs %d levels in another first branch." % (spec["name"], SECOND_BRANCH_REQ)
        return None
    missing = [BRANCHES[b]["name"] for b in CORE_FIRST if branch_level(char, b) < FIRST_MAX]
    if missing:
        return "Crown Sovereign needs all three first branches at level %d. Missing: %s." % (
            FIRST_MAX, ", ".join(missing))
    if not any(branch_level(char, s) >= SECOND_BRANCH_REQ for s in SPECIALTIES):
        return "Crown Sovereign needs %d levels in a weapon specialty." % SECOND_BRANCH_REQ
    return None


def join_branch(char, key):
    if key not in BRANCHES:
        key = resolve_branch(key)
    why = join_check(char, key)
    if why:
        return why
    data = paths(char)
    data[key] = 1
    char.db.steel_paths = dict(data)
    spec = BRANCHES[key]
    fresh = [sk for lvl, sk in spec["skills"] if lvl <= 1]
    msg = "You take up the path of %s: %s." % (spec["name"], spec["role"])
    if fresh:
        msg += "\nYou learn: %s." % ", ".join(fresh)
    if key == "steel_dancer":
        from world.guild_display import ZENA_LINES
        msg += "\n" + ZENA_LINES[0]
    return msg


def advance_cost(key, next_level):
    from world.canonical_levels import guild_xp_for_level
    tier = BRANCHES[key]["tier"]
    base = {2: FIRST_COST_BASE, 3: SPEC_COST_BASE, 4: CAP_COST_BASE}[tier]
    return int(guild_xp_for_level(base + int(next_level)))


def advance_branch(char, key):
    if key not in BRANCHES:
        key = resolve_branch(key)
    if key not in BRANCHES:
        return "No such branch. Type branch to see the paths."
    data = paths(char)
    cur = data.get(key, 0)
    spec = BRANCHES[key]
    if cur <= 0:
        if key == "paladin" and is_paladin(char):
            cur = branch_level(char, key)
        else:
            return "You have not joined %s. Use: branch join %s" % (spec["name"], spec["name"])
    if cur >= spec["max"]:
        return "%s is already at its highest level, %d." % (spec["name"], spec["max"])
    if spec["tier"] == 4:
        done = sum(1 for s in SPECIALTIES if branch_level(char, s) >= 8)
        allowed = min(CAP_MAX, 2 + 2 * done)
        if cur + 1 > allowed:
            return "Crown Sovereign level %d needs %d weapon specialties at level 8 (you have %d)." % (
                cur + 1, min(3, done + 1), done)
    nxt = cur + 1
    need = advance_cost(key, nxt)
    xp = int(char.db.xp or 0)
    if xp < need:
        return "You need %d more experience to reach %s level %d." % (need - xp, spec["name"], nxt)
    char.db.xp = xp - need
    data[key] = nxt
    char.db.steel_paths = dict(data)
    fresh = [sk for lvl, sk in spec["skills"] if lvl == nxt]
    msg = "%s reaches level %d (%d experience spent, %d left)." % (spec["name"], nxt, need, int(char.db.xp))
    if fresh:
        msg += "\n|cYou learn: %s.|n" % ", ".join(fresh)
    return msg


def tree_text(char=None):
    lines = ["Way of Steel paths", ""]
    groups = (("First branches", FIRST_BRANCHES), ("Weapon specialties", SPECIALTIES),
              ("Capstone", (CAPSTONE,)))
    for title, keys in groups:
        lines.append(title + ":")
        for key in keys:
            spec = BRANCHES[key]
            lvl = branch_level(char, key) if char is not None else 0
            state = ("level %d/%d" % (lvl, spec["max"])) if lvl else "not joined"
            lines.append("  %s (%s)" % (spec["name"], state))
            lines.append("    %s" % spec["role"])
        lines.append("")
    lines.append("branch join <name>")
    lines.append("branch advance <name>")
    lines.append("branch skills <name>")
    lines.append("stance aggressive|defensive|balanced")
    return "\n".join(lines)


def branch_skills_text(key):
    spec = BRANCHES[key]
    lines = ["%s skills, in learning order:" % spec["name"]]
    by_lvl = {}
    for lvl, sk in spec["skills"]:
        by_lvl.setdefault(lvl, []).append(sk)
    for lvl in sorted(by_lvl):
        lines.append("  Level %d: %s" % (lvl, ", ".join(by_lvl[lvl])))
    if key == "steel_dancer":
        from world.guild_display import ZENA_LINES
        lines.extend(["", ZENA_LINES[1]])
    return "\n".join(lines)


def weapon_family(char):
    """sword, axe, mace, spear, whip, staff or unarmed for the main hand."""
    for obj in getattr(char, "contents", []) or []:
        if not getattr(obj.db, "wielded", False):
            continue
        text = " ".join([
            str(getattr(obj.db, "weapon_type", "") or ""),
            str(getattr(obj.db, "family", "") or ""),
            str(obj.key or ""),
        ]).lower()
        if any(w in text for w in ("whip", "lash", "scourge")):
            return "whip"
        if any(w in text for w in ("spear", "lance", "pike", "halberd", "trident")):
            return "spear"
        if any(w in text for w in ("axe", "hatchet")):
            return "axe"
        if any(w in text for w in ("mace", "hammer", "club", "maul", "flail", "bludgeon", "morningstar")):
            return "mace"
        if "staff" in text:
            return "staff"
        return "sword"
    return "unarmed"


def wielded_count(char):
    return sum(1 for o in getattr(char, "contents", []) or [] if getattr(o.db, "wielded", False))


def has_shield(char):
    for o in getattr(char, "contents", []) or []:
        slot = str(getattr(o.db, "worn_slot", "") or "").lower()
        name = str(o.key or "").lower()
        if ("shield" in name or "buckler" in name) and (slot or getattr(o.db, "wielded", False)):
            return True
        if slot in ("offhand", "shield"):
            return True
    return False


def specialty_active(char):
    """The specialty whose weapon is in hand, or None. Crown Sovereign uses any."""
    fam = weapon_family(char)
    want = {
        "sword": "steel_dancer", "spear": "spearbreaker", "axe": "wildlander",
        "mace": "wildlander", "staff": "wildlander", "whip": "lashwarden",
    }.get(fam)
    if want and branch_level(char, want) > 0:
        return want
    if has_shield(char) and branch_level(char, "aegis_master") > 0:
        return "aegis_master"
    return None


STANCES = ("balanced", "aggressive", "defensive")


def stance(char):
    s = str(getattr(char.db, "steel_stance", "") or "balanced").lower()
    return s if s in STANCES else "balanced"


def _sync_stance_buff(char, name):
    try:
        from evennia.contrib.rpg.buffs import BaseBuff, BuffHandler
        handler = getattr(char, "buffs", None)
        if not isinstance(handler, BuffHandler):
            handler = BuffHandler(char)
        for key in ("steel_aggressive", "steel_defensive"):
            try:
                if handler.has(key):
                    handler.remove(key)
            except Exception:
                pass
        if name in ("aggressive", "defensive"):
            cls = type("SteelStanceBuff", (BaseBuff,), {
                "key": "steel_" + name, "name": name.capitalize() + " stance",
                "flavor": "", "duration": 0, "persistent": True})
            handler.add(cls)
    except Exception:
        pass


def set_stance(char, name):
    name = str(name or "").lower().strip()
    alias = {"fury": "aggressive", "berserker": "aggressive", "attack": "aggressive",
             "guard": "defensive", "defend": "defensive", "defense": "defensive",
             "normal": "balanced", "none": "balanced"}
    name = alias.get(name, name)
    if name not in STANCES:
        return None
    if name == "aggressive" and not (has_skill(char, "berserker stance") or branch_level(char, CAPSTONE) >= 1):
        return "The aggressive stance is taught with Berserker stance (Bloodreaver level 10)."
    if name == "defensive" and not (has_skill(char, "defensive stance") or branch_level(char, CAPSTONE) >= 1):
        return "The defensive stance is taught with Defensive stance (Bulwark of the Crown level 10)."
    char.db.steel_stance = name
    _sync_stance_buff(char, name)
    return {
        "aggressive": "You settle into the aggressive stance. Your guard opens and your blows come harder.",
        "defensive": "You settle into the defensive stance. You give ground in damage to keep your footing.",
        "balanced": "You return to a balanced stance.",
    }[name]


def stance_damage_mult(char):
    return {"aggressive": 1.15, "defensive": 0.85}.get(stance(char), 1.0)


def stance_taken_mult(char):
    return {"aggressive": 1.12, "defensive": 0.85}.get(stance(char), 1.0)


def parry_mult(char):
    """Aggressive trades parry away, defensive buys it."""
    if not is_steel(char):
        return 1.0
    m = {"aggressive": 0.5, "defensive": 1.5}.get(stance(char), 1.0)
    if has_shield(char):
        if has_skill(char, "shield parry"):
            m *= 1.15
        if branch_level(char, "aegis_master") > 0:
            if has_skill(char, "weapon parry"):
                m *= 1.1
            if has_skill(char, "advanced parry"):
                m *= 1.1
    if specialty_active(char) == "steel_dancer":
        m *= 1.2
    return m


def _pick(pool, rng=None):
    return (rng or random).choice(pool)


RIPOSTE_LINES = (
    "You turn the parry into a reply, and the reply is rude.",
    "The blade slides off yours and comes back with an opinion.",
    "You parry, then answer before the question is finished.",
    "Steel meets steel, and yours leaves the meeting early.",
    "Your parry opens a door. You walk through it with the point.",
    "The counter arrives while the first blow is still apologizing.",
    "You let the attack pass and send a bill after it.",
    "A neat parry, followed by a less neat thrust.",
    "Your wrist turns once, and the foe regrets the whole exchange.",
    "The riposte is brief, accurate, and poorly received.",
    "You catch the blow and return it with interest.",
    "Parry, step, cut. The lesson takes three beats.",
    "The foe swings at where you were. You answer from where you are.",
    "Your guard holds, then bites.",
    "A polite deflection, an impolite follow up.",
    "You borrow the foe's momentum and spend it at once.",
    "The answering cut lands with the calm of a clerk.",
    "Steel rings twice. The second ring belongs to you.",
    "You parry high and reply low, which nobody enjoys but you.",
    "The counterstroke is delivered without comment.",
    "Your blade returns along the same road, faster.",
    "One parry, one riposte, and a drop in enthusiasm.",
)

SWORD_LINES = (
    "The sword moves like it has somewhere better to be.",
    "A clean cut, delivered with professional boredom.",
    "The edge draws a line the foe would rather not read.",
    "Your blade writes a short, sharp sentence.",
    "The sword dances, and the partner is not consulted.",
    "A bright arc, then a quieter one.",
    "The cut is elegant. The result is not.",
    "Your sword finds the gap between bravado and armor.",
    "Steel sings, briefly, and the foe does not applaud.",
    "The blade passes through with the manners of a tax collector.",
    "A second cut follows the first like a footnote.",
    "Your sword finishes the stroke it started last round.",
    "The edge arrives before the sound of it.",
    "A measured slash, measured in the foe's discomfort.",
    "The sword turns, and so does the fight.",
    "You cut once for practice and once because it worked.",
    "The blade leaves a neat record of its visit.",
    "Your sword is quick, and not especially kind.",
    "A slash, a pause, and a second thought made of steel.",
    "The foe blocks the obvious cut and meets the other one.",
    "Your blade keeps its rhythm while the foe loses theirs.",
    "The sword closes the distance and the argument.",
)

SPEAR_LINES = (
    "The spear arrives before the foe has finished deciding.",
    "You strike first, from a distance the foe thought was safe.",
    "The point reaches out and introduces itself.",
    "A long thrust, delivered from a short conversation away.",
    "The spear keeps its distance and takes yours.",
    "Your point finds flesh and stays long enough to be remembered.",
    "The thrust is straight, patient, and unkind.",
    "Reach wins again, as it usually does.",
    "The spear taps a hole and then widens it.",
    "You open the fight before the foe opens its guard.",
    "A neat puncture, followed by a slow red leak.",
    "The point slides in like a key in a lock.",
    "Your spear keeps the foe at the end of its patience.",
    "The first strike belongs to the longer weapon.",
    "Blood follows the spear back out.",
    "The thrust lands where the armor forgot to be.",
    "You plant the point and let the foe walk into the rest.",
    "A spear does not argue. It measures.",
    "The wound is small and surprisingly committed to bleeding.",
    "Your spear writes in a thin red hand.",
    "The point darts in, and the foe learns about reach.",
    "A long arm of ash and iron settles the opening.",
)

AXE_LINES = (
    "The axe bites, and keeps going into the next problem.",
    "Your axe cleaves through with the patience of a woodcutter.",
    "The swing carries past the first foe and into the second.",
    "An axe does not stop just because something was in the way.",
    "The cleave splits more than it was aimed at.",
    "Your axe takes the direct route through the crowd.",
    "Wood, bone, and whatever stood behind them.",
    "The axe lands like a falling door.",
    "One swing, two complaints.",
    "The cleave is wide, and the room notices.",
    "Your axe finishes one argument and starts another.",
    "The blade goes through and introduces itself next door.",
    "A heavy chop, shared generously.",
    "The axe does not believe in single targets.",
    "Your swing leaves a gap where a foe was standing proud.",
    "The cleave continues out of sheer momentum.",
    "Iron bites deep and drags the blow onward.",
    "The axe makes one cut and two wounds.",
    "Your axe treats the crowd as one large log.",
    "A broad stroke, and the neighbors feel it.",
    "The cleave lands with a sound like splitting timber.",
    "Your axe is not subtle, and does not need to be.",
)

MACE_LINES = (
    "The mace lands, and the foe forgets what it was doing.",
    "A dull crack, followed by a thoughtful silence.",
    "Your mace rings the foe's skull like a slow bell.",
    "The hammer falls and the foe's plans fall with it.",
    "Blunt force, applied with conviction.",
    "The mace does not cut. It persuades.",
    "A heavy knock, and the foe sways like a bad door.",
    "Your blow leaves the foe counting lights that are not there.",
    "The mace arrives with the weight of a small verdict.",
    "Bone considers the matter and declines to comment.",
    "The foe blinks, slowly, and not in the right order.",
    "Your hammer teaches a short lesson in gravity.",
    "A solid hit, and the foe's knees hold a meeting.",
    "The mace thumps, and the fight pauses to think.",
    "Your blow rattles something important loose.",
    "The foe staggers, looking for the floor's permission.",
    "Iron meets skull, and skull loses the debate.",
    "A blunt argument, won on weight.",
    "The mace lands and the world tilts for someone.",
    "Your hammer makes a point without needing an edge.",
    "The foe's eyes take a moment to find each other.",
    "A heavy thud, and a brief holiday from consciousness.",
)

WHIP_LINES = (
    "The whip curls around a leg and stays for a moment.",
    "Your lash snaps, and the foe's feet forget their orders.",
    "The whip wraps, tugs, and leaves the foe off balance.",
    "A crack, a coil, and a stumble.",
    "The lash finds an ankle and makes it a prisoner.",
    "Your whip writes a loop around the foe's stride.",
    "The foe tries to step forward and finds the step taken.",
    "Leather snaps, and the legs stop speaking to each other.",
    "The whip binds, and the foe reconsiders movement.",
    "Your lash cuts a line and ties a knot.",
    "A thin crack, and a sudden interest in standing still.",
    "The whip coils like a patient snake.",
    "Your lash steals the foe's next step.",
    "The foe pulls free, slower than it hoped.",
    "A wrap of leather, and the charge goes nowhere.",
    "The whip snaps across the arms and the guard sags.",
    "Your lash leaves a welt and a hesitation.",
    "The coil tightens, and the foe's swing loses its nerve.",
    "Leather sings once, and the foe listens unwillingly.",
    "Your whip turns a rush into a shuffle.",
    "The lash catches, holds, and lets go too late.",
    "A crack of leather, and the foe's footing files a complaint.",
)

SHIELD_LINES = (
    "The shield takes the blow and gives nothing back but noise.",
    "Your shield turns the strike aside like a bored doorman.",
    "Wood and iron hold, and the foe's arm rings.",
    "The shield answers the blow with a dull refusal.",
    "You set the shield and let the attack tire itself.",
    "The blow lands on the shield and stays there.",
    "Your shield is a wall with opinions.",
    "The strike slides off, looking for somewhere else to be.",
    "A solid block, and the party behind you breathes.",
    "Your shield catches the blow meant for someone smaller.",
    "The shield holds the line, as it was hired to.",
    "Iron meets iron, and yours was ready.",
    "You take the hit on the shield and keep your feet.",
    "The foe strikes the shield and learns about patience.",
    "Your shield turns danger into a bruise on the paint.",
    "The blow is caught, weighed, and dismissed.",
    "Your shield stands where the party would rather not.",
    "A heavy block, delivered without drama.",
    "The shield absorbs the insult and keeps the line.",
    "You brace, and the attack breaks on the rim.",
    "Your shield makes a dull sound and a firm point.",
    "The party stays whole behind the shield.",
)

HOLY_LINES = (
    "The blessed steel burns with a light the dead dislike.",
    "Your consecrated weapon hisses against unholy flesh.",
    "Holy light runs down the blade and into the wound.",
    "The undead recoils from a weapon that remembers dawn.",
    "Your blow carries a prayer, and the prayer has edges.",
    "Consecrated iron bites, and the grave gives ground.",
    "A pale glow follows the strike into dead flesh.",
    "The blessing does its work without raising its voice.",
    "Your weapon flares, and something old flinches.",
    "Holy fire, small and exact, settles in the cut.",
    "The light is brief, and the undead is briefer for it.",
    "Your oath rides the blow.",
    "Dawn colored light spills from the wound.",
    "The consecrated edge finds the darkness and objects.",
    "A quiet radiance, and a loud result.",
    "Your strike smells faintly of incense and scorched bone.",
    "The blessing holds, and the dead thing smokes.",
    "Holy steel meets unholy patience and wins.",
    "The light does not shout. It simply burns.",
    "Your weapon remembers its blessing at the right moment.",
    "A clean holy burn, left where the blow landed.",
    "The grave goods of the foe object to your faith.",
)

PROSE_POOLS = {
    "riposte": RIPOSTE_LINES, "sword": SWORD_LINES, "spear": SPEAR_LINES,
    "axe": AXE_LINES, "mace": MACE_LINES, "whip": WHIP_LINES,
    "shield": SHIELD_LINES, "holy": HOLY_LINES,
}


def _is_undead(target):
    try:
        from world import achievements
        if achievements.undead_species(target):
            return True
    except Exception:
        pass
    if getattr(getattr(target, "db", None), "risen_undead", False):
        return True
    name = str(getattr(target, "key", "") or "").lower()
    return any(w in name for w in ("demon", "devil", "fiend"))


def _is_mob(obj):
    try:
        from world import combat
        return combat.is_monster(obj)
    except Exception:
        return bool(getattr(obj.db, "is_monster", False))


def outgoing_mult(char, target=None):
    if not is_steel(char):
        return 1.0
    m = stance_damage_mult(char)
    if has_skill(char, "enhance striking"):
        m *= 1.05
    if has_skill(char, "weaponmaster"):
        m *= 1.05
    if has_skill(char, "fevered strength"):
        m *= 1.05
    if branch_level(char, CAPSTONE) >= 4:
        m *= 1.15
    spec = specialty_active(char)
    if spec == "wildlander" and has_skill(char, "bloodlust"):
        m *= 1.08
    if spec == "wildlander" and has_skill(char, "blunt weapons mastery"):
        m *= 1.06
    if spec == "steel_dancer" and has_skill(char, "slashing weapons mastery"):
        m *= 1.06
    if spec == "spearbreaker" and has_skill(char, "piercing weapons mastery"):
        m *= 1.06
    if spec == "spearbreaker" and has_skill(char, "sharpen weapon"):
        m *= 1.04
    if spec == "lashwarden" and has_skill(char, "whipping weapons mastery"):
        m *= 1.06
    if branch_level(char, "oathknight") > 0 and wielded_count(char) >= 2 and has_skill(char, "multiweapons"):
        m *= 1.08
    if target is not None and is_paladin(char) and _is_undead(target):
        if has_skill(char, "consecrate weapon") or base_guild_level(char) >= 8:
            m *= 1.25
    return m


def crit_bonus(char):
    if not is_steel(char):
        return 0.0
    b = 0.0
    if stance(char) == "aggressive":
        b += 0.10
        if branch_level(char, "bloodreaver") > 0:
            b += 0.05
    if has_skill(char, "weaponmaster"):
        b += 0.03
    if has_skill(char, "strike weakness"):
        b += 0.05
    return b


def crit_damage_mult(char):
    if not is_steel(char):
        return 1.0
    m = 1.0
    if has_skill(char, "devastating attack"):
        m *= 1.15
    if has_skill(char, "crippling blow"):
        m *= 1.15
    return m


def extra_swing_chance(char):
    if not is_steel(char):
        return 0.0
    c = 0.0
    if has_skill(char, "doublehit"):
        c += 0.15
    if has_skill(char, "whirlwind attack"):
        c += 0.12
    if has_skill(char, "advanced whirlwind attack"):
        c += 0.10
    if has_skill(char, "berserker rage"):
        c += 0.12
    if specialty_active(char) == "steel_dancer":
        c += 0.10
        if has_skill(char, "bladed fury"):
            c += 0.05
    if branch_level(char, "oathknight") > 0 and wielded_count(char) >= 2 and has_skill(char, "multiweapons"):
        c += 0.20
    return min(0.75, c)


def incoming_mult(char, magic=False):
    if not is_steel(char):
        return 1.0
    m = stance_taken_mult(char)
    if has_skill(char, "resist pain"):
        m *= 1.0 - (0.12 if has_skill(char, "body control") else 0.08)
    if has_skill(char, "flesh of stone"):
        m *= 0.97
    if has_shield(char) and branch_level(char, "bulwark") > 0:
        m *= 0.95
    if has_shield(char) and has_skill(char, "shield fighting"):
        m *= 0.95
    if magic:
        if has_skill(char, "shield deflection") and has_shield(char):
            m *= 0.90
        if has_skill(char, "enhanced deflection"):
            m *= 0.92
        if has_skill(char, "champion trance"):
            m *= 1.0 - random.uniform(0.05, 0.25)
    return max(0.4, m)


def restore_endurance(char, hits):
    """Basic hits restore a little endurance. Returns EP restored."""
    if hits <= 0 or not is_steel(char):
        return 0
    mx = int(getattr(char.db, "max_ep", 0) or 0)
    if mx <= 0:
        return 0
    if getattr(char.db, "ep", None) is None:
        char.db.ep = mx
    ep = int(char.db.ep or 0)
    if ep >= mx:
        return 0
    per = max(1, int(round(mx * 0.015)))
    if has_skill(char, "endowment of the gods"):
        per = int(round(per * 1.5))
    if has_skill(char, "honor of the gods"):
        per += 1
    gain = min(mx - ep, per * int(hits))
    char.db.ep = ep + gain
    return gain


def _stun(char, target, chance, rng=None):
    """Percentage stun through combat_control so DR and immunity apply."""
    roller = rng or random
    if roller.random() >= max(0.0, min(0.6, chance)):
        return ""
    try:
        from world import combat_control
        res = combat_control.apply_stun(target, rounds=1, is_crit=False, attacker=char)
        return res.get("line") or ""
    except Exception:
        return ""


def after_hit(char, target, dmg, crit=False, first_round=False, rng=None):
    """Specialty effects after a landed basic hit. Returns extra lines."""
    lines = []
    if not is_steel(char) or target is None or int(getattr(target.db, "hp", 0) or 0) <= 0:
        return lines
    roller = rng or random
    spec = specialty_active(char)
    fam = weapon_family(char)
    champ = branch_level(char, CAPSTONE) > 0

    if spec == "spearbreaker" or (champ and fam == "spear"):
        if first_round and (has_skill(char, "impale") or champ):
            bonus = max(1, int(round(dmg * 0.5)))
            target.db.hp = int(target.db.hp) - bonus
            lines.append("%s (+%d)" % (_pick(SPEAR_LINES, roller), bonus))
        bleed_chance = 0.25 if has_skill(char, "wrist flick") else 0.12
        if has_skill(char, "spot weak point"):
            bleed_chance += 0.05
        if int(getattr(target.db, "hp", 0) or 0) > 0 and roller.random() < bleed_chance:
            target.ndb.steel_bleed_rounds = 3
            target.ndb.steel_bleed_dmg = max(1, int(round(dmg * 0.2)))
            target.ndb.steel_bleed_owner = char
            lines.append(_pick(SPEAR_LINES, roller))

    if spec == "wildlander" or (champ and fam in ("axe", "mace", "staff")):
        if fam == "axe" and roller.random() < 0.30:
            room = getattr(char, "location", None)
            others = [o for o in (room.contents if room else [])
                      if o is not target and o is not char
                      and int(getattr(o.db, "hp", 0) or 0) > 0 and _is_mob(o)]
            if others:
                victim = roller.choice(others)
                cd = max(1, int(round(dmg * 0.5)))
                victim.db.hp = int(victim.db.hp) - cd
                lines.append("%s (%s, %d)" % (_pick(AXE_LINES, roller), victim.key, cd))
        if fam in ("mace", "staff") and int(getattr(target.db, "hp", 0) or 0) > 0:
            chance = 0.12 + (0.08 if has_skill(char, "stunning blow") else 0.0)
            if branch_level(char, "bloodreaver") > 0:
                chance += 0.06
            line = _stun(char, target, chance, roller)
            if line:
                lines.append(_pick(MACE_LINES, roller))
                lines.append(line)
        if has_skill(char, "deathblow") and 0 < int(target.db.hp) < int(target.db.max_hp or 1) * 0.25:
            bonus = max(1, min(int(target.db.hp) - 1, int(round(dmg * 0.4))))
            if bonus > 0:
                target.db.hp = int(target.db.hp) - bonus
                lines.append("Your deathblow lands heavy on the weakened foe (+%d)." % bonus)

    if spec == "lashwarden" or (champ and fam == "whip"):
        if has_skill(char, "immobilize") and roller.random() < 0.15:
            line = _stun(char, target, 1.0, roller)
            if line:
                lines.append(_pick(WHIP_LINES, roller))
        if has_skill(char, "entangle") and roller.random() < 0.2:
            target.ndb.steel_weakened_rounds = 3
            lines.append(_pick(WHIP_LINES, roller))
        elif roller.random() < 0.15:
            lines.append(_pick(WHIP_LINES, roller))

    if spec == "steel_dancer" and roller.random() < 0.2:
        lines.append(_pick(SWORD_LINES, roller))

    if is_paladin(char) and _is_undead(target) and roller.random() < 0.35:
        lines.append(_pick(HOLY_LINES, roller))

    if crit and branch_level(char, "bloodreaver") > 0 and int(getattr(target.db, "hp", 0) or 0) > 0:
        line = _stun(char, target, 0.35, roller)
        if line:
            lines.append(line)
    return lines


def on_parry(char, target, rng=None):
    """Riposte after a parry. Returns lines."""
    lines = []
    if not is_steel(char) or target is None or int(getattr(target.db, "hp", 0) or 0) <= 0:
        return lines
    roller = rng or random
    chance = 0.0
    if has_skill(char, "riposte"):
        chance += 0.35
    if specialty_active(char) == "steel_dancer":
        chance += 0.25
    if has_shield(char) and branch_level(char, "aegis_master") > 0:
        chance += 0.15
    if stance(char) == "defensive":
        chance += 0.10
    if chance <= 0 or roller.random() >= min(0.8, chance):
        if has_shield(char) and branch_level(char, "bulwark") > 0 and roller.random() < 0.2:
            lines.append(_pick(SHIELD_LINES, roller))
        return lines
    try:
        from world import combat
        low, high = combat.player_damage_range(char)
    except Exception:
        low, high = 2, 5
    dmg = max(1, int(round(roller.randint(low, high) * 0.8 * stance_damage_mult(char))))
    target.db.hp = int(target.db.hp) - dmg
    lines.append("%s (%d)" % (_pick(RIPOSTE_LINES, roller), dmg))
    return lines


def round_tick(char):
    """Bleed and weaken timers at the end of a combat round. Returns lines."""
    lines = []
    room = getattr(char, "location", None)
    for mob in list(room.contents if room else []):
        ndb = getattr(mob, "ndb", None)
        if ndb is None:
            continue
        br = int(getattr(ndb, "steel_bleed_rounds", 0) or 0)
        if br > 0 and int(getattr(mob.db, "hp", 0) or 0) > 0:
            bd = int(getattr(ndb, "steel_bleed_dmg", 1) or 1)
            mob.db.hp = int(mob.db.hp) - bd
            lines.append("%s bleeds from the spear wound (%d)." % (str(mob.key).capitalize(), bd))
            mob.ndb.steel_bleed_rounds = br - 1
            if int(mob.db.hp) <= 0:
                try:
                    from world import combat
                    owner = getattr(ndb, "steel_bleed_owner", None) or char
                    combat.monster_died(owner, mob, keep_engaged=True)
                except Exception:
                    pass
        wr = int(getattr(ndb, "steel_weakened_rounds", 0) or 0)
        if wr > 0:
            mob.ndb.steel_weakened_rounds = wr - 1
    return lines


def weakened_mult(mob):
    return 0.8 if int(getattr(getattr(mob, "ndb", None), "steel_weakened_rounds", 0) or 0) > 0 else 1.0


def _cooldown_ready(char, key, seconds):
    try:
        from evennia.contrib.game_systems.cooldowns import CooldownHandler
        cd = CooldownHandler(char, db_attribute="steel_cooldowns")
        if not cd.ready(key):
            return False, cd.time_left(key)
        cd.add(key, seconds)
        return True, 0
    except Exception:
        return True, 0


def lay_hands(char, target=None):
    if not (is_paladin(char) or branch_level(char, "paladin") > 0):
        return "Only a Paladin can lay hands."
    if not has_skill(char, "lay hands"):
        return "You have not learned lay hands yet (Paladin path level 4)."
    target = target or char
    from world import combat
    combat.ensure_ep(char)
    cost = max(5, int(round(int(char.db.max_ep or 50) * 0.15)))
    if int(char.db.ep or 0) < cost:
        return "You need %d endurance to lay hands." % cost
    ready, left = _cooldown_ready(char, "lay_hands", 30)
    if not ready:
        return "Your hands need %d more seconds before they can heal again." % int(left)
    combat.spend_ep(char, cost)
    mx = int(target.db.max_hp or 1)
    heal = max(5, int(round(mx * 0.25)))
    before = int(target.db.hp or 0)
    target.db.hp = min(mx, before + heal)
    gained = int(target.db.hp) - before
    who = "yourself" if target is char else target.key
    return "You lay hands on %s and holy warmth closes the wounds (+%d HP, %d endurance spent)." % (
        who, gained, cost)


def warcry(char):
    if not is_steel(char):
        return "Only followers of the Way of Steel raise a warcry."
    s = stance(char)
    room = getattr(char, "location", None)
    members = [char]
    try:
        from world import party
        getter = getattr(party, "get_party_members", None) or getattr(party, "party_members", None)
        if getter:
            members = list(getter(char) or [char])
    except Exception:
        pass
    members = [m for m in members if getattr(m, "location", None) is room] or [char]
    if s == "defensive" and has_skill(char, "defenders warcry"):
        ready, left = _cooldown_ready(char, "warcry", 60)
        if not ready:
            return "Your warcry needs %d more seconds." % int(left)
        for m in members:
            mx = int(m.db.max_hp or 1)
            m.db.hp = min(mx, int(m.db.hp or 0) + max(3, mx // 10))
        return "You raise the defenders warcry, and the line behind your shield steadies."
    if s == "aggressive" and has_skill(char, "cry of the berserker"):
        ready, left = _cooldown_ready(char, "warcry", 60)
        if not ready:
            return "Your warcry needs %d more seconds." % int(left)
        for m in members:
            m.ndb.steel_cry_rounds = 5
        return "You raise the cry of the berserker, and every blade nearby grows eager."
    return "A warcry needs the matching stance: defenders warcry in defensive, cry of the berserker in aggressive."
