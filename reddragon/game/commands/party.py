"""
Party commands for HOLM (Sebastian, 30 Dec 2026).

  all parties / parties          list every party
  party create [name] [invite]   form a party (invite = invite only)
  party invite <player>
  party join <leader or party>
  party leave
  party kick <player>
  party disband
  party open / party close
  party score / pscore
  party position <player> <1-6>  (party pos), position 1 is the tank
  party songs                    songs and wards currently on you
  sing <song>                    Bard party songs
  party ward / aegis dome        Abjurer party area ward
  weaken <target>                Abjurer or Witch
  probe <target>                 Witch (sense weakness)
"""

from evennia.commands.command import Command

from world import party_buffs, party_dice, party_hints, party_social, party_system


def _say(caller, text):
    if text:
        caller.msg(text)


class CmdAllParties(Command):
    """
    List every party in HOLM.

    Usage:
      all parties
      parties
    """

    key = "all parties"
    aliases = ["parties", "party list", "allparties"]
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        self.caller.msg(party_system.list_parties_text())


class CmdParty(Command):
    """
    Adventuring parties.

    Usage:
      party help
      party hints off | party hints on
      party create [name] [invite]
      party invite <player>
      party join <leader or party>
      party leave
      party kick <player>
      party disband
      party open | party close
      party score
      party position <player> <1-6>
      party songs
      party ward
      party follow [player] | party follow off
      party assist [player]
      pt <message> | party chat <message>
      party dice [item]
      pdice [item]
      party dice log

    Party dice: every member of your party rolls 1 to 100,
    wherever they are. The highest roll wins. Ties at the
    top are rerolled between the tied players.
    Name an item you carry to roll for that item, then hand
    it to the winner with give <item> to <player>.
    party dice log shows the last 10 rolls.

    Position 1 is the tank. Monsters fighting the party
    turn on the tank, even if someone else is the leader.
    Positions 1 and 2 are the front row, 3 to 6 the back.
    """

    key = "party"
    aliases = ["pscore"]
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        caller = self.caller
        caller.ndb._defer_party_hints = True
        try:
            return self._run()
        finally:
            caller.ndb._defer_party_hints = False
            party_hints.flush(caller)

    def _run(self):
        caller = self.caller
        if (self.cmdstring or "").lower() == "pscore":
            caller.msg(party_system.score_text(caller))
            return
        args = (self.args or "").strip()
        if not args or args.lower() in ("status", "score", "info"):
            if not args:
                caller.msg(self.__doc__.strip())
                if party_system.party_of(caller):
                    caller.msg(party_system.score_text(caller))
                return
            caller.msg(party_system.score_text(caller))
            return
        parts = args.split(None, 1)
        sub = parts[0].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""

        if sub in ("help", "?"):
            caller.msg(party_hints.help_text(caller))
            return
        if sub == "hints":
            caller.msg(party_hints.toggle(caller, rest))
            return
        if sub == "dice":
            party_dice.roll_party_dice(caller, rest)
            return
        if sub in ("follow", "unfollow"):
            ok, msg = party_social.follow(caller, "off" if sub == "unfollow" else rest)
            _say(caller, msg)
            if ok:
                party_hints.safe(party_hints.learn, caller, ["party_follow"])
            return
        if sub == "assist":
            if party_social.assist(caller, rest):
                party_hints.safe(party_hints.learn, caller, ["party_assist"])
            return
        if sub == "chat":
            if party_social.chat(caller, rest):
                party_hints.safe(party_hints.learn, caller, ["party_chat"])
            return
        if sub == "create":
            open_party = True
            words = rest.split()
            if words and words[-1].lower() in ("invite", "closed", "private", "invite-only"):
                open_party = False
                words = words[:-1]
            party, msg = party_system.create_party(caller, " ".join(words), open_party=open_party)
            _say(caller, msg)
            if party and not open_party:
                caller.msg("%s is invite only." % party["name"])
            return
        if sub == "invite":
            target = party_system.find_player(rest) if rest else None
            if rest and target is None:
                target = caller.search(rest, quiet=True)
                target = target[0] if isinstance(target, list) and target else (target if not isinstance(target, list) else None)
            ok, msg = party_system.invite(caller, target)
            _say(caller, msg)
            if ok:
                party_hints.safe(party_hints.learn, caller, ["party_invite"])
            return
        if sub == "join":
            ok, msg = party_system.join_party(caller, rest)
            _say(caller, msg)
            return
        if sub == "leave":
            ok, msg = party_system.leave_party(caller)
            _say(caller, msg)
            if ok:
                party_hints.safe(party_hints.learn, caller, ["party_leave"])
            return
        if sub == "kick":
            party = party_system.party_of(caller)
            target = None
            if party:
                for m in party_system.members_of(party):
                    if m.key.lower() == rest.lower():
                        target = m
                if target is None:
                    hits = [m for m in party_system.members_of(party) if m.key.lower().startswith(rest.lower())]
                    target = hits[0] if len(hits) == 1 and rest else None
            ok, msg = party_system.kick(caller, target)
            _say(caller, msg)
            return
        if sub == "disband":
            ok, msg = party_system.disband(caller)
            _say(caller, msg)
            return
        if sub in ("open", "close"):
            ok, msg = party_system.set_open(caller, sub == "open")
            _say(caller, msg)
            return
        if sub in ("position", "pos"):
            words = rest.rsplit(None, 1)
            if len(words) != 2:
                caller.msg("Usage: party position <player> <1-6>")
                return
            party = party_system.party_of(caller)
            target = None
            if party:
                name = words[0].strip().lower()
                if name in ("me", "self"):
                    target = caller
                else:
                    ms = party_system.members_of(party)
                    exact = [m for m in ms if m.key.lower() == name]
                    hits = exact or [m for m in ms if m.key.lower().startswith(name)]
                    target = hits[0] if len(hits) == 1 else None
            ok, msg = party_system.set_position(caller, target, words[1])
            _say(caller, msg)
            if ok:
                party_hints.safe(party_hints.learn, caller, ["party_change_position"])
            return
        if sub in ("list", "all"):
            caller.msg(party_system.list_parties_text())
            return
        if sub == "songs":
            caller.msg(party_buffs.active_songs_text(caller))
            return
        if sub == "ward":
            ok, msg = party_buffs.cast_party_ward(caller)
            _say(caller, msg)
            return
        caller.msg("Unknown party option. Try: party help.")


