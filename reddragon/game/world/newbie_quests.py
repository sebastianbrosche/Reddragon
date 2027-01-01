"""
24 genuinely different 1 to 5 step newbie-area quests (one per Gnosis area).

Every quest has its own distinct mechanic and deadpan snarky voice:
  1.  jensid_land       - Riddle (say mirror)
  2.  newbie_garden     - Search + plug pipe leak (search, use cork / plug pipe)
  3.  newbie_valley     - Count stray sheep across rooms + report number (search, say 7)
  4.  newbie_forest     - Soothe & feed a grumpy badger (get honeycomb, feed badger)
  5.  newbie_ocean      - Ahab's Shack: ask ahab story -> Ring of Underwater Action -> dive -> compass
  6.  strawberry_fields - 3-ingredient jam brewing (gather berry, mint, sugar -> give jammer)
  7.  kobold_village    - 3-step barter chain (trade button -> key -> tin crown -> peddler)
  8.  cat_world         - Herd/shoo stray cats from 2 rooms back to alley (shoo cat)
  9.  circus            - Prank swap backstage with rubber chicken (get chicken, swap prop)
  10. troll_cave        - 3-bell echo sequence puzzle (ring iron -> ring brass -> ring silver)
  11. spider_cave       - Rescue trapped firefly from silk cage (cut web / free firefly)
  12. termite_forest    - Smoke termite mound & harvest resin (smoke mound, get resin, give)
  13. fungal_cellar     - Taste 3 wine casks & name the mystery vintage (taste cask, say elderberry)
  14. clockwork_attic   - Find mainspring & repair stalled great clock (get spring, repair clock)
  15. peat_bog          - Ghostly apology: search bog for locket, place at cairn (search, place)
  16. salt_flats        - Smuggle fragile salt brick past taxman to lookout (give brick)
  17. old_orchard       - Finish a stuck bard's bad poem (say cider)
  18. mill_creek        - Search creek for wedge, pull iron lever to unjam millwheel
  19. dusty_belfry      - Grab oil rag & scrub cursed graffiti off gargoyle plaque
  20. glass_greenhouse  - Recover stolen spectacles from thorn mantis / dome & return
  21. abandoned_bakery  - Match lost left & right baker's boots across rooms & return
  22. bone_quarry       - Investigate 2 quarry clues (search pit & ridge) & name culprit (say vulture)
  23. ember_kiln        - Light 3 cold signal braziers across the brickyard (light brazier)
  24. frost_hollow      - Selective 1-mob named bounty: defeat the glacier cub & report back

All text wraps cleanly within 36 columns with zero em or en dashes.
"""

import textwrap
import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

QUEST_TAG_CAT = "gnosis_newbie_quest"
AHAB_RING_TAG = "ahab_underwater_ring"


def _wrap36(text):
    out = []
    for para in str(text or "").splitlines():
        if not para.strip():
            out.append("")
        else:
            out.append(textwrap.fill(para, width=36))
    return "\n".join(out)


def _find_by_tag(tag_key, cat=QUEST_TAG_CAT):
    return ObjectDB.objects.filter(
        db_tags__db_key=tag_key,
        db_tags__db_category=cat,
    ).first()


def _find_gnosis_room(room_id):
    return ObjectDB.objects.filter(
        db_tags__db_key="room_" + room_id,
        db_tags__db_category="gnosis_newbie",
    ).first()


def _get_state(char):
    st = getattr(char.db, "newbie_quest_state", None)
    if st is None or not hasattr(st, "items"):
        st = {}
        char.db.newbie_quest_state = st
        return st
    return {k: (dict(v) if hasattr(v, "items") else v) for k, v in st.items()}


def _save_state(char, st):
    char.db.newbie_quest_state = dict(st)


def get_completed_quests(char):
    done = getattr(char.db, "completed_newbie_quests", None)
    if done is None or isinstance(done, (str, bytes)):
        done = []
        char.db.completed_newbie_quests = done
        return done
    return list(done)


def is_quest_done(char, area_id):
    return area_id in get_completed_quests(char)


def _grant_xp_and_coins(char, xp, coins=0, trinket=None):
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    from world import combat
    combat.ensure_player_stats(char)
    char.db.xp = int(getattr(char.db, "xp", 0) or 0) + int(xp)
    if coins:
        char.db.gold = int(getattr(char.db, "gold", 0) or 0) + int(coins)
    if trinket:
        item = create_object("typeclasses.items.GameItem", key=trinket["key"], location=char)
        item.db.category = trinket.get("category", "general")
        item.db.desc = trinket.get("desc", "A modest souvenir from a newbie zone.")
        item.db.weight = float(trinket.get("weight", 0.2))
        for a in trinket.get("aliases", []):
            item.aliases.add(a)


def _complete_quest(char, area_id):
    q = NEWBIE_QUESTS[area_id]
    done = get_completed_quests(char)
    if area_id not in done:
        done.append(area_id)
        char.db.completed_newbie_quests = done
    st = _get_state(char)
    st[area_id] = {"status": "done"}
    _save_state(char, st)
    _grant_xp_and_coins(char, q["xp"], q.get("coins", 0), q.get("trinket"))
    try:
        from world.quest_tp import award_quest
        award_quest(char, "newbie_" + area_id, "minor")
    except Exception:
        pass
    reward_parts = ["+%d XP" % q["xp"]]
    if q.get("coins"):
        reward_parts.append("+%d gold" % q["coins"])
    if q.get("trinket"):
        reward_parts.append(q["trinket"]["key"])
    return _wrap36(
        "|g[Quest Complete: %s]|n\n%s\nReward: %s."
        % (q["title"], q["complete_text"], ", ".join(reward_parts))
    )


def create_ahab_ring(owner):
    """Give owner a wearable Ring of Underwater Action if they do not already have one."""
    for obj in getattr(owner, "contents", []) or []:
        if getattr(obj.db, "underwater_breathing", False):
            return obj, False
    ring = create_object(
        "typeclasses.items.GameItem",
        key="Ring of Underwater Action",
        location=owner,
    )
    ring.tags.add(AHAB_RING_TAG, category=QUEST_TAG_CAT)
    for alias in ("ring", "underwater ring", "ring of underwater action", "ahab's ring", "ahabs ring"):
        ring.aliases.add(alias)
    ring.db.category = "armor"
    ring.db.slot = "finger"
    ring.db.material = "salt-worn brass"
    ring.db.weight = 0.05
    ring.db.underwater_breathing = True
    ring.db.desc = (
        "A tarnished brass sea-ring engraved with tiny gills. "
        "Wear it (|wwear ring|n) to breathe underwater without drowning."
    )
    ring.locks.add("get:true()")
    return ring, True


INGREDIENT_QUIPS = {
    "sf_sugar": (
        "You found a bag of sugar. Don't let your dietitian know about this.",
        "A whole bag of sugar. Your dietitian just felt a chill.",
        "Sugar. Your teeth are already filing a complaint.",
        "Pure sugar. Your dietitian must never find out.",
    ),
}


def _give_quest_item(owner, key, item_id, aliases=None, desc="A useful quest item."):
    for obj in getattr(owner, "contents", []) or []:
        if getattr(obj.db, "newbie_quest_item_id", None) == item_id:
            return obj
    item = create_object("typeclasses.items.GameItem", key=key, location=owner)
    item.db.category = "general"
    item.db.weight = 0.2
    item.db.desc = desc
    item.db.newbie_quest_item_id = item_id
    for a in (aliases or []):
        item.aliases.add(a)
    item.locks.add("get:true()")
    return item


