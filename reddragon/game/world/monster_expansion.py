"""
HOLM Monster Expansion Registry (224 Thematic Equipment Mobs, L10 to L520).

Adds 224 new thematic monsters and equipment carriers distributed across
14 overland, mid-game (L10 to L50), upper-mid (L52 to L79), and true endgame
(L80 to L520) zones. Every mob carries:
- A clear mob_type tag (undead, elemental, construct, demon, dragon, beast,
  humanoid, aberration) and elemental/physical resistance profile for caster
  guild and sub-guild specialization niches.
- An explicit encounter_role (solo, duo, party, raid_guardian).
- A room_lock tag (none, engaged, sealed) read by world/room_lock.py so
  tough equipment monsters lock players into the room and prevent walk-out
  fight cheesing.
- Smooth level, HP, damage, armor, and XP scaling all the way to L520.
- Thematic drop pools wired directly to HOLM's 2,500+ IoM/Dharan equipment
  catalog (including paired-slot caster INT/WIS/SP-regen gear, martial
  weapons, and armor).

Pure Python at import time (lazy Evennia imports inside spawn/drop helpers).
Metric units only. Zero em dashes or en dashes.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Tuple

from world.content.daran_equipment import DARAN_EQUIPMENT
from world.equipment_mobs import get_all_audited_equipment

VALID_MOB_TYPES: Tuple[str, ...] = (
    "undead",
    "elemental",
    "construct",
    "demon",
    "dragon",
    "beast",
    "humanoid",
    "aberration",
)

VALID_ELEMENTS: Tuple[str, ...] = (
    "fire",
    "cold",
    "lightning",
    "acid",
    "poison",
    "holy",
    "psionic",
    "physical",
)

VALID_ROOM_LOCKS: Tuple[str, ...] = ("none", "engaged", "sealed")

VALID_ENCOUNTER_ROLES: Tuple[str, ...] = ("solo", "duo", "party", "raid_guardian")

ZONE_METADATA: Dict[str, Dict[str, Any]] = {
    "valenholm_wilds": {"name": "Valenholm Borderlands", "band": "overland", "level_range": (10, 15)},
    "gossamer_swamp": {"name": "Gossamer Swamp", "band": "overland", "level_range": (12, 18)},
    "ashfall_citadel": {"name": "Ashfall Citadel", "band": "midgame", "level_range": (15, 23)},
    "drowned_reliquary": {"name": "The Drowned Reliquary", "band": "midgame", "level_range": (18, 26)},
    "frostspire_crags": {"name": "Frostspire Crags", "band": "midgame", "level_range": (22, 30)},
    "shattered_astral_wastes": {"name": "Shattered Astral Wastes", "band": "midgame", "level_range": (30, 38)},
    "blackspire_abyss": {"name": "Blackspire Abyss", "band": "midgame", "level_range": (36, 44)},
    "storm_titan_crown": {"name": "Crown of the Storm Titans", "band": "midgame", "level_range": (42, 50)},
    "hell_depths": {"name": "Infernal Depths of Hell", "band": "upper_mid", "level_range": (52, 66)},
    "sunken_sanctum": {"name": "Sunken Sanctum", "band": "upper_mid", "level_range": (64, 79)},
    "obsidian_rift": {"name": "The Obsidian Rift", "band": "endgame", "level_range": (80, 150)},
    "void_citadel": {"name": "The Void-Torn Citadel", "band": "endgame", "level_range": (150, 260)},
    "fallen_stars": {"name": "Throne of Fallen Stars", "band": "endgame", "level_range": (260, 380)},
    "primordial_maw": {"name": "The Primordial Maw", "band": "endgame", "level_range": (380, 520)},
}

_ROLE_MULT: Dict[str, Tuple[float, float, float, int]] = {
    "solo": (1.00, 1.00, 1.00, 1),
    "duo": (1.18, 1.12, 1.15, 2),
    "party": (1.42, 1.28, 1.32, 4),
    "raid_guardian": (1.75, 1.45, 1.55, 6),
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")


def _compute_stats(level: int, role: str) -> Dict[str, int]:
    """Smooth, monotonic stat curve from L10 to L520 aligned with HOLM zones."""
    lv = max(1, int(level))
    hp_mult, dmg_mult, xp_mult, party_size = _ROLE_MULT[role]

    # Piecewise-smooth continuous curve matching HOLM mid-game and L80-L520 zones
    if lv <= 50:
        base_xp = int(85 * (lv ** 2.38))
        base_hp = int(14 * (lv ** 1.92))
        base_dmg = int(3.2 + lv * 2.45)
        base_armor = int(2 + lv * 1.25)
    elif lv < 80:
        t = (lv - 50) / 30.0
        base_xp = int(940_000 + t * 560_000)
        base_hp = int(25_600 + t * 39_400)
        base_dmg = int(126 + t * 114)
        base_armor = int(65 + t * 47)
    else:
        # L80 (1.5M XP) smoothly up to L520 (22M+ base XP, 26M+ for raid guardians)
        span = lv - 80
        base_xp = int(1_500_000 + (span ** 1.26) * 8_850)
        base_hp = int(65_000 + (span ** 1.48) * 168)
        base_dmg = int(240 + (span ** 1.15) * 1.28)
        base_armor = int(112 + span * 0.96)

    xp = int(round((base_xp * xp_mult) / 500.0) * 500)
    hp = int(round((base_hp * hp_mult) / 50.0) * 50)
    d_min = max(6, int(base_dmg * 0.85 * dmg_mult))
    d_max = max(d_min + 4, int(base_dmg * 1.22 * dmg_mult))
    armor = max(4, int(base_armor * (1.0 + (hp_mult - 1.0) * 0.35)))
    return {
        "xp": max(5_000, xp),
        "hp": max(250, hp),
        "damage_min": d_min,
        "damage_max": d_max,
        "armor": armor,
        "recommended_party_size": party_size,
    }


_RAW_MOB_SPECS: Tuple[Tuple[Any, ...], ...] = (
    ["vb_briar_stalker","Briar-Hide Stalker","Thornroad Prowler","valenholm_wilds",10,"beast","solo","none","paired_slots",["boots","legs"],["fire","acid"],["poison"],[],"A lean, moss-ribbed hound that hunts along the southern hedgerows of Valenholm. Its pelt smells of crushed bramble and dried river clay."],
    ["vb_hedge_hexer","Hedge-Road Hexer","Outcast Hedge-Mage","valenholm_wilds",10,"humanoid","solo","none","caster_int",["ring","amulet","cloak"],["physical","poison"],["psionic"],[],"A ragged runaway from the Valenholm arcana halls who trades stolen cantrips for traveler purses. Charred parchment strips dangle from his belt."],
    ["vb_grave_marrow","Roadside Marrow-Walker","Unquiet Milestone Dead","valenholm_wilds",11,"undead","solo","none","martial_weapon",["weapon","shield"],["holy","fire"],["cold","poison"],["poison"],"A bleached footman raised from a shallow ditch beside the old post road. Rusty buckles clack against its ribs with every lurching stride."],
    ["vb_cinder_imp","Hearth-Ash Imp","Pilfering Ember Fiend","valenholm_wilds",11,"demon","solo","none","caster_sp",["gloves","bracers","ring"],["cold","holy"],["fire"],[],"A soot-blackened imp no taller than a wine cask that nests inside collapsed kiln chimneys. It hoards tarnished silver rings stolen from farmsteads."],
    ["vb_clay_sentinel","Milestone Clay-Golem","Cracked Road-Ward","valenholm_wilds",12,"construct","solo","none","martial_armor",["chest","helm","belt"],["lightning","acid"],["physical","poison"],["poison"],"A squat boundary warden molded from kiln-baked river clay by long-dead surveyors. Fissures along its shoulders leak fine white dust."],
    ["vb_marsh_wisp","Lantern-Bog Wisp","Wandering Spark","valenholm_wilds",12,"elemental","solo","none","caster_wis",["amulet","trinket","cloak"],["physical","cold"],["lightning","fire"],[],"A bobbing globe of pale marsh-fire that lures drovers off the timber causeway. Its core hums with faint, stolen prayer-chimes."],
    ["vb_eyed_leech","Ditch-Eye Aberrant","Blindwater Creeper","valenholm_wilds",13,"aberration","solo","none","caster_int",["helm","trinket"],["fire","holy"],["psionic","acid"],[],"A pale, segmented crawler ringed with milky eyes that clings beneath stone culverts. Looking too long at its sway leaves a sour hum behind the teeth."],
    ["vb_drake_whelp","Foothill Cinder-Whelp","Stray Ridge Drake","valenholm_wilds",13,"dragon","duo","none","martial_armor",["boots","gloves","chest"],["cold","lightning"],["fire"],[],"A bronze-scaled whelp driven down from the northern crags by larger kin. It guards a shallow scrape lined with bent belt clasps and steel spurs."],
    ["vb_poacher_captain","Red-Snare Poacher Captain","Borderland Brigand","valenholm_wilds",14,"humanoid","duo","none","martial_weapon",["weapon","boots","cloak"],["psionic","fire"],["physical"],[],"A wiry bowman wrapped in waxed deerhide who taxes timber wagons at the ford. His quiver holds iron-barbed bolts and a stolen guild signet."],
    ["vb_boggart_shaman","Thorn-Chant Shaman","Briarwood Mystic","valenholm_wilds",14,"humanoid","duo","none","caster_wis",["legs","boots","amulet"],["fire","physical"],["poison","cold"],[],"An antler-crowned mystic who knots dried nettles into protective wards along the border oaks. His staff rattles with bone beads and silk tassels."],
    ["vb_barrow_knight","Crossroads Barrow-Knight","Oathbound Toll-Keeper","valenholm_wilds",15,"undead","duo","engaged","martial_armor",["chest","shield","helm"],["holy","fire"],["physical","cold"],["poison"],"An armored corpse that rises from a sunken cairn whenever steel crosses the crossroads at dusk. It still wears the enameled mail of a forgotten border watch."],
    ["vb_ironwood_warden","Ironwood Boundary Warden","Ancient Gate Guardian","valenholm_wilds",15,"construct","party","engaged","balanced",["weapon","chest","ring"],["fire","acid"],["physical","lightning"],["poison"],"A three-meter treant-frame plated in riveted iron bands that bars the ruined tollhouse. Runes along its breastplate flare whenever intruders try to slip past."],
    ["gs_silk_weaver","Gossamer Bog-Weaver","Canopy Spinner","gossamer_swamp",12,"beast","solo","none","paired_slots",["gloves","boots","cloak"],["fire"],["poison"],[],"A swollen grey spider that strings silver-white lines between cypress knees. Travelers' silk boots and scarves hang cocooned in its upper web."],
    ["gs_peat_husk","Peat-Preserved Husk","Bog-Sunk Corpse","gossamer_swamp",13,"undead","solo","none","martial_armor",["chest","legs","belt"],["fire","holy"],["poison","cold"],["poison"],"A dark-skinned corpse tanned by acidic bog water into leather-hard resilience. Tarnished bronze rings still grip its swollen knuckles."],
    ["gs_mire_ooze","Vitriol Mire-Slime","Fen Dissolver","gossamer_swamp",13,"aberration","solo","none","caster_sp",["ring","amulet","trinket"],["cold","lightning"],["acid","poison"],["acid"],"A translucent green mass drifting across stagnant pools, suspending half-digested buckles and intact rune-stones within its belly."],
    ["gs_reed_elemental","Silt-Mist Elemental","Vapor of the Fen","gossamer_swamp",14,"elemental","solo","none","caster_wis",["cloak","bracers","boots"],["fire","lightning"],["cold","poison"],[],"A swirling column of cold bog fog bound together by drifting spores. Its touch chills armor through and leaves rime on wool."],
    ["gs_fen_cultist","Mire-Choir Acolyte","Sunken Shrine Chanter","gossamer_swamp",15,"humanoid","solo","engaged","caster_int",["helm","amulet","legs"],["physical","holy"],["poison","psionic"],[],"A barefoot devotee wearing stained silk robes dragged through black mud. She chants over sunken lanterns to coax mana from the marsh."],
    ["gs_swamp_imp","Bile-Tongue Quasit","Fenland Trickster","gossamer_swamp",15,"demon","solo","engaged","caster_sp",["ring","gloves","trinket"],["holy","cold"],["poison","fire"],[],"A warty winged fiend that perches on drowned willows and spits caustic globules. It collects shiny clasps and enchanted silk cuffs."],
    ["gs_bog_drake","Mire-Scale Wyvern","Reedbank Ambush Drake","gossamer_swamp",16,"dragon","duo","engaged","martial_weapon",["weapon","boots","legs"],["lightning","cold"],["acid","poison"],[],"A low-slung olive drake that slides off muddy hummocks with frightening speed. Its tail stinger drips thick venom that blisters leather."],
    ["gs_wicker_colossus","Wicker-Bone Effigy","Bound Marsh Construct","gossamer_swamp",16,"construct","duo","engaged","caster_wis",["chest","shield","amulet"],["fire","acid"],["physical","psionic"],["poison"],"A towering lattice of woven willow and bleached deer ribs animated by swamp-witch knots. Inside its ribcage swings a glowing censersphere."],
    ["gs_drowned_reaver","Drowned Toll-Reaver","Fenland Pirate","gossamer_swamp",17,"undead","duo","engaged","martial_weapon",["weapon","belt","boots"],["holy","fire"],["cold","physical"],["poison"],"A waterlogged river raider dragging a rusted boarding axe through knee-deep silt. Barnacles encrust the silver chain looped around its neck."],
    ["gs_lantern_hag","Gossamer Lantern-Hag","Mist-Weaver Matron","gossamer_swamp",17,"humanoid","duo","engaged","caster_int",["cloak","gloves","ring"],["physical","fire"],["psionic","poison"],[],"A stooped crone draped in shimmering web-silk that drinks torchlight. She bargains in stolen memories and enchanted footwear."],
    ["gs_leech_matriarch","Abyssal Leech-Matriarch","Broodmother of the Mire","gossamer_swamp",18,"aberration","party","engaged","paired_slots",["legs","boots","bracers"],["fire","lightning"],["acid","poison"],[],"A four-meter segmented horror that surfaces in a ring of black bubbles, sealing the causeway with sticky mucous threads."],
    ["gs_fen_sovereign","Silt-Crown Hydra","Terror of the Sunken Fen","gossamer_swamp",18,"dragon","party","sealed","balanced",["weapon","chest","amulet","ring"],["fire","lightning"],["acid","poison","cold"],[],"A five-headed swamp serpent whose necks sway like drowned cypresses above the reeds. Its nest holds decades of sunken knightly panoply."],
    ["ac_slag_hound","Slag-Jawed Mastiff","Foundry Guard Beast","ashfall_citadel",15,"beast","solo","engaged","paired_slots",["boots","bracers"],["cold","acid"],["fire"],[],"A heavy iron-collared hound whose coat smolders with fine foundry sparks. Its jaws clamp shut with the force of blacksmith tongs."],
    ["ac_cinder_acolyte","Cinder-Cloister Acolyte","Ash-Priest Novice","ashfall_citadel",15,"humanoid","solo","engaged","caster_wis",["cloak","amulet","gloves"],["cold","physical"],["fire","holy"],[],"A tonsured fire-chanter wearing ash-grey linen trimmed with brass wire. She carries a glowing censer that restores her comrades' zeal."],
    ["ac_charred_legionary","Charred Basalt Legionary","Burnt Rampart Dead","ashfall_citadel",16,"undead","solo","engaged","martial_armor",["chest","shield","helm"],["holy","cold"],["fire","poison"],["poison"],"A blackened skeleton fused inside warped plate armor from an old siege. Embers flicker inside its visor whenever it raises its spear."],
    ["ac_ember_sprite","Crucible Spark-Wraith","Living Furnace Flame","ashfall_citadel",16,"elemental","solo","engaged","caster_int",["ring","trinket","bracers"],["cold"],["fire","physical"],["fire"],"A darting ribbon of white-hot forge flame that leaps from brazier to brazier. Its passing scorches wool and turns copper buckles soft."],
    ["ac_bellows_golem","Bellows-Lung Automaton","Smelter Construct","ashfall_citadel",17,"construct","solo","engaged","martial_armor",["chest","belt","legs"],["lightning","acid"],["fire","physical"],["poison"],"A riveted bronze torso mounted on piston legs that exhales blasts of superheated soot. Its chest grate glows dull cherry red."],
    ["ac_brimstone_fiend","Brimstone Chain-Imp","Furnace Tormentor","ashfall_citadel",17,"demon","solo","engaged","caster_sp",["gloves","ring","amulet"],["cold","holy"],["fire","poison"],[],"A sinewy red fiend dragging barbed iron links across the basalt tiles. It delights in lashing casters mid-incantation."],
    ["ac_magma_drake","Basalt Crag-Drake","Rampart Sun-Basker","ashfall_citadel",18,"dragon","duo","engaged","martial_weapon",["weapon","boots","legs"],["cold","lightning"],["fire"],[],"A slate-colored drake with glowing orange seams between its belly plates. It drops from the bell-spire ledges onto careless climbers."],
    ["ac_ash_warlock","Crucible Pyromancer","Flame-Bound Arcanist","ashfall_citadel",18,"humanoid","duo","engaged","caster_int",["cloak","legs","boots","ring"],["cold","psionic"],["fire"],[],"A masked scholar of Ashfall who weaves volcanic glass threads into silk leggings and robes. His staff crackles with compressed furnace heat."],
    ["ac_cinder_horror","Vitreous Slag-Horror","Glass-Flesh Aberration","ashfall_citadel",19,"aberration","duo","engaged","caster_sp",["amulet","trinket","helm"],["cold","holy"],["fire","psionic"],[],"A many-limbed mass of melted obsidian and whispering bone fused in the citadel's deep kiln. It exudes a dizzying shimmer of heat-mirage."],
    ["ac_forge_reaver","Slag-Hammer Reaver","Foundry Taskmaster","ashfall_citadel",19,"humanoid","duo","engaged","martial_weapon",["weapon","gloves","belt"],["cold","psionic"],["fire","physical"],[],"A broad-shouldered smith-knight wielding a two-handed slag maul. Sparks shower from his pauldrons whenever he braces for a swing."],
    ["ac_pyre_revenant","Pyre-Crowned Revenant","Ashen Executioner","ashfall_citadel",20,"undead","duo","engaged","martial_weapon",["weapon","helm","chest"],["holy","cold"],["fire","physical"],["poison"],"A towering skeletal headsman wreathed in dry, smokeless flame. Its greatsword leaves glowing orange grooves in the flagstones."],
    ["ac_inferno_myrmidon","Crucible Flame-Myrmidon","Armored Fire Elemental","ashfall_citadel",20,"elemental","duo","engaged","caster_int",["bracers","gloves","ring"],["cold"],["fire","lightning"],["fire"],"A disciplined warrior sculpted from roaring magma inside interlocking steel plates. Each footstep leaves a fading puddle of slag."],
    ["ac_obsidian_warden","Obsidian Bell-Warden","Spire Gatekeeper","ashfall_citadel",21,"construct","party","engaged","martial_armor",["shield","chest","boots"],["acid","lightning"],["fire","physical"],["poison"],"A carved volcanic-glass sentinel stationed beneath the citadel's cracked iron bell. Its halberd rings with a deafening bronze toll."],
    ["ac_ash_archpriest","High Cinder-Confessor","Cloister Prelate","ashfall_citadel",21,"humanoid","party","engaged","caster_wis",["amulet","cloak","legs","boots"],["cold","physical"],["fire","holy"],[],"An elderly prelate in gold-threaded ash-silk who tends the eternal crucible. His prayers sear unbelievers while mending his guards' wounds."],
    ["ac_brimstone_baron","Brimstone Pit-Overseer","Demon of the Slag Vault","ashfall_citadel",22,"demon","party","sealed","caster_sp",["weapon","ring","amulet"],["cold","holy"],["fire","physical"],[],"A horned pit-captain wrapped in molten chains that slam the foundry doors shut. No challenger leaves his crucible until one side falls."],
    ["ac_crucible_wyrm","Ashfall Crucible Wyrm","Crowned Basalt Dragon","ashfall_citadel",23,"dragon","raid_guardian","sealed","balanced",["weapon","chest","helm","ring"],["cold","lightning"],["fire","physical"],["fire"],"An ancient iron-scaled dragon coiled around the citadel's central smelter core. Its roar seals the vaulted archway in a curtain of falling ash."],
    ["dr_barnacle_crab","Reliquary Shell-Crusher","Tidal Vault Scuttler","drowned_reliquary",18,"beast","solo","engaged","martial_armor",["shield","chest","bracers"],["lightning","acid"],["cold","physical"],[],"A waist-high kelp-draped crab whose carapace is studded with gilded reliquary coins. Its pincers snap spear shafts cleanly in half."],
    ["dr_brine_corpse","Brine-Bloated Cantor","Drowned Choir Dead","drowned_reliquary",18,"undead","solo","engaged","caster_wis",["amulet","cloak","boots"],["fire","holy"],["cold","poison"],["poison"],"A waterlogged monk whose lungs still gurgle with Latinate hymns. Seawater drips from its silver-stitched stole."],
    ["dr_tide_wraith","Undertow Brine-Elemental","Living Surge","drowned_reliquary",19,"elemental","solo","engaged","caster_sp",["ring","gloves","legs"],["lightning","fire"],["cold","physical"],["cold"],"A surging wall of cold dark seawater shaped into a hooded figure. Swirling shells inside its torso slash like tiny razors."],
    ["dr_coral_golem","Reef-Stone Reliquary Guard","Calcified Construct","drowned_reliquary",19,"construct","solo","engaged","martial_armor",["helm","chest","legs"],["acid","lightning"],["cold","physical"],["poison"],"A temple statue overgrown with razor-sharp white coral that moves with grinding stone joints. Pearls glint inside its hollowed eye sockets."],
    ["dr_abyssal_nautilus","Psionic Deep-Nautilus","Trench Drifter","drowned_reliquary",20,"aberration","solo","engaged","caster_int",["helm","amulet","trinket"],["lightning","fire"],["psionic","cold"],[],"A floating spiral shell trailing luminous violet tentacles through the flooded nave. Its silent pulse bruises the mind from ten paces away."],
    ["dr_sunken_corsair","Sunken-Nave Buccaneer","Tomb Plunderer","drowned_reliquary",20,"humanoid","solo","engaged","martial_weapon",["weapon","boots","belt"],["lightning","psionic"],["cold","poison"],[],"A salt-stained diver in oiled seal-leather armed with a boarding cutlass and grappling hook. She loots silver chalices from the dry crypts."],
    ["dr_kelp_fiend","Drowned-Oath Imp","Tidal Bargain Fiend","drowned_reliquary",21,"demon","duo","engaged","caster_sp",["ring","bracers","gloves"],["holy","lightning"],["cold","fire"],[],"A slick, fin-eared demon bound to the reliquary's flooded confessionals. It whispers drowned sailors' secrets to unnerve spellcasters."],
    ["dr_sea_drake","Trench-Scale Sea Drake","Flooded Crypt Wyrmling","drowned_reliquary",21,"dragon","duo","engaged","paired_slots",["boots","legs","gloves"],["lightning","fire"],["cold","acid"],[],"A sleek blue-green drake that glides effortlessly through waist-deep nave water. Its breath coats stone in freezing brine."],
    ["dr_ossuary_priest","Tide-Blessed Ossuary Priest","Sunken Sacristan","drowned_reliquary",22,"undead","duo","engaged","caster_wis",["amulet","cloak","ring"],["holy","fire"],["cold","psionic"],["poison"],"A skeletal sacristan clutching a coral-encrusted crozier. It raises curtains of freezing mist to shield its bone-relays."],
    ["dr_deep_chanter","Brine-Silk Tidecaller","Sunken Circle Mage","drowned_reliquary",22,"humanoid","duo","engaged","caster_int",["legs","boots","cloak","ring"],["lightning","physical"],["cold","psionic"],[],"A pale arcanist dressed in shimmering sea-silk that never grows heavy when wet. She channels cold current bolts down the narrow colonnade."],
    ["dr_kraken_spawn","Reliquary Tentacle-Spawn","Lesser Deep Horror","drowned_reliquary",23,"aberration","duo","engaged","caster_sp",["trinket","amulet","bracers"],["lightning","fire"],["cold","acid"],[],"A cluster of sucker-lined arms erupting from a cracked marble baptismal font. It drags shields out of fighters' hands."],
    ["dr_drowned_paladin","Oath-Drowned Templar","Fallen Relic-Guard","drowned_reliquary",23,"undead","duo","engaged","martial_weapon",["weapon","shield","chest"],["holy","lightning"],["cold","physical"],["poison"],"A towering knight in green-patina bronze plate who drowned defending the inner sanctum. He still fights with immaculate shield discipline."],
    ["dr_maelstrom_spirit","Abyssal Vortex Spirit","Chained Flood Elemental","drowned_reliquary",24,"elemental","party","engaged","caster_int",["ring","amulet","cloak"],["lightning"],["cold","physical"],["cold"],"A furious whirlpool of black brine bound between two drowned pillars. Its howling spray strips focus from unprepared mages."],
    ["dr_bronze_diver","Reliquary Bell-Automaton","Deep-Vault Construct","drowned_reliquary",24,"construct","party","engaged","martial_armor",["helm","chest","boots"],["lightning","acid"],["cold","physical"],["poison"],"A bulbous diving-bell construct fitted with twin harpoon pistons. Saltwater hisses from its pressure valves whenever it charges."],
    ["dr_abyssal_siren","Drowned-Crown Demoness","Temptress of the Vault","drowned_reliquary",25,"demon","party","sealed","caster_wis",["amulet","ring","legs","boots"],["holy","lightning"],["cold","psionic"],[],"A crowned demon with translucent fins who bars the flooded vault stair with a wall of crushing pressure."],
    ["dr_leviathan_brood","Reliquary Leviathan-Wyrm","Guardian of the Sunken Ark","drowned_reliquary",26,"dragon","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring"],["lightning","fire"],["cold","acid","physical"],["cold"],"A massive serpent-dragon coiled around the drowned golden ark. When disturbed, it floods the entry arch so escape becomes a desperate gamble."],
    ["fc_glacier_stalker","Rime-Fang Snow Stalker","Crag Ambush Cat","frostspire_crags",22,"beast","solo","engaged","paired_slots",["boots","gloves","legs"],["fire"],["cold"],[],"A pale-furred mountain lynx the size of a cart horse that pads silently over crusted snow. Ice crystals rattle along its mane."],
    ["fc_frost_draugr","Rime-Bound Draugr","Frozen Watchman","frostspire_crags",22,"undead","solo","engaged","martial_weapon",["weapon","helm","belt"],["fire","holy"],["cold","poison"],["cold","poison"],"A blue-skinned corpse preserved in glacier ice, clutching a frost-rimmed bearded axe. Its breath freezes into needle-fine snow."],
    ["fc_hail_elemental","Sleet-Shard Elemental","Howling Gale-Form","frostspire_crags",23,"elemental","solo","engaged","caster_int",["ring","bracers","cloak"],["fire"],["cold","lightning"],["cold"],"A jagged pillar of spinning hailstones that whistles like a cracked flute across the ridge. Touching it numbs fingers in seconds."],
    ["fc_ice_golem","Glacier-Block Sentinel","Runed Ice Construct","frostspire_crags",23,"construct","solo","engaged","martial_armor",["chest","shield","legs"],["fire","acid"],["cold","physical"],["cold","poison"],"A slab-shouldered warden chiseled from blue glacial ice and inlaid with silver runes. Blows against its torso ring like striking marble."],
    ["fc_crag_reaver","Frostspire Clan Reaver","Highland Raider","frostspire_crags",24,"humanoid","solo","engaged","martial_weapon",["weapon","boots","chest"],["fire","psionic"],["cold","physical"],[],"A fur-mantled mountain warrior wielding twin notched hatchets. He wears enchanted silk inner-leggings looted from southern mages."],
    ["fc_rime_imp","Hoarfrost Chill-Fiend","Biting Wind Demon","frostspire_crags",24,"demon","solo","engaged","caster_sp",["gloves","ring","trinket"],["fire","holy"],["cold","poison"],[],"A gaunt, ice-horned fiend that clings to icicle eaves and drops onto passing climbers. Its claws drain warmth and mana together."],
    ["fc_white_wyvern","Spire-Crest Ice Wyvern","Ridge Glider","frostspire_crags",25,"dragon","duo","engaged","paired_slots",["boots","legs","cloak"],["fire","lightning"],["cold"],["cold"],"A pearl-scaled wyvern that rides the updrafts around Frostspire Peak. Its screech loosens sheets of razor-edged slate."],
    ["fc_winter_seer","Frost-Silk Rune-Seer","Crag Oracle","frostspire_crags",25,"humanoid","duo","engaged","caster_wis",["amulet","cloak","legs","boots"],["fire","physical"],["cold","psionic"],[],"A blindfolded elder wrapped in pale blue silk who reads omens in cracked icicles. Her chants knit shattered bone and chill enemy blood."],
    ["fc_glacier_eye","Permafrost Mind-Spore","Frozen Aberration","frostspire_crags",26,"aberration","duo","engaged","caster_int",["helm","amulet","ring"],["fire","holy"],["cold","psionic"],[],"A crystalline jellyfish-like parasite thawed from an ancient ice core. It projects freezing nightmares straight into the skull."],
    ["fc_frozen_jarl","Rime-Throne Huskarl","Undead Clan Champion","frostspire_crags",26,"undead","duo","engaged","martial_armor",["chest","helm","weapon"],["fire","holy"],["cold","physical"],["poison"],"A giant skeletal huskarl clad in frost-welded ringmail. He guards the cliffside cairn where his clan buried their finest relics."],
    ["fc_blizzard_archon","Spire-Gale Archon","Greater Ice Elemental","frostspire_crags",27,"elemental","duo","engaged","caster_sp",["bracers","gloves","ring","amulet"],["fire"],["cold","lightning","physical"],["cold"],"A crowned figure of diamond-hard snow surrounded by an orbiting halo of icicles. Every spell it casts cracks the air like splitting timber."],
    ["fc_cryo_warlock","Glacier-Heart Cryomancer","Spire Arcanist","frostspire_crags",27,"humanoid","duo","engaged","caster_int",["cloak","gloves","boots","ring"],["fire","physical"],["cold","psionic"],[],"A frost-lipped mage who wears matched left and right silk boots etched with mana-focus sigils. She specializes in locking foes in place."],
    ["fc_runic_colossus","Frostspire Rune-Colossus","Titan-Forged Sentinel","frostspire_crags",28,"construct","party","engaged","martial_armor",["chest","shield","legs","boots"],["fire","acid"],["cold","lightning","physical"],["poison"],"A five-meter granite and ice giant bolted together with blackened iron staples. Its footsteps shake loose cascades of scree."],
    ["fc_frost_fiend_lord","Rime-Chain Hell-Stalker","Glacier Demon","frostspire_crags",28,"demon","party","engaged","martial_weapon",["weapon","belt","ring"],["fire","holy"],["cold","physical"],[],"A gaunt, frost-rimmed demon dragging a freezing iron flail. Its aura slows healing and chills spellcasters' hands."],
    ["fc_permafrost_lich","Frostspire Bone-Cantor","Glacial Necromancer","frostspire_crags",29,"undead","party","sealed","caster_int",["amulet","ring","cloak","legs"],["fire","holy"],["cold","psionic"],["cold","poison"],"A withered lich seated atop an icicle lectern who seals the cavern arch with a wall of black rime the moment battle begins."],
    ["fc_rime_dragon","Vaelkryx of the Frostspire","Ancient Glacier Dragon","frostspire_crags",30,"dragon","raid_guardian","sealed","balanced",["weapon","chest","helm","amulet"],["fire"],["cold","physical","lightning"],["cold"],"A scarred silver-white dragon whose wings span the entire summit amphitheater. Its freezing gale traps challengers on the ice shelf."],
    ["aw_star_hound","Aether-Phase Hound","Rift-Bred Stalker","shattered_astral_wastes",30,"beast","solo","engaged","paired_slots",["boots","legs","bracers"],["physical","acid"],["psionic","lightning"],[],"A translucent silver hound that flickers two steps sideways between heartbeats. Its pelt smells of ozone and cold starlight."],
    ["aw_astral_shade","Unmoored Astral Shade","Lost Wayfarer Dead","shattered_astral_wastes",30,"undead","solo","engaged","caster_int",["cloak","ring","amulet"],["holy","fire"],["psionic","cold"],["poison"],"The echoed corpse of a navigator torn loose from time in the shattered wastes. Star-charts drift like ash around its hollow shoulders."],
    ["aw_prism_elemental","Prism-Shard Elemental","Refracted Aether","shattered_astral_wastes",31,"elemental","solo","engaged","caster_sp",["amulet","trinket","ring"],["physical","acid"],["lightning","psionic"],[],"A hovering polyhedron of bent light that splits incoming spells into glittering arcs. Its core pulses with pure spell-energy."],
    ["aw_clockwork_warden","Astrolabe Brass-Warden","Shattered Observatory Guard","shattered_astral_wastes",31,"construct","solo","engaged","martial_armor",["helm","chest","shield"],["acid","lightning"],["psionic","physical"],["poison"],"A spinning ring of brass gears mounted around an armored humanoid frame. It measures each foe's stride before striking."],
    ["aw_rift_stalker","Gaze-Spinner Aberrant","Astral Parasite","shattered_astral_wastes",32,"aberration","solo","engaged","caster_int",["helm","gloves","ring"],["physical","fire"],["psionic","lightning"],[],"A floating ribbon of violet flesh studded with golden irises. It feeds directly on unshielded spell-threads."],
    ["aw_star_nomad","Astral-Silk Wayfarer","Wastes Scavenger","shattered_astral_wastes",32,"humanoid","solo","engaged","paired_slots",["boots","legs","cloak"],["physical","poison"],["psionic","cold"],[],"A veiled nomad wrapped in star-woven silk that resists the wastes' gravity eddies. She carries salvaged arcane footwear and wands."],
    ["aw_void_imp","Quicksilver Rift-Fiend","Planar Skirmisher","shattered_astral_wastes",33,"demon","duo","engaged","caster_sp",["gloves","ring","bracers"],["holy","cold"],["lightning","psionic"],[],"A mercury-skinned fiend that steps out of cracks in the floating flagstones. Its laughter rattles glass vials in adventurers' packs."],
    ["aw_comet_drake","Comet-Tail Astral Drake","Sky-Shard Glider","shattered_astral_wastes",33,"dragon","duo","engaged","martial_weapon",["weapon","chest","boots"],["cold","acid"],["lightning","fire"],[],"A sleek indigo drake trailing sparks of blue stardust from its wingtips. It dives across the broken bridges at blinding speed."],
    ["aw_mind_flayer","Astral Thought-Siphon","Coven-Foe Aberration","shattered_astral_wastes",34,"aberration","duo","engaged","caster_int",["amulet","helm","ring","cloak"],["physical","fire"],["psionic"],["psionic"],"A tall, tentacle-faced horror draped in weighted silk robes. It locks eyes with casters to siphon spell points directly from their aura."],
    ["aw_star_cantor","Star-Choir Hierophant","Astral Priest","shattered_astral_wastes",34,"humanoid","duo","engaged","caster_wis",["amulet","legs","boots","cloak"],["physical","poison"],["holy","psionic"],[],"A serene cleric who wears twin silver rings and star-bleached silk leggings. Her hymns bend gravity around her allies."],
    ["aw_chrono_knight","Fractured Chrono-Knight","Timeless Revenant","shattered_astral_wastes",35,"undead","duo","engaged","martial_weapon",["weapon","shield","chest"],["holy","fire"],["physical","psionic"],["poison"],"An undead duelist whose blade strikes twice in a single blur. Tarnished gold plates hang over its hollow chest."],
    ["aw_aether_archon","Aether-Lattice Archon","Pure Mana Elemental","shattered_astral_wastes",35,"elemental","duo","engaged","caster_sp",["ring","amulet","gloves","bracers"],["physical"],["lightning","psionic","fire"],[],"A tall silhouette of woven blue lightning humming like a cathedral organ. Its fragments are prized by top-tier spellcasters."],
    ["aw_orrery_titan","Shattered Orrery Golem","Observatory Colossus","shattered_astral_wastes",36,"construct","party","engaged","martial_armor",["chest","helm","legs","boots"],["acid","lightning"],["physical","psionic"],["poison"],"A brass and quartz colossus carrying three orbiting glass planets around its shoulders. Its slam rattles every bone in the room."],
    ["aw_rift_temptress","Astral Mirror-Demon","Rift-Gate Fiend","shattered_astral_wastes",36,"demon","party","engaged","caster_int",["cloak","ring","amulet"],["holy","physical"],["psionic","fire"],[],"A multi-armed demon whose skin reflects the starry void like polished obsidian. She twists escape portals back onto herself."],
    ["aw_void_beholder","Shattered-Eye Tyrant","Apex Astral Aberration","shattered_astral_wastes",37,"aberration","party","sealed","caster_sp",["helm","amulet","ring","trinket"],["physical","holy"],["psionic","lightning"],["psionic"],"A floating sphere of veined violet bone ringed with nine focusing stalks. Its gaze seals the floating platform until it is slain."],
    ["aw_astral_dragon","Solyndris the Star-Shattered","Astral Rift Dragon","shattered_astral_wastes",38,"dragon","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring"],["cold","acid"],["lightning","psionic","fire"],[],"A crystalline dragon whose scales refract constellations across the broken plaza. Its gravity well pins intruders to the flagstones."],
    ["ba_shadow_panther","Umbral Spire-Stalker","Abyssal Hunter","blackspire_abyss",36,"beast","solo","engaged","paired_slots",["boots","legs","gloves"],["holy","fire"],["cold","poison"],[],"A six-legged black hound-cat that slips between obsidian pillars without a sound. Only its pale yellow eyes betray its crouch."],
    ["ba_crypt_sentinel","Blackspire Grave-Guard","Oath-Sworn Corpse","blackspire_abyss",36,"undead","solo","engaged","martial_armor",["chest","shield","helm"],["holy","fire"],["cold","physical"],["poison"],"A tall skeletal pikeman wearing lacquered black lamellar. Its rusted halberd still holds a razor edge."],
    ["ba_dread_imp","Cinder-Winged Malice","Spire Spy-Fiend","blackspire_abyss",37,"demon","solo","engaged","caster_sp",["ring","gloves","bracers"],["holy","cold"],["fire","poison"],[],"A lean horned fiend that perches on gargoyle ledges and hurls needle-thin bolts of black flame."],
    ["ba_basalt_automaton","Blackspire Iron-Jack","Chain-Driven Construct","blackspire_abyss",37,"construct","solo","engaged","martial_weapon",["weapon","belt","chest"],["lightning","acid"],["physical","fire"],["poison"],"An iron-ribbed torture-vault warden powered by clanking counterweights. Its twin cleavers swing in relentless rhythm."],
    ["ba_ash_wraith","Abyssal Soot-Elemental","Choking Dark Flame","blackspire_abyss",38,"elemental","solo","engaged","caster_int",["cloak","amulet","ring"],["holy","cold"],["fire","poison"],[],"A billowing shroud of greasy black smoke veined with crimson embers. Breathing near it burns the throat."],
    ["ba_blood_cultist","Blackspire Sanguine Adept","Dark Spire Warlock","blackspire_abyss",38,"humanoid","solo","engaged","caster_int",["legs","boots","cloak","ring"],["holy","physical"],["psionic","poison"],[],"A pale-skinned arcanist in crimson-hemmed silk who draws power from the spire's iron drains. His rings hum with dark mana."],
    ["ba_abyssal_leech","Spire-Well Mind-Worm","Chasm Aberration","blackspire_abyss",39,"aberration","duo","engaged","caster_wis",["amulet","trinket","helm"],["fire","holy"],["psionic","acid"],[],"A pale coiled horror clinging to the undersides of the abyssal chains. Its silent shriek shatters concentration."],
    ["ba_shadow_drake","Blackspire Dusk-Drake","Chasm Wing-Terror","blackspire_abyss",39,"dragon","duo","engaged","paired_slots",["boots","legs","gloves"],["holy","lightning"],["fire","cold"],[],"A soot-scaled drake that nests inside the spire's hollowed buttresses. Its breath smothers torchlight and blisters steel."],
    ["ba_death_knight","Blackspire Dread-Knight","Fallen Vanguard","blackspire_abyss",40,"undead","duo","engaged","martial_weapon",["weapon","chest","helm"],["holy","fire"],["cold","physical"],["poison"],"A silent undead champion in spiked obsidian plate who commands the lower bridge. Cold blue fire leaks from his gorget."],
    ["ba_chain_devil","Barbed Chain-Kyton","Spire Executioner","blackspire_abyss",40,"demon","duo","engaged","martial_weapon",["weapon","belt","bracers"],["holy","cold"],["fire","physical"],[],"A lean demon wrapped head to heel in living spiked chains that whip out to snag fleeing prey."],
    ["ba_dark_cantor","Abyssal Vespers-Priest","Shadow Choir Leader","blackspire_abyss",41,"humanoid","duo","engaged","caster_wis",["amulet","cloak","boots","legs"],["holy","physical"],["psionic","cold"],[],"A hooded cantor carrying a blackened silver thurible. His dirges sap courage while sustaining his spire-born allies."],
    ["ba_obsidian_golem","Spire-Core Obsidian Golem","Living Volcanic Slab","blackspire_abyss",41,"construct","duo","engaged","martial_armor",["chest","shield","legs","boots"],["acid","lightning"],["fire","physical","psionic"],["poison"],"A faceted monolith of volcanic glass animated by bound demon ash. Its edges shear cleanly through leather."],
    ["ba_hellfire_archon","Blackspire Cinder-Archon","Abyssal Flame Spirit","blackspire_abyss",42,"elemental","party","engaged","caster_sp",["ring","amulet","gloves"],["cold","holy"],["fire","lightning"],["fire"],"A roaring pillar of purple-black fire chained to the inner stair. Its heat warps iron railings within ten meters."],
    ["ba_void_harvester","Chasm Soul-Harvester","Abyssal Aberration","blackspire_abyss",42,"aberration","party","engaged","caster_int",["helm","cloak","ring","amulet"],["holy","fire"],["psionic","cold"],[],"A floating ribcage wrapped in violet silk tendrils that drink stray mana from every spell cast in the hall."],
    ["ba_pit_commander","Malgrath the Spire-Warden","Abyssal Demon Commander","blackspire_abyss",43,"demon","party","sealed","martial_weapon",["weapon","chest","ring","amulet"],["holy","cold"],["fire","physical"],[],"A towering winged pit-commander who slams the iron portcullis shut with a gesture, daring challengers to survive his wrath."],
    ["ba_abyssal_wyrm","Nyxaroth of the Blackspire","Shadow-Scale Wyrm","blackspire_abyss",44,"dragon","raid_guardian","sealed","balanced",["weapon","chest","helm","ring"],["holy","lightning"],["fire","cold","physical"],[],"A colossal midnight-scaled dragon coiled around the spire's heart. Its shadow-breath shrouds every exit in choking darkness."],
    ["st_thunder_roc","Storm-Crest Thunder Roc","Cloud-Spire Raptor","storm_titan_crown",42,"beast","solo","engaged","paired_slots",["boots","cloak","gloves"],["cold","poison"],["lightning","physical"],[],"A massive blue-feathered raptor whose wingbeats crack like distant thunder. Copper-edged talons grip the high granite spires."],
    ["st_gale_revenant","Tempest-Struck Revenant","Storm-Slain Giantkin","storm_titan_crown",42,"undead","solo","engaged","martial_weapon",["weapon","helm","belt"],["holy","fire"],["lightning","cold"],["poison"],"A towering corpse felled by titan lightning centuries ago, now animated by the same blue current. Sparks dance along its jaw."],
    ["st_spark_elemental","Fulmination Arc-Spirit","Living Chain-Lightning","storm_titan_crown",43,"elemental","solo","engaged","caster_sp",["ring","amulet","bracers"],["acid","physical"],["lightning"],["lightning"],"A jagged torso of blinding blue-white voltage that leaps between copper lightning rods on the crown's rim."],
    ["st_bronze_titan_guard","Titan-Forge Bronze Guard","Storm-Pillar Automaton","storm_titan_crown",43,"construct","solo","engaged","martial_armor",["chest","shield","legs"],["acid","fire"],["lightning","physical"],["poison"],"A three-meter bronze warrior inlaid with silver conductor strips. Every strike from its spear carries a numbing shock."],
    ["st_storm_caller","Crown-Peak Stormcaller","Tempest Arcanist","storm_titan_crown",44,"humanoid","solo","engaged","caster_int",["cloak","legs","boots","ring"],["acid","physical"],["lightning","cold"],[],"A wind-whipped scholar in storm-grey silk who channels sky-fire through twin copper staves. Her boots leave scorched arcs on wet stone."],
    ["st_tempest_fiend","Squall-Born Storm Fiend","Sky-Rift Demon","storm_titan_crown",44,"demon","solo","engaged","caster_sp",["gloves","ring","trinket"],["holy","cold"],["lightning","fire"],[],"A winged slate-blue demon that rides the thunderheads above the titan bridge, hurling jagged bolts of dark lightning."],
    ["st_cloud_drake","Tempest-Scale Sky Drake","Storm-Ridge Wyrmling","storm_titan_crown",45,"dragon","duo","engaged","paired_slots",["boots","legs","gloves"],["cold","acid"],["lightning"],["lightning"],"A silver-blue drake whose crest fins crackle with static. It dives out of low cloud banks onto armored columns."],
    ["st_aether_eye","Cyclone Mind-Vortex","Atmospheric Aberration","storm_titan_crown",45,"aberration","duo","engaged","caster_int",["helm","amulet","trinket"],["fire","physical"],["lightning","psionic"],[],"A spinning ring of pale translucent eyes suspended inside a miniature hurricane. Its hum scrambles spoken incantations."],
    ["st_titan_berserker","Storm-Oath Giantkin","Crown Vanguard","storm_titan_crown",46,"humanoid","duo","engaged","martial_weapon",["weapon","chest","belt"],["psionic","poison"],["lightning","physical"],[],"A four-meter storm-born warrior clad in riveted bronze scales. His greatsword hums with a resonant, hair-raising charge."],
    ["st_thunder_oracle","Tempest-Choir Oracle","Sky-Shrine Priestess","storm_titan_crown",46,"humanoid","duo","engaged","caster_wis",["amulet","cloak","legs","boots"],["poison","physical"],["lightning","holy"],[],"An elderly giantkin priestess wearing storm-silk vestments and an ivory torque. Her blessings turn away thunderbolts."],
    ["st_storm_lich","Crown-Spire Fulminant Lich","Undead Arch-Stormbinder","storm_titan_crown",47,"undead","duo","engaged","caster_int",["ring","amulet","cloak","gloves"],["holy","fire"],["lightning","cold"],["poison"],"A skeletal storm-mage floating inside a cage of crackling blue arcs. His phylactery hums like an overloaded dynamo."],
    ["st_fulgurite_colossus","Fulgurite Glass-Colossus","Lightning-Fused Golem","storm_titan_crown",47,"construct","duo","engaged","martial_armor",["chest","shield","helm","boots"],["acid","physical"],["lightning","fire"],["lightning","poison"],"A jagged giant fused from lightning-struck quartz sand. Sharp glass splinters burst from its fists on every impact."],
    ["st_maelstrom_lord","Eye-of-the-Gale Sovereign","Greater Storm Elemental","storm_titan_crown",48,"elemental","party","engaged","caster_sp",["ring","amulet","bracers","cloak"],["acid","cold"],["lightning","physical"],["lightning"],"A towering hurricane given arms and a blazing crown of blue lightning. Its winds slam loose boulders across the ridge."],
    ["st_sky_demon_baron","Vorthak the Thunder-Reaver","Storm-Rift Demon Lord","storm_titan_crown",48,"demon","party","engaged","martial_weapon",["weapon","belt","ring"],["holy","cold"],["lightning","fire"],[],"A massive horned demon wielding a forked lightning trident. He laughs through the thunder as he pins down entire parties."],
    ["st_titan_warden","Aurelion the Crown-Warden","Ancient Storm Construct","storm_titan_crown",49,"construct","party","sealed","martial_armor",["chest","helm","shield","legs"],["acid","fire"],["lightning","physical","psionic"],["lightning","poison"],"The gilded storm-titan sentinel that seals the summit ring behind a crackling barrier of solid thunder."],
    ["st_storm_dragon","Kaelthoryx the Sky-Breaker","Elder Storm Dragon","storm_titan_crown",50,"dragon","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring"],["cold","acid"],["lightning","physical"],["lightning"],"An immense sapphire-scaled dragon perched atop the fractured crown. Its storm-cage seals the plateau so escape is only possible in brief lulls."],
    ["hd_hellhound_alpha","Brimstone Pack-Alpha","Infernal Tracking Beast","hell_depths",52,"beast","solo","sealed","paired_slots",["boots","legs","bracers"],["cold","holy"],["fire"],["fire"],"A wolf-like fiend the size of a warhorse with magma dripping from its fangs. Its bark ignites dry tinder ten paces away."],
    ["hd_damned_centurion","Cinder-Oath Centurion","Damned Legion Dead","hell_depths",53,"undead","solo","sealed","martial_armor",["chest","helm","shield"],["holy","cold"],["fire","physical"],["poison"],"An iron-ribbed officer of a damned legion marching eternal patrol along the sulfur causeway."],
    ["hd_sulfur_archon","Sulfur-Vent Elemental","Deep Magma Spirit","hell_depths",55,"elemental","solo","sealed","caster_sp",["ring","amulet","gloves"],["cold"],["fire","poison"],["fire"],"A whistling plume of yellow brimstone and liquid rock that erupts from cracked floor vents."],
    ["hd_iron_maiden_golem","Torment-Cage Construct","Infernal Iron Golem","hell_depths",56,"construct","duo","sealed","martial_armor",["chest","legs","belt"],["acid","lightning"],["fire","physical"],["fire","poison"],"A spiked iron reliquary on heavy legs that marches forward with grinding gears to trap careless fighters."],
    ["hd_diabolist","Cinder-Silk Diabolist","Pact-Bound Arcanist","hell_depths",58,"humanoid","duo","sealed","caster_int",["cloak","legs","boots","ring"],["holy","cold"],["fire","psionic"],[],"A mortal arch-warlock who traded her shadow for eternal mastery over hellfire. Her left and right silk boots glow with runes."],
    ["hd_pain_weaver","Flesh-Loom Aberration","Infernal Mind-Eater","hell_depths",59,"aberration","duo","sealed","caster_int",["helm","amulet","trinket"],["holy","cold"],["fire","psionic"],[],"A hovering tangle of burnt nerves and staring eyes that feeds on panic and broken concentration."],
    ["hd_balor_lieutenant","Ash-Whip Pit Lieutenant","Infernal Captain","hell_depths",60,"demon","duo","sealed","martial_weapon",["weapon","gloves","ring"],["holy","cold"],["fire","lightning"],["fire"],"A towering crimson demon wielding a braided flame whip and a jagged black broadsword."],
    ["hd_hell_cantor","Brimstone Litany-Priest","Dark Confessor","hell_depths",61,"humanoid","duo","sealed","caster_wis",["amulet","cloak","boots","ring"],["holy","cold"],["fire","psionic"],[],"A scarred apostate priest who chants inverted hymns to fuel his demonic allies' spell-shields."],
    ["hd_magma_wyrm","Caldera Hell-Drake","Sulfur-Winged Dragon","hell_depths",62,"dragon","party","sealed","martial_weapon",["weapon","chest","boots"],["cold","holy"],["fire","physical"],["fire"],"A jagged obsidian dragon whose belly glows like a banked furnace. Its roar shakes stalactites from the cavern roof."],
    ["hd_dread_archlich","Ashen-Crown Archlich","Damned Necromancer","hell_depths",63,"undead","party","sealed","caster_int",["ring","amulet","cloak","legs"],["holy","cold"],["fire","psionic"],["poison"],"A skeletal sorcerer crowned in molten brass who raises walls of bone across the sulfur bridge."],
    ["hd_infernal_juggernaut","Hell-Forge Juggernaut","Siege Automaton","hell_depths",65,"construct","party","sealed","martial_armor",["chest","shield","helm","boots"],["acid","cold"],["fire","physical","lightning"],["fire","poison"],"A six-meter furnace on iron treads forged to crush angelic sieges. Its chest hatch blasts white-hot slag."],
    ["hd_archfiend_warden","Azramor of the Sulfur Gate","Infernal Gate Lord","hell_depths",66,"demon","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring"],["holy","cold"],["fire","physical","lightning"],["fire"],"A crowned archfiend whose burning sigil locks the sulfur gate behind challengers until blood settles the contest."],
    ["ss_crypt_stalker","Catacomb Pale-Stalker","Bone-Vault Beast","sunken_sanctum",64,"beast","solo","sealed","paired_slots",["boots","legs","gloves"],["fire","holy"],["cold","poison"],[],"A blind, hairless cavern panther with translucent skin and iron-hard claws that stalks the deep ossuary halls."],
    ["ss_sanctum_wight","Gilded Sanctum-Wight","High Crypt Guardian","sunken_sanctum",66,"undead","solo","sealed","martial_weapon",["weapon","helm","chest"],["holy","fire"],["cold","physical"],["poison"],"An ancient royal guard wrapped in gold-threaded grave linen over blackened mail."],
    ["ss_ectoplasm_tide","Sanctum Grave-Mist","Necrotic Elemental","sunken_sanctum",67,"elemental","solo","sealed","caster_sp",["ring","amulet","cloak"],["holy","fire"],["cold","poison"],["cold"],"A dense curtain of freezing green vapor that drifts through iron grates and drains vitality."],
    ["ss_marble_seraph","Weeping Marble Automaton","Sanctum Statue-Guard","sunken_sanctum",69,"construct","duo","sealed","caster_wis",["chest","shield","amulet"],["acid","lightning"],["holy","physical"],["poison"],"A winged cathedral statue animated by ancient wards, wielding a stone censer on a heavy chain."],
    ["ss_ossuary_mystic","Sanctum Silk-Cantor","Catacomb Archivist","sunken_sanctum",70,"humanoid","duo","sealed","caster_wis",["legs","boots","amulet","cloak"],["fire","physical"],["holy","psionic"],[],"A silver-haired keeper of the sunken vaults wearing pristine ceremonial silk that channels immense mana regeneration."],
    ["ss_deep_gazer","Catacomb Mind-Leech","Vault Aberration","sunken_sanctum",72,"aberration","duo","sealed","caster_int",["helm","ring","trinket"],["fire","holy"],["psionic","acid"],["psionic"],"A bloated, many-eyed horror suspended from the vaulted ceiling by pale sinew cords."],
    ["ss_bone_dragon","Sunken Ossuary Dracolich","Skeletal Vault Wyrm","sunken_sanctum",73,"dragon","duo","sealed","martial_armor",["chest","helm","boots","legs"],["holy","fire"],["cold","physical"],["cold","poison"],"A forty-foot dragon skeleton held together by cold blue necromantic lightning."],
    ["ss_shadow_fiend","Crypt-Gate Shadow Demon","Vault Stalker Fiend","sunken_sanctum",74,"demon","duo","sealed","caster_sp",["gloves","bracers","ring"],["holy","lightning"],["cold","psionic"],[],"A razor-clawed shadow fiend bound to the inner reliquary doors to punish tomb robbers."],
    ["ss_arch_necromancer","Vespera the Vault-Weaver","Sanctum Arch-Mage","sunken_sanctum",76,"humanoid","party","sealed","caster_int",["cloak","legs","boots","ring","amulet"],["holy","physical"],["cold","psionic"],[],"A grand arch-mage dressed in antique silver-embroidered silk who commands the outer catacombs."],
    ["ss_reliquary_titan","Sanctum Bronze-Colossus","Vault Lock-Keeper","sunken_sanctum",77,"construct","party","sealed","martial_armor",["chest","shield","legs","belt"],["acid","lightning"],["physical","holy"],["poison"],"A massive bronze reliquary guardian whose footsteps trigger the stone portcullis."],
    ["ss_wraith_king","Sovereign of the Sunken Choir","Elder Death-Lord","sunken_sanctum",78,"undead","party","sealed","caster_wis",["weapon","amulet","ring","cloak"],["holy","fire"],["cold","psionic","physical"],["cold","poison"],"A crowned wraith whose silent chord seals the choir stalls in freezing mist."],
    ["ss_catacomb_wyrm","Morgulath the Vault-Breaker","Ancient Abyssal Wyrm","sunken_sanctum",79,"dragon","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring"],["holy","lightning"],["cold","acid","physical"],[],"A blind pale dragon that has slumbered beneath the sanctum for a millennium, hoarding antique gear from fallen empires."],
    ["or_glass_stalker","Rift-Glass Fang-Hound","Obsidian Canyon Beast","obsidian_rift",80,"beast","solo","sealed","paired_slots",["boots","legs","gloves"],["cold","acid"],["fire","physical"],[],"A lean canyon predator whose spine ridges are fused from razor-sharp volcanic glass. It hunts along the smoking rim."],
    ["or_cinder_revenant","Rift-Burnt Oathbreaker","Volcanic Undead","obsidian_rift",84,"undead","solo","sealed","martial_weapon",["weapon","helm","chest"],["holy","cold"],["fire","poison"],["poison"],"A towering ash-wreathed warrior whose ribs glow like furnace bars. Its greatsword splits stone."],
    ["or_magma_weaver","Glass-Vein Magma Spirit","Rift Core Elemental","obsidian_rift",88,"elemental","solo","sealed","caster_sp",["ring","amulet","bracers"],["cold"],["fire","lightning"],["fire"],"A ribbon of incandescent lava braided with spinning obsidian needles that hums with raw spell energy."],
    ["or_basalt_sentinel","Rift-Gate Basalt Titan","Obsidian Construct","obsidian_rift",92,"construct","solo","sealed","martial_armor",["chest","shield","legs"],["acid","lightning"],["fire","physical"],["poison"],"A four-meter carved basalt sentinel whose joints vent plumes of scalding steam."],
    ["or_rift_pyromancer","Obsidian-Silk Arch-Pyromancer","Rift Covenant Mage","obsidian_rift",96,"humanoid","duo","sealed","caster_int",["cloak","legs","boots","ring"],["cold","psionic"],["fire"],[],"A master arcanist clad in heat-woven silk leggings and boots that drink ambient flame to replenish mana."],
    ["or_slag_fiend","Rift-Chasm Brimstone Fiend","Volcanic Demon","obsidian_rift",100,"demon","duo","sealed","caster_sp",["gloves","ring","amulet"],["holy","cold"],["fire","physical"],["fire"],"A hunched, four-armed demon with obsidian horns that hurls sheets of liquid glass across the shelf."],
    ["or_vitreous_eye","Obsidian Prism-Gazer","Glass-Born Aberration","obsidian_rift",104,"aberration","duo","sealed","caster_int",["helm","amulet","trinket"],["cold","holy"],["fire","psionic"],[],"A hovering faceted mirror of black glass that refracts mental torment into every mind in the canyon."],
    ["or_rift_wyvern","Cinder-Winged Rift Drake","Shelf Apex Wyvern","obsidian_rift",108,"dragon","duo","sealed","paired_slots",["boots","legs","cloak"],["cold","lightning"],["fire","physical"],["fire"],"A crimson-bellied drake that rides thermal drafts up the obsidian walls, stooping on climbers."],
    ["or_ember_hierophant","Rift-Flame Hierophant","Volcanic High Priest","obsidian_rift",112,"humanoid","duo","sealed","caster_wis",["amulet","cloak","boots","legs"],["cold","physical"],["fire","holy"],[],"An austere fire-priest wearing an antique wisdom circlet and flame-proof silk greaves."],
    ["or_ash_dreadlord","Obsidian-Crown Dreadlord","Rift Undead Warlord","obsidian_rift",116,"undead","duo","sealed","martial_weapon",["weapon","chest","shield"],["holy","cold"],["fire","physical"],["poison"],"An undead warlord encased in mirror-black plate that shrugs off mundane blades."],
    ["or_caldera_archon","Caldera Heart-Archon","Elder Magma Elemental","obsidian_rift",120,"elemental","party","sealed","caster_sp",["ring","amulet","gloves","bracers"],["cold"],["fire","physical","lightning"],["fire"],"A blazing titan of white-hot magma crowned with floating basalt shards."],
    ["or_furnace_colossus","Rift-Engine Forge Colossus","Ancient Siege Construct","obsidian_rift",124,"construct","party","sealed","martial_armor",["chest","helm","legs","boots"],["acid","lightning"],["fire","physical"],["fire","poison"],"A towering dwarven-built geothermal war-engine that went rogue when the rift split open."],
    ["or_mind_slag","Rift-Depth Thought-Melter","Volcanic Aberration","obsidian_rift",128,"aberration","party","sealed","caster_int",["helm","ring","amulet","cloak"],["cold","holy"],["fire","psionic"],["psionic"],"A pulsing dome of translucent slag filled with whispering silver filaments."],
    ["or_obsidian_reaver","Glass-Edge Rift Champion","Canyon War-Captain","obsidian_rift",132,"humanoid","party","sealed","martial_weapon",["weapon","belt","gloves","chest"],["cold","psionic"],["fire","physical"],[],"A legendary mercenary captain who forged his twin blades from the rift's sharpest veins."],
    ["or_pit_overseer","Kragzor the Rift-Jailer","Obsidian Pit Demon","obsidian_rift",136,"demon","party","sealed","martial_weapon",["weapon","ring","amulet","belt"],["holy","cold"],["fire","physical"],["fire"],"A colossal horned jailer whose volcanic chains seal the canyon narrows behind entering parties."],
    ["or_glass_behemoth","Shatter-Scale Rift Behemoth","Apex Volcanic Beast","obsidian_rift",140,"beast","party","sealed","martial_armor",["chest","legs","boots","shield"],["cold","acid"],["fire","physical"],[],"A six-meter armored lizard plated in interlocking slabs of reflective obsidian."],
    ["or_ash_archlich","Malcorin the Cinder-Lich","Rift Arch-Necromancer","obsidian_rift",143,"undead","party","sealed","caster_int",["ring","amulet","cloak","legs","boots"],["holy","cold"],["fire","psionic"],["poison"],"An ancient lich who replaced his marrow with molten glass to survive the rift's heat."],
    ["or_magma_seraph","Crucible Flame-Sovereign","Primordial Fire Spirit","obsidian_rift",146,"elemental","party","sealed","caster_wis",["amulet","ring","gloves","cloak"],["cold"],["fire","holy","lightning"],["fire"],"A six-winged spirit of pure volcanic radiance that tests every caster's sustain."],
    ["or_rift_sovereign","Ignis-Vael the Glass-Tyrant","Elder Obsidian Dragon","obsidian_rift",148,"dragon","raid_guardian","sealed","balanced",["weapon","chest","helm","ring"],["cold","lightning"],["fire","physical"],["fire"],"A monumental black-glass dragon whose wings blot out the canyon sky and lock the rift floor."],
    ["or_heart_warden","The Rift-Heart Monolith","Apex Obsidian Guardian","obsidian_rift",150,"construct","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring","boots"],["acid","cold"],["fire","physical","psionic"],["fire","poison"],"A sentient spire of living volcanic glass that guards the deepest treasury of the Obsidian Rift."],
    ["vc_phase_stalker","Void-Rift Phase Panther","Citadel Prowler","void_citadel",152,"beast","solo","sealed","paired_slots",["boots","legs","gloves"],["holy","fire"],["psionic","cold"],[],"A starless black predator whose outline ripples like heat off dark water."],
    ["vc_hollow_warden","Void-Hollowed Sentinel","Citadel Grave-Knight","void_citadel",158,"undead","solo","sealed","martial_armor",["chest","shield","helm"],["holy","fire"],["cold","psionic"],["poison"],"An empty suit of silvered plate held upright by violet void-smoke and ancient malice."],
    ["vc_rift_spark","Null-Aether Elemental","Unbound Void Energy","void_citadel",164,"elemental","solo","sealed","caster_sp",["ring","amulet","bracers"],["physical","holy"],["psionic","lightning"],[],"A crackling sphere of inverted starlight that drinks ambient warmth and feeds on raw mana."],
    ["vc_obsidian_automaton","Void-Bound Brass Sentinel","Citadel Clockwork Guard","void_citadel",170,"construct","solo","sealed","martial_armor",["chest","legs","belt"],["acid","lightning"],["psionic","physical"],["poison"],"A gleaming brass guardian whose gears turn backward in defiance of normal time."],
    ["vc_void_savant","Citadel Void-Silk Savant","Rift Arcanist","void_citadel",176,"humanoid","duo","sealed","caster_int",["cloak","legs","boots","ring"],["physical","holy"],["psionic","cold"],[],"A gaunt scholar wearing top-tier left and right void-silk leggings woven for endless spell chaining."],
    ["vc_whisper_fiend","Null-Tongue Rift Demon","Citadel Tormentor","void_citadel",182,"demon","duo","sealed","caster_sp",["gloves","ring","amulet"],["holy","fire"],["psionic","cold"],[],"A slender six-fingered demon whose whispers fray protective wards."],
    ["vc_star_eater","Citadel Mind-Devourer","Void Aberration","void_citadel",188,"aberration","duo","sealed","caster_int",["helm","amulet","trinket"],["physical","fire"],["psionic"],["psionic"],"A floating crown of violet tentacles framing a single bottomless eye."],
    ["vc_void_wyvern","Null-Scale Void Drake","Rampart Sky-Horror","void_citadel",194,"dragon","duo","sealed","paired_slots",["boots","legs","cloak"],["holy","fire"],["psionic","cold"],[],"A twilight-scaled drake whose wings tear silent holes in the citadel fog."],
    ["vc_eclipse_priest","Eclipse-Choir Prelate","Void-Torn Cleric","void_citadel",200,"humanoid","duo","sealed","caster_wis",["amulet","cloak","boots","legs"],["physical","fire"],["holy","psionic"],[],"A blindfolded prelate whose antique wisdom relics keep his sanity intact amid the void."],
    ["vc_dread_templar","Void-Sworn Dread Templar","Undead Citadel Captain","void_citadel",206,"undead","duo","sealed","martial_weapon",["weapon","chest","shield"],["holy","fire"],["cold","physical"],["poison"],"A silent skeletal champion wielding a void-edged greatsword that cleaves through stone."],
    ["vc_entropy_archon","Entropy-Core Archon","Greater Void Elemental","void_citadel",212,"elemental","party","sealed","caster_sp",["ring","amulet","gloves","bracers"],["holy","physical"],["psionic","lightning","cold"],[],"A towering figure of fractured violet crystal radiating waves of arcane resonance."],
    ["vc_null_colossus","Citadel Null-Engine","Arcane Siege Colossus","void_citadel",218,"construct","party","sealed","martial_armor",["chest","helm","legs","boots"],["acid","lightning"],["psionic","physical"],["poison"],"A massive silver-and-obsidian golem built to seal breaches in the citadel's outer wall."],
    ["vc_gaze_sovereign","The Many-Eyed Arch-Aberrant","Citadel Mind Tyrant","void_citadel",224,"aberration","party","sealed","caster_int",["helm","ring","amulet","cloak"],["physical","holy"],["psionic","lightning"],["psionic"],"A colossal floating brain-crown ringed with crystal lenses that lock every exit with psychic force."],
    ["vc_void_blademaster","Saelen the Rift-Cleaver","Citadel Duelist","void_citadel",230,"humanoid","party","sealed","martial_weapon",["weapon","belt","gloves","chest"],["holy","acid"],["psionic","physical"],[],"A renowned blademaster who stepped into the void to test his steel and never left."],
    ["vc_abyss_marquis","Xalvor the Void-Marquis","Citadel Demon Prince","void_citadel",236,"demon","party","sealed","caster_sp",["weapon","ring","amulet","cloak"],["holy","fire"],["psionic","cold","physical"],[],"A regal horned demon in star-stitched mail who commands the citadel's inner courtyard."],
    ["vc_rift_leviathan","Citadel Chasm-Hound","Apex Void Beast","void_citadel",242,"beast","party","sealed","martial_armor",["chest","legs","boots","gloves"],["holy","fire"],["psionic","cold"],[],"A massive quadruped horror whose hide absorbs stray bolts of elemental fire."],
    ["vc_void_archlich","Orvath the Hollow Archlich","Citadel Necromancer","void_citadel",248,"undead","party","sealed","caster_int",["ring","amulet","cloak","legs","boots"],["holy","fire"],["cold","psionic"],["cold","poison"],"A skeletal archmage floating above a ring of shattered phylacteries."],
    ["vc_eclipse_seraph","Null-Light Seraph","Twisted Void Construct","void_citadel",252,"construct","party","sealed","caster_wis",["amulet","shield","chest","ring"],["acid","fire"],["holy","psionic","physical"],["poison"],"A six-winged alabaster guardian fractured by void lightning, still defending the inner throne."],
    ["vc_void_dragon","Umbralyx the Rift-Devourer","Elder Void Dragon","void_citadel",256,"dragon","raid_guardian","sealed","balanced",["weapon","chest","helm","ring"],["holy","fire"],["psionic","cold","physical"],[],"A vast dragon whose scales show only empty night sky, locking the citadel spire in silence."],
    ["vc_citadel_monarch","The Void-Torn Sovereign","Apex Citadel Overlord","void_citadel",260,"demon","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring","boots"],["holy","lightning"],["psionic","cold","fire"],[],"The crowned overlord of the fractured keep, whose presence twists every doorway back to his throne."],
    ["fs_meteor_hound","Star-Iron Crag Hound","Celestial Crater Beast","fallen_stars",264,"beast","solo","sealed","paired_slots",["boots","legs","gloves"],["cold","acid"],["fire","lightning"],[],"A muscular hound whose coat gleams with veins of fallen meteoric iron."],
    ["fs_fallen_knight","Star-Sworn Revenant","Celestial Grave-Guard","fallen_stars",270,"undead","solo","sealed","martial_armor",["chest","shield","helm"],["holy","fire"],["cold","lightning"],["poison"],"An ancient star-watcher who rose in silver-inlaid plate after the heavens fell."],
    ["fs_solar_flare","Corona Flare-Elemental","Fallen Star Fragment","fallen_stars",276,"elemental","solo","sealed","caster_sp",["ring","amulet","bracers"],["cold"],["fire","holy","lightning"],["fire"],"A blinding ribbon of golden starfire that sears the air and fuels relentless spellcasting."],
    ["fs_celestial_warden","Astrolabe Star-Golem","Throne-Road Construct","fallen_stars",282,"construct","solo","sealed","martial_armor",["chest","legs","belt"],["acid","cold"],["lightning","holy","physical"],["poison"],"A gleaming platinum sentinel whose chest holds a spinning miniature sun."],
    ["fs_star_weaver","Celestial-Silk Starweaver","Throne Arcanist","fallen_stars",288,"humanoid","duo","sealed","caster_int",["cloak","legs","boots","ring"],["physical","acid"],["lightning","psionic"],[],"An immortal scholar draped in star-spun silk leggings and matched boots of immense arcane focus."],
    ["fs_eclipse_fiend","Corona-Burnt Demon","Fallen-Sky Fiend","fallen_stars",294,"demon","duo","sealed","caster_sp",["gloves","ring","amulet"],["holy","cold"],["fire","lightning"],[],"A scorched golden-horned demon that feeds on the radiation of shattered stars."],
    ["fs_nebula_horror","Nebula-Veil Aberration","Cosmic Mind-Drifter","fallen_stars",300,"aberration","duo","sealed","caster_int",["helm","amulet","trinket"],["physical","fire"],["psionic","lightning"],["psionic"],"A shimmering cloud of violet dust threaded with luminous nerves that clouds reason."],
    ["fs_comet_dragon","Comet-Crest Sky Wyrm","Crater Dragon","fallen_stars",306,"dragon","duo","sealed","paired_slots",["boots","legs","cloak"],["cold","acid"],["fire","lightning"],[],"A silver-white dragon that streaks across the star-field like a falling lance."],
    ["fs_astral_cantor","Throne-Choir Arch-Cantor","Celestial High Priest","fallen_stars",312,"humanoid","duo","sealed","caster_wis",["amulet","cloak","boots","legs"],["physical","poison"],["holy","lightning"],[],"A radiant high priest wearing antique wisdom relics forged before Valenholm stood."],
    ["fs_star_reaver","Meteor-Blade Deathlord","Fallen Star Champion","fallen_stars",318,"undead","duo","sealed","martial_weapon",["weapon","chest","shield"],["holy","fire"],["cold","physical"],["poison"],"An undead champion carrying a greatsword hammered from a single blue meteorite."],
    ["fs_pulsar_archon","Pulsar-Core Archon","Elder Star Elemental","fallen_stars",324,"elemental","party","sealed","caster_sp",["ring","amulet","gloves","bracers"],["cold","acid"],["lightning","fire","holy"],["lightning"],"A rhythmic sphere of white-blue plasma that discharges blinding shockwaves every few breaths."],
    ["fs_orrery_colossus","Grand Celestial Colossus","Throne-Gate Construct","fallen_stars",330,"construct","party","sealed","martial_armor",["chest","helm","legs","boots"],["acid","cold"],["physical","lightning","holy"],["poison"],"A ten-meter gilded automaton bearing seven orbiting rings of star-iron."],
    ["fs_cosmic_gazer","Star-Void Leviathan Eye","Apex Cosmic Aberration","fallen_stars",336,"aberration","party","sealed","caster_int",["helm","ring","amulet","cloak"],["physical","holy"],["psionic","lightning"],["psionic"],"An ancient watcher that fell with the stars, locking the crater rim with crushing gravity."],
    ["fs_star_general","Vaelor the Star-Breaker","Celestial War-General","fallen_stars",342,"humanoid","party","sealed","martial_weapon",["weapon","belt","gloves","chest"],["poison","psionic"],["lightning","holy","physical"],[],"A towering silver-armored general whose spear splits armor like dry parchment."],
    ["fs_supernova_fiend","Solarius the Scorched Fiend","Fallen-Star Archdemon","fallen_stars",348,"demon","party","sealed","caster_sp",["weapon","ring","amulet","cloak"],["holy","cold"],["fire","lightning","physical"],["fire"],"A blazing six-winged demon chained to a shattered sun-throne."],
    ["fs_celestial_behemoth","Crater-King Star Behemoth","Apex Celestial Beast","fallen_stars",354,"beast","party","sealed","martial_armor",["chest","legs","boots","gloves"],["cold","acid"],["fire","lightning","physical"],[],"A colossal lion-bodied titan plated in glowing star-metal scales."],
    ["fs_star_archlich","Astromancer-Lich Voryn","Undead Star-Sage","fallen_stars",360,"undead","party","sealed","caster_int",["ring","amulet","cloak","legs","boots"],["holy","fire"],["cold","psionic","lightning"],["poison"],"An immortal lich who bound his soul to seven fallen constellations."],
    ["fs_radiant_warden","The Seventh Star-Warden","Ancient Throne Construct","fallen_stars",366,"construct","party","sealed","caster_wis",["amulet","shield","chest","ring"],["acid","cold"],["holy","lightning","physical"],["poison"],"The last unbroken sentinel of the fallen heaven, radiating tireless healing light."],
    ["fs_celestial_dragon","Aurelyx the Fallen-Star Wyrm","Elder Celestial Dragon","fallen_stars",374,"dragon","raid_guardian","sealed","balanced",["weapon","chest","helm","ring"],["cold","acid"],["fire","lightning","holy"],[],"A vast dragon of molten gold and starlight whose presence seals the crater amphitheater."],
    ["fs_star_monarch","The Sovereign of Fallen Stars","Apex Throne Guardian","fallen_stars",380,"elemental","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring","boots"],["cold","acid"],["fire","lightning","holy","psionic"],["lightning"],"A living constellation seated upon the cracked throne, testing the strongest post-cap parties."],
    ["pm_trench_stalker","Abyssal Maw-Stalker","World-Trench Beast","primordial_maw",384,"beast","solo","sealed","paired_slots",["boots","legs","gloves"],["fire","holy"],["cold","acid","physical"],[],"A pale, armored trench-predator that climbs the basalt lip of the world-engine."],
    ["pm_elder_revenant","First-Age Oath-Revenant","Primordial Undead","primordial_maw",392,"undead","solo","sealed","martial_armor",["chest","shield","helm"],["holy","fire"],["cold","physical"],["poison"],"A giant warrior from before recorded history, clad in pitted titan-steel."],
    ["pm_world_flame","Trench-Core Primordial Flame","World-Engine Elemental","primordial_maw",400,"elemental","solo","sealed","caster_sp",["ring","amulet","bracers"],["cold"],["fire","lightning","physical"],["fire"],"A roaring pillar of creation-fire vented straight from the mantle beneath Valenholm."],
    ["pm_engine_warden","World-Engine Iron Warden","Primordial Construct","primordial_maw",408,"construct","solo","sealed","martial_armor",["chest","legs","belt"],["acid","lightning"],["fire","physical","cold"],["poison"],"A piston-driven colossus forged by the world's first builders to maintain the deep gears."],
    ["pm_maw_archmage","Primordial-Silk Arch-Weaver","Trench Arcanist","primordial_maw",416,"humanoid","duo","sealed","caster_int",["cloak","legs","boots","ring"],["physical","holy"],["fire","psionic","lightning"],[],"An ancient mortal who attained near-immortality studying the world-engine, clad in flawless BiS silk."],
    ["pm_trench_fiend","Maw-Born Primordial Demon","Deep-Mantle Fiend","primordial_maw",424,"demon","duo","sealed","caster_sp",["gloves","ring","amulet"],["holy","cold"],["fire","acid","physical"],["fire"],"A massive horned fiend swimming through rivers of molten iron at the trench floor."],
    ["pm_deep_horror","Primordial Mind-Kraken","World-Trench Aberration","primordial_maw",432,"aberration","duo","sealed","caster_int",["helm","amulet","trinket"],["fire","holy"],["psionic","acid","cold"],["psionic"],"A sprawling tentacled intelligence older than the continents, humming with unbearable pressure."],
    ["pm_trench_dragon","Mantle-Scale Elder Drake","Deep-Trench Dragon","primordial_maw",440,"dragon","duo","sealed","paired_slots",["boots","legs","cloak"],["cold","lightning"],["fire","acid","physical"],["fire"],"A jagged basalt-scaled dragon whose wings beat with the force of an underground quake."],
    ["pm_first_hierophant","First-Age High Hierophant","Primordial Oracle","primordial_maw",448,"humanoid","duo","sealed","caster_wis",["amulet","cloak","boots","legs"],["physical","poison"],["holy","psionic","fire"],[],"A serene elder bearing the oldest wisdom relics in Valenholm, radiating boundless mana clarity."],
    ["pm_trench_deathlord","Maw-Crowned Deathlord","Primordial Grave-Lord","primordial_maw",456,"undead","duo","sealed","martial_weapon",["weapon","chest","shield"],["holy","fire"],["cold","physical","psionic"],["poison"],"An undead titan wielding a rune-etched greatsword that drinks the heat from the air."],
    ["pm_creation_archon","Primordial Storm-Core","Apex Creation Elemental","primordial_maw",464,"elemental","party","sealed","caster_sp",["ring","amulet","gloves","bracers"],["acid","cold"],["lightning","fire","physical"],["lightning"],"A blinding fusion of magma and lightning that powers the deepest valves of the maw."],
    ["pm_world_colossus","The World-Engine Colossus","Apex Trench Construct","primordial_maw",472,"construct","party","sealed","martial_armor",["chest","helm","legs","boots"],["acid","lightning"],["physical","fire","cold"],["poison"],"A twelve-meter adamantite automaton whose footsteps crack the bedrock of the abyss."],
    ["pm_elder_gazer","The First-Dreaming Eye","Primordial Aberration","primordial_maw",480,"aberration","party","sealed","caster_int",["helm","ring","amulet","cloak"],["physical","holy"],["psionic","acid","cold"],["psionic"],"A vast, ancient eye suspended over the trench core whose gaze seals the cavern in solid silence."],
    ["pm_titan_warlord","Khorvath the World-Forger","Primordial Warlord","primordial_maw",488,"humanoid","party","sealed","martial_weapon",["weapon","belt","gloves","chest"],["cold","psionic"],["fire","physical","lightning"],[],"A towering giantkin smith-lord wielding a hammer that shaped the roots of the mountains."],
    ["pm_abyssal_emperor","Malgorath the Mantle-Fiend","Primordial Archdemon","primordial_maw",496,"demon","party","sealed","caster_sp",["weapon","ring","amulet","cloak"],["holy","cold"],["fire","physical","lightning"],["fire"],"An ancient archdemon chained inside the world-engine whose roar seals every tunnel."],
    ["pm_world_behemoth","Trench-Spine Leviathan","L500+ Primordial Beast","primordial_maw",502,"beast","party","sealed","martial_armor",["chest","legs","boots","gloves"],["lightning","holy"],["fire","acid","cold","physical"],[],"A colossal plated leviathan that circles the magma core, crushing lesser titans in its jaws."],
    ["pm_first_archlich","Xeltharion the Undying","L500+ First-Age Archlich","primordial_maw",508,"undead","party","sealed","caster_int",["ring","amulet","cloak","legs","boots"],["holy","fire"],["cold","psionic","lightning"],["cold","poison"],"The oldest necromancer to walk beneath Valenholm, wearing peerless antique caster regalia."],
    ["pm_primordial_seraph","The World-Root Sentinel","L500+ Primordial Construct","primordial_maw",512,"construct","raid_guardian","sealed","caster_wis",["amulet","shield","chest","ring"],["acid","cold"],["holy","fire","lightning","physical"],["poison"],"An immense obsidian-and-gold guardian standing before the final seal of the Primordial Maw."],
    ["pm_elder_wyrm","Vorygax the World-Root Dragon","L500+ Primordial Wyrm","primordial_maw",516,"dragon","raid_guardian","sealed","balanced",["weapon","chest","helm","ring","amulet"],["cold","holy"],["fire","lightning","physical"],["fire"],"A mountain-sized dragon whose scales are forged from Valenholm's own bedrock."],
    ["pm_maw_sovereign","The Heart of the Primordial Maw","L520 Apex World-Engine Titan","primordial_maw",520,"aberration","raid_guardian","sealed","balanced",["weapon","chest","amulet","ring","legs","boots"],["holy","cold"],["fire","lightning","psionic","physical"],["psionic"],"The waking core of the world-trench itself, sealing the chamber completely for post-10B XP parties seeking the finest antique relics in existence."],
)

def _build_mob_registry() -> Dict[str, Dict[str, Any]]:
    registry: Dict[str, Dict[str, Any]] = {}
    for spec in _RAW_MOB_SPECS:
        (
            key,
            name,
            title,
            zone_id,
            level,
            mob_type,
            encounter_role,
            room_lock,
            loot_focus,
            preferred_slots,
            vulnerabilities,
            resistances,
            immunities,
            desc,
        ) = spec
        stats = _compute_stats(level, encounter_role)
        zone_meta = ZONE_METADATA[zone_id]
        registry[key] = {
            "key": key,
            "name": name,
            "title": title,
            "zone_id": zone_id,
            "zone_name": zone_meta["name"],
            "band": zone_meta["band"],
            "level": int(level),
            "mob_type": mob_type,
            "encounter_role": encounter_role,
            "room_lock": room_lock,
            "loot_focus": loot_focus,
            "preferred_slots": list(preferred_slots),
            "vulnerabilities": list(vulnerabilities),
            "resistances": list(resistances),
            "immunities": list(immunities),
            "xp": stats["xp"],
            "hp": stats["hp"],
            "damage_min": stats["damage_min"],
            "damage_max": stats["damage_max"],
            "armor": stats["armor"],
            "recommended_party_size": stats["recommended_party_size"],
            "is_equipment_mob": room_lock != "none",
            "desc": desc,
            "drops": [],
        }
    return registry


EXPANDED_MONSTERS: Dict[str, Dict[str, Any]] = _build_mob_registry()

_ITEM_TO_EXPANDED_MOBS: Dict[str, List[str]] = {}
_NAME_TO_ITEM_KEY: Dict[str, str] = {}
_CATALOG_CACHE: Dict[str, Dict[str, Any]] = {}


def _item_level_target(item: Dict[str, Any]) -> int:
    """Map an item's daran_tier (1..1000) or level_req smoothly onto L10..L520."""
    tier = int(item.get("daran_tier") or 0)
    if tier > 0:
        # Non-linear curve: tier 1..150 -> L10..L45, 151..450 -> L46..L150, 451..1000 -> L151..L520
        if tier <= 150:
            return max(10, int(10 + (tier / 150.0) * 35))
        if tier <= 450:
            return int(45 + ((tier - 150) / 300.0) * 105)
        return min(520, int(150 + ((tier - 450) / 550.0) * 370))
    lvl_req = int(item.get("level_req") or 15)
    if lvl_req <= 50:
        return max(10, lvl_req)
    return min(520, int(50 + (lvl_req - 50) * 5))


