"""
Per-reboot monster guild kits, spells, and special effects for HOLM.

Every server reboot rotates a reboot seed. Each monster stays locked to its
base archetype (fighter, caster, hybrid, primal) so its identity and equipment
drop table remain predictable, while rolling a fresh guild kit, 3 to 5 guild
attacks/spells, and 1 to 2 reboot-unique special effects. Players must scout
bosses and tough monsters after every reboot via look, consider, or Witch probe.

Party targeting rules enforced in execute_mob_reboot_turn:
- Physical hits always target Position 1 (tank) while alive in the room.
- Single-target spells target Position 1 most of the time (75%) and sometimes
  Position 2 (25%) when a party is present (never P3+ while P1/P2 are alive).
- Area/AoE spells always hit the entire alive party in the room.
"""

import hashlib
import os
import random
import time

# ---------------------------------------------------------------------------
# Reboot epoch seed management
# ---------------------------------------------------------------------------

_REBOOT_SEED = None


def _generate_seed():
    return "%d-%s" % (int(time.time()), os.urandom(4).hex())


def get_reboot_seed():
    """Return the active reboot seed, lazily initializing once per boot."""
    global _REBOOT_SEED
    if _REBOOT_SEED is None:
        _REBOOT_SEED = _generate_seed()
    return _REBOOT_SEED


def set_reboot_seed(seed):
    """Explicitly set the reboot seed (used by deterministic unit tests)."""
    global _REBOOT_SEED
    _REBOOT_SEED = str(seed)
    return _REBOOT_SEED


def rotate_reboot_seed(seed=None):
    """Rotate to a fresh reboot seed on server start or daily world reboot."""
    global _REBOOT_SEED
    if seed is not None:
        _REBOOT_SEED = str(seed)
    else:
        prev = _REBOOT_SEED
        nxt = _generate_seed()
        if nxt == prev:
            nxt = "%s-r" % nxt
        _REBOOT_SEED = nxt
    return _REBOOT_SEED


# ---------------------------------------------------------------------------
# Archetype-locked guild pools and ability catalogs
# ---------------------------------------------------------------------------

ARCHETYPES = ("fighter", "caster", "hybrid", "primal")

ARCHETYPE_GUILDS = {
    "fighter": (
        "Ironbound",
        "Nightblade",
        "Ashen Fist",
        "Paladin",
        "Berserker",
    ),
    "caster": (
        "Arcane Evoker",
        "Stormbinder",
        "Ossuary",
        "Coven of Mind",
        "Grovekeeper",
        "Witch",
    ),
    "hybrid": (
        "Paladin",
        "Sylvan Warden",
        "Inquisitor",
        "Shapeshifter",
        "Gilded Troupe",
    ),
    "primal": (
        "Shapeshifter",
        "Grovekeeper",
        "Stormbinder",
        "Ashen Fist",
    ),
}