class CmdSing(Command):
    """
    Sing a Bard party song for your party in the room.

    Usage:
      sing blades | iron | clarity | vigor
      sing

    Songs last 5 to 8 minutes, longer with mastery.
    Sing again before a song ends to refresh it.
    """

    key = "sing"
    aliases = ["song", "play song"]
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        ok, msg = party_buffs.sing(self.caller, self.args)
        _say(self.caller, msg)


class CmdPartyWard(Command):
    """
    Raise an Abjurer aegis dome over your party.

    Usage:
      aegis dome
      party ward

    Reduces area spell damage taken by the party by
    45% to 75%, depending on mastery, for 5 minutes.
    """

    key = "aegis dome"
    aliases = ["aegisdome", "dome"]
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        ok, msg = party_buffs.cast_party_ward(self.caller)
        _say(self.caller, msg)


class CmdWeaken(Command):
    """
    Weaken a monster (Abjurer or Witch).

    Usage:
      weaken <target>

    Lowers the monster's damage and resistances for
    2 minutes. Abjurer and Witch weaken stack.
    """

    key = "weaken"
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        ok, msg = party_buffs.weaken(self.caller, self.args)
        _say(self.caller, msg)


class CmdProbe(Command):
    """
    Probe a monster's weaknesses (Witch).

    Usage:
      probe <target>
      sense weakness <target>
    """

    key = "probe"
    aliases = ["sense weakness"]
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        ok, msg = party_buffs.probe(self.caller, self.args)
        _say(self.caller, msg)


class CmdPartyDice(Command):
    """
    Roll party dice to decide who gets a piece of loot.

    Usage:
      party dice [item]
      pdice [item]
      party dice log

    The whole party rolls 1 to 100, including members in
    other rooms. Highest roll wins. If the top roll is tied,
    only the tied players roll again.
    Collect the loot first, then roll once for each item.
    Hand the item to the winner yourself:
      give <item> to <player>
    Every roll and reroll is shown to the whole party.
    """

    key = "party dice"
    aliases = ["pdice"]
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        party_dice.roll_party_dice(self.caller, (self.args or "").strip())


class CmdPartyChat(Command):
    """
    Send a message to everyone in your party.

    Usage:
      pt <message>
      party chat <message>

    Only your current party hears it.
    """

    key = "pt"
    aliases = ["party chat"]
    locks = "cmd:all()"
    help_category = "Party"

    def func(self):
        if party_social.chat(self.caller, self.args):
            party_hints.safe(party_hints.learn, self.caller, ["party_chat"])


def party_commands():
    return [CmdAllParties(), CmdParty(), CmdPartyDice(), CmdPartyChat(), CmdSing(), CmdPartyWard(), CmdWeaken(), CmdProbe()]
