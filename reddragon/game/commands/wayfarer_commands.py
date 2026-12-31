"""
Wayfarer commands (31 Dec 2026): Acrobat arts, Bard songs support, Bartender
drinks, Cosmologist items, wards, lodestones and travel.

No em dashes or en dashes.
"""

from evennia import Command

from world import wayfarer as W


def _say(char, msg):
    if msg:
        char.msg(msg)


class CmdWayfarer(Command):
    """
    See your Wayfarer progress, or choose a path.

    Usage:
      wayfarer
      wayfarer path bard
      wayfarer path cosmologist
      wayfarer songs
    """

    key = "wayfarer"
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        char = self.caller
        args = (self.args or "").strip().lower()
        if not W.is_wayfarer(char):
            char.msg("You are not a Wayfarer.")
            return
        if args.startswith("path"):
            char.msg(W.choose_path(char, args[4:]))
            return
        if args.startswith("song"):
            char.msg(W.songs_text(char))
            return
        char.msg(W.status(char))


class CmdAcrobat(Command):
    """
    Acrobat arts.

    Usage:
      acrobat light | darkness | sleight of hand <item>
      limber up | acrobat stance | essence eye | stealth
      trick punch <target>
      disillusionment
      recent performances [person]
    """

    key = "limber up"
    aliases = ["acrobat light", "snap light", "darkness", "sleight of hand", "acrobat stance",
               "essence eye", "stealth", "trick punch", "disillusionment",
               "recent performances"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        char = self.caller
        verb = self.cmdstring.lower()
        if verb in ("acrobat light", "snap light"):
            verb = "light"
        args = (self.args or "").strip()
        if verb == "trick punch":
            target = char.search(args) if args else None
            if args and not target:
                return
            _say(char, W.trick_punch(char, target))
            return
        if verb == "disillusionment":
            char.msg(W.disillusion(char))
            return
        if verb == "recent performances":
            target = char.search(args) if args else None
            if args and not target:
                return
            char.msg(W.recent_performances(char, target))
            return
        if verb == "sleight of hand":
            if not W.knows(char, "sleight of hand"):
                char.msg(W.not_known_msg(char, "sleight of hand"))
                return
            if not args:
                char.msg("Pick up what?")
                return
            obj = char.search(args, location=char.location)
            if not obj:
                return
            obj.move_to(char, quiet=True)
            char.msg(W.pick(W.ACROBAT_LINES["sleight"]))
            if char.location:
                char.location.msg_contents("%s stoops for a moment." % char.key, exclude=[char])
            return
        _say(char, W.acrobat_art(char, verb))


class CmdRefreshSongs(Command):
    """
    Refresh every song you sang that is still playing nearby.

    Usage:
      refresh songs
    """

    key = "refresh songs"
    aliases = ["songs refresh", "encore"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        _say(self.caller, W.refresh_songs(self.caller))


class CmdBrew(Command):
    """
    Bartender: brew a drink that can be sold for gold.

    Usage:
      brew drink inspiration | motivation | feast | putrid | foul
      brew
    """

    key = "brew drink"
    aliases = ["bartender brew"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        _say(self.caller, W.brew(self.caller, self.args))


class CmdThrowDrink(Command):
    """
    Throw a putrid or foul drink at a monster.

    Usage:
      throw drink <putrid|foul> at <monster>
    """

    key = "throw drink"
    aliases = ["hurl drink"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        _say(self.caller, W.throw_drink(self.caller, self.args))


class CmdCosmoArts(Command):
    """
    Cosmologist item, ward and travel arts.

    Usage:
      identify <item>
      create navigation stone [here]
      mark star
      star recall
      word of recall
      guild portal
      relocate [party]
      heavy weight [person]
      star summon <person>
      party summon
      accept summon
      rune ward | moon ward
      remove enchantment <item>
      disenchant armor <item> | disenchant weapon <item>
      create enchantment stone <enchant>
      use enchantment stone <stone> on <item>
      enchant <item> with <enchant>
    """

    key = "identify"
    aliases = ["create navigation stone", "mark star", "star recall",
               "word of recall", "relocate", "heavy weight", "star summon",
               "party summon", "accept summon", "rune ward", "moon ward",
               "remove enchantment", "disenchant armor", "disenchant weapon",
               "create enchantment stone", "use enchantment stone"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        char = self.caller
        verb = self.cmdstring.lower()
        args = (self.args or "").strip()
        if verb == "identify":
            item = char.search(args) if args else None
            if args and not item:
                return
            _say(char, W.identify(char, item))
        elif verb == "create navigation stone":
            _say(char, W.make_lodestone(char, args))
        elif verb == "mark star":
            if not W.knows(char, "create navigation stone"):
                char.msg(W.not_known_msg(char, "create navigation stone"))
                return
            char.msg(W.mark_star(char))
        elif verb == "star recall":
            _say(char, W.star_recall(char))
        elif verb == "word of recall":
            _say(char, W.word_of_recall(char))
        elif verb == "relocate":
            _say(char, W.relocate(char, args))
        elif verb == "heavy weight":
            target = char.search(args) if args else None
            if args and not target:
                return
            _say(char, W.heavy_weight(char, target))
        elif verb == "star summon":
            _say(char, W.summon(char, args))
        elif verb == "party summon":
            _say(char, W.summon(char, "party", party=True))
        elif verb == "accept summon":
            char.msg(W.accept_summon(char))
        elif verb in ("rune ward", "moon ward"):
            _say(char, W.ward(char, verb))
        elif verb == "remove enchantment":
            item = char.search(args) if args else None
            if args and not item:
                return
            _say(char, W.remove_enchantment(char, item))
        elif verb in ("disenchant armor", "disenchant weapon"):
            item = char.search(args) if args else None
            if args and not item:
                return
            _say(char, W.disenchant(char, item, "armor" if verb.endswith("armor") else "weapon"))
        elif verb == "create enchantment stone":
            _say(char, W.make_enchantment_stone(char, args))
        elif verb == "use enchantment stone":
            if " on " not in args.lower():
                char.msg("Use which stone on what? Use: use enchantment stone <stone> on <item>.")
                return
            i = args.lower().index(" on ")
            stone = char.search(args[:i].strip())
            if not stone:
                return
            item = char.search(args[i + 4:].strip())
            if not item:
                return
            _say(char, W.use_enchantment_stone(char, stone, item))


def wayfarer_commands():
    return [CmdWayfarer(), CmdAcrobat(), CmdRefreshSongs(), CmdBrew(),
            CmdThrowDrink(), CmdCosmoArts()]
