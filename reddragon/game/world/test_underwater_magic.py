"""
Tests for the underwater magic rule: elemental spells fizzle underwater,
arcane and psionic spells work normally.

Run: cd game && evennia test --settings settings.py world.test_underwater_magic
No em dashes or en dashes.
"""

from evennia.utils.test_resources import EvenniaTest

from world import spells
from world import underwater_magic as UM


class UnderwaterMagicTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        c = self.char1
        c.db.char_class = "Arcane Evoker"
        c.db.level = 30
        c.db.guild_level = 20
        c.db.main_guild_levels = {"Arcane Evoker": 20}
        c.db.sp = c.db.max_sp = 500
        c.move_to(self.room1, quiet=True)
        self.said = []
        c.msg = lambda text=None, **kw: self.said.append(str(text))

    def test_room_flag(self):
        self.assertFalse(UM.room_is_underwater(self.room1))
        self.room1.db.is_underwater = True
        self.assertTrue(UM.room_is_underwater(self.room1))
        self.room1.db.is_underwater = False
        self.room1.db.underwater = True
        self.assertTrue(UM.room_is_underwater(self.room1))

    def test_elemental_classification(self):
        for key in ("fireball", "fire wave", "stone rain", "tornado", "lightning bolt",
                    "chain lightning", "wild flood", "cone of cold", "body of water",
                    "wall of lava", "eruption", "mist form", "black mist",
                    "project energy blast", "chain elemental bolts", "rock rain",
                    "hurl boulder", "call lightning", "thunderhead", "squall"):
            self.assertTrue(UM.is_elemental_spell(key, spells.SPELLS.get(key)), key)

    def test_arcane_and_psionic_allowed(self):
        for key in ("magic dart", "magic blast", "magic missile", "prismatic bolt",
                    "mind lance", "mind blast", "psychic wave", "psionic storm",
                    "mind rend", "dawn judgment", "siphon life"):
            self.assertFalse(UM.is_elemental_spell(key, spells.SPELLS.get(key)), key)
        self.assertFalse(UM.is_elemental_spell("mind control", {"element": "psionic"}))
        self.assertFalse(UM.is_elemental_spell("dominate mind", {"element": "psychic"}))

    def test_elemental_fizzles_without_spending_sp(self):
        self.char1.db.mastery = {"fire wave": 50, "magic dart": 50}
        self.room1.db.is_underwater = True
        before = int(self.char1.db.sp)
        spells.cast(self.char1, "fire wave")
        self.assertEqual(int(self.char1.db.sp), before)
        self.assertTrue(any(s in UM.FIZZLE_LINES for s in self.said), self.said)

    def test_water_spell_also_fizzles(self):
        self.room1.db.is_underwater = True
        self.assertIsNotNone(UM.underwater_block(self.char1, "wild flood", {"element": "cold"}))
        self.assertIsNotNone(UM.underwater_block(self.char1, "body of water"))

    def test_arcane_works_underwater(self):
        self.room1.db.is_underwater = True
        self.assertIsNone(UM.underwater_block(self.char1, "magic dart", spells.SPELLS.get("magic dart")))

    def test_psionic_works_underwater(self):
        self.room1.db.is_underwater = True
        self.assertIsNone(UM.underwater_block(self.char1, "mind blast", {"element": "psychic"}))
        self.assertIsNone(UM.underwater_block(self.char1, "psychic wave"))

    def test_dry_room_never_blocks(self):
        self.assertIsNone(UM.underwater_block(self.char1, "fireball", spells.SPELLS.get("fireball")))

    def test_fizzle_pool(self):
        self.assertGreaterEqual(len(UM.FIZZLE_LINES), 20)
        for line in UM.FIZZLE_LINES:
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)
            self.assertNotIn("|", line)
