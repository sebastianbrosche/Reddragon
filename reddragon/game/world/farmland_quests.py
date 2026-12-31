"""
Four plot-line quests for The Long Fields Farmland (levels 10 to 20):

  1. The Missing Prize Ram     (Farmer Bramwell, Farmhouse Porch)
  2. Clear the Goblin Warren   (Farmer Bramwell, Farmhouse Porch)
  3. The Cursed Furrow         (Hilda Bramwell, Farmhouse Kitchen)
  4. The Iron-Shod Stallion    (Old Stablehand Joric, Great Horse Barn Gate)

Integrates cleanly with talk/ask (commands/quests.py), quests log (world/quests.py),
and combat kills (world/combat.py).
"""

from __future__ import annotations

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

FARMLAND_NPC_TAG_CAT = "farmland_npc"

QUEST_NPCS = {
    "farmer_bramwell": {
        "key": "Farmer Bramwell",
        "aliases": ["bramwell", "farmer", "farmer bramwell"],
        "room_key": "farm_porch",
        "desc": (
            "Farmer Bramwell is a sun-leathered yeoman with forearms like fence posts and the "
            "weary expression of a man who has chased three generations of goblins out of his "
            "henhouse. A crooked pitchfork leans against the porch rail within easy reach. "
            "Try 'talk bramwell' to hear what troubles the farm."
        ),
    },
    "hilda_bramwell": {
        "key": "Hilda Bramwell",
        "aliases": ["hilda", "hilda bramwell", "baker", "cook"],
        "room_key": "farm_kitchen",
        "desc": (
            "Hilda Bramwell stands beside a cast-iron stove that throws heat across the whole "
            "kitchen. Flour dusts her apron, a butcher's cleaver rests neatly on the chopping "
            "block, and her sharp eyes miss nothing. She glances often toward the frosted west "
            "window. Try 'talk hilda' to ask about the western fields."
        ),
    },
    "stablehand_joric": {
        "key": "Old Stablehand Joric",
        "aliases": ["joric", "stablehand", "old joric", "old stablehand joric"],
        "room_key": "farm_horse_gate",
        "desc": (
            "Old Stablehand Joric leans on the split-rail gate overlooking the Great Horse "
            "Pastures, chewing a length of sweet clover. His knuckles are scarred from forty "
            "years of shoeing bad-tempered stallions. Try 'talk joric' to hear about the pastures."
        ),
    },
    "prize_ram_barnaby": {
        "key": "Barnaby the Prize Ram",
        "aliases": ["barnaby", "prize ram", "ram", "merino ram"],
        "room_key": "warren_livestock_pen",
        "desc": (
            "A massive, curled-horn merino ram with a fleece thick enough to stop a dagger. "
            "Goblins have tethered him to an iron stake with frayed hemp rope, and he is "
            "staring at his captors with pure, unhurried malice. Try 'talk barnaby' to untie him."
        ),
    },
}

GOBLIN_KILL_TARGET = 6
BLIGHT_KILL_TARGET = 5
HORSE_KILL_TARGET = 10


def _award_xp_and_gold(char, xp: int, gold: int) -> None:
    char.db.xp = int(getattr(char.db, "xp", 0) or 0) + int(xp)
    char.db.gold = int(getattr(char.db, "gold", 0) or 0) + int(gold)


def _give_reward_item(char, item_id: str):
    from world.farmland_loot import create_farm_magic_item
    return create_farm_magic_item(item_id, location=char)


def ensure_quest_npcs(room_map: dict) -> int:
    """Idempotently place the 4 farmland quest NPCs in their rooms."""
    created = 0
    for npc_id, spec in QUEST_NPCS.items():
        room = room_map.get(spec["room_key"])
        if room is None:
            continue
        existing = search_object_by_tag(npc_id, category=FARMLAND_NPC_TAG_CAT)
        npc = existing[0] if existing else None
        if npc is None:
            npc = create_object("typeclasses.objects.Object", key=spec["key"], location=room)
            npc.tags.add(npc_id, category=FARMLAND_NPC_TAG_CAT)
            created += 1
        else:
            npc.key = spec["key"]
            if npc.location != room:
                npc.move_to(room, quiet=True)
        for alias in spec["aliases"]:
            npc.aliases.add(alias)
        npc.db.desc = spec["desc"]
        npc.db.farmland_npc_id = npc_id
        npc.db.is_quest_npc = True
        npc.locks.add("get:false()")
    return created


