"""
Quests, NPCs, searchable caches, and achievement triggers for The Gossamer Fen.

4 Quests:
  1. The Drowned Toll (Warden Corvus, Warden's Toll Hut)
     Collect 3 Rusted Reedwatch Toll-Keys and 1 brass Marsh Lantern.
     Reward: 25,000 XP, 450 gold, Corvus's Fen-Ward Ring (+2 CON, +2 AC).
  2. Venom and Reed (Herbalist Tamsin, Verge of the Old Toll Hut)
     Collect 4 Mire-Venom Glands and 3 Pale Bog-Orchids.
     Reward: 30,000 XP, 500 gold, Tamsin's Antivenom Charm (+2 CON, +10 HP,
     halves poison bog damage), plus 2 phials of Bog-Moss Antidote.
  3. The Three Shadows of Gossamer (Cartographer Brann, Surveyor's Overlook)
     Slay the Old Druid of the Nature, Mistweaver, and Huge Spidranox.
     Reward: 45,000 XP, 800 gold, Brann's Wayfinder Amulet (+2 WIS, +2 DEX,
     +10 SP, waterwalking, wards against Will-o'-Wisps).
  4. Crown of Silt (Warden Corvus, Warden's Toll Hut)
     Slay Vaelgrath, the Drowned Sovereign and bring back his silt-stained signet.
     Reward: 60,000 XP, 1,500 gold, Sovereign's Fen-Glass Charm (+2 STR, +2 INT,
     +15 HP, +15 SP).

6 Achievements (registered in world/achievements.py):
  - fen_wayfarer
  - wisp_proof
  - classic_trio_slayer
  - bog_breaker
  - drowned_sovereign_bane
  - first_drowned_sovereign (Legendary, Server-First)

Zero em dashes or en dashes.
"""

from __future__ import annotations

import random
from django.db import transaction
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

from world import gossamer_swamp_map as SM

NPC_TAG_CAT = "gossamer_swamp_npc"

NPC_SPECS = {
    "warden_corvus": {
        "key": "Warden Corvus",
        "aliases": ["corvus", "warden", "warden corvus"],
        "room_id": "gs_toll_hut_inside",
        "desc": (
            "A weather-beaten ex-tollkeeper with grey stubble, tarred boots and a "
            "brass spyglass clipped to his belt. He has watched thirty years of "
            "overconfident solo adventurers wade into the fen and come back shorter."
        ),
    },
    "herbalist_tamsin": {
        "key": "Herbalist Tamsin",
        "aliases": ["tamsin", "herbalist", "herbalist tamsin"],
        "room_id": "gs_toll_hut_verge",
        "desc": (
            "A brisk, ink-stained botanist sorting bundles of bog-myrtle and stoppered "
            "phials on a wet crate. She smells strongly of camphor and faintly of "
            "disappointment in local wildlife."
        ),
    },
    "cartographer_brann": {
        "key": "Cartographer Brann",
        "aliases": ["brann", "cartographer", "surveyor", "cartographer brann"],
        "room_id": "gs_causeway_overlook",
        "desc": (
            "A lean mapmaker squinting through damp spectacles at an ancient parchment "
            "of Gossamer Swamp. Three red X marks sit circled in trembling ink."
        ),
    },
}

CLASSIC_TRIO_IDS = ("old_druid_of_nature", "mistweaver", "huge_spidranox")


def ensure_swamp_npcs(room_objs: dict | None = None) -> int:
    """Create or update the 3 Gossamer Fen quest NPCs in their home rooms."""
    created = 0
    with transaction.atomic():
        for slug, spec in NPC_SPECS.items():
            rid = spec["room_id"]
            room = (room_objs or {}).get(rid)
            if room is None:
                found = search_object_by_tag(rid, category="gossamer_swamp_room")
                room = found[0] if found else None
            if room is None:
                continue
            existing = search_object_by_tag(slug, category=NPC_TAG_CAT)
            npc = existing[0] if existing else None
            if npc is None:
                npc = create_object("typeclasses.objects.Object", key=spec["key"], location=room)
                npc.locks.add("get:false()")
                npc.tags.add(slug, category=NPC_TAG_CAT)
                for al in spec["aliases"]:
                    npc.aliases.add(al)
                created += 1
            else:
                if npc.location != room:
                    npc.location = room
            npc.db.desc = spec["desc"]
            npc.db.swamp_npc_id = slug
            npc.db.is_npc = True
    return created


