"""
Wayfarer, Cosmologist and Adept of the Stones support commands (31 Dec 2026).

No curses here. Curses, blood magic and traps belong to other guilds.
No em dashes or en dashes.
"""

import time

from evennia import Command

WAYFARER = "Wayfarer"

# Cosmologist support abilities: key -> (min cosmologist or wayfarer guild level, sp cost, kind)
COSMO_ABILITIES = {
    "power word": (1, 12, "word"),
    "rune ward": (2, 18, "ward"),
    "mark place": (3, 20, "mark"),
    "rune circle": (4, 45, "circle"),
    "recall circle": (5, 45, "recall"),
    "star blessing": (6, 25, "bless"),
    "moon ward": (7, 30, "roomward"),
    "rune lantern": (8, 10, "light"),
    "constellation shield": (9, 35, "ward"),
    "fate thread": (10, 22, "bless"),
    "starlit mending": (12, 28, "heal"),
    "astral anchor": (14, 40, "anchor"),
}

COSMO_TEXT = {
    "power word": "You scratch a power word in the air. It hangs there, smug and useful.",
    "rune ward": "You draw a rune ward. It hums politely and refuses to explain itself.",
    "mark place": "You mark this place with a small star. The star looks pleased to be somewhere.",
    "rune circle": "You draw a rune circle. The floor agrees to be a door for a while.",
    "recall circle": "The rune circle remembers where you left your mark.",
    "star blessing": "You speak a star blessing. Everyone nearby stands a little straighter.",
    "moon ward": "You chalk a moon ward across the room. The room feels harder to bother.",
    "rune lantern": "A small rune lights itself and pretends it was always lit.",
    "constellation shield": "A ring of small stars settles around you, looking decorative and stubborn.",
    "fate thread": "You tie a fate thread to the party. It is thin, and it holds.",
    "starlit mending": "Starlight settles on the cuts. They close, slightly embarrassed.",
    "astral anchor": "You set an astral anchor. Leaving in a hurry becomes someone else's problem.",
}

WORD_LINES = [
    "The power word is short, and it does not repeat itself.",
    "It is not a curse. It is encouragement with better handwriting.",
]


def _gl(char, guild):
    try:
        from world import guild_menu as GM
        return int(GM.guild_level_of(char, guild) or 0)
    except Exception:
        return 0


def _is_support(char):
    from world import guild_lineup as GL
    if GL.is_wayfarer(char):
        return True
    cls = getattr(char.db, "char_class", None)
    if cls in ("Cosmologist", "Gilded Troupe"):
        return True
    mains = list(getattr(char.db, "main_guilds", None) or [])
    return "Cosmologist" in mains or "Gilded Troupe" in mains


def _support_level(char):
    return max(_gl(char, WAYFARER), _gl(char, "Cosmologist"), _gl(char, "Gilded Troupe"))


def _spend(char, cost):
    sp = int(getattr(char.db, "sp", 0) or 0)
    if sp < cost:
        char.msg("You need %d spell points for that. You have %d." % (cost, sp))
        return False
    char.db.sp = sp - cost
    return True


def _party(char):
    out = [char]
    try:
        from world import party
        members = None
        for name in ("members_of", "party_members", "get_party_members"):
            fn = getattr(party, name, None)
            if fn:
                members = fn(char)
                break
        for m in members or []:
            if m not in out:
                out.append(m)
    except Exception:
        pass
    return out


