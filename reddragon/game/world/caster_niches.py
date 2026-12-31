"""
Caster guild and sub-guild niches, SP drain profiles, and mob-type affinities.

Classic Islands of Myth caster identity rules (Sebastian 30 Dec 2026):
- Arcane Evoker is higher peak burst and MORE SP-drainy (higher SP cost per
  cast, higher raw single-target/boss spike damage).
- Stormbinder (Elemental) and Grovekeeper (Druid) are LESS SP-drainy with
  smoother sustained spell chaining, excelling at long solo grinds and
  elemental/nature matchups.
- Every caster guild and sub-guild has a distinct role (solo mob-type
  specialist vs party AoE, warding, healing, control, or boss burn) so
  choosing the right caster build for the right target or party matters.
"""

from world import guilds as G

# Canonical mob type tags used for caster niche matching.
MOB_TAG_KEYWORDS = {
    "undead": (
        "undead", "skeleton", "zombie", "ghoul", "wight", "wraith", "lich",
        "vampire", "specter", "spectre", "ghost", "phantom", "banshee",
        "mummy", "revenant", "draugr", "necrotic", "corpse", "crypt", "bone",
    ),
    "demon": (
        "demon", "devil", "fiend", "imp", "succubus", "incubus", "balor",
        "pit lord", "hellhound", "abyssal", "infernal", "hellspawn", "baatezu",
        "tanarri", "diabol", "archfiend",
    ),
    "construct": (
        "golem", "construct", "automaton", "clockwork", "statue", "animated",
        "ironclad", "sentinel", "colossus", "effigy", "gargoyle", "juggernaut",
    ),
    "armored": (
        "armored", "armoured", "knight", "paladin", "templar", "plate",
        "juggernaut", "crusader", "warden", "guard", "heavy", "shieldbearer",
        "ironclad", "titan", "warlord",
    ),
    "elemental": (
        "elemental", "flame", "ember", "inferno", "frost", "ice", "storm",
        "lightning", "tempest", "magma", "lava", "earth", "stone", "water",
        "aqua", "air", "wind", "mist", "void", "aether", "djinn", "efreet",
    ),
    "beast": (
        "beast", "wolf", "bear", "boar", "lion", "tiger", "spider", "serpent",
        "snake", "wyvern", "drake", "dragon", "hydra", "rat", "hound", "dog",
        "stag", "ape", "bat", "scorpion", "wyrm", "basilisk", "mantis", "cat",
    ),
    "humanoid": (
        "bandit", "brigand", "raider", "goblin", "orc", "troll", "ogre",
        "cultist", "mage", "wizard", "warlock", "assassin", "mercenary",
        "pirate", "kobold", "gnoll", "giant", "witch", "necromancer", "acolyte",
    ),
    "boss": (
        "boss", "overlord", "archon", "emperor", "king", "queen", "lord",
        "matriarch", "patriarch", "ancient", "elder", "primordial", "avatar",
        "sovereign", "champion", "tyrant", "warden",
    ),
}

