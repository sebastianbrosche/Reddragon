"""
Race and stat-rolling commands for HOLM.

  races                     list starter races and the 3 quest-locked races
  race                      show your current race and stats
  race <name>               inspect a race
  race pick <name>          pick a race and roll its stats (also: pickrace, choose race)
  roll                      roll the pending race again, as often as you like
  accept                    lock in the pending race and rolled stats (also: yes, confirmrace)
  stats                     show your race and stats
"""

from evennia.commands.command import Command

from world import races as R


def _highlights(race):
    stats = race["stats"]
    highs = sorted(R.STATS, key=lambda s: -stats[s])
    top = ["%s %d" % (s, stats[s]) for s in highs if stats[s] > R.NORMAL][:2]
    low = ["%s %d" % (s, stats[s]) for s in reversed(highs) if stats[s] < R.NORMAL][:2]
    parts = []
    if top:
        parts.append("high " + ", ".join(top))
    if low:
        parts.append("low " + ", ".join(low))
    return "; ".join(parts) or "balanced 10s"


def _fits(race):
    if race["best_guilds"]:
        return ", ".join(race["best_guilds"])
    if race["good_guilds"]:
        return ", ".join(race["good_guilds"]) + " (decent)"
    return "no strong guild fit"


def _race_sheet(char, race):
    enr = R.enriched(race["name"])
    lines = ["%s%s" % (race["name"], " (quest-locked race)" if race["quest_only"] else "")]
    if enr and enr.get("height_cm") and enr.get("weight_kg"):
        lines.append("  Build: ~%d cm, ~%d kg" % (int(enr["height_cm"]), int(enr["weight_kg"])))
    if enr and enr.get("description"):
        lines.append(enr["description"])
    else:
        lines.append(race["traits"])
    lines.append("")
    lines.append("  Stat baselines (normal is 10):")
    for s in R.STATS:
        base = race["stats"][s]
        lines.append("    %-4s %-13s %3d   %6s vs normal" % (s, R.STAT_NAMES[s], base, R._plain_pct(R.pct_vs(base, R.NORMAL))))
    lines.append("")
    lines.append("  Racial special: %s" % race["special"])
    if enr and isinstance(enr.get("perk"), dict):
        perk = enr["perk"]
        lines.append("  Passive perk: %s: %s" % (perk.get("name", ""), perk.get("summary", "")))
    if enr and enr.get("homeland"):
        lines.append("  Homeland: %s" % enr["homeland"])
    lines.append("  Best guild fits: %s" % _fits(race))
    if race["quest_only"]:
        unlocked = R.can_pick(char, race)
        lines.append("  Unlock: %s %s" % (race["unlock_hint"], "You have unlocked it." if unlocked else "You have not unlocked it yet."))
        if race["estimated"]:
            lines.append("  Note: the old race tables list this race but give no stat row, so these baselines are HOLM estimates.")
    lines.append("")
    lines.append("  Pick it and roll your stats with: race pick %s" % race["name"].lower())
    return "\n".join(lines)


def _prompt():
    return "Type |wroll|n to roll again, or |waccept|n (or |wyes|n) to lock in these stats."