class CmdCosmo(Command):
    """
    Cosmologist support arts: power words, runes, circles, blessings and wards.

    Usage:
      power word
      rune ward
      mark place
      rune circle
      recall circle
      star blessing
      moon ward
      rune lantern
      constellation shield
      fate thread
      starlit mending
      astral anchor
      cosmologist
    """

    key = "cosmologist"
    aliases = list(COSMO_ABILITIES.keys()) + ["runes"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        char = self.caller
        verb = (self.cmdstring or "").strip().lower()
        if verb in ("cosmologist", "runes"):
            lines = ["Cosmologist support arts:"]
            for name, (lvl, sp, _kind) in COSMO_ABILITIES.items():
                lines.append("  %-22s level %d, %d SP" % (name, lvl, sp))
            char.msg("\n".join(lines))
            return
        if not _is_support(char):
            char.msg("Only a Wayfarer, Bard, or Cosmologist knows that art.")
            return
        need, cost, kind = COSMO_ABILITIES[verb]
        if _support_level(char) < need:
            char.msg("You learn %s at guild level %d." % (verb, need))
            return
        if not _spend(char, cost):
            return
        char.msg(COSMO_TEXT[verb])
        if kind in ("ward", "bless"):
            until = time.time() + 600
            for m in _party(char):
                m.db.cosmo_ward_until = until
                if m is not char:
                    m.msg("%s marks you with %s." % (char.key, verb))
        elif kind == "heal":
            for m in _party(char):
                mx = int(getattr(m.db, "max_hp", 0) or 0)
                m.db.hp = min(mx, int(getattr(m.db, "hp", 0) or 0) + max(8, mx // 10))
        elif kind == "mark":
            char.db.rune_mark = char.location
            char.msg("Marked: %s." % (char.location.key if char.location else "nowhere"))
        elif kind in ("circle", "recall"):
            dest = getattr(char.db, "rune_mark", None)
            if dest is None:
                char.msg("You have no marked place. Use mark place first.")
                char.db.sp = int(char.db.sp or 0) + cost
                return
            try:
                from world import room_lock
                _ok, _msg = room_lock.can_recall_out(char, char.location)
            except Exception:
                _ok, _msg = True, ""
            if not _ok:
                char.msg(_msg)
                char.db.sp = int(char.db.sp or 0) + cost
                return
            if kind == "circle":
                travelers = _party(char)
                for m in travelers:
                    if m.location != dest:
                        try:
                            from world import room_lock
                            _mok, _mmsg = room_lock.can_recall_out(m, m.location)
                        except Exception:
                            _mok, _mmsg = True, ""
                        from world import travel_eligibility

                        _voluntary = m is char
                        if not travel_eligibility.can_move_player(m, voluntary=_voluntary):
                            _mok = False
                            _mmsg = travel_eligibility.deny(m, voluntary=_voluntary)
                        if not _mok or float(getattr(m.db, "heavy_weight_until", 0) or 0) > time.time():
                            m.msg(_mmsg or "You are too heavy to be carried by the circle.")
                            continue
                        m.move_to(dest, quiet=True)
                        m.msg("The rune circle sets you down at %s." % dest.key)
            else:
                travelers = _party(char)
                home = char.location
                # recall brings marked party? Move party to the mark as well if circle.
                for m in travelers:
                    if m.location != dest:
                        try:
                            from world import room_lock
                            _mok, _mmsg = room_lock.can_recall_out(m, m.location)
                        except Exception:
                            _mok, _mmsg = True, ""
                        from world import travel_eligibility

                        _voluntary = m is char
                        if not travel_eligibility.can_move_player(m, voluntary=_voluntary):
                            _mok = False
                            _mmsg = travel_eligibility.deny(m, voluntary=_voluntary)
                        if not _mok or float(getattr(m.db, "heavy_weight_until", 0) or 0) > time.time():
                            m.msg(_mmsg or "You are too heavy to be carried by the circle.")
                            continue
                        m.move_to(dest, quiet=True)
                        m.msg("The circle recalls you to %s." % dest.key)
                del home
        elif kind == "roomward":
            if char.location:
                char.location.db.moon_ward_until = time.time() + 900
        elif kind == "light":
            char.db.rune_lantern_until = time.time() + 1200
        elif kind == "anchor":
            char.db.astral_anchor = char.location
        elif kind == "word":
            char.msg(WORD_LINES[0])


class CmdSing(Command):
    """
    Sing a Wayfarer or Bard song to lift the party.

    Usage:
      sing warsong
      sing hymn
      sing ballad
    """

    key = "sing"
    locks = "cmd:all()"
    help_category = "Guilds"

    SONGS = {
        "warsong": (6, "You sing a warsong. The party grips its weapons as if they were invited."),
        "hymn": (7, "You sing a hymn of clarity. Heads clear, which is unusual."),
        "ballad": (8, "You sing a glory ballad. Nobody admits it helped. It helped."),
    }

    def func(self):
        char = self.caller
        if not _is_support(char):
            char.msg("You hum. It does not count as a guild song.")
            return
        song = (self.args or "warsong").strip().lower()
        if song not in self.SONGS:
            char.msg("Sing warsong, hymn, or ballad.")
            return
        cost, text = self.SONGS[song]
        if not _spend(char, cost):
            return
        char.msg(text)
        until = time.time() + 480
        for m in _party(char):
            m.db.song_buff_until = until
            if m is not char:
                m.msg("%s sings for the party." % char.key)


class CmdEnchant(Command):
    """
    Enchant a piece of gear, or at Wayfarer guild level 100, everything a person wears.

    Usage:
      enchant <item>
      enchant person <name>
    """

    key = "enchant"
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        char = self.caller
        if not _is_support(char):
            char.msg("Enchanting is a Wayfarer art.")
            return
        args = (self.args or "").strip()
        if not args:
            char.msg("Enchant what? Usage: enchant <item>, or enchant person <name>.")
            return
        low = args.lower()
        if " with " in low:
            i = low.index(" with ")
            from world import wayfarer as W
            ench = W.resolve_enchant(args[i + 6:])
            if not ench:
                char.msg("Unknown enchant. Try: shrink weapon, enlarge weapon, flame coating, freezing touch, empower weapon, strengthen armor, power, speed, wit, elemental, magical, mystical.")
                return
            item = char.search(args[:i].strip())
            if not item:
                return
            msg = W.enchant_item(char, item, ench)
            if msg:
                char.msg(msg)
            return
        if args.lower().startswith("person "):
            if _support_level(char) < 100 and getattr(char.db, "char_class", None) == WAYFARER:
                char.msg("Enchanting a whole person needs Wayfarer guild level 100.")
                return
            if _support_level(char) < 20 and getattr(char.db, "char_class", None) != WAYFARER:
                char.msg("Enchanting a whole person needs the top of the Cosmologist path.")
                return
            target = char.search(args[7:].strip())
            if not target:
                return
            if not _spend(char, 1500):
                return
            count = 0
            for obj in list(target.contents):
                if getattr(obj.db, "worn", False) or getattr(obj.db, "wielded", False):
                    obj.db.enchant_bonus = int(getattr(obj.db, "enchant_bonus", 0) or 0) + 1
                    obj.db.enchant_kind = "protection and extra damage"
                    count += 1
            char.msg("You enchant everything %s is wearing. %d pieces take the work." % (target.key, count))
            return
        item = char.search(args)
        if not item:
            return
        if not _spend(char, 40):
            return
        item.db.enchant_bonus = int(getattr(item.db, "enchant_bonus", 0) or 0) + 1
        item.db.enchant_kind = "protection and extra damage"
        char.msg("You enchant %s with protection and a little extra damage, then hand the work back." % item.key)


class CmdForgeGem(Command):
    """
    Forge a focus crystal for Adept of the Stones. It lasts until the next reboot.
    The 15,000 spell point cost can be paid in parts.

    Usage:
      forge focus gem
      forge focus gem pay <spell points>
      forge focus gem gems
      forge focus gem status
    """

    key = "forge focus gem"
    aliases = ["forge gem", "focus gem", "create power crystal"]
    locks = "cmd:all()"
    help_category = "Guilds"

    COST = 15000

    def func(self):
        from world import druid_arts
        args = self.args
        if self.cmdstring == "create power crystal" and not (args or "").strip():
            args = "gems"
        msg = druid_arts.forge(self.caller, args)
        if msg:
            self.caller.msg(msg)


def lineup_commands():
    return [CmdCosmo(), CmdSing(), CmdEnchant(), CmdForgeGem()]