def _npc_id(obj) -> str | None:
    if obj is None:
        return None
    return getattr(obj.db, "swamp_npc_id", None)


def _count_item(char, slug: str) -> list:
    return [o for o in (getattr(char, "contents", []) or []) if getattr(o.db, "swamp_loot_slug", None) == slug]


def _consume_items(char, slug: str, count: int) -> bool:
    items = _count_item(char, slug)
    if len(items) < count:
        return False
    for obj in items[:count]:
        obj.delete()
    return True


def _grant_xp_gold(char, xp: int, gold: int) -> None:
    char.db.xp = int(getattr(char.db, "xp", 0) or 0) + int(xp)
    char.db.gold = int(getattr(char.db, "gold", 0) or 0) + int(gold)


# ---------------------------------------------------------------------------
# Talk & Quest Progression
# ---------------------------------------------------------------------------

def try_talk(caller, target, topic: str = "") -> bool:
    """Handle 'talk <npc>' for Gossamer Fen quest givers. Returns True if handled."""
    nid = _npc_id(target)
    if not nid:
        return False
    from world import gossamer_swamp as gs

    if nid == "warden_corvus":
        signets = _count_item(caller, "silt_stained_signet")
        crown_st = caller.db.quest_swamp_crown
        if signets and crown_st != "complete":
            _consume_items(caller, "silt_stained_signet", 1)
            caller.db.quest_swamp_crown = "complete"
            from world.quest_tp import award_quest
            award_quest(caller, "swamp_crown_of_silt", "major")
            _grant_xp_gold(caller, 60000, 1500)
            reward = gs.spawn_swamp_item("sovereign_fenglass_charm", caller)
            caller.msg(
                "Warden Corvus turns Vaelgrath's silt-stained signet over in his scarred palms "
                "and lets out a long breath. \"Well. Either the Drowned Sovereign is finally down "
                "or you picked the pockets of a very angry corpse. Either way, the southeast coast "
                "owes your party a drink.\"\n"
                "|c[Quest Complete: Crown of Silt]|n You gain 60,000 XP, |y1,500 gold|n, and %s."
                % (reward.key if reward else "Sovereign's Fen-Glass Charm")
            )
            return True

        toll_st = caller.db.quest_swamp_toll
        if toll_st != "complete":
            keys = _count_item(caller, "rusted_toll_key")
            lanterns = _count_item(caller, "marsh_lantern")
            if toll_st == "active" and len(keys) >= 3 and len(lanterns) >= 1:
                _consume_items(caller, "rusted_toll_key", 3)
                caller.db.quest_swamp_toll = "complete"
                from world.quest_tp import award_quest
                award_quest(caller, "swamp_drowned_toll", "major")
                _grant_xp_gold(caller, 25000, 450)
                reward = gs.spawn_swamp_item("corvus_fenward_ring", caller)
                caller.msg(
                    "Warden Corvus pockets the three rusted toll-keys and nods approvingly at your "
                    "brass Marsh Lantern. \"Keep the lantern. You will need it in the Lantern Fen "
                    "unless you enjoy walking in circles. Take this ring for the trouble.\"\n"
                    "|c[Quest Complete: The Drowned Toll]|n You gain 25,000 XP, |y450 gold|n, and %s."
                    % (reward.key if reward else "Corvus's Fen-Ward Ring")
                )
                if crown_st is None:
                    caller.db.quest_swamp_crown = "active"
                    caller.msg(
                        "Corvus leans over his map. \"One more thing. Beneath the Drowned Shrine to "
                        "the far east sits Vaelgrath, the Drowned Sovereign. Bring a full party, put "
                        "him down, and bring me his silt-stained signet.\"\n"
                        "|c[Quest Started: Crown of Silt]|n"
                    )
                return True
            if toll_st is None:
                caller.db.quest_swamp_toll = "active"
                if crown_st is None:
                    caller.db.quest_swamp_crown = "active"
                caller.msg(
                    "Warden Corvus eyes your boots. \"If you walked out here alone at level fifteen, "
                    "save us both some paperwork and fetch two friends first. If you have a party, "
                    "I have two jobs.\"\n"
                    "\"First: Reedwatch sank thirty years back. Bring me 3 rusted toll-keys from the "
                    "Drowned Watchmen or Peat Wights there, and recover a brass Marsh Lantern from "
                    "the Sunken Bell-Gable (search there).\"\n"
                    "\"Second: deep beneath the Drowned Shrine waits Vaelgrath, the Drowned Sovereign. "
                    "Slay him and bring back his silt-stained signet.\"\n"
                    "|c[Quests Started: The Drowned Toll, Crown of Silt]|n"
                )
                return True
            caller.msg(
                "Warden Corvus taps the map. \"Still need 3 rusted toll-keys (%d/3) and a brass "
                "Marsh Lantern (%d/1, try searching the Sunken Bell-Gable in Reedwatch). And if "
                "your party is feeling brave, Vaelgrath waits beneath the Drowned Shrine.\""
                % (len(keys), min(1, len(lanterns)))
            )
            return True

        if crown_st != "complete":
            caller.db.quest_swamp_crown = "active"
            caller.msg(
                "Warden Corvus points far east on his chart. \"Vaelgrath, the Drowned Sovereign, "
                "sits on the Silt Throne beneath the Drowned Shrine. Bring me his silt-stained "
                "signet once your party finishes him.\""
            )
            return True
        caller.msg(
            "Warden Corvus raises a tin mug. \"The beacon holds and the Silt Throne is empty. "
            "Not bad work for a wet Tuesday.\""
        )
        return True

    if nid == "herbalist_tamsin":
        st = caller.db.quest_swamp_venom
        if st == "complete":
            caller.msg(
                "Herbalist Tamsin taps a cork into a green phial. \"The antivenom batch is holding "
                "the poison bog back from the ridge. Keep that charm in your pack.\""
            )
            return True
        glands = _count_item(caller, "mire_venom_gland")
        orchids = _count_item(caller, "pale_bog_orchid")
        if st == "active" and len(glands) >= 4 and len(orchids) >= 3:
            _consume_items(caller, "mire_venom_gland", 4)
            _consume_items(caller, "pale_bog_orchid", 3)
            caller.db.quest_swamp_venom = "complete"
            from world.quest_tp import award_quest
            award_quest(caller, "swamp_venom_and_reed", "major")
            _grant_xp_gold(caller, 30000, 500)
            charm = gs.spawn_swamp_item("tamsin_antivenom_charm", caller)
            gs.spawn_swamp_item("bog_moss_antidote", caller)
            gs.spawn_swamp_item("bog_moss_antidote", caller)
            caller.msg(
                "Herbalist Tamsin inspects the venom glands and orchids with genuine delight. "
                "\"Intact sacs and fresh petals! You actually listened. Take this charm, keep it "
                "in your bag, and the poison bogs will only half-ruin your afternoon.\"\n"
                "|c[Quest Complete: Venom and Reed]|n You gain 30,000 XP, |y500 gold|n, %s, and 2 phials of Bog-Moss Antidote."
                % (charm.key if charm else "Tamsin's Antivenom Charm")
            )
            return True
        if st is None:
            caller.db.quest_swamp_venom = "active"
            caller.msg(
                "Herbalist Tamsin peers up from her crate. \"The sour bogs are creeping closer to "
                "dry land every month. Bring me 4 mire-venom glands from Silt Creepers or Spidranox "
                "and 3 pale bog-orchids (search the moss shelves, orchid hummock, or take them off "
                "the Old Druid and Mistweaver). I will make it worth your pack space.\"\n"
                "|c[Quest Started: Venom and Reed]|n"
            )
            return True
        caller.msg(
            "Herbalist Tamsin checks her ledger. \"I still need 4 mire-venom glands (%d/4) and "
            "3 pale bog-orchids (%d/3).\"" % (len(glands), len(orchids))
        )
        return True

    if nid == "cartographer_brann":
        st = caller.db.quest_swamp_shadows
        if st == "complete":
            caller.msg(
                "Cartographer Brann admires his newly inked map. \"All three old terrors of "
                "Gossamer accounted for. Carry that Wayfinder Amulet in the Lantern Fen and the "
                "wisps can go bother someone else.\""
            )
            return True
        slain = set(caller.db.quest_swamp_trio_slain or [])
        if st == "active" and all(m in slain for m in CLASSIC_TRIO_IDS):
            caller.db.quest_swamp_shadows = "complete"
            from world.quest_tp import award_quest
            award_quest(caller, "swamp_three_shadows", "major")
            _grant_xp_gold(caller, 45000, 800)
            amulet = gs.spawn_swamp_item("brann_wayfinder_amulet", caller)
            caller.msg(
                "Cartographer Brann crosses off the third red X with a flourish. \"The Old Druid, "
                "the Mistweaver, and the Huge Spidranox, all put to rest. My survey is finally "
                "fit to print. Take my Wayfinder Amulet.\"\n"
                "|c[Quest Complete: The Three Shadows of Gossamer]|n You gain 45,000 XP, |y800 gold|n, and %s."
                % (amulet.key if amulet else "Brann's Wayfinder Amulet")
            )
            return True
        if st is None:
            caller.db.quest_swamp_shadows = "active"
            caller.msg(
                "Cartographer Brann unrolls a damp parchment. \"This old map of Gossamer Swamp "
                "marks three infamous terrors in the deep core: the Old Druid of the Nature, "
                "the Mistweaver, and the Huge Spidranox. Clear all three with your party and "
                "report back so I can finish my survey.\"\n"
                "|c[Quest Started: The Three Shadows of Gossamer]|n"
            )
            return True
        missing = [
            m.replace("_", " ").title() for m in CLASSIC_TRIO_IDS if m not in slain
        ]
        caller.msg(
            "Cartographer Brann adjusts his spectacles. \"Still unmarked on my survey: %s. "
            "Look east past the Peat Hummocks into the Gossamer Core.\"" % ", ".join(missing)
        )
        return True

    return False