# Main caster guild profiles:
#   sp_cost_mult : offensive spell SP cost multiplier (>1.0 = more drainy, <1.0 = smoother)
#   damage_mult  : base offensive spell damage multiplier
#   primary_stat : INT or WIS
#   role         : short role summary
#   best_mode    : "solo", "party", or "hybrid"
#   favored_tags : mob types this guild gets a baseline niche damage bonus against
#   favored_mult : damage multiplier vs favored_tags
MAIN_CASTER_NICHES = {
    "Arcane Evoker": {
        "tree": "evoker",
        "primary_stat": "INT",
        "sp_cost_mult": 1.45,
        "damage_mult": 1.20,
        "best_mode": "party_boss_burn",
        "role": "High-spike arcane artillery; more SP-drainy, highest raw burst for bosses and priority kills.",
        "favored_tags": ("boss", "armored"),
        "favored_mult": 1.12,
    },
    "Stormbinder": {
        "tree": "elemental",
        "primary_stat": "INT",
        "sp_cost_mult": 0.85,
        "damage_mult": 1.00,
        "best_mode": "solo_grind",
        "role": "Low-drain elemental chainer; sustains endless max-spell loops in BiS gear, excels vs elementals and beasts.",
        "favored_tags": ("elemental", "beast"),
        "favored_mult": 1.14,
    },
    "Grovekeeper": {
        "tree": "druid",
        "primary_stat": "WIS",
        "sp_cost_mult": 0.88,
        "damage_mult": 0.96,
        "best_mode": "solo_sustain",
        "role": "Low-drain WIS nature caster; smooth BiS sustain, excels vs beasts, constructs, and outdoor swarms.",
        "favored_tags": ("beast", "construct"),
        "favored_mult": 1.14,
    },
    "Ossuary": {
        "tree": "necromancer",
        "primary_stat": "INT",
        "sp_cost_mult": 0.95,
        "damage_mult": 1.04,
        "best_mode": "solo_attrition",
        "role": "Life-siphon and corpse-economy solo grinder; excels vs living humanoids and beasts.",
        "favored_tags": ("humanoid", "beast"),
        "favored_mult": 1.12,
    },
    "Coven of Mind": {
        "tree": "psychics",
        "primary_stat": "INT",
        "sp_cost_mult": 0.92,
        "damage_mult": 1.02,
        "best_mode": "party_control",
        "role": "Armor-bypassing psionic and witch controller; shreds heavily armored foes and humanoids, excels in parties.",
        "favored_tags": ("armored", "humanoid"),
        "favored_mult": 1.15,
    },
    "Cosmologist": {
        "tree": "cosmologist",
        "primary_stat": "INT",
        "sp_cost_mult": 1.05,
        "damage_mult": 1.08,
        "best_mode": "party_burst",
        "role": "Sky-phased celestial nuker; strong burst windows against demons and high-HP bosses.",
        "favored_tags": ("demon", "boss"),
        "favored_mult": 1.14,
    },
    "Dawnweaver": {
        "tree": "weaver",
        "primary_stat": "WIS",
        "sp_cost_mult": 0.85,
        "damage_mult": 1.00,
        "best_mode": "party_healer",
        "role": "Premier party healer, warder, and anti-undead/demon smiter; low SP drain for long raids.",
        "favored_tags": ("undead", "demon"),
        "favored_mult": 1.20,
    },
    "Aegisweaver": {
        "tree": "abjurer",
        "primary_stat": "WIS",
        "sp_cost_mult": 0.88,
        "damage_mult": 1.00,
        "best_mode": "party_warding",
        "role": "Reflective barrier and spell-disruption warden; breaks constructs and elementals while shielding parties.",
        "favored_tags": ("construct", "elemental"),
        "favored_mult": 1.16,
    },
    "Inquisitor of Dusk": {
        "tree": "unraveller",
        "primary_stat": "INT",
        "sp_cost_mult": 1.12,
        "damage_mult": 1.10,
        "best_mode": "boss_executioner",
        "role": "Zealot blood-penance nuker; higher drain for punishing damage against demons and high-HP bosses.",
        "favored_tags": ("demon", "boss"),
        "favored_mult": 1.15,
    },
    "Sorcerer": {
        "tree": "omega_sorcerer",
        "primary_stat": "INT",
        "sp_cost_mult": 1.15,
        "damage_mult": 1.24,
        "best_mode": "apex_all_rounder",
        "role": "Omega apex caster unlocked after Evoker and Elemental; combines elite burst with deep sustain.",
        "favored_tags": ("boss", "demon", "elemental"),
        "favored_mult": 1.16,
    },
}