def _item_affinity(item: Dict[str, Any]) -> str:
    stats = item.get("stats") or {}
    slot = (item.get("slot") or "").lower()
    name = (item.get("name") or "").lower()
    int_v = int(stats.get("int", 0) or 0)
    wis_v = int(stats.get("wis", 0) or 0)
    sp_v = int(stats.get("sp_regen", 0) or 0) + int(stats.get("sp", 0) or 0)
    is_paired = slot in ("boots", "legs", "gloves", "ring", "bracers") or any(
        w in name for w in ("left ", "right ", "silk ", "boot", "legging")
    )
    if sp_v > 0:
        return "caster_sp"
    if int_v > 0 and int_v >= wis_v:
        return "caster_int"
    if wis_v > 0:
        return "caster_wis"
    if is_paired:
        return "paired_slots"
    if slot == "weapon":
        return "martial_weapon"
    return "martial_armor"


def _drop_chance_for_mob(mob: Dict[str, Any], affinity_match: bool) -> float:
    role = mob["encounter_role"]
    base = {
        "solo": 0.14,
        "duo": 0.20,
        "party": 0.28,
        "raid_guardian": 0.42,
    }.get(role, 0.16)
    if affinity_match:
        base += 0.08
    return round(min(0.65, base), 3)


def _wire_equipment_drops() -> None:
    """Map 100% of the static audited IoM/Dharan equipment catalog across the 224 mobs."""
    global _CATALOG_CACHE
    _ITEM_TO_EXPANDED_MOBS.clear()
    _NAME_TO_ITEM_KEY.clear()
    for mob in EXPANDED_MONSTERS.values():
        mob["drops"] = []

    catalog = get_all_audited_equipment(include_live_db=False)
    # Guarantee every DARAN_EQUIPMENT entry is present in the catalog
    for dkey, dval in DARAN_EQUIPMENT.items():
        if dkey not in catalog:
            catalog[dkey] = {
                "item_key": dkey,
                "name": dval.get("name", dkey),
                "source": "daran_equipment",
                "slot": dval.get("slot", "trinket"),
                "level_req": max(1, int(dval.get("level_tier", 10)) // 12),
                "daran_tier": int(dval.get("level_tier", 10)),
                "stats": dict(dval.get("stats") or {}),
                "hint": dval.get("source_mob_hint", ""),
            }
    _CATALOG_CACHE = catalog

    mobs_list = list(EXPANDED_MONSTERS.values())
    # Track per-mob drop counts so distribution stays balanced across all 224 mobs
    drop_counts: Dict[str, int] = {m["key"]: 0 for m in mobs_list}

    for item_key in sorted(catalog.keys()):
        item = catalog[item_key]
        target_lvl = _item_level_target(item)
        slot = (item.get("slot") or "trinket").lower()
        affinity = _item_affinity(item)
        hint = (item.get("hint") or item.get("source_mob_hint") or "").lower()

        best_key = None
        best_score = -1e9
        for mob in mobs_list:
            lvl_diff = abs(mob["level"] - target_lvl)
            score = -lvl_diff * 1.4
            if slot in mob["preferred_slots"]:
                score += 26.0
            if mob["loot_focus"] == affinity or mob["loot_focus"] == "balanced":
                score += 18.0
            elif affinity in ("caster_int", "caster_wis", "caster_sp") and mob["loot_focus"] in (
                "caster_int",
                "caster_wis",
                "caster_sp",
            ):
                score += 8.0
            if hint and (mob["mob_type"] in hint or any(w in hint for w in mob["key"].split("_"))):
                score += 14.0
            # Gentle load-balancing penalty so every mob gets a healthy thematic table
            score -= drop_counts[mob["key"]] * 2.2
            if score > best_score:
                best_score = score
                best_key = mob["key"]

        assert best_key is not None
        chosen = EXPANDED_MONSTERS[best_key]
        aff_match = chosen["loot_focus"] in (affinity, "balanced")
        entry = {
            "item_key": item_key,
            "name": item["name"],
            "source": item.get("source", "daran_equipment"),
            "slot": slot,
            "level_req": int(item.get("level_req") or 1),
            "stats": dict(item.get("stats") or {}),
            "affinity": affinity,
            "drop_chance": _drop_chance_for_mob(chosen, aff_match),
        }
        chosen["drops"].append(entry)
        drop_counts[best_key] += 1
        _ITEM_TO_EXPANDED_MOBS.setdefault(item_key, []).append(best_key)
        _NAME_TO_ITEM_KEY[item["name"].lower()] = item_key
        _NAME_TO_ITEM_KEY[_slug(item["name"])] = item_key

    # Ensure every mob has at least 4 drops (borrow close-level thematic items if any mob is light)
    for mob in mobs_list:
        if len(mob["drops"]) >= 4:
            continue
        needed = 4 - len(mob["drops"])
        existing = {d["item_key"] for d in mob["drops"]}
        candidates = sorted(
            catalog.values(),
            key=lambda it: (
                0 if (it.get("slot") or "").lower() in mob["preferred_slots"] else 1,
                abs(_item_level_target(it) - mob["level"]),
            ),
        )
        for it in candidates:
            ik = it["item_key"]
            if ik in existing:
                continue
            aff = _item_affinity(it)
            mob["drops"].append(
                {
                    "item_key": ik,
                    "name": it["name"],
                    "source": it.get("source", "daran_equipment"),
                    "slot": (it.get("slot") or "trinket").lower(),
                    "level_req": int(it.get("level_req") or 1),
                    "stats": dict(it.get("stats") or {}),
                    "affinity": aff,
                    "drop_chance": _drop_chance_for_mob(mob, mob["loot_focus"] in (aff, "balanced")),
                }
            )
            _ITEM_TO_EXPANDED_MOBS.setdefault(ik, []).append(mob["key"])
            existing.add(ik)
            needed -= 1
            if needed <= 0:
                break


_wire_equipment_drops()


# ---------------------------------------------------------------------------
# Public Query, Audit, Loot-Roll, and Evennia Spawning Helpers
# ---------------------------------------------------------------------------

def get_expanded_mob(mob_key: str) -> Optional[Dict[str, Any]]:
    """Return a single expanded mob definition by key."""
    return EXPANDED_MONSTERS.get(mob_key)


def get_mobs_by_zone(zone_id: str) -> List[Dict[str, Any]]:
    """Return all expanded mobs assigned to a zone, sorted by level."""
    return sorted(
        (m for m in EXPANDED_MONSTERS.values() if m["zone_id"] == zone_id),
        key=lambda m: (m["level"], m["key"]),
    )


def get_mobs_by_level_range(min_level: int, max_level: int) -> List[Dict[str, Any]]:
    """Return all expanded mobs within an inclusive level range."""
    return sorted(
        (m for m in EXPANDED_MONSTERS.values() if min_level <= m["level"] <= max_level),
        key=lambda m: (m["level"], m["key"]),
    )


def get_mobs_by_type(mob_type: str) -> List[Dict[str, Any]]:
    """Return all expanded mobs matching a mob_type tag."""
    mt = (mob_type or "").lower().strip()
    return sorted(
        (m for m in EXPANDED_MONSTERS.values() if m["mob_type"] == mt),
        key=lambda m: (m["level"], m["key"]),
    )


def get_mobs_by_room_lock(room_lock: str) -> List[Dict[str, Any]]:
    """Return all expanded mobs with a given room_lock policy."""
    rl = (room_lock or "").lower().strip()
    return sorted(
        (m for m in EXPANDED_MONSTERS.values() if m["room_lock"] == rl),
        key=lambda m: (m["level"], m["key"]),
    )


def get_drops_for_expanded_mob(mob_key: str) -> List[Dict[str, Any]]:
    """Return the equipment drop pool for an expanded mob."""
    mob = EXPANDED_MONSTERS.get(mob_key)
    return list(mob["drops"]) if mob else []


def get_mobs_for_item(item_key_or_name: str) -> List[Dict[str, Any]]:
    """Return all expanded mobs that can drop a given equipment key or name."""
    if not item_key_or_name:
        return []
    key = item_key_or_name
    if key not in _ITEM_TO_EXPANDED_MOBS:
        low = key.lower().strip()
        key = _NAME_TO_ITEM_KEY.get(low) or _NAME_TO_ITEM_KEY.get(_slug(low)) or ""
    mob_keys = _ITEM_TO_EXPANDED_MOBS.get(key, [])
    return [EXPANDED_MONSTERS[mk] for mk in mob_keys if mk in EXPANDED_MONSTERS]


def get_mobs_for_slot(
    slot: str,
    min_level: int = 1,
    max_level: int = 600,
    caster_only: bool = False,
) -> List[Dict[str, Any]]:
    """Find farmable mobs that drop a specific equipment slot in a level band."""
    sl = (slot or "").lower().strip()
    results: List[Dict[str, Any]] = []
    for mob in EXPANDED_MONSTERS.values():
        if not (min_level <= mob["level"] <= max_level):
            continue
        if caster_only and mob["loot_focus"] not in ("caster_int", "caster_wis", "caster_sp", "paired_slots", "balanced"):
            continue
        if any(d["slot"] == sl for d in mob["drops"]):
            results.append(mob)
    return sorted(results, key=lambda m: (m["level"], m["key"]))


def audit_expansion_drops() -> Dict[str, Any]:
    """Verify zero orphan/broken equipment drop keys and full Daran coverage."""
    broken: List[Tuple[str, str]] = []
    mapped_keys = set()
    for mob in EXPANDED_MONSTERS.values():
        for drop in mob["drops"]:
            ik = drop["item_key"]
            if ik not in _CATALOG_CACHE:
                broken.append((mob["key"], ik))
            else:
                mapped_keys.add(ik)
    unmapped_daran = sorted(k for k in DARAN_EQUIPMENT if k not in mapped_keys)
    unmapped_all = sorted(k for k in _CATALOG_CACHE if k not in mapped_keys)
    return {
        "total_mobs": len(EXPANDED_MONSTERS),
        "total_catalog_items": len(_CATALOG_CACHE),
        "mapped_unique_items": len(mapped_keys),
        "broken_drops": broken,
        "unmapped_daran_count": len(unmapped_daran),
        "unmapped_all_count": len(unmapped_all),
    }


def get_expansion_summary() -> Dict[str, Any]:
    """Return structured counts by zone, level band, mob_type, room_lock, and role."""
    by_zone: Dict[str, int] = {}
    by_type: Dict[str, int] = {}
    by_lock: Dict[str, int] = {}
    by_role: Dict[str, int] = {}
    by_band: Dict[str, int] = {}
    for m in EXPANDED_MONSTERS.values():
        by_zone[m["zone_id"]] = by_zone.get(m["zone_id"], 0) + 1
        by_type[m["mob_type"]] = by_type.get(m["mob_type"], 0) + 1
        by_lock[m["room_lock"]] = by_lock.get(m["room_lock"], 0) + 1
        by_role[m["encounter_role"]] = by_role.get(m["encounter_role"], 0) + 1
        by_band[m["band"]] = by_band.get(m["band"], 0) + 1
    levels = [m["level"] for m in EXPANDED_MONSTERS.values()]
    xps = [m["xp"] for m in EXPANDED_MONSTERS.values()]
    audit = audit_expansion_drops()
    return {
        "total_mobs": len(EXPANDED_MONSTERS),
        "min_level": min(levels),
        "max_level": max(levels),
        "min_xp": min(xps),
        "max_xp": max(xps),
        "by_zone": by_zone,
        "by_band": by_band,
        "by_type": by_type,
        "by_room_lock": by_lock,
        "by_role": by_role,
        "equipment_audit": audit,
    }


def roll_expanded_mob_drops(
    mob_key: str,
    rng: Optional[random.Random] = None,
    guaranteed_rolls: int = 1,
    spawn_in: Any = None,
) -> List[Dict[str, Any]]:
    """Roll thematic equipment drops for a defeated expanded mob.

    When spawn_in is an Evennia room or corpse, creates real
    typeclasses.items.GameItem objects inside it.
    """
    mob = EXPANDED_MONSTERS.get(mob_key)
    if not mob or not mob["drops"]:
        return []
    r = rng or random
    pool = mob["drops"]
    weights = [max(0.01, float(d["drop_chance"])) for d in pool]
    chosen: List[Dict[str, Any]] = []
    seen = set()

    for _ in range(max(1, int(guaranteed_rolls))):
        pick = r.choices(pool, weights=weights, k=1)[0]
        if pick["item_key"] not in seen:
            chosen.append(pick)
            seen.add(pick["item_key"])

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
                f"{drop['name']} claimed from {mob['name']} "
                f"(L{mob['level']}, {mob['zone_name']})."
            )

    return chosen