def _has_quest_item(owner, item_id):
    for obj in getattr(owner, "contents", []) or []:
        if getattr(obj.db, "newbie_quest_item_id", None) == item_id:
            return obj
    return None


# Registry of all 24 genuinely distinct newbie quests (one per area)
ACTIVE_QUEST_CAP = 10
QUEST_ROTATION_KEY = "holm_newbie_quest_rotation"


def active_quest_areas():
    """Return the currently active rotating subset of newbie quest area_ids."""
    all_ids = sorted(NEWBIE_QUESTS.keys())
    try:
        from evennia.server.models import ServerConfig
        stored = ServerConfig.objects.conf(QUEST_ROTATION_KEY)
        if isinstance(stored, (list, tuple)) and stored:
            valid = [aid for aid in stored if aid in NEWBIE_QUESTS]
            if valid:
                return set(valid)
    except Exception:
        pass
    return set(rotate_active_quests())


def rotate_active_quests(rng=None, cap=ACTIVE_QUEST_CAP):
    """Rotate which newbie areas currently hold an active quest (not every area at once)."""
    rng = rng or random
    all_ids = sorted(NEWBIE_QUESTS.keys())
    prev = set()
    try:
        from evennia.server.models import ServerConfig
        stored = ServerConfig.objects.conf(QUEST_ROTATION_KEY)
        if isinstance(stored, (list, tuple)):
            prev = set(stored)
    except Exception:
        pass
    fresh = [aid for aid in all_ids if aid not in prev]
    stale = [aid for aid in all_ids if aid in prev]
    rng.shuffle(fresh)
    rng.shuffle(stale)
    chosen = (fresh + stale)[: min(cap, len(all_ids))]
    try:
        from evennia.server.models import ServerConfig
        ServerConfig.objects.conf(QUEST_ROTATION_KEY, value=list(chosen))
    except Exception:
        pass
    return chosen


def is_quest_active_now(area_id):
    return area_id in active_quest_areas()


