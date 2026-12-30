"""
Progressive Mastery-Gated Spell & Skill Help for HOLM.

The higher a character's mastery of a spell or skill (0% to 100%), the more
information unlocks in 'help <spell/skill>':
  - Tier 1 (0 to 24%): Crisp 1-line summary only.
  - Tier 2 (25 to 59%): Tactical mechanics (terrain bonuses, conductivity, costs/tips).
  - Tier 3 (60 to 89%): Cross-class synergies (Druid clouds, insulated boots, detonations).
  - Tier 4 (90 to 100%): Deep master secrets, exact scaling formulas, and hidden interactions.
"""

from world import guilds as G

TIER_THRESHOLDS = (25, 60, 90)


PROGRESSIVE_ENTRIES = {
    "lightning bolt": {
        "title": "Lightning Bolt",
        "kind": "Spell",
        "usage": "cast lightning bolt <monster>",
        "aliases": ("lightning", "lbolt", "bolt"),
        "school_keys": ("lightning", "lightning mastery", "lightning_mastery", "electric_focus"),
        "tier1": "Hurls a jagged bolt of crackling lightning at a single foe.",
        "tier2": (
            "Terrain & Conductivity: On wet ground (swamps, harbors, sewers, or Drenching Squall), "
            "damage jumps by +35%, but imperfect mastery risks a painful wet-ground backfire. "
            "High-altitude rooms (mountains, ridges, watchtowers) boost power by +30%."
        ),
        "tier3": (
            "Synergies & Counters: Pair with a Druid's Thunderhead (+40% damage and an extra arc target) "
            "or Drenching Squall (creates wet ground anywhere). Wear insulated boots from a Dwarf or Troll "
            "workshop to eliminate wet-ground backfire completely."
        ),
        "tier4": (
            "Master Secrets: Exact wet backfire formula is max(5%, (100 - mastery) * 0.55%), dropping to "
            "0% at 100% mastery or with insulated boots. Stacking Wet Ground + High Altitude + Thunderhead "
            "multiplies damage by 1.35 * 1.30 * 1.40 (2.46x) with forked arc splash."
        ),
    },
    "chain lightning": {
        "title": "Chain Lightning",
        "kind": "Spell",
        "usage": "cast chain lightning [monster]",
        "aliases": ("chain", "clightning"),
        "school_keys": ("lightning", "lightning mastery", "lightning_mastery", "electric_focus"),
        "tier1": "Unleashes forked arcs of lightning across hostile monsters in the room.",
        "tier2": (
            "Terrain & Conductivity: Conducts across wet ground for +35% damage, with wet-ground backfire "
            "danger if your Lightning Mastery is below 100%. High-altitude air adds +30% damage."
        ),
        "tier3": (
            "Synergies & Counters: Under a Druid's Thunderhead (+40% damage), arcs supercharge and leap "
            "violently between targets. Insulated boots protect both caster and wet party members from stray return arcs."
        ),
        "tier4": (
            "Master Secrets: Backfire shock deals 30% of boosted spell damage to the caster and 60% of that "
            "to uninsulated wet allies. At 100% mastery, you ground the return current automatically (0% backfire)."
        ),
    },
    "shocking grasp": {
        "title": "Shocking Grasp",
        "kind": "Spell",
        "usage": "cast shocking grasp <monster>",
        "aliases": ("shock", "grasp"),
        "school_keys": ("lightning", "lightning mastery", "lightning_mastery", "electric_focus"),
        "tier1": "Delivers a tight, low-cost jolt of close-range electric force into one foe.",
        "tier2": (
            "Terrain & Conductivity: Cheap SP cost makes it ideal for testing wet ground (+35% damage) "
            "or mountain ridges (+30% damage), though wet ground still carries backfire risk below 100% mastery."
        ),
        "tier3": (
            "Synergies & Counters: Under a Druid's Thunderhead (+40% damage), even Shocking Grasp forks "
            "a secondary arc onto a second hostile target in the room. Insulated boots cancel wet backfire."
        ),
        "tier4": (
            "Master Secrets: Fast, reliable mastery builder for Lightning casters. Reaching 100% mastery "
            "removes all wet-ground backfire across every electric spell you cast."
        ),
    },
    "call lightning": {
        "title": "Call Lightning",
        "kind": "Spell",
        "usage": "cast call lightning [monster]",
        "aliases": ("call_lightning", "call tempest"),
        "school_keys": ("lightning", "lightning mastery", "lightning_mastery", "druid_clouds"),
        "tier1": "Calls down a booming spear of sky-lightning upon your enemies.",
        "tier2": (
            "Terrain & Conductivity: Gains +30% power on high peaks and watchtowers, and +35% on wet ground "
            "(with backfire risk below 100% mastery)."
        ),
        "tier3": (
            "Synergies & Counters: Druids can open with Drenching Squall then Thunderhead to stack wet-ground "
            "and storm-cloud bonuses (+35% and +40%) before dropping Call Lightning."
        ),
        "tier4": (
            "Master Secrets: Combines Druid celestial sky attunement with full elemental terrain scaling "
            "(up to 2.46x before sky bonuses) and forks an extra arc under an active Thunderhead."
        ),
    },
    "spark": {
        "title": "Spark",
        "kind": "Spell",
        "usage": "cast spark <monster>",
        "aliases": ("sparks",),
        "school_keys": ("lightning", "lightning mastery", "spellcraft"),
        "tier1": "Snaps a bright bead of electric arcane force at one foe.",
        "tier2": (
            "Terrain & Conductivity: Counts as an electric spell, gaining +35% on wet ground and +30% at "
            "high altitude. Watch for wet-ground backfire until you master it or wear insulated boots."
        ),
        "tier3": (
            "Synergies & Counters: Boosted +40% with an extra arc target whenever a Druid maintains a "
            "Thunderhead cloud overhead."
        ),
        "tier4": (
            "Master Secrets: At 4 SP base cost, Spark is the cheapest way to trigger Thunderhead arc splashes "
            "and train Lightning Mastery safely up to 100%."
        ),
    },
    "thunderhead": {
        "title": "Thunderhead (Druid Cloud)",
        "kind": "Spell",
        "usage": "cast thunderhead  (or: cloud thunderhead)",
        "aliases": ("summon thunderhead", "storm cloud", "lightning cloud"),
        "school_keys": ("druid_clouds", "druid clouds", "call_clouds"),
        "tier1": "Summons a crackling storm cloud overhead for 90 seconds.",
        "tier2": (
            "Tactical Mechanics: Costs 10 SP and lasts 90s. Boosts every Lightning spell cast in the room "
            "by +40% and forks an extra arc onto a second hostile target."
        ),
        "tier3": (
            "Synergies & Counters: Buffs both the Druid and any allied Lightning Mage in the room. "
            "Cast Drenching Squall first if you want wet-ground conductivity (+35%) in a dry street."
        ),
        "tier4": (
            "Master Secrets: Room wet_until persists even after you replace a Drenching Squall with a "
            "Thunderhead, letting one Druid stack both +35% wet ground and +40% Thunderhead together."
        ),
    },
    "squall": {
        "title": "Drenching Squall (Druid Cloud)",
        "kind": "Spell",
        "usage": "cast squall  (or: cloud squall)",
        "aliases": ("drenching squall", "rain cloud", "summon squall"),
        "school_keys": ("druid_clouds", "druid clouds", "call_clouds"),
        "tier1": "Summons a cold rain cloud that soaks the room for 90 seconds.",
        "tier2": (
            "Tactical Mechanics: Costs 8 SP. Turns any dry room into wet ground for 90s, dampens Fire "
            "spells by -25%, and immediately douses active burning or a Blood Bar blaze."
        ),
        "tier3": (
            "Synergies & Counters: Sets up Lightning Mages for +35% wet-ground arcs anywhere in the world, "
            "and shuts down enemy fire casters or a runaway Blood Bar."
        ),
        "tier4": (
            "Master Secrets: Because wet_until stays active for the full 90s, you can immediately follow "
            "Drenching Squall with Thunderhead to deliver a double-boosted storm combo."
        ),
    },
    "acid mist": {
        "title": "Acid Mist (Druid Cloud)",
        "kind": "Spell",
        "usage": "cast acid mist  (or: cloud acid mist)",
        "aliases": ("acid_mist", "acid cloud", "summon acid mist"),
        "school_keys": ("druid_clouds", "druid clouds", "call_clouds"),
        "tier1": "Fills the room with biting green vapor that corrodes enemy armor for 60 seconds.",
        "tier2": (
            "Tactical Mechanics: Costs 10 SP and lasts 60s. Hostile monsters inside the mist take +20% "
            "extra physical damage from melee weapons and strikes."
        ),
        "tier3": (
            "Synergies & Counters: Volatile to Fire! If any caster throws a Fire spell (such as Fire Wave) "
            "into Acid Mist, the entire cloud detonates for bonus AoE fire damage."
        ),
        "tier4": (
            "Master Secrets: Detonation deals 50% of the triggering fire spell's base damage as bonus AoE "
            "fire to every hostile in the room and consumes the mist. Let warriors chew through stripped "
            "armor first, then detonate as a finisher."
        ),
    },
    "alchemy": {
        "title": "Alchemy",
        "kind": "Skill",
        "usage": "craft <recipe>  |  look <concoction>",
        "aliases": ("mastery of alchemy", "mastery_of_alchemy", "brewing"),
        "school_keys": ("mastery_of_alchemy", "alchemy"),
        "tier1": "Distills reagents, herbs, and monster parts into potions, bombs, and experimental blends.",
        "tier2": (
            "Tactical Mechanics: Higher Alchemy Mastery improves potion potency, reduces fizzled brews, "
            "and unlocks identification of volatile reagents."
        ),
        "tier3": (
            "Synergies & Counters: Mechanical blenders from Dwarf and Troll workshops let Alchemists "
            "experiment with strange reagents; even failed duds can hide secret world interactions."
        ),
        "tier4": (
            "Master Secrets: At high Alchemy Mastery, inspecting failed blends ('look <dud>') reveals "
            "hidden system tips for off-label uses on graves, blades, and creatures."
        ),
    },
    "purify corpse": {
        "title": "Purify Corpse (Paladin Pyre)",
        "kind": "Skill",
        "usage": "use purify corpse  (or: burn corpse)",
        "aliases": ("burn corpse", "pyre", "purify"),
        "school_keys": ("purify corpse", "dawnweaver"),
        "tier1": "Consumes a fallen corpse in sacred fire, restoring vigor and consecrating the ground.",
        "tier2": (
            "Tactical Mechanics: Restores SP and EP and grants Righteous Fervor (+damage and +hit). "
            "Prevents scavengers and necromancers from harvesting the body."
        ),
        "tier3": (
            "Synergies & Counters: Purification rewards are doubled on undead or evil corpses, and "
            "sacred fire can cleanse cursed ground laid down by dark rituals."
        ),
        "tier4": (
            "Master Secrets: Chaining Purify Corpse across a crypt keeps Righteous Fervor permanently "
            "active while starving enemy necromancy of reagents."
        ),
    },
    "ultraviolet sight": {
        "title": "Ultraviolet Sight",
        "kind": "Skill",
        "usage": "uv [on | off | train]",
        "aliases": ("uv", "ultraviolet", "ultraviolet_sight", "uvsight"),
        "school_keys": ("ultraviolet sight", "ultraviolet_sight", "spellcraft"),
        "tier1": "Shifts your vision into the ultraviolet spectrum to spot invisible markings.",
        "tier2": (
            "Tactical Mechanics: Innate and cheap to train for Mind Flayers; also learnable by high-mastery "
            "Arcane and Illusionist casters. Toggle anytime with 'uv on' or 'uv off'."
        ),
        "tier3": (
            "Synergies & Counters: Reveals hidden cave runes, riddle clues, faint magical traps, and "
            "faded blood-curse residue in rooms that look completely bare to normal sight."
        ),
        "tier4": (
            "Master Secrets: Pair Ultraviolet Sight with an ally's Infrared Sight in dark crypts: UV "
            "exposes traps and secret glyphs while IR maps warm ambushers and flags cold undead."
        ),
    },
    "infrared sight": {
        "title": "Infrared Sight",
        "kind": "Skill",
        "usage": "ir [on | off | train]",
        "aliases": ("ir", "infrared", "infrared_sight", "irsight"),
        "school_keys": ("infrared sight", "infrared_sight"),
        "tier1": "Reads body heat to track warm-blooded targets in total darkness.",
        "tier2": (
            "Tactical Mechanics: Available to Drow, Dwarves, Vampires, Lizardmen, Gnolls, and Ranger or "
            "Assassin guilds (Sylvan Warden, Nightblade). Toggle with 'ir on' or 'ir off'."
        ),
        "tier3": (
            "Synergies & Counters: Spots warm-blooded living creatures even in pitch-dark caves or while "
            "sneaking/hiding, while flagging undead and corpses as having zero heat signature."
        ),
        "tier4": (
            "Master Secrets: The cold-signature tell instantly distinguishes disguised undead, vampires, "
            "or constructs from living targets before you waste poison or blood magic on them."
        ),
    },
    "bloodburn": {
        "title": "Blood Bar",
        "kind": "Skill",
        "usage": "boom  (or: bloodburn, bb)",
        "aliases": ("bb", "blood bar"),
        "school_keys": ("bloodburn",),
        "tier1": "Ignites a full 100% Blood Bar for an explosive burst of combat power.",
        "tier2": (
            "Tactical Mechanics: Build your Blood Bar by fighting monsters. Once it reaches 100%, "
            "type 'boom' to unleash heightened strike power and fury."
        ),
        "tier3": (
            "Synergies & Counters: Watch out for Druid Drenching Squalls: a sudden rain cloud can "
            "douse active Blood Bar flames into steam!"
        ),
        "tier4": (
            "Master Secrets: Time your Blood Bar alongside a Druid's Acid Mist (+20% physical taken by foes) "
            "to maximize burst damage during boss burn phases."
        ),
    },
    "fire wave": {
        "title": "Fire Wave",
        "kind": "Spell",
        "usage": "cast fire wave [monster]",
        "aliases": ("firewave", "fw"),
        "school_keys": ("fire wave", "spellcraft"),
        "tier1": "Sweeps a rolling sheet of flame across hostile monsters in the room.",
        "tier2": (
            "Tactical Mechanics: AoE fire spell costing 10 SP. Dampened by -25% under a Druid's "
            "Drenching Squall."
        ),
        "tier3": (
            "Synergies & Counters: Casting Fire Wave inside a Druid's Acid Mist ignites the corrosive "
            "vapor in a massive shockwave, dealing bonus AoE fire damage to every hostile."
        ),
        "tier4": (
            "Master Secrets: Acid Mist detonation adds +50% of Fire Wave's base damage across all "
            "hostiles in the room and consumes the mist cleanly."
        ),
    },
}


