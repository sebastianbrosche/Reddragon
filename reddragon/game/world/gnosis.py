"""
Gnosis the Newbie Guide and the 12 classic Wildchild newbie areas for HOLM.

Path from warp (Adventurer Guild Entrance):
  se -> Newbie Guild Entrance -> e -> Gnosis's Shrine (where Gnosis stands)

All 12 newbie areas come from the offline Wildchild map archives in
/workspace/reddragon/reference/ (Portal to Newbie Guild zones):
  1. Jensid Land (Yensidland)
  2. Newbie Garden
  3. Newbie Valley
  4. Newbie Forest
  5. Newbie Ocean
  6. Strawberry Fields
  7. Kobold Village
  8. Cat World
  9. Circus
  10. Troll Cave
  11. Spider Cave
  12. Termite Forest

Every newbie mob is Level 1 to 3, worth 50 to 200 XP, uses a valid anatomy
archetype from world.anatomy, follows realistic loot (is_sentient_monster=False
for vermin and beasts), and respects the 120s+ room-dwell timer.
"""

import random
import textwrap
from importlib import import_module
import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

from world.anatomy import ANATOMY_PROFILES
from world.monsters import MONSTER_TAG, WANDER_MIN_SECONDS, WANDER_MAX_SECONDS

GNOSIS_TAG_CAT = "gnosis_newbie"
SHRINE_TAG = "gnosis_shrine"
GNOSIS_NPC_TAG = "gnosis_npc"

EXIT_ALIASES = {
    "north": ["n"],
    "south": ["s"],
    "east": ["e"],
    "west": ["w"],
    "northeast": ["ne"],
    "northwest": ["nw"],
    "southeast": ["se"],
    "southwest": ["sw"],
    "up": ["u"],
    "down": ["d"],
    "portal": ["return", "gnosis", "shrine"],
    "shack": ["enter shack", "in"],
    "out": ["leave", "pier"],
    "dive": ["down", "d", "water", "swim"],
    "ocean": ["swim", "water"],
}

# Aliases that older syncs attached to an exit key but that now belong to a
# different exit in the same room. They are stripped on every sync so a typed
# word never matches two exits (e.g. "ocean" on the Newbie Ocean beaches).
RETIRED_EXIT_ALIASES = {
    "dive": ["ocean"],
}

# Expanded 26 to 36 room layouts for all 24 Gnosis newbie areas, one isolated
# module per area under world/gnosis_maps/. Listed in Gnosis menu order.
GNOSIS_MAP_MODULES = (
    "jensid_land", "newbie_garden", "newbie_valley", "newbie_forest",
    "newbie_ocean", "strawberry_fields", "kobold_village", "cat_world",
    "circus", "troll_cave", "spider_cave", "termite_forest",
    "fungal_cellar", "clockwork_attic", "peat_bog", "salt_flats",
    "old_orchard", "mill_creek", "dusty_belfry", "glass_greenhouse",
    "abandoned_bakery", "bone_quarry", "ember_kiln", "frost_hollow",
)

