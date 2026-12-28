"""
Monster and corpse typeclasses for HOLM town monsters.

A Monster is a character that cannot be puppeted. It carries its spawn slot,
level, hit points, damage range and experience reward as Attributes.
A Corpse is a fixed object left where a monster died. It can be looked at
and looted, and it decays after a few minutes.
"""

from typeclasses.characters import Character
from typeclasses.objects import Object


def condition_line(hp, max_hp):
    if max_hp <= 0:
        return "It is in awful condition."
    ratio = hp / float(max_hp)
    if ratio >= 0.99:
        return "It is in excellent shape."
    if ratio >= 0.75:
        return "It has a few bruises."
    if ratio >= 0.5:
        return "It has some small wounds and bruises."
    if ratio >= 0.25:
        return "It has quite a few wounds."
    if ratio > 0.1:
        return "It is bleeding freely from many wounds."
    return "It is in awful condition."


def tier_word(level):
    """Earned Darwinism rebirth title for each monster level past level 1."""
    level = int(level or 1)
    if level >= 12:
        return "dreaded"
    if level >= 8:
        return "relentless"
    if level == 7:
        return "grizzled"
    if level == 6:
        return "battle-scarred"
    if level == 5:
        return "veteran"
    if level == 4:
        return "experienced"
    if level == 3:
        return "hardened"
    if level == 2:
        return "seasoned"
    return ""


class Monster(Character):
    """A hostile town monster."""

    def at_object_creation(self):
        self.locks.add("puppet:false()")
        self.locks.add("get:false()")
        self.db.is_monster = True

    def _short_move_name(self):
        from world import combat_prose
        return combat_prose.short_combat_name(self).capitalize()

    def announce_move_from(self, destination, msg=None, mapping=None, move_type="move", **kwargs):
        """Mobs leave without directions: 'Mongrel leaves.'"""
        if not self.location:
            return
        self.location.msg_contents("%s leaves." % self._short_move_name(), exclude=(self,), from_obj=self)

    def announce_move_to(self, source_location, msg=None, mapping=None, move_type="move", **kwargs):
        """Mobs enter without directions: 'Mongrel enters.'"""
        if not self.location:
            return
        self.location.msg_contents("%s enters." % self._short_move_name(), exclude=(self,), from_obj=self)

    def tier_name(self):
        base = self.db.short_name or self.key
        if self.attributes.get("proper_name"):
            return base
        word = tier_word(int(self.db.level or 1))
        if not word:
            return base
        article = ""
        rest = base
        for art in ("a ", "an ", "the "):
            if base.startswith(art):
                article = art
                rest = base[len(art):]
                break
        name = word + " " + rest
        if article:
            article = "an " if name[0].lower() in "aeiou" else "a "
        return article + name

    def get_display_name(self, looker=None, **kwargs):
        return self.tier_name()

    def return_appearance(self, looker, **kwargs):
        lines = [self.db.desc or "You see nothing special."]
        level = int(self.db.level or 1)
        word = tier_word(level)
        if word:
            lines.append("It is a %s foe, level %d." % (word, level))
        else:
            lines.append("It is level %d." % level)
        lines.append(condition_line(int(self.db.hp or 0), int(self.db.max_hp or 1)))
        res = getattr(self.db, "darwin_resist", None)
        if hasattr(res, "items") and res:
            parts = ["%s (%d%%)" % (k, int(round(float(v) * 100))) for k, v in sorted(res.items()) if float(v) > 0]
            if parts:
                lines.append("|yDarwinistic adaptation: scarred hide resists %s. Switch weapons or spells.|n" % ", ".join(parts))
        return "\n".join(lines)


def _coin_phrase(bronze, silver, gold=0):
    parts = []
    if gold:
        parts.append("%d gold coin%s" % (gold, "" if gold == 1 else "s"))
    if silver:
        parts.append("%d silver coin%s" % (silver, "" if silver == 1 else "s"))
    if bronze:
        parts.append("%d bronze coin%s" % (bronze, "" if bronze == 1 else "s"))
    if not parts:
        return "Nothing"
    return ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 2 else " and ".join(parts)


class Corpse(Object):
    """The remains of a slain monster."""

    def at_object_creation(self):
        self.locks.add("get:false()")
        self.db.is_corpse = True

    def get_display_name(self, looker=None, **kwargs):
        return "The lifeless body of %s lies on the ground." % (self.db.short_name or self.key)

    def return_appearance(self, looker, **kwargs):
        lines = ["This corpse used to be:", self.db.source_desc or "You see nothing special.", "It contains:"]
        if self.db.looted:
            lines.append("  Nothing")
        else:
            lines.append("  " + _coin_phrase(int(self.db.bronze or 0), int(self.db.silver or 0), int(self.db.gold or 0)))
            if self.db.flavor_loot:
                lines.append("  " + self.db.flavor_loot)
        return "\n".join(lines)