# Sub-guild specialization overlays (keyed by guild_trees_200 slug or display name).
# Overrides favored_tags / favored_mult and applies fine sp_cost / damage deltas.
SUBGUILD_NICHES = {
    # Arcane Evoker sub-guilds
    "evoker_of_flames": {
        "parent": "Arcane Evoker",
        "sp_cost_mult": 1.28,
        "damage_mult": 1.20,
        "favored_tags": ("undead", "beast"),
        "favored_mult": 1.18,
        "best_mode": "solo_burst",
        "role": "Incendiary burst specialist; highest flame spike vs undead and beasts, heavy SP burn.",
    },
    "evoker_of_ice": {
        "parent": "Arcane Evoker",
        "sp_cost_mult": 1.20,
        "damage_mult": 1.16,
        "favored_tags": ("demon", "elemental"),
        "favored_mult": 1.18,
        "best_mode": "party_control",
        "role": "Cryo-control evoker; chills and shatters demons and fiery elementals.",
    },
    "evoker_of_lightning": {
        "parent": "Arcane Evoker",
        "sp_cost_mult": 1.26,
        "damage_mult": 1.19,
        "favored_tags": ("armored", "construct"),
        "favored_mult": 1.18,
        "best_mode": "party_aoe",
        "role": "Arc-discharge specialist; punishes metal-armored foes and constructs.",
    },
    "evoker_of_force": {
        "parent": "Arcane Evoker",
        "sp_cost_mult": 1.24,
        "damage_mult": 1.18,
        "favored_tags": ("boss", "armored"),
        "favored_mult": 1.18,
        "best_mode": "party_boss_burn",
        "role": "Pure kinetic force nuker; bypasses elemental resists on heavy bosses.",
    },
    "evoker_of_acid": {
        "parent": "Arcane Evoker",
        "sp_cost_mult": 1.22,
        "damage_mult": 1.17,
        "favored_tags": ("armored", "construct"),
        "favored_mult": 1.18,
        "best_mode": "solo_armor_melt",
        "role": "Corrosive specialist; melts armored knights and stone constructs.",
    },
    "evoker_of_vacuum": {
        "parent": "Arcane Evoker",
        "sp_cost_mult": 1.30,
        "damage_mult": 1.22,
        "favored_tags": ("boss", "humanoid"),
        "favored_mult": 1.18,
        "best_mode": "party_boss_burn",
        "role": "Extreme-drain void artillery; maximum single-target burst on bosses.",
    },
    "arch_evoker": {
        "parent": "Arcane Evoker",
        "sp_cost_mult": 1.25,
        "damage_mult": 1.22,
        "favored_tags": ("boss", "armored", "demon"),
        "favored_mult": 1.18,
        "best_mode": "party_boss_burn",
        "role": "Capstone Evoker; supreme raid burst against bosses and heavy targets.",
    },

    # Stormbinder (Elemental) sub-guilds
    "fire_mage": {
        "parent": "Stormbinder",
        "sp_cost_mult": 0.86,
        "damage_mult": 1.03,
        "favored_tags": ("undead", "beast"),
        "favored_mult": 1.18,
        "best_mode": "solo_grind",
        "role": "Efficient solo pyro-grinder; chains endlessly into undead and beasts.",
    },
    "water_mage": {
        "parent": "Stormbinder",
        "sp_cost_mult": 0.82,
        "damage_mult": 0.99,
        "favored_tags": ("demon", "elemental"),
        "favored_mult": 1.18,
        "best_mode": "solo_grind",
        "role": "Lowest-drain elemental sustain; counters infernal demons and fire elementals.",
    },
    "air_mage": {
        "parent": "Stormbinder",
        "sp_cost_mult": 0.84,
        "damage_mult": 1.00,
        "favored_tags": ("armored", "humanoid"),
        "favored_mult": 1.16,
        "best_mode": "party_aoe",
        "role": "Tempest AoE chainer; excels at clearing humanoid and armored packs in parties.",
    },
    "earth_mage": {
        "parent": "Stormbinder",
        "sp_cost_mult": 0.85,
        "damage_mult": 1.01,
        "favored_tags": ("construct", "armored"),
        "favored_mult": 1.18,
        "best_mode": "solo_grind",
        "role": "Sturdy seismic grinder; shatters constructs and armored mobs with low drain.",
    },
    "lava_mage": {
        "parent": "Stormbinder",
        "sp_cost_mult": 0.88,
        "damage_mult": 1.05,
        "favored_tags": ("construct", "undead"),
        "favored_mult": 1.18,
        "best_mode": "solo_grind",
        "role": "Magma hybrid; melts constructs and undead while staying SP-positive in BiS gear.",
    },
    "mist_mage": {
        "parent": "Stormbinder",
        "sp_cost_mult": 0.83,
        "damage_mult": 1.01,
        "favored_tags": ("humanoid", "elemental"),
        "favored_mult": 1.16,
        "best_mode": "party_control",
        "role": "Obscuring mist controller; low-drain party AoE and evasion support.",
    },
    "nether_mage": {
        "parent": "Stormbinder",
        "sp_cost_mult": 0.86,
        "damage_mult": 1.07,
        "favored_tags": ("demon", "undead", "boss"),
        "favored_mult": 1.18,
        "best_mode": "hybrid_capstone",
        "role": "Elemental capstone; chains indefinitely in BiS gear with strong anti-demon/boss output.",
    },

    # Grovekeeper (Druid) sub-guilds
    "animal_tamer": {
        "parent": "Grovekeeper",
        "sp_cost_mult": 0.86,
        "damage_mult": 1.00,
        "favored_tags": ("beast", "humanoid"),
        "favored_mult": 1.18,
        "best_mode": "solo_sustain",
        "role": "Beast-pack solo specialist; high sustain and control in wild areas.",
    },
    "weather_watcher": {
        "parent": "Grovekeeper",
        "sp_cost_mult": 0.88,
        "damage_mult": 1.03,
        "favored_tags": ("elemental", "armored"),
        "favored_mult": 1.18,
        "best_mode": "party_aoe",
        "role": "Outdoor storm AoE specialist; dominates open-sky party pulls.",
    },
    "shaman_of_soil": {
        "parent": "Grovekeeper",
        "sp_cost_mult": 0.85,
        "damage_mult": 1.02,
        "favored_tags": ("construct", "undead"),
        "favored_mult": 1.18,
        "best_mode": "solo_sustain",
        "role": "Deep-earth binder; grinds constructs and undead with effortless WIS sustain.",
    },
    "chanter_of_deep_earth": {
        "parent": "Grovekeeper",
        "sp_cost_mult": 0.86,
        "damage_mult": 1.06,
        "favored_tags": ("construct", "armored", "boss"),
        "favored_mult": 1.18,
        "best_mode": "hybrid_capstone",
        "role": "Druid capstone; earthquake sustain against bosses and armored titans.",
    },

    # Ossuary (Necromancer) sub-guilds
    "bone_mage": {
        "parent": "Ossuary",
        "sp_cost_mult": 0.94,
        "damage_mult": 1.04,
        "favored_tags": ("humanoid", "beast"),
        "favored_mult": 1.16,
        "best_mode": "solo_attrition",
        "role": "Corpse-harvest solo specialist; relentless attrition against living mobs.",
    },
    "necroscope": {
        "parent": "Ossuary",
        "sp_cost_mult": 0.93,
        "damage_mult": 1.04,
        "favored_tags": ("undead", "demon"),
        "favored_mult": 1.18,
        "best_mode": "solo_anti_undead",
        "role": "Spirit-binder; turns necromancy back onto undead and abyssal spirits.",
    },
    "voodooist": {
        "parent": "Ossuary",
        "sp_cost_mult": 0.92,
        "damage_mult": 1.03,
        "favored_tags": ("boss", "humanoid"),
        "favored_mult": 1.18,
        "best_mode": "party_debuff",
        "role": "Hex and curse debuffer; softens high-HP bosses for the party.",
    },
    "lords_of_undeath": {
        "parent": "Ossuary",
        "sp_cost_mult": 0.94,
        "damage_mult": 1.08,
        "favored_tags": ("humanoid", "beast", "boss"),
        "favored_mult": 1.18,
        "best_mode": "solo_capstone",
        "role": "Necromancer capstone; unmatched solo attrition and drain loop.",
    },

    # Coven of Mind (Psychics) sub-guilds
    "telekinetics": {
        "parent": "Coven of Mind",
        "sp_cost_mult": 0.92,
        "damage_mult": 1.04,
        "favored_tags": ("armored", "construct"),
        "favored_mult": 1.18,
        "best_mode": "solo_armor_bypass",
        "role": "Force-mind specialist; crushes heavy armor and constructs from inside.",
    },
    "psionists": {
        "parent": "Coven of Mind",
        "sp_cost_mult": 0.90,
        "damage_mult": 1.03,
        "favored_tags": ("humanoid", "armored"),
        "favored_mult": 1.18,
        "best_mode": "party_control",
        "role": "Mental disruptor; locks down casters and armored humanoids in parties.",
    },
    "witch": {
        "parent": "Coven of Mind",
        "sp_cost_mult": 0.91,
        "damage_mult": 1.03,
        "favored_tags": ("beast", "demon", "boss"),
        "favored_mult": 1.16,
        "best_mode": "party_debuff",
        "role": "Coven hexer; amplifies party kill speed on bosses and demons.",
    },

    # Dawnweaver (Cleric / Weaver) sub-guilds
    "exorcist": {
        "parent": "Dawnweaver",
        "sp_cost_mult": 0.85,
        "damage_mult": 1.04,
        "favored_tags": ("undead", "demon"),
        "favored_mult": 1.25,
        "best_mode": "solo_anti_undead",
        "role": "Dedicated undead and demon purifier; top smite efficiency in crypts and hell.",
    },
    "healer": {
        "parent": "Dawnweaver",
        "sp_cost_mult": 0.82,
        "damage_mult": 1.00,
        "favored_tags": ("undead", "demon"),
        "favored_mult": 1.15,
        "best_mode": "party_healer",
        "role": "Core raid healer; ultra-low SP drain to keep parties alive through boss fights.",
    },
    "high_priest": {
        "parent": "Dawnweaver",
        "sp_cost_mult": 0.84,
        "damage_mult": 1.05,
        "favored_tags": ("undead", "demon", "boss"),
        "favored_mult": 1.24,
        "best_mode": "party_capstone",
        "role": "Divine capstone; raid-anchor healing plus devastating holy smites.",
    },

    # Aegisweaver (Abjurer) sub-guilds
    "masters_of_energy": {
        "parent": "Aegisweaver",
        "sp_cost_mult": 0.86,
        "damage_mult": 1.03,
        "favored_tags": ("elemental", "construct"),
        "favored_mult": 1.20,
        "best_mode": "party_warding",
        "role": "Energy-reflection warden; counters elemental storms and arcane constructs.",
    },
    "master_of_disruption": {
        "parent": "Aegisweaver",
        "sp_cost_mult": 0.88,
        "damage_mult": 1.05,
        "favored_tags": ("elemental", "demon", "construct"),
        "favored_mult": 1.20,
        "best_mode": "party_anti_caster",
        "role": "Abjurer capstone; strips resistances and shuts down enemy caster bosses.",
    },

    # Inquisitor of Dusk & Cosmologist sub-guilds
    "sacrificer": {
        "parent": "Inquisitor of Dusk",
        "sp_cost_mult": 1.15,
        "damage_mult": 1.14,
        "favored_tags": ("boss", "demon"),
        "favored_mult": 1.18,
        "best_mode": "boss_executioner",
        "role": "High-drain blood zealot; trades SP and blood for blistering boss damage.",
    },
    "triple_conjunction_master": {
        "parent": "Cosmologist",
        "sp_cost_mult": 1.04,
        "damage_mult": 1.12,
        "favored_tags": ("demon", "boss", "elemental"),
        "favored_mult": 1.18,
        "best_mode": "party_burst",
        "role": "Cosmologist capstone; peak astral burst in raid windows.",
    },
}

