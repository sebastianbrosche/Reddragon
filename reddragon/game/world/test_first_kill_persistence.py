from unittest.mock import patch

from evennia.objects.models import ObjectDB
from evennia.typeclasses.attributes import Attribute
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import achievements, combat, dm_persona, reboot_meta


class FirstKillPersistenceTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.room = create_object("typeclasses.rooms.Room", key="First Kill Test Room")
        self.char = self.char1
        self.char.key = "first_kill_tester"
        self.other = self.char2
        self.other.key = "first_kill_other"
        for ch in (self.char, self.other):
            ch.location = self.room
            combat.ensure_player_stats(ch)
            ch.db.character_creation_finished = True
            for attr in ("first_kill_species", "reboot_species_kills", "ach_species_kills",
                         "ach_trail_species", "dm_gossip_species"):
                if ch.attributes.has(attr):
                    ch.attributes.remove(attr)

    def tearDown(self):
        for ch in (self.char, self.other):
            if ch and ch.pk:
                combat.stop_combat(ch)
        super().tearDown()

    def mob(self, name, undead=False):
        m = create_object("typeclasses.monsters.Monster", key=name, location=self.room)
        m.db.is_monster = True
        m.db.monster_id = name.replace(" ", "_")
        m.db.short_name = name
        m.db.hp = 0
        m.db.max_hp = 10
        m.db.level = 1
        m.db.xp_reward = 100
        m.db.fixed_xp_reward = True
        m.db.is_undead = undead
        return m

    def kill(self, name, char=None, undead=False):
        char = char or self.char
        m = self.mob(name, undead=undead)
        messages = []

        def capture(obj, text=None, **kwargs):
            if obj.pk == char.pk and text is not None:
                messages.append(str(text))

        before = int(char.db.xp or 0)
        with patch.object(type(char), "msg", autospec=True, side_effect=capture), \
             patch("world.dm_persona.active_slug", return_value="gossip"):
            combat.monster_died(char, m)
        text = " ".join(" ".join(messages).split())
        gained = int(char.db.xp or 0) - before
        self.assertGreater(gained, 0)
        self.assertTrue(achievements.species_kill_counts(char))
        return ("+100% XP" in text), gained, text

    def reload_char(self):
        char = self.char
        pk = char.pk
        char.ndb.transient_first_kill_test = "gone after reboot"
        char.nattributes.clear()
        self.assertIsNone(char.nattributes.get("transient_first_kill_test"))
        for attr in char.db_attributes.all():
            Attribute.flush_cached_instance(attr, force=True)
        char.attributes.reset_cache()
        ObjectDB.flush_cached_instance(char, force=True)
        fresh = ObjectDB.objects.get(pk=pk)
        self.assertIsNot(fresh, char)
        self.char = fresh
        return fresh

    def test_first_repeat_reload_and_new_species(self):
        first, first_xp, text = self.kill("sewer rat")
        self.assertTrue(first, text)
        self.assertEqual(list(self.char.db.first_kill_species), ["rat"])

        stored = self.char.db_attributes.get(db_key="first_kill_species")
        self.assertEqual(list(stored.value), ["rat"])

        second, second_xp, text = self.kill("sawdust rat")
        self.assertFalse(second, text)
        self.assertGreater(first_xp, second_xp)

        reboot_meta.rotate(reason="test reboot")
        char = self.reload_char()
        self.assertEqual(list(char.db.first_kill_species), ["rat"])

        third, _, text = self.kill("RATS of the marsh".lower())
        self.assertFalse(third, text)

        new, _, text = self.kill("cave goblin")
        self.assertTrue(new, text)
        again, _, text = self.kill("hill goblin")
        self.assertFalse(again, text)

        char = self.reload_char()
        self.assertEqual(set(char.db.first_kill_species), {"rat", "goblin"})
        self.assertFalse(self.kill("goblin")[0])

    def test_existing_character_is_seeded_from_career_history(self):
        self.char.db.reboot_species_kills = {"reboot_id": "old-reboot", "species": ["zombie_rat"]}
        self.char.db.ach_species_kills = {
            "sneaky cobble goblin": 1,
            "pale gutter slime": 5,
            "web spinner": 1,
            "fox": 0,
        }
        self.char.db.ach_trail_species = {"reboot_id": "older", "species": ["a garden toad"]}
        self.char.db.dm_gossip_species = {"reboot_id": "older", "species": ["ridge hawk"]}

        reboot_meta.rotate(reason="test reboot")
        for name in ("cobble goblin", "green slime", "thorny spider", "garden toad", "hawk"):
            got, _, text = self.kill(name)
            self.assertFalse(got, text)
        got, _, text = self.kill("zombie cat", undead=True)
        self.assertFalse(got, text)

        self.assertEqual(
            set(self.char.db.first_kill_species),
            {"zombie", "goblin", "slime", "spider", "toad", "hawk"},
        )
        # The career history strips undead prefixes, so do not infer a living rat kill.
        self.assertTrue(self.kill("sewer rat")[0])
        self.assertTrue(self.kill("fox")[0])

        self.reload_char()
        self.assertFalse(self.kill("goblin")[0])

    def test_characters_have_independent_records_and_undead_groups(self):
        self.assertTrue(self.kill("zombie rat", undead=True)[0])
        self.assertFalse(self.kill("zombie cat", undead=True)[0])
        self.assertEqual(
            reboot_meta.species_first_kill_bonus(self.other, self.mob("zombie rat", undead=True)),
            1.0,
        )

    def test_secondary_new_species_bonuses_are_lifetime(self):
        m = self.mob("cave goblin")
        with patch.object(reboot_meta, "has_mutator", return_value=True):
            self.assertEqual(reboot_meta.trailblazer_bonus(self.char, m), 0.25)
        self.assertEqual(reboot_meta.species_first_kill_bonus(self.char, m), 1.0)
        with patch("world.dm_persona.active_slug", return_value="gossip"):
            self.assertEqual(dm_persona.new_species_xp_mult(self.char, m), 1.10)
            reboot_meta.rotate(reason="test reboot")
            m2 = self.mob("hill goblin")
            self.assertEqual(reboot_meta.species_first_kill_bonus(self.char, m2), 0.0)
            self.assertEqual(dm_persona.new_species_xp_mult(self.char, m2), 1.0)
            self.assertEqual(dm_persona.new_species_xp_mult(self.char, m2), 1.0)
        with patch.object(reboot_meta, "has_mutator", return_value=True):
            self.assertEqual(reboot_meta.trailblazer_bonus(self.char, m), 0.0)

    def test_recovered_legacy_undead_requires_matching_character(self):
        self.char.db.created_at = 123.0
        entry = (self.char.key, 123.0, ("skeleton", "ghost"))
        with patch.dict(reboot_meta._LEGACY_RECOVERED_FIRST_KILLS, {self.char.pk: entry}):
            self.assertEqual(
                reboot_meta.species_first_kill_bonus(self.char, self.mob("tomb skeleton", True)),
                0.0,
            )
            self.assertEqual(set(self.char.db.first_kill_species), {"skeleton", "ghost"})

        self.other.db.created_at = 456.0
        entry = (self.other.key, 123.0, ("skeleton",))
        with patch.dict(reboot_meta._LEGACY_RECOVERED_FIRST_KILLS, {self.other.pk: entry}):
            self.assertEqual(
                reboot_meta.species_first_kill_bonus(self.other, self.mob("tomb skeleton", True)),
                1.0,
            )