NEWBIE_QUESTS = {
    "jensid_land": {
        "area_id": "jensid_land",
        "title": "The Unruly Hat",
        "mechanic": "riddle",
        "steps": 2,
        "npc_room": "jl_gate",
        "npc_key": "Grumpy Hatter",
        "npc_aliases": ["hatter", "grumpy hatter"],
        "npc_desc": "A chalk-dusted milliner nursing a lukewarm teacup and a bad riddle.",
        "xp": 180, "coins": 12,
        "intro": (
            'Grumpy Hatter sighs: "My riddle keeps rookies busy. '
            'I show your face, yet have no eyes. What am I? '
            'Just |wsay mirror|n (or your guess) here."'
        ),
        "hint": 'Grumpy Hatter taps his cup: "Say the answer out loud right here. Hint: you shave in front of it."',
        "answer": ["mirror", "a mirror", "looking glass"],
        "complete_text": 'Grumpy Hatter grunts: "Correct. You have at least two working brain cells."',
    },
    "newbie_garden": {
        "area_id": "newbie_garden",
        "title": "Turnip Sabotage",
        "mechanic": "plug_leak",
        "steps": 3,
        "npc_room": "ng_gate",
        "npc_key": "Old Gardener",
        "npc_aliases": ["gardener", "old gardener"],
        "npc_desc": "A mud-kneed gardener glaring at a flooded turnip trench.",
        "xp": 180, "coins": 10,
        "search_room": "ng_barn",
        "action_room": "ng_turnips",
        "item_id": "ng_cork",
        "item_key": "waxed cork",
        "item_aliases": ["cork", "waxed cork"],
        "intro": (
            'Old Gardener mutters: "A pipe burst in the Turnip Rows! '
            'Type |wsearch|n in the barn for my waxed cork, then |wplug pipe|n in the turnip rows."'
        ),
        "hint": 'Old Gardener points north: "Search the barn for a cork, then type |wplug pipe|n in the Turnip Rows."',
        "complete_text": "You jam the waxed cork home. The flooded trench slows to a civil trickle.",
    },
    "newbie_valley": {
        "area_id": "newbie_valley",
        "title": "Count the Sheep",
        "mechanic": "stock_count",
        "steps": 3,
        "npc_room": "nv_mouth",
        "npc_key": "Lazy Shepherd",
        "npc_aliases": ["shepherd", "lazy shepherd"],
        "npc_desc": "A shepherd leaning on a crook, allergic to walking.",
        "xp": 190, "coins": 12,
        "count_rooms": {"nv_clover": 4, "nv_brook": 3},
        "answer": ["7", "seven"],
        "intro": (
            'Lazy Shepherd yawns: "Lost track of my flock. '
            'Type |wsearch|n in Clover Meadow and by the Brook, add them up, then |wsay <number>|n to me."'
        ),
        "hint": 'Lazy Shepherd blinks: "Count the sheep with |wsearch|n in Clover Meadow and Brook, then |wsay|n the total here."',
        "complete_text": 'Lazy Shepherd nods: "Seven! Good, none of them wandered into tax territory."',
    },
    "newbie_forest": {
        "area_id": "newbie_forest",
        "title": "The Grumpy Badger",
        "mechanic": "animal_soothe",
        "steps": 3,
        "npc_room": "nf_edge",
        "npc_key": "Forest Ranger",
        "npc_aliases": ["ranger", "forest ranger"],
        "npc_desc": "A pine-scented ranger nursing a bandaged shin.",
        "xp": 200, "coins": 14,
        "search_room": "nf_clearing",
        "action_room": "nf_bramble",
        "item_id": "nf_honeycomb",
        "item_key": "wild honeycomb",
        "item_aliases": ["honeycomb", "honey", "wild honeycomb"],
        "intro": (
            'Forest Ranger grimaces: "That bramble badger bit my boot. '
            'Type |wsearch|n in Pine Needle Clearing for honeycomb, then |wfeed badger|n in Bramble Bend."'
        ),
        "hint": 'Forest Ranger points: "Find honeycomb in the clearing (|wsearch|n), then |wfeed badger|n in Bramble Bend."',
        "complete_text": "The badger snatches the honeycomb, grunts happily, and stops chewing boots.",
    },
    "newbie_ocean": {
        "area_id": "newbie_ocean",
        "title": "Ahab's Sunken Compass",
        "mechanic": "ahab_underwater",
        "steps": 3,
        "npc_room": "no_shack",
        "npc_key": "Ahab",
        "npc_aliases": ["ahab", "captain ahab", "old ahab"],
        "npc_desc": "A salt-crusted old sea dog squinting at a map. Try |wask ahab story|n.",
        "xp": 250, "coins": 20,
        "search_room": "no_anchor",
        "item_id": "no_compass",
        "item_key": "sunken brass compass",
        "item_aliases": ["compass", "brass compass", "sunken compass"],
        "intro": (
            'Ahab rasps: "Want to dive the reef without drowning? '
            'Type |wask ahab story|n and I will lend you my ring. '
            'Then |wwear ring|n, dive down to the Sunken Anchor, |wsearch|n for my brass compass, and |wgive compass to ahab|n."'
        ),
        "story": (
            'Ahab leans close: "Thirty winters ago a spotted octopus pinched my brass compass right off the anchor. '
            'Take this Ring of Underwater Action. Wear it (|wwear ring|n) or the ocean will fill your lungs. '
            'Go |wocean|n from the pier, |wsearch|n the Sunken Anchor, and bring my compass back!"'
        ),
        "hint": 'Ahab taps his desk: "Wear my ring (|wwear ring|n), go |wocean|n from the pier to Sunken Anchor, |wsearch|n for the compass, and |wgive compass to ahab|n."',
        "complete_text": 'Ahab grins: "My compass! Keep the ring, kid. The guppies will miss you."',
    },
    "strawberry_fields": {
        "area_id": "strawberry_fields",
        "title": "Jam Brewer's Blend",
        "mechanic": "ingredient_brew",
        "steps": 4,
        "npc_room": "sf_path",
        "npc_key": "Jam Brewer",
        "npc_aliases": ["jammer", "brewer", "jam brewer"],
        "npc_desc": "A berry-stained cook stirring an empty copper kettle.",
        "xp": 220, "coins": 15,
        "ingredients": {
            "sf_patch": ("sf_berry", "ripe strawberry", ["strawberry", "berry"]),
            "sf_shed": ("sf_sugar", "bag of sugar", ["sugar", "bag"]),
            "sf_press": ("sf_mint", "fresh mint sprig", ["mint", "sprig"]),
        },
        "intro": (
            'Jam Brewer waves a spoon: "Need 3 things for jam: '
            '|wsearch|n the Berry Patch, the Shed, and the Press, then |wtalk jammer|n to brew it."'
        ),
        "hint": 'Jam Brewer checks the pot: "Search the Patch, Shed, and Press for berry, sugar, and mint, then |wtalk jammer|n."',
        "complete_text": 'Jam Brewer tosses all three in: "Perfection. Even the wasps look jealous."',
    },
    "kobold_village": {
        "area_id": "kobold_village",
        "title": "The Bent Crown",
        "mechanic": "barter_chain",
        "steps": 4,
        "npc_room": "kv_hedge",
        "npc_key": "Kobold Peddler",
        "npc_aliases": ["peddler", "kobold peddler"],
        "npc_desc": "A trench-coated kobold obsessed with dubious trades.",
        "xp": 240, "coins": 18,
        "chain": [
            ("kv_lane", "kv_button", "kv_key", "rusted key", "You trade the shiny button for a rusted key."),
            ("kv_scrap", "kv_key", "kv_crown", "tin crown", "You swap the rusted key for a gloriously bent tin crown."),
        ],
        "start_item": ("kv_button", "shiny button", ["button", "shiny button"]),
        "end_item": "kv_crown",
        "intro": (
            'Kobold Peddler whispers: "Take this shiny button. '
            'Type |wtrade|n in Mud Lane, then |wtrade|n at the Scrap Heap for a tin crown, then |wtalk peddler|n!"'
        ),
        "hint": 'Kobold Peddler rubs his hands: "Type |wtrade|n in Mud Lane, then |wtrade|n at Scrap Heap, then bring the tin crown back."',
        "complete_text": 'Kobold Peddler jams the tin crown on his head: "Royalty at last!"',
    },
    "cat_world": {
        "area_id": "cat_world",
        "title": "Herding the Strays",
        "mechanic": "herding",
        "steps": 3,
        "npc_room": "cw_alley",
        "npc_key": "Cat Keeper",
        "npc_aliases": ["catkeeper", "keeper", "cat keeper"],
        "npc_desc": "A scratch-covered caretaker holding a tin of sardines.",
        "xp": 210, "coins": 14,
        "shoo_rooms": ["cw_tree", "cw_roofs"],
        "intro": (
            'Cat Keeper sighs: "Two stray tabbies wandered off. '
            'Go to the Catnip Tree and Sunlit Roofs, type |wshoo|n in each, then |wtalk keeper|n."'
        ),
        "hint": 'Cat Keeper shakes the tin: "Type |wshoo|n at the Catnip Tree and Sunlit Roofs, then return here."',
        "complete_text": 'Cat Keeper counts noses: "Both strays are back. Miracles really do happen."',
    },
    "circus": {
        "area_id": "circus",
        "title": "The Juggler's Swap",
        "mechanic": "prank_swap",
        "steps": 3,
        "npc_room": "ci_gate",
        "npc_key": "Grinning Clown",
        "npc_aliases": ["clown", "grinning clown"],
        "npc_desc": "A deadpan clown with suspiciously squeaky shoes.",
        "xp": 220, "coins": 15,
        "search_room": "ci_wagons",
        "action_room": "ci_backstage",
        "item_id": "ci_chicken",
        "item_key": "rubber chicken",
        "item_aliases": ["chicken", "rubber chicken"],
        "intro": (
            'Grinning Clown whispers: "The ringmaster is too serious. '
            '|wsearch|n the Wagons for a rubber chicken, then |wswap prop|n Backstage and |wtalk clown|n."'
        ),
        "hint": 'Grinning Clown winks: "Find the rubber chicken in the Wagons (|wsearch|n), then |wswap prop|n Backstage."',
        "complete_text": 'Grinning Clown nods solemnly: "Comedy is a sacred duty. Well done."',
    },
    "troll_cave": {
        "area_id": "troll_cave",
        "title": "Three-Bell Echo",
        "mechanic": "sequence_puzzle",
        "steps": 4,
        "npc_room": "tc_mouth",
        "npc_key": "Echo Hermit",
        "npc_aliases": ["hermit", "echo hermit", "echoer"],
        "npc_desc": "A deafened cave hermit holding a tuning fork.",
        "xp": 250, "coins": 18,
        "action_room": "tc_drip",
        "sequence": ["iron", "brass", "silver"],
        "intro": (
            'Echo Hermit mutters: "Three cave chimes hang in the Dripstone Hall. '
            'Ring them in order: |wring iron|n, |wring brass|n, |wring silver|n to calm the echoes."'
        ),
        "hint": 'Echo Hermit holds up three fingers: "In the Dripstone Hall, type |wring iron|n, then |wring brass|n, then |wring silver|n."',
        "complete_text": "The cavern hums in pure harmony. Even the trolls look briefly civilized.",
    },
    "spider_cave": {
        "area_id": "spider_cave",
        "title": "Trapped Firefly",
        "mechanic": "rescue",
        "steps": 2,
        "npc_room": "sc_arch",
        "npc_key": "Lantern Moth",
        "npc_aliases": ["moth", "lantern moth"],
        "npc_desc": "A nervous talking moth fluttering beside a tiny lantern.",
        "xp": 200, "coins": 12,
        "action_room": "sc_nest",
        "intro": (
            'Lantern Moth squeaks: "My firefly cousin is stuck in a silk cage! '
            'Go to the Silk Nest and type |wcut web|n (or |wfree firefly|n) to rescue him!"'
        ),
        "hint": 'Lantern Moth trembles: "Head to the Silk Nest and type |wcut web|n or |wfree firefly|n."',
        "complete_text": "You slice the silk cage open. The firefly zips free in a bright green arc!",
    },
    "termite_forest": {
        "area_id": "termite_forest",
        "title": "Smoke Out the Mound",
        "mechanic": "smoke_harvest",
        "steps": 3,
        "npc_room": "tf_trail",
        "npc_key": "Resin Forester",
        "npc_aliases": ["forester", "resin forester"],
        "npc_desc": "A soot-smudged forester carrying a tin bee-smoker.",
        "xp": 230, "coins": 16,
        "action_room": "tf_mounds",
        "item_id": "tf_resin",
        "item_key": "amber pine resin",
        "item_aliases": ["resin", "amber resin"],
        "intro": (
            'Resin Forester says: "Termites hoard amber resin in the Mound Clearing. '
            'Type |wsmoke mound|n there to grab it safely, then |wgive resin to forester|n."'
        ),
        "hint": 'Resin Forester taps his smoker: "Go to the Mound Clearing, type |wsmoke mound|n, then bring me the resin."',
        "complete_text": 'Resin Forester pockets the amber: "Not a single sting. Professional work."',
    },
    "fungal_cellar": {
        "area_id": "fungal_cellar",
        "title": "Mystery Vintage",
        "mechanic": "taste_identify",
        "steps": 3,
        "npc_room": "fc_steps",
        "npc_key": "Cellar Master",
        "npc_aliases": ["cellarer", "cellar master", "master"],
        "npc_desc": "A monk squinting at three unlabeled oak casks.",
        "xp": 200, "coins": 14,
        "action_room": "fc_vats",
        "answer": ["elderberry", "elderberry wine"],
        "intro": (
            'Cellar Master sighs: "Slugs ate the cask labels. '
            'Go to Leaking Cask Row, type |wtaste cask|n, then return here and |wsay|n the fruit."'
        ),
        "hint": 'Cellar Master taps his nose: "Type |wtaste cask|n in Leaking Cask Row, then |wsay|n the vintage name here."',
        "complete_text": 'Cellar Master nods: "Elderberry! Still terrible, yet accurately labeled."',
    },
    "clockwork_attic": {
        "area_id": "clockwork_attic",
        "title": "Wind the Great Gear",
        "mechanic": "repair",
        "steps": 3,
        "npc_room": "ca_landing",
        "npc_key": "Brass Tinker",
        "npc_aliases": ["tinker", "brass tinker"],
        "npc_desc": "A goggled watchmaker chewing on a tiny screwdriver.",
        "xp": 210, "coins": 15,
        "search_room": "ca_bench",
        "action_room": "ca_clock",
        "item_id": "ca_spring",
        "item_key": "coiled mainspring",
        "item_aliases": ["spring", "mainspring"],
        "intro": (
            'Brass Tinker groans: "The Great Clock stalled. '
            '|wsearch|n the Watchmaker\'s Bench for a mainspring, then |wrepair clock|n in Great Gear Alcove."'
        ),
        "hint": 'Brass Tinker waves a wrench: "Search the Bench for a mainspring, then type |wrepair clock|n in Great Gear Alcove."',
        "complete_text": "The mainspring snaps into place. The Great Clock ticks back to life with a smug chime.",
    },
    "peat_bog": {
        "area_id": "peat_bog",
        "title": "Apology at the Cairn",
        "mechanic": "ghostly_heirloom",
        "steps": 3,
        "npc_room": "pb_plank",
        "npc_key": "Bog Shade",
        "npc_aliases": ["shade", "bog shade", "ghost"],
        "npc_desc": "A damp, apologetic ghost hovering 10 cm above the planks.",
        "xp": 210, "coins": 14,
        "search_room": "pb_pool",
        "action_room": "pb_cairn",
        "item_id": "pb_locket",
        "item_key": "tarnished locket",
        "item_aliases": ["locket", "tarnished locket"],
        "intro": (
            'Bog Shade whispers: "I dropped my mother\'s locket in Black Peat Pool. '
            '|wsearch|n the pool for it, then |wplace locket|n at the Mossy Bog Cairn."'
        ),
        "hint": 'Bog Shade sniffles: "Type |wsearch|n at Black Peat Pool, then |wplace locket|n at the Mossy Bog Cairn."',
        "complete_text": "You set the locket on the cairn. The bog air warms and the shade bows gratefully.",
    },
    "salt_flats": {
        "area_id": "salt_flats",
        "title": "Dodge the Taxman",
        "mechanic": "smuggle_delivery",
        "steps": 2,
        "npc_room": "sf2_edge",
        "npc_key": "Salt Smuggler",
        "npc_aliases": ["smuggler", "salt smuggler"],
        "npc_desc": "A squinting desert trader cradling a wrapped salt brick.",
        "xp": 200, "coins": 16,
        "target_room": "sf2_cairn",
        "target_npc_key": "Cairn Lookout",
        "target_npc_aliases": ["lookout", "cairn lookout"],
        "item_id": "sf2_brick",
        "item_key": "wrapped salt brick",
        "item_aliases": ["brick", "salt brick"],
        "intro": (
            'Salt Smuggler grins: "Take this untaxed salt brick to my Cairn Lookout '
            'at Smuggler\'s Salt Cairn and type |wgive brick to lookout|n. Ask no questions."'
        ),
        "hint": 'Salt Smuggler squints east: "Deliver the salt brick to the Cairn Lookout at Smuggler\'s Salt Cairn."',
        "complete_text": 'Cairn Lookout hides the brick: "Zero tax paid. A fine day for commerce."',
    },
    "old_orchard": {
        "area_id": "old_orchard",
        "title": "The Stuck Bard",
        "mechanic": "poem_rhyme",
        "steps": 2,
        "npc_room": "oo_stile",
        "npc_key": "Stuck Bard",
        "npc_aliases": ["bard", "stuck bard"],
        "npc_desc": "A lute-strumming poet staring bleakly at a blank parchment.",
        "xp": 180, "coins": 12,
        "answer": ["cider", "apple cider"],
        "intro": (
            'Stuck Bard groans: "Help me finish this terrible couplet! '
            'The wasps grow bold, the trees grow wider, all for a jug of autumn... '
            'Just |wsay|n the rhyming word here."'
        ),
        "hint": 'Stuck Bard strums off-key: "Rhymes with wider, pressed from apples. Just |wsay|n it here."',
        "complete_text": 'Stuck Bard scribbles furiously: "Cider! Dreadful, yet publishable."',
    },
    "mill_creek": {
        "area_id": "mill_creek",
        "title": "Unjam the Millwheel",
        "mechanic": "unjam_lever",
        "steps": 3,
        "npc_room": "mc_bridge",
        "npc_key": "Grumpy Miller",
        "npc_aliases": ["miller", "grumpy miller"],
        "npc_desc": "A flour-dusted miller glaring at a motionless waterwheel.",
        "xp": 210, "coins": 15,
        "search_room": "mc_bank",
        "action_room": "mc_wheel",
        "item_id": "mc_wedge",
        "item_key": "iron pry wedge",
        "item_aliases": ["wedge", "pry wedge"],
        "intro": (
            'Grumpy Miller barks: "Driftwood jammed my wheel! '
            '|wsearch|n Pebble Shallows for my iron wedge, then |wpull lever|n at the Jammed Millwheel."'
        ),
        "hint": 'Grumpy Miller points: "Search Pebble Shallows for the iron wedge, then |wpull lever|n at the Jammed Millwheel."',
        "complete_text": "You wedge the log loose and yank the lever. The millwheel groans and starts turning!",
    },
    "dusty_belfry": {
        "area_id": "dusty_belfry",
        "title": "Scrub the Gargoyle",
        "mechanic": "scrub_graffiti",
        "steps": 3,
        "npc_room": "db_door",
        "npc_key": "Tower Sexton",
        "npc_aliases": ["sexton", "tower sexton"],
        "npc_desc": "An exasperated caretaker holding a bucket of lye soap.",
        "xp": 240, "coins": 18,
        "search_room": "db_nave",
        "action_room": "db_stairs",
        "item_id": "db_rag",
        "item_key": "soapy scrub rag",
        "item_aliases": ["rag", "scrub rag"],
        "intro": (
            'Tower Sexton fumes: "Gremlins scrawled rude runes on the Gargoyle Ledge! '
            '|wsearch|n the Rope Loft for my soapy rag, then |wscrub plaque|n on the ledge."'
        ),
        "hint": 'Tower Sexton points up: "Search the Rope Loft for a soapy rag, then |wscrub plaque|n on Chalk Gargoyle Ledge."',
        "complete_text": "You scrub the cursed graffiti spotless. Even the gargoyles look less embarrassed.",
    },
    "glass_greenhouse": {
        "area_id": "glass_greenhouse",
        "title": "Missing Spectacles",
        "mechanic": "stolen_item",
        "steps": 3,
        "npc_room": "gg_door",
        "npc_key": "Squinting Botanist",
        "npc_aliases": ["botanist", "squinting botanist"],
        "npc_desc": "A near-sighted botanist mistaking a fern for a cat.",
        "xp": 240, "coins": 18,
        "search_room": "gg_dome",
        "item_id": "gg_specs",
        "item_key": "brass spectacles",
        "item_aliases": ["spectacles", "glasses"],
        "intro": (
            'Squinting Botanist blinks: "A mantis stole my brass spectacles! '
            '|wsearch|n the Shattered Glass Dome to recover them, then |wgive spectacles to botanist|n."'
        ),
        "hint": 'Squinting Botanist peers blindly: "Search the Shattered Glass Dome for my spectacles, then give them to me."',
        "complete_text": 'Squinting Botanist puts them on: "Ah! You are an adventurer, not a large radish."',
    },
    "abandoned_bakery": {
        "area_id": "abandoned_bakery",
        "title": "The Matched Boots",
        "mechanic": "match_pair",
        "steps": 3,
        "npc_room": "ab_shop",
        "npc_key": "Barefoot Baker",
        "npc_aliases": ["baker", "barefoot baker"],
        "npc_desc": "A floury baker hopping from one cold foot to the other.",
        "xp": 240, "coins": 18,
        "pair_rooms": {
            "ab_pantry": ("ab_left_boot", "left flour boot", ["left boot", "boot"]),
            "ab_ovens": ("ab_right_boot", "right flour boot", ["right boot", "boot"]),
        },
        "intro": (
            'Barefoot Baker shivers: "Yeast imps hid my boots! '
            '|wsearch|n the Sack Pantry and Cold Brick Ovens for both boots, then |wtalk baker|n."'
        ),
        "hint": 'Barefoot Baker hops: "Search Sack Pantry and Cold Brick Ovens for both boots, then |wtalk baker|n."',
        "complete_text": 'Barefoot Baker pulls both boots on: "Warm toes at last. Keep the change."',
    },
    "bone_quarry": {
        "area_id": "bone_quarry",
        "title": "Clue of the Missing Skull",
        "mechanic": "clue_investigation",
        "steps": 4,
        "npc_room": "bq_rim",
        "npc_key": "Fossil Digger",
        "npc_aliases": ["digger", "fossil digger"],
        "npc_desc": "A chalk-dusted excavator waving a snapped pickaxe.",
        "xp": 260, "coins": 20,
        "clue_rooms": {
            "bq_pit": "You spot white feathers and talon marks beside the empty fossil crate.",
            "bq_ridge": "A cracked chalk skull sits half-pecked beneath a bald vulture roost.",
        },
        "answer": ["vulture", "quarry vulture", "the vulture"],
        "intro": (
            'Fossil Digger snaps: "Someone stole my prize skull! '
            '|wsearch|n the Excavation Pit and Vulture Ridge for clues, then |wsay|n the culprit here."'
        ),
        "hint": 'Fossil Digger scowls: "Search Excavation Pit and Vulture Ridge for clues, then |wsay|n who took it here."',
        "complete_text": 'Fossil Digger shakes his fist skyward: "The vulture! I knew those bald menaces were behind it."',
    },
    "ember_kiln": {
        "area_id": "ember_kiln",
        "title": "Light the Signal Braziers",
        "mechanic": "light_braziers",
        "steps": 4,
        "npc_room": "ek_yard",
        "npc_key": "Kiln Stoker",
        "npc_aliases": ["stoker", "kiln stoker"],
        "npc_desc": "A soot-streaked brickmaker waving a flint striker.",
        "xp": 280, "coins": 22,
        "brazier_rooms": ["ek_yard", "ek_ash", "ek_flue"],
        "intro": (
            'Kiln Stoker grunts: "Three cold braziers need lighting before nightfall. '
            'Type |wlight brazier|n at Brickyard Gate, Ash Heap, and Chimney Flue, then |wtalk stoker|n."'
        ),
        "hint": 'Kiln Stoker points: "Type |wlight brazier|n at Brickyard Gate, Ash Heap, and Chimney Flue, then return to me."',
        "complete_text": 'Kiln Stoker warms his hands: "All three lit. Even the soot imps are behaving."',
    },
    "frost_hollow": {
        "area_id": "frost_hollow",
        "title": "The Pale Cub Bounty",
        "mechanic": "named_bounty",
        "steps": 2,
        "npc_room": "fh_lip",
        "npc_key": "Hollow Hunter",
        "npc_aliases": ["hunter", "hollow hunter"],
        "npc_desc": "A fur-wrapped tracker nursing a frostbitten ear.",
        "xp": 300, "coins": 25,
        "target_mob_id": "glacier_cub",
        "intro": (
            'Hollow Hunter growls: "One grumpy glacier cub in Glacier Cub Den keeps shredding my traps. '
            'Defeat the |wglacier cub|n once, then |wtalk hunter|n to claim the bounty."'
        ),
        "hint": 'Hollow Hunter points down: "Defeat the |wglacier cub|n in Glacier Cub Den, then |wtalk hunter|n."',
        "complete_text": 'Hollow Hunter tosses you a pouch: "Clean kill. My traps live to see another winter."',
    },
}