_OFFENSIVE_STYLES = frozenset(("attack", "drain", "aoe"))


def _guild_and_subguild_of(char):
    """Return (main_guild, sub_guild) strings for char."""
    if char is None or isinstance(char, str):
        return (str(char or ""), "")
    db = getattr(char, "db", None)
    if db is None:
        return ("", "")
    sub = str(getattr(db, "sub_guild", "") or getattr(db, "subguild", "") or "").strip().lower().replace(" ", "_")
    main = ""
    try:
        from world import guild_spike

        main = str(guild_spike.main_guild_of(char) or "")
    except Exception:
        main = str(getattr(db, "char_class", "") or "")
    # Also check guild_trees_200 membership list if present
    if not sub:
        joined = getattr(db, "guilds_200", None) or getattr(db, "sub_guilds", None) or []
        if isinstance(joined, (list, tuple, set)):
            for slug in reversed(list(joined)):
                s = str(slug).strip().lower().replace(" ", "_")
                if s in SUBGUILD_NICHES:
                    sub = s
                    break
    return main, sub


def get_niche(char_or_guild, sub_guild=None):
    """Return the active caster niche dict (sub-guild overlay if present, else main guild)."""
    if isinstance(char_or_guild, str):
        main = char_or_guild.strip()
        sub = str(sub_guild or "").strip().lower().replace(" ", "_")
        if not sub and main.lower().replace(" ", "_") in SUBGUILD_NICHES:
            sub = main.lower().replace(" ", "_")
    else:
        main, detected_sub = _guild_and_subguild_of(char_or_guild)
        sub = str(sub_guild or detected_sub or "").strip().lower().replace(" ", "_")

    if sub and sub in SUBGUILD_NICHES:
        spec = dict(SUBGUILD_NICHES[sub])
        parent = MAIN_CASTER_NICHES.get(spec.get("parent", ""), {})
        spec.setdefault("primary_stat", parent.get("primary_stat", "INT"))
        spec.setdefault("tree", parent.get("tree", ""))
        spec["key"] = sub
        spec["is_subguild"] = True
        return spec

    if main in MAIN_CASTER_NICHES:
        spec = dict(MAIN_CASTER_NICHES[main])
        spec["key"] = main
        spec["is_subguild"] = False
        return spec

    # Allow lookup by tree slug (e.g. "evoker", "elemental")
    low = main.lower().replace(" ", "_")
    for gname, spec in MAIN_CASTER_NICHES.items():
        if spec["tree"] == low or gname.lower().replace(" ", "_") == low:
            out = dict(spec)
            out["key"] = gname
            out["is_subguild"] = False
            return out
    return None


