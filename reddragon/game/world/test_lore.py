"""Tests for HOLM world lore: command, topics, plaques, asks and look hooks."""

from evennia.utils.test_resources import EvenniaTest

from world import lore


class LoreDataTest(EvenniaTest):
    def test_topics_resolve(self):
        self.assertEqual(lore.find_topic("flood"), "flood")
        self.assertEqual(lore.find_topic("Misty Islands"), "mistveil")
        self.assertEqual(lore.find_topic("elf"), "elves")
        self.assertEqual(lore.find_topic("Dark Caverns"), "gloomhollow")
        self.assertEqual(lore.find_topic("Emerald"), "verdant_holm")
        self.assertIsNone(lore.find_topic("xyzzy nothing"))

    def test_entries_short_and_narrow(self):
        for key in lore.ENTRIES:
            text = lore.render_entry(key)
            lines = text.splitlines()
            self.assertGreaterEqual(len(lines), 5, key)
            self.assertLessEqual(len(lines), 12, key)
            for line in lines:
                self.assertLessEqual(len(line), 38, (key, line))
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)

    def test_index_groups(self):
        idx = lore.render_index()
        self.assertIn("The Great Flood", idx)
        self.assertIn("Ogres", idx)
        for line in idx.splitlines():
            self.assertLessEqual(len(line), 38, line)

    def test_grouped_topics_exist(self):
        for _g, keys in lore.GROUPS:
            for k in keys:
                self.assertIn(k, lore.ENTRIES)


class LorePlacementTest(EvenniaTest):
    def test_places_once(self):
        self.room1.db_key = "Gallery of Kin"
        self.room1.save()
        placed = lore.ensure_lore_objects()
        self.assertIn("race_museum_book", placed)
        self.assertEqual(lore.ensure_lore_objects(), [])
        books = [o for o in self.room1.contents if lore.is_lore_object(o)]
        self.assertEqual(len(books), 1)
        text = lore.read_object_text(books[0])
        self.assertIn("Elves", text)
        self.assertIs(lore.find_lore_object_here(self.char1, "lore book"), books[0])


class LoreAskTest(EvenniaTest):
    def test_ask_about_topic(self):
        from evennia.utils.create import create_object
        npc = create_object("typeclasses.objects.Object", key="Prelate Aldric", location=self.room1)
        reply = lore.ask_reply(npc, "about the flood")
        self.assertIn("Great Flood", reply)
        self.assertIsNone(lore.ask_reply(npc, "about ogres"))
        self.assertIn("Ask me about", lore.ask_reply(npc, "lore"))
        self.assertTrue(lore.try_ask(self.char1, ["aldric", "about", "flood"], "ask"))
        self.assertFalse(lore.try_ask(self.char1, ["aldric"], "talk"))


class LoreLookTest(EvenniaTest):
    def test_gear_origin(self):
        from evennia.utils.create import create_object
        item = create_object("typeclasses.objects.Object", key="black dragon bone staff", location=self.char1)
        item.db.category = "weapon"
        self.assertIn("Evoker masters", lore.look_suffix(self.char1, item))
        plain = create_object("typeclasses.objects.Object", key="a rusty spoon", location=self.char1)
        self.assertEqual(lore.look_suffix(self.char1, plain), "")

    def test_room_hook(self):
        self.room1.db_key = "Gallery of Kin"
        self.room1.save()
        self.assertIn("Sundering", lore.look_suffix(self.char1, self.room1))
        self.assertEqual(lore.look_suffix(self.char1, self.room2), "")