def ensure_newbie_quests():
    """Idempotently seed all 24 newbie-area quest NPCs (peaceful, non-attackable)."""
    seeded = 0
    for area_id, q in NEWBIE_QUESTS.items():
        room = _find_gnosis_room(q["npc_room"])
        if room is None:
            continue
        tag = "qnpc_" + area_id
        npc = _find_by_tag(tag)
        if npc is None:
            npc = create_object("typeclasses.objects.Object", key=q["npc_key"], location=room)
            npc.tags.add(tag, category=QUEST_TAG_CAT)
        else:
            npc.key = q["npc_key"]
            if npc.location != room:
                npc.location = room
        for a in q.get("npc_aliases", []):
            npc.aliases.add(a)
        npc.db.desc = _wrap36(q["npc_desc"])
        npc.db.is_monster = False
        npc.db.is_peaceful = True
        npc.db.no_attack = True
        npc.db.newbie_quest_area = area_id
        npc.db.newbie_quest_role = "giver"
        npc.locks.add("get:false();puppet:false()")
        seeded += 1

        # Optional secondary NPC (e.g. Salt Flats Cairn Lookout)
        if q.get("target_room") and q.get("target_npc_key"):
            troom = _find_gnosis_room(q["target_room"])
            if troom is not None:
                ttag = "qnpc_target_" + area_id
                tnpc = _find_by_tag(ttag)
                if tnpc is None:
                    tnpc = create_object("typeclasses.objects.Object", key=q["target_npc_key"], location=troom)
                    tnpc.tags.add(ttag, category=QUEST_TAG_CAT)
                else:
                    tnpc.key = q["target_npc_key"]
                    if tnpc.location != troom:
                        tnpc.location = troom
                for a in q.get("target_npc_aliases", []):
                    tnpc.aliases.add(a)
                tnpc.db.desc = _wrap36("A nervous lookout squinting for tax inspectors.")
                tnpc.db.is_monster = False
                tnpc.db.is_peaceful = True
                tnpc.db.no_attack = True
                tnpc.db.newbie_quest_area = area_id
                tnpc.db.newbie_quest_role = "receiver"
                tnpc.locks.add("get:false();puppet:false()")
    return seeded