def _npc_id(target) -> str | None:
    if target is None or not hasattr(target, "db"):
        return None
    nid = getattr(target.db, "farmland_npc_id", None)
    if nid in QUEST_NPCS:
        return nid
    return None


def try_farmland_talk(caller, target, topic: str = "") -> bool:
    """Handle 'talk <npc>' for farmland quest givers. Returns True if handled."""
    nid = _npc_id(target)
    if not nid:
        return False

    if nid == "prize_ram_barnaby":
        _talk_barnaby(caller)
        return True
    if nid == "farmer_bramwell":
        _talk_bramwell(caller, topic)
        return True
    if nid == "hilda_bramwell":
        _talk_hilda(caller)
        return True
    if nid == "stablehand_joric":
        _talk_joric(caller)
        return True
    return False


def _talk_barnaby(caller) -> None:
    st = caller.attributes.get("quest_farm_ram_status")
    if st == "complete":
        caller.msg(
            "Barnaby gives you an approving head-butt to the shin and goes back to chewing a "
            "goblin's stolen bootlace."
        )
        return
    if st != "active":
        caller.msg(
            "Barnaby the Prize Ram glares at his hemp tether and stomps a hoof. Someone at the "
            "farmhouse porch is probably missing him. Try speaking with Farmer Bramwell first."
        )
        return
    if caller.attributes.get("quest_farm_ram_rescued"):
        caller.msg(
            "You already loosened Barnaby's tether and pointed him up the culvert toward the "
            "farmhouse. Return to Farmer Bramwell on the Farmhouse Porch for your reward."
        )
        return
    caller.db.quest_farm_ram_rescued = True
    caller.msg(
        "You saw through the frayed hemp tether and give Barnaby a nudge toward the eastern "
        "culvert. The prize ram snorts, bowls over an empty bucket, and trots briskly back "
        "toward the farmstead. Return to Farmer Bramwell on the Farmhouse Porch."
    )