class CmdRaces(Command):
    """
    List the races of HOLM.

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
        lines = ["Your race: %s" % R.current_race(caller), ""]
        lines.append("Starter races (baseline stats, normal is 10):")
        for idx, race in enumerate(R.ordered_starter_races(), 1):
            lines.append("  %2d. %-11s %-32s best: %s" % (idx, race["name"], _highlights(race), _fits(race)))
        lines.append("")
        lines.append("Rare quest-locked races (earned by completing a quest):")
        for race in R.QUEST_RACES:
            mark = "unlocked" if R.can_pick(caller, race) else "locked"
            lines.append("  %-15s %-30s best: %s [%s]" % (race["name"], _highlights(race), _fits(race), mark))
        lines.append("")
        lines.append("Inspect a race with: race <name>. Pick one and roll stats with: race pick <name>.")
        caller.msg("\n".join(lines))


class CmdRace(Command):
    """
    Show your race, inspect a race, or pick a race and roll its stats.

    Usage:
      race
      race <name>
      race pick <name>
      pickrace <name>
      choose race <name>
    """

    key = "race"
    aliases = ["choose race"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        R.ensure_race(caller)
        args = self.args.strip()
        cmd = (self.cmdstring or "").lower()
        pick = cmd in ("pickrace", "choose race")
        words = args.split()
        inspect_only = False
        if words and words[0].lower() in ("info", "inspect", "view", "show"):
            inspect_only = True
            words = words[1:]
        elif words and words[0].lower() in ("pick", "choose", "become"):
            pick = True
            words = words[1:]
        name = " ".join(words)
        if not name:
            if pick:
                caller.msg("Pick which race? Usage: race pick <name>. Type races to see them.")
                return
            caller.msg(R.format_stats(caller))
            pending = caller.db.pending_race
            if pending:
                caller.msg("You have a pending roll for %s. %s" % (pending, _prompt()))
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
        if not R.is_unchosen_race(current) and current.lower() != race["name"].lower():
            caller.msg("You are already %s %s. To change race you must reincarnate first (type reincarnate), which resets your race for a fresh pick and stat roll." % (
                "an" if current[0] in "AEIOU" else "a", current))
            return
        if current.lower() == race["name"].lower():
            caller.msg("You are already %s %s. Reincarnate to pick a race and roll again." % (
                "an" if current[0] in "AEIOU" else "a", current))
            return
        rolled, pcts = R.roll_stats(race)
        caller.db.pending_race = race["name"]
        caller.db.pending_stats = rolled
        caller.db.pending_pcts = pcts
        caller.msg("You stand before the statue of the %s and feel its nature settle over you." % race["name"])
        caller.msg(R.format_roll(race, rolled, pcts))
        caller.msg(_prompt())
        try:
            from world import achievements

            achievements.on_roll(caller, rolled, pcts, race)
        except Exception:
            pass


class CmdPickRace(CmdRace):
    key = "pick race"
    aliases = []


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
            caller.msg("You are not picking a race right now. Start with: race pick <name> (type races to see them).")
            return
        rolled, pcts = R.roll_stats(race)
        caller.db.pending_stats = rolled
        caller.db.pending_pcts = pcts
        caller.msg(R.format_roll(race, rolled, pcts, title="New stat roll for %s %s" % (
            "an" if race["name"][0] in "AEIOU" else "a", race["name"])))
        caller.msg(_prompt())
        try:
            from world import achievements

            achievements.on_roll(caller, rolled, pcts, race)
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
            caller.msg("You have no race roll waiting to be accepted. Start with: race pick <name>.")
            return
        if not R.can_pick(caller, race):
            caller.msg("%s is a rare quest-locked race. %s" % (race["name"], race["unlock_hint"]))
            return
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
        caller.msg("The statue's essence flows into you. You are now %s %s." % (
            "an" if race["name"][0] in "AEIOU" else "a", race["name"]))
        caller.msg(R.format_roll(race, caller.db.stats, pcts, title="Your final stats as %s %s" % (
            "an" if race["name"][0] in "AEIOU" else "a", race["name"])))
        caller.msg("Hit Points: %d (%d). Spell Points: %d (%d)." % (
            int(caller.db.hp), int(caller.db.max_hp), int(caller.db.sp), int(caller.db.max_sp)))
        try:
            from world import achievements

            achievements.on_accept_race(caller, caller.db.stats, pcts, race)
        except Exception:
            pass
        if caller.location:
            caller.location.msg_contents("%s takes on the form of %s %s." % (
                caller.key, "an" if race["name"][0] in "AEIOU" else "a", race["name"]), exclude=[caller])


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