def try_newbie_quest_talk(caller, target, topic=""):
    """Hook for CmdTalk / CmdAsk when speaking with any of the 24 newbie quest NPCs."""
    area_id = getattr(target.db, "newbie_quest_area", None)
    if not area_id or area_id not in NEWBIE_QUESTS:
        return False
    q = NEWBIE_QUESTS[area_id]
    role = getattr(target.db, "newbie_quest_role", "giver")
    t = (topic or "").strip().lower()

    # Secondary receiver NPC (Salt Flats lookout)
    if role == "receiver":
        if is_quest_done(caller, area_id):
            caller.msg(_wrap36('Cairn Lookout grins: "Brick is stashed. Keep moving."'))
            return True
        brick = _has_quest_item(caller, q["item_id"])
        if brick is not None:
            brick.delete()
            caller.msg(_complete_quest(caller, area_id))
        else:
            caller.msg(_wrap36('Cairn Lookout whispers: "Bring me the salt brick from the Salt Smuggler."'))
        return True

    # Special Ahab story trigger (works even before or after starting!)
    if area_id == "newbie_ocean":
        if "story" in t or "ring" in t or "yarn" in t or "ocean" in t:
            ring, created = create_ahab_ring(caller)
            st = _get_state(caller)
            if not is_quest_done(caller, area_id):
                st[area_id] = {"status": "active", "got_ring": True}
                _save_state(caller, st)
            extra = "\n(You receive: %s. Type |wwear ring|n!)" % ring.key if created else "\n(You already carry Ahab's ring. Type |wwear ring|n!)"
            caller.msg(_wrap36(q["story"] + extra))
            return True
        # Check if returning with compass
        compass = _has_quest_item(caller, q["item_id"])
        if compass is not None and not is_quest_done(caller, area_id):
            compass.delete()
            caller.msg(_complete_quest(caller, area_id))
            return True

    if is_quest_done(caller, area_id):
        caller.msg(_wrap36('|250%s nods: "Already settled that favor. Nothing more for you today."|n' % q["npc_key"]))
        return True

    st = _get_state(caller)
    entry = st.get(area_id)
    # Rotating quests: if this area's quest is not in the current rotation and not already started,
    # the NPC stays visible and declines in character.
    if not entry and not is_quest_active_now(area_id):
        caller.msg(_wrap36('|250%s shakes their head: "All is quiet here today. Nothing I need done right now."|n' % q["npc_key"]))
        return True

    # Check turn-in conditions on talk
    if entry and entry.get("status") == "active":
        mech = q["mechanic"]
        if mech == "ingredient_brew":
            items = [_has_quest_item(caller, spec[0]) for spec in q["ingredients"].values()]
            if all(items):
                for it in items:
                    it.delete()
                caller.msg(_complete_quest(caller, area_id))
                return True
        elif mech == "barter_chain":
            crown = _has_quest_item(caller, q["end_item"])
            if crown is not None:
                crown.delete()
                caller.msg(_complete_quest(caller, area_id))
                return True
        elif mech == "herding":
            if set(entry.get("shooed", [])) >= set(q["shoo_rooms"]):
                caller.msg(_complete_quest(caller, area_id))
                return True
        elif mech == "prank_swap":
            if entry.get("swapped"):
                caller.msg(_complete_quest(caller, area_id))
                return True
        elif mech == "match_pair":
            items = [_has_quest_item(caller, spec[0]) for spec in q["pair_rooms"].values()]
            if all(items):
                for it in items:
                    it.delete()
                caller.msg(_complete_quest(caller, area_id))
                return True
        elif mech == "light_braziers":
            if set(entry.get("lit", [])) >= set(q["brazier_rooms"]):
                caller.msg(_complete_quest(caller, area_id))
                return True
        elif mech == "named_bounty":
            if entry.get("killed"):
                caller.msg(_complete_quest(caller, area_id))
                return True
        caller.msg(_wrap36(q["hint"]))
        return True

    # Start the quest
    st[area_id] = {"status": "active"}
    if q["mechanic"] == "barter_chain":
        iid, ikey, ialiases = q["start_item"]
        _give_quest_item(caller, ikey, iid, ialiases, "A suspiciously shiny brass button.")
    elif q["mechanic"] == "smuggle_delivery":
        _give_quest_item(caller, q["item_key"], q["item_id"], q["item_aliases"], "An untaxed brick of raw salt.")
    _save_state(caller, st)
    caller.msg(_wrap36("|Y[Quest Started: %s]|n\n%s" % (q["title"], q["intro"])))
    return True