# Ability target_kind values:
# - "physical": always hits Position 1 (tank) in a party
# - "single_spell": 75% Position 1, 25% Position 2 in a party
# - "aoe_spell": hits all alive party members in the room
GUILD_ABILITIES = {
    "Ironbound": [
        {
            "key": "heavy_cleave",
            "name": "Heavy Cleave",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.35,
            "verb": "cleaves into",
            "desc": "sweeping iron cleave",
        },
        {
            "key": "shield_bash",
            "name": "Shield Bash",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.10,
            "stagger": True,
            "verb": "slams a heavy bash into",
            "desc": "staggering shield bash",
        },
        {
            "key": "iron_wall",
            "name": "Iron Wall",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 0.90,
            "self_guard": True,
            "verb": "braces behind an iron guard and strikes",
            "desc": "fortified counter-strike",
        },
        {
            "key": "bastion_slam",
            "name": "Bastion Slam",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.25,
            "sunder": True,
            "verb": "drives a crushing bastion slam into",
            "desc": "armor-cracking slam",
        },
    ],
    "Nightblade": [
        {
            "key": "hamstring_cut",
            "name": "Hamstring Cut",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.15,
            "bleed": True,
            "verb": "slashes a hamstring cut across",
            "desc": "crippling bleed cut",
        },
        {
            "key": "eviscerate",
            "name": "Eviscerate",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.45,
            "verb": "lunges to eviscerate",
            "desc": "lethal gutting burst",
        },
        {
            "key": "shadowstep_bleed",
            "name": "Shadowstep Bleed",
            "target_kind": "physical",
            "dmg_type": "dark",
            "mult": 1.20,
            "bleed": True,
            "verb": "flickers behind and opens a shadowstep wound on",
            "desc": "bleeding shadow flank",
        },
        {
            "key": "arterial_thrust",
            "name": "Arterial Thrust",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.30,
            "verb": "drives an arterial thrust into",
            "desc": "precision vital strike",
        },
    ],
    "Ashen Fist": [
        {
            "key": "wyrm_palm",
            "name": "Wyrm Palm",
            "target_kind": "physical",
            "dmg_type": "fire",
            "mult": 1.35,
            "verb": "unleashes a searing wyrm palm into",
            "desc": "blazing chi palm",
        },
        {
            "key": "crane_strike",
            "name": "Crane Strike",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.25,
            "verb": "snaps a rapid crane strike into",
            "desc": "whipping double-tap strike",
        },
        {
            "key": "staggering_chi",
            "name": "Staggering Chi",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.15,
            "stagger": True,
            "verb": "channels staggering chi into",
            "desc": "disrupting pressure-point blow",
        },
        {
            "key": "ash_sweep",
            "name": "Ash Sweep",
            "target_kind": "physical",
            "dmg_type": "fire",
            "mult": 1.20,
            "verb": "whirls an ember-trailed ash sweep across",
            "desc": "scorching low kick",
        },
    ],
    "Paladin": [
        {
            "key": "holy_smite",
            "name": "Holy Smite",
            "target_kind": "single_spell",
            "dmg_type": "holy",
            "mult": 1.35,
            "verb": "calls down a holy smite upon",
            "desc": "radiant single-target smite",
        },
        {
            "key": "judgment_of_the_sun",
            "name": "Judgment of the Sun",
            "target_kind": "single_spell",
            "dmg_type": "holy",
            "mult": 1.30,
            "self_heal_pct": 0.12,
            "verb": "pronounces Judgment of the Sun upon",
            "desc": "solar strike with self-mend",
        },
        {
            "key": "consecrate",
            "name": "Consecrate",
            "target_kind": "aoe_spell",
            "dmg_type": "holy",
            "mult": 0.95,
            "verb": "ignites consecrated ground beneath",
            "desc": "room-wide holy burn",
        },
        {
            "key": "zealot_strike",
            "name": "Zealot Strike",
            "target_kind": "physical",
            "dmg_type": "holy",
            "mult": 1.25,
            "verb": "swings a radiant zealot strike into",
            "desc": "sanctified weapon blow",
        },
    ],
    "Berserker": [
        {
            "key": "reckless_sweep",
            "name": "Reckless Sweep",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.45,
            "verb": "tears a reckless sweep into",
            "desc": "wild heavy cleave",
        },
        {
            "key": "blood_frenzy",
            "name": "Blood Frenzy",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.35,
            "self_heal_pct": 0.08,
            "verb": "hacks in a blood frenzy at",
            "desc": "frenzied savage flurry",
        },
        {
            "key": "armor_sunder_blow",
            "name": "Armor Sunder",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.25,
            "sunder": True,
            "verb": "smashes an armor sunder blow into",
            "desc": "plate-splitting strike",
        },
        {
            "key": "skull_breaker",
            "name": "Skull Breaker",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.40,
            "stagger": True,
            "verb": "brings a brutal skull breaker down on",
            "desc": "staggering overhead chop",
        },
    ],
    "Arcane Evoker": [
        {
            "key": "fireball",
            "name": "Fireball",
            "target_kind": "aoe_spell",
            "dmg_type": "fire",
            "mult": 1.15,
            "verb": "hurls a roaring fireball across",
            "desc": "explosive room-wide flame",
        },
        {
            "key": "arcane_lance",
            "name": "Arcane Lance",
            "target_kind": "single_spell",
            "dmg_type": "arcane",
            "mult": 1.45,
            "verb": "fires a piercing arcane lance through",
            "desc": "high-velocity arcane bolt",
        },
        {
            "key": "meteor_burst",
            "name": "Meteor Burst",
            "target_kind": "aoe_spell",
            "dmg_type": "fire",
            "mult": 1.25,
            "verb": "calls a meteor burst crashing onto",
            "desc": "heavy AoE fire barrage",
        },
        {
            "key": "prismatic_bolt",
            "name": "Prismatic Bolt",
            "target_kind": "single_spell",
            "dmg_type": "arcane",
            "mult": 1.35,
            "verb": "unleashes a prismatic bolt at",
            "desc": "focused evocation blast",
        },
    ],
    "Stormbinder": [
        {
            "key": "chain_lightning",
            "name": "Chain Lightning",
            "target_kind": "aoe_spell",
            "dmg_type": "lightning",
            "mult": 1.15,
            "verb": "arcs chain lightning across",
            "desc": "jumping lightning across the room",
        },
        {
            "key": "thunderclap",
            "name": "Thunderclap",
            "target_kind": "aoe_spell",
            "dmg_type": "air",
            "mult": 1.05,
            "stagger": True,
            "verb": "detonates a deafening thunderclap around",
            "desc": "staggering room-wide shockwave",
        },
        {
            "key": "static_field",
            "name": "Static Field",
            "target_kind": "single_spell",
            "dmg_type": "lightning",
            "mult": 1.35,
            "verb": "wraps a crackling static field around",
            "desc": "searing electrical cage",
        },
        {
            "key": "storm_spear",
            "name": "Storm Spear",
            "target_kind": "single_spell",
            "dmg_type": "lightning",
            "mult": 1.40,
            "verb": "hurls a jagged storm spear into",
            "desc": "high-voltage bolt",
        },
    ],
    "Ossuary": [
        {
            "key": "soul_harvest",
            "name": "Soul Harvest",
            "target_kind": "single_spell",
            "dmg_type": "dark",
            "mult": 1.40,
            "self_heal_pct": 0.18,
            "verb": "rips a soul harvest from",
            "desc": "draining necrotic burst",
        },
        {
            "key": "life_drain",
            "name": "Life Drain",
            "target_kind": "single_spell",
            "dmg_type": "dark",
            "mult": 1.25,
            "self_heal_pct": 0.25,
            "verb": "siphons life drain from",
            "desc": "leeching dark siphon",
        },
        {
            "key": "bone_spear",
            "name": "Bone Spear",
            "target_kind": "single_spell",
            "dmg_type": "dark",
            "mult": 1.45,
            "verb": "impales with a jagged bone spear",
            "desc": "piercing ossuary lance",
        },
        {
            "key": "grave_miasma",
            "name": "Grave Miasma",
            "target_kind": "aoe_spell",
            "dmg_type": "dark",
            "mult": 1.00,
            "verb": "floods grave miasma over",
            "desc": "room-wide death cloud",
        },
    ],
    "Coven of Mind": [
        {
            "key": "psychic_lance",
            "name": "Psychic Lance",
            "target_kind": "single_spell",
            "dmg_type": "psychic",
            "mult": 1.40,
            "verb": "drives a psychic lance through the mind of",
            "desc": "sharp mental spike",
        },
        {
            "key": "mind_shatter",
            "name": "Mind Shatter",
            "target_kind": "aoe_spell",
            "dmg_type": "psychic",
            "mult": 1.10,
            "verb": "unleashes a mind shatter wave across",
            "desc": "room-wide psychic burst",
        },
        {
            "key": "mana_burn",
            "name": "Mana Burn",
            "target_kind": "single_spell",
            "dmg_type": "psychic",
            "mult": 1.20,
            "sp_drain": 14,
            "verb": "ignites mana burn inside",
            "desc": "SP-draining psychic burn",
        },
        {
            "key": "neural_spike",
            "name": "Neural Spike",
            "target_kind": "single_spell",
            "dmg_type": "psychic",
            "mult": 1.30,
            "stagger": True,
            "verb": "lances a neural spike into",
            "desc": "disorienting mental jolt",
        },
    ],
    "Grovekeeper": [
        {
            "key": "caustic_cyclone",
            "name": "Caustic Cyclone",
            "target_kind": "aoe_spell",
            "dmg_type": "poison",
            "mult": 1.10,
            "verb": "whips a caustic cyclone around",
            "desc": "acidic room-wide gale",
        },
        {
            "key": "thorn_volley",
            "name": "Thorn Volley",
            "target_kind": "single_spell",
            "dmg_type": "earth",
            "mult": 1.35,
            "bleed": True,
            "verb": "fires a razor thorn volley into",
            "desc": "bleeding barb barrage",
        },
        {
            "key": "rock_rain",
            "name": "Rock Rain",
            "target_kind": "aoe_spell",
            "dmg_type": "earth",
            "mult": 1.15,
            "verb": "summons a pounding rock rain onto",
            "desc": "crushing stone hail",
        },
        {
            "key": "briar_crush",
            "name": "Briar Crush",
            "target_kind": "single_spell",
            "dmg_type": "earth",
            "mult": 1.30,
            "verb": "constricts with a briar crush around",
            "desc": "snaring root crush",
        },
    ],
    "Witch": [
        {
            "key": "hex_of_frailty",
            "name": "Hex of Frailty",
            "target_kind": "single_spell",
            "dmg_type": "dark",
            "mult": 1.25,
            "sunder": True,
            "verb": "weaves a hex of frailty onto",
            "desc": "defense-sapping hex",
        },
        {
            "key": "blight_bolt",
            "name": "Blight Bolt",
            "target_kind": "single_spell",
            "dmg_type": "poison",
            "mult": 1.35,
            "bleed": True,
            "verb": "hurls a virulent blight bolt at",
            "desc": "rotting poison bolt",
        },
        {
            "key": "curse_of_vulnerability",
            "name": "Curse of Vulnerability",
            "target_kind": "aoe_spell",
            "dmg_type": "dark",
            "mult": 1.00,
            "sunder": True,
            "verb": "casts a curse of vulnerability across",
            "desc": "room-wide weakening curse",
        },
        {
            "key": "coven_wither",
            "name": "Coven Wither",
            "target_kind": "single_spell",
            "dmg_type": "dark",
            "mult": 1.30,
            "sp_drain": 10,
            "verb": "drains strength with coven wither from",
            "desc": "sapping dark curse",
        },
    ],
    "Sylvan Warden": [
        {
            "key": "briar_lash",
            "name": "Briar Lash",
            "target_kind": "physical",
            "dmg_type": "earth",
            "mult": 1.25,
            "verb": "whips a thorned briar lash across",
            "desc": "whipping vine strike",
        },
        {
            "key": "sunfire_arrow",
            "name": "Sunfire Arrow",
            "target_kind": "single_spell",
            "dmg_type": "fire",
            "mult": 1.35,
            "verb": "looses a blazing sunfire arrow into",
            "desc": "searing solar shot",
        },
        {
            "key": "canopy_gale",
            "name": "Canopy Gale",
            "target_kind": "aoe_spell",
            "dmg_type": "air",
            "mult": 1.05,
            "verb": "sweeps a howling canopy gale over",
            "desc": "room-wide wind burst",
        },
        {
            "key": "wildwood_pierce",
            "name": "Wildwood Pierce",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.30,
            "verb": "drives a wildwood pierce into",
            "desc": "hunting spear thrust",
        },
    ],
    "Inquisitor": [
        {
            "key": "brand_of_guilt",
            "name": "Brand of Guilt",
            "target_kind": "single_spell",
            "dmg_type": "holy",
            "mult": 1.35,
            "sunder": True,
            "verb": "sears a brand of guilt onto",
            "desc": "punishing holy mark",
        },
        {
            "key": "purging_flail",
            "name": "Purging Flail",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.30,
            "verb": "swings a purging flail into",
            "desc": "heavy inquisitorial strike",
        },
        {
            "key": "radiant_verdict",
            "name": "Radiant Verdict",
            "target_kind": "aoe_spell",
            "dmg_type": "holy",
            "mult": 1.05,
            "verb": "calls a radiant verdict down upon",
            "desc": "room-wide searing light",
        },
        {
            "key": "silence_seal",
            "name": "Silence Seal",
            "target_kind": "single_spell",
            "dmg_type": "holy",
            "mult": 1.20,
            "sp_drain": 12,
            "verb": "stamps a silence seal upon",
            "desc": "SP-sapping censure",
        },
    ],
    "Shapeshifter": [
        {
            "key": "rending_maul",
            "name": "Rending Maul",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.35,
            "bleed": True,
            "verb": "tears a rending maul across",
            "desc": "savage clawing maul",
        },
        {
            "key": "primal_howl",
            "name": "Primal Howl",
            "target_kind": "aoe_spell",
            "dmg_type": "air",
            "mult": 1.00,
            "stagger": True,
            "verb": "unleashes a bone-rattling primal howl over",
            "desc": "room-wide staggering roar",
        },
        {
            "key": "feral_pounce",
            "name": "Feral Pounce",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.40,
            "verb": "leaps in a feral pounce onto",
            "desc": "lunging predator strike",
        },
        {
            "key": "ironhide_gore",
            "name": "Ironhide Gore",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.30,
            "sunder": True,
            "verb": "charges with an ironhide gore into",
            "desc": "armor-crushing horn slam",
        },
    ],
    "Gilded Troupe": [
        {
            "key": "discordant_chord",
            "name": "Discordant Chord",
            "target_kind": "aoe_spell",
            "dmg_type": "psychic",
            "mult": 1.05,
            "verb": "strikes a discordant chord that rings through",
            "desc": "room-wide sonic discord",
        },
        {
            "key": "rapier_flourish",
            "name": "Rapier Flourish",
            "target_kind": "physical",
            "dmg_type": "physical",
            "mult": 1.30,
            "verb": "threads a sharp rapier flourish into",
            "desc": "quick duelist lunge",
        },
        {
            "key": "dirge_of_exhaustion",
            "name": "Dirge of Exhaustion",
            "target_kind": "single_spell",
            "dmg_type": "psychic",
            "mult": 1.20,
            "sp_drain": 14,
            "verb": "chants a dirge of exhaustion at",
            "desc": "SP-draining bardic dirge",
        },
        {
            "key": "finale_crescendo",
            "name": "Finale Crescendo",
            "target_kind": "single_spell",
            "dmg_type": "air",
            "mult": 1.35,
            "verb": "releases a resonant finale crescendo into",
            "desc": "focused sonic blast",
        },
    ],
}

