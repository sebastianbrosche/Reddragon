"""
Wave 3 live commands for HOLM.

  paper [submit <rumour>]        the Valenholm Chronicle (aliases: news)
  tide                           three moons, sea level, low tide and submersion (aliases: seabed, tides)
  hell                           the three roads out of Hell
  resurrect                      East Hall of Resurrection (5% XP)
  ferry [moon_silt]              South Cinder Ferry (25% XP, down to 10% with Moon-Silt)
  reborn [race]                  North Chamber of Reincarnation (10% XP)
  brace, duck, shove, cover   counter the next telegraphed boss intent
  formation [front, middle or rear]  marching order in narrow passages
  swap <target>                  trade places with a party member
  passtorch <target>             hand the torch to a party member
  guilditem                      bound guild item, Guild Level and uses (aliases: emblem, guilddagger)
  explore                        exploration progress and Cartographer depth
  siltmarket ...                 Moon-Silt, Moon Crystal and brine pearl trade board
  partybalance                   Party Balance status for your group
  prestige_sacrifice <god> <skill> [confirm]   God-Sacrifice True Prestige (alias: sacrifice_soul)

Alias notes: "chronicle" stays the Reboot Chronicle, "moons" stays the sky,
and "mastery" stays the skills list, so those older commands keep working.
"""

import copy
import time

from evennia.commands.command import Command

from world import guild_mastery as GM
from world import newbie_economy as NE
from world import newspaper as NP
from world import submersion_tide as ST
from world import tactical_combat as TC
from world import world_memory as WM

WORLD_KEY = "holm_wave3_world_state"
EPOCH_KEY = "holm_lunar_epoch"


# ------------------------------------------------------------------ storage
def _conf_get(key, default=None):
    from evennia.server.models import ServerConfig

    val = ServerConfig.objects.conf(key, default=default)
    return default if val is None else val


def _conf_set(key, value):
    from evennia.server.models import ServerConfig

    ServerConfig.objects.conf(key, value=value)


def _plain(obj):
    """Deep copy Evennia SaverDict/SaverList containers into plain dicts and lists."""
    if hasattr(obj, "items"):
        return {_plain(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)) or type(obj).__name__ == "_SaverList":
        return [_plain(v) for v in obj]
    return obj


def world_state():
    state = _plain(_conf_get(WORLD_KEY))
    if not isinstance(state, dict):
        state = {}
    state.setdefault("paper", NP.new_paper_state())
    state.setdefault("memory", WM.new_state())
    state.setdefault("market", NE.new_market())
    state.setdefault("next_offer_id", 1)
    state.setdefault("formations", {})
    return state


def save_world_state(state):
    _conf_set(WORLD_KEY, _plain(state))


def cycle_elapsed_hours():
    """Hours into the current 7 day lunar cycle, from real time."""
    epoch = _conf_get(EPOCH_KEY)
    if epoch is None:
        epoch = time.time()
        _conf_set(EPOCH_KEY, float(epoch))
    hours = (time.time() - float(epoch)) / 3600.0
    return hours % ST.CYCLE_HOURS


def _level(char):
    try:
        return max(1, int(char.db.level or 1))
    except Exception:
        return 1


def _prestige(char):
    try:
        return max(0, int(char.db.prestige_rank or 0))
    except Exception:
        return 0


def _is_builder(caller):
    if (caller.key or "").lower() == "builder":
        return True
    try:
        return caller.locks.check_lockstring(caller, "perm(Builder)")
    except Exception:
        return False


# ------------------------------------------------------------------ newspaper
def _market_summary(market):
    offers = NE.list_silt_market(market, NE.MOON_SILT)
    gold = [o["price"] for o in offers if o["payment_kind"] == "gold"]
    if not offers:
        return {"supply": "steady", "trend": "steady"}
    supply = "scarce" if len(offers) <= 2 else ("plentiful" if len(offers) >= 6 else "steady")
    out = {"supply": supply, "trend": "steady"}
    if gold:
        out["price_copper"] = int(round(sum(gold) / len(gold) * 100))
    return out