def try_newbie_quest_say(caller, speech):
    """Handle riddle, sheep count, vintage, poem rhyme, and clue culprit answers via say."""
    loc = getattr(caller, "location", None)
    if loc is None:
        return False
    area_id = getattr(loc.db, "area_id", None)
    room_id = getattr(loc.db, "room_id", None)
    if not area_id or area_id not in NEWBIE_QUESTS:
        return False
    q = NEWBIE_QUESTS[area_id]
    if q["mechanic"] not in ("riddle", "stock_count", "taste_identify", "poem_rhyme", "clue_investigation"):
        return False
    if room_id != q["npc_room"] or is_quest_done(caller, area_id):
        return False
    clean = (speech or "").strip().lower().strip(".!?,;:\"'")
    if clean in q.get("answer", []):
        caller.msg(_complete_quest(caller, area_id))
        return True
    return False


def try_newbie_quest_give(caller, item, target):
    """Handle giving a quest item to a newbie quest NPC."""
    area_id = getattr(target.db, "newbie_quest_area", None)
    if not area_id or area_id not in NEWBIE_QUESTS:
        return False
    if is_quest_done(caller, area_id):
        return False
    q = NEWBIE_QUESTS[area_id]
    iid = getattr(item.db, "newbie_quest_item_id", None)
    if not iid:
        return False
    if iid == q.get("item_id") or iid == q.get("end_item"):
        item.delete()
        caller.msg(_complete_quest(caller, area_id))
        return True
    return False