def _talk_bramwell(caller, topic: str = "") -> None:
    ram_st = caller.attributes.get("quest_farm_ram_status")
    war_st = caller.attributes.get("quest_farm_warren_status")
    t = (topic or "").lower()

    if ram_st == "active" and caller.attributes.get("quest_farm_ram_rescued"):
        caller.db.quest_farm_ram_status = "complete"
        from world.quest_tp import award_quest
        award_quest(caller, "farm_missing_ram", "standard")
        _award_xp_and_gold(caller, 8000, 150)
        item = _give_reward_item(caller, "bramwell_fleece_charm")
        caller.msg(
            "Farmer Bramwell squints across the yard where Barnaby is already bullying the "
            "geese. \"There he is. Stubborn bastard. You did right by us, friend. Take this "
            "coin and a charm woven from his best clip.\"\n"
            "Quest complete: The Missing Prize Ram (+8,000 XP, +150 gold, %s)."
            % (item.key if item else "Bramwell's Fleece-Lined Charm")
        )
        return

    if war_st == "active":
        kills = int(caller.attributes.get("quest_farm_goblin_kills") or 0)
        boss = bool(caller.attributes.get("quest_farm_warboss_slain"))
        if kills >= GOBLIN_KILL_TARGET and boss:
            caller.db.quest_farm_warren_status = "complete"
            from world.quest_tp import award_quest
            award_quest(caller, "farm_goblin_warren", "standard")
            _award_xp_and_gold(caller, 18000, 350)
            item = _give_reward_item(caller, "signet_of_the_long_fields")
            caller.msg(
                "Farmer Bramwell lowers his pitchfork and lets out a long breath. \"Grubsnout "
                "dead and his raiders scattered. First quiet night we will have in a month. "
                "Wear this signet, you earned every gram of it.\"\n"
                "Quest complete: Clear the Goblin Warren (+18,000 XP, +350 gold, %s)."
                % (item.key if item else "Signet of the Long Fields")
            )
            return

    if ram_st is None and "goblin" not in t and "warren" not in t:
        caller.db.quest_farm_ram_status = "active"
        caller.db.quest_farm_ram_rescued = False
        caller.msg(
            "Farmer Bramwell jerks a thumb toward the broken sheepfold gate. \"My prize merino "
            "ram, Barnaby, vanished in last night's rain. Wool snagged all the way to the Great "
            "Hay Barn and straight down a chewed trapdoor under the back stall. Those goblins "
            "have him penned underground. Bring a friend if you need to, untie Barnaby, and "
            "come back here.\"\n"
            "Quest started: The Missing Prize Ram."
        )
        return

    if war_st is None:
        caller.db.quest_farm_warren_status = "active"
        caller.db.quest_farm_goblin_kills = 0
        caller.db.quest_farm_warboss_slain = False
        caller.msg(
            "Farmer Bramwell spits into the dust. \"Goblins dug a whole warren beneath the "
            "Great Hay Barn and out to the east ditch. They are tough little brutes, meant "
            "for a party, not a lone farmhand. Thin out %d of their raiders and put down "
            "Warboss Grubsnout in his Snatch-Hall, and I will hand over the farm's old signet.\"\n"
            "Quest started: Clear the Goblin Warren." % GOBLIN_KILL_TARGET
        )
        return

    lines = ["Farmer Bramwell leans on his pitchfork."]
    if ram_st == "active":
        lines.append(
            "\"Barnaby is still down in the Sunken Goblin Warren under the Great Hay Barn. "
            "Find the livestock pen and talk to him to cut him loose.\""
        )
    if war_st == "active":
        kills = int(caller.attributes.get("quest_farm_goblin_kills") or 0)
        boss = bool(caller.attributes.get("quest_farm_warboss_slain"))
        lines.append(
            "\"Warren tally: %d/%d raiding goblins slain, Warboss Grubsnout %s.\""
            % (min(kills, GOBLIN_KILL_TARGET), GOBLIN_KILL_TARGET, "slain" if boss else "still alive")
        )
    if ram_st == "complete" and war_st == "complete":
        lines.append(
            "\"Fields are yours to hunt whenever you like. If you want bigger work, check with "
            "Hilda in the kitchen or Old Joric down at the Horse Barn gate.\""
        )
    caller.msg("\n".join(lines))


def _talk_hilda(caller) -> None:
    st = caller.attributes.get("quest_farm_cursed_status")
    if st == "complete":
        caller.msg(
            "Hilda Bramwell nods toward the west window. \"The frost is already backing off the "
            "west acre. Good work. Keep that hearthstone amulet close.\""
        )
        return
    if st is None:
        caller.db.quest_farm_cursed_status = "active"
        caller.db.quest_farm_blight_kills = 0
        caller.db.quest_farm_reaper_slain = False
        caller.msg(
            "Hilda Bramwell wipes flour from her hands and points west. \"Three nights ago the "
            "old boundary stone in the west acre toppled over, and every furrow out there turned "
            "hard as winter iron. Crows, scarecrows, and worse are stalking the corn shocks. "
            "Put down %d blighted things in the Cursed Furrow and end whatever calls itself "
            "The Hollow Reaper by the toppled stone.\"\n"
            "Quest started: The Cursed Furrow." % BLIGHT_KILL_TARGET
        )
        return
    kills = int(caller.attributes.get("quest_farm_blight_kills") or 0)
    boss = bool(caller.attributes.get("quest_farm_reaper_slain"))
    if kills >= BLIGHT_KILL_TARGET and boss:
        caller.db.quest_farm_cursed_status = "complete"
        from world.quest_tp import award_quest
        award_quest(caller, "farm_cursed_furrow", "standard")
        _award_xp_and_gold(caller, 15000, 280)
        item = _give_reward_item(caller, "hilda_hearthstone_amulet")
        caller.msg(
            "Hilda Bramwell sets her cleaver down with a crisp thud. \"Thought I felt the "
            "kitchen warm up ten minutes ago. You broke whatever was sitting on that stone. "
            "Here, take my hearthstone amulet and a fair purse.\"\n"
            "Quest complete: The Cursed Furrow (+15,000 XP, +280 gold, %s)."
            % (item.key if item else "Hilda's Hearthstone Amulet")
        )
        return
    caller.msg(
        "Hilda Bramwell checks the kettle. \"The west acre is still frozen. Progress: "
        "%d/%d blighted foes slain, The Hollow Reaper %s.\""
        % (min(kills, BLIGHT_KILL_TARGET), BLIGHT_KILL_TARGET, "banished" if boss else "still loose")
    )


