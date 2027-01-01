"""
Monster and corpse typeclasses for HOLM town monsters.

A Monster is a character that cannot be puppeted. It carries its spawn slot,
level, hit points, damage range and experience reward as Attributes.
A Corpse is a fixed object left where a monster died. It can be looked at
and looted, and it decays after a few minutes.
"""

from typeclasses.characters import Character
from typeclasses.objects import Object


MONSTER_FAMILY_ALIASES = (
    (("toad",), ("frog", "amphibian")),
    (("frog",), ("toad", "amphibian")),
    (("caterpillar", "beetle", "wasp", "moth", "ant", "roach", "cockroach",
      "spider", "grub", "larva", "maggot", "fly", "gnat", "mantis", "centipede"), ("bug", "insect")),
    (("rat", "mouse", "vole", "squirrel", "ferret", "weasel"), ("rodent", "vermin")),
    (("gull", "seagull", "sparrow", "pigeon", "crow", "hawk", "owl", "chick", "sandpiper"), ("bird",)),
    (("eel", "guppy", "minnow", "sardine", "perch", "pufferfish"), ("fish",)),
    (("crab", "shrimp", "crayfish", "lobster"), ("shellfish", "crustacean")),
    (("wolf", "hound", "fox"), ("canine", "dog")),
    (("cat", "kitten", "lynx", "panther"), ("feline", "cat")),
    (("snake", "viper", "cobra", "serpent", "adder"), ("snake",)),
    (("slime", "ooze", "jelly"), ("slime", "ooze")),
    (("bunny", "hare"), ("rabbit",)),
)


def ensure_family_aliases(mob):
    """Attach family aliases (e.g. toad -> frog, caterpillar -> bug) via Evennia aliases."""
    if mob is None or not hasattr(mob, "aliases"):
        return
    names = [str(getattr(mob, "key", "") or "").lower()]
    try:
        names.extend(str(a).lower() for a in mob.aliases.all())
    except Exception:
        pass
    joined = " ".join(names)
    existing = set(names)
    for triggers, extras in MONSTER_FAMILY_ALIASES:
        if any(t in joined for t in triggers):
            for ex in extras:
                if ex not in existing:
                    mob.aliases.add(ex)
                    existing.add(ex)


def condition_line(hp, max_hp, pronoun="It"):
    from world import player_stats

    if max_hp <= 0:
        return "%s is in awful shape." % pronoun
    pct = 100.0 * max(0, int(hp)) / float(max_hp)
    cond = player_stats.health_condition_for_pct(pct)
    verb = "are" if pronoun == "They" else "is"
    return "%s %s %s." % (pronoun, verb, cond)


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


def _grade_spawned_monster(pk):
    try:
        from evennia.objects.models import ObjectDB as _ODB
        _m = _ODB.objects.filter(id=pk).first()
        if _m is not None:
            ensure_family_aliases(_m)
    except Exception:
        pass
    from evennia.objects.models import ObjectDB
    from world.monster_grading import grade_starter_hp

    mob = ObjectDB.objects.filter(id=pk).first()
    if mob is not None:
        try:
            grade_starter_hp(mob)
            from world.monster_grading import limit_monster_damage
            limit_monster_damage(mob)
        finally:
            _enforce_island_species(mob, force=True)


def _enforce_island_species(mob, force=False):
    if mob is None:
        return
    from world.island_species_runtime import enforce
    try:
        enforce(mob, force=force)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