def try_newbie_quest_feed(caller, target_q="", item_q=""):
    """Handle feeding the grumpy badger in Newbie Forest."""
    loc = getattr(caller, "location", None)
    if loc is None or getattr(loc.db, "room_id", None) != "nf_bramble":
        return False
    if is_quest_done(caller, "newbie_forest"):
        return False
    if "badger" not in (target_q or "").lower():
        return False
    honey = _has_quest_item(caller, "nf_honeycomb")
    if honey is None:
        caller.msg(_wrap36("You have no wild honeycomb. Type |wsearch|n in Pine Needle Clearing first."))
        return True
    honey.delete()
    caller.msg(_complete_quest(caller, "newbie_forest"))
    return True


def try_newbie_quest_search(caller):
    """Handle searching rooms for quest items, sheep counts, or quarry clues."""
    loc = getattr(caller, "location", None)
    if loc is None:
        return False
    area_id = getattr(loc.db, "area_id", None)
    room_id = getattr(loc.db, "room_id", None)
    if not area_id or area_id not in NEWBIE_QUESTS or is_quest_done(caller, area_id):
        return False
    q = NEWBIE_QUESTS[area_id]
    mech = q["mechanic"]

    # Single-item search quests
    if q.get("search_room") == room_id and q.get("item_id"):
        if _has_quest_item(caller, q["item_id"]) is None:
            _give_quest_item(caller, q["item_key"], q["item_id"], q.get("item_aliases", []))
            caller.msg(_wrap36("|gYou search carefully and find: %s!|n" % q["item_key"]))
            return True

    # Sheep count (Newbie Valley)
    if mech == "stock_count" and room_id in q.get("count_rooms", {}):
        cnt = q["count_rooms"][room_id]
        caller.msg(_wrap36("You count %d fluffy sheep grazing here." % cnt))
        return True

    # Multi-ingredient jam (Strawberry Fields)
    if mech == "ingredient_brew" and room_id in q.get("ingredients", {}):
        iid, ikey, ialiases = q["ingredients"][room_id]
        if _has_quest_item(caller, iid) is None:
            _give_quest_item(caller, ikey, iid, ialiases)
            caller.msg(_wrap36("|gYou gather: %s!|n" % ikey))
            quips = INGREDIENT_QUIPS.get(iid)
            if quips:
                import random as _rnd

                caller.msg(_wrap36(_rnd.choice(quips)))
            return True

    # Matched boots (Abandoned Bakery)
    if mech == "match_pair" and room_id in q.get("pair_rooms", {}):
        iid, ikey, ialiases = q["pair_rooms"][room_id]
        if _has_quest_item(caller, iid) is None:
            _give_quest_item(caller, ikey, iid, ialiases)
            caller.msg(_wrap36("|gYou pull out: %s!|n" % ikey))
            return True

    # Clue investigation (Bone Quarry)
    if mech == "clue_investigation" and room_id in q.get("clue_rooms", {}):
        caller.msg(_wrap36("|c[Clue]|n " + q["clue_rooms"][room_id]))
        return True

    return False


def try_newbie_quest_action(caller, verb, arg=""):
    """Handle specialized quest actions: plug, trade, shoo, swap, ring, cut/free, smoke, taste, repair, place, pull, scrub, light."""
    loc = getattr(caller, "location", None)
    if loc is None:
        return False
    area_id = getattr(loc.db, "area_id", None)
    room_id = getattr(loc.db, "room_id", None)
    if not area_id or area_id not in NEWBIE_QUESTS:
        return False
    if is_quest_done(caller, area_id):
        return False
    q = NEWBIE_QUESTS[area_id]
    v = (verb or "").strip().lower()
    a = (arg or "").strip().lower()
    st = _get_state(caller)
    entry = st.get(area_id) or {"status": "active"}

    # 2. Newbie Garden: plug pipe / use cork
    if area_id == "newbie_garden" and v in ("plug", "use") and room_id == q["action_room"]:
        cork = _has_quest_item(caller, q["item_id"])
        if cork is None:
            caller.msg(_wrap36("You need the waxed cork from the barn first (|wsearch|n in the barn)."))
            return True
        cork.delete()
        caller.msg(_complete_quest(caller, area_id))
        return True

    # 7. Kobold Village: trade chain
    if area_id == "kobold_village" and v == "trade":
        for r_id, need_id, give_id, give_key, msg in q["chain"]:
            if room_id == r_id:
                have = _has_quest_item(caller, need_id)
                if have is None:
                    caller.msg(_wrap36("You do not have what this kobold wants to trade for."))
                    return True
                have.delete()
                _give_quest_item(caller, give_key, give_id, [give_key.split()[-1], give_key])
                caller.msg(_wrap36(msg))
                return True
        caller.msg(_wrap36("Nobody here wants to barter right now."))
        return True

    # 8. Cat World: shoo stray cats
    if area_id == "cat_world" and v == "shoo" and room_id in q["shoo_rooms"]:
        shooed = list(entry.get("shooed", []))
        if room_id not in shooed:
            shooed.append(room_id)
            entry["shooed"] = shooed
            st[area_id] = entry
            _save_state(caller, st)
            caller.msg(_wrap36("You shoo a stray tabby back toward the alley! (%d/2)" % len(shooed)))
        else:
            caller.msg(_wrap36("You already shooed the stray from here."))
        return True

    # 9. Circus: swap prop backstage
    if area_id == "circus" and v == "swap" and room_id == q["action_room"]:
        chicken = _has_quest_item(caller, q["item_id"])
        if chicken is None:
            caller.msg(_wrap36("You need the rubber chicken first (|wsearch|n in the Wagons)."))
            return True
        chicken.delete()
        entry["swapped"] = True
        st[area_id] = entry
        _save_state(caller, st)
        caller.msg(_wrap36("You swap the ringmaster\'s baton for the rubber chicken! Return to the clown."))
        return True

    # 10. Troll Cave: ring iron -> brass -> silver
    if area_id == "troll_cave" and v == "ring" and room_id == q["action_room"]:
        seq = q["sequence"]
        prog = list(entry.get("rings", []))
        chosen = next((bell for bell in seq if bell in a), None)
        if not chosen:
            caller.msg(_wrap36("Ring which chime? Try |wring iron|n, |wring brass|n, or |wring silver|n."))
            return True
        expected = seq[len(prog)]
        if chosen == expected:
            prog.append(chosen)
            entry["rings"] = prog
            st[area_id] = entry
            _save_state(caller, st)
            if prog == seq:
                caller.msg(_complete_quest(caller, area_id))
            else:
                caller.msg(_wrap36("The %s chime rings true! (%d/3)" % (chosen, len(prog))))
        else:
            entry["rings"] = []
            st[area_id] = entry
            _save_state(caller, st)
            caller.msg(_wrap36("A sour clang! The sequence resets. Start with |wring iron|n."))
        return True

    # 11. Spider Cave: cut web / free firefly
    if area_id == "spider_cave" and v in ("cut", "free") and room_id == q["action_room"]:
        caller.msg(_complete_quest(caller, area_id))
        return True

    # 12. Termite Forest: smoke mound
    if area_id == "termite_forest" and v == "smoke" and room_id == q["action_room"]:
        if _has_quest_item(caller, q["item_id"]) is None:
            _give_quest_item(caller, q["item_key"], q["item_id"], q["item_aliases"])
            caller.msg(_wrap36("Puffs of smoke calm the mound! You harvest amber pine resin. Bring it to the forester."))
        else:
            caller.msg(_wrap36("You already carry the amber pine resin."))
        return True

    # 13. Fungal Cellar: taste cask
    if area_id == "fungal_cellar" and v == "taste" and room_id == q["action_room"]:
        caller.msg(_wrap36("You sip all three casks: tart, purple, unmistakably |welderberry|n! Tell the Cellar Master."))
        return True

    # 14. Clockwork Attic: repair clock
    if area_id == "clockwork_attic" and v in ("repair", "wind", "use") and room_id == q["action_room"]:
        spring = _has_quest_item(caller, q["item_id"])
        if spring is None:
            caller.msg(_wrap36("You need a coiled mainspring first (|wsearch|n the Watchmaker\'s Bench)."))
            return True
        spring.delete()
        caller.msg(_complete_quest(caller, area_id))
        return True

    # 15. Peat Bog: place locket
    if area_id == "peat_bog" and v == "place" and room_id == q["action_room"]:
        locket = _has_quest_item(caller, q["item_id"])
        if locket is None:
            caller.msg(_wrap36("You need the tarnished locket first (|wsearch|n Black Peat Pool)."))
            return True
        locket.delete()
        caller.msg(_complete_quest(caller, area_id))
        return True

    # 18. Mill Creek: pull lever
    if area_id == "mill_creek" and v in ("pull", "use") and room_id == q["action_room"]:
        wedge = _has_quest_item(caller, q["item_id"])
        if wedge is None:
            caller.msg(_wrap36("The log is jammed tight! Type |wsearch|n at Pebble Shallows for the iron wedge first."))
            return True
        wedge.delete()
        caller.msg(_complete_quest(caller, area_id))
        return True

    # 19. Dusty Belfry: scrub plaque
    if area_id == "dusty_belfry" and v in ("scrub", "clean", "use") and room_id == q["action_room"]:
        rag = _has_quest_item(caller, q["item_id"])
        if rag is None:
            caller.msg(_wrap36("You need the soapy scrub rag first (|wsearch|n the Rope Loft)."))
            return True
        rag.delete()
        caller.msg(_complete_quest(caller, area_id))
        return True

    # 23. Ember Kiln: light brazier
    if area_id == "ember_kiln" and v == "light" and room_id in q["brazier_rooms"]:
        lit = list(entry.get("lit", []))
        if room_id not in lit:
            lit.append(room_id)
            entry["lit"] = lit
            st[area_id] = entry
            _save_state(caller, st)
            caller.msg(_wrap36("You spark the cold signal brazier! (%d/3 lit)" % len(lit)))
        else:
            caller.msg(_wrap36("This signal brazier is already burning brightly."))
        return True

    return False