# 38 distinct Level 1 to 3 starter species (50 to 200 XP) across 12 areas.
# Every vermin/beast has sentient=False (zero coins, zero forged gear).
NEWBIE_MOBS = {
    # 1. Jensid Land (Yensidland)
    "cheshire_kitten": {
        "key": "cheshire kitten",
        "short": "cheshire kitten",
        "aliases": ["kitten", "cheshire", "cat"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "scratches", "weight_kg": 2.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A striped kitten about 30 cm long with a grin that lingers half a second too long.",
    },
    "painted_hare": {
        "key": "painted hare",
        "short": "painted hare",
        "aliases": ["hare", "rabbit"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 75,
        "attack": "kicks", "weight_kg": 3.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A twitchy 45 cm hare splashed with red hedge paint and zero patience for visitors.",
    },
    "broom_construct": {
        "key": "broomstick imp",
        "short": "animated broom",
        "aliases": ["broom", "broomstick"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 120,
        "attack": "swats", "weight_kg": 4.2,
        "sentient": False, "anatomy": "construct",
        "desc": "A 1.3 m birch broom marching in tight circles and whacking ankles with its bristles.",
    },
    "teacup_slime": {
        "key": "teacup slime",
        "short": "teacup slime",
        "aliases": ["slime", "teacup", "ooze"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 4, "xp": 135,
        "attack": "splashes", "weight_kg": 5.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A lukewarm wobble of pale tea-colored jelly that smells faintly of bergamot and mold.",
    },

    # 2. Newbie Garden
    "field_mouse": {
        "key": "field mouse",
        "short": "field mouse",
        "aliases": ["mouse"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 50,
        "attack": "nibbles", "weight_kg": 0.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A plump 12 cm field mouse hoarding stolen turnip seeds behind its cheeks.",
    },
    "barn_rat": {
        "key": "barn rat",
        "short": "barn rat",
        "aliases": ["rat"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "bites", "weight_kg": 0.8,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A broad-shouldered 28 cm barn rat with yellow teeth and an inflated sense of territory.",
    },
    "garden_snail": {
        "key": "giant garden snail",
        "short": "garden snail",
        "aliases": ["snail"],
        "level": 1, "hp": 26, "dmg_min": 1, "dmg_max": 2, "xp": 70,
        "attack": "oozes over", "weight_kg": 4.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A 35 cm banded snail leaving a silver trail across Farmer Joe's cabbages.",
    },
    "hedge_beetle": {
        "key": "hedge beetle",
        "short": "hedge beetle",
        "aliases": ["beetle"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 105,
        "attack": "pinches", "weight_kg": 1.6,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A glossy green 22 cm beetle clicking its mandibles at every boot that passes.",
    },

    # 3. Newbie Valley
    "meadow_hare": {
        "key": "meadow hare",
        "short": "meadow hare",
        "aliases": ["hare", "meadow"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "kicks", "weight_kg": 3.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A lean brown hare crouching in the clover, ready to bolt or kick shins.",
    },
    "plump_toad": {
        "key": "plump toad",
        "short": "plump toad",
        "aliases": ["toad"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 70,
        "attack": "whips", "weight_kg": 1.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A warty 25 cm valley toad inflating its throat sac with pompous indignation.",
    },
    "clover_fox": {
        "key": "clover fox",
        "short": "clover fox",
        "aliases": ["fox"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 4, "xp": 125,
        "attack": "snaps at", "weight_kg": 6.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A wiry red fox with burrs in its tail, sizing up anything smaller than a sheep.",
    },
    "marsh_frog": {
        "key": "marsh frog",
        "short": "marsh frog",
        "aliases": ["frog"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 110,
        "attack": "slaps", "weight_kg": 1.8,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A slick olive frog perched on a mossy stone beside the valley brook.",
    },

    # 4. Newbie Forest
    "mossy_slime": {
        "key": "mossy slime",
        "short": "mossy slime",
        "aliases": ["slime", "mossy"],
        "level": 1, "hp": 26, "dmg_min": 1, "dmg_max": 3, "xp": 80,
        "attack": "engulfs", "weight_kg": 7.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A damp green blob studded with pine needles and half-digested twigs.",
    },
    "bramble_badger": {
        "key": "bramble badger",
        "short": "bramble badger",
        "aliases": ["badger"],
        "level": 2, "hp": 40, "dmg_min": 2, "dmg_max": 5, "xp": 135,
        "attack": "claws", "weight_kg": 11.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A grumpy 70 cm striped badger that treats the entire footpath as a personal insult.",
    },
    "orc_runt": {
        "key": "orc runt",
        "short": "orc runt",
        "aliases": ["orc", "runt"],
        "level": 3, "hp": 52, "dmg_min": 3, "dmg_max": 6, "xp": 170,
        "attack": "clubs", "weight_kg": 58.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A scrawny 1.4 m orc clutching a splintered branch and bragging to nobody.",
    },

    # 5. Newbie Ocean
    "mud_crab": {
        "key": "mud crab",
        "short": "mud crab",
        "aliases": ["crab"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "snips", "weight_kg": 2.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A sideways-scuttling 30 cm shore crab waving both claws like an angry bouncer.",
    },
    "tidepool_shrimp": {
        "key": "tidepool shrimp",
        "short": "tidepool shrimp",
        "aliases": ["shrimp"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "snaps at", "weight_kg": 1.0,
        "sentient": False, "anatomy": "arachnid",
        "desc": "An oversized translucent shrimp popping loud warning clicks in the shallow pool.",
    },
    "kelp_eel": {
        "key": "kelp eel",
        "short": "kelp eel",
        "aliases": ["eel"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 130,
        "attack": "bites", "weight_kg": 4.8,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 1.1 m green ribbon of teeth weaving through the submerged kelp stalks.",
    },
    "sea_gull": {
        "key": "pier gull",
        "short": "pier gull",
        "aliases": ["gull", "seagull", "bird"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pecks", "weight_kg": 1.5,
        "sentient": False, "anatomy": "avian",
        "desc": "A bold coastal gull with a 1.2 m wingspan and the cold eyes of a seasoned mugger.",
    },

    # 6. Strawberry Fields
    "orchard_wasp": {
        "key": "orchard wasp",
        "short": "orchard wasp",
        "aliases": ["wasp"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "stings", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A 15 cm black-and-gold wasp drunk on split strawberries and furious about it.",
    },
    "berry_weevil": {
        "key": "berry weevil",
        "short": "berry weevil",
        "aliases": ["weevil"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "bores into", "weight_kg": 0.9,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A snouted crimson beetle chewing methodically through the ripest berry patch.",
    },
    "field_vole": {
        "key": "field vole",
        "short": "field vole",
        "aliases": ["vole"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 2, "xp": 55,
        "attack": "nips", "weight_kg": 0.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A round-eared vole with red berry juice smeared all over its whiskers.",
    },
    "strawberry_slime": {
        "key": "strawberry slime",
        "short": "strawberry slime",
        "aliases": ["slime", "jam slime"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 4, "xp": 135,
        "attack": "smears", "weight_kg": 6.5,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A quivering heap of seed-flecked jam that refuses to stay in a jar.",
    },

    # 7. Kobold Village
    "kobold_runt": {
        "key": "kobold runt",
        "short": "kobold runt",
        "aliases": ["kobold", "runt"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 5, "xp": 135,
        "attack": "jabs", "weight_kg": 24.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A yapping 1.0 m kobold waving a sharpened roasting skewer with nervous bravado.",
    },
    "goblin_scavenger": {
        "key": "goblin scavenger",
        "short": "goblin scavenger",
        "aliases": ["goblin", "scavenger"],
        "level": 2, "hp": 42, "dmg_min": 2, "dmg_max": 5, "xp": 150,
        "attack": "slashes", "weight_kg": 32.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A hunched goblin wearing a dented saucepan as a helmet and looting kobold scraps.",
    },
    "stray_pup": {
        "key": "village cur",
        "short": "village cur",
        "aliases": ["cur", "pup", "dog"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 100,
        "attack": "bites", "weight_kg": 9.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A scruffy village mutt guarding a pile of gnawed bones outside the mud huts.",
    },

    # 8. Cat World
    "alley_tom": {
        "key": "alley tom",
        "short": "alley tom",
        "aliases": ["tom", "cat"],
        "level": 1, "hp": 25, "dmg_min": 1, "dmg_max": 3, "xp": 75,
        "attack": "rakes", "weight_kg": 5.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A notch-eared tabby tomcat lounging on a crate and judging your posture.",
    },
    "rooftop_tabby": {
        "key": "rooftop tabby",
        "short": "rooftop tabby",
        "aliases": ["tabby", "cat"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 115,
        "attack": "claws", "weight_kg": 5.8,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A sleek orange cat balancing along a 2 m timber rail, tail flicking.",
    },
    "catfolk_pickpocket": {
        "key": "catfolk pickpocket",
        "short": "catfolk pickpocket",
        "aliases": ["catfolk", "pickpocket"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 5, "xp": 165,
        "attack": "stabs", "weight_kg": 46.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A nimble 1.5 m feline rogue checking pockets with theatrical innocence.",
    },

    # 9. Circus
    "circus_flea": {
        "key": "performing flea",
        "short": "performing flea",
        "aliases": ["flea"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 75,
        "attack": "bites", "weight_kg": 0.7,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 20 cm flea wearing a tiny paper ruff and hopping 2 m at a time.",
    },
    "sawdust_rat": {
        "key": "sawdust rat",
        "short": "sawdust rat",
        "aliases": ["rat"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 105,
        "attack": "gnaws", "weight_kg": 1.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A bold circus rat dusted in ring sawdust and living off dropped popcorn.",
    },
    "juggling_imp": {
        "key": "juggling imp",
        "short": "juggling imp",
        "aliases": ["imp", "juggler"],
        "level": 3, "hp": 50, "dmg_min": 3, "dmg_max": 6, "xp": 180,
        "attack": "pelts", "weight_kg": 22.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A soot-faced 90 cm imp juggling three dull wooden pins and aiming the fourth at you.",
    },

    # 10. Troll Cave
    "cave_bat": {
        "key": "cave bat",
        "short": "cave bat",
        "aliases": ["bat"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 105,
        "attack": "swoops at", "weight_kg": 1.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A leathery 40 cm bat fluttering out of the damp limestone ceiling.",
    },
    "bog_slug": {
        "key": "cave slug",
        "short": "cave slug",
        "aliases": ["slug"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 4, "xp": 125,
        "attack": "slimes", "weight_kg": 8.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A pale 50 cm limestone slug sliding across the wet cave floor.",
    },
    "troll_whelp": {
        "key": "troll whelp",
        "short": "troll whelp",
        "aliases": ["troll", "whelp"],
        "level": 3, "hp": 58, "dmg_min": 3, "dmg_max": 6, "xp": 195,
        "attack": "smashes", "weight_kg": 85.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A squat 1.6 m young stone troll chewing on pebbles and looking for bigger snacks.",
    },

    # 11. Spider Cave
    "thorny_spider": {
        "key": "thorny spider",
        "short": "thorny spider",
        "aliases": ["spider"],
        "level": 1, "hp": 26, "dmg_min": 1, "dmg_max": 3, "xp": 80,
        "attack": "bites", "weight_kg": 2.0,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 30 cm spiny orb-weaver hanging at eye level like a personal ambush.",
    },
    "cellar_centipede": {
        "key": "cave centipede",
        "short": "cave centipede",
        "aliases": ["centipede"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 5, "xp": 135,
        "attack": "nips", "weight_kg": 2.8,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 75 cm segmented centipede rippling over the damp stone with far too many legs.",
    },
    "web_spinner": {
        "key": "web spinner",
        "short": "web spinner",
        "aliases": ["spider", "spinner"],
        "level": 3, "hp": 50, "dmg_min": 3, "dmg_max": 5, "xp": 185,
        "attack": "fangs", "weight_kg": 4.5,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 55 cm cave spider with pale banded legs and a fresh silk snare across the tunnel.",
    },

    # 12. Termite Forest
    "termite_worker": {
        "key": "termite worker",
        "short": "termite worker",
        "aliases": ["termite", "worker"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "chews", "weight_kg": 1.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A pale 20 cm termite hauling wet sawdust out of a hollowed pine trunk.",
    },
    "bark_beetle": {
        "key": "bark beetle",
        "short": "bark beetle",
        "aliases": ["beetle", "bark"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 115,
        "attack": "clamps", "weight_kg": 1.9,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A rough-shelled 25 cm beetle camouflaged against the flaking cedar bark.",
    },
    "termite_soldier": {
        "key": "termite soldier",
        "short": "termite soldier",
        "aliases": ["termite", "soldier"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 5, "xp": 175,
        "attack": "snips", "weight_kg": 3.4,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 38 cm armored termite with oversized amber jaws built purely for biting boots.",
    },
}


# 12 classic Wildchild Newbie Guild portal areas.
NEWBIE_AREAS = [
    {
        "id": "jensid_land",
        "name": "Jensid Land",
        "short": "Jensid Land",
        "aliases": ["jensid", "jensid land", "yensid", "yensidland", "yensid land", "1"],
        "level_band": "1-2",
        "blurb": "Painted hedges, grinning cats, rogue brooms.",
        "entry": "jl_gate",
        "rooms": [
            {
                "id": "jl_gate",
                "title": "Jensid Land Gate",
                "desc": (
                    "A crooked archway painted in peeling gold opens onto manicured "
                    "lanes where the hedges look suspiciously alert. A pale blue "
                    "return portal hums beside the gatepost (type |wportal|n to "
                    "return to Gnosis)."
                ),
                "exits": {"east": "jl_hedges", "south": "jl_courtyard"},
                "mobs": ["cheshire_kitten"],
            },
            {
                "id": "jl_hedges",
                "title": "Painted Hedge Maze",
                "desc": (
                    "Two-meter boxwood walls drip fresh red paint onto the gravel "
                    "path. Half-empty buckets sit abandoned beside startled hares."
                ),
                "exits": {"west": "jl_gate", "south": "jl_glade"},
                "mobs": ["painted_hare"],
            },
            {
                "id": "jl_courtyard",
                "title": "Broomstick Courtyard",
                "desc": (
                    "Wet cobblestones glisten where enchanted brooms keep sweeping "
                    "the exact same puddle back and forth across a 6 m square."
                ),
                "exits": {"north": "jl_gate", "east": "jl_glade"},
                "mobs": ["broom_construct"],
            },
            {
                "id": "jl_glade",
                "title": "Cheshire Tea Glade",
                "desc": (
                    "An overturned banquet table sits beneath a crooked oak, "
                    "surrounded by chipped porcelain cups and suspiciously lively tea."
                ),
                "exits": {"north": "jl_hedges", "west": "jl_courtyard"},
                "mobs": ["teacup_slime", "cheshire_kitten"],
            },
        ],
    },
    {
        "id": "newbie_garden",
        "name": "Newbie Garden",
        "short": "Newbie Garden",
        "aliases": ["garden", "newbie garden", "2"],
        "level_band": "1-2",
        "blurb": "Farmer Joe's cabbage rows and bold mice.",
        "entry": "ng_gate",
        "rooms": [
            {
                "id": "ng_gate",
                "title": "Newbie Garden Gate",
                "desc": (
                    "A weathered wooden gate leans open onto neat rows of cabbages "
                    "and turnips. A shimmering return portal hovers by the fence "
                    "(type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "ng_turnips", "east": "ng_barn"},
                "mobs": ["field_mouse"],
            },
            {
                "id": "ng_turnips",
                "title": "Turnip Rows",
                "desc": (
                    "Dark loam smells of rain and crushed leaves. Silver slime "
                    "trails crisscross the 1 m beds between fat green turnip tops."
                ),
                "exits": {"south": "ng_gate", "east": "ng_hedgerow"},
                "mobs": ["garden_snail"],
            },
            {
                "id": "ng_barn",
                "title": "Tool Shed Steps",
                "desc": (
                    "Rusty hoes and coiled twine lean against a timber shed. "
                    "Grain sacks along the wall have been chewed open at floor height."
                ),
                "exits": {"west": "ng_gate", "north": "ng_hedgerow"},
                "mobs": ["barn_rat"],
            },
            {
                "id": "ng_hedgerow",
                "title": "Sunlit Hedgerow",
                "desc": (
                    "A thick hawthorn hedge borders the far edge of the garden, "
                    "clicking with armored beetles in the warm afternoon air."
                ),
                "exits": {"west": "ng_turnips", "south": "ng_barn"},
                "mobs": ["hedge_beetle", "barn_rat"],
            },
        ],
    },
    {
        "id": "newbie_valley",
        "name": "Newbie Valley",
        "short": "Newbie Valley",
        "aliases": ["valley", "newbie valley", "3"],
        "level_band": "1-2",
        "blurb": "Clover hollows, brook stones, warty toads.",
        "entry": "nv_mouth",
        "rooms": [
            {
                "id": "nv_mouth",
                "title": "Newbie Valley Mouth",
                "desc": (
                    "Gentle green slopes cradle a quiet meadow crossed by a 3 m "
                    "gravel footpath. A steady blue return portal glows near the "
                    "milestone (type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "nv_clover", "east": "nv_brook"},
                "mobs": ["meadow_hare"],
            },
            {
                "id": "nv_clover",
                "title": "Clover Hollow",
                "desc": (
                    "Knee-high clover sways in the breeze, hiding shallow burrows "
                    "and the occasional red tail darting between tufts."
                ),
                "exits": {"south": "nv_mouth", "east": "nv_ring"},
                "mobs": ["clover_fox"],
            },
            {
                "id": "nv_brook",
                "title": "Stepping-Stone Brook",
                "desc": (
                    "Cold mountain water trickles over flat slate stones while "
                    "fat toads croak from the muddy banks."
                ),
                "exits": {"west": "nv_mouth", "north": "nv_ring"},
                "mobs": ["plump_toad"],
            },
            {
                "id": "nv_ring",
                "title": "Mossy Fairy Ring",
                "desc": (
                    "A 5 m circle of pale mushrooms rings a damp patch of grass "
                    "where marsh frogs eye passing boots."
                ),
                "exits": {"west": "nv_clover", "south": "nv_brook"},
                "mobs": ["marsh_frog"],
            },
        ],
    },
    {
        "id": "newbie_forest",
        "name": "Newbie Forest",
        "short": "Newbie Forest",
        "aliases": ["forest", "newbie forest", "4"],
        "level_band": "1-3",
        "blurb": "Mossy trails, badgers, and an orc runt camp.",
        "entry": "nf_edge",
        "rooms": [
            {
                "id": "nf_edge",
                "title": "Newbie Forest Edge",
                "desc": (
                    "Tall pines filter the daylight into cool green bands over a "
                    "needle-strewn trail. A return portal shimmers by a mossy stump "
                    "(type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "nf_bramble", "east": "nf_camp"},
                "mobs": ["mossy_slime"],
            },
            {
                "id": "nf_bramble",
                "title": "Bramble Bend",
                "desc": (
                    "Thorny blackberry canes narrow the track to 2 m wide. Fresh "
                    "claw marks score the dirt outside a root den."
                ),
                "exits": {"south": "nf_edge", "east": "nf_clearing"},
                "mobs": ["bramble_badger"],
            },
            {
                "id": "nf_camp",
                "title": "Orc Runt Camp",
                "desc": (
                    "A lopsided lean-to of bark and wet sticks surrounds a smoky "
                    "firepit littered with stolen turnip peels."
                ),
                "exits": {"west": "nf_edge", "north": "nf_clearing"},
                "mobs": ["orc_runt"],
            },
            {
                "id": "nf_clearing",
                "title": "Pine Needle Clearing",
                "desc": (
                    "A 10 m sun-dappled glade opens beneath an ancient spruce, "
                    "smelling sharply of resin and damp earth."
                ),
                "exits": {"west": "nf_bramble", "south": "nf_camp"},
                "mobs": ["mossy_slime", "bramble_badger"],
            },
        ],
    },
    {
        "id": "newbie_ocean",
        "name": "Newbie Ocean",
        "short": "Newbie Ocean",
        "aliases": ["ocean", "newbie ocean", "shore", "5"],
        "level_band": "1-3",
        "blurb": "Tidal rock pools, crabs, gulls, kelp eels.",
        "entry": "no_pier",
        "rooms": [
            {
                "id": "no_pier",
                "title": "Weathered Timber Pier",
                "desc": (
                    "Salt-bleached planks creak 2 m above clear turquoise shallows. "
                    "A return portal hums beside a barnacled bollard (type |wportal|n "
                    "to return to Gnosis)."
                ),
                "exits": {"north": "no_pools", "east": "no_shoals"},
                "mobs": ["sea_gull"],
            },
            {
                "id": "no_pools",
                "title": "Tidal Rock Pools",
                "desc": (
                    "Warm seawater fills pockets in the basalt shelf, clicking "
                    "with crabs and darting shrimp."
                ),
                "exits": {"south": "no_pier", "east": "no_kelp"},
                "mobs": ["mud_crab", "tidepool_shrimp"],
            },
            {
                "id": "no_shoals",
                "title": "Sandy Shallows",
                "desc": (
                    "Ankle-deep surf washes over rippled sand dotted with broken "
                    "clam shells and drifting bladderwrack."
                ),
                "exits": {"west": "no_pier", "north": "no_kelp"},
                "mobs": ["mud_crab"],
            },
            {
                "id": "no_kelp",
                "title": "Kelp Shelf",
                "desc": (
                    "Long fronds of slick brown kelp sway in waist-deep water, "
                    "sheltering irritable eels."
                ),
                "exits": {"west": "no_pools", "south": "no_shoals"},
                "mobs": ["kelp_eel"],
            },
        ],
    },
    {
        "id": "strawberry_fields",
        "name": "Strawberry Fields",
        "short": "Strawberry Fields",
        "aliases": ["strawberry", "strawberries", "strawberry fields", "fields", "6"],
        "level_band": "1-2",
        "blurb": "Overgrown berry rows, wasps, and jam slimes.",
        "entry": "sf_path",
        "rooms": [
            {
                "id": "sf_path",
                "title": "Strawberry Field Path",
                "desc": (
                    "Sweet red berries sprawl over low straw beds for 40 m in "
                    "every direction. A pale return portal shimmers beside a wooden "
                    "crate (type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "sf_patch", "east": "sf_shed"},
                "mobs": ["field_vole"],
            },
            {
                "id": "sf_patch",
                "title": "Ripe Berry Patch",
                "desc": (
                    "Sun-warmed fruit perfumes the air while buzzing wasps patrol "
                    "the split berries."
                ),
                "exits": {"south": "sf_path", "east": "sf_press"},
                "mobs": ["orchard_wasp", "berry_weevil"],
            },
            {
                "id": "sf_shed",
                "title": "Pickers' Basket Shed",
                "desc": (
                    "Stacked wicker baskets sit stained bright red beneath a "
                    "corrugated tin roof."
                ),
                "exits": {"west": "sf_path", "north": "sf_press"},
                "mobs": ["berry_weevil"],
            },
            {
                "id": "sf_press",
                "title": "Overturned Jam Press",
                "desc": (
                    "A cracked oak press leaks thick red syrup onto the grass, "
                    "and some of the syrup has started moving back."
                ),
                "exits": {"west": "sf_patch", "south": "sf_shed"},
                "mobs": ["strawberry_slime"],
            },
        ],
    },
    {
        "id": "kobold_village",
        "name": "Kobold Village",
        "short": "Kobold Village",
        "aliases": ["kobold", "kobolds", "kobold village", "village", "7"],
        "level_band": "2-3",
        "blurb": "Mud huts, yapping kobolds, stray curs.",
        "entry": "kv_hedge",
        "rooms": [
            {
                "id": "kv_hedge",
                "title": "Kobold Village Hedge",
                "desc": (
                    "A gap in a 2 m thorn hedge opens onto a crooked cluster of "
                    "daub-and-wattle huts. A return portal glows beside the gap "
                    "(type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "kv_lane", "east": "kv_scrap"},
                "mobs": ["stray_pup"],
            },
            {
                "id": "kv_lane",
                "title": "Mud-Hut Lane",
                "desc": (
                    "Low thatched doors barely 1.2 m high line a trampled dirt "
                    "lane echoing with indignant yapping."
                ),
                "exits": {"south": "kv_hedge", "east": "kv_fire"},
                "mobs": ["kobold_runt"],
            },
            {
                "id": "kv_scrap",
                "title": "Tin-Scrap Heap",
                "desc": (
                    "Bent ladles, cracked pots, and scavenged nails sit sorted into "
                    "proud little piles."
                ),
                "exits": {"west": "kv_hedge", "north": "kv_fire"},
                "mobs": ["goblin_scavenger"],
            },
            {
                "id": "kv_fire",
                "title": "Village Fire Ring",
                "desc": (
                    "A smoky central hearth crackles beneath a crooked iron spit "
                    "where kobold runts argue over who is chief."
                ),
                "exits": {"west": "kv_lane", "south": "kv_scrap"},
                "mobs": ["kobold_runt", "goblin_scavenger"],
            },
        ],
    },
    {
        "id": "cat_world",
        "name": "Cat World",
        "short": "Cat World",
        "aliases": ["cat", "cats", "cat world", "catfolk", "8"],
        "level_band": "1-3",
        "blurb": "Milk-crate alleys, scratching trees, rogues.",
        "entry": "cw_alley",
        "rooms": [
            {
                "id": "cw_alley",
                "title": "Cat World Entry Alley",
                "desc": (
                    "Sun-warmed brick walls smell of salt fish and dry timber. A "
                    "return portal hums beside a stack of milk crates (type "
                    "|wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "cw_tree", "east": "cw_roofs"},
                "mobs": ["alley_tom"],
            },
            {
                "id": "cw_tree",
                "title": "Great Scratching Tree",
                "desc": (
                    "A broad elm trunk is shredded 2 m up by generations of claws, "
                    "with wooden platforms nailed into the lower boughs."
                ),
                "exits": {"south": "cw_alley", "east": "cw_market"},
                "mobs": ["rooftop_tabby"],
            },
            {
                "id": "cw_roofs",
                "title": "Sunlit Timber Walk",
                "desc": (
                    "Narrow 1 m plank bridges connect low tile roofs overlooking "
                    "the bustling feline quarter."
                ),
                "exits": {"west": "cw_alley", "north": "cw_market"},
                "mobs": ["rooftop_tabby"],
            },
            {
                "id": "cw_market",
                "title": "Fishbone Square",
                "desc": (
                    "Striped awnings shade barrels of dried sprats while nimble "
                    "catfolk eye every passing coin purse."
                ),
                "exits": {"west": "cw_tree", "south": "cw_roofs"},
                "mobs": ["catfolk_pickpocket"],
            },
        ],
    },
    {
        "id": "circus",
        "name": "Circus",
        "short": "Circus",
        "aliases": ["circus", "big top", "tent", "9"],
        "level_band": "1-3",
        "blurb": "Tattered striped canvas, fleas, juggling imps.",
        "entry": "ci_gate",
        "rooms": [
            {
                "id": "ci_gate",
                "title": "Circus Midway",
                "desc": (
                    "Faded red-and-cream pennants sag above trampled sawdust and "
                    "unattended ticket booths. A return portal glows beside the "
                    "turnstile (type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "ci_ring", "east": "ci_wagons"},
                "mobs": ["circus_flea"],
            },
            {
                "id": "ci_ring",
                "title": "Sawdust Center Ring",
                "desc": (
                    "A 12 m painted wood curb encircles deep sawdust beneath a "
                    "patched canvas dome."
                ),
                "exits": {"south": "ci_gate", "east": "ci_backstage"},
                "mobs": ["juggling_imp"],
            },
            {
                "id": "ci_wagons",
                "title": "Painted Caravan Row",
                "desc": (
                    "Creaking wooden wagons lean on chocked wheels while bold rats "
                    "raid the popcorn bins."
                ),
                "exits": {"west": "ci_gate", "north": "ci_backstage"},
                "mobs": ["sawdust_rat"],
            },
            {
                "id": "ci_backstage",
                "title": "Prop Tent",
                "desc": (
                    "Wooden juggling pins, ripped hoops, and tin megaphones pile "
                    "around a sputtering lantern."
                ),
                "exits": {"west": "ci_ring", "south": "ci_wagons"},
                "mobs": ["circus_flea", "sawdust_rat"],
            },
        ],
    },
    {
        "id": "troll_cave",
        "name": "Troll Cave",
        "short": "Troll Cave",
        "aliases": ["troll", "trolls", "troll cave", "10"],
        "level_band": "2-3",
        "blurb": "Damp limestone hollows, bats, troll whelps.",
        "entry": "tc_mouth",
        "rooms": [
            {
                "id": "tc_mouth",
                "title": "Troll Cave Mouth",
                "desc": (
                    "Cold air drifts from a 4 m limestone arch dripping with "
                    "groundwater. A return portal shimmers just inside the entrance "
                    "(type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "tc_drip", "east": "tc_ledge"},
                "mobs": ["cave_bat"],
            },
            {
                "id": "tc_drip",
                "title": "Dripstone Gallery",
                "desc": (
                    "Slick calcite columns catch the dim light while pale slugs "
                    "ooze along the puddles."
                ),
                "exits": {"south": "tc_mouth", "east": "tc_den"},
                "mobs": ["bog_slug"],
            },
            {
                "id": "tc_ledge",
                "title": "Bat Roost Ledge",
                "desc": (
                    "Guano-streaked stone shelves rise 3 m overhead, rustling with "
                    "folded wings."
                ),
                "exits": {"west": "tc_mouth", "north": "tc_den"},
                "mobs": ["cave_bat"],
            },
            {
                "id": "tc_den",
                "title": "Whelp Hollow",
                "desc": (
                    "Piles of cracked river stones and gnawed bones mark the "
                    "crude den of a young stone troll."
                ),
                "exits": {"west": "tc_drip", "south": "tc_ledge"},
                "mobs": ["troll_whelp"],
            },
        ],
    },
    {
        "id": "spider_cave",
        "name": "Spider Cave",
        "short": "Spider Cave",
        "aliases": ["spider", "spiders", "spider cave", "11"],
        "level_band": "1-3",
        "blurb": "Silken fissures, centipedes, web spinners.",
        "entry": "sc_arch",
        "rooms": [
            {
                "id": "sc_arch",
                "title": "Webbed Fissure",
                "desc": (
                    "Grey cobwebs drape a narrow 3 m crack in the hillside. A "
                    "clean blue return portal keeps the silk at bay (type |wportal|n "
                    "to return to Gnosis)."
                ),
                "exits": {"north": "sc_tunnel", "east": "sc_alcove"},
                "mobs": ["thorny_spider"],
            },
            {
                "id": "sc_tunnel",
                "title": "Silk-Draped Tunnel",
                "desc": (
                    "Sticky strands hang from the 2.5 m ceiling, swaying softly "
                    "whenever something crawls across the floor."
                ),
                "exits": {"south": "sc_arch", "east": "sc_nest"},
                "mobs": ["cellar_centipede"],
            },
            {
                "id": "sc_alcove",
                "title": "Damp Slate Alcove",
                "desc": (
                    "Loose shale slabs shelter pale egg sacs and irritable "
                    "spiny spiders."
                ),
                "exits": {"west": "sc_arch", "north": "sc_nest"},
                "mobs": ["thorny_spider"],
            },
            {
                "id": "sc_nest",
                "title": "Spinner's Hollow",
                "desc": (
                    "Thick funnel webs bridge the 6 m cavern, vibrating at the "
                    "slightest footstep."
                ),
                "exits": {"west": "sc_tunnel", "south": "sc_alcove"},
                "mobs": ["web_spinner"],
            },
        ],
    },
    {
        "id": "termite_forest",
        "name": "Termite Forest",
        "short": "Termite Forest",
        "aliases": ["termite", "termites", "termite forest", "12"],
        "level_band": "1-3",
        "blurb": "Hollow pines, sawdust mounds, biting jaws.",
        "entry": "tf_trail",
        "rooms": [
            {
                "id": "tf_trail",
                "title": "Sawdust Trailhead",
                "desc": (
                    "Fine pale sawdust coats the forest floor around leaning, "
                    "hollowed-out pines. A return portal hums beside a fallen log "
                    "(type |wportal|n to return to Gnosis)."
                ),
                "exits": {"north": "tf_mounds", "east": "tf_bark"},
                "mobs": ["termite_worker"],
            },
            {
                "id": "tf_mounds",
                "title": "Clay Mound Clearing",
                "desc": (
                    "Two-meter clay chimneys rise between dead stumps, humming "
                    "with the dry rattle of thousands of mandibles."
                ),
                "exits": {"south": "tf_trail", "east": "tf_heart"},
                "mobs": ["termite_worker"],
            },
            {
                "id": "tf_bark",
                "title": "Flaking Cedar Grove",
                "desc": (
                    "Long strips of dead cedar bark peel away in sheets, exposing "
                    "busy beetle galleries underneath."
                ),
                "exits": {"west": "tf_trail", "north": "tf_heart"},
                "mobs": ["bark_beetle"],
            },
            {
                "id": "tf_heart",
                "title": "Hollow Trunk Nest",
                "desc": (
                    "A massive 3 m wide fallen trunk forms a sawdust-choked "
                    "tunnel guarded by amber-jawed termite soldiers."
                ),
                "exits": {"west": "tf_mounds", "south": "tf_bark"},
                "mobs": ["termite_soldier"],
            },
        ],
    },
]

from world.gnosis_extra import (
    EXTRA_NEWBIE_AREAS,
    EXTRA_NEWBIE_MOBS,
    IDLE_EMOTES_BY_ARCHETYPE,
    IDLE_EMOTES_BY_KEYWORD,
    NEWBIE_OCEAN_AREA,
    OCEAN_NEWBIE_MOBS,
)

NEWBIE_MOBS.update(OCEAN_NEWBIE_MOBS)
NEWBIE_MOBS.update(EXTRA_NEWBIE_MOBS)
NEWBIE_AREAS = [
    (NEWBIE_OCEAN_AREA if a["id"] == "newbie_ocean" else a)
    for a in NEWBIE_AREAS
] + list(EXTRA_NEWBIE_AREAS)


def _load_expanded_gnosis_maps():
    """Replace the small starter layouts with the expanded gnosis_maps modules.

    Keeps the Gnosis menu order. Mob keys are merged into NEWBIE_MOBS; a mob key
    defined twice with different stats is an error instead of a silent overwrite.
    """
    global NEWBIE_AREAS
    order = [a["id"] for a in NEWBIE_AREAS]
    if order != list(GNOSIS_MAP_MODULES):
        raise RuntimeError("gnosis_maps order does not match the Gnosis area order")
    expanded = []
    owner = {}
    for aid in GNOSIS_MAP_MODULES:
        mod = import_module("world.gnosis_maps." + aid)
        area = mod.AREA
        if area.get("id") != aid:
            raise RuntimeError("gnosis_maps.%s exports area id %r" % (aid, area.get("id")))
        for mob_id, spec in mod.MOBS.items():
            if mob_id in owner and NEWBIE_MOBS.get(mob_id) != spec:
                raise RuntimeError(
                    "newbie mob key %r in %s collides with %s" % (mob_id, aid, owner[mob_id])
                )
            NEWBIE_MOBS[mob_id] = spec
            owner[mob_id] = aid
        expanded.append(area)
    NEWBIE_AREAS = expanded


_load_expanded_gnosis_maps()

AREAS_BY_ID = {a["id"]: a for a in NEWBIE_AREAS}
_NEWBIE_RESPAWN_DUE = {}
_ROOM_LAST_IDLE_EMOTE = {}
_ROOM_LAST_IDLE_OCCUPANTS = {}
IDLE_EMOTE_INTERVAL = 20.0
_NEWBIE_RESPAWN_CALLS = {}
NEWBIE_RESPAWN_SECONDS = 60.0


def _find_by_tag(tag_key):
    return ObjectDB.objects.filter(
        db_tags__db_key=tag_key,
        db_tags__db_category=GNOSIS_TAG_CAT,
    ).first()


def _is_boundary_exit(ex):
    if ex is None:
        return False
    if ex.is_typeclass("typeclasses.exits.BoundaryExit", exact=False):
        return True
    return getattr(ex.db, "boundary_dest", None) is not None


def _upsert_exit(tag_key, key, src, dest):
    ex = _find_by_tag(tag_key)
    if _is_boundary_exit(ex):
        ex.delete()
        ex = None
    # Remove any BoundaryExit in src with matching key/alias before reusing
    for cand in list(src.exits):
        names = [(cand.key or "").lower()] + [a.lower() for a in cand.aliases.all()]
        if key.lower() in names and _is_boundary_exit(cand):
            cand.delete()
    if ex is None:
        # Reuse existing normal exit in src with same key if one exists
        for cand in src.exits:
            if (cand.key or "").lower() == key.lower() and not _is_boundary_exit(cand):
                ex = cand
                ex.tags.add(tag_key, category=GNOSIS_TAG_CAT)
                break
    if ex is None:
        ex = create_object(
            "typeclasses.exits.Exit",
            key=key,
            location=src,
            destination=dest,
        )
        ex.tags.add(tag_key, category=GNOSIS_TAG_CAT)
    else:
        ex.key = key
        ex.location = src
        ex.destination = dest
    for alias in EXIT_ALIASES.get(key, []):
        ex.aliases.add(alias)
    for alias in RETIRED_EXIT_ALIASES.get(key, []):
        if alias in [a.lower() for a in ex.aliases.all()]:
            ex.aliases.remove(alias)
    return ex


def _prune_stale_area_exits(area, room_map):
    """Delete exits left over from an older layout of this newbie area.

    Only exits tagged as Gnosis newbie exits that start in one of the area's
    rooms are touched. An exit survives if the room spec still lists its key
    and it leads where the spec says. The entry return portal is kept.
    """
    removed = 0
    specs = {r["id"]: r for r in area["rooms"]}
    portal_tag = "ex_%s_portal" % area["entry"]
    for rid, room in room_map.items():
        wanted = specs[rid]["exits"]
        for ex in list(room.exits):
            tags = [t for t in ex.tags.get(category=GNOSIS_TAG_CAT, return_list=True) or []]
            if not tags or portal_tag in tags:
                continue
            key = (ex.key or "").lower()
            dest_id = wanted.get(key)
            dest = room_map.get(dest_id) if dest_id else None
            if dest is None or ex.destination != dest or _is_boundary_exit(ex):
                ex.delete()
                removed += 1
    return removed


def sync_newbie_mob_stats(mon, spec):
    """Bring a live newbie monster in line with its spawn spec (level, HP, damage, XP).

    Used when the spawn tables change (for example the Gnosis XP curve rebalance)
    so monsters already standing in the world pick up the new numbers on reload.
    A wounded monster keeps its missing HP.
    """
    changed = False
    level = int(spec["level"])
    if int(mon.db.level or 0) != level:
        mon.db.level = level
        mon.db.base_level = level
        changed = True
    new_max = int(spec["hp"])
    old_max = int(mon.db.max_hp or 0)
    if 1 <= level <= 5:
        from world.monster_grading import grade_starter_hp
        changed = grade_starter_hp(mon) or changed
        new_max = int(mon.db.max_hp or new_max)
    if old_max != new_max and not 1 <= level <= 5:
        hp = int(mon.db.hp or 0)
        missing = max(0, old_max - hp)
        mon.db.max_hp = new_max
        mon.db.hp = max(1, new_max - missing) if hp > 0 else hp
        changed = True
    from world.monster_grading import clamp_damage_range
    wanted_damage = dict(zip(("dmg_min", "dmg_max"),
                             clamp_damage_range(level, spec["dmg_min"], spec["dmg_max"])))
    for field in ("dmg_min", "dmg_max"):
        if int(getattr(mon.db, field, 0) or 0) != int(wanted_damage[field]):
            setattr(mon.db, field, int(wanted_damage[field]))
            changed = True
    if int(mon.db.xp_reward or 0) != int(spec["xp"]):
        mon.db.xp_reward = int(spec["xp"])
        changed = True
    if getattr(mon.db, "sentient", None) is None or bool(mon.db.sentient) != bool(spec["sentient"]):
        mon.db.sentient = bool(spec["sentient"])
    return changed


# Named quest targets that must always come back to their own room, so the
# quest giver's directions stay true. The Frost Hollow glacier cub (The Pale
# Cub Bounty) lives in Glacier Cub Den; the usual relocated respawn left the
# den empty and the cub waiting in some other snowfield.
HOME_RESPAWN_SLOTS = frozenset({"newbie_frost_hollow_fh_den_glacier_cub"})


def _spawn_newbie_mob(area_id, room_id, mob_id, room, slot_id=None):
    spec = NEWBIE_MOBS[mob_id]
    if not slot_id:
        slot_id = "newbie_%s_%s_%s" % (area_id, room_id, mob_id)
    # Check if already alive via indexed tag lookup (fast O(1))
    existing = _find_by_tag(slot_id)
    if existing is not None:
        if existing.location is not None and int(existing.db.hp or 0) > 0:
            existing.db.stationary = True
            existing.db.can_wander = False
            existing.db.wanders = False
            if (existing.db.relocated_respawn and existing.location.db.area_id == area_id
                    and slot_id not in HOME_RESPAWN_SLOTS):
                sync_newbie_mob_stats(existing, spec)
                return existing
            existing.db.home_room = room
            if existing.location != room:
                existing.move_to(room, quiet=True)
            sync_newbie_mob_stats(existing, spec)
            return existing
        existing.delete()
    mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=room)
    mon.tags.add(MONSTER_TAG, category=MONSTER_TAG)
    mon.tags.add(slot_id, category=GNOSIS_TAG_CAT)
    for a in spec.get("aliases", []):
        mon.aliases.add(a)
    mon.db.desc = spec["desc"]
    mon.db.short_name = spec["short"]
    mon.db.monster_id = mob_id
    mon.db.spawn_slot_id = slot_id
    mon.db.newbie_area_id = area_id
    mon.db.newbie_room_id = room_id
    if str(room.db.room_id or "") != str(room_id):
        mon.db.relocated_respawn = True
    mon.db.level = int(spec["level"])
    mon.db.base_level = int(spec["level"])
    spawn_hp = int(spec["hp"])
    if spec.get("fixed_cockroach"):
        from world import monsters
        monsters.stamp_cockroach(mon)
    elif 1 <= int(spec["level"]) <= 5:
        from world.monster_grading import roll_starter_hp
        spawn_hp = roll_starter_hp(int(spec["level"]))
        mon.db.starter_hp_grade = [int(spec["level"]), spawn_hp]
    mon.db.max_hp = spawn_hp
    mon.db.hp = spawn_hp
    from world.monster_grading import clamp_damage_range
    mon.db.dmg_min, mon.db.dmg_max = clamp_damage_range(spec["level"], spec["dmg_min"], spec["dmg_max"])
    mon.db.xp_reward = int(spec["xp"])
    mon.db.attack_verb = spec["attack"]
    mon.db.weight_kg = float(spec["weight_kg"])
    mon.db.sentient = bool(spec["sentient"])
    arch = spec["anatomy"]
    if arch not in ANATOMY_PROFILES:
        arch = "quadruped"
    mon.db.anatomy_profile = arch
    mon.db.is_monster = True
    mon.db.wanders = False
    mon.db.stationary = True
    mon.db.can_wander = False
    mon.db.home_room = room
    mon.ndb.entered_room_at = time.time()
    mon.ndb.next_wander_at = time.time() + random.uniform(WANDER_MIN_SECONDS, WANDER_MAX_SECONDS)
    mon.locks.add("puppet:false()")
    return mon


def schedule_newbie_respawn(monster, delay=None):
    """Schedule a delayed replacement in another room of the same newbie area."""
    from world import monster_respawn

    if monster is None:
        return False
    area_id = getattr(monster.db, "newbie_area_id", None)
    room_id = getattr(monster.db, "newbie_room_id", None)
    mob_id = getattr(monster.db, "monster_id", None)
    slot_id = getattr(monster.db, "spawn_slot_id", None)
    home_room = _find_by_tag("room_" + str(room_id)) if room_id else None
    if home_room is None:
        home_room = getattr(monster.db, "home_room", None)
    if not (area_id and room_id and mob_id and slot_id and mob_id in NEWBIE_MOBS):
        return False
    monster_respawn.add(
        "newbie:" + str(slot_id), "newbie", monster.location or home_room,
        home_room=home_room, area_id=str(area_id), room_id=str(room_id),
        mob_id=str(mob_id), slot_id=str(slot_id),
        cockroach=bool(monster.db.fixed_cockroach))
    return True


def format_idle_emote(mon, rng=None):
    """Return a <= 36-column deadpan idle emote for a newbie area mob."""
    rng = rng or random
    short = str(getattr(mon.db, "short_name", None) or getattr(mon, "key", "creature")).strip()
    display_name = "The %s" % short
    ident = " ".join(
        str(x or "").lower()
        for x in (getattr(mon.db, "monster_id", ""), short, getattr(mon, "key", ""))
    )
    pool = None
    for kw, lines in IDLE_EMOTES_BY_KEYWORD.items():
        if kw in ident:
            pool = lines
            break
    if not pool:
        arch = getattr(mon.db, "anatomy_profile", "quadruped")
        pool = IDLE_EMOTES_BY_ARCHETYPE.get(arch) or IDLE_EMOTES_BY_ARCHETYPE["quadruped"]
    raw = rng.choice(pool).format(name=display_name)
    # Guarantee every line fits within 36 columns cleanly
    out_lines = []
    for part in raw.splitlines():
        out_lines.append(textwrap.fill(part, width=36))
    return "\n".join(out_lines)


def _room_has_player(room):
    for obj in getattr(room, "contents", []) or []:
        if getattr(obj.db, "is_monster", False) or getattr(obj.db, "is_peaceful", False):
            continue
        if obj.is_typeclass("typeclasses.characters.Character", exact=False):
            return True
    return False


def newbie_idle_emote_tick(now=None, force=False, rng=None):
    """Roughly once every 60s, one non-combat mob in each occupied newbie room emotes."""
    from world import monsters

    rng = rng or random
    now = time.time() if now is None else float(now)
    emitted = 0
    # Only inspect Gnosis rooms that currently contain a Character (avoids scanning 500+ empty rooms).
    char_locs = (
        ObjectDB.objects.filter(
            db_typeclass_path="typeclasses.characters.Character",
            db_location__isnull=False,
            db_location__db_tags__db_category=GNOSIS_TAG_CAT,
        )
        .select_related("db_location")
    )
    rooms = []
    seen_rids = set()
    for ch in char_locs:
        rm = ch.location
        if rm is not None and rm.id not in seen_rids:
            seen_rids.add(rm.id)
            rooms.append(rm)
    for room in rooms:
        if not getattr(room.db, "is_newbie_area", False):
            continue
        if not _room_has_player(room):
            continue
        # One idle emote per arrival: the room stays quiet until the set of
        # players in it changes. Ambient chatter is flavor, not a feed.
        occ = frozenset(o.id for o in room.contents if getattr(o, "has_account", False))
        if not force and _ROOM_LAST_IDLE_OCCUPANTS.get(room.id) == occ:
            continue
        last = _ROOM_LAST_IDLE_EMOTE.get(room.id, 0.0)
        if not force and (now - last) < IDLE_EMOTE_INTERVAL:
            continue
        candidates = [
            obj for obj in room.contents
            if getattr(obj.db, "is_monster", False)
            and getattr(obj.db, "newbie_area_id", None)
            and int(getattr(obj.db, "hp", 0) or 0) > 0
            and not monsters.is_in_combat_with_anyone(obj)
        ]
        if not candidates:
            continue
        mon = rng.choice(candidates)
        line = format_idle_emote(mon, rng=rng)
        room.msg_contents(line, exclude=[mon])
        _ROOM_LAST_IDLE_EMOTE[room.id] = now
        _ROOM_LAST_IDLE_OCCUPANTS[room.id] = occ
        emitted += 1
    return emitted


def get_shrine():
    return _find_by_tag(SHRINE_TAG)


def get_gnosis():
    return _find_by_tag(GNOSIS_NPC_TAG)


def is_gnosis(obj):
    if obj is None:
        return False
    if getattr(obj.db, "is_gnosis", False):
        return True
    return (getattr(obj, "key", "") or "").strip().lower() in ("gnosis", "gnosis, the noob helper")


def gnosis_in_room(room):
    if room is None:
        return None
    for obj in room.contents:
        if is_gnosis(obj):
            return obj
    return None


GNOSIS_GREETINGS = [
    'Gnosis says: "Hello, traveler. I\nam here to help. Type |wtalk gnosis|n\nfor the list, or |wsay 1|n to go."',
    'Gnosis says: "Welcome, stranger.\nNeed easy XP? Type |wlist areas|n,\nor |wsay 1|n to jump right in."',
    'Gnosis nods: "Ah, an explorer.\nType |wtalk gnosis|n to see the starter\nzones, or |wsay 1|n to dive in."',
    'Gnosis says: "Fresh boots, traveler?\nType |wtalk gnosis|n to see the open\nareas, or |wsay 1|n right now."',
    'Gnosis sighs: "Hello, stranger.\nTry not to lose to a mouse. Type\n|wlist areas|n or |wsay 1|n to start."',
    'Gnosis waves: "Step right up,\nexplorer. Type |wtalk gnosis|n for\nportals, or |wsay 1|n for a hunt."',
    'Gnosis says: "Lost already,\ntraveler? Type |wlist areas|n to\npick a zone, or |wsay 1|n to go."',
    'Gnosis says: "Good timing, stranger.\nThe rats are bored. Type |wlist areas|n\nor just |wsay 1|n to teleport."',
    'Gnosis mutters: "Another bold\nexplorer. Type |wtalk gnosis|n for\nthe menu, or |wsay 1|n to jump in."',
    'Gnosis says: "Hello, traveler. I\nrun the newbie portals. Type\n|wtalk gnosis|n or |wsay 1|n now."',
    'Gnosis grins dryly: "Welcome,\nstranger. Type |wlist areas|n to\nbrowse, or |wsay 1|n to warp out."',
    'Gnosis says: "Ready for bruises,\nexplorer? Type |wtalk gnosis|n for\nthe list, or |wsay 1|n to begin."',
]
_GREETING_INDEX = 0


def greet_on_shrine_arrival(arriving_obj, room):
    """Have Gnosis, the Noob Helper greet players arriving in Gnosis's Shrine."""
    global _GREETING_INDEX
    if arriving_obj is None or room is None:
        return False
    if getattr(room.db, "area_id", None) != "gnosis_shrine":
        return False
    if getattr(arriving_obj.db, "is_monster", False) or getattr(arriving_obj.db, "is_peaceful", False):
        return False
    if not arriving_obj.is_typeclass("typeclasses.characters.Character", exact=False):
        return False
    if gnosis_in_room(room) is None:
        return False
    import time as _time
    _now = _time.time()
    _last = float(getattr(arriving_obj.db, "gnosis_greeted_at", 0.0) or 0.0)
    if _last and (_now - _last) < 1800:
        return False
    arriving_obj.db.gnosis_greeted_at = _now
    arriving_obj.msg('|250Gnosis says: "Hey, where do you want to go?"|n\n' + gnosis_menu_text())
    if not getattr(arriving_obj.db, "gnosis_examine_hint_seen", False):
        arriving_obj.db.gnosis_examine_hint_seen = True
        arriving_obj.msg(
            "|250Gnosis notes: Type examine, search, or look around to see a room in full "
            "and spot hidden paths.|n"
        )
    try:
        from world import gnosis_care

        gnosis_care.on_meet_gnosis(arriving_obj)
    except Exception:
        pass
    try:
        from world import gnosis_voice

        gnosis_voice.flush(arriving_obj)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    _GREETING_INDEX += 1
    return True


NUMBER_WORDS = {
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "eleven": "11",
    "twelve": "12",
    "thirteen": "13",
    "fourteen": "14",
    "fifteen": "15",
    "sixteen": "16",
    "seventeen": "17",
    "eighteen": "18",
    "nineteen": "19",
    "twenty": "20",
    "twenty-one": "21",
    "twenty one": "21",
    "twenty-two": "22",
    "twenty two": "22",
    "twenty-three": "23",
    "twenty three": "23",
    "twenty-four": "24",
    "twenty four": "24",
}


def _clean_area_query(query):
    raw = (query or "").strip().lower()
    raw = raw.strip("\"'.!?,;:")
    raw = " ".join(raw.split())
    for prefix in ("to ", "the ", "area ", "number "):
        if raw.startswith(prefix):
            raw = raw[len(prefix):].strip()
    if raw in NUMBER_WORDS:
        raw = NUMBER_WORDS[raw]
    return raw


def resolve_area(query, exact=False):
    """Match a newbie area by id, name, short alias, number, or English number word."""
    raw = _clean_area_query(query)
    if not raw:
        return None
    for area in NEWBIE_AREAS:
        if raw == area["id"] or raw == area["name"].lower() or raw in area["aliases"]:
            return area
    if exact:
        return None
    for area in NEWBIE_AREAS:
        if area["name"].lower().startswith(raw) or any(a.startswith(raw) for a in area["aliases"]):
            return area
    for area in NEWBIE_AREAS:
        if raw in area["name"].lower():
            return area
    return None


def resolve_player_area(query, exact=False):
    # Resolve the numbers and names currently offered to players.
    from world import newbie_rotation as nr

    if not nr.active():
        return resolve_area(query, exact=exact)
    raw = _clean_area_query(query)
    if not raw:
        return None
    opened = nr.open_areas()
    if raw.isdigit():
        n = int(raw)
        return opened[n - 1] if 1 <= n <= len(opened) else None

    def matches(area):
        return (raw == area["id"] or raw == area["name"].lower()
                or any(raw == str(a) for a in area["aliases"] if not str(a).isdigit()))

    for area in list(opened) + list(NEWBIE_AREAS):
        if matches(area):
            return area
    if exact:
        return None
    for area in opened:
        aliases = [str(a) for a in area["aliases"] if not str(a).isdigit()]
        if area["name"].lower().startswith(raw) or any(a.startswith(raw) for a in aliases):
            return area
    for area in opened:
        if raw in area["name"].lower():
            return area
    return resolve_area(query, exact=exact)


def gnosis_menu_text():
    """Crisp <= 38-column Gnosis portal menu with area favor tags."""
    from world import monster_grading as MG

    bar = "-" * 36
    lines = [
        "|cGnosis's Newbie Portals|n",
        bar,
        "Pick a hunting ground. Try not to",
        "embarrass yourself.",
        "[F] Fighter  [C] Caster  [N] Neutral",
        "",
    ]
    from world import newbie_rotation as nr
    available = nr.open_areas()
    for idx, area in enumerate(available, 1):
        tag = MG.area_favor_tag(area["id"])
        code = MG.area_favor_short_code(tag)
        lines.append(" %2d. %-17s Lv%-3s [%s]" % (idx, area["short"], area["level_band"], code))
    lines.append(bar)
    if nr.active() and available:
        first = available[0]
        alias = next((a for a in first["aliases"] if not str(a).isdigit()), first["id"])
        lines.append("Type |wsay 1|n, |wgo %s|n, or" % alias)
    else:
        lines.append("Type |wsay 1|n, |wgo jensid|n, or")
    lines.append("|wask gnosis <area>|n for zone info.")
    if nr.active():
        lines.append("Portals change when the world reboots.")
    lines.append("To return to me, type |wportal|n")
    lines.append("at a hunting area's entrance.")
    lines.append("Type |wwarp|n for Adventurers' Guild.")
    return "\n".join(lines)


def gnosis_talk_text(topic=""):
    """Deadpan <= 38-column reply when talking to or asking Gnosis."""
    from world import monster_grading as MG

    t = (topic or "").strip().lower()
    if t:
        from world import newbie_rotation as nr
        area = resolve_player_area(t)
        if area and not nr.is_open(area["id"]):
            return nr.CLOSED_MESSAGE
        if area:
            tag = MG.area_favor_tag(area["id"])
            favor_line = MG.area_favor_blurb(tag)
            body = "%s (Lv %s). %s %s Type say %s when ready." % (
                area["name"], area["level_band"], area["blurb"], favor_line, area["aliases"][0],
            )
            wrapped = textwrap.fill(body, width=36)
            return 'Gnosis sighs:\n"%s"' % wrapped
        if any(w in t for w in ("fighter", "caster", "neutral", "tag", "tags", "type", "favor")):
            return (
                'Gnosis says dryly:\n'
                '"[F] Fighter zones: magic resist\n'
                'and swarms. [C] Caster zones: heavy\n'
                'armor, slow hard hitters. [N] zones\n'
                'are neutral. Ask me about any zone."'
            )
        if any(w in t for w in ("help", "how", "newbie", "xp", "tip", "bonus")):
            return (
                'Gnosis says dryly: "Kill different\n'
                'species for +100% first-kill XP.\n'
                'Type |wlist areas|n to pick a zone."'
            )
    return gnosis_menu_text()


def teleport_to_area(caller, query):
    """Teleport caller from Gnosis's Shrine to a newbie area."""
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(caller, voluntary=True, notify=True):
        return False
    from world import newbie_rotation as nr

    area = resolve_player_area(query)
    if area is not None and not nr.is_open(area["id"]):
        caller.msg(nr.CLOSED_MESSAGE)
        return False
    if area is None:
        caller.msg(
            'Gnosis raises an eyebrow: "Never\n'
            'heard of %s. Type |wlist areas|n."' % (query or "that")
        )
        return False
    dest = _find_by_tag("room_" + area["entry"])
    if dest is None:
        ensure_gnosis_and_newbie_areas()
        dest = _find_by_tag("room_" + area["entry"])
    if dest is None:
        caller.msg("The portal to %s sputters out." % area["name"])
        return False
    old = caller.location
    if old:
        old.msg_contents(
            "%s steps through Gnosis's portal toward %s." % (caller.key, area["name"]),
            exclude=[caller],
        )
    caller.msg(
        'Gnosis waves lazily: "Off to %s.\n'
        'Type |wportal|n at the gate to come\n'
        'back, or |wwarp|n if you panic."\n'
        '|CA flash of silver light yanks you into %s!|n\n'
        % (area["name"], area["name"])
    )
    caller.move_to(dest, quiet=False)
    return True


def return_to_gnosis(caller):
    """Return caller to Gnosis's Shrine from a newbie area entrance room."""
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(caller, voluntary=True, notify=True):
        return False
    loc = caller.location
    if loc is None or not getattr(loc.db, "has_gnosis_return_portal", False):
        caller.msg("No return portal here. Head to the area entry or type |wwarp|n.")
        return False
    shrine = get_shrine()
    if shrine is None:
        ensure_gnosis_and_newbie_areas()
        shrine = get_shrine()
    if shrine is None:
        caller.msg("Gnosis's Shrine could not be reached.")
        return False
    loc.msg_contents(
        "%s steps into the return portal and vanishes." % caller.key,
        exclude=[caller],
    )
    caller.msg("You step through the portal back to Gnosis's Shrine.")
    caller.move_to(shrine, quiet=False)
    return True


def try_gnosis_talk(caller, target, topic=""):
    """Hook for CmdTalk / CmdAsk when speaking with Gnosis."""
    if not is_gnosis(target):
        return False
    from world import gnosis_voice

    if caller.location is None or caller.location != target.location:
        if gnosis_voice.in_realm(caller):
            gnosis_voice.deliver(caller, "Come to my shrine if you wish to talk. The scrying pool is for watching, reluctantly.", important=True, kind="talk")
        else:
            caller.msg("Gnosis is not here.")
        return True
    try:
        from world import gnosis_care

        gnosis_care.on_meet_gnosis(caller)
        if gnosis_care.is_potion_request(topic):
            gnosis_care.request_potion(caller)
            return True
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Gnosis's Shop Tour: 2,000 gold for finding the five Valenholm shops.
    try:
        from world import shop_tour

        t = (topic or "").strip().lower()
        if not shop_tour.is_done(caller):
            asks = any(w in t.split() for w in shop_tour.TOPIC_WORDS)
            if asks or not t:
                reply = shop_tour.report_back(caller)
                if reply:
                    caller.msg(reply)
                    if asks:
                        return True
                    # Plain talk gnosis keeps showing the portal menu under the tour note.
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    caller.msg(gnosis_talk_text(topic))
    return True



def try_gnosis_say(caller, speech):
    """If Gnosis is here and the player says a newbie area, teleport them."""
    if caller is None or gnosis_in_room(getattr(caller, "location", None)) is None:
        return False
    area = resolve_player_area(speech, exact=True)
    if area is None:
        if _clean_area_query(speech).isdigit():
            caller.msg("No open portal has that number. Type list areas.")
            return True
        return False
    teleport_to_area(caller, area["id"])
    return True

def try_gnosis_enter(caller, arg=""):
    """Hook for CmdEnter: enter <area> at Gnosis, or enter portal at a newbie gate."""
    loc = caller.location
    if loc is None:
        return False
    low = (arg or "").strip().lower()
    if getattr(loc.db, "has_gnosis_return_portal", False) and (
        not low or low in ("portal", "return", "return portal", "gnosis", "shrine", "back")
    ):
        return_to_gnosis(caller)
        return True
    if low in ("shack", "ahab's shack", "ahabs shack", "hut"):
        for ex in loc.exits:
            names = [(ex.key or "").lower()] + [a.lower() for a in ex.aliases.all()]
            if "shack" in names or "enter shack" in names:
                ex.at_traverse(caller, ex.destination)
                return True
    if gnosis_in_room(loc) is not None:
        if not low or low in ("portal", "portals", "list"):
            caller.msg(gnosis_menu_text())
            return True
        if low.startswith("portal "):
            low = low[7:].strip()
        if resolve_player_area(low) is not None:
            teleport_to_area(caller, low)
            return True
    return False


def ensure_gnosis_and_newbie_areas():
    """Idempotently wire warp -> se -> e -> Gnosis's Shrine and all 12 newbie areas."""
    stats = {"rooms": 0, "mobs": 0, "areas": 0}

    # 1. Locate Adventurer Guild Entrance (warp destination)
    ag = ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()
    if ag is None:
        ag = ObjectDB.objects.filter(db_key__icontains="Adventurer Guild Entrance").first()
    if ag is None:
        ag = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        stats["rooms"] += 1

    # 2. Locate or create Newbie Guild Entrance (se from warp)
    nge = None
    for ex in ag.exits:
        if (ex.key or "").lower() in ("se", "southeast") and ex.destination is not None:
            nge = ex.destination
            break
    if nge is None:
        nge = ObjectDB.objects.filter(db_key__iexact="Newbie Guild Entrance").first()
    if nge is None:
        nge = create_object("typeclasses.rooms.Room", key="Newbie Guild Entrance")
        nge.db.desc = (
            "A modest stone hall off the Adventurers' Guild where fresh "
            "recruits catch their breath. East leads to Gnosis's Shrine; "
            "northwest returns to the Adventurers' Guild Entrance."
        )
        stats["rooms"] += 1
    _upsert_exit("ex_ag_se_nge", "southeast", ag, nge)
    _upsert_exit("ex_nge_nw_ag", "northwest", nge, ag)

    # 3. Create or update Gnosis's Shrine (e from Newbie Guild Entrance)
    shrine = get_shrine()
    if shrine is None:
        shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        shrine.tags.add(SHRINE_TAG, category=GNOSIS_TAG_CAT)
        stats["rooms"] += 1
    else:
        shrine.key = "Gnosis's Shrine"
    shrine.db.desc = (
        "A quiet 8 m octagonal stone chamber ringed with twenty-four pale blue "
        "portal arches. Gnosis leans against the central plinth, ready to "
        "send newcomers out to earn their bruises. Type |wtalk gnosis|n or "
        "|wlist areas|n to pick a hunting ground, or go |wwest|n to leave."
    )
    shrine.db.safe = True
    shrine.db.area_id = "gnosis_shrine"
    # Explicit live bug fix: replace any BoundaryExit on Newbie Guild Entrance -> east
    for cand in list(nge.exits):
        names = [(cand.key or "").lower()] + [a.lower() for a in cand.aliases.all()]
        if ("east" in names or "e" in names) and _is_boundary_exit(cand):
            cand.delete()
    _upsert_exit("ex_nge_e_shrine", "east", nge, shrine)
    _upsert_exit("ex_shrine_w_nge", "west", shrine, nge)

    # 4. Place Gnosis (peaceful, non-attackable newbie guide NPC)
    gnosis = get_gnosis()
    if gnosis is None:
        gnosis = create_object("typeclasses.objects.Object", key="Gnosis, the Noob Helper", location=shrine)
        gnosis.tags.add(GNOSIS_NPC_TAG, category=GNOSIS_TAG_CAT)
    else:
        gnosis.key = "Gnosis, the Noob Helper"
        if gnosis.location != shrine:
            gnosis.location = shrine
    for alias in ("gnosis", "guide", "newbie guide", "noob helper", "gnosis, the noob helper"):
        gnosis.aliases.add(alias)
    gnosis.db.desc = 'Gnosis is a lean, tired-eyed guide\nin a dust-grey cloak. Before him\nfloats a scrying pool the colour of\nweak tea, and through it he watches\neverything that happens in his\ntwenty-four hunting grounds. When a\nrat claims another victim, he sends\na tell. He considers this charity.\nBeyond the borders of his realm, the\npool shows nothing, which he\ndescribes as a well-earned holiday.\nType talk gnosis or list areas\nto see the newbie portals.'
    gnosis.db.is_monster = False
    gnosis.db.is_peaceful = True
    gnosis.db.no_attack = True
    gnosis.db.is_gnosis = True
    gnosis.locks.add("get:false();puppet:false()")

    # 5. Seed all 12 classic Wildchild newbie areas and their mobs
    for area in NEWBIE_AREAS:
        stats["areas"] += 1
        room_map = {}
        for rspec in area["rooms"]:
            rtag = "room_" + rspec["id"]
            room = _find_by_tag(rtag)
            if room is None:
                room = create_object("typeclasses.rooms.Room", key=rspec["title"])
                room.tags.add(rtag, category=GNOSIS_TAG_CAT)
                stats["rooms"] += 1
            else:
                room.key = rspec["title"]
            room.db.desc = rspec["desc"]
            room.db.area_id = area["id"]
            try:
                from world import monster_grading as MG
                room.db.area_favor = MG.area_favor_tag(area["id"])
            except Exception:
                pass
            room.db.room_id = rspec["id"]
            room.db.is_newbie_area = True
            room.db.has_gnosis_return_portal = (rspec["id"] == area["entry"])
            room.db.is_underwater = bool(rspec.get("underwater", False))
            room.db.surface_room_id = rspec.get("surface_room")
            room.db.is_peaceful = bool(rspec.get("peaceful", False))
            room_map[rspec["id"]] = room

        for rspec in area["rooms"]:
            src = room_map[rspec["id"]]
            for direction, dest_id in rspec["exits"].items():
                dest = room_map.get(dest_id)
                if dest is not None:
                    _upsert_exit("ex_%s_%s" % (rspec["id"], direction), direction, src, dest)
        stats["stale_exits_removed"] = stats.get("stale_exits_removed", 0) + _prune_stale_area_exits(area, room_map)

        # Return portal at entrance room back to Gnosis's Shrine
        entry_room = room_map[area["entry"]]
        _upsert_exit("ex_%s_portal" % area["entry"], "portal", entry_room, shrine)

        # Remove stale newbie mobs that no longer belong to a slot (e.g. old ocean layout).
        # Replacements may live in a different room of the same area.
        from world import monster_respawn

        pending_respawns = monster_respawn.all_pending()
        area_slots = {}
        specs_slots = {}
        for rspec in area["rooms"]:
            slot_counts = {}
            slots_here = []
            for mob_id in rspec.get("mobs", []):
                n = slot_counts.get(mob_id, 0)
                slot_counts[mob_id] = n + 1
                base = "newbie_%s_%s_%s" % (area["id"], rspec["id"], mob_id)
                slot = base if n == 0 else "%s_%d" % (base, n + 1)
                slots_here.append((mob_id, slot))
                area_slots[slot] = mob_id
            specs_slots[rspec["id"]] = slots_here

        for key, rec in pending_respawns.items():
            if rec.get("kind") == "newbie" and rec.get("area_id") == area["id"]:
                if area_slots.get(rec.get("slot_id")) != rec.get("mob_id"):
                    monster_respawn.remove(key)

        for rspec in area["rooms"]:
            room = room_map[rspec["id"]]
            for obj in list(room.contents):
                if getattr(obj.db, "is_monster", False) and getattr(obj.db, "newbie_area_id", None) == area["id"]:
                    obj_slot = str(getattr(obj.db, "spawn_slot_id", None) or "")
                    if area_slots.get(obj_slot) != getattr(obj.db, "monster_id", None):
                        obj.delete()

        for rspec in area["rooms"]:
            room = room_map[rspec["id"]]
            for mob_id, slot in specs_slots[rspec["id"]]:
                rec = pending_respawns.get("newbie:" + slot)
                if rec and area_slots.get(slot) == mob_id:
                    stats["mobs"] += 1
                    continue
                _spawn_newbie_mob(area["id"], rspec["id"], mob_id, room, slot_id=slot)
                stats["mobs"] += 1

    # Seed all 24 newbie-area quests (including Ahab in Newbie Ocean)
    try:
        from world import newbie_quests
        stats["quests"] = newbie_quests.ensure_newbie_quests()
    except Exception:
        pass

    # Sisong, Gnosis's sister, buys beast parts in the Newbie Guild Entrance.
    try:
        from world import sisong
        stats["sisong"] = bool(sisong.ensure_sisong())
    except Exception:
        pass

    # Risen undead that rose before the 115 + 15 * level XP rule get it now.
    try:
        from world import corpse_ecosystem
        stats["risen_xp_fixed"] = corpse_ecosystem.sync_risen_undead_xp()
    except Exception:
        pass

    return stats