def live_paper_text(state):
    hours = cycle_elapsed_hours()
    day = int(hours // 24) + 1
    st = ST.get_tide_state(hours)
    issue_state = {
        "paper": state["paper"],
        "memory": state["memory"],
        "day_in_cycle": max(1, min(7, day)),
        "moon_silt": _market_summary(state["market"]),
    }
    latest = NP.latest_issue(issue_state)
    if latest is None or int(latest.get("day_in_cycle", 0)) != issue_state["day_in_cycle"]: 
        latest = NP.publish_issue(issue_state)
    issue = copy.deepcopy(_plain(latest))
    issue["pack_watch"] = NP._pack_watch(state["memory"])
    issue["market"] = NP._market(issue_state)
    rum = ["%s (%s, sent by %s)" % (r["text"], NP.CATEGORIES.get(r["category"], r["category"]), r["author"])
           for r in state["paper"].get("rumours", []) if r.get("verified")]
    issue["rumours"] = rum[-8:] if rum else ["The taverns are quiet tonight, and no verified word has reached the editors."]
    tide_lines = [ln for ln in ST.format_tide_forecast(hours).splitlines()[1:]]
    if st["seabed_open"]:
        tide_lines.append("Walkers may cross the exposed seabed between the islands now.")
    issue["tide"] = tide_lines
    return NP.format_newspaper_issue(issue)


def announce_in_chronicle(text, author="the editors"):
    state = world_state()
    NP.submit_rumour(state["paper"], author, text, "rumour", verified=True)
    save_world_state(state)


class CmdPaper(Command):
    """
    Read the Valenholm Chronicle, the city newspaper.

    Usage:
      paper
      news
      paper submit <rumour or tip>
      paper verify <number>        (builders only)

    The Chronicle prints pack leaders and their successors, the Moon-Silt
    market, the lunar tide forecast and verified rumours. Send the editors a
    tip with paper submit.
    """

    key = "paper"
    aliases = ["news", "valenholm chronicle"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        state = world_state()
        args = (self.args or "").strip()
        low = args.lower()
        if low.startswith("verify"):
            if not _is_builder(caller):
                caller.msg("Only the editors (builders) verify tips.")
                return
            num = low[len("verify"):].strip()
            if not num.isdigit():
                caller.msg("Verify which tip? Use: paper verify <number>.")
                return
            res = NP.verify_rumour(state["paper"], int(num))
            save_world_state(state)
            caller.msg(res.get("message") if isinstance(res, dict) and res.get("message") else "Tip %s verified." % num)
            return
        if low.startswith("submit"):
            msg = NP.handle_paper_command(state, caller.key, args)
            save_world_state(state)
            caller.msg(msg)
            return
        if args:
            caller.msg("Use: paper, or paper submit <rumour or tip>.")
            return
        text = live_paper_text(state)
        save_world_state(state)
        caller.msg(text)


# ------------------------------------------------------------------ tides
class CmdTide(Command):
    """
    Read the three moons and the tide.

    Usage:
      tide
      seabed

    Shows the current tide phase, the sea level in meters, whether the
    Exposed Seabed Crossing is open, the next Lowest Tide window, and the
    time left until the Three-Moon Great Submersion.
    """

    key = "tide"
    aliases = ["seabed", "tides", "tideforecast"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        hours = cycle_elapsed_hours()
        st = ST.get_tide_state(hours)
        lines = ["THE THREE MOONS AND THE TIDE"]
        lines.append("Moons: %s." % ", ".join(st["moons"]))
        pair = " and ".join(st["low_tide_pair"])
        lines.append("%s stand opposed: %s." % (pair, "yes" if st["moons_opposed"] else "not now"))
        lines.extend(ST.format_tide_forecast(hours).splitlines()[1:])
        lines.append("Day %d of the 7 day lunar cycle, hour %d." % (int(hours // 24) + 1, int(hours % 24)))
        if st["seabed_open"]:
            lines.append("The Exposed Seabed Crossing is OPEN.")
        else:
            lines.append("The Exposed Seabed Crossing is closed until the next Abyssal Low Tide.")
        self.caller.msg("\n".join(lines))


# ------------------------------------------------------------------ hell
def _hell():
    from world.areas import hell

    return hell


def _hell_room(rid):
    from evennia.utils.search import search_object_by_tag

    found = search_object_by_tag(key=rid, category="hell_id")
    return found[0] if found else None


def _show_room(char):
    try:
        char.execute_cmd("look")
    except Exception:
        pass


class CmdHell(Command):
    """
    See the roads out of Hell.

    Usage:
      hell

    When you are slain your soul wakes at the Ashen Crossroads. East is the
    Hall of Resurrection (resurrect), north the Chamber of Reincarnation
    (reborn), and south the Cinder Ferry (ferry).
    """

    key = "hell"
    aliases = ["afterlife", "deathrealm"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        hell = _hell()
        opts = hell.get_hell_options(caller)
        in_hell = bool(opts.get("in_hell"))
        lines = []
        if in_hell:
            room = _hell().rooms_by_id().get(caller.db.hell_room or "hell_hub")
            lines.append("You are in Hell%s." % (", " + room["title"] if room else ""))
        else:
            lines.append("You are alive. If you fall, your soul wakes at the Ashen Crossroads in Hell.")
        lines.append("Three roads lead back to the living world:")
        for o in opts["options"]:
            cmd = "reborn" if o["key"] == "reincarnate" else o["command"]
            if o["key"] == "ferry":
                cost = "%d%% XP, or %d%% with %d Moon-Silt" % (
                    o["penalty_pct"], o["penalty_pct_with_silt"], o["moon_silt_usable"])
            else:
                cost = "%d%% XP" % o["penalty_pct"]
            lines.append("  %-5s %-32s %-10s %s" % (o["direction"], o["name"], cmd, cost))
            lines.append("        %s" % o["summary"])
        lines.append("Moon-Silt carried: %d. Level %d, experience %d." % (
            opts["moon_silt"], opts["level"], opts["xp"]))
        lines.append("Reincarnation (reborn) is done only by a live experienced Healer. On your own, use resurrect or ferry.")
        caller.msg("\n".join(lines))


def _leave_to_living(caller, result):
    dest = None
    site = result.get("destination")
    if result.get("action") == "ferry" and site is not None and not isinstance(site, str):
        dest = site
    if dest is None:
        from world.monsters import guild_entrance

        dest = guild_entrance()
    if dest is not None:
        caller.move_to(dest, quiet=True)
    caller.msg(result["message"])
    _show_room(caller)


class _HellExit(Command):
    locks = "cmd:all()"
    help_category = "Character"

    def _check(self):
        if not bool(self.caller.db.in_hell):
            self.caller.msg("You are alive. Only souls in Hell walk this road. Type hell to read about it.")
            return False
        return True


class CmdResurrect(_HellExit):
    """
    Leave Hell by the East Hall of Resurrection.

    Usage:
      resurrect

    The Soul-Mender returns you to the Adventurers' Guild Entrance in
    Valenholm for 5% of your level's experience. Your gear stays intact.
    """

    key = "resurrect"
    aliases = ["resurrection", "res", "revive", "rise"]

    def func(self):
        if not self._check():
            return
        res = _hell().resurrect_soul(self.caller)
        if not res.get("ok"):
            self.caller.msg(res["message"])
            return
        _leave_to_living(self.caller, res)


class CmdFerry(_HellExit):
    """
    Leave Hell by the South Cinder Ferry.

    Usage:
      ferry
      ferry <moon_silt>

    Instant passage back to where you fell for 25% of your level's
    experience. Each Moon-Silt you offer lowers the price by 3%, down to 10%.
    """

    key = "ferry"
    aliases = ["cinderferry"]

    def func(self):
        if not self._check():
            return
        arg = (self.args or "").strip()
        qty = 0
        if arg:
            if not arg.isdigit():
                self.caller.msg("Offer how many Moon-Silt? Use: ferry <number>.")
                return
            qty = int(arg)
        from world import hell_overhaul

        hell_overhaul.start_crossing(self.caller, qty)


class CmdReborn(_HellExit):
    """
    Leave Hell by the North Chamber of Reincarnation.

    Usage:
      reborn
      reborn <race>

    The Loom-Keeper weaves you a fresh body, of your own race or a new one,
    for 10% of your level's experience. True Prestige, Task Points, Wishes
    and Legacy items stay with you. This is not the guild respec command
    reincarnate.
    """

    key = "reborn"
    aliases = ["hellreborn", "newbody"]

    def func(self):
        self.caller.msg(
            "Solo reborn and reincarnate are disabled. Only a live experienced Healer player "
            "can cast 'reborn <target>' or 'reincarnate <target>' on you. "
            "To leave Hell solo, use 'resurrect' (east hall, 5% XP) or 'ferry' (Cinder Ferry, 25% XP minus Moon-Silt)."
        )


# ------------------------------------------------------------------ tactical
COUNTER_TEXT = {
    "brace": "You brace yourself, shield and stance set for the next heavy blow.",
    "duck": "You ready yourself to duck under the next high swing.",
    "shove": "You set your feet to shove, ready to break a charge or push a friend clear.",
    "take_cover": "You look for cover, ready to dive behind stone when the next shot comes.",
}


class _Counter(Command):
    locks = "cmd:all()"
    help_category = "Combat"
    action = "brace"

    def func(self):
        self.caller.db.telegraph_action = self.action
        self.caller.msg(COUNTER_TEXT[self.action] + " (Your counter is set for the next telegraphed attack.)")


class CmdBrace(_Counter):
    """
    Brace against the next telegraphed boss attack.

    Usage:
      brace
    """

    key = "brace"
    action = "brace"


class CmdDuck(_Counter):
    """
    Duck the next telegraphed high attack.

    Usage:
      duck
    """

    key = "duck"
    aliases = ["dodgehigh"]
    action = "duck"


class CmdShove(_Counter):
    """
    Shove to interrupt a charge or push an ally clear.

    Usage:
      shove
    """

    key = "shove"
    action = "shove"


class CmdCover(_Counter):
    """
    Take cover from the next telegraphed ranged attack.

    Usage:
      cover
      takecover
    """

    key = "cover"
    aliases = ["takecover", "take cover"]
    action = "take_cover"


def _players_here(char):
    room = char.location
    if room is None:
        return [char]
    out = [o for o in room.contents if getattr(o, "has_account", False) and o.is_typeclass(
        "typeclasses.characters.Character", exact=False)]
    if char not in out:
        out.append(char)
    out.sort(key=lambda o: (o != char, o.key.lower()))
    return out


def _formation_for(char, state):
    members = _players_here(char)
    names = [m.key for m in members]
    forms = state["formations"]
    # Find a stored formation that shares members with this group.
    best = None
    for fid, party in forms.items():
        if any(n in (party.get("order") or []) for n in names):
            best = fid
            break
    if best is None:
        best = char.key
        forms[best] = TC.new_party(names)
    party = forms[best]
    order = [n for n in party.get("order") or [] if n in names]
    for n in names:
        if n not in order:
            order.append(n)
    party["order"] = order
    return best, party


def _formation_text(party):
    order = TC.marching_order(party)
    lines = ["MARCHING ORDER"]
    labels = {"front": "Front", "middle": "Middle", "rear": "Rear"}
    for i, name in enumerate(order, 1):
        lines.append("  %d. %-20s %s" % (i, name, labels[TC.position_of(party, name)]))
    torch = party.get("torch")
    lines.append("Torch: %s" % (torch if torch else "nobody carries a lit torch"))
    lines.append("Change with: formation front, middle or rear, swap <name>, passtorch <name>.")
    return "\n".join(lines)


class CmdFormation(Command):
    """
    See or change your place in the marching order.

    Usage:
      formation
      formation front, middle or rear
    """

    key = "formation"
    aliases = ["marchingorder", "march"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        state = world_state()
        fid, party = _formation_for(caller, state)
        arg = (self.args or "").strip().lower()
        if arg:
            if arg not in ("front", "middle", "rear"):
                caller.msg("Move where? Use: formation front, formation middle or formation rear.")
                return
            TC.set_position(party, caller.key, arg)
            caller.msg("You move to the %s of the marching order." % arg)
        save_world_state(state)
        caller.msg(_formation_text(party))


def _match_member(party, text):
    text = (text or "").strip().lower()
    if not text:
        return None
    order = TC.marching_order(party)
    for n in order:
        if n.lower() == text:
            return n
    hits = [n for n in order if n.lower().startswith(text)]
    return hits[0] if len(hits) == 1 else None


class CmdSwap(Command):
    """
    Trade places with another member of your marching order.

    Usage:
      swap <name>
    """

    key = "swap"
    aliases = ["swapplaces"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        state = world_state()
        fid, party = _formation_for(caller, state)
        other = _match_member(party, self.args)
        if other is None or other == caller.key:
            caller.msg("Swap places with whom? Use: swap <name>. Party: %s." % ", ".join(TC.marching_order(party)))
            save_world_state(state)
            return
        TC.swap_positions(party, caller.key, other)
        save_world_state(state)
        caller.msg("You and %s trade places." % other)
        caller.msg(_formation_text(party))


class CmdPassTorch(Command):
    """
    Hand the torch to another member of your marching order.

    Usage:
      passtorch <name>
      lighttorch          light a torch and carry it yourself
    """

    key = "passtorch"
    aliases = ["pass torch", "handtorch"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        state = world_state()
        fid, party = _formation_for(caller, state)
        arg = (self.args or "").strip()
        if not arg:
            caller.msg("Pass the torch to whom? Use: passtorch <name>.")
            save_world_state(state)
            return
        if party.get("torch") is None:
            party["torch"] = caller.key
            party["light"] = "lit"
        target = _match_member(party, arg)
        res = TC.pass_torch(party, target or arg, giver=caller.key)
        save_world_state(state)
        caller.msg(res["text"])


class CmdLightTorch(Command):
    """
    Light a torch and carry it in the marching order.

    Usage:
      lighttorch
    """

    key = "lighttorch"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        state = world_state()
        fid, party = _formation_for(caller, state)
        party["torch"] = caller.key
        party["light"] = "lit"
        save_world_state(state)
        caller.msg("You light a torch and hold it high.")


# ------------------------------------------------------------------ guild mastery and exploration
def mastery_state(char):
    state = _plain(char.db.guild_mastery_state)
    guild = getattr(char.db, "char_class", None) or "Adventurer"
    fg = getattr(char.db, "freestanding_guild", None)
    if not isinstance(state, dict):
        state = GM.new_player_state(char.key, guild, fg)
    else:
        try:
            GM.set_guild(state, guild, fg)
        except Exception:
            pass
    char.db.guild_mastery_state = state
    return state


def record_visit(char):
    """Exploration hook called after a character moves."""
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    room = char.location
    if room is None or not room.is_typeclass("typeclasses.rooms.Room", exact=False):
        return
    if getattr(room.db, "hidden_shop", None):
        return None
    state = mastery_state(char)
    area = getattr(room.db, "area_id", None) or "valenholm"
    room_key = "%s:%s" % (area, getattr(room.db, "room_id", None) or room.id)
    dungeon = str(area) in ("cockroach_lair", "undercroft", "hell") or bool(getattr(room.db, "is_dungeon", False))
    res = GM.record_room_discovery(state, room_key, str(area), is_dungeon=dungeon)
    char.db.guild_mastery_state = state
    if res.get("new") and res.get("xp"):
        char.msg("|gYou discover a new place. Exploration reward: %d XP.|n" % res["xp"])
        try:
            char.db.xp = int(char.db.xp or 0) + int(res["xp"])
            try:
                from world import player_stats

                player_stats.record_xp(char, int(res["xp"]))
            except Exception:
                pass
        except Exception:
            pass
    if res.get("task_points"):
        try:
            from world.quest_tp import award_exploration
            award_exploration(char, res["task_points"])
        except Exception:
            pass
        char.msg("|gArea milestone reached: %d Task Points.|n" % res["task_points"])


class CmdGuildItem(Command):
    """
    Look at your bound guild item and Guild Level.

    Usage:
      guilditem
      emblem
      guilddagger
    """

    key = "guilditem"
    aliases = ["emblem", "guilddagger", "guildlevel", "guild item"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        state = mastery_state(caller)
        caller.msg(GM.format_guild_item_look(state))
        fg = state.get("freestanding")
        if fg and fg != state.get("guild"):
            caller.msg(GM.format_guild_item_look(state, fg))


class CmdExplore(Command):
    """
    See how much of the world you have explored.

    Usage:
      explore
    """

    key = "explore"
    aliases = ["exploration", "explored"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        record_visit(caller)
        state = mastery_state(caller)
        s = GM.exploration_summary(state)
        lines = ["EXPLORATION"]
        lines.append("Rooms discovered: %d in %d area%s." % (
            s["rooms_discovered"], s["areas_visited"], "" if s["areas_visited"] == 1 else "s"))
        lines.append("Exploration XP earned: %d. Task Points from milestones: %d." % (s["xp"], s["task_points"]))
        exp = state["exploration"]
        for area in sorted(exp["areas"]):
            found = len(exp["areas"][area].get("rooms", []))
            total = exp["area_totals"].get(area, {}).get("total", 0)
            if total:
                lines.append("  %s: %d of %d rooms (%d%%)" % (area, found, total, GM.area_completion_pct(state, area)))
            else:
                lines.append("  %s: %d rooms discovered" % (area, found))
        if s["titles"]:
            lines.append("Titles: %s" % ", ".join(s["titles"]))
        guilds = GM.player_guilds(state)
        if any("cartographer" in str(g).lower() or "surveyor" in str(g).lower() for g in guilds):
            lines.append("Cartographer dungeon depth: %d%% (%d dungeon rooms mapped, %d dungeons fully charted)." % (
                s["dungeon_depth_pct"], s["dungeon_rooms_mapped"], s["dungeons_fully_charted"]))
        else:
            lines.append("Dungeon rooms mapped: %d. Cartographers chart dungeons in depth to advance their guild skills." % (
                s["dungeon_rooms_mapped"]))
        caller.msg("\n".join(lines))


# ------------------------------------------------------------------ silt market and party balance
GOODS_WORDS = {
    "silt": NE.MOON_SILT, "moon-silt": NE.MOON_SILT, "moon_silt": NE.MOON_SILT, "moonsilt": NE.MOON_SILT,
    "crystal": NE.MOON_CRYSTAL, "crystals": NE.MOON_CRYSTAL, "moon_crystal": NE.MOON_CRYSTAL,
    "pearl": NE.BRINE_PEARL, "pearls": NE.BRINE_PEARL, "brine_pearl": NE.BRINE_PEARL,
}


def _goods_count(char, goods):
    return max(0, int(getattr(char.db, goods, 0) or 0))


def _goods_add(char, goods, qty):
    setattr(char.db, goods, _goods_count(char, goods) + int(qty))


def holdings_text(char):
    return "You carry %d Moon Crystals, %d Moon-Silt and %d brine pearls." % (
        _goods_count(char, NE.MOON_CRYSTAL), _goods_count(char, NE.MOON_SILT), _goods_count(char, NE.BRINE_PEARL))


class CmdSiltMarket(Command):
    """
    Trade Moon-Silt, Moon Crystals and brine pearls on the market board.

    Usage:
      siltmarket
      siltmarket post <qty> [silt, crystal or pearl] for <price>
      siltmarket post <qty> [silt, crystal or pearl] for escort <detail>
      siltmarket buy <offer>
      siltmarket cancel <offer>

    Young adventurers find Moon Crystals in the newbie areas and sell
    Moon-Silt to veterans who need it for gear, rites and the Cinder Ferry.
    Prices are paid in silver.
    """

    key = "siltmarket"
    aliases = ["siltboard", "moonmarket", "silt market"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        state = world_state()
        market = state["market"]
        words = (self.args or "").strip().split()
        if not words:
            caller.msg(NE.format_silt_market(market).replace(" gold", " silver"))
            caller.msg(holdings_text(caller))
            caller.msg("Post with: siltmarket post <qty> [silt, crystal or pearl] for <price>. Buy with: siltmarket buy <offer>.")
            return
        verb = words[0].lower()
        if verb == "post":
            rest = words[1:]
            if not rest or not rest[0].isdigit():
                caller.msg("Post how many? Use: siltmarket post <qty> [silt, crystal or pearl] for <price>.")
                return
            qty = int(rest[0])
            goods = NE.MOON_SILT
            idx = 1
            if idx < len(rest) and rest[idx].lower() in GOODS_WORDS:
                goods = GOODS_WORDS[rest[idx].lower()]
                idx += 1
            if idx < len(rest) and rest[idx].lower() == "for":
                idx += 1
            pay = rest[idx:]
            if not pay:
                caller.msg("Ask for what? Use: siltmarket post <qty> for <price>.")
                return
            if _goods_count(caller, goods) < qty:
                caller.msg("You do not carry %d %s. %s" % (qty, NE.ITEM_NAMES[goods], holdings_text(caller)))
                return
            if pay[0].isdigit():
                res = NE.post_silt_offer(market, caller, qty, "gold", int(pay[0]), goods)
            else:
                kind = pay[0].lower()
                res = NE.post_silt_offer(market, caller, qty, kind, 0, goods, " ".join(pay[1:]))
            if res.get("success"):
                _goods_add(caller, goods, -qty)
                # Keep offer ids unique across reloads.
                offer = res["offer"]
            save_world_state(state)
            caller.msg(res["message"].replace(" gold", " silver"))
            return
        if verb in ("buy", "fill"):
            if len(words) < 2 or not words[1].isdigit():
                caller.msg("Buy which offer? Use: siltmarket buy <offer>.")
                return
            oid = int(words[1])
            offer = market.get("offers", {}).get(oid)
            if offer is None:
                caller.msg("No such offer on the board.")
                return
            from world import evennia_systems as ES

            paid = 0
            if offer["payment_kind"] == "gold" and offer["status"] == "open" and offer["seller"] != caller.key:
                if ES.silver(caller) < offer["price"]:
                    caller.msg("This offer costs %d silver. You have %d." % (offer["price"], ES.silver(caller)))
                    return
                paid = offer["price"]
            res = NE.fill_silt_offer(market, oid, caller, paid)
            if res.get("success"):
                if paid:
                    ES.add_silver(caller, -paid)
                    from evennia.utils.search import search_object

                    sellers = [o for o in search_object(offer["seller"]) if o.has_account]
                    if sellers:
                        ES.add_silver(sellers[0], paid)
                        sellers[0].msg("%s bought your offer %d for %d silver." % (caller.key, oid, paid))
                got = res["buyer_receives"]
                _goods_add(caller, got["goods"], got["qty"])
            save_world_state(state)
            caller.msg(res["message"])
            return
        if verb == "cancel":
            if len(words) < 2 or not words[1].isdigit():
                caller.msg("Cancel which offer? Use: siltmarket cancel <offer>.")
                return
            res = NE.cancel_silt_offer(market, int(words[1]), caller)
            if res.get("success"):
                _goods_add(caller, res["returned"]["goods"], res["returned"]["qty"])
            save_world_state(state)
            caller.msg(res["message"])
            return
        caller.msg("Use: siltmarket, siltmarket post <qty> for <price>, siltmarket buy <offer>, siltmarket cancel <offer>.")


class CmdPartyBalance(Command):
    """
    Check Party Balance for the adventurers in your room.

    Usage:
      partybalance

    Party Balance wakes when a group has at least one newcomer (Prestige 0,
    level 20 or lower) and at least one veteran. It strengthens party spells,
    alignment harmony and shrine favour, and wards the newcomers.
    """

    key = "partybalance"
    aliases = ["balance", "party balance"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        members = _players_here(caller)
        res = NE.evaluate_party_balance(members)
        lines = ["PARTY BALANCE: %s" % ("ACTIVE" if res["active"] else "dormant")]
        for r in res["roster"]:
            lines.append("  %-20s level %d, Prestige %d (%s)" % (r["name"], r["level"], r["prestige"], r["role"]))
        lines.append(res["message"])
        if res["active"]:
            lines.append("Party spells +%d%%, harmony +%d%%, shrine favour +%d%%." % (
                round(res["party_spell_bonus"] * 100), round(res["harmony_bonus"] * 100),
                round(res["shrine_favour_bonus"] * 100)))
        caller.msg("\n".join(lines))


# ------------------------------------------------------------------ god sacrifice prestige
class CmdPrestigeSacrifice(Command):
    """
    God-Sacrifice True Prestige: offer your life and experience to a god.

    Usage:
      prestige_sacrifice <god> <maxed skill or spell>
      prestige_sacrifice <god> <maxed skill or spell> confirm
      sacrifice_soul <god> <maxed skill or spell> confirm

    You sacrifice your whole life to the god and return as a fresh soul at
    level 1 with 0 experience. The one skill or spell you mastered to 100%
    stays with you forever, exactly as it is. Every Prestige adds another
    kept mastery. The sacrifice is announced across the realm and printed in
    the Valenholm Chronicle.
    """

    key = "prestige_sacrifice"
    aliases = ["sacrifice_soul", "godsacrifice", "prestige sacrifice"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import prestige as P
        from world import pantheon

        caller = self.caller
        P.ensure(caller)
        words = (self.args or "").strip().split()
        confirm = bool(words) and words[-1].lower() == "confirm"
        if confirm:
            words = words[:-1]
        legs = P.legacies(caller)
        eligible = [k for k in P.SKILL_ORDER if k not in legs and P.mastery(caller, k) >= P.racial_mastery_cap(caller, k) and P.legacy_allowed(k)]
        if len(words) < 2:
            caller.msg("\n".join([
                "GOD-SACRIFICE TRUE PRESTIGE",
                "Offer your life and all your experience to a god. You return as a fresh soul,",
                "and keep one skill or spell you mastered to 100%, exactly as it is, forever.",
                "Prestige rank: %s" % (P.prestige_label(caller) or "none"),
                "Kept masteries: %s" % P.legacy_summary(caller),
                "Mastered to 100%% and eligible: %s" % (", ".join(eligible) or "none yet"),
                "Use: prestige_sacrifice <god> <maxed skill or spell>. Type pantheon to see the gods.",
            ]))
            return
        # Find the split between god name and skill name.
        god = None
        skill = None
        for n in range(1, len(words)):
            g = pantheon.resolve_deity(" ".join(words[:n]))
            k = P.normalize(" ".join(words[n:]))
            if g is not None and k is not None:
                god, skill = g, k
                break
        if god is None:
            caller.msg("No god answers to that name. Type pantheon to see the gods. Use: prestige_sacrifice <god> <skill>.")
            return
        if skill is None:
            caller.msg("There is no skill or spell called '%s'." % " ".join(words[1:]))
            return
        if skill in legs:
            caller.msg("Your %s is already a kept Prestige mastery. Choose a different one." % skill)
            return
        blocked = P.legacy_block_reason(skill)
        if blocked:
            caller.msg(blocked)
            return
        if skill not in eligible:
            req_cap = P.racial_mastery_cap(caller, skill)
            caller.msg("Your %s is at %d%% mastery. Reach your racial mastery cap (%d%%) before God-Sacrifice." % (
                skill, P.mastery(caller, skill), req_cap))
            return
        god_name = god.get("name", "the god")
        if not confirm:
            caller.msg("\n".join([
                "You would offer your life and all your experience to %s." % god_name,
                "You would keep %s at %d%% forever, exactly as it is." % (skill, P.mastery(caller, skill)),
                "You would return as a fresh soul, level 1 with 0 experience, as Prestige %s." % P.roman(
                    P.prestige_rank(caller) + 1),
                "This cannot be undone. To accept, type: prestige_sacrifice %s %s confirm" % (
                    " ".join(words[:len(words) - len(skill.split())]) or god_name, skill),
            ]))
            return
        from world import combat, spells

        combat.stop_combat(caller)
        kept_pct = P.mastery(caller, skill)
        new_legs = legs + [skill]
        caller.db.prestige_legacies = new_legs
        caller.db.prestige_rank = P.prestige_rank(caller) + 1
        kept = {k: 100 for k in new_legs}
        kept[skill] = kept_pct
        caller.db.mastery = kept
        caller.db.mastery_spent = {}
        caller.db.char_class = "Adventurer"
        P.set_total_xp(caller, 0)
        caller.db.level = 1
        caller.db.hp = int(caller.db.max_hp or 1)
        try:
            spells.restore_sp(caller)
        except Exception:
            pass
        rank = P.prestige_label(caller)
        caller.msg("\n".join([
            "You kneel and offer your life, every level and all your experience to %s." % god_name,
            "%s accepts the sacrifice. Your soul is unmade and born again, fresh and new." % god_name,
            "One mastery endures exactly as it was: %s at %d%%." % (skill, kept_pct),
            "You are level 1 with 0 experience, %s." % rank,
            "Kept masteries: %s" % P.legacy_summary(caller),
        ]))
        news = "%s sacrificed their life to %s and was reborn as a fresh soul, %s, keeping %s at %d%%." % (
            caller.key, god_name, rank, skill, kept_pct)
        try:
            from evennia.server.sessionhandler import SESSIONS

            for sess in SESSIONS.get_sessions():
                puppet = sess.get_puppet()
                if puppet is not None and puppet != caller:
                    puppet.msg("|YA bell tolls across the holm.|n " + news)
        except Exception:
            pass
        try:
            announce_in_chronicle(news)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world import achievements

            achievements.clear_incarnation(caller)
            achievements.on_true_prestige(caller)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def maybe_moon_crystal_drop(killer, monster, room, corpse=None):
    """Natural Moon Crystal loot from monsters in level-capped newbie areas."""
    if killer is None or not getattr(killer, "has_account", False):
        return None
    try:
        mon_level = int(getattr(monster.db, "level", 1) or 1)
    except Exception:
        mon_level = 1
    area_max = mon_level
    band = getattr(room.db, "level_band", None) if room is not None else None
    if isinstance(band, (list, tuple)) and len(band) == 2:
        area_max = int(band[1])
    res = NE.roll_newbie_area_moon_crystal_drop(area_max, _level(killer), _prestige(killer))
    if not res["dropped"]:
        return res
    if corpse is not None:
        # Moon Crystals are ordinary loot: they wait in the corpse until you loot it.
        corpse.db.moon_crystals = int(corpse.db.moon_crystals or 0) + int(res["moon_crystals"])
        corpse.db.brine_pearls = int(corpse.db.brine_pearls or 0) + int(res["brine_pearls"] or 0)
        return res
    _goods_add(killer, NE.MOON_CRYSTAL, res["moon_crystals"])
    killer.msg("|WA Moon Crystal glints among the remains, and you pick it up.|n")
    if res["brine_pearls"]:
        _goods_add(killer, NE.BRINE_PEARL, res["brine_pearls"])
        killer.msg("|WA brine pearl lies beside it. You take that too.|n")
    return res


def wave3_commands():
    return [
        CmdPaper(), CmdTide(), CmdHell(), CmdResurrect(), CmdFerry(), CmdReborn(),
        CmdBrace(), CmdDuck(), CmdShove(), CmdCover(),
        CmdFormation(), CmdSwap(), CmdPassTorch(), CmdLightTorch(),
        CmdGuildItem(), CmdExplore(), CmdSiltMarket(), CmdPartyBalance(),
    ]