def on_mob_killed(killer, target):
    """Track selective named-bounty kills (Frost Hollow glacier cub)."""
    if killer is None or target is None:
        return
    mob_id = getattr(target.db, "monster_id", None)
    if mob_id == "glacier_cub" and not is_quest_done(killer, "frost_hollow"):
        st = _get_state(killer)
        entry = st.get("frost_hollow") or {"status": "active"}
        entry["killed"] = True
        st["frost_hollow"] = entry
        _save_state(killer, st)
        killer.msg(_wrap36("|g[Quest Update]|n Glacier cub defeated! Return to the Hollow Hunter."))


def newbie_quest_log_lines(char):
    """Crisp <= 36-column summary of newbie quests for the 'quests' command."""
    done = get_completed_quests(char)
    lines = ["Newbie Area Quests: %d/24 done" % len(done)]
    loc = getattr(char, "location", None)
    area_id = getattr(loc.db, "area_id", None) if loc else None
    if area_id in NEWBIE_QUESTS:
        q = NEWBIE_QUESTS[area_id]
        status = "DONE" if area_id in done else "OPEN"
        lines.append("Here: %s [%s]" % (q["title"], status))
        if status == "OPEN":
            lines.append("Talk to %s to begin/check." % q["npc_key"])
    return lines

# Quest NPC callouts when a player walks into their room before finishing the quest.
QUEST_CALLOUT_COOLDOWN = 60.0
QUEST_CALLOUTS = (
    "Hey, I need some help. Can you help me?",
    "Oh, a fresh face. I could use a hand, if you have a minute.",
    "Psst. Yes, you. I have a small problem and no one else is listening.",
    "You look capable. I have a job that needs doing.",
    "Excuse me, adventurer. Could you help me with something?",
    "Finally, someone who looks like they might help.",
    "I have a favor to ask, and I promise it is only slightly dangerous.",
    "Wait, don't walk past me. I need help.",
    "Hello there. I have a problem, and you have legs. Let's talk.",
    "Are you the helpful sort? I hope so, because I need help.",
    "I could really use some help today. Interested?",
    "Over here. I have something to ask you.",
    "You arrived just in time. I need a hand.",
    "Got a moment? I have a task for someone brave. Or bored.",
    "Please tell me you are here to help. I have been waiting.",
    "Adventurer! I have a job for you, if you want it.",
    "I need help, and you look less busy than everyone else.",
    "Hold on. Before you go wandering off, can you help me?",
    "A word, please. I have a problem only an adventurer can fix.",
    "Hey! I need some help around here. Want to hear about it?",
    "You seem new. Good. New people still say yes to favors.",
    "I have a task, a reward, and very little patience left. Help me?",
)
_CALLOUT_INDEX = [0]


def _callout_hint_name(npc, q):
    aliases = list(q.get("npc_aliases", []) or [])
    if getattr(npc.db, "newbie_quest_role", "giver") == "receiver":
        aliases = list(q.get("target_npc_aliases", []) or [])
    if aliases:
        return min(aliases, key=len)
    return str(npc.key or "").lower()


def greet_quest_npcs_on_enter(char, room):
    """Have unfinished quest NPCs call out to a player entering their room.

    Skips NPCs whose quest this player already finished, and NPCs that greeted
    this player within the last QUEST_CALLOUT_COOLDOWN seconds.
    """
    if char is None or room is None:
        return 0
    if getattr(char.db, "is_monster", False):
        return 0
    if not char.is_typeclass("typeclasses.characters.Character", exact=False):
        return 0
    greeted = 0
    now = time.time()
    for npc in list(room.contents):
        area_id = getattr(npc.db, "newbie_quest_area", None)
        if not area_id or area_id not in NEWBIE_QUESTS:
            continue
        if is_quest_done(char, area_id):
            continue
        stamp_key = "quest_callout_%s_%s" % (area_id, npc.id)
        last = (char.ndb.quest_callouts or {}).get(stamp_key, 0)
        if now - float(last or 0) < QUEST_CALLOUT_COOLDOWN:
            continue
        stamps = dict(char.ndb.quest_callouts or {})
        stamps[stamp_key] = now
        char.ndb.quest_callouts = stamps
        q = NEWBIE_QUESTS[area_id]
        line = QUEST_CALLOUTS[_CALLOUT_INDEX[0] % len(QUEST_CALLOUTS)]
        _CALLOUT_INDEX[0] += 1
        hint = _callout_hint_name(npc, q)
        char.msg(
            _wrap36('|Y%s says:|n "%s (Type |wask %s help|n)"' % (npc.key, line, hint))
        )
        greeted += 1
    return greeted