class Monster(Character):
    """A hostile town monster."""

    def at_object_creation(self):
        self.locks.add("puppet:false()")
        self.locks.add("get:false()")
        self.db.is_monster = True
        from evennia.utils.utils import delay
        from django.db import transaction

        pk = self.pk
        transaction.on_commit(lambda: delay(0.05, _grade_spawned_monster, pk))

    def at_post_move(self, source_location, move_type="move", **kwargs):
        from world.monster_grading import grade_starter_hp
        grade_starter_hp(self)
        # A freshly created monster may still be waiting for its spawn data.
        if source_location is not None:
            dest = self.location
            if dest is not None:
                from world import island_species_runtime as species
                try:
                    a = species.island_of(source_location)
                    b = species.island_of(dest)
                    if a != b:
                        species.enforce(self, force=True)
                except Exception:
                    from evennia.utils import logger
                    logger.log_trace()
        return super().at_post_move(source_location, move_type=move_type, **kwargs)

    def _short_move_name(self):
        from world import combat_prose
        if self.db.companion_name:
            return str(self.db.companion_name)
        return combat_prose.short_combat_name(self).capitalize()

    def announce_move_from(self, destination, msg=None, mapping=None, move_type="move", **kwargs):
        """Mobs leave without directions: 'Mongrel leaves.'"""
        if not self.location or self.db.corpse_roach_expires_at:
            return
        self.location.msg_contents("%s leaves." % self._short_move_name(), exclude=(self,), from_obj=self)

    def announce_move_to(self, source_location, msg=None, mapping=None, move_type="move", **kwargs):
        """Mobs enter without directions: 'Mongrel enters.'"""
        if not self.location or self.db.corpse_roach_expires_at:
            return
        self.location.msg_contents("%s enters." % self._short_move_name(), exclude=(self,), from_obj=self)

    def tier_name(self):
        _enforce_island_species(self)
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
        name = self.tier_name()
        try:
            from world.dog_companion import companion_tag
            tag = companion_tag(self)
            if tag and self.db.companion_name:
                base = str(self.db.short_name or self.key)
                if not base.lower().startswith(("a ", "an ", "the ")):
                    base = ("an " if base[:1].lower() in "aeiou" else "a ") + base
                name = "%s, %s" % (self.db.companion_name, base)
            if tag:
                name = "%s (%s)" % (name, tag)
        except Exception:
            pass
        return name

    def pronoun(self):
        g = str(getattr(self.db, "gender", "") or "").strip().lower()
        if g in ("male", "m", "he"):
            return "He"
        if g in ("female", "f", "she"):
            return "She"
        return "It"

    def format_equipment_box(self):
        """Render the canonical IOM dashed equipment box for gear worn/wielded by this mob."""
        entries = []
        worn = getattr(self.db, "worn", None) or {}
        if isinstance(worn, dict):
            for slot, item in worn.items():
                if not item:
                    continue
                name = item.key if hasattr(item, "key") else str(item)
                entries.append("%s (%s)" % (name, str(slot).replace("_", " ")))
        wielded = getattr(self.db, "wielded", None)
        if wielded:
            name = wielded.key if hasattr(wielded, "key") else str(wielded)
            label = "%s (right hand)" % name
            if label not in entries:
                entries.append(label)
        eq_list = getattr(self.db, "equipment", None) or []
        for entry in eq_list:
            if isinstance(entry, (tuple, list)) and len(entry) >= 2:
                entries.append("%s (%s)" % (entry[0], str(entry[1]).replace("_", " ")))
            elif isinstance(entry, str) and entry.strip():
                entries.append(entry.strip())
        if not entries:
            return ""
        bar = "   " + ("-" * 72)
        lines = [bar]
        for row in entries:
            centered = row[:68].center(68)
            lines.append("   - %s -" % centered)
        lines.append(bar)
        return "\n".join(lines)

    def return_appearance(self, looker, **kwargs):
        _enforce_island_species(self)
        if self.db.corpse_roach_expires_at:
            lines = ["A cockroach."]
        else:
            lines = [self.db.desc or "You see nothing special."]
        from commands.preferences import color_enabled
        if color_enabled(looker):
            lines[0] = "|w%s|n" % str(lines[0])
        level = int(self.db.level or 1)
        word = tier_word(level)
        from world import dog_companion
        companion = dog_companion.is_companion(self)
        if companion and self.db.companion_name:
            from world.formatting import wrap_plain
            lines.extend(wrap_plain("%s wears a leather collar from Sisong." % self.db.companion_name, 38))
        if companion:
            lines.append("Level %d. Condition: %s." % (dog_companion.dog_level(self), dog_companion.condition_word(self)))
        elif word:
            lines.append("It is a %s foe, level %d." % (word, level))
        else:
            lines.append("It is level %d." % level)
        eq_box = self.format_equipment_box()
        if eq_box:
            lines.append("")
            lines.append(eq_box)
        if not companion:
            lines.append(condition_line(int(self.db.hp or 0), int(self.db.max_hp or 1), pronoun=self.pronoun()))
            try:
                from world import mob_reboot_kits
                lines.extend(mob_reboot_kits.format_mob_scout_lines(self, detailed=False))
            except Exception:
                pass
        from world.scuffles import injury_line
        injury = injury_line(self)
        if injury:
            from world.formatting import wrap_plain
            lines.extend(wrap_plain(injury, width=38))
        res = getattr(self.db, "darwin_resist", None)
        if hasattr(res, "items") and res:
            parts = ["%s (%d%%)" % (k, int(round(float(v) * 100))) for k, v in sorted(res.items()) if float(v) > 0]
            if parts:
                lines.append("|yDarwinistic adaptation: scarred hide resists %s. Switch weapons or spells.|n" % ", ".join(parts))
        return "\n".join(lines)


def _coin_phrase(bronze, silver, gold=0):
    # Gold-only economy: older bronze and silver coins count as gold.
    total = int(gold or 0) + int(silver or 0) + int(bronze or 0)
    if not total:
        return "Nothing"
    return "%d gold coin%s" % (total, "" if total == 1 else "s")


class Corpse(Object):
    """The remains of a slain monster."""

    def at_object_creation(self):
        self.locks.add("get:false()")
        self.db.is_corpse = True

    def get_display_name(self, looker=None, **kwargs):
        from world.corpse_cockroaches import is_player_corpse
        if is_player_corpse(self):
            return "The lifeless body of %s lies on the ground." % (self.db.short_name or self.key)
        return "A corpse lies on the ground."

    def return_appearance(self, looker, **kwargs):
        lines = ["This corpse used to be:", self.db.source_desc or "You see nothing special.", "It contains:"]
        if self.db.looted:
            lines.append("  Nothing")
        else:
            lines.append("  " + _coin_phrase(int(self.db.bronze or 0), int(self.db.silver or 0), int(self.db.gold or 0)))
            if self.db.flavor_loot:
                lines.append("  " + self.db.flavor_loot)
        for item in self.contents:
            if item.db.dropped_healing_potion:
                lines.append("  " + item.key)
        return "\n".join(lines)