def _clean(text):
    return " ".join(str(text or "").strip().lower().replace("_", " ").split())


def resolve_entry_key(topic):
    """Return canonical PROGRESSIVE_ENTRIES key if matched, else None."""
    q = _clean(topic)
    if not q:
        return None
    if q in PROGRESSIVE_ENTRIES:
        return q
    for key, entry in PROGRESSIVE_ENTRIES.items():
        if q == entry["title"].lower():
            return key
        for alias in entry.get("aliases", ()):
            if q == _clean(alias):
                return key
    return None


def get_character_mastery(char, topic_key, entry=None):
    """Return the character's mastery (0 to 100) for a spell or skill topic."""
    if char is None:
        return 0
    best = 0
    keys = [topic_key, topic_key.replace(" ", "_")]
    if entry:
        keys.extend(entry.get("school_keys", ()))
        keys.extend(entry.get("aliases", ()))

    try:
        from world import prestige

        for k in keys:
            val = int(prestige.mastery(char, k) or 0)
            if val > best:
                best = val
    except Exception:
        pass

    try:
        v5 = getattr(char.db, "v5_skills", None)
        if isinstance(v5, dict):
            for k in keys:
                for variant in (k, k.replace(" ", "_")):
                    val = int(v5.get(variant, 0) or 0)
                    if val > best:
                        best = val
    except Exception:
        pass

    return max(0, min(100, best))