def classify_mob_tags(target):
    """Return a frozenset of canonical mob tags for target (undead, demon, construct, etc.)."""
    if target is None:
        return frozenset()
    tags = set()
    db = getattr(target, "db", None)
    if db is not None:
        explicit = getattr(db, "mob_tags", None)
        if isinstance(explicit, (list, tuple, set, frozenset)):
            for t in explicit:
                tags.add(str(t).strip().lower())
        mtype = getattr(db, "mob_type", None)
        if mtype:
            tags.add(str(mtype).strip().lower())
        if getattr(db, "is_boss", False) or getattr(db, "boss", False):
            tags.add("boss")
        if getattr(db, "risen_undead", False):
            tags.add("undead")
        # High-HP or high-tier bosses also qualify as boss targets
        try:
            if int(getattr(db, "max_hp", 0) or 0) >= 2500:
                tags.add("boss")
        except (TypeError, ValueError):
            pass

    try:
        from world import corpse_ecosystem

        if corpse_ecosystem.is_undead_monster(target):
            tags.add("undead")
    except Exception:
        pass

    blob = " ".join((
        str(getattr(target, "key", "") or ""),
        str(getattr(db, "desc", "") or "") if db is not None else "",
        str(getattr(db, "race", "") or "") if db is not None else "",
    )).lower()
    for tag, words in MOB_TAG_KEYWORDS.items():
        if any(w in blob for w in words):
            tags.add(tag)

    return frozenset(tags)