# ---------------------------------------------------------------------------
# 16 reboot-unique special effects
# ---------------------------------------------------------------------------

SPECIAL_EFFECTS = {
    "molten_thorns": {
        "name": "Molten Thorns",
        "look_clue": "embers hiss across its guard like molten thorns",
        "scout_tell": "Molten Thorns (reflects fire damage on melee hits)",
    },
    "mana_leech_aura": {
        "name": "Mana Leech Aura",
        "look_clue": "a pale siphon haze tugs at ambient mana around it",
        "scout_tell": "Mana Leech Aura (drains SP each round)",
    },
    "frost_nova_threshold": {
        "name": "Frost Nova Threshold",
        "look_clue": "hoarfrost crackles tightly beneath its skin",
        "scout_tell": "Frost Nova Threshold (unleashes AoE frost burst at 50% HP)",
    },
    "blood_enrage": {
        "name": "Blood Enrage",
        "look_clue": "a taut, feral pulse beats faster along its frame",
        "scout_tell": "Blood Enrage (+25% damage below 30% HP)",
    },
    "spell_ward_pulse": {
        "name": "Spell Ward Pulse",
        "look_clue": "faint runic rings flicker across its shoulders",
        "scout_tell": "Spell Ward Pulse (periodic magic resist shield)",
    },
    "armor_sunder": {
        "name": "Armor Sunder",
        "look_clue": "jagged notches line its strikes to pry armor apart",
        "scout_tell": "Armor Sunder (stacking defense shred on hits)",
    },
    "vampiric_strikes": {
        "name": "Vampiric Strikes",
        "look_clue": "a hungry crimson sheen clings to its attacks",
        "scout_tell": "Vampiric Strikes (heals 15% of special damage dealt)",
    },
    "static_discharge": {
        "name": "Static Discharge",
        "look_clue": "dry sparks snap along its knuckles whenever air shifts",
        "scout_tell": "Static Discharge (shock retaliation when hit by spells)",
    },
    "venomous_blade": {
        "name": "Venomous Blade",
        "look_clue": "a slick greenish film beads along its edge",
        "scout_tell": "Venomous Blade (inflicts poison damage over time)",
    },
    "guardian_aegis": {
        "name": "Guardian Aegis",
        "look_clue": "a dense translucent shell gathers around its chest",
        "scout_tell": "Guardian Aegis (absorbs half of the first big hit each cycle)",
    },
    "shadow_veil": {
        "name": "Shadow Veil",
        "look_clue": "its silhouette blurs in and out of focus",
        "scout_tell": "Shadow Veil (periodic dodge spike)",
    },
    "arcane_feedback": {
        "name": "Arcane Feedback",
        "look_clue": "volatile ley-sparks orbit its brow",
        "scout_tell": "Arcane Feedback (punishes rapid spell chaining with backlash)",
    },
    "earthshaker_stomp": {
        "name": "Earthshaker Stomp",
        "look_clue": "gravel trembles slightly under its planted weight",
        "scout_tell": "Earthshaker Stomp (heavy strikes cause brief stagger)",
    },
    "soul_tether": {
        "name": "Soul Tether",
        "look_clue": "dark threads trail from its shadow toward nearby foes",
        "scout_tell": "Soul Tether (splashes dark curse damage across the party)",
    },
    "cinder_trail": {
        "name": "Cinder Trail",
        "look_clue": "smoldering ash curls off its heels",
        "scout_tell": "Cinder Trail (sears the room floor for minor fire damage)",
    },
    "iron_resolve": {
        "name": "Iron Resolve",
        "look_clue": "its posture locks with stubborn, unyielding poise",
        "scout_tell": "Iron Resolve (reduces incoming damage below 50% HP)",
    },
}