def mastery_tier(pct):
    """Return tier 1..4 for mastery percentage 0..100."""
    pct = max(0, min(100, int(pct)))
    if pct >= 90:
        return 4
    if pct >= 60:
        return 3
    if pct >= 25:
        return 2
    return 1


def _footer_line(pct):
    pct = max(0, min(100, int(pct)))
    if pct >= 100:
        return "|Y[Mastery: MAXED (100%)]|n"
    if pct >= 90:
        return "|Y[Mastery: %d%% | Master tier unlocked]|n" % pct
    for thresh in TIER_THRESHOLDS:
        if pct < thresh:
            return "|w[Mastery: %d%% | Next insight at %d%%]|n" % (pct, thresh)
    return "|Y[Mastery: MAXED]|n"


def _render_tiers(title, kind, usage, pct, t1, t2, t3, t4, char=None):
    grace_bonus = 0
    whisper = ""
    if char is not None:
        try:
            from world import kings_grace
            grace_bonus = kings_grace.effective_mastery_bonus(char)
            if grace_bonus > 0:
                whisper = kings_grace.sovereign_whisper(char, context_kind="help")
        except Exception:
            pass
    eff_pct = min(100, int(pct) + grace_bonus)
    raw_tier = mastery_tier(pct)
    tier = mastery_tier(eff_pct)
    lines = [
        "|C=== %s (%s) ===|n" % (title, kind),
        "Usage: |w%s|n" % usage,
        "",
        t1,
    ]
    if tier >= 2 and t2:
        lines.append("")
        lines.append("|c[Tactical Mechanics]|n " + t2)
    if tier >= 3 and t3:
        lines.append("")
        lines.append("|g[Synergies & Counters]|n " + t3)
    if tier >= 4 and t4:
        lines.append("")
        lines.append("|Y[Master Secrets]|n " + t4)
    if tier > raw_tier and whisper:
        lines.append("")
        lines.append(whisper)
    lines.append("")
    if grace_bonus > 0:
        lines.append("%s  |Y(King's Grace +%d%% -> effective %d%%)|n" % (_footer_line(pct), grace_bonus, eff_pct))
    else:
        lines.append(_footer_line(pct))
    return "\n".join(lines)