def try_give(caller, item, target) -> bool:
    """Allow players to hand quest items directly to Gossamer Fen NPCs."""
    nid = _npc_id(target)
    if not nid:
        return False
    slug = getattr(item.db, "swamp_loot_slug", None)
    if not slug:
        return False
    if nid == "warden_corvus" and slug in ("rusted_toll_key", "marsh_lantern", "silt_stained_signet"):
        return try_talk(caller, target, topic="turnin")
    if nid == "herbalist_tamsin" and slug in ("mire_venom_gland", "pale_bog_orchid"):
        return try_talk(caller, target, topic="turnin")
    return False


def try_search(caller) -> bool:
    """Handle 'search' in Gossamer Fen rooms with searchable caches or orchids."""
    room = getattr(caller, "location", None)
    if not room or getattr(room.db, "area_id", None) != SM.AREA_ID:
        return False
    kind = getattr(room.db, "swamp_searchable", "") or ""
    if not kind:
        return False
    from world import gossamer_swamp as gs

    found_set = set(caller.db.swamp_searched_rooms or [])
    rid = getattr(room.db, "room_id", room.key)
    if rid in found_set and kind not in ("bog_orchid", "marsh_lantern"):
        caller.msg("You poke through the reeds and mud, but you already cleared this cache.")
        return True

    if kind == "marsh_lantern":
        if _count_item(caller, "marsh_lantern"):
            caller.msg("You already carry a brass Marsh Lantern.")
            return True
        item = gs.spawn_swamp_item("marsh_lantern", caller)
        caller.msg(
            "You climb the crooked bell-ladder and lift %s from its dry iron hook."
            % (item.key if item else "a brass Marsh Lantern")
        )
        return True

    if kind == "bog_orchid":
        if rid in found_set:
            caller.msg("You already harvested the pale bog-orchids growing on this hummock.")
            return True
        found_set.add(rid)
        caller.db.swamp_searched_rooms = sorted(found_set)
        item = gs.spawn_swamp_item("pale_bog_orchid", caller)
        caller.msg("Parting the wet sphagnum moss, you carefully cut %s." % item.key)
        return True

    found_set.add(rid)
    caller.db.swamp_searched_rooms = sorted(found_set)
    if kind == "sovereign_hoard":
        gold = random.randint(250, 420)
        caller.db.gold = int(getattr(caller.db, "gold", 0) or 0) + gold
        slug = random.choice(["cypress_heart_charm", "mist_thread_charm", "spidranox_fang_charm", "silt_gold_torque"])
        item = gs.spawn_swamp_item(slug, caller)
        caller.msg(
            "You pry open the dry stone coffer in the Drowned Treasury and recover "
            "|y%d gold|n and |c%s|n!" % (gold, item.key)
        )
        return True

    gold = random.randint(60, 140)
    caller.db.gold = int(getattr(caller.db, "gold", 0) or 0) + gold
    slug = random.choice([
        "bog_amber_charm", "wisp_glass_charm", "leech_tooth_charm",
        "mire_silver_ring", "bog_moss_antidote",
    ])
    item = gs.spawn_swamp_item(slug, caller)
    caller.msg(
        "You rummage through the hidden cache and pull out |y%d gold|n and %s."
        % (gold, item.key)
    )
    return True