SPECIAL_EFFECT_KEYS = tuple(SPECIAL_EFFECTS.keys())

GUILD_LOOK_STANCES = {
    "Ironbound": "a braced Ironbound guard",
    "Nightblade": "a coiled Nightblade flank stance",
    "Ashen Fist": "an open-palm Ashen Fist rhythm",
    "Paladin": "a measured Paladin battle posture",
    "Berserker": "a leaning Berserker war stance",
    "Arcane Evoker": "an Arcane Evoker casting cadence",
    "Stormbinder": "a charged Stormbinder channeling posture",
    "Ossuary": "an Ossuary death-weaver focus",
    "Coven of Mind": "a cold Coven of Mind focus",
    "Grovekeeper": "a rooted Grovekeeper attunement",
    "Witch": "a crooked Witch hexing posture",
    "Sylvan Warden": "a poised Sylvan Warden stance",
    "Inquisitor": "a rigid Inquisitor battle stance",
    "Shapeshifter": "a shifting Shapeshifter crouch",
    "Gilded Troupe": "a theatrical Gilded Troupe tempo",
}

# ---------------------------------------------------------------------------
# Archetype inference (read-only, never touches loot or equipment)
# ---------------------------------------------------------------------------

_CASTER_WORDS = (
    "mage", "wizard", "sorcerer", "warlock", "necromancer", "lich", "witch",
    "priest", "cleric", "shaman", "druid", "evoker", "arcanist", "cultist",
    "mystic", "conjurer", "caster", "archmage", "oracle", "pyromancer",
    "cryomancer", "stormbinder", "ossuary", "magus", "thaumaturge", "seer",
)
_PRIMAL_WORDS = (
    "beast", "wolf", "bear", "boar", "wyrm", "dragon", "drake", "spider",
    "serpent", "basilisk", "hydra", "troll", "ogre", "golem", "elemental",
    "treant", "stag", "hound", "cat", "dog", "rat", "roach", "cockroach",
    "kraken", "leviathan", "chimera", "manticore", "scorpion", "griffin",
    "phoenix", "wyvern", "crawler", "ooze", "slime", "wurm", "fiend", "demon",
)
_HYBRID_WORDS = (
    "paladin", "templar", "inquisitor", "warden", "ranger", "bard", "minstrel",
    "skald", "spellblade", "battlemage", "crusader", "monk", "valkyrie",
    "shapeshifter", "hexblade", "nightwarden", "chorister",
)
_FIGHTER_WORDS = (
    "knight", "warrior", "fighter", "guard", "soldier", "swordsman",
    "gladiator", "berserker", "mercenary", "bandit", "brigand", "pirate",
    "captain", "champion", "warlord", "brute", "brawler", "duelist",
    "executioner", "barbarian", "sentry", "watchman", "blade", "sword",
    "halberdier", "lancer", "axeman", "raider", "marauder", "knight",
)
_FIGHTER_WEAPON_WORDS = (
    "sword", "blade", "axe", "mace", "halberd", "spear", "dagger", "sabre",
    "saber", "scimitar", "greatsword", "longsword", "claymore", "flail",
    "hammer", "shield", "katana", "rapier", "pike", "cleaver", "cutlass",
)
_CASTER_WEAPON_WORDS = (
    "staff", "wand", "orb", "tome", "grimoire", "scepter", "sceptre", "rod",
)


def _safe_db(mob, attr, default=None):
    db = getattr(mob, "db", None)
    if db is None:
        return default
    try:
        val = getattr(db, attr, default)
        return default if val is None else val
    except Exception:
        return default


def _text_bag(mob):
    parts = [
        str(getattr(mob, "key", "") or ""),
        str(_safe_db(mob, "short_name", "") or ""),
        str(_safe_db(mob, "desc", "") or ""),
        str(_safe_db(mob, "mob_class", "") or ""),
        str(_safe_db(mob, "role", "") or ""),
    ]
    tags = getattr(mob, "tags", None)
    if tags is not None and hasattr(tags, "all"):
        try:
            parts.extend(str(t) for t in tags.all())
        except Exception:
            pass
    return " ".join(parts).lower()


def _gear_text(mob):
    parts = []
    wielded = _safe_db(mob, "wielded", None)
    if wielded:
        parts.append(str(getattr(wielded, "key", wielded)))
    eq = _safe_db(mob, "equipment", None) or []
    for entry in eq:
        if isinstance(entry, (tuple, list)) and entry:
            parts.append(str(entry[0]))
        elif isinstance(entry, str):
            parts.append(entry)
    wt = _safe_db(mob, "weapon_type", "")
    if wt:
        parts.append(str(wt))
    return " ".join(parts).lower()