def _talk_joric(caller) -> None:
    st = caller.attributes.get("quest_farm_stallion_status")
    if st == "complete":
        caller.msg(
            "Old Stablehand Joric tips his cap. \"Pastures are quieter since you humbled "
            "Thunderhoof. Plenty of mares and geldings left out there if you want the exercise.\""
        )
        return
    if st is None:
        caller.db.quest_farm_stallion_status = "active"
        caller.db.quest_farm_horse_kills = 0
        caller.db.quest_farm_thunderhoof_slain = False
        caller.msg(
            "Old Stablehand Joric grins around his stem of clover. \"Forty paddocks of half-wild "
            "horses out past this gate, all fat on spilled oats and itching to kick somebody's "
            "ribs in. A level fifteen fighter can take them one by one. Thin out %d pasture "
            "horses and prove yourself against Old Thunderhoof in the Iron-Shod Corral to the "
            "east, and I will give you my luckiest horseshoe charm.\"\n"
            "Quest started: The Iron-Shod Stallion." % HORSE_KILL_TARGET
        )
        return
    kills = int(caller.attributes.get("quest_farm_horse_kills") or 0)
    boss = bool(caller.attributes.get("quest_farm_thunderhoof_slain"))
    if kills >= HORSE_KILL_TARGET and boss:
        caller.db.quest_farm_stallion_status = "complete"
        from world.quest_tp import award_quest
        award_quest(caller, "farm_iron_shod_stallion", "standard")
        _award_xp_and_gold(caller, 16000, 300)
        item = _give_reward_item(caller, "horseshoe_luck_charm")
        caller.msg(
            "Old Stablehand Joric lets out a low whistle. \"You actually dropped Thunderhoof. "
            "Half the stable boys bet against you. Here is your coin and my best iron charm.\"\n"
            "Quest complete: The Iron-Shod Stallion (+16,000 XP, +300 gold, %s)."
            % (item.key if item else "Joric's Horseshoe Luck Charm")
        )
        return
    caller.msg(
        "Old Stablehand Joric squints out over the fences. \"Not done yet. Pasture tally: "
        "%d/%d horses culled, Old Thunderhoof %s.\""
        % (min(kills, HORSE_KILL_TARGET), HORSE_KILL_TARGET, "beaten" if boss else "still reigning in the Iron-Shod Corral")
    )