def render_mastery_help(char, topic):
    """
    Render progressive mastery-gated help for any spell or skill.
    Returns formatted help string, or None if topic is not a spell or skill.
    """
    q = _clean(topic)
    if not q:
        return None

    key = resolve_entry_key(q)
    if key is not None:
        entry = PROGRESSIVE_ENTRIES[key]
        pct = get_character_mastery(char, key, entry=entry)
        return _render_tiers(
            entry["title"],
            entry["kind"],
            entry["usage"],
            pct,
            entry["tier1"],
            entry["tier2"],
            entry["tier3"],
            entry["tier4"],
            char=char,
        )

    canon = G.ABILITY_ALIASES.get(q, q)
    if canon in G.ALL_ABILITIES:
        ab = G.ALL_ABILITIES[canon]
        kind = "Spell" if ab.get("kind") == "spell" else "Skill"
        usage = ("cast %s [target]" if kind == "Spell" else "use %s [target]") % canon
        pct = get_character_mastery(char, canon)
        cost = int(ab.get("cost", 0) or 0)
        if ab.get("kind") == "spell":
            from world import prestige as _prest

            cost = int(round(cost * _prest.offensive_cost_mult(canon, char)))
        low = int(ab.get("low", 0) or 0)
        high = int(ab.get("high", 0) or 0)
        style = ab.get("style", "combat")
        t1 = ab.get("desc", "A practiced ability of the realm.")
        t2 = "Base cost: %d SP | Style: %s%s." % (
            cost,
            style,
            (" | Base power: %d to %d" % (low, high)) if high > 0 else "",
        )
        t3 = "Origin: %s guild tree. Practice in combat or train at your Guild Master to raise mastery." % ab.get("origin", "main")
        t4 = "At 100%% mastery this ability reaches full scaling and (for main guild abilities) qualifies for True Prestige."
        return _render_tiers(canon.title(), kind, usage, pct, t1, t2, t3, t4)

    try:
        from world.wildchild_guild_tree import WILDCHILD_SKILLS, WILDCHILD_SPELLS

        slug = q.replace(" ", "_")
        if slug in WILDCHILD_SPELLS:
            sp = WILDCHILD_SPELLS[slug]
            pretty = sp.get("name", topic)
            pct = get_character_mastery(char, slug)
            t1 = sp.get("desc", "A spell of the realm.")
            t2 = "Order: %s | Element: %s | Base Mana: %s." % (
                sp.get("guild", "Arcane"),
                sp.get("damage_type", "magical"),
                sp.get("mana_cost", 10),
            )
            t3 = "Scales with its guild mastery school and pairs with elemental terrain and weather."
            t4 = "Mastery at 90%+ maximizes reliability, reduces fizzles, and unlocks peak scaling."
            return _render_tiers(pretty, "Spell", "cast '%s' [at <target>]" % pretty.lower(), pct, t1, t2, t3, t4)

        if slug in WILDCHILD_SKILLS:
            sk = WILDCHILD_SKILLS[slug]
            pretty = sk.get("name", topic)
            pct = get_character_mastery(char, slug)
            t1 = sk.get("desc", "A practiced skill of the realm.")
            t2 = "Order: %s | Base Endurance: %s." % (
                sk.get("guild", "Guild"),
                sk.get("ep_cost", 5),
            )
            t3 = "Train higher ranks at your Guild Master and combine with party buffs for full effect."
            t4 = "At 90%+ mastery this skill operates at peak efficiency with minimal endurance drain."
            return _render_tiers(pretty, "Skill", "use '%s' [at <target>]" % pretty.lower(), pct, t1, t2, t3, t4)
    except Exception:
        pass

    return None