# ---------------------------------------------------------------------------
# Achievements & Kill Hooks
# ---------------------------------------------------------------------------

def on_region_visited(char, region: str) -> None:
    if not region or region not in SM.REGIONS:
        return
    seen = set(char.db.swamp_regions_visited or [])
    if region in seen:
        return
    seen.add(region)
    char.db.swamp_regions_visited = sorted(seen)
    if len(seen) >= len(SM.REGIONS):
        try:
            from world import achievements
            achievements.award(char, "fen_wayfarer")
        except Exception:
            pass


def on_swamp_mob_killed(char, target) -> None:
    if char is None or target is None:
        return
    mob_id = getattr(target.db, "swamp_mob_id", None)
    if not mob_id:
        return
    try:
        from world import achievements
    except Exception:
        achievements = None

    if mob_id in CLASSIC_TRIO_IDS:
        slain = set(char.db.quest_swamp_trio_slain or [])
        if mob_id not in slain:
            slain.add(mob_id)
            char.db.quest_swamp_trio_slain = sorted(slain)
            if char.db.quest_swamp_shadows == "active":
                char.msg(
                    "[Quest: The Three Shadows of Gossamer] %s recorded (%d/3)."
                    % (target.key, len(slain))
                )
        if all(m in slain for m in CLASSIC_TRIO_IDS) and achievements:
            achievements.award(char, "classic_trio_slayer")

    if mob_id == "fen_will_o_wisp":
        cnt = int(getattr(char.db, "swamp_wisps_slain", 0) or 0) + 1
        char.db.swamp_wisps_slain = cnt
        if cnt >= 10 and achievements:
            achievements.award(char, "wisp_proof")

    if mob_id == "mire_lurker" and getattr(char.ndb, "swamp_was_dragged_by", None) == target.id:
        char.ndb.swamp_was_dragged_by = None
        if achievements:
            achievements.award(char, "bog_breaker")

    if mob_id == "vaelgrath_drowned_sovereign" and achievements:
        achievements.award(char, "drowned_sovereign_bane")
        if achievements.claim_server_first("first_drowned_sovereign", char):
            achievements.award(char, "first_drowned_sovereign")


def quest_log_lines(char) -> list[str]:
    """Return formatted Gossamer Fen quest lines for the 'quests' command."""
    lines = []
    entries = [
        ("The Drowned Toll", char.db.quest_swamp_toll,
         "Bring 3 rusted toll-keys and a brass Marsh Lantern to Warden Corvus."),
        ("Venom and Reed", char.db.quest_swamp_venom,
         "Bring 4 mire-venom glands and 3 pale bog-orchids to Herbalist Tamsin."),
        ("The Three Shadows of Gossamer", char.db.quest_swamp_shadows,
         "Slay Old Druid of the Nature, Mistweaver, and Huge Spidranox for Cartographer Brann."),
        ("Crown of Silt", char.db.quest_swamp_crown,
         "Slay Vaelgrath, the Drowned Sovereign and bring his signet to Warden Corvus."),
    ]
    active_any = any(st is not None for _, st, _ in entries)
    if not active_any:
        return []
    lines.append("")
    lines.append("The Gossamer Fen")
    for title, st, summary in entries:
        if st is None:
            continue
        mark = "x" if st == "complete" else " "
        lines.append("  [%s] %s (%s): %s" % (mark, title, st, summary))
    return lines