def on_mob_killed(char, monster) -> None:
    """Update active farmland quests and farmland achievements when a farmland mob dies."""
    if char is None or monster is None or not hasattr(monster, "db"):
        return
    if getattr(monster.db, "area_id", None) != "farmland":
        return

    mob_id = str(getattr(monster.db, "farm_mob_id", "") or "")
    family = str(getattr(monster.db, "farm_family", "") or "")

    if char.attributes.get("quest_farm_warren_status") == "active":
        if family == "goblin":
            k = int(char.attributes.get("quest_farm_goblin_kills") or 0) + 1
            char.db.quest_farm_goblin_kills = k
            if k == GOBLIN_KILL_TARGET:
                char.msg("Quest update: you have slain enough raiding goblins for Farmer Bramwell.")
        if mob_id == "warboss_grubsnout":
            char.db.quest_farm_warboss_slain = True
            char.msg("Quest update: Warboss Grubsnout has fallen. Return to Farmer Bramwell.")

    if char.attributes.get("quest_farm_cursed_status") == "active":
        if family == "blight":
            k = int(char.attributes.get("quest_farm_blight_kills") or 0) + 1
            char.db.quest_farm_blight_kills = k
            if k == BLIGHT_KILL_TARGET:
                char.msg("Quest update: you have cleared enough blighted foes for Hilda Bramwell.")
        if mob_id == "hollow_reaper":
            char.db.quest_farm_reaper_slain = True
            char.msg("Quest update: The Hollow Reaper is banished. Return to Hilda Bramwell.")

    if char.attributes.get("quest_farm_stallion_status") == "active":
        if family == "horse":
            k = int(char.attributes.get("quest_farm_horse_kills") or 0) + 1
            char.db.quest_farm_horse_kills = k
            if k == HORSE_KILL_TARGET:
                char.msg("Quest update: you have culled enough pasture horses for Old Stablehand Joric.")
        if mob_id == "old_thunderhoof":
            char.db.quest_farm_thunderhoof_slain = True
            char.msg("Quest update: Old Thunderhoof has been defeated. Return to Old Stablehand Joric.")

    try:
        from world import achievements
        raw = getattr(char.db, "farm_family_kills", None)
        counts = dict(raw) if hasattr(raw, "items") else {}
        if family:
            counts[family] = int(counts.get(family, 0)) + 1
            char.db.farm_family_kills = counts
        if family == "poultry":
            if counts["poultry"] >= 25:
                achievements.award(char, "farm_poultry_menace")
            if counts["poultry"] >= 100:
                achievements.award(char, "farm_chicken_centurion")
        elif family == "horse":
            if counts["horse"] >= 25:
                achievements.award(char, "farm_horse_breaker")
            if counts["horse"] >= 100:
                achievements.award(char, "farm_horse_centurion")
        elif family == "goblin":
            if counts["goblin"] >= 25:
                achievements.award(char, "farm_goblin_exterminator")
        if mob_id == "warboss_grubsnout":
            achievements.award(char, "farm_warboss_slayer")
        if mob_id == "hollow_reaper":
            achievements.award(char, "farm_reaper_banisher")
    except Exception:
        pass


def farmland_quest_log_lines(char) -> list[str]:
    """Return formatted lines for the 'quests' command."""
    lines = []
    ram = char.attributes.get("quest_farm_ram_status")
    if ram:
        rescued = bool(char.attributes.get("quest_farm_ram_rescued"))
        lines.append("The Missing Prize Ram (Long Fields): %s%s" % (
            ram, " [Barnaby freed, return to Bramwell]" if ram == "active" and rescued else ""
        ))
    war = char.attributes.get("quest_farm_warren_status")
    if war:
        k = int(char.attributes.get("quest_farm_goblin_kills") or 0)
        b = "slain" if char.attributes.get("quest_farm_warboss_slain") else "alive"
        lines.append("Clear the Goblin Warren (Long Fields): %s (%d/%d goblins, Grubsnout: %s)" % (
            war, min(k, GOBLIN_KILL_TARGET), GOBLIN_KILL_TARGET, b
        ))
    cur = char.attributes.get("quest_farm_cursed_status")
    if cur:
        k = int(char.attributes.get("quest_farm_blight_kills") or 0)
        b = "banished" if char.attributes.get("quest_farm_reaper_slain") else "loose"
        lines.append("The Cursed Furrow (Long Fields): %s (%d/%d blighted foes, Hollow Reaper: %s)" % (
            cur, min(k, BLIGHT_KILL_TARGET), BLIGHT_KILL_TARGET, b
        ))
    sta = char.attributes.get("quest_farm_stallion_status")
    if sta:
        k = int(char.attributes.get("quest_farm_horse_kills") or 0)
        b = "defeated" if char.attributes.get("quest_farm_thunderhoof_slain") else "in Iron-Shod Corral"
        lines.append("The Iron-Shod Stallion (Long Fields): %s (%d/%d horses, Old Thunderhoof: %s)" % (
            sta, min(k, HORSE_KILL_TARGET), HORSE_KILL_TARGET, b
        ))
    return lines