def infer_mob_archetype(mob):
    """
    Infer a monster's locked archetype without ever mutating its loot or gear.
    Explicit db.archetype / db.reboot_archetype / db.combat_archetype wins.
    """
    for attr in ("archetype", "reboot_archetype", "combat_archetype"):
        explicit = str(_safe_db(mob, attr, "") or "").strip().lower()
        if explicit in ARCHETYPES:
            return explicit
        if explicit in ("warrior", "melee", "tank", "martial", "sword_fighter"):
            return "fighter"
        if explicit in ("mage", "spellcaster", "magic", "wizard"):
            return "caster"
        if explicit in ("beast", "monster", "nature"):
            return "primal"

    text = _text_bag(mob)
    gear = _gear_text(mob)

    if any(w in text for w in _HYBRID_WORDS):
        return "hybrid"
    if any(w in text for w in _CASTER_WORDS):
        return "caster"
    if any(w in text for w in _FIGHTER_WORDS):
        return "fighter"
    if any(w in text for w in _PRIMAL_WORDS):
        return "primal"

    # Weapon clues: a sword-wielding mob stays a fighter.
    if any(w in gear for w in _FIGHTER_WEAPON_WORDS):
        return "fighter"
    if any(w in gear for w in _CASTER_WEAPON_WORDS):
        return "caster"

    # Stat clues fallback.
    intel = int(_safe_db(mob, "int", 0) or _safe_db(mob, "intelligence", 0) or 0)
    wis = int(_safe_db(mob, "wis", 0) or _safe_db(mob, "wisdom", 0) or 0)
    stre = int(_safe_db(mob, "str", 0) or _safe_db(mob, "strength", 0) or 0)
    max_sp = int(_safe_db(mob, "max_sp", 0) or 0)
    if max(intel, wis) >= max(14, stre + 4) or (max_sp >= 80 and max(intel, wis) > stre):
        return "caster"
    if max_sp >= 50 and stre >= 12:
        return "hybrid"
    return "fighter"


def _is_tough_or_boss(mob):
    level = int(_safe_db(mob, "level", 1) or 1)
    if level >= 15:
        return True
    for flag in ("is_boss", "boss", "is_raid_boss", "sovereign_boss", "equipment_mob", "room_lock_tier"):
        if _safe_db(mob, flag, False):
            return True
    return False


def _mob_identity_key(mob):
    slot = _safe_db(mob, "spawn_slot", "") or _safe_db(mob, "template_id", "") or _safe_db(mob, "mob_id", "")
    key = str(_safe_db(mob, "species_original_name", "") or getattr(mob, "key", "") or "mob")
    oid = getattr(mob, "id", None) or getattr(mob, "pk", None) or id(mob)
    return "%s|%s|%s" % (slot, key, oid)


