"""
HOLM Equipment Boss Registry and 100% Database Gear Mapping.

Maps every audited piece of equipment across the HOLM codebase and live database
(Daran's 2,152-item catalog, loot_economy equipment, farmland magical loot,
Valenholm jeweler catalog, Rings of Knowledge, and live DB GameItem equipment) onto
48 named, thematic equipment bosses spanning 50,000 XP to 20,000,000 XP.

Boss mechanics draw from World of Warcraft, Diablo 2, Path of Exile, Dark Souls,
EverQuest, and classic MUDs: telegraphed AoE casts, 70% and 35% HP phase shifts,
tank-buster cleaves, enrage timers, reflective shields, add summons, elemental
vulnerabilities, and curse auras.

Metric units only. No em dashes or en dashes.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Tuple

from world.content.daran_equipment import DARAN_EQUIPMENT
from world.dharan_equipment import get_dharan_item
from world.content.loot_economy import ITEMS_CATALOG
from world.core_scales_and_artifacts import RINGS_OF_KNOWLEDGE

# Equipment slots in loot_economy.ITEMS_CATALOG (excludes food, ore, reagents, rope).
LOOT_ECONOMY_EQUIPMENT_SLOTS: Tuple[str, ...] = (
    "weapon",
    "chest",
    "helm",
    "shield",
    "boots",
    "legs",
    "gloves",
    "cloak",
    "amulet",
    "ring",
    "focus",
    "light",
    "curio",
)

XP_TIERS: Dict[int, Dict[str, Any]] = {
    1: {
        "label": "Tier 1 (Entry Elite)",
        "min_xp": 50_000,
        "max_xp": 150_000,
        "level_range": (15, 22),
        "party_size": (2, 3),
        "daran_tier_range": (1, 90),
    },
    2: {
        "label": "Tier 2 (Dungeon Champion)",
        "min_xp": 200_000,
        "max_xp": 600_000,
        "level_range": (23, 32),
        "party_size": (3, 4),
        "daran_tier_range": (91, 220),
    },
    3: {
        "label": "Tier 3 (Sanctum Warlord)",
        "min_xp": 750_000,
        "max_xp": 2_000_000,
        "level_range": (33, 45),
        "party_size": (4, 5),
        "daran_tier_range": (221, 420),
    },
    4: {
        "label": "Tier 4 (Citadel Overlord)",
        "min_xp": 2_500_000,
        "max_xp": 6_000_000,
        "level_range": (46, 60),
        "party_size": (5, 6),
        "daran_tier_range": (421, 640),
    },
    5: {
        "label": "Tier 5 (Mythic Sovereign)",
        "min_xp": 7_000_000,
        "max_xp": 12_000_000,
        "level_range": (61, 80),
        "party_size": (6, 8),
        "daran_tier_range": (641, 840),
    },
    6: {
        "label": "Tier 6 (Apex Raid Boss)",
        "min_xp": 15_000_000,
        "max_xp": 20_000_000,
        "level_range": (81, 100),
        "party_size": (8, 12),
        "daran_tier_range": (841, 1000),
    },
}


def _mech(
    name: str,
    inspiration: str,
    trigger: str,
    telegraph: str,
    counterplay: str,
) -> Dict[str, str]:
    return {
        "name": name,
        "inspiration": inspiration,
        "trigger": trigger,
        "telegraph": telegraph,
        "counterplay": counterplay,
    }


def _boss(
    key: str,
    name: str,
    title: str,
    tier: int,
    xp: int,
    rec_level: int,
    party_size: int,
    hp: int,
    dmg_min: int,
    dmg_max: int,
    armor: int,
    vulnerabilities: List[str],
    resistances: List[str],
    immunities: List[str],
    mechanics: List[Dict[str, str]],
    lair_hint: str,
    theme_keywords: Tuple[str, ...],
    slot_affinity: Tuple[str, ...],
    desc: str,
) -> Dict[str, Any]:
    return {
        "key": key,
        "name": name,
        "title": title,
        "tier": tier,
        "tier_label": XP_TIERS[tier]["label"],
        "xp": xp,
        "recommended_level": rec_level,
        "recommended_party_size": party_size,
        "hp": hp,
        "damage_min": dmg_min,
        "damage_max": dmg_max,
        "armor": armor,
        "vulnerabilities": list(vulnerabilities),
        "resistances": list(resistances),
        "immunities": list(immunities),
        "mechanics": list(mechanics),
        "lair_hint": lair_hint,
        "theme_keywords": theme_keywords,
        "slot_affinity": slot_affinity,
        "room_lock": "sealed" if (xp >= 500_000 or rec_level >= 50) else "engaged",
        "desc": desc,
        "drops": [],
    }


# ---------------------------------------------------------------------------
# 48 Named Equipment Bosses across 6 XP Tiers (50,000 XP to 20,000,000 XP)
# ---------------------------------------------------------------------------

_BOSS_DEFINITIONS: List[Dict[str, Any]] = [
    # ===================== TIER 1 (50,000 to 150,000 XP) =====================
    _boss(
        "grimjaw_gnoll_warlord",
        "Grimjaw the Gnoll Warlord",
        "Scourge of the Long Fields",
        1, 50_000, 15, 2, 1_850, 22, 36, 12,
        ["fire", "holy"], ["blunt", "poison"], ["fear"],
        [
            _mech("Pack Howl", "WoW (Hogger / Deadmines)", "phase_70",
                  "Grimjaw throws his head back and howls into the rafters.",
                  "Burn down the two gnoll bruiser adds before they stack bleed."),
            _mech("Ragged Cleave", "WoW (Warrior Bosses)", "every_3_rounds",
                  "Grimjaw drags his notched cleaver low in a wide arc.",
                  "Tank in position 1 keeps Grimjaw turned away from casters."),
            _mech("Desperate Frenzy", "Diablo 2 (Extra Fast)", "phase_35",
                  "Froth flecks Grimjaw's muzzle as his swings double in speed.",
                  "Abjurer casts weaken and tank uses defensive stance."),
        ],
        "Hidden behind a false hayloft wall in the northern Long Fields barn, guarded by four gnoll sentries.",
        ("gnoll", "bandit", "raider", "field", "farm", "yeoman", "clover", "rooster", "oat", "straw", "horseshoe", "shepherd", "corn", "reaper", "club", "cudgel", "rusty", "notched", "harbor", "goblin", "rat"),
        ("weapon", "belt", "boots", "trinket"),
        "A scarred two-meter gnoll draped in stolen farm iron and braided hides. He hoards every trinket and blade pried from travelers along the Valenholm road.",
    ),
    _boss(
        "brother_cinder_cult_abbot",
        "Brother Cinder",
        "Abbot of the Ash Chapel",
        1, 65_000, 16, 2, 2_100, 24, 38, 14,
        ["frost", "pierce"], ["fire", "holy"], ["charm"],
        [
            _mech("Censer Nova", "WoW (Scarlet Monastery)", "every_4_rounds",
                  "Brother Cinder swings his brass censer in a blinding circle of sparks.",
                  "Abjurer maintains party AoE ward before the fourth round."),
            _mech("Penance Seal", "Dark Souls (Deacons of the Deep)", "phase_70",
                  "A ring of soot-stained acolytes chants to mend the abbot's wounds.",
                  "Interrupt or slay the chanting acolyte carrying the red lantern."),
            _mech("Smoldering Litany", "EverQuest (Mistmoore)", "phase_35",
                  "Ash fills the chapel air, draining spell points each round.",
                  "Bard keeps mana regeneration song active through the finish."),
        ],
        "Reached through a sliding reliquary behind the ruined altar south of Valenholm, past two zealot wardens.",
        ("priest", "monk", "acolyte", "pilgrim", "chapel", "robe", "robes", "prayer", "candle", "cowl", "sandals", "ash", "hearth", "linen", "tunic", "vest", "chime", "rosary"),
        ("chest", "cloak", "amulet", "helm"),
        "A gaunt apostate wrapped in scorched vestments and rattling prayer beads. His chapel vault holds relics stripped from three abandoned monasteries.",
    ),
    _boss(
        "blackfang_broodmother",
        "Blackfang Broodmother",
        "Weaver of the Gossamer Pit",
        1, 80_000, 17, 3, 2_450, 26, 42, 15,
        ["fire", "slash"], ["poison", "acid"], ["web", "poison"],
        [
            _mech("Cocoon Snare", "WoW (Maexxna)", "every_4_rounds",
                  "Blackfang rears back and sprays thick white silk across the room.",
                  "Melee DPS frees the webbed ally within two rounds."),
            _mech("Brood Burst", "Diablo 2 (Arachnid Lair)", "phase_70",
                  "Three swollen egg sacs split open along the cavern wall.",
                  "Casters AoE the hatchlings before venom stacks overwhelm the tank."),
            _mech("Corrosive Spit", "Path of Exile (Weaver)", "phase_35",
                  "Green venom pools hiss beneath the broodmother's mandibles.",
                  "Witch probes fire vulnerability and bursts during phase 35."),
        ],
        "Down a silk-choked sinkhole east of the Gossamer Swamp bog, behind a wall of venomous stalkers.",
        ("spider", "web", "silk", "silken", "venom", "chitin", "fang", "swamp", "bog", "marsh", "moth", "insect", "beetle", "leech", "sleeve", "satin", "velvet"),
        ("amulet", "gloves", "bracers", "cloak"),
        "A bloated three-meter arachnid whose carapace gleams with trapped jewels and bone amulets. Adventurers who wander too deep into the swamp become her trophy rack.",
    ),
    _boss(
        "ironhide_bog_troll",
        "Ironhide the Bog Troll",
        "Breaker of Causeways",
        1, 95_000, 18, 3, 2_900, 30, 48, 18,
        ["fire", "acid"], ["blunt", "cold"], ["bleed"],
        [
            _mech("Trollish Regeneration", "EverQuest / Classic MUDs", "aura",
                  "Ironhide's torn hide knits together whenever fire is not burning him.",
                  "Keep a fire spell or flaming weapon active every two rounds."),
            _mech("Boulder Toss", "WoW (Zul'Aman)", "every_3_rounds",
                  "Ironhide wrenches a mossy boulder from the mud and aims at the backline.",
                  "Casters use ward or step behind the tank's shield wall."),
            _mech("Ground Slam", "Dark Souls (Asylum Demon)", "phase_35",
                  "Ironhide leaps upward with both fists locked overhead.",
                  "Dodge or block during the 2-round telegraph to avoid stun."),
        ],
        "Behind a waterfall curtain at the southern bend of Mill Creek, guarded by two stone-club trolls.",
        ("troll", "ogre", "giant", "hide", "pelt", "skin", "leather", "fur", "bear", "wolf", "boar", "beast", "chap", "chaps", "trousers", "pants", "mud", "peat", "moss"),
        ("legs", "boots", "chest", "belt"),
        "A hunched four-meter marsh troll whose skin has calcified into grey iron plates. He collects sturdy hides, heavy boots, and battered belts from every caravan he smashes.",
    ),
    _boss(
        "captain_saltvein",
        "Captain Saltvein",
        "Drowned Corsair of the Reef",
        1, 110_000, 19, 3, 3_200, 32, 50, 16,
        ["lightning", "holy"], ["cold", "water"], ["drown", "fear"],
        [
            _mech("Broadside Volley", "WoW (Deadmines / Freehold)", "every_4_rounds",
                  "Saltvein whistles and phantom cannon muzzles flare along the hull.",
                  "Abjurer raises party AoE ward before the cannonade lands."),
            _mech("Riptide Pull", "Path of Exile (Brine King)", "phase_70",
                  "Dark seawater surges around everyone's ankles, dragging them inward.",
                  "Tank holds position 1 and interrupts Saltvein's cutlass flurry."),
            _mech("Barnacle Aegis", "Diablo 2 (Stone Skin)", "phase_35",
                  "Living coral plates seal over Saltvein's chest, cutting physical damage.",
                  "Switch to lightning and arcane spells until the shell cracks."),
        ],
        "Inside a flooded sea cave reachable only at low tide beyond the Valenholm docks, past skeletal deckhands.",
        ("pirate", "sailor", "sea", "tide", "water", "underwater", "compass", "harbor", "fisherman", "driftwood", "brine", "pearl", "coral", "cutlass", "ship", "anchor", "salt", "reef", "river", "creek"),
        ("ring", "weapon", "cloak", "boots"),
        "A waterlogged buccaneer captain whose lungs still rattle with cold surf. His barnacle-crusted sea chest holds rings of underwater action and stolen merchant steel.",
    ),
    _boss(
        "shade_warden_kestrel",
        "Shade Warden Kestrel",
        "Exiled Ranger of the Deepwood",
        1, 125_000, 20, 3, 3_450, 34, 54, 17,
        ["fire", "blunt"], ["pierce", "nature"], ["root"],
        [
            _mech("Pinning Volley", "WoW (Hunter Bosses)", "every_3_rounds",
                  "Kestrel nocks three silver-fletched arrows and draws to his ear.",
                  "Tank taunts to absorb the volley while casters stay warded."),
            _mech("Briar Snare", "EverQuest (Plane of Growth)", "phase_70",
                  "Thorny roots erupt from the forest floor, rooting careless movers.",
                  "Cleanse or burn the snare before the follow-up aimed shot."),
            _mech("Mist Vanish", "Dark Souls (Priscilla)", "phase_35",
                  "Kestrel melts into grey woodland mist and stalks the weakest caster.",
                  "Reveal him with light or AoE before his backstab lands."),
        ],
        "At the top of a hollowed watch-oak beyond the hidden bramble arch in the Old Orchard, past elven scouts.",
        ("ranger", "scout", "hunter", "elven", "elf", "bow", "arrow", "quiver", "forest", "wood", "oak", "bark", "akubra", "watchman", "grey", "cloak", "hood", "boots", "longbow", "shortbow"),
        ("cloak", "boots", "weapon", "helm"),
        "A silent sharpshooter wrapped in mottled moss-grey wool. He hunts poachers and knights alike, stripping fine cloaks and swift boots from their packs.",
    ),
    _boss(
        "forge_overseer_brik",
        "Forge Overseer Brik",
        "Taskmaster of the Slag Pits",
        1, 140_000, 21, 3, 3_800, 36, 58, 22,
        ["cold", "lightning"], ["fire", "slash"], ["knockback"],
        [
            _mech("Molten Anvil Strike", "WoW (Blackrock Depths)", "every_3_rounds",
                  "Brik heats his forge hammer red-hot and swings for the tank's helm.",
                  "Tank pops mitigation; Abjurer weakens Brik's attack power."),
            _mech("Slag Quench", "Path of Exile (Izaro)", "phase_70",
                  "Brik kicks over a trough of boiling slag, flooding half the forge.",
                  "Abjurer shields the party against fire splash for two rounds."),
            _mech("Tempered Plate", "Diablo 2 (Iron Skin)", "phase_35",
                  "Brik hammers dents out of his own cuirass, hardening his armor.",
                  "Witch exposes cold vulnerability so casters shatter his guard."),
        ],
        "Behind a locked blast door beneath the Ember Kiln foundry, unlocked by slaying the two slag-golem guards.",
        ("forge", "smith", "dwarf", "dwarven", "iron", "steel", "hammer", "anvil", "copper", "bronze", "brass", "metal", "mail", "chain", "chainmail", "buckler", "shield", "plate", "hauberk", "coif", "flanged"),
        ("shield", "chest", "weapon", "gloves"),
        "A broad-shouldered ironwright whose apron is riveted from melted shields. Every blade and buckler forged in the lower kiln passes through his soot-black hands.",
    ),
    _boss(
        "master_tinker_voss",
        "Master Tinker Voss",
        "Clockwork Collector of the Attic",
        1, 150_000, 22, 3, 3_950, 35, 56, 18,
        ["lightning", "blunt"], ["pierce", "arcane"], ["bleed", "poison"],
        [
            _mech("Prism Beam", "WoW (Mimiron)", "every_4_rounds",
                  "Voss aligns three brass lenses and focuses a searing beam of light.",
                  "Party spreads and Abjurer casts AoE ward before beam fires."),
            _mech("Clockwork Turrets", "Path of Exile (Vaal Construct)", "phase_70",
                  "Two spinning brass wind-up turrets drop from the rafters.",
                  "Focus down the turrets immediately so they do not chip the healer."),
            _mech("Overclocked Springs", "Diablo 2 (Mana Burn)", "phase_35",
                  "Voss cranks his backpack key, draining mana on every shock hit.",
                  "Bard maintains mana song and tank interrupts his wrench combo."),
        ],
        "Up a concealed dumbwaiter shaft in the Clockwork Attic, guarded by brass sentinel automatons.",
        ("tinker", "artisan", "jeweler", "lens", "glasses", "spectacles", "goggles", "clockwork", "charm", "trinket", "talisman", "token", "brooch", "badge", "lantern", "torch", "lamp", "focus", "barter", "trader", "ring", "amulet", "necklace", "torque", "signet"),
        ("trinket", "ring", "amulet", "helm"),
        "An eccentric inventor encased in a humming brass harness lined with jeweler's loupes. His workshop cabinets overflow with rings, spectacles, and enchanted charms.",
    ),

    # ===================== TIER 2 (200,000 to 600,000 XP) =====================
    _boss(
        "viper_matriarch_slythra",
        "Viper Matriarch Slythra",
        "Empress of the Coiled Shrine",
        2, 200_000, 23, 3, 5_400, 44, 68, 22,
        ["cold", "slash"], ["poison", "acid"], ["poison"],
        [
            _mech("Serpent Lash", "WoW (Lady Vashj)", "every_3_rounds",
                  "Slythra cracks a barbed scale-whip that strips armor from the tank.",
                  "Tank rotates defensive stance; healer cleanses venom stacks."),
            _mech("Shed Skin", "Classic MUDs (Serpent Queens)", "phase_70",
                  "Slythra sloughs her scarred scales, clearing debuffs and gaining speed.",
                  "Witch immediately reapplies weaken and cold vulnerability."),
            _mech("Venomous Miasma", "Diablo 2 (Andariel)", "phase_35",
                  "Emerald gas billows from the shrine braziers, choking the room.",
                  "Abjurer keeps party AoE ward up; casters burst with frost."),
        ],
        "Behind a serpent-carved mural in the sunken temple south of the Peat Bog, past four scale-guard nagas.",
        ("snake", "serpent", "viper", "cobra", "naga", "scale", "scalemail", "whip", "poison", "acid", "fang", "tooth", "coil", "jade", "green", "reptile", "lizard"),
        ("weapon", "belt", "chest", "legs"),
        "A six-meter crowned serpent whose emerald scales chime like thin bronze. She coils atop a hoard of whips, scale armor, and venom-etched jewelry.",
    ),
    _boss(
        "bloodthorn_dryad_queen",
        "Bloodthorn Dryad Queen",
        "Warden of the Blighted Grove",
        2, 250_000, 24, 3, 6_100, 46, 72, 24,
        ["fire", "slash"], ["nature", "poison", "cold"], ["root", "charm"],
        [
            _mech("Thorns Aura", "Diablo 2 (Iron Maiden / Thorns)", "aura",
                  "Jagged crimson brambles bristle around the queen, punishing fast melee.",
                  "Melee pauses during spike-bloom windows while casters burn with fire."),
            _mech("Spore Cloud", "WoW (Loatheb)", "every_4_rounds",
                  "A cloud of golden pollen drifts over the party, halving healing.",
                  "Time big heals right before the spore cloud lands."),
            _mech("Awaken Treants", "EverQuest (Plane of Growth)", "phase_70",
                  "Two gnarled root-wardens wrench free from the grove floor.",
                  "Off-tank or crowd-control the treants while fire melts the queen."),
        ],
        "Past a living wall of thorns in the Termite Forest that parts only after burning the three sap-totems.",
        ("dryad", "grove", "druid", "nature", "leaf", "vine", "thorn", "briar", "emerald", "moss", "fungal", "spore", "bark", "oakheart", "wooden", "branch", "root", "blight", "petal", "flower"),
        ("amulet", "ring", "cloak", "weapon"),
        "An ancient forest spirit whose pale limbs are laced with red-sap thorns. Her roots clutch centuries of druid talismans and emerald-inlaid staves.",
    ),
    _boss(
        "dread_knight_valerius",
        "Dread Knight Valerius",
        "Fallen Champion of the Bastion",
        2, 300_000, 26, 4, 7_200, 52, 82, 30,
        ["holy", "lightning"], ["slash", "pierce", "cold"], ["fear"],
        [
            _mech("Shield Bash", "WoW (Four Horsemen)", "every_3_rounds",
                  "Valerius slams his tower shield forward to stagger the tank.",
                  "Tank keeps block up; healer pre-casts on position 1."),
            _mech("Executioner's Cleave", "Dark Souls (Pursuer)", "phase_70",
                  "Valerius drags his greatsword across the stone in a sparks-lit charge.",
                  "Sidestep the telegraphed charge or brace with shield wall."),
            _mech("Oathbreaker Aura", "Diablo 2 (Conviction)", "phase_35",
                  "A dark banner unfurls behind Valerius, lowering party armor.",
                  "Abjurer counters with weaken and Bard sings armor ballad."),
        ],
        "Inside the sealed armory beneath the Dusty Belfry, past a phalanx of six spectral halberdiers.",
        ("knight", "paladin", "royal", "crown", "guard", "bastion", "platemail", "breastplate", "cuirass", "greaves", "greave", "gauntlet", "gauntlets", "visor", "helm", "helmet", "sword", "longsword", "blade", "halberd", "lance", "kite", "tower"),
        ("chest", "legs", "helm", "shield"),
        "A two-meter revenant clad in gilded plate stained dark with old war. His armory holds the finest breastplates, greaves, and knightly blades of a fallen order.",
    ),
    _boss(
        "high_inquisitor_morrigan",
        "High Inquisitor Morrigan",
        "Hammer of the Sun-Choir",
        2, 360_000, 27, 4, 7_800, 54, 86, 28,
        ["shadow", "poison"], ["holy", "fire"], ["charm", "blind"],
        [
            _mech("Blinding Judgment", "WoW (Whitemane)", "every_4_rounds",
                  "Morrigan raises her sunburst mace, flooding the nave with white glare.",
                  "Abjurer casts party AoE ward; casters keep chanting through glare."),
            _mech("Sanctuary Barrier", "Path of Exile (Innocence)", "phase_70",
                  "A golden dome absorbs damage while Morrigan chants a wrath hymn.",
                  "Focus shadow and arcane spells to crack the barrier fast."),
            _mech("Inquisition Sentence", "EverQuest (Temple of Veeshan)", "phase_35",
                  "Morrigan marks one party member for triple holy smite.",
                  "Tank taunts immediately and healer focuses the marked target."),
        ],
        "Behind a stained-glass choir screen in the Sun-Choir Cloister, guarded by templar inquisitors.",
        ("holy", "blessed", "sanctified", "inquisitor", "cleric", "dawn", "sun", "light", "radiant", "shining", "angel", "mace", "morningstar", "flail", "symbol", "halo", "white", "gold", "golden", "pearl"),
        ("weapon", "amulet", "helm", "shield"),
        "A stern prelate in mirror-bright mail whose mace rings like a cathedral bell. She hoards consecrated maces, sunburst amulets, and blessed circlets.",
    ),
    _boss(
        "whispering_assassin_nyx",
        "Whispering Assassin Nyx",
        "Mistress of the Velvet Guild",
        2, 420_000, 28, 4, 8_200, 60, 94, 24,
        ["holy", "arcane"], ["shadow", "poison", "pierce"], ["blind", "snare"],
        [
            _mech("Shadowstep Ambush", "WoW (Shade of Aran / VanCleef)", "every_3_rounds",
                  "Nyx flickers out of sight and materializes behind a caster.",
                  "Tank immediately snaps aggro back; Abjurer wards the backline."),
            _mech("Smoke Bomb", "Dark Souls (Abyss Watchers)", "phase_70",
                  "Black alchemical smoke blinds melee swings for two rounds.",
                  "Casters use AoE spells until the smoke clears."),
            _mech("Crimson Garrote", "Diablo 2 (Open Wounds)", "phase_35",
                  "Nyx inflicts a rapid-bleed garrote on the highest-threat target.",
                  "Healer keeps regen ticks rolling while DPS burns her down."),
        ],
        "Through a hidden trapdoor under the Valenholm wine cellar, behind three trapped corridors and silent blade-dancers.",
        ("assassin", "thief", "rogue", "shadow", "night", "dagger", "dirk", "knife", "stiletto", "throwing", "glove", "gloves", "black", "darkness", "stealth", "mask", "hood", "slippers", "soft", "silent", "velvet", "satin"),
        ("weapon", "gloves", "boots", "cloak"),
        "A lithe killer draped in soundless black silk whose twin stilettos never glint twice. Her vault contains throwing knives, shadow cloaks, and supple assassin gloves.",
    ),
    _boss(
        "archmage_solaris_the_fractured",
        "Archmage Solaris",
        "The Fractured Savant",
        2, 480_000, 29, 4, 8_900, 58, 98, 22,
        ["slash", "pierce"], ["arcane", "fire", "cold"], ["silence"],
        [
            _mech("Arcane Missiles Barrage", "WoW (Karazhan)", "every_3_rounds",
                  "Five violet orbs orbit Solaris before streaking toward the party.",
                  "Abjurer party AoE ward cuts the barrage by half."),
            _mech("Mirror Images", "Diablo 2 / WoW (Mages)", "phase_70",
                  "Solaris splits into three shimmering copies that cast frost lances.",
                  "One AoE wave shatters the illusions immediately."),
            _mech("Spell Reflection", "EverQuest (Plane of Sky)", "phase_35",
                  "A crystalline octagon spins around Solaris, reflecting one spell.",
                  "Melee continues swinging while casters wait two rounds for reflection to drop."),
        ],
        "At the summit of the Glass Greenhouse observatory, beyond a rotating rune-lock guarded by arcane elementals.",
        ("wizard", "mage", "arcane", "magic", "magical", "enchanted", "staff", "wand", "rod", "orb", "energy", "wisdom", "intellect", "scholar", "sage", "mind", "spell", "rune", "runed", "hat", "pointed", "circlet", "diadem", "knowledge"),
        ("weapon", "ring", "helm", "amulet"),
        "A levitating scholar whose robes crackle with half-bound formulas. Shelves of wands, Rings of Knowledge, and ancient staves float in slow orbit around his study.",
    ),
    _boss(
        "frostmaw_yeti_patriarch",
        "Frostmaw the Yeti Patriarch",
        "Terror of the Frost Hollow",
        2, 540_000, 31, 4, 10_400, 62, 98, 28,
        ["fire", "blunt"], ["cold", "frost"], ["freeze", "cold"],
        [
            _mech("Glacial Roar", "WoW (Hodir / Icecrown)", "every_4_rounds",
                  "Frostmaw inhales deeply and blasts freezing sleet across the cavern.",
                  "Abjurer casts AoE ward; fire casters melt his frost crust."),
            _mech("Avalanche Stomp", "Dark Souls (Vordt)", "phase_70",
                  "Icicles shear loose from the ceiling and plummet onto the party.",
                  "Dodge on the 2-round telegraph to avoid heavy cold stun."),
            _mech("Rime Carapace", "Path of Exile (Cold Rare)", "phase_35",
                  "Thick blue ice encases Frostmaw's shoulders, chilling melee attackers.",
                  "Witch applies fire vulnerability and evokers unload fire waves."),
        ],
        "Deep inside the Frost Hollow ice fissure, past a howling wind bridge guarded by winter wolves.",
        ("frost", "ice", "icy", "snow", "winter", "cold", "glacial", "sapphire", "blue", "crystal", "yeti", "polar", "chill", "frozen", "swiftness", "fur", "mittens", "arctic"),
        ("boots", "cloak", "gloves", "ring"),
        "A four-meter white-furred titan whose beard hangs with frozen sapphire shards. His ice den is littered with frost-forged boots, winter cloaks, and cold-warded rings.",
    ),
    _boss(
        "stormcaller_zephyra",
        "Stormcaller Zephyra",
        "Voice of the Salt Flats Tempest",
        2, 600_000, 32, 4, 11_200, 66, 104, 26,
        ["earth", "poison"], ["lightning", "air"], ["stun", "lightning"],
        [
            _mech("Chain Lightning", "WoW (Al'Akir / Shamans)", "every_3_rounds",
                  "Blue arcs leap between Zephyra's fingertips, hunting clustered allies.",
                  "Abjurer maintains party ward; Bard keeps resistance song rolling."),
            _mech("Cyclone Lift", "Path of Exile (Storm Herald)", "phase_70",
                  "A whistling funnel whips around the arena, disrupting spell chants.",
                  "Use quick chant or instant skills until the cyclone passes."),
            _mech("Static Overload", "Diablo 2 (Lightning Enchanted)", "phase_35",
                  "Every melee hit discharges sparks across the room.",
                  "Healer tops off melee while casters finish her from range."),
        ],
        "Atop a shattered lightning-rod spire in the Salt Flats, reached by crossing the charged copper bridge.",
        ("storm", "wind", "lightning", "thunder", "air", "gale", "sky", "tempest", "cloud", "sash", "spark", "shock", "cyclone", "feather", "wing", "wings", "topaz", "yellow", "swift"),
        ("belt", "cloak", "bracers", "weapon"),
        "A wind-borne tempest spirit trailing ribbons of crackling static. She gathers storm sashes, wind-woven cloaks, and lightning-etched bracers atop her spire.",
    ),

    # ===================== TIER 3 (750,000 to 2,000,000 XP) =====================
    _boss(
        "crimson_duke_nosferatu",
        "Crimson Duke Nosferatu",
        "Lord of the Sanguine Crypt",
        3, 750_000, 34, 4, 15_500, 78, 122, 32,
        ["holy", "fire"], ["shadow", "cold", "poison"], ["bleed", "charm"],
        [
            _mech("Sanguine Drain", "WoW (Blood-Queen Lana'thel)", "every_3_rounds",
                  "Nosferatu bares his fangs and siphons red mist from the tank.",
                  "Interrupt the drain or burst him with holy damage to break the tether."),
            _mech("Swarm of Bats", "Diablo 2 (Countess / Vampires)", "phase_70",
                  "The duke dissolves into a shrieking cloud of crimson bats.",
                  "AoE the bat swarm quickly before he reforms at higher HP."),
            _mech("Blood Pact", "Dark Souls (Lady Maria)", "phase_35",
                  "Nosferatu slashes his own palm, igniting his blades in bloodfire.",
                  "Tank uses full mitigation; Abjurer weakens his melee power."),
        ],
        "Behind a blood-sealed sarcophagus in the Bone Quarry catacombs, guarded by thrall knights.",
        ("nosferatu", "vampire", "blood", "bloody", "crimson", "sanguine", "ruby", "bat", "fang", "leech", "drain", "red", "garnet", "crypt", "coffin", "shroud", "scarlet"),
        ("ring", "cloak", "amulet", "weapon"),
        "An aristocratic predator whose velvet coat never stains despite centuries of slaughter. His crypt vault holds the Dark ring of Nosferatu and dozens of blood-forged relics.",
    ),
    _boss(
        "magma_colossus_ignar",
        "Magma Colossus Ignar",
        "Living Crucible of the Kiln",
        3, 920_000, 36, 4, 18_200, 86, 134, 38,
        ["cold", "water"], ["fire", "slash", "pierce"], ["fire", "burn"],
        [
            _mech("Lava Wave", "WoW (Magmadar / Firelands)", "every_4_rounds",
                  "Ignar slams both molten fists down, sending a crest of lava across the floor.",
                  "Abjurer party AoE ward is mandatory before the wave hits."),
            _mech("Sulfurous Eruption", "Diablo 2 (Diablo Firestorm)", "phase_70",
                  "Cracks in the stone belch choking sulfur fumes that corrode armor.",
                  "Witch exposes cold vulnerability so frost casters shatter Ignar's shell."),
            _mech("Core Meltdown", "Path of Exile (Volatile Flameblood)", "phase_35",
                  "Ignar glows blinding white and pulses heavy fire aura every round.",
                  "Burn phase: Bard sings haste and casters unload maximum frost burst."),
        ],
        "At the bottom of a collapsed magma tube beneath the Ember Kiln, past four flame-forged sentinels.",
        ("lava", "magma", "fire", "flame", "flaming", "blaze", "ember", "sulfurous", "sulfur", "volcanic", "cinder", "inferno", "scorch", "burning", "fiery", "heat", "pyre", "obsidian"),
        ("chest", "gloves", "boots", "weapon"),
        "A five-meter giant of cracked basalt held together by rivers of orange magma. Lava-forged armor and flaming weapons cool into solid steel upon his shoulders.",
    ),
    _boss(
        "obsidian_sphinx_khepri",
        "Obsidian Sphinx Khepri",
        "Keeper of the Ibis Vault",
        3, 1_100_000, 38, 4, 20_500, 90, 142, 36,
        ["blunt", "cold"], ["fire", "arcane", "poison"], ["charm", "fear"],
        [
            _mech("Riddle of Silence", "EverQuest (Ssraeshza Temple)", "every_4_rounds",
                  "Khepri speaks a resonant syllable that threatens to mute casters.",
                  "Abjurer wards the party; Bard counter-sings to break the hush."),
            _mech("Sandstorm Veil", "WoW (Ahn'Qiraj)", "phase_70",
                  "Whirling desert grit slashes the party and obscures Khepri's form.",
                  "Maintain AoE wards and focus blunt melee attacks through the storm."),
            _mech("Solar Obelisk", "Path of Exile (Solaris)", "phase_35",
                  "A golden obelisk rises in the chamber, empowering Khepri's strikes.",
                  "Destroy the obelisk within two rounds before it triggers a wipe beam."),
        ],
        "Beneath a buried sandstone archway in the southern Salt Flats, behind two animated jackal statues.",
        ("ibis", "sphinx", "desert", "sand", "pharaoh", "scarab", "pyramid", "egypt", "sun", "amber", "gold", "golden", "ancient", "antique", "obsidian", "onyx", "medallion", "diadem", "tiara", "ankh"),
        ("amulet", "helm", "bracers", "ring"),
        "A winged lion of carved black glass crowned with a solar disk of hammered gold. Her tomb preserves antique regalia, ibis relics, and forgotten desert crowns.",
    ),
    _boss(
        "warlord_kargath_skullsplitter",
        "Warlord Kargath Skullsplitter",
        "Butcher of the Iron Horde",
        3, 1_300_000, 40, 5, 23_800, 98, 154, 40,
        ["arcane", "psychic"], ["slash", "blunt", "fire"], ["fear", "stun"],
        [
            _mech("Whirlwind Rampage", "WoW (Herod / Garrosh)", "every_4_rounds",
                  "Kargath grips his twin greataxes and spins into a steel tornado.",
                  "Tank holds position 1 with shield wall while melee steps back one beat."),
            _mech("Warbanner of Fury", "Diablo 2 (Fanaticism Aura)", "phase_70",
                  "Kargath plants a skull-topped banner that boosts his attack speed.",
                  "Smash the warbanner immediately to strip his fanaticism aura."),
            _mech("Execute Tank-Buster", "WoW (Raid Tank-Buster)", "phase_35",
                  "Kargath raises both axes high for a skull-splitting overhead chop.",
                  "Abjurer weakens Kargath and tank pops full defensive cooldown."),
        ],
        "Inside the spiked bone-palisade stronghold beyond the Troll Cave, past three berserker bodyguards.",
        ("orc", "warlord", "barbarian", "berserker", "skull", "spiked", "axe", "greataxe", "handaxe", "battleaxe", "war", "strength", "might", "power", "rage", "fury", "brute", "savage", "horn", "horned", "great", "heavy"),
        ("weapon", "belt", "helm", "chest"),
        "A towering war-chief whose pauldrons are bolted from shattered enemy helms. Every heavy axe, girdle of strength, and spiked cuirass in the frontier ends up in his war chest.",
    ),
    _boss(
        "grandmaster_shen_ironpalm",
        "Grandmaster Shen Ironpalm",
        "Hermit of the Silent Dojo",
        3, 1_500_000, 41, 5, 25_000, 102, 158, 36,
        ["psychic", "cold"], ["blunt", "pierce", "poison"], ["stun", "knockback"],
        [
            _mech("Hundred-Palm Flurry", "Dark Souls (Sekiro / Martial Boss)", "every_3_rounds",
                  "Shen drops into a low crane stance, palms blurring with golden ki.",
                  "Tank blocks through the flurry; healer keeps steady HoTs up."),
            _mech("Ki Counter-Stance", "Path of Exile (Hall of Grandmasters)", "phase_70",
                  "Shen exhales calmly and mirrors the next heavy physical strike.",
                  "Pause physical bursts for one round and let casters press the attack."),
            _mech("Dragon Tail Sweep", "Classic MUDs (Monk Masters)", "phase_35",
                  "Shen spins low to sweep the entire frontline off their feet.",
                  "Bard plays stability anthem and tank anchors position 1."),
        ],
        "Up a misty cliffside staircase hidden behind the Old Orchard waterfall, past four silent disciples.",
        ("monk", "martial", "fist", "palm", "ki", "headband", "bandana", "sash", "bracer", "bracers", "armband", "armbands", "armshields", "silk", "monkey", "tiger", "crane", "mantis", "bamboo", "knuckles", "wraps", "hand", "pair"),
        ("bracers", "gloves", "helm", "belt"),
        "A serene bare-handed master whose linen wraps hit harder than warhammers. Challengers who fall at his courtyard leave behind headbands, bracers, and martial sashes.",
    ),
    _boss(
        "abyssal_kraken_thalassa",
        "Abyssal Kraken Thalassa",
        "Terror of the Sunken Trench",
        3, 1_700_000, 43, 5, 28_500, 106, 166, 38,
        ["lightning", "fire"], ["cold", "water", "blunt"], ["drown", "root"],
        [
            _mech("Crushing Tentacles", "WoW (Ozumat / N'Zoth)", "every_4_rounds",
                  "Three massive tentacles slam down from the black water around the ledge.",
                  "Focus down any tentacle grabbing the healer before it squeezes."),
            _mech("Ink Cloud", "EverQuest (Kedge Keep)", "phase_70",
                  "Thalassa blasts pitch-black ink across the cavern, dropping accuracy.",
                  "Casters switch to AoE lightning while melee recovers sight."),
            _mech("Tidal Undertow", "Path of Exile (Tsoagoth)", "phase_35",
                  "A freezing wall of seawater crashes over the stone ring.",
                  "Abjurer casts party AoE ward right on the 2-round warning."),
        ],
        "Through a submerged whirlpool gate beneath Captain Saltvein's reef cave, guarded by abyssal eels.",
        ("kraken", "ocean", "deep", "abyssal", "tentacle", "trident", "spear", "harpoon", "whale", "shark", "shell", "turtle", "aqua", "marine", "wave", "surf", "flood", "blue", "turquoise", "opal"),
        ("weapon", "shield", "amulet", "ring"),
        "A house-sized cephalopod whose pale eyes glow beneath a crown of shipwrecks. Sunken warships have lined her trench with tridents, pearls, and sea-forged armor.",
    ),
    _boss(
        "plague_alchemist_putricus",
        "Plague Alchemist Putricus",
        "Brewer of the Green Cauldron",
        3, 1_850_000, 44, 5, 29_500, 104, 168, 34,
        ["fire", "holy"], ["poison", "acid", "nature"], ["poison", "disease"],
        [
            _mech("Unstable Concoction", "WoW (Professor Putricide)", "every_3_rounds",
                  "Putricus hurls a bubbling green flask that splashes corrosive mist.",
                  "Abjurer wards the group; healer cleanses acid burns."),
            _mech("Mutagenic Elixir", "Diablo 2 (Regenerating Unique)", "phase_70",
                  "Putricus gulps a glowing violet vial, surging in size and regeneration.",
                  "Witch applies weaken and casters burst with fire to outpace regen."),
            _mech("Plague Nova", "EverQuest (Plane of Disease)", "phase_35",
                  "The central cauldron boils over in a room-wide wave of blight.",
                  "Time party AoE ward and Bard regen song for the final burn."),
        ],
        "Behind a rusted drainage grate in the Fungal Cellar, past three oozing plague-bearers.",
        ("potion", "alchemist", "elixir", "flask", "vial", "plague", "acid", "regen", "regeneration", "healing", "balm", "tonic", "brew", "poison", "slime", "ooze", "green", "cauldron", "herb", "apothecary"),
        ("trinket", "amulet", "belt", "ring"),
        "A hunched apothecary wearing a stained glass mask and a bandolier of smoking phials. His laboratory shelves hold every regeneration charm, belt pouch, and alchemical relic in the realm.",
    ),
    _boss(
        "drow_matron_viconia",
        "Drow Matron Viconia",
        "High Priestess of the Deep Web",
        3, 2_000_000, 45, 5, 32_000, 112, 176, 40,
        ["holy", "fire"], ["shadow", "arcane", "poison"], ["sleep", "charm"],
        [
            _mech("Faerie Fire Mark", "Classic MUDs / D&D (Drow)", "every_4_rounds",
                  "Violet flames outline the tank, exposing every gap in their armor.",
                  "Healer pre-heals position 1; Abjurer weakens Viconia's follow-up."),
            _mech("Scourge of Fangs", "WoW (Illidari Council)", "phase_70",
                  "Viconia cracks a five-headed adamantine whip that hits the whole frontline.",
                  "Keep melee staggered behind the tank and ward AoE hits."),
            _mech("Darkness Globe", "EverQuest (Neriak)", "phase_35",
                  "Pitch-black Underdark magic swallows every torch in the hall.",
                  "Use magical light or AoE spells while pressing holy damage."),
        ],
        "Down a secret basalt stair beneath the Spider Cave, past an ambush of drow blade-wardens.",
        ("drow", "underdark", "dark", "adamantite", "mithril", "amethyst", "violet", "purple", "obsidian", "onyx", "whip", "scourge", "matron", "cloak", "piwafwi", "brooch", "fine", "ornate", "elven", "spider"),
        ("cloak", "weapon", "chest", "ring"),
        "A cold-eyed Underdark noblewoman draped in shimmering mithril mesh and shadow-woven silk. Her house treasury holds adamantite blades, drow cloaks, and spider-etched jewelry.",
    ),

    # ===================== TIER 4 (2,500,000 to 6,000,000 XP) =====================
    _boss(
        "pit_lord_azgalor",
        "Pit Lord Azgalor",
        "General of the Brimstone Rift",
        4, 2_500_000, 48, 5, 42_000, 128, 198, 46,
        ["holy", "cold"], ["fire", "shadow"], ["fire", "fear"],
        [
            _mech("Rain of Fire", "WoW (Magtheridon / Azgalor)", "every_4_rounds",
                  "Azgalor raises his glaive and green meteors tear through the ceiling.",
                  "Abjurer must hold party AoE ward for every fourth round."),
            _mech("Howl of Terror", "Diablo 2 (Diablo / Pit Lords)", "phase_70",
                  "A deafening demonic roar rattles weapons and shakes caster focus.",
                  "Bard's courage song prevents fear interruptions."),
            _mech("Doom Mark", "WoW (Kazzak / Archimonde)", "phase_35",
                  "Azgalor brands a party member with ticking hellfire that explodes in 3 rounds.",
                  "Healer shields the branded ally and DPS finishes Azgalor before enrage."),
        ],
        "Through a summoning circle hidden behind a collapsed brick wall in the Hell Overhaul depths, past dreadguards.",
        ("demon", "demonic", "devil", "hell", "hellfire", "infernal", "brimstone", "fiend", "cursed", "doom", "abyss", "imp", "succubus", "horned", "tail", "claw", "claws", "pitchfork", "unholy", "evil", "blood"),
        ("weapon", "chest", "helm", "cloak"),
        "A four-legged horned colossus wreathed in green brimstone and blackened chains. His rift hoard overflows with cursed armor, demonic blades, and hell-forged rings.",
    ),
    _boss(
        "bone_dragon_sindragor",
        "Bone Dragon Sindragor",
        "Dracolich of the Frozen Ossuary",
        4, 3_000_000, 50, 5, 48_000, 136, 212, 48,
        ["holy", "fire", "blunt"], ["cold", "shadow", "poison"], ["cold", "bleed", "fear"],
        [
            _mech("Frost Breath", "WoW (Sindragosa)", "every_4_rounds",
                  "Blue soulfire gathers inside Sindragor's ribcage before blasting forward.",
                  "Tank faces the dragon away from the party; Abjurer wards AoE."),
            _mech("Unchained Magic", "WoW (Sindragosa)", "phase_70",
                  "A chill curse makes repeated spellcasts build unstable frost backlash.",
                  "Casters pace casts or rely on Abjurer wards during phase 70."),
            _mech("Tail Sweep", "EverQuest (Lady Vox)", "phase_35",
                  "Sindragor whips his skeletal tail in a massive rear arc.",
                  "Keep the whole party positioned at the dragon's flank."),
        ],
        "Inside a subterranean ribcage cavern beneath the Bone Quarry, behind a sealed necromantic gate.",
        ("bone", "skeletal", "skeleton", "skull", "undead", "dracolich", "death", "grave", "ossuary", "necrotic", "ivory", "pale", "frost", "dragon", "wyrm", "wraith", "ghost", "specter", "phantom", "ghoul"),
        ("helm", "chest", "legs", "weapon"),
        "A twelve-meter skeleton of an ancient frost wyrm animated by pale blue soulfire. Between its ribs hang ivory talismans, bone-plated armor, and dragon-tooth blades.",
    ),
    _boss(
        "stone_titan_hyperion",
        "Stone Titan Hyperion",
        "Colossus of the Quarry Core",
        4, 3_500_000, 52, 6, 56_000, 144, 224, 58,
        ["lightning", "acid", "blunt"], ["slash", "pierce", "fire", "poison"], ["bleed", "stun"],
        [
            _mech("Seismic Tremor", "WoW (Kologarn / Gruul)", "every_4_rounds",
                  "Hyperion drives both granite fists into the floor, shaking the whole hall.",
                  "Abjurer wards AoE; Bard keeps stamina and armor songs running."),
            _mech("Shatter Armor", "Dark Souls (Iron Golem)", "phase_70",
                  "A crushing overhead slam cracks the tank's armor for 4 rounds.",
                  "Abjurer casts weaken immediately and healer focuses position 1."),
            _mech("Petrifying Gaze", "Path of Exile (Shaper / Guardians)", "phase_35",
                  "Hyperion's amber eyes flare, threatening to turn slow fighters to stone.",
                  "Use quick actions and burn him down with lightning spells."),
        ],
        "At the heart of the deep granite vault beneath the Bone Quarry, past four animated basalt colossi.",
        ("titan", "golem", "granite", "stone", "rock", "earth", "mountain", "colossal", "colossus", "basalt", "marble", "heavy", "plate", "bulwark", "fortress", "wall", "tower", "shield", "hammer", "maul", "crushing"),
        ("shield", "chest", "legs", "boots"),
        "A seven-meter sentinel carved from living mountain granite and banded in runed bronze. His vault houses the heaviest tower shields, granite rings, and colossal plate in Valenholm.",
    ),
    _boss(
        "mind_flayer_elder_xyth",
        "Elder Mind Flayer Xyth",
        "Sovereign of the Psychic Spire",
        4, 4_000_000, 54, 6, 58_000, 148, 232, 42,
        ["slash", "fire"], ["psychic", "arcane", "shadow"], ["charm", "fear", "silence"],
        [
            _mech("Mind Blast", "EverQuest / Classic MUDs (Illithids)", "every_3_rounds",
                  "Xyth's facial tentacles flare violet as a psychic spike targets a caster.",
                  "Abjurer party ward reduces psychic spike; healer keeps everyone above 60% HP."),
            _mech("Dominate Thrall", "WoW (Yogg-Saron)", "phase_70",
                  "Xyth attempts to turn a party member's mind against their allies.",
                  "Bard's clarity song or holy cleanse breaks the domination."),
            _mech("Psionic Storm", "Path of Exile (Elder)", "phase_35",
                  "Floating crystal lenses spin rapidly, pulsing psychic damage each round.",
                  "Focus down Xyth with physical slashers and fire evocations."),
        ],
        "Behind an illusory mirror wall at the top of the Coven of Mind sanctum, guarded by enthralled knights.",
        ("mind", "psychic", "psionic", "crystal", "focus", "eye", "eyes", "illusion", "mental", "telepathy", "thought", "brain", "dream", "nightmare", "mirror", "prism", "lens", "glass", "diamond", "clarity"),
        ("helm", "amulet", "trinket", "ring"),
        "A floating pale aberration whose robes are sewn with pulsing focus crystals. He collects Legendary Focus Crystals, mind-warded circlets, and psychic amulets.",
    ),
    _boss(
        "phoenix_sovereign_alar",
        "Phoenix Sovereign Alar",
        "Undying Flame of the Sun-Peak",
        4, 4_500_000, 56, 6, 64_000, 156, 244, 46,
        ["cold", "water"], ["fire", "holy"], ["fire", "burn"],
        [
            _mech("Flame Quills", "WoW (Al'ar in Tempest Keep)", "every_4_rounds",
                  "Alar spreads blazing ten-meter wings and rains white-hot feathers.",
                  "Abjurer wards the party; frost casters exploit cold vulnerability."),
            _mech("Rebirth from Ash", "WoW (Al'ar) / Dark Souls (Friede)", "phase_35",
                  "Alar collapses into a blinding ember egg and rises renewed in golden fire.",
                  "Save big cooldowns for the rebirth phase; burst before the second dive."),
            _mech("Meteor Dive", "Path of Exile (Searing Exarch)", "phase_70",
                  "Alar climbs to the dome and plummets straight onto the tank.",
                  "Tank braces with full mitigation while casters stay clear of center."),
        ],
        "Atop the sun-scorched caldera reached by climbing the secret chimney above the Ember Kiln.",
        ("phoenix", "feather", "feathered", "wing", "winged", "wings", "solar", "sun", "radiant", "ash", "rebirth", "flame", "blaze", "gold", "ruby", "orange", "scarlet", "bright", "glowing", "shining"),
        ("cloak", "helm", "amulet", "boots"),
        "A radiant firebird whose plumage sheds sparks like falling stars. Adventurers brave her caldera for winged cloaks, radiant circlets, and solar amulets.",
    ),
    _boss(
        "iron_emperor_vaelgor",
        "Iron Emperor Vaelgor",
        "Conqueror of the Sunken Throne",
        4, 5_000_000, 58, 6, 72_000, 166, 258, 56,
        ["lightning", "arcane"], ["slash", "pierce", "blunt"], ["fear", "knockback"],
        [
            _mech("Imperial Glaive Sweep", "Dark Souls (Nameless King)", "every_3_rounds",
                  "Vaelgor spins his three-meter bronze glaive in a wide horizontal arc.",
                  "Tank holds position 1; melee watches the 2-round windup."),
            _mech("Royal Guard Summon", "WoW (Emperor Dagran / Twin Emperors)", "phase_70",
                  "Vaelgor slams his glaive butt down, calling two bronze-armored honor guards.",
                  "Cleave down the honor guards before they shield the emperor."),
            _mech("Sovereign's Decree", "Path of Exile (Sirus)", "phase_35",
                  "Vaelgor's crown flares, doubling his cleave speed until death.",
                  "Abjurer weakens Vaelgor; Witch probes lightning vulnerability for the finish."),
        ],
        "Inside the sealed bronze throne room beneath the Dusty Belfry crypts, past twelve imperial sentinels.",
        ("vaelgor", "emperor", "imperial", "king", "queen", "prince", "princess", "sovereign", "monarch", "throne", "royal", "glaive", "polearm", "halberd", "crown", "scepter", "regal", "noble", "lord", "lady", "duke", "baron"),
        ("weapon", "chest", "helm", "legs"),
        "An undying conqueror seated upon a throne of fused bronze shields, his famous glaive across his knees. His treasury holds imperial weapons, royal armor, and sovereign regalia.",
    ),
    _boss(
        "lady_ashvane_chronomancer",
        "Lady Ashvane the Chronomancer",
        "Mistress of the Fractured Hourglass",
        4, 5_500_000, 59, 6, 74_000, 164, 262, 44,
        ["shadow", "blunt"], ["arcane", "cold", "lightning"], ["slow", "stun"],
        [
            _mech("Time Dilation", "WoW (Elisande / Murozond)", "every_4_rounds",
                  "Sand freezes mid-air as Ashvane slows every spell chant in the room.",
                  "Quick chant and Bard haste song counter the dilation field."),
            _mech("Temporal Rewind", "Path of Exile (Chronomancer)", "phase_70",
                  "Ashvane turns her hourglass, undoing 10% of recent damage unless interrupted.",
                  "Interrupt or heavy-stun her during the 2-round hourglass telegraph."),
            _mech("Echo of Ages", "EverQuest (Plane of Time)", "phase_35",
                  "Two past echoes of Ashvane cast simultaneous arcane bolts.",
                  "Abjurer keeps party AoE ward active through the final burn."),
        ],
        "Through a grandfather clock portal hidden inside the Clockwork Attic library, past temporal wardens.",
        ("time", "ages", "age", "chrono", "hourglass", "clock", "eternal", "timeless", "ancient", "elder", "star", "astral", "moon", "lunar", "silver", "platinum", "mantle", "cloak", "robe", "watch"),
        ("cloak", "ring", "amulet", "trinket"),
        "A silver-haired arcanist whose cloak ripples with snapshots of past centuries. Her vault guards the Cloak of the Ages, astral rings, and timeless relics.",
    ),
    _boss(
        "dread_behemoth_gorgoroth",
        "Dread Behemoth Gorgoroth",
        "Horned Devourer of the Wastes",
        4, 6_000_000, 60, 6, 84_000, 178, 278, 54,
        ["pierce", "holy"], ["blunt", "fire", "poison"], ["knockback", "fear"],
        [
            _mech("Horned Stampede", "Dark Souls (Capra / Taurus Demon)", "every_4_rounds",
                  "Gorgoroth paws the basalt floor and lowers his massive curved horns.",
                  "Tank anchors position 1 with shield wall; casters dodge sideways."),
            _mech("Devour Flesh", "Diablo 2 (Baal / Minions)", "phase_70",
                  "Gorgoroth chomps down with iron jaws, healing himself on unmitigated hits.",
                  "Abjurer weaken cuts his bite damage and healing dramatically."),
            _mech("Primal Enrage", "WoW (Patchwerk Enrage)", "enrage_90s",
                  "Gorgoroth's eyes turn crimson and every swing threatens to shatter bone.",
                  "Bring high burst DPS and Bard haste song to beat the 90-second timer."),
        ],
        "In a sunken canyon behind the Troll Cave landslide, guarded by herds of dire horned beasts.",
        ("behemoth", "goat", "ram", "bull", "minotaur", "beast", "monster", "monstrous", "primal", "savage", "hide", "skin", "pelt", "tooth", "teeth", "horn", "claws", "fur", "leather", "belt", "girdle", "boots"),
        ("chest", "legs", "boots", "belt"),
        "A six-meter horned monstrosity whose hide turns aside ordinary steel. Hunters who fell it claim primal hides, horned helms, and monstrous trophies.",
    ),

    # ===================== TIER 5 (7,000,000 to 12,000,000 XP) =====================
    _boss(
        "cinder_wyrm_ignis_rex",
        "Cinder Wyrm Ignis Rex",
        "Scorched Tyrant of the Peak",
        5, 7_000_000, 64, 6, 105_000, 198, 310, 60,
        ["cold", "water"], ["fire", "slash"], ["fire", "fear"],
        [
            _mech("Deep Breath", "WoW (Onyxia)", "every_4_rounds",
                  "Ignis Rex takes a deep breath, illuminating the entire cavern in orange glare.",
                  "Abjurer party AoE ward + frost resistance song before the sweep."),
            _mech("Whelp Hatchery", "WoW (Onyxia Whelps)", "phase_70",
                  "Heat cracks the caldera nests, unleashing six snapping fire whelps.",
                  "Casters AoE the whelps cleanly before returning to the wyrm."),
            _mech("Wing Buffet", "EverQuest (Lord Nagafen)", "phase_35",
                  "Ignis Rex beats his massive leathery wings, knocking the frontline back.",
                  "Tank immediately re-engages position 1 so casters are not roasted."),
        ],
        "High in the volcanic caldera beyond Alar's roost, behind a wall of obsidian drakes.",
        ("dragon", "wyrm", "drake", "dragonscale", "dragonskin", "cinder", "red", "fire", "flame", "lava", "scale", "breath", "claw", "wing", "tail", "wyvern", "ruby", "ember"),
        ("chest", "shield", "helm", "weapon"),
        "An eighteen-meter crimson wyrm whose belly scales glow like banked coals. His mountain hoard is stacked high with dragonscale mail, wyrm-tooth blades, and fire-forged shields.",
    ),
    _boss(
        "abyssal_prince_malgath",
        "Abyssal Prince Malgath",
        "Herald of the Black Gate",
        5, 7_800_000, 67, 7, 118_000, 212, 330, 58,
        ["holy", "arcane"], ["shadow", "fire", "poison"], ["fear", "charm", "fire"],
        [
            _mech("Shadowflame Cleave", "WoW (Nefarian / Kil'jaeden)", "every_3_rounds",
                  "Malgath sweeps a greatsword trailing purple-black fire across the front.",
                  "Tank keeps Malgath facing north; healer pre-casts on position 1."),
            _mech("Infernal Meteors", "WoW (Archimonde)", "phase_70",
                  "Two blazing infernals crash down from the ceiling to hammer casters.",
                  "Off-tank or stun the infernals while DPS pushes Malgath."),
            _mech("Curse of Weakness Aura", "Diablo 2 (Oblivion Knights)", "phase_35",
                  "A black hex drains party physical power unless cleansed or countered.",
                  "Bard counter-sings strength ballad; casters carry phase 35 with holy bursts."),
        ],
        "Beyond the shattered basalt gate at the bottom of the Hell Overhaul abyss, past six pit fiends.",
        ("abyss", "prince", "archdemon", "darkness", "shadow", "doom", "demon", "hell", "cursed", "unholy", "black", "obsidian", "onyx", "night", "dread", "terror", "chaos", "malice", "ruin"),
        ("weapon", "ring", "cloak", "helm"),
        "A crowned archdemon whose wings blot out torchlight across the entire hall. His black reliquary guards cursed blades, rings of darkness, and abyssal cloaks.",
    ),
    _boss(
        "archlich_kel_morath",
        "Archlich Kel-Morath",
        "Master of the Phylactery Vault",
        5, 8_500_000, 70, 7, 125_000, 218, 344, 52,
        ["holy", "fire"], ["cold", "shadow", "poison"], ["cold", "fear", "bleed"],
        [
            _mech("Frostbolt Volley", "WoW (Kel'Thuzad)", "every_4_rounds",
                  "Kel-Morath raises both skeletal hands and unleashes a room-wide frost volley.",
                  "Abjurer party AoE ward + Bard frost resistance song."),
            _mech("Phylactery Tether", "EverQuest (Plane of Hate)", "phase_70",
                  "A glowing soul-jar absorbs 50% of damage until shattered.",
                  "All DPS pivots to destroy the phylactery within three rounds."),
            _mech("Corpse Explosion", "Diablo 2 (Nihlathak)", "phase_35",
                  "Fallen skeletal adds detonate in a violent blast of bone shards.",
                  "Kill adds away from casters and keep Abjurer ward active."),
        ],
        "Inside the floating crypt spire above the Bone Quarry, unlocked by carrying three grave-sigils past death knights.",
        ("lich", "archlich", "necromancer", "phylactery", "soul", "spirit", "grave", "scythe", "death", "undead", "wraith", "skull", "bone", "crypt", "tomb", "ghost", "shroud", "cold", "necro"),
        ("weapon", "amulet", "ring", "cloak"),
        "A robed skeleton hovering two meters off the floor, encircled by orbiting soul-lanterns. His phylactery chamber holds necromantic staves, soul amulets, and grave shrouds.",
    ),
    _boss(
        "storm_sovereign_raiden",
        "Storm Sovereign Raiden",
        "Thunder King of the High Spire",
        5, 9_200_000, 73, 7, 138_000, 228, 358, 60,
        ["earth", "poison"], ["lightning", "air", "cold"], ["lightning", "stun"],
        [
            _mech("Thunderstruck", "WoW (Lei Shen)", "every_4_rounds",
                  "Raiden hurls a crackling lightning spear that explodes across the platform.",
                  "Abjurer party AoE ward reduces the shockwave; spread out."),
            _mech("Overcharged Conduit", "WoW (Lei Shen Conduits)", "phase_70",
                  "One of four corner pillars lights up, empowering Raiden's chain lightning.",
                  "Tank drags Raiden away from the active pillar immediately."),
            _mech("Tempest Judgment", "Dark Souls (Nameless King Phase 2)", "phase_35",
                  "Raiden calls a vertical bolt straight down onto the highest-aggro player.",
                  "Tank pops full defensive CD on the 2-round sky-flash telegraph."),
        ],
        "At the cloud-wreathed pinnacle above Zephyra's spire, reachable via the wind-gate after defeating four storm giants.",
        ("thunder", "tempest", "lightning", "storm", "sky", "cloud", "wind", "air", "gale", "sash", "spark", "volt", "shock", "raiden", "spear", "halberd", "azure", "sapphire", "blue"),
        ("belt", "weapon", "bracers", "helm"),
        "A four-meter storm titan crowned in forked blue lightning. His sky-throne holds the Sash of the Storm and thunder-forged weapons.",
    ),
    _boss(
        "valkyrie_matriarch_freya",
        "Valkyrie Matriarch Freya",
        "Shieldmaiden of the Dawn Spire",
        5, 10_000_000, 75, 7, 148_000, 236, 370, 64,
        ["shadow", "poison"], ["holy", "lightning", "slash"], ["charm", "fear"],
        [
            _mech("Light and Dark Vortices", "WoW (Twin Val'kyr)", "every_4_rounds",
                  "Freya's wings flare blinding gold, pulsing radiant shockwaves across the hall.",
                  "Abjurer casts party AoE ward; Witch strips her holy armor."),
            _mech("Valkyrie Descent", "Dark Souls (Malenia / Valkyries)", "phase_70",
                  "Freya rockets skyward and dives in a three-strike spear combo.",
                  "Tank blocks all three hits while healer keeps continuous heals flowing."),
            _mech("Dawnbreaker Wrath", "EverQuest (Plane of Valor)", "phase_35",
                  "Freya's blade ignites with pure dawnfire, cleaving frontline armor.",
                  "Abjurer weakens Freya and melee burns hard to close the fight."),
        ],
        "Inside the marble sky-hall beyond the Sun-Choir Cloister, guarded by winged solar knights.",
        ("valkyrie", "celestial", "angelic", "angel", "divine", "dawnbreaker", "dawn", "holy", "blessed", "winged", "wings", "halo", "light", "sun", "radiant", "valiant", "paladin", "shieldmaiden", "white", "silver", "gold"),
        ("weapon", "shield", "helm", "chest"),
        "A towering winged warrior in silver-white plate whose spear leaves trails of dawnlight. She guards the Dawnbreaker Shortblade and celestial war-gear.",
    ),
    _boss(
        "world_serpent_jormungar",
        "World Serpent Jormungar",
        "Coil of the Deep Cavern",
        5, 10_800_000, 77, 8, 162_000, 248, 388, 62,
        ["fire", "cold"], ["poison", "acid", "blunt"], ["poison", "root"],
        [
            _mech("Acidic Bile Spray", "WoW (Jormungar Twins)", "every_4_rounds",
                  "Jormungar rears ten meters high and showers the hall in sizzling green bile.",
                  "Abjurer party AoE ward + healer poison cleanse."),
            _mech("Subterranean Burrow", "Diablo 2 / WoW (Anub'arak)", "phase_70",
                  "The serpent dives beneath the stone and erupts under a random caster.",
                  "Keep moving during the tremor telegraph; tank re-taunts on emergence."),
            _mech("Ouroboros Coil", "Path of Exile (Aul / Abyss)", "phase_35",
                  "Jormungar tightens around the chamber rim, shrinking safe footing.",
                  "All DPS burns with fire and frost before venom stacks cap out."),
        ],
        "In the bottomless fissure beneath Slythra's shrine, behind a sealed serpent-key door.",
        ("serpent", "leviathan", "ouroboros", "wyrm", "snake", "coil", "scale", "venom", "poison", "acid", "fang", "green", "emerald", "jade", "ancient", "great", "giant", "long", "whip", "belt"),
        ("belt", "legs", "chest", "ring"),
        "A primordial serpent so vast its coils ring an entire subterranean lake. Its shed scales have been forged into legendary belts, greaves, and venom-proof rings.",
    ),
    _boss(
        "astral_archon_velenis",
        "Astral Archon Velenis",
        "Keeper of the Prismatic Orrery",
        5, 11_400_000, 79, 8, 168_000, 254, 398, 56,
        ["slash", "pierce"], ["arcane", "fire", "cold", "lightning"], ["silence", "charm"],
        [
            _mech("Prismatic Beam", "WoW (Algalon / Star Augur)", "every_4_rounds",
                  "The spinning brass orrery fires rotating beams of rainbow starlight.",
                  "Abjurer party AoE ward; melee exploits Velenis's physical vulnerability."),
            _mech("Collapsing Stars", "WoW (Algalon the Observer)", "phase_70",
                  "Three bright star-orbs drift inward, exploding if they all die at once.",
                  "Stagger star-orb kills so the healer can top the party between blasts."),
            _mech("Big Bang Telegraph", "WoW (Algalon Big Bang)", "phase_35",
                  "Velenis begins a 2-round cosmic chant that shakes the glass floor.",
                  "Everyone stacks inside Abjurer's maximum ward or interrupts the chant."),
        ],
        "Beyond the astral telescope portal in Solaris's observatory, guarded by four starlight constructs.",
        ("astral", "cosmic", "prismatic", "prism", "star", "celestial", "ancients", "ancient", "staff", "arcane", "magic", "crystal", "diamond", "opal", "amethyst", "wizard", "archmage", "orb", "wand", "wisdom", "power"),
        ("weapon", "amulet", "ring", "helm"),
        "A being of pure starlight bound inside silver astrolabe rings. Its orrery guards the Staff of the ancients, the Prismatic amulet, and supreme caster relics.",
    ),
    _boss(
        "obsidian_monarch_kaldor",
        "Obsidian Monarch Kaldor",
        "Usurper of the Ashen Crown",
        5, 12_000_000, 80, 8, 182_000, 266, 416, 68,
        ["holy", "blunt"], ["slash", "shadow", "fire"], ["fear", "stun"],
        [
            _mech("Ashen Execution", "Dark Souls (Soul of Cinder)", "every_3_rounds",
                  "Kaldor shifts weapon stances mid-combo from greatsword to flaming lance.",
                  "Tank reads the 2-round stance shift and blocks the heavy finisher."),
            _mech("Shattered Crown Aura", "Path of Exile (Shaper / Conqueror)", "phase_70",
                  "Dark shards orbit Kaldor, reflecting 15% of melee hits for 3 rounds.",
                  "Melee throttles during shard-flare while casters press holy spells."),
            _mech("Throne Enrage", "WoW (Raid Enrage)", "enrage_120s",
                  "Kaldor's obsidian crown blazes white-hot, boosting all damage by 50%.",
                  "Full party burn with Bard war-song and Witch weaken active."),
        ],
        "Inside the black-marble keep beyond Vaelgor's sunken throne, past a gauntlet of obsidian royal guards.",
        ("obsidian", "monarch", "crown", "circle", "circlet", "king", "throne", "sovereign", "royal", "black", "gold", "golden", "greatsword", "plate", "armor", "armour", "suit", "gloves", "gauntlets", "boots", "greaves"),
        ("helm", "chest", "weapon", "legs"),
        "A silent king in mirror-black obsidian armor inlaid with gold filigree. His treasury holds the Golden Circle and the finest sovereign battle-suits ever forged.",
    ),

    # ===================== TIER 6 (15,000,000 to 20,000,000 XP) =====================
    _boss(
        "void_leviathan_nyarlath",
        "Void Leviathan Nyarlath",
        "Devourer Between Stars",
        6, 15_000_000, 85, 8, 240_000, 310, 480, 68,
        ["holy", "fire"], ["shadow", "arcane", "psychic"], ["fear", "charm", "silence"],
        [
            _mech("Reality Tear", "Path of Exile (Maven / Elder)", "every_4_rounds",
                  "A jagged purple rift opens across the arena, pulling casters off balance.",
                  "Abjurer party AoE ward + Bard stability anthem."),
            _mech("Void Gaze", "WoW (C'Thun Eye Beam)", "phase_70",
                  "Nyarlath's central eye locks onto a player with chaining void lightning.",
                  "Spread positions so the eye beam cannot bounce across the raid."),
            _mech("Entropy Pulse", "EverQuest (Plane of Nightmare)", "phase_35",
                  "Every third round drains both HP and SP across the entire raid.",
                  "Bard prioritizes mana song; casters unleash maximum holy and fire burst."),
        ],
        "Through a starless rift hidden behind the Prismatic Orrery, guarded by three void-touched heralds.",
        ("void", "eldritch", "chaos", "nightmare", "rift", "starless", "shadow", "dark", "darkness", "tentacle", "eye", "abyss", "twisted", "warped", "madness", "whisper", "eclipse"),
        ("ring", "amulet", "cloak", "trinket"),
        "A drifting whale of dark matter wrapped in constellations that should not exist. Its stomach holds void-forged rings, nightmare cloaks, and eldritch curios.",
    ),
    _boss(
        "molten_god_ragnaros_prime",
        "Molten God Ragnaros Prime",
        "Sovereign of the Eternal Core",
        6, 16_000_000, 88, 9, 265_000, 330, 510, 74,
        ["cold", "water"], ["fire", "slash", "blunt"], ["fire", "burn", "knockback"],
        [
            _mech("Wrath of the Core", "WoW (Ragnaros Molten Core)", "every_4_rounds",
                  "Ragnaros bellows 'By fire be purged!' and blasts melee backward in flame.",
                  "Tank immediately charges back to position 1; Abjurer wards the fire burst."),
            _mech("Submerge & Sons of Flame", "WoW (Ragnaros Phase Transition)", "phase_70",
                  "Ragnaros sinks into the lava pool while eight Sons of Flame surge outward.",
                  "Raid splits to kill every Son of Flame before they reach the hammer."),
            _mech("Sulfuras Smash", "WoW (Firelands Ragnaros)", "phase_35",
                  "His colossal magma hammer crashes down, sending three lava waves outward.",
                  "Dodge the 2-round smash telegraph and unload frost spells during recovery."),
        ],
        "At the magma heart below Ignis Rex's caldera, unlocked by quenching the three rune-braziers.",
        ("ragnaros", "sulfuras", "molten", "core", "volcanic", "magma", "lava", "blaze", "royal", "fire", "flame", "flaming", "inferno", "eternal", "hammer", "breastplate", "forge", "ruby", "ember"),
        ("weapon", "chest", "gloves", "boots"),
        "A ten-meter lord of living fire rising waist-deep from a lake of white-hot magma. He guards the Royal Blaze Breastplate and the supreme fire-forged arms of the world.",
    ),
    _boss(
        "lich_king_arthos_the_undying",
        "Lich King Arthos the Undying",
        "Sovereign of the Frozen Spire",
        6, 17_000_000, 91, 9, 290_000, 348, 536, 76,
        ["holy", "fire"], ["cold", "shadow", "poison"], ["cold", "fear", "bleed"],
        [
            _mech("Soul Reaper", "WoW (The Lich King)", "every_3_rounds",
                  "Arthos slices the tank with his runeblade, detonating shadow damage 2 rounds later.",
                  "Healer times a major heal for the detonation; Abjurer weakens Arthos."),
            _mech("Defile", "WoW (The Lich King)", "phase_70",
                  "Black frost spreads beneath a targeted player, growing if anyone stands in it.",
                  "Move cleanly out of the defile zone on the 2-round telegraph."),
            _mech("Remorseless Winter", "WoW (The Lich King Transition)", "phase_35",
                  "A howling blizzard tears across the frozen throne while spirit adds spawn.",
                  "Abjurer maintains maximum party AoE ward while DPS cleaves spirits."),
        ],
        "At the frozen summit above Kel-Morath's spire, beyond a bridge of ice guarded by fallen paladins.",
        ("lich", "undying", "frozen", "frostmourne", "runeblade", "death", "king", "throne", "winter", "frost", "ice", "soul", "reaper", "reaver", "grave", "dark", "crown", "plate", "greaves"),
        ("weapon", "helm", "chest", "legs"),
        "An armored sovereign seated on a glacier throne, his pale runeblade humming with trapped souls. Every frost-forged crown and soul-reaver blade belongs to his legion.",
    ),
    _boss(
        "elder_titan_kronos",
        "Elder Titan Kronos",
        "World-Forger of the Deep",
        6, 18_000_000, 94, 10, 320_000, 366, 564, 82,
        ["lightning", "arcane"], ["slash", "pierce", "blunt", "fire"], ["stun", "bleed", "knockback"],
        [
            _mech("World-Breaker Slam", "Dark Souls / Path of Exile (Shaper)", "every_4_rounds",
                  "Kronos lifts a pillar of adamantite and brings it down with earth-shattering force.",
                  "Tank pops full defensive cooldown; Abjurer wards raid shockwave."),
            _mech("Adamantite Bulwark", "Diablo 2 (Uber Mephisto / Baal)", "phase_70",
                  "Living adamantite plates lock across Kronos's chest, cutting physical damage by half.",
                  "Witch exposes lightning and arcane vulnerabilities for caster burst."),
            _mech("Primordial Reckoning", "EverQuest (Sleeper's Tomb)", "phase_35",
                  "Kronos's forge-heart pulses faster each round until he falls.",
                  "All cooldowns, Bard haste ballad, and non-stop caster burst to finish."),
        ],
        "Inside the sealed world-forge beneath Hyperion's quarry, opened only with three titan keystones.",
        ("elder", "titan", "kronos", "primordial", "world", "adamantite", "mithril", "platinum", "colossal", "forged", "eternal", "bulwark", "fortress", "hammer", "shield", "plate", "suit", "gauntlets", "bracers"),
        ("shield", "chest", "legs", "bracers"),
        "A twelve-meter forge-god hammered from living adamantite and veined with golden lightning. His anvil holds the mightiest shields, plate suits, and titan-forged arms.",
    ),
    _boss(
        "scarlet_empress_lilith",
        "Scarlet Empress Lilith",
        "Queen of the Sanguine Sanctuary",
        6, 18_500_000, 96, 10, 330_000, 376, 578, 72,
        ["holy", "cold"], ["fire", "shadow", "poison"], ["charm", "bleed", "fear"],
        [
            _mech("Blood Wave", "Diablo 4 (Echo of Lilith)", "every_4_rounds",
                  "Three parallel waves of boiling blood race across the sanctuary floor.",
                  "Dodge through the gap on the 2-round telegraph; Abjurer wards splash."),
            _mech("Sanguine Blisters", "Diablo 2 / 4 (Lilith)", "phase_70",
                  "Glowing blood blisters swell around the chamber, exploding if ignored.",
                  "Ranged DPS pops the blisters before they detonate on the raid."),
            _mech("Crimson Temptation", "WoW (Lady Sacrolash / Blood Queen)", "phase_35",
                  "Lilith links two allies in a blood bond that doubles damage until cleansed.",
                  "Healer cleanses immediately; Bard keeps resistance song active."),
        ],
        "Behind a blood-stained altar in the deepest sanctuary of Nosferatu's crypt, past scarlet seraphim.",
        ("lilith", "empress", "queen", "scarlet", "crimson", "blood", "bloody", "sanguine", "ruby", "demon", "succubus", "seductive", "silk", "velvet", "whip", "crown", "tiara", "ring", "amulet"),
        ("ring", "amulet", "cloak", "gloves"),
        "A horned empress draped in liquid crimson silk whose laugh cracks stained glass. Her sanctuary treasury holds peerless blood-ruby jewelry and demonic silk regalia.",
    ),
    _boss(
        "bahamut_platinum_warden",
        "Bahamut the Platinum Warden",
        "Radiant King of Good Dragons",
        6, 19_000_000, 97, 10, 355_000, 388, 596, 84,
        ["shadow", "poison"], ["holy", "cold", "lightning", "fire"], ["fear", "charm", "blind"],
        [
            _mech("Platinum Breath", "Classic MUDs / D&D (Bahamut)", "every_4_rounds",
                  "Blinding silver-white breath sweeps the cavern in a cone of disintegrating light.",
                  "Tank angles Bahamut away from the party; Abjurer shields AoE."),
            _mech("Seven Golden Canaries", "D&D Lore (Bahamut's Guard)", "phase_70",
                  "Radiant golden drakes descend to shield their sovereign.",
                  "Off-tank intercepts the drakes while casters focus shadow damage on Bahamut."),
            _mech("Celestial Scales", "Dark Souls (Darkeater Midir)", "phase_35",
                  "Bahamut's platinum scales flare, turning aside weak blows and daring a true test.",
                  "Witch casts weaken to pierce his scales; full raid burst."),
        ],
        "Atop the cloud-bridge sanctuary above Freya's dawn spire, accessible only to parties bearing a dragon-oath seal.",
        ("bahamut", "platinum", "radiant", "dragon", "wyrm", "celestial", "holy", "silver", "white", "diamond", "dragonscale", "winged", "king", "warden", "guardian", "blessed", "shining", "noble"),
        ("chest", "shield", "helm", "amulet"),
        "A twenty-five-meter dragon whose scales shine like mirror-polished platinum. He tests only the mightiest parties, rewarding victors with celestial dragon-forged gear.",
    ),
    _boss(
        "apocalypse_herald_azathor",
        "Apocalypse Herald Azathor",
        "Breaker of the Seventh Seal",
        6, 19_500_000, 98, 11, 375_000, 402, 616, 80,
        ["holy", "arcane"], ["fire", "shadow", "lightning", "cold"], ["fear", "stun", "silence"],
        [
            _mech("Cataclysmic Nova", "WoW (Deathwing / Kil'jaeden)", "every_4_rounds",
                  "Azathor lifts the Apocalypse Staff and cracks the sky above the arena.",
                  "Abjurer must layer maximum party AoE ward on every fourth round."),
            _mech("Seven Seals", "Path of Exile (Uber Elder)", "phase_70",
                  "Glowing sigils ignite on the floor, buffing Azathor if left unbroken.",
                  "Assign two agile players to step on and break the seals cleanly."),
            _mech("End of Days Enrage", "WoW (Mythic Enrage)", "enrage_150s",
                  "The seventh seal shatters and Azathor begins casting unstoppable doom.",
                  "Hard DPS check: Bard haste, Witch weaken, and full caster burn."),
        ],
        "Inside the collapsed planar vault at the end of the Hell Overhaul rift, past four apocalyptic horsemen.",
        ("apocalypse", "cataclysm", "doom", "armageddon", "herald", "seal", "ruin", "destroyer", "ender", "annihilation", "staff", "artifact", "relic", "legendary", "mythic", "supreme", "ultimate", "god", "godly", "divine"),
        ("weapon", "trinket", "ring", "amulet"),
        "A towering four-armed harbinger clad in fractured star-metal, gripping the Apocalypse staff. Every world-ending artifact in the deepest vaults answers his call.",
    ),
    _boss(
        "tiamat_queen_of_chromatic_dragons",
        "Tiamat, Queen of Chromatic Dragons",
        "Five-Headed Sovereign of the Hoard",
        6, 20_000_000, 100, 12, 420_000, 425, 650, 90,
        ["holy", "arcane"], ["fire", "cold", "lightning", "acid", "poison"], ["fear", "charm", "stun", "bleed"],
        [
            _mech("Five-Headed Chromatic Breath", "WoW (Onyxia / Chromaggus) + D&D", "every_4_rounds",
                  "All five dragon heads (red, blue, green, black, white) rear back in unison.",
                  "Abjurer keeps maximum party AoE ward active; Bard cycles elemental resistance songs."),
            _mech("Elemental Shift", "WoW (Chromaggus / Nefarian)", "phase_70",
                  "Tiamat's scales shimmer, cycling which chromatic head leads the assault.",
                  "Witch probes her live vulnerability each shift and calls out the target element."),
            _mech("Draconic Consorts", "EverQuest (Temple of Veeshan)", "phase_35",
                  "Two chromatic wyrmling champions swoop down to flank the raid.",
                  "Off-tank picks up consorts while main tank anchors Tiamat in position 1."),
            _mech("Hoard-Queen's Enrage", "Dark Souls (Midir) / WoW Raid Enrage", "enrage_180s",
                  "Tiamat roars with all five throats, shattering the cavern pillars in fury.",
                  "Coordinate Bard haste, Abjurer weaken, and Witch vulnerability for the final burn."),
        ],
        "Sealed behind the five-lock Chromatic Gate at the deepest root of the volcanic caldera, guarded by five elder chromatic wyrms.",
        ("tiamat", "chromatic", "five-headed", "dragon", "wyrm", "dragonscale", "mithril", "leggings", "breastplate", "bplate", "armshields", "hoard", "queen", "draconic"),
        ("legs", "chest", "bracers", "weapon"),
        "A thirty-meter five-headed dragon queen whose scales shift across crimson, sapphire, emerald, obsidian, and frost white. Her mountain hoard holds the legendary Leggings of Tiamat, Mithril Breastplate of Tiamat, and Leather Armshields of Tiamat.",
    ),
]

EQUIPMENT_MOBS: Dict[str, Dict[str, Any]] = {b["key"]: b for b in _BOSS_DEFINITIONS}


# ---------------------------------------------------------------------------
# Canonical snapshots for secondary catalogs (so pure-Python imports without
# Django still audit 100% of HOLM's equipment; live Django merges dynamically)
# ---------------------------------------------------------------------------

_FARMLAND_LOOT_SNAPSHOT: Dict[str, Dict[str, Any]] = {
    "cloverleaf_luck_charm": {"name": "Cloverleaf Luck Charm", "slot": "trinket", "level": 15, "stats": {"dex": 1, "cha": 1}},
    "spurred_rooster_charm": {"name": "Spurred Rooster Charm", "slot": "trinket", "level": 15, "stats": {"str": 1, "dex": 1}},
    "twisted_copper_field_ring": {"name": "Twisted Copper Field-Ring", "slot": "ring", "level": 15, "stats": {"dex": 1, "sta": 1}},
    "tarnished_yeoman_band": {"name": "Tarnished Yeoman's Band", "slot": "ring", "level": 15, "stats": {"str": 1, "con": 1}},
    "straw_woven_talisman": {"name": "Straw-Woven Talisman", "slot": "amulet", "level": 15, "stats": {"con": 1, "wis": 1}},
    "amber_honey_amulet": {"name": "Amber Honey Amulet", "slot": "amulet", "level": 15, "stats": {"int": 1, "cha": 1}},
    "oat_sheaf_charm": {"name": "Oat-Sheaf Charm", "slot": "trinket", "level": 17, "stats": {"sta": 2, "con": 1}},
    "iron_horseshoe_charm": {"name": "Iron Horseshoe Charm", "slot": "trinket", "level": 17, "stats": {"str": 2, "ac": 1}},
    "shepherd_silver_ring": {"name": "Shepherd's Silver Ring", "slot": "ring", "level": 17, "stats": {"wis": 2, "int": 1}},
    "creek_pebble_ring": {"name": "Creek-Pebble Ring", "slot": "ring", "level": 17, "stats": {"int": 2, "ac": 1}},
    "millstone_pendant": {"name": "Millstone Pendant", "slot": "amulet", "level": 17, "stats": {"con": 2, "ac": 1}},
    "bronze_bell_amulet": {"name": "Bronze Bell Amulet", "slot": "amulet", "level": 17, "stats": {"dex": 2, "ac": 1}},
    "goblin_tooth_fetish": {"name": "Goblin Tooth Fetish", "slot": "trinket", "level": 20, "stats": {"str": 2, "dex": 2}},
    "star_touched_corn_charm": {"name": "Star-Touched Corn Charm", "slot": "trinket", "level": 20, "stats": {"int": 2, "wis": 2}},
    "raider_iron_signet": {"name": "Raider's Iron Signet", "slot": "ring", "level": 20, "stats": {"str": 2, "con": 1, "ac": 1}},
    "blight_ward_ring": {"name": "Blight-Ward Ring", "slot": "ring", "level": 20, "stats": {"int": 2, "wis": 1, "ac": 1}},
    "warren_glass_amulet": {"name": "Warren-Glass Amulet", "slot": "amulet", "level": 20, "stats": {"int": 2, "cha": 2}},
    "reaper_ward_medallion": {"name": "Reaper's Ward Medallion", "slot": "amulet", "level": 20, "stats": {"str": 2, "con": 2, "ac": 1}},
    "bramwell_fleece_charm": {"name": "Bramwell's Fleece-Lined Charm", "slot": "trinket", "level": 18, "stats": {"con": 1, "ac": 1}},
    "signet_of_the_long_fields": {"name": "Signet of the Long Fields", "slot": "ring", "level": 20, "stats": {"str": 2, "con": 1, "ac": 1}},
    "hilda_hearthstone_amulet": {"name": "Hilda's Hearthstone Amulet", "slot": "amulet", "level": 20, "stats": {"wis": 2, "int": 2, "ac": 1}},
    "horseshoe_luck_charm": {"name": "Joric's Horseshoe Luck Charm", "slot": "trinket", "level": 20, "stats": {"dex": 2, "sta": 1, "ac": 1}},
}

_JEWELER_SNAPSHOT: Dict[str, Dict[str, Any]] = {
    "jeweler_iron_band_ring": {"name": "Iron Band Ring", "slot": "ring", "level": 15, "stats": {"str": 1}},
    "jeweler_oakheart_ring": {"name": "Oakheart Ring", "slot": "ring", "level": 16, "stats": {"con": 1}},
    "jeweler_granite_ring": {"name": "Granite Ring", "slot": "ring", "level": 18, "stats": {"ac": 2}},
    "jeweler_copper_ring": {"name": "Copper Ring", "slot": "ring", "level": 15, "stats": {"dex": 1}},
    "jeweler_bone_ring": {"name": "Bone Ring", "slot": "ring", "level": 16, "stats": {"wis": 1}},
    "jeweler_silver_ring": {"name": "Silver Ring", "slot": "ring", "level": 17, "stats": {"int": 1}},
    "jeweler_moon_ring": {"name": "Moon Ring", "slot": "ring", "level": 18, "stats": {"wis": 2}},
    "jeweler_gilt_ring": {"name": "Gilt Ring", "slot": "ring", "level": 17, "stats": {"cha": 2}},
    "jeweler_iron_torque": {"name": "Iron Torque", "slot": "amulet", "level": 18, "stats": {"str": 2}},
    "jeweler_river_necklace": {"name": "River Necklace", "slot": "amulet", "level": 18, "stats": {"dex": 2}},
    "jeweler_scholar_necklace": {"name": "Scholar Necklace", "slot": "amulet", "level": 19, "stats": {"int": 2}},
    "jeweler_trader_necklace": {"name": "Trader Necklace", "slot": "amulet", "level": 19, "stats": {"cha": 2}},
    "jeweler_bear_amulet": {"name": "Bear Amulet", "slot": "amulet", "level": 20, "stats": {"str": 2, "con": 1}},
    "jeweler_ward_amulet": {"name": "Ward Amulet", "slot": "amulet", "level": 21, "stats": {"ac": 3}},
    "jeweler_sage_amulet": {"name": "Sage Amulet", "slot": "amulet", "level": 21, "stats": {"wis": 2, "int": 1}},
    "jeweler_runner_amulet": {"name": "Runner Amulet", "slot": "amulet", "level": 20, "stats": {"dex": 2, "sta": 1}},
    "jeweler_lantern_amulet": {"name": "Lantern Amulet", "slot": "amulet", "level": 19, "stats": {"wis": 1, "light": 1}},
    "jeweler_small_might_charm": {"name": "Small Might Charm", "slot": "trinket", "level": 16, "stats": {"str": 1}},
    "jeweler_small_vigor_charm": {"name": "Small Vigor Charm", "slot": "trinket", "level": 16, "stats": {"con": 1}},
    "jeweler_small_grace_charm": {"name": "Small Grace Charm", "slot": "trinket", "level": 16, "stats": {"dex": 1}},
    "jeweler_small_barter_charm": {"name": "Small Barter Charm", "slot": "trinket", "level": 16, "stats": {"cha": 1}},
    "jeweler_grand_mind_charm": {"name": "Grand Mind Charm", "slot": "trinket", "level": 26, "stats": {"int": 3, "wis": 2}},
    "jeweler_grand_bulwark_charm": {"name": "Grand Bulwark Charm", "slot": "trinket", "level": 28, "stats": {"con": 3, "ac": 3}},
    "jeweler_grand_renewal_charm": {"name": "Grand Renewal Charm", "slot": "trinket", "level": 27, "stats": {"regen": 3}},
    "jeweler_relic_wanderer_charm": {"name": "Relic Wanderer Charm", "slot": "trinket", "level": 35, "stats": {"dex": 4, "sta": 3}},
    "jeweler_relic_tide_charm": {"name": "Relic Tide Charm", "slot": "trinket", "level": 36, "stats": {"wis": 4, "water_res": 10}},
    "jeweler_relic_sovereign_charm": {"name": "Relic Sovereign Charm", "slot": "trinket", "level": 40, "stats": {"str": 4, "cha": 4}},
}

_LIVE_DB_EQUIPMENT_SNAPSHOT: Dict[str, Dict[str, Any]] = {
    "db_apocalypse_staff": {"name": "Apocalypse staff", "slot": "weapon", "level": 95, "stats": {"spell_power": 45, "int": 12}},
    "db_staff_of_the_ancients": {"name": "Staff of the ancients", "slot": "weapon", "level": 78, "stats": {"spell_power": 36, "wis": 10}},
    "db_prismatic_amulet": {"name": "Prismatic amulet", "slot": "amulet", "level": 76, "stats": {"all_res": 15, "int": 8}},
    "db_legendary_focus_crystal": {"name": "Legendary Focus Crystal", "slot": "trinket", "level": 54, "stats": {"spell_power": 24, "wis": 8}},
    "db_blue_satin_sleeve": {"name": "Blue satin sleeve", "slot": "bracers", "level": 24, "stats": {"dex": 3, "ac": 4}},
    "db_spider_necklace": {"name": "Spider necklace", "slot": "amulet", "level": 17, "stats": {"poison_res": 10, "dex": 2}},
    "db_cloak_of_the_ages": {"name": "Cloak of the Ages", "slot": "cloak", "level": 59, "stats": {"wis": 10, "int": 10, "ac": 12}},
    "db_sash_of_the_storm": {"name": "Sash of the Storm", "slot": "belt", "level": 73, "stats": {"lightning_res": 20, "dex": 9}},
    "db_energy_ball": {"name": "Energy ball", "slot": "offhand", "level": 29, "stats": {"spell_power": 14, "int": 5}},
    "db_sapphire_boots_of_swiftness": {"name": "Sapphire Boots of Swiftness", "slot": "boots", "level": 31, "stats": {"dex": 7, "speed": 6}},
    "db_infused_golden_greaves": {"name": "Infused Golden Greaves", "slot": "legs", "level": 26, "stats": {"ac": 12, "con": 5}},
    "db_dark_ring_of_nosferatu": {"name": "Dark ring of Nosferatu", "slot": "ring", "level": 34, "stats": {"lifesteal": 8, "str": 6}},
    "db_royal_blaze_breastplate": {"name": "Royal Blaze Breastplate", "slot": "chest", "level": 88, "stats": {"ac": 38, "fire_res": 25}},
    "db_velvet_glove": {"name": "Velvet glove", "slot": "gloves", "level": 28, "stats": {"dex": 5, "crit": 3}},
    "db_silken_sleeve": {"name": "Silken sleeve", "slot": "bracers", "level": 17, "stats": {"dex": 2, "ac": 3}},
    "db_golden_circle": {"name": "Golden Circle", "slot": "helm", "level": 80, "stats": {"ac": 22, "wis": 10, "cha": 10}},
    "db_lesser_dexterity_anklet": {"name": "Lesser Dexterity Anklet", "slot": "boots", "level": 16, "stats": {"dex": 2}},
    "db_watchmans_woven_grey_cloak": {"name": "a watchman's woven grey cloak", "slot": "cloak", "level": 20, "stats": {"ac": 5, "dex": 2}},
    "db_simple_iron_blade": {"name": "Simple iron blade", "slot": "weapon", "level": 15, "stats": {"damage": 12}},
    "db_artisans_brass_compass": {"name": "an artisan's brass compass", "slot": "amulet", "level": 22, "stats": {"wis": 3, "dex": 2}},
    "db_vaelgors_bronze_glaive": {"name": "Vaelgor's bronze glaive", "slot": "weapon", "level": 58, "stats": {"damage": 48, "str": 10}},
    "db_dawnbreaker_shortblade": {"name": "Dawnbreaker Shortblade", "slot": "weapon", "level": 75, "stats": {"damage": 56, "holy": 18}},
    "db_iron_dagger": {"name": "an iron dagger", "slot": "weapon", "level": 15, "stats": {"damage": 9, "dex": 1}},
    "db_rusty_shortsword": {"name": "a rusty shortsword", "slot": "weapon", "level": 15, "stats": {"damage": 10}},
    "db_notched_handaxe": {"name": "a notched handaxe", "slot": "weapon", "level": 15, "stats": {"damage": 11, "str": 1}},
    "db_studded_cudgel": {"name": "a studded cudgel", "slot": "weapon", "level": 15, "stats": {"damage": 11}},
    "db_leather_gloves": {"name": "Leather gloves", "slot": "gloves", "level": 15, "stats": {"ac": 3}},
    "db_ring_of_underwater_action": {"name": "Ring of Underwater Action", "slot": "ring", "level": 19, "stats": {"water_breath": 1, "con": 2}},
    "db_leather_boots": {"name": "Leather boots", "slot": "boots", "level": 15, "stats": {"ac": 3}},
    "db_leather_vest": {"name": "Leather vest", "slot": "chest", "level": 15, "stats": {"ac": 6}},
    "db_small_wooden_shield": {"name": "Small wooden shield", "slot": "shield", "level": 15, "stats": {"ac": 5}},
}


# ---------------------------------------------------------------------------
# Explicit Iconic Pins (100% lore-faithful boss assignments)
# ---------------------------------------------------------------------------

ICONIC_ITEM_PINS: Dict[str, str] = {
    # All 7 Tiamat items -> Tiamat, Queen of Chromatic Dragons (20,000,000 XP)
    "mithril_breastplate_of_tiamat": "tiamat_queen_of_chromatic_dragons",
    "mithril_bplate_of_tiamat_sd": "tiamat_queen_of_chromatic_dragons",
    "leather_armshields_of_tiamat": "tiamat_queen_of_chromatic_dragons",
    "leather_tiamat_armshields_d_c": "tiamat_queen_of_chromatic_dragons",
    "magical_leggings_of_tiamat": "tiamat_queen_of_chromatic_dragons",
    "magic_legs_of_tiamat_frayed": "tiamat_queen_of_chromatic_dragons",
    "tiamat_leggings": "tiamat_queen_of_chromatic_dragons",
    # Live DB iconic artifacts
    "db_apocalypse_staff": "apocalypse_herald_azathor",
    "db_staff_of_the_ancients": "astral_archon_velenis",
    "db_prismatic_amulet": "astral_archon_velenis",
    "db_legendary_focus_crystal": "mind_flayer_elder_xyth",
    "db_cloak_of_the_ages": "lady_ashvane_chronomancer",
    "db_sash_of_the_storm": "storm_sovereign_raiden",
    "db_sapphire_boots_of_swiftness": "frostmaw_yeti_patriarch",
    "db_dark_ring_of_nosferatu": "crimson_duke_nosferatu",
    "db_royal_blaze_breastplate": "molten_god_ragnaros_prime",
    "db_vaelgors_bronze_glaive": "iron_emperor_vaelgor",
    "db_dawnbreaker_shortblade": "valkyrie_matriarch_freya",
    "db_golden_circle": "obsidian_monarch_kaldor",
    "db_infused_golden_greaves": "dread_knight_valerius",
    "db_spider_necklace": "blackfang_broodmother",
    "db_ring_of_underwater_action": "captain_saltvein",
    "db_energy_ball": "archmage_solaris_the_fractured",
    "db_watchmans_woven_grey_cloak": "shade_warden_kestrel",
    "db_artisans_brass_compass": "master_tinker_voss",
    "db_velvet_glove": "whispering_assassin_nyx",
    "db_blue_satin_sleeve": "whispering_assassin_nyx",
    "db_silken_sleeve": "blackfang_broodmother",
    "db_notched_handaxe": "grimjaw_gnoll_warlord",
    "db_rusty_shortsword": "grimjaw_gnoll_warlord",
    "db_studded_cudgel": "grimjaw_gnoll_warlord",
    "db_simple_iron_blade": "forge_overseer_brik",
    "db_small_wooden_shield": "forge_overseer_brik",
    "db_iron_dagger": "whispering_assassin_nyx",
    "db_leather_vest": "ironhide_bog_troll",
    "db_leather_boots": "ironhide_bog_troll",
    "db_leather_gloves": "ironhide_bog_troll",
    "db_lesser_dexterity_anklet": "shade_warden_kestrel",
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")


def _normalize_slot(slot: Optional[str]) -> str:
    s = str(slot or "trinket").lower().strip()
    mapping = {
        "finger": "ring",
        "neck": "amulet",
        "torso": "chest",
        "head": "helm",
        "feet": "boots",
        "hands": "gloves",
        "left hand": "gloves",
        "right hand": "gloves",
        "arms": "bracers",
        "left arm": "bracers",
        "right arm": "bracers",
        "wield": "weapon",
        "held": "offhand",
        "eyes": "trinket",
        "charm": "trinket",
        "curio": "trinket",
        "focus": "offhand",
        "light": "trinket",
    }
    return mapping.get(s, s)


def _tier_for_daran_level(level_tier: int) -> int:
    lvl = max(1, int(level_tier or 1))
    for t in range(1, 7):
        lo, hi = XP_TIERS[t]["daran_tier_range"]
        if lo <= lvl <= hi:
            return t
    return 6 if lvl > 1000 else 1


def _tier_for_item_level(level: int) -> int:
    lvl = max(1, int(level or 1))
    if lvl <= 22:
        return 1
    if lvl <= 32:
        return 2
    if lvl <= 45:
        return 3
    if lvl <= 60:
        return 4
    if lvl <= 80:
        return 5
    return 6


def _drop_chance_for_item(tier: int, iconic: bool = False) -> float:
    if iconic:
        return round(max(0.05, 0.14 - (tier - 1) * 0.015), 3)
    base = {1: 0.24, 2: 0.20, 3: 0.16, 4: 0.13, 5: 0.10, 6: 0.08}
    return base.get(tier, 0.12)


def get_all_audited_equipment(include_live_db: bool = True) -> Dict[str, Dict[str, Any]]:
    """Return a unified dict of every audited equipment item across HOLM."""
    items: Dict[str, Dict[str, Any]] = {}

    # 1. Daran's Equipment Catalog (2,152 items, enriched with normalized paired slots)
    for key, rec in DARAN_EQUIPMENT.items():
        daran_lvl = int(rec.get("level_tier") or 10)
        tier = _tier_for_daran_level(daran_lvl)
        dharan_rec = get_dharan_item(key)
        items[key] = {
            "item_key": key,
            "name": str(rec.get("name") or key),
            "source": "daran_equipment",
            "slot": _normalize_slot(rec.get("slot")),
            "normalized_slot": dharan_rec["slot"] if dharan_rec else _normalize_slot(rec.get("slot")),
            "covers_slots": dharan_rec["covers_slots"] if dharan_rec else (_normalize_slot(rec.get("slot")),),
            "level_req": max(15, min(100, int(round(14 + (daran_lvl / 1000.0) * 86)))),
            "target_tier": tier,
            "stats": dict(rec.get("stats") or {}),
            "normalized_stats": dict(dharan_rec["stats"]) if dharan_rec else {},
        }

    # 2. loot_economy.ITEMS_CATALOG equipment items (296 items)
    for key, rec in ITEMS_CATALOG.items():
        slot = str(rec.get("slot") or "").lower()
        if slot not in LOOT_ECONOMY_EQUIPMENT_SLOTS:
            continue
        lvl = int(rec.get("level") or 1)
        items[key] = {
            "item_key": key,
            "name": str(rec.get("name") or key),
            "source": "loot_economy",
            "slot": _normalize_slot(slot),
            "level_req": max(1, lvl),
            "target_tier": _tier_for_item_level(max(15, lvl)),
            "stats": dict(rec.get("stats") or {}),
        }

    # 3. Rings of Knowledge (10 items)
    for spell_key, rec in RINGS_OF_KNOWLEDGE.items():
        item_key = f"ring_of_knowledge_{_slug(spell_key)}"
        name = rec.get("name") if isinstance(rec, dict) else f"Ring of Knowledge ({spell_key.replace('_', ' ')})"
        items[item_key] = {
            "item_key": item_key,
            "name": str(name),
            "source": "rings_of_knowledge",
            "slot": "ring",
            "level_req": 28,
            "target_tier": 2,
            "stats": {"teaches_spell": spell_key, "int": 3, "wis": 3},
        }

    # 4. Farmland Loot (22 items: FARM_LOOT_POOL + FARM_QUEST_REWARDS)
    for key, rec in _FARMLAND_LOOT_SNAPSHOT.items():
        items[key] = {
            "item_key": key,
            "name": rec["name"],
            "source": "farmland_loot",
            "slot": _normalize_slot(rec["slot"]),
            "level_req": rec["level"],
            "target_tier": 1,
            "stats": dict(rec["stats"]),
        }

    # 5. Valenholm Jeweler Catalog (27 items)
    for key, rec in _JEWELER_SNAPSHOT.items():
        items[key] = {
            "item_key": key,
            "name": rec["name"],
            "source": "jeweler",
            "slot": _normalize_slot(rec["slot"]),
            "level_req": rec["level"],
            "target_tier": _tier_for_item_level(rec["level"]),
            "stats": dict(rec["stats"]),
        }

    # 6. Live DB GameItem equipment snapshot (31 distinct items)
    for key, rec in _LIVE_DB_EQUIPMENT_SNAPSHOT.items():
        items[key] = {
            "item_key": key,
            "name": rec["name"],
            "source": "live_db_gameitem",
            "slot": _normalize_slot(rec["slot"]),
            "level_req": rec["level"],
            "target_tier": _tier_for_item_level(rec["level"]),
            "stats": dict(rec["stats"]),
        }

    # 7. Dynamic merge of any additional live Evennia DB GameItem equipment
    if include_live_db:
        try:
            from django.conf import settings

            if settings.configured:
                from evennia.objects.models import ObjectDB

                existing_names = {v["name"].lower() for v in items.values()}
                qs = ObjectDB.objects.filter(db_typeclass_path="typeclasses.items.GameItem")
                for obj in qs:
                    cat = obj.db.category
                    slot = obj.db.slot
                    if cat in ("weapon", "armor", "equipment", "shield") or slot:
                        if obj.key.lower() not in existing_names:
                            dyn_key = f"db_{_slug(obj.key)}"
                            lvl = int(obj.db.level or 15)
                            items[dyn_key] = {
                                "item_key": dyn_key,
                                "name": obj.key,
                                "source": "live_db_gameitem",
                                "slot": _normalize_slot(slot or cat),
                                "level_req": lvl,
                                "target_tier": _tier_for_item_level(lvl),
                                "stats": {
                                    k: v
                                    for k, v in (
                                        ("damage", obj.db.damage),
                                        ("armor", obj.db.armor),
                                    )
                                    if v is not None
                                },
                            }
                            existing_names.add(obj.key.lower())
        except Exception:
            pass

    return items


def _pick_boss_for_item(item: Dict[str, Any]) -> Tuple[str, bool]:
    """Deterministically pick the best thematic boss for an audited item."""
    item_key = item["item_key"]
    if item_key in ICONIC_ITEM_PINS:
        return ICONIC_ITEM_PINS[item_key], True

    text = f"{item_key} {item['name']}".lower()
    tokens = set(re.findall(r"[a-z]+", text))

    # Hard lore guard: anything mentioning Tiamat goes straight to Tiamat.
    if "tiamat" in tokens or "tiamat" in text:
        return "tiamat_queen_of_chromatic_dragons", True

    # Rings of Knowledge belong to Archmage Solaris (Tier 2)
    if item["source"] == "rings_of_knowledge":
        return "archmage_solaris_the_fractured", True

    target_tier = int(item.get("target_tier") or 1)
    slot = item.get("slot") or "trinket"

    best_key = ""
    best_score = -9999

    for boss in _BOSS_DEFINITIONS:
        score = 0
        tier_diff = abs(boss["tier"] - target_tier)
        # Prefer same tier, allow +/- 1 tier if theme is a strong match.
        score -= tier_diff * 18

        kw_hits = 0
        for kw in boss["theme_keywords"]:
            if kw in tokens:
                kw_hits += 1
                score += 24
            elif len(kw) >= 5 and kw in text:
                kw_hits += 1
                score += 18

        if slot in boss["slot_affinity"]:
            score += 9

        # Deterministic tie-breaker using item_key hash so items spread evenly
        # across bosses in the same tier when no theme keyword matches.
        if kw_hits == 0:
            tie = (sum(ord(c) for c in item_key) + sum(ord(c) for c in boss["key"])) % 7
            score += tie

        if score > best_score:
            best_score = score
            best_key = boss["key"]

    return best_key, False


# ---------------------------------------------------------------------------
# Build the complete item <-> boss index at import time
# ---------------------------------------------------------------------------

_ITEM_TO_MOB_KEY: Dict[str, str] = {}
_NAME_TO_ITEM_KEY: Dict[str, str] = {}
_AUDITED_ITEMS_CACHE: Dict[str, Dict[str, Any]] = {}


def _rebuild_mappings(include_live_db: bool = False) -> None:
    global _AUDITED_ITEMS_CACHE
    _ITEM_TO_MOB_KEY.clear()
    _NAME_TO_ITEM_KEY.clear()
    for boss in EQUIPMENT_MOBS.values():
        boss["drops"] = []

    _AUDITED_ITEMS_CACHE = get_all_audited_equipment(include_live_db=include_live_db)
    for item_key, item in _AUDITED_ITEMS_CACHE.items():
        mob_key, iconic = _pick_boss_for_item(item)
        boss = EQUIPMENT_MOBS[mob_key]
        drop_entry = {
            "item_key": item_key,
            "name": item["name"],
            "source": item["source"],
            "slot": item["slot"],
            "drop_chance": _drop_chance_for_item(boss["tier"], iconic=iconic),
            "level_req": item["level_req"],
            "stats": item["stats"],
            "iconic": iconic,
        }
        boss["drops"].append(drop_entry)
        _ITEM_TO_MOB_KEY[item_key] = mob_key
        _NAME_TO_ITEM_KEY[item["name"].lower()] = item_key
        _NAME_TO_ITEM_KEY[_slug(item["name"])] = item_key


_rebuild_mappings(include_live_db=False)


# ---------------------------------------------------------------------------
# Public Query, Audit, Loot-Roll, and Evennia Spawning API
# ---------------------------------------------------------------------------

def get_mob_for_item(item_key_or_name: str) -> Optional[Dict[str, Any]]:
    """Return the equipment boss dict that drops a given item key or display name."""
    if not item_key_or_name:
        return None
    if item_key_or_name in _ITEM_TO_MOB_KEY:
        return EQUIPMENT_MOBS[_ITEM_TO_MOB_KEY[item_key_or_name]]
    low = item_key_or_name.lower().strip()
    if low in _NAME_TO_ITEM_KEY:
        return EQUIPMENT_MOBS[_ITEM_TO_MOB_KEY[_NAME_TO_ITEM_KEY[low]]]
    slugged = _slug(low)
    if slugged in _NAME_TO_ITEM_KEY:
        return EQUIPMENT_MOBS[_ITEM_TO_MOB_KEY[_NAME_TO_ITEM_KEY[slugged]]]
    return None


def get_drops_for_mob(mob_key: str) -> List[Dict[str, Any]]:
    """Return the complete drop table for a named equipment boss."""
    boss = EQUIPMENT_MOBS.get(mob_key)
    if not boss:
        return []
    return list(boss["drops"])


def audit_unmapped_equipment(include_live_db: bool = True) -> List[str]:
    """Return a list of any audited equipment keys not mapped to an equipment boss.

    Must return [] (0 unmapped items) across all catalogs and live DB GameItems.
    """
    if include_live_db:
        _rebuild_mappings(include_live_db=True)
    all_items = get_all_audited_equipment(include_live_db=include_live_db)
    mapped = set()
    for boss in EQUIPMENT_MOBS.values():
        for drop in boss["drops"]:
            mapped.add(drop["item_key"])
    return sorted(k for k in all_items if k not in mapped)


def get_audit_summary(include_live_db: bool = True) -> Dict[str, Any]:
    """Return high-level counts across sources, tiers, bosses, and unmapped items."""
    unmapped = audit_unmapped_equipment(include_live_db=include_live_db)
    by_source: Dict[str, int] = {}
    by_tier: Dict[int, Dict[str, Any]] = {}
    for tier in range(1, 7):
        tier_bosses = [b for b in EQUIPMENT_MOBS.values() if b["tier"] == tier]
        by_tier[tier] = {
            "label": XP_TIERS[tier]["label"],
            "boss_count": len(tier_bosses),
            "min_xp": min(b["xp"] for b in tier_bosses),
            "max_xp": max(b["xp"] for b in tier_bosses),
            "total_drops": sum(len(b["drops"]) for b in tier_bosses),
        }
    for item in _AUDITED_ITEMS_CACHE.values():
        src = item["source"]
        by_source[src] = by_source.get(src, 0) + 1
    return {
        "total_items_audited": len(_AUDITED_ITEMS_CACHE),
        "total_bosses": len(EQUIPMENT_MOBS),
        "unmapped_count": len(unmapped),
        "min_xp": min(b["xp"] for b in EQUIPMENT_MOBS.values()),
        "max_xp": max(b["xp"] for b in EQUIPMENT_MOBS.values()),
        "by_source": by_source,
        "by_tier": by_tier,
    }


def roll_equipment_mob_drops(
    mob_key: str,
    rng: Optional[random.Random] = None,
    guaranteed_rolls: int = 1,
    spawn_in: Any = None,
) -> List[Dict[str, Any]]:
    """Roll loot drops for a defeated equipment boss.

    Guarantees at least guaranteed_rolls drops plus an iconic bonus roll.
    When spawn_in is an Evennia object (room or corpse), spawns real
    typeclasses.items.GameItem objects inside it.
    """
    boss = EQUIPMENT_MOBS.get(mob_key)
    if not boss or not boss["drops"]:
        return []
    r = rng or random
    pool = boss["drops"]
    chosen: List[Dict[str, Any]] = []
    seen_keys = set()

    # Weighted guaranteed rolls
    weights = [max(0.01, float(d["drop_chance"])) for d in pool]
    for _ in range(max(1, int(guaranteed_rolls))):
        pick = r.choices(pool, weights=weights, k=1)[0]
        if pick["item_key"] not in seen_keys:
            chosen.append(pick)
            seen_keys.add(pick["item_key"])

    # Bonus iconic roll (15% chance)
    iconics = [d for d in pool if d.get("iconic") and d["item_key"] not in seen_keys]
    if iconics and r.random() < 0.15:
        pick = r.choice(iconics)
        chosen.append(pick)
        seen_keys.add(pick["item_key"])

    if spawn_in is not None:
        from evennia.utils.create import create_object

        for drop in chosen:
            cat = "weapon" if drop["slot"] == "weapon" else "armor"
            obj = create_object(
                "typeclasses.items.GameItem",
                key=drop["name"],
                location=spawn_in,
            )
            obj.db.category = cat
            obj.db.slot = drop["slot"]
            obj.db.level = drop["level_req"]
            obj.db.item_key = drop["item_key"]
            obj.db.item_stats = dict(drop["stats"])
            obj.db.dropped_by = mob_key
            obj.db.desc = (
                f"{drop['name']} claimed from {boss['name']} "
                f"(Tier {boss['tier']}, {boss['xp']:,} XP boss)."
            )

    return chosen


def spawn_equipment_mob(mob_key: str, location: Any = None) -> Any:
    """Spawn a live Evennia typeclasses.monsters.Monster for an equipment boss."""
    boss = EQUIPMENT_MOBS.get(mob_key)
    if not boss:
        raise KeyError(f"Unknown equipment mob: {mob_key!r}")

    from evennia.utils.create import create_object

    mob = create_object(
        "typeclasses.monsters.Monster",
        key=boss["name"],
        location=location,
    )
    mob.db.equipment_mob_key = boss["key"]
    mob.db.title = boss["title"]
    mob.db.is_boss = True
    mob.db.is_equipment_mob = True
    mob.db.boss_tier = boss["tier"]
    mob.db.level = boss["recommended_level"]
    mob.db.xp_reward = boss["xp"]
    mob.db.hp = boss["hp"]
    mob.db.max_hp = boss["hp"]
    mob.db.damage_min = boss["damage_min"]
    mob.db.damage_max = boss["damage_max"]
    mob.db.armor = boss["armor"]
    mob.db.vulnerabilities = list(boss["vulnerabilities"])
    mob.db.resistances = list(boss["resistances"])
    mob.db.immunities = list(boss["immunities"])
    mob.db.mechanics = list(boss["mechanics"])
    mob.db.recommended_party_size = boss["recommended_party_size"]
    mob.db.lair_hint = boss["lair_hint"]
    mob.db.sentient = True
    mob.db.desc = boss["desc"]
    from world import room_lock

    room_lock.apply_boss_room_lock(mob, boss.get("room_lock"))
    return mob