def _is_offensive_spell(spell_key):
    if not spell_key:
        return True
    ab = G.ALL_ABILITIES.get(str(spell_key).lower()) or {}
    if ab.get("kind") != "spell":
        return False
    return ab.get("style", "attack") in _OFFENSIVE_STYLES


def spell_cost_mult(char, spell_key=None):
    """Return offensive spell SP cost multiplier for char's caster guild/sub-guild."""
    if not _is_offensive_spell(spell_key):
        return 1.0
    niche = get_niche(char)
    if niche is None:
        return 1.0
    return float(niche.get("sp_cost_mult", 1.0))


def base_damage_mult(char, spell_key=None):
    """Return base offensive spell damage multiplier for char's caster guild/sub-guild."""
    if not _is_offensive_spell(spell_key):
        return 1.0
    niche = get_niche(char)
    if niche is None:
        return 1.0
    return float(niche.get("damage_mult", 1.0))


def target_damage_mult(char, target, spell_key=None):
    """Return (multiplier, matched_tags) when char's caster niche matches target's mob tags."""
    if target is None or not _is_offensive_spell(spell_key):
        return 1.0, ()
    niche = get_niche(char)
    if niche is None:
        return 1.0, ()
    favored = set(niche.get("favored_tags") or ())
    if not favored:
        return 1.0, ()
    mtags = classify_mob_tags(target)
    matched = tuple(sorted(favored.intersection(mtags)))
    if not matched:
        return 1.0, ()
    return float(niche.get("favored_mult", 1.0)), matched