def _seeded_rng(seed_str, mob_key):
    digest = hashlib.sha256(("%s::%s" % (seed_str, mob_key)).encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


# ---------------------------------------------------------------------------
# Public profile & scouting API
# ---------------------------------------------------------------------------

def get_mob_reboot_profile(mob):
    """
    Return the deterministic-for-this-reboot guild kit and special effects for mob.
    Cached on mob.ndb._reboot_profile keyed by active reboot seed.
    Never modifies mob.db.loot, mob.db.equipment, mob.db.worn, or mob.db.wielded.
    """
    seed = get_reboot_seed()
    ndb = getattr(mob, "ndb", None)
    if ndb is not None:
        cached = getattr(ndb, "_reboot_profile", None)
        if isinstance(cached, dict) and cached.get("reboot_seed") == seed:
            return cached

    archetype = infer_mob_archetype(mob)
    pool = ARCHETYPE_GUILDS[archetype]
    rng = _seeded_rng(seed, _mob_identity_key(mob))

    guild = rng.choice(pool)
    all_guild_abilities = list(GUILD_ABILITIES[guild])
    tough = _is_tough_or_boss(mob)

    # Roll 3 abilities on standard mobs, 4 on tough/boss mobs (3 to 5 supported).
    ab_count = min(len(all_guild_abilities), 4 if tough else 3)
    abilities = rng.sample(all_guild_abilities, ab_count)

    # Roll 1 special effect on standard/mid-tier mobs, 2 on tough/boss mobs.
    fx_count = 2 if tough else 1
    effect_keys = rng.sample(list(SPECIAL_EFFECT_KEYS), fx_count)
    effects = [
        {
            "key": k,
            "name": SPECIAL_EFFECTS[k]["name"],
            "look_clue": SPECIAL_EFFECTS[k]["look_clue"],
            "scout_tell": SPECIAL_EFFECTS[k]["scout_tell"],
        }
        for k in effect_keys
    ]

    stance = GUILD_LOOK_STANCES.get(guild, "a %s fighting posture" % guild)
    if len(effects) == 1:
        aura_clue = "It holds %s, and %s." % (stance, effects[0]["look_clue"])
    else:
        aura_clue = "It holds %s; %s, and %s." % (
            stance,
            effects[0]["look_clue"],
            effects[1]["look_clue"],
        )

    profile = {
        "reboot_seed": seed,
        "archetype": archetype,
        "guild": guild,
        "abilities": abilities,
        "effects": effects,
        "effect_keys": tuple(effect_keys),
        "tier": "boss" if tough else "standard",
        "aura_clue": aura_clue,
    }

    if ndb is not None:
        try:
            ndb._reboot_profile = profile
        except Exception:
            pass
    return profile


def format_mob_scout_lines(mob, detailed=False):
    """
    Format plain-text scouting lines for look (detailed=False) or
    consider / Witch probe (detailed=True).
    """
    profile = get_mob_reboot_profile(mob)
    if not detailed:
        return [profile["aura_clue"]]

    ab_names = ", ".join(a["name"] for a in profile["abilities"])
    fx_tells = "; ".join(e["scout_tell"] for e in profile["effects"])
    lines = [
        "Reboot kit (%s): %s guild." % (profile["archetype"], profile["guild"]),
        "Known arts: %s." % ab_names,
        "Special effects: %s." % fx_tells,
    ]
    return lines


# ---------------------------------------------------------------------------
# Party targeting helper (Sebastian 30 Dec 2026 rule)
# ---------------------------------------------------------------------------

def _is_alive_in_room(obj, room):
    if obj is None:
        return False
    hp = _safe_db(obj, "hp", 1)
    if int(hp or 0) <= 0:
        return False
    if room is not None and getattr(obj, "location", None) != room:
        return False
    return True


def _resolve_party_targets(mob, primary_target, room, target_kind, rng=None):
    """
    Resolve monster attack targets under Sebastian's party targeting rules:
    - physical: ALWAYS Position 1 (tank) while alive in the room.
    - single_spell: Position 1 most of the time (75%), sometimes Position 2 (25%),
      never P3+ while P1 or P2 are alive.
    - aoe_spell: ALWAYS the entire alive party in the room.
    Falls back cleanly to [primary_target] when solo.
    """
    rng = rng or random
    room = room or getattr(primary_target, "location", None) or getattr(mob, "location", None)

    # Prefer shared helpers if another worker exposes them on world.party or world.party_system.
    for mod_name in ("world.party", "world.party_system"):
        try:
            mod = __import__(mod_name, fromlist=["get_physical_target", "get_spell_target", "get_aoe_targets"])
            if target_kind == "physical" and hasattr(mod, "get_physical_target"):
                t = mod.get_physical_target(primary_target, room=room)
                if t is not None:
                    return [t]
            elif target_kind == "single_spell" and hasattr(mod, "get_spell_target"):
                t = mod.get_spell_target(primary_target, room=room)
                if t is not None:
                    return [t]
            elif target_kind == "aoe_spell" and hasattr(mod, "get_aoe_targets"):
                ts = list(mod.get_aoe_targets(primary_target, room=room) or [])
                if ts:
                    return ts
        except Exception:
            pass

    # Fallback directly onto world.party_system.
    try:
        from world import party_system

        party = party_system.party_of(primary_target)
        if not party:
            return [primary_target] if _is_alive_in_room(primary_target, room) else []

        alive_members = []
        for member in party_system.members_of(party):
            if _is_alive_in_room(member, room):
                pos = party_system.position_of(party, member)
                alive_members.append((pos if pos > 0 else 99, member))
        alive_members.sort(key=lambda item: item[0])

        if not alive_members:
            return [primary_target] if _is_alive_in_room(primary_target, room) else []

        if target_kind == "aoe_spell":
            return [m for _, m in alive_members]

        by_pos = {pos: m for pos, m in alive_members}
        p1 = by_pos.get(1)
        p2 = by_pos.get(2)

        if target_kind == "physical":
            if p1 is not None:
                return [p1]
            return [alive_members[0][1]]

        # single_spell: ~75% P1, ~25% P2 when both alive; never P3+ while P1/P2 alive.
        if p1 is not None and p2 is not None:
            return [p1] if rng.random() < 0.75 else [p2]
        if p1 is not None:
            return [p1]
        if p2 is not None:
            return [p2]
        return [alive_members[0][1]]
    except Exception:
        return [primary_target] if _is_alive_in_room(primary_target, room) else []


# ---------------------------------------------------------------------------
# Combat execution hooks
# ---------------------------------------------------------------------------

def _mob_short_name(mob):
    try:
        from world import combat_prose
        return combat_prose.short_combat_name(mob).capitalize()
    except Exception:
        return str(_safe_db(mob, "short_name", None) or getattr(mob, "key", "The monster")).capitalize()


def _base_special_damage(mob, mult=1.0, rng=None):
    rng = rng or random
    low = int(_safe_db(mob, "dmg_min", 2) or 2)
    high = int(_safe_db(mob, "dmg_max", max(low + 2, 4)) or max(low + 2, 4))
    level = int(_safe_db(mob, "level", 1) or 1)
    raw = rng.randint(max(1, low), max(low, high))
    # Gentle scaling by multiplier without blowing past intended combat math.
    scaled = int(round(raw * float(mult)))
    # Respect blood_enrage below 30% HP.
    hp = int(_safe_db(mob, "hp", 1) or 1)
    max_hp = max(1, int(_safe_db(mob, "max_hp", hp) or hp))
    profile = get_mob_reboot_profile(mob)
    # Level 1 and 2 monsters never blood enrage; when a monster does rage, it hits hard.
    if level >= 3 and "blood_enrage" in profile["effect_keys"] and (hp / float(max_hp)) <= 0.30:
        scaled = max(max(4, level * 2), int(round(scaled * 1.85)))
    return max(1 if level < 3 else max(3, level), scaled)


def _apply_damage_to_target(target, dmg):
    cur = int(_safe_db(target, "hp", 0) or 0)
    new_hp = cur - int(dmg)
    target.db.hp = new_hp
    return max(0, int(dmg))


def _drain_sp(target, amount):
    cur = int(_safe_db(target, "sp", 0) or 0)
    if cur <= 0:
        return 0
    drained = min(cur, max(1, int(amount)))
    target.db.sp = cur - drained
    return drained


def _heal_mob(mob, amount):
    if amount <= 0:
        return 0
    cur = int(_safe_db(mob, "hp", 0) or 0)
    mx = int(_safe_db(mob, "max_hp", cur) or cur)
    if cur <= 0 or cur >= mx:
        return 0
    healed = min(mx - cur, int(amount))
    mob.db.hp = cur + healed
    return healed


def _is_gentle_starter_mob(mob):
    level = int(_safe_db(mob, "level", 1) or 1)
    if level > 2:
        return False
    try:
        from world import combat
        return bool(combat.is_gentle_starter(mob))
    except Exception:
        return False


def execute_mob_reboot_turn(mob, target, room=None, rng=None, force_trigger=False):
    """
    Execute the monster's per-reboot guild ability and passive/threshold effects
    for one combat round.

    Returns a structured dict with damage, targets, effects_fired, lines (for
    primary target), room_lines, and per_target_lines.
    """
    rng = rng or random
    room = room or getattr(target, "location", None) or getattr(mob, "location", None)
    profile = get_mob_reboot_profile(mob)
    result = {
        "triggered": False,
        "guild": profile["guild"],
        "archetype": profile["archetype"],
        "ability": None,
        "target_kind": None,
        "targets": [],
        "damage_by_target": {},
        "total_damage": 0,
        "effects_fired": [],
        "lines": [],
        "room_lines": [],
        "per_target_lines": {},
    }

    if int(_safe_db(mob, "hp", 0) or 0) <= 0:
        return result
    mob_level = int(_safe_db(mob, "level", 1) or 1)
    if not force_trigger and (_is_gentle_starter_mob(mob) or mob_level <= 2):
        return result

    name = _mob_short_name(mob)
    effect_keys = profile["effect_keys"]
    ndb = getattr(mob, "ndb", None)
    round_num = int(getattr(ndb, "_reboot_round", 0) or 0) + 1 if ndb is not None else 1
    if ndb is not None:
        try:
            ndb._reboot_round = round_num
        except Exception:
            pass

    def _add_line(victim, personal_line, room_line=None):
        result["per_target_lines"].setdefault(victim, []).append(personal_line)
        if victim is target:
            result["lines"].append(personal_line)
        if room_line:
            result["room_lines"].append(room_line)

    # 1. Threshold check: Frost Nova at <= 50% HP (once per fight).
    hp = int(_safe_db(mob, "hp", 1) or 1)
    max_hp = max(1, int(_safe_db(mob, "max_hp", hp) or hp))
    frost_done = bool(getattr(ndb, "_frost_nova_fired", False)) if ndb is not None else False
    # Big specials like Frost Nova only fire on level 5+ creatures where it makes sense (never small critters).
    _critter_words = ("toad", "frog", "rat", "mouse", "bug", "caterpillar", "beetle",
                      "snail", "slug", "rabbit", "bunny", "crab", "shrimp", "gull", "bird", "worm")
    _mkey = str(getattr(mob, "key", "") or "").lower()
    _is_small_critter = any(w in _mkey for w in _critter_words)
    if (
        mob_level >= 5
        and not _is_small_critter
        and "frost_nova_threshold" in effect_keys
        and not frost_done
        and (hp / float(max_hp)) <= 0.50
    ):
        if ndb is not None:
            ndb._frost_nova_fired = True
        aoe_targets = _resolve_party_targets(mob, target, room, "aoe_spell", rng=rng)
        nova_dmg = max(mob_level * 2, _base_special_damage(mob, mult=1.65, rng=rng))
        result["effects_fired"].append("frost_nova_threshold")
        for victim in aoe_targets:
            dealt = _apply_damage_to_target(victim, nova_dmg)
            result["damage_by_target"][victim] = result["damage_by_target"].get(victim, 0) + dealt
            result["total_damage"] += dealt
            if victim not in result["targets"]:
                result["targets"].append(victim)
            _add_line(
                victim,
                "%s erupts in a Frost Nova, freezing you for %d cold damage!" % (name, dealt),
                "%s erupts in a Frost Nova, freezing %s!" % (name, getattr(victim, "key", "someone")),
            )

    # 2. Passive round aura effects.
    if "mana_leech_aura" in effect_keys:
        aura_targets = _resolve_party_targets(mob, target, room, "aoe_spell", rng=rng)
        drained_any = False
        for victim in aura_targets:
            drained = _drain_sp(victim, max(2, int(_safe_db(mob, "level", 5) or 5) // 4 + 2))
            if drained > 0:
                drained_any = True
                _add_line(
                    victim,
                    "%s's mana leech aura drains %d SP from you." % (name, drained),
                )
        if drained_any:
            result["effects_fired"].append("mana_leech_aura")

    if "cinder_trail" in effect_keys:
        cinder_targets = _resolve_party_targets(mob, target, room, "aoe_spell", rng=rng)
        cinder_dmg = max(1, int(_safe_db(mob, "dmg_min", 2) or 2) // 2)
        if cinder_targets:
            result["effects_fired"].append("cinder_trail")
            for victim in cinder_targets:
                dealt = _apply_damage_to_target(victim, cinder_dmg)
                result["damage_by_target"][victim] = result["damage_by_target"].get(victim, 0) + dealt
                result["total_damage"] += dealt
                if victim not in result["targets"]:
                    result["targets"].append(victim)
                _add_line(
                    victim,
                    "Smoldering cinders around %s sear you for %d fire damage." % (name, dealt),
                )

    if "spell_ward_pulse" in effect_keys and ndb is not None:
        ndb._spell_ward_active = (round_num % 3 == 0)
        if ndb._spell_ward_active:
            result["effects_fired"].append("spell_ward_pulse")
            result["lines"].append("Runic wards flare around %s, dampening incoming spells." % name)

    if "shadow_veil" in effect_keys and ndb is not None:
        ndb._shadow_veil_active = (round_num % 4 == 0)
        if ndb._shadow_veil_active:
            result["effects_fired"].append("shadow_veil")
            result["lines"].append("%s blurs behind a shifting shadow veil." % name)

    if "guardian_aegis" in effect_keys and ndb is not None and (round_num % 4 == 1):
        ndb._guardian_aegis_ready = True

    # 3. Roll guild ability execution.
    trigger_chance = 0.60 if profile["tier"] == "boss" else 0.45
    if not force_trigger and rng.random() > trigger_chance:
        return result

    ability = rng.choice(profile["abilities"])
    target_kind = ability["target_kind"]
    victims = _resolve_party_targets(mob, target, room, target_kind, rng=rng)
    if not victims:
        return result

    result["triggered"] = True
    result["ability"] = ability
    result["target_kind"] = target_kind
    ab_dmg_total = 0

    for victim in victims:
        dmg = _base_special_damage(mob, mult=ability.get("mult", 1.15), rng=rng)
        dealt = _apply_damage_to_target(victim, dmg)
        ab_dmg_total += dealt
        result["damage_by_target"][victim] = result["damage_by_target"].get(victim, 0) + dealt
        result["total_damage"] += dealt
        if victim not in result["targets"]:
            result["targets"].append(victim)

        vname = getattr(victim, "key", "someone")
        _add_line(
            victim,
            "%s %s you with %s for %d %s damage." % (
                name,
                ability["verb"],
                ability["name"],
                dealt,
                ability["dmg_type"],
            ),
            "%s %s %s with %s." % (name, ability["verb"], vname, ability["name"]),
        )

        # Ability secondary riders.
        if ability.get("sp_drain"):
            drained = _drain_sp(victim, ability["sp_drain"])
            if drained > 0:
                _add_line(victim, "%s drains %d SP from you." % (ability["name"], drained))

        if ability.get("sunder") or "armor_sunder" in effect_keys:
            vndb = getattr(victim, "ndb", None)
            if vndb is not None:
                stacks = min(5, int(getattr(vndb, "_sunder_stacks", 0) or 0) + 1)
                vndb._sunder_stacks = stacks
            if "armor_sunder" in effect_keys and "armor_sunder" not in result["effects_fired"]:
                result["effects_fired"].append("armor_sunder")
            _add_line(victim, "Your armor cracks under the blow.")

        if ability.get("bleed") or "venomous_blade" in effect_keys:
            dot_dmg = max(1, dealt // 4)
            _apply_damage_to_target(victim, dot_dmg)
            result["damage_by_target"][victim] = result["damage_by_target"].get(victim, 0) + dot_dmg
            result["total_damage"] += dot_dmg
            if "venomous_blade" in effect_keys:
                if "venomous_blade" not in result["effects_fired"]:
                    result["effects_fired"].append("venomous_blade")
                _add_line(victim, "Venom burns in your veins for %d poison damage." % dot_dmg)
            else:
                _add_line(victim, "The wound bleeds for %d extra damage." % dot_dmg)

        if ability.get("stagger") or "earthshaker_stomp" in effect_keys:
            if "earthshaker_stomp" in effect_keys and "earthshaker_stomp" not in result["effects_fired"]:
                result["effects_fired"].append("earthshaker_stomp")
            _add_line(victim, "The impact briefly staggers your footing.")

    # Self-heal from ability or vampiric_strikes.
    heal_pct = float(ability.get("self_heal_pct", 0.0) or 0.0)
    if "vampiric_strikes" in effect_keys:
        heal_pct += 0.15
        result["effects_fired"].append("vampiric_strikes")
    if heal_pct > 0 and ab_dmg_total > 0:
        healed = _heal_mob(mob, max(1, int(round(ab_dmg_total * heal_pct))))
        if healed > 0:
            result["lines"].append("%s siphons vitality and recovers %d HP." % (name, healed))

    # Soul Tether party splash curse.
    if "soul_tether" in effect_keys and ab_dmg_total > 0:
        party_members = _resolve_party_targets(mob, target, room, "aoe_spell", rng=rng)
        splash = max(1, ab_dmg_total // 4)
        splashed = False
        for member in party_members:
            if member in victims and len(party_members) > 1:
                continue
            dealt = _apply_damage_to_target(member, splash)
            result["damage_by_target"][member] = result["damage_by_target"].get(member, 0) + dealt
            result["total_damage"] += dealt
            splashed = True
            _add_line(
                member,
                "A dark soul tether lashes across you for %d dark damage." % dealt,
            )
        if splashed:
            result["effects_fired"].append("soul_tether")

    return result


def on_mob_hit_effects(mob, attacker, dmg, is_spell=False, room=None, rng=None):
    """
    Trigger reactive reboot special effects when a player lands a melee or
    spell hit on a monster.
    """
    rng = rng or random
    room = room or getattr(attacker, "location", None) or getattr(mob, "location", None)
    profile = get_mob_reboot_profile(mob)
    effect_keys = profile["effect_keys"]
    name = _mob_short_name(mob)
    ndb = getattr(mob, "ndb", None)

    out = {
        "retaliation_damage": 0,
        "damage_absorbed": 0,
        "effects_fired": [],
        "lines": [],
        "room_lines": [],
    }
    dmg = int(dmg or 0)
    if dmg <= 0 or attacker is None:
        return out

    # Guardian Aegis: absorb half of first big hit each cycle.
    if "guardian_aegis" in effect_keys and ndb is not None:
        if getattr(ndb, "_guardian_aegis_ready", True):
            ndb._guardian_aegis_ready = False
            absorbed = max(1, dmg // 2)
            _heal_mob(mob, absorbed)
            out["damage_absorbed"] += absorbed
            out["effects_fired"].append("guardian_aegis")
            out["lines"].append("%s's Guardian Aegis absorbs %d damage." % (name, absorbed))

    # Iron Resolve: shave 15% of incoming damage below 50% HP.
    hp = int(_safe_db(mob, "hp", 0) or 0)
    max_hp = max(1, int(_safe_db(mob, "max_hp", max(1, hp)) or max(1, hp)))
    if "iron_resolve" in effect_keys and hp > 0 and (hp / float(max_hp)) <= 0.50:
        shaved = max(1, int(round(dmg * 0.15)))
        _heal_mob(mob, shaved)
        out["damage_absorbed"] += shaved
        out["effects_fired"].append("iron_resolve")

    # Spell Ward Pulse: reduce spell damage while ward is active.
    if is_spell and "spell_ward_pulse" in effect_keys and ndb is not None and getattr(ndb, "_spell_ward_active", False):
        warded = max(1, int(round(dmg * 0.30)))
        _heal_mob(mob, warded)
        out["damage_absorbed"] += warded
        out["effects_fired"].append("spell_ward_pulse")
        out["lines"].append("%s's Spell Ward Pulse dampens %d spell damage." % (name, warded))

    # Molten Thorns: reflect fire damage on melee hits.
    if not is_spell and "molten_thorns" in effect_keys:
        refl = max(1, int(round(dmg * 0.15)))
        _apply_damage_to_target(attacker, refl)
        out["retaliation_damage"] += refl
        out["effects_fired"].append("molten_thorns")
        out["lines"].append("Molten thorns on %s sear you back for %d fire damage." % (name, refl))

    # Static Discharge: shock retaliation on spell hits.
    if is_spell and "static_discharge" in effect_keys:
        shock = max(1, int(round(dmg * 0.18)))
        _apply_damage_to_target(attacker, shock)
        out["retaliation_damage"] += shock
        out["effects_fired"].append("static_discharge")
        out["lines"].append("Static discharge arcs from %s, shocking you for %d lightning damage." % (name, shock))

    # Arcane Feedback: punishes consecutive spell chaining.
    if is_spell and "arcane_feedback" in effect_keys:
        chain = int(getattr(ndb, "_spell_chain", 0) or 0) + 1 if ndb is not None else 2
        if ndb is not None:
            ndb._spell_chain = chain
        if chain >= 2:
            backlash = max(2, int(round(dmg * 0.15)))
            _apply_damage_to_target(attacker, backlash)
            out["retaliation_damage"] += backlash
            out["effects_fired"].append("arcane_feedback")
            out["lines"].append("Arcane feedback from %s lashes back for %d arcane damage." % (name, backlash))
    elif not is_spell and ndb is not None:
        ndb._spell_chain = 0

    # Blood Enrage alert on first drop <= 30% HP.
    if "blood_enrage" in effect_keys and hp > 0 and (hp / float(max_hp)) <= 0.30:
        if ndb is None or not getattr(ndb, "_blood_enrage_announced", False):
            if ndb is not None:
                ndb._blood_enrage_announced = True
            out["effects_fired"].append("blood_enrage")
            out["lines"].append("%s flies into a Blood Enrage, striking much harder!" % name)

    # Frost Nova Threshold on dropping <= 50% HP from a hit.
    frost_done = bool(getattr(ndb, "_frost_nova_fired", False)) if ndb is not None else False
    if "frost_nova_threshold" in effect_keys and not frost_done and hp > 0 and (hp / float(max_hp)) <= 0.50:
        if ndb is not None:
            ndb._frost_nova_fired = True
        aoe_targets = _resolve_party_targets(mob, attacker, room, "aoe_spell", rng=rng)
        nova_dmg = _base_special_damage(mob, mult=1.05, rng=rng)
        out["effects_fired"].append("frost_nova_threshold")
        for victim in aoe_targets:
            dealt = _apply_damage_to_target(victim, nova_dmg)
            if victim is attacker:
                out["retaliation_damage"] += dealt
                out["lines"].append("%s erupts in a Frost Nova, freezing you for %d cold damage!" % (name, dealt))
            else:
                out["room_lines"].append("%s erupts in a Frost Nova, freezing %s!" % (name, getattr(victim, "key", "someone")))

    return out
