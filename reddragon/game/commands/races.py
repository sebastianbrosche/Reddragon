"""
Race and stat-rolling commands for HOLM (Wave G mobile-first & Hall of Races).

  races                     list starter and quest-locked races (no raw numbers)
  race                      show your current race and stats (38-col)
  race <name>               inspect a race qualitatively (no raw numbers)
  pick <name>               pick a race and roll its stats (also: choose, touch, race pick)
  roll                      roll the pending race again, as often as you like
  accept                    lock in the pending race and enter Valenholm
  stats                     show your race and stats
"""

from evennia.commands.command import Command

from world import races as R
from world.formatting import divider


def _fits(race):
    try:
        from world import guild_reveal
        best = guild_reveal.base_fits(race["best_guilds"])
        good = guild_reveal.base_fits(race["good_guilds"])
    except Exception:
        best, good = race["best_guilds"], race["good_guilds"]
    if best:
        return ", ".join(best[:2])
    if good:
        return ", ".join(good[:2])
    return "flexible"


def _race_sheet(char, race):
    return R.format_qualitative_race_sheet(char, race)


def _prompt():
    return "Type |wroll|n to reroll, or |waccept|n."


class CmdRaces(Command):
    """
    List the races of HOLM in a clean 38-column view.

    Usage:
      races
    """

    key = "races"
    aliases = ["racelist", "all races"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        R.ensure_race(caller)
        bar = divider(caller)
        lines = [
            "|cRaces of Valenholm|n (%s)" % R.current_race(caller),
            bar,
            "Starter statues:",
        ]
        for race in R.ordered_starter_races():
            lines.append("  %-12s (%s)" % (race["name"], _fits(race)[:18]))
        lines.append(bar)
        lines.append("Quest-locked races:")
        for race in R.QUEST_RACES:
            mark = "open" if R.can_pick(caller, race) else "locked"
            lines.append("  %-14s [%s]" % (race["name"], mark))
        lines.append(bar)
        lines.append("Inspect: |wlook <race>|n")
        lines.append("Choose:  |wpick <race>|n")
        caller.msg("\n".join(lines))


def is_gnosis_shrine(loc):
    """Return True when loc is Gnosis's Shrine, where picking selects a portal."""
    if loc is None:
        return False
    db = getattr(loc, "db", None)
    if db is not None and getattr(db, "is_gnosis_shrine", False):
        return True
    try:
        from world import gnosis
        if loc.tags.has(gnosis.SHRINE_TAG, category=gnosis.GNOSIS_TAG_CAT):
            return True
    except Exception:
        pass
    return "gnosis" in (getattr(loc, "key", "") or "").lower()


def route_gnosis_pick(caller, arg):
    """Send pick/choose/select and bare numbers in Gnosis's Shrine to its portals."""
    if not is_gnosis_shrine(getattr(caller, "location", None)):
        return False
    from world import gnosis
    arg = (arg or "").strip()
    if not arg or arg.lower() in ("list", "areas", "help"):
        caller.msg(gnosis.gnosis_menu_text())
        return True
    gnosis.teleport_to_area(caller, arg)
    return True


FREE_RACE_SWAP_LEVEL = 10


class CmdRace(Command):
    """
    Show your race, inspect a race qualitatively, or pick a race and roll its stats.

    Usage:
      race
      race <name>
      race pick <name>
      pick <name>
      choose <name>
      touch <name>
    """

    key = "race"
    aliases = ["choose race"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        args = (self.args or "").strip()
        cmd = (self.cmdstring or "").lower()
        if cmd == "play" and args.lower() in ("", "slot", "slots", "machine", "slot machine"):
            from world import slot_machine
            if slot_machine.machine_here(caller) is not None:
                slot_machine.pull(caller)
                return
        shrine_pick = cmd in ("pick", "choose", "select") or (
            isinstance(self, CmdPickRace) and not cmd
        )
        if shrine_pick and route_gnosis_pick(caller, args):
            return
        R.ensure_race(caller)
        pick_verbs = (
            "pick", "pickrace", "pick race", "choose", "choose race",
            "select", "be", "become", "go with", "play", "want", "touch",
        )
        pick = cmd in pick_verbs
        words = args.split()
        inspect_only = False
        if words and words[0].lower() in ("info", "inspect", "view", "show"):
            inspect_only = True
            words = words[1:]
        elif words and words[0].lower() in ("pick", "choose", "select", "be", "become", "play", "want", "touch"):
            pick = True
            words = words[1:]
        elif len(words) >= 2 and words[0].lower() == "go" and words[1].lower() == "with":
            pick = True
            words = words[2:]
        if words and words[0].lower() in ("a", "an", "the"):
            words = words[1:]
        name = " ".join(words)

        # In a Guild Hall (outside Hall of Races), natural verbs join that guild.
        if pick and not inspect_only:
            loc = getattr(caller, "location", None)
            in_hall = bool(
                loc and (
                    "hall of races" in (loc.key or "").lower()
                    or getattr(loc.db, "is_hall_of_races", False)
                    or loc.tags.has("hall_of_races", category="holm_id")
                )
            )
            if loc and not in_hall:
                master = None
                for obj in loc.contents:
                    if getattr(obj.db, "guild_master_for", None):
                        master = obj
                        break
                if master is not None:
                    from world import guild_menu as GM
                    target_guild = master.db.guild_master_for
                    if name:
                        resolved = GM.find_guild(name) if hasattr(GM, "find_guild") else None
                        if resolved:
                            target_guild = resolved
                    if target_guild:
                        msg = GM.join_guild(caller, target_guild, master=master)
                        if isinstance(msg, tuple):
                            msg = msg[-1]
                        caller.msg(msg)
                        return
        if not name:
            if pick:
                caller.msg("Pick which race? Usage: pick <name>. Type races to see them.")
                return
            caller.msg(R.format_stats(caller))
            pending = caller.db.pending_race
            if pending:
                caller.msg("Pending roll for %s. %s" % (pending, _prompt()))
            return
        race = R.find_race(name)
        if not race:
            caller.msg("There is no race called '%s'. Type races to see all races." % name)
            return
        if not pick and not inspect_only and (R.is_unchosen(caller) or name.strip().isdigit()):
            pick = True
        if not pick:
            caller.msg(_race_sheet(caller, race))
            return
        self._pick(caller, race)

    def _pick(self, caller, race):
        if not R.can_pick(caller, race):
            caller.msg("%s is a rare quest-locked race. %s" % (race["name"], race["unlock_hint"]))
            return
        current = R.current_race(caller)
        try:
            lvl = int(caller.db.level or 1)
        except Exception:
            lvl = 1
        # Sebastian 29 Dec: free race change through level 10.
        free_swap = lvl <= FREE_RACE_SWAP_LEVEL
        if not R.is_unchosen_race(current) and current.lower() != race["name"].lower() and not free_swap:
            caller.msg("You are already %s %s. Past level %d only reincarnation changes your race." % (
                "an" if current[0] in "AEIOU" else "a", current, FREE_RACE_SWAP_LEVEL))
            return
        if current.lower() == race["name"].lower() and not free_swap:
            caller.msg("You are already %s %s. Reincarnate to roll again." % (
                "an" if current[0] in "AEIOU" else "a", current))
            return
        rolled, pcts = R.roll_stats(race)
        caller.db.pending_race = race["name"]
        caller.db.pending_stats = rolled
        caller.db.pending_pcts = pcts
        caller.msg("You touch the statue of the %s." % race["name"])
        caller.msg(R.format_roll(race, rolled, pcts, char=caller))
        caller.msg(_prompt())
        try:
            from world import achievements

            from world.character_creation import begin, rewards_allowed
            if rewards_allowed(caller):
                achievements.on_roll(caller, rolled, pcts, race)
            else:
                begin(caller)
        except Exception:
            pass


class CmdPickRace(CmdRace):
    """
    Pick a race in the Hall of Races and roll its starting stats.

    Usage:
      pick <race>
      choose <race>
      touch <race>
    """

    key = "pick"
    aliases = ["pick race", "choose", "select", "be", "become", "go with", "play", "want", "touch"]


class CmdRoll(Command):
    """
    Roll your stats again for the race you are picking.

    Usage:
      roll
    """

    key = "roll"
    aliases = ["reroll", "roll stats"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        pending = caller.db.pending_race
        race = R.find_race(pending) if pending else None
        if not race:
            caller.msg("You are not picking a race right now. Use: pick <name>.")
            return
        rolled, pcts = R.roll_stats(race)
        caller.db.pending_stats = rolled
        caller.db.pending_pcts = pcts
        caller.msg(R.format_roll(race, rolled, pcts, title="New roll: %s" % race["name"], char=caller))
        caller.msg(_prompt())
        try:
            from world import achievements

            from world.character_creation import begin, rewards_allowed
            if rewards_allowed(caller):
                achievements.on_roll(caller, rolled, pcts, race)
            else:
                begin(caller)
        except Exception:
            pass


class CmdAcceptRace(Command):
    """
    Lock in the race and stat roll you are picking.

    Usage:
      accept
      yes
      confirmrace
    """

    key = "accept"
    aliases = ["yes", "confirmrace", "accept race", "keep race"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        pending = caller.db.pending_race
        race = R.find_race(pending) if pending else None
        rolled = caller.db.pending_stats
        if not race or not hasattr(rolled, "keys"):
            caller.msg("No race roll waiting. Start with: pick <name>.")
            return
        if not R.can_pick(caller, race):
            caller.msg("%s is a rare quest-locked race. %s" % (race["name"], race["unlock_hint"]))
            return
        from world.character_creation import begin, in_hall, rewards_allowed
        if in_hall(caller.location) and not rewards_allowed(caller):
            begin(caller)
        caller.db.race = race["name"]
        caller.db.stats = {s: int(rolled[s]) for s in R.STATS}
        pcts = dict(caller.db.pending_pcts or {})
        caller.db.pending_race = None
        caller.db.pending_stats = None
        caller.db.pending_pcts = None
        R.apply_pools(caller)
        caller.db.hp = int(caller.db.max_hp)
        caller.db.sp = int(caller.db.max_sp)
        enr = R.enriched(race["name"])
        if enr and enr.get("reincarnation"):
            caller.msg(enr["reincarnation"])
        art = "an" if race["name"][0] in "AEIOU" else "a"
        caller.msg("You are now %s %s." % (art, race["name"]))
        caller.msg(R.format_roll(race, caller.db.stats, pcts, title="Final: %s" % race["name"], char=caller))
        caller.msg("HP: %d/%d  SP: %d/%d" % (
            int(caller.db.hp), int(caller.db.max_hp), int(caller.db.sp), int(caller.db.max_sp)))
        try:
            from world import achievements

            from world.character_creation import rewards_allowed
            if rewards_allowed(caller):
                achievements.on_accept_race(caller, caller.db.stats, pcts, race)
            else:
                caller.db.creation_deferred_roll = dict(pcts)
        except Exception:
            pass
        if caller.location:
            caller.location.msg_contents("%s takes on the form of %s %s." % (
                caller.key, art, race["name"]), exclude=[caller])
        # Send fresh characters from the Hall of Races straight to Adventurer Guild Entrance.
        if caller.location and caller.location.tags.has("hall_of_races", category="holm_id"):
            from typeclasses.characters import adventurer_guild_start
            dest = adventurer_guild_start()
            if dest:
                caller.home = dest
                caller.msg("A silver portal carries you into Valenholm.")
                caller.move_to(dest, quiet=False)
        from world.reincarnation_portal import restart_tour_notice
        restart_tour_notice(caller)


class CmdStats(Command):
    """
    Show your race and stats.

    Usage:
      stats
    """

    key = "stats"
    aliases = ["stat", "attributes"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        self.caller.msg(R.format_stats(self.caller))


def race_commands():
    return [CmdRaces(), CmdRace(), CmdPickRace(), CmdRoll(), CmdAcceptRace(), CmdStats()]


class CmdRaceNumber(Command):
    """
    Pick a starter race by typing its number (1 to 27) in the Hall of Races.
    """

    key = "1"
    aliases = [str(i) for i in range(2, 28)]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        if route_gnosis_pick(caller, (self.cmdstring or "").strip()):
            return
        R.ensure_race(caller)
        loc = caller.location
        in_hall = bool(loc and ("hall of races" in (loc.key or "").lower() or getattr(loc.db, "is_hall_of_races", False)))
        if not in_hall and not R.is_unchosen(caller):
            caller.msg("You are not choosing a race right now. Type |whelp|n for commands.")
            return
        num = (self.cmdstring or "").strip()
        race = R.find_race(num)
        if not race:
            caller.msg("No starter race has number %s. Type |wraces|n to see the list." % num)
            return
        caller.msg(_race_sheet(caller, race))
        CmdRace()._pick(caller, race)