# Mid-game SP tuning (31 Dec 2026). Dedicated casters keep their spell damage,
# but spend longer recovering SP between fights. Values are reached at level 20
# and phased in from level 11. Entry: (offensive SP cost multiplier, base regen multiplier).
MIDGAME_CASTER_SP = {
    "Arcane Evoker": (1.45, 0.132),
    "Stormbinder": (1.60, 0.120),
    "Grovekeeper": (1.38, 0.155),
    "Cosmologist": (1.50, 0.120),
    "Ossuary": (1.40, 0.134),
    "Inquisitor of Dusk": (1.35, 0.178),
    "Coven of Mind": (1.55, 0.120),
    "Sorcerer": (1.45, 0.132),
}

# Full top-slot WIS/INT gear (260 and 235 SP per tick) removes the mid-game
# penalty, preserving endgame chain casting. Partial gear removes part of it.
CASTER_SP_GEAR_FULL = 235


def midgame_caster_sp(char):
    """Return (cost multiplier, base out-of-combat regen multiplier)."""
    if char is None or not hasattr(char, "db"):
        return 1.0, 1.0
    try:
        from world import guild_spike, extreme_classes, gear_sets_bis

        guild = guild_spike.main_guild_of(char)
        if guild not in MIDGAME_CASTER_SP:
            sub = str(getattr(char.db, "sub_guild", "") or "").lower().replace(" ", "_")
            if sub == "sorcerer":
                guild = "Sorcerer"
            else:
                return 1.0, 1.0
        level = int(char.db.level or 1)
        if level <= 10:
            return 1.0, 1.0
        progress = min(1.0, (level - 10) / 10.0)
        if not extreme_classes.gear_bonuses_blocked(char):
            gear = int(gear_sets_bis.equipped_sp_regen_bonus(char) or 0)
            progress *= max(0.0, 1.0 - gear / float(CASTER_SP_GEAR_FULL))
        cost, regen = MIDGAME_CASTER_SP[guild]
        return 1.0 + (cost - 1.0) * progress, 1.0 + (regen - 1.0) * progress
    except Exception:
        return 1.0, 1.0