def spawn_expanded_mob(mob_key: str, location: Any = None) -> Any:
    """Spawn a live Evennia typeclasses.monsters.Monster from EXPANDED_MONSTERS."""
    mob_spec = EXPANDED_MONSTERS.get(mob_key)
    if not mob_spec:
        raise KeyError(f"Unknown expanded mob: {mob_key!r}")

    from evennia.utils.create import create_object

    mob = create_object(
        "typeclasses.monsters.Monster",
        key=mob_spec["name"],
        location=location,
    )
    mob.db.expanded_mob_key = mob_spec["key"]
    mob.db.title = mob_spec["title"]
    mob.db.zone_id = mob_spec["zone_id"]
    mob.db.mob_type = mob_spec["mob_type"]
    mob.db.encounter_role = mob_spec["encounter_role"]
    mob.db.room_lock = mob_spec["room_lock"]
    mob.db.is_equipment_mob = mob_spec["is_equipment_mob"]
    mob.db.is_boss = mob_spec["encounter_role"] == "raid_guardian"
    mob.db.fixed_custom_stats = True
    mob.db.level = mob_spec["level"]
    mob.db.xp_reward = mob_spec["xp"]
    mob.db.hp = mob_spec["hp"]
    mob.db.max_hp = mob_spec["hp"]
    mob.db.damage_min = mob_spec["damage_min"]
    mob.db.damage_max = mob_spec["damage_max"]
    mob.db.armor = mob_spec["armor"]
    mob.db.vulnerabilities = list(mob_spec["vulnerabilities"])
    mob.db.resistances = list(mob_spec["resistances"])
    mob.db.immunities = list(mob_spec["immunities"])
    mob.db.recommended_party_size = mob_spec["recommended_party_size"]
    mob.db.sentient = mob_spec["mob_type"] in ("humanoid", "demon", "dragon", "undead")
    mob.db.desc = mob_spec["desc"]
    return mob


def spawn_zone_pack(
    zone_id: str,
    locations: List[Any],
    count_per_room: int = 1,
    rng: Optional[random.Random] = None,
) -> List[Any]:
    """Populate a list of rooms with thematic expanded mobs from zone_id."""
    zone_mobs = get_mobs_by_zone(zone_id)
    if not zone_mobs or not locations:
        return []
    r = rng or random
    spawned: List[Any] = []
    for loc in locations:
        for _ in range(max(1, int(count_per_room))):
            pick = r.choice(zone_mobs)
            spawned.append(spawn_expanded_mob(pick["key"], location=loc))
    return spawned
