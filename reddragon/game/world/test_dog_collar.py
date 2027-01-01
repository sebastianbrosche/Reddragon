import time
from unittest.mock import patch

from evennia.utils.create import create_object
from world import combat, dog_companion as dc, puke
from world import dog_collar as collar
from world import test_dog_companion as base

PROMPT = "Your new friend needs a name."


class CollarBase(base.DogCompanionTest):
    pass


for _n in list(vars(base.DogCompanionTest)):
    if _n.startswith("test_"):
        setattr(CollarBase, _n, None)


class TestDogCollar(CollarBase):
    def setUp(self):
        super().setUp()
        self.npc = create_object("typeclasses.cityfolk.CityNPC", key="Sisong", location=self.north)
        self.npc.db.is_sisong = True
        self.dog.db.hp = self.dog.db.max_hp = 100
        self.dog.db.starter_hp_grade = None
        self.dog.db.companion_growth = True
        self.out = []

    def capture(self, fn):
        self.out = []
        with patch.object(type(self.c), "msg", autospec=True,
                          side_effect=lambda obj, text=None, **kw: self.out.append(str(text))):
            fn()
        return " ".join(" ".join(self.out).split())

    def cmd(self, text):
        return self.capture(lambda: self.c.execute_cmd(text, session=self.session))

    def visit(self):
        self.c.move_to(self.north, quiet=True)
        self.dog_arrives()

    def dog_arrives(self):
        from world import delayed_followers
        if self.dog.pk and delayed_followers.pending(self.dog):
            delayed_followers.arrive(self.dog.pk)

    def collars(self, char=None):
        char = char or self.c
        return [o for o in char.contents if o.db.sisong_dog_collar]

    def named(self, name="rex"):
        self.loyal()
        self.visit()
        self.assertTrue(collar.name_dog(self.c, name))

    def test_first_collar_and_prompt(self):
        self.visit()
        self.assertEqual(self.collars(), [])
        self.c.move_to(self.room, quiet=True)

        first = self.feed()
        self.assertNotIn(PROMPT, first)
        second = self.feed()
        self.assertIn("Your new friend needs a name. Sisong, the parts trader, keeps collars.",
                      " ".join(second.split()))
        self.assertNotIn(PROMPT, self.feed())

        text = self.capture(self.visit)
        self.assertEqual(self.dog.location, self.north)
        self.assertEqual(len(self.collars()), 1)
        self.assertIn("Sisong", text)
        self.assertEqual(self.collars()[0].key, "a leather dog collar")

        self.c.move_to(self.room, quiet=True)
        self.dog_arrives()
        self.visit()
        self.assertEqual(len(self.collars()), 1)
        self.assertTrue(self.c.db.sisong_collar_given)
        self.assertEqual(self.other.db.sisong_collar_given, None)

    def test_naming_commands_and_display(self):
        self.loyal()
        self.assertIn("need a dog collar", self.cmd("name dog Rex"))
        self.visit()

        for bad in ("R", "a" * 17, "Rex2", "Shit", "two words"):
            self.assertFalse(collar.name_dog(self.c, bad))
        self.assertEqual(len(self.collars()), 1)

        text = self.cmd("write rEX on collar")
        self.assertIn("You write Rex", text)
        self.assertEqual(self.dog.db.companion_name, "Rex")
        self.assertEqual(self.collars(), [])
        self.c.key = "Sebtroll"
        self.assertEqual(self.dog.get_display_name(self.c),
                         "Rex, a scruffy street dog (companion of Sebtroll)")
        from typeclasses.rooms import format_grouped_characters
        self.assertIn("Rex, a scruffy street dog (companion of Sebtroll)",
                      format_grouped_characters([self.dog], self.c, False))

        for q in ("dog", "rex"):
            seen = self.cmd("look " + q)
            self.assertIn("Level", seen)
            self.assertIn("Rex wears a leather collar", seen)

        self.assertIn("already has a name", self.cmd("name dog Luna"))
        self.assertEqual(self.dog.db.companion_name, "Rex")

        self.cmd("collar")
        self.assertEqual(len(self.collars()), 1)
        self.cmd("collar")
        self.assertEqual(len(self.collars()), 1)
        self.cmd("name dog luna")
        self.assertEqual(self.dog.db.companion_name, "Luna")
        aliases = [a.lower() for a in self.dog.aliases.all()]
        self.assertIn("luna", aliases)
        self.assertIn("dog", aliases)
        self.assertNotIn("rex", aliases)

        self.cmd("collar")
        self.cmd("collar dog max")
        self.assertEqual(self.dog.db.companion_name, "Max")
        self.assertEqual(self.collars(), [])

    def test_cannot_name_another_players_dog(self):
        self.loyal()
        self.visit()
        self.other.location = self.north
        self.assertFalse(collar.name_dog(self.other, "Rover"))
        self.assertIsNone(self.dog.db.companion_name)

    def test_named_action_lines(self):
        self.named()
        self.assertEqual(dc._dog_name(self.dog), "Rex")
        self.assertEqual(puke._name(self.dog), "Rex")
        self.assertIn("Rex", dc.corpse_line(self.dog, "a rat", 0))
        for template in dc.SWALLOW_LINES:
            self.assertNotIn("The dog", template.format(d="Rex", t="the rat", T="The rat"))

        target = self.mob("a wolf", 100, 7)
        target.location = self.north
        self.fight(target)
        self.dog.ndb.combat_target = None
        self.c.ndb.dog_assist_rounds = 1
        text = self.capture(lambda: dc.combat_assist(self.c, rng=base.Rng(value=0.9)))
        self.assertIn("Rex", text)
        combat.stop_combat(self.c)

        tiny = self.mob("a flea", 5, 1)
        tiny.location = self.north
        self.dog.db.companion_last_fed = time.time() - 1000
        self.fight(tiny)

        class SwallowRng(base.Rng):
            def choice(self, seq):
                return seq[1] if seq is dc.SWALLOW_LINES else seq[0]

        self.c.ndb.dog_assist_rounds = 1
        text = self.capture(lambda: dc.combat_assist(self.c, rng=SwallowRng(value=0.1)))
        self.assertIn("Rex eats your enemy", text)
        self.assertFalse(collar.is_hungry(self.dog))

        snap = dc.fight_snapshot(self.c, target, self.north)
        self.dog.db.companion_xp = 39
        text = self.capture(lambda: dc.award_fight_xp(self.c, snap))
        self.assertIn("Rex looks tougher", text)

        self.dog.db.companion_last_fed = time.time() - 1000
        self.assertIn("Rex", self.feed())
        self.assertFalse(collar.is_hungry(self.dog))

    def at(self, now):
        with patch("time.time", return_value=now):
            return self.capture(dc.companion_regen_tick)

    def hungry(self, text):
        return any(self.flat(line.replace("{d}", dc._dog_name(self.dog)).replace("{your}", "your").replace("{you}", "you")) in text
                   for line in collar.HUNGRY_LINES)

    def flat(self, text):
        return " ".join(text.split())

    def test_hunger_timing_combat_and_regen(self):
        self.loyal()
        start = float(self.dog.db.companion_last_fed)
        self.assertFalse(self.hungry(self.at(start + 299)))

        first = self.at(start + 300)
        self.assertTrue(self.hungry(first), first)
        gap = float(self.dog.db.companion_hunger_gap)
        self.assertGreaterEqual(gap, 90)
        self.assertLessEqual(gap, 120)
        self.assertEqual(self.at(start + 300 + 89), "")
        self.assertTrue(self.hungry(self.at(start + 300 + gap + 0.01)))

        self.dog.db.hp = 10
        later = start + 1000
        self.at(later)
        self.assertEqual(self.dog.db.hp, 11)
        fire = create_object("typeclasses.objects.Object", key="a crackling campfire", location=self.room)
        fire.db.is_campfire = True
        self.at(later + 1)
        self.assertEqual(self.dog.db.hp, 14)
        fire.delete()

        foe = self.mob("a wolf", 100, 7)
        self.fight(foe)
        self.assertFalse(self.hungry(self.at(later + 300)))
        combat.stop_combat(self.c)
        self.assertTrue(self.hungry(self.at(later + 301)))

        self.feed()
        self.assertFalse(collar.is_hungry(self.dog))
        self.assertEqual(self.at(time.time() + 10), "")
        self.dog.db.hp = 10
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 12)

    def test_corpse_ends_hunger(self):
        self.loyal()
        self.dog.db.companion_last_fed = time.time() - 1000
        self.dog.db.companion_name = "Rex"
        m = self.mob("a goblin")
        from world import monsters, corpse_ecosystem
        corpse = monsters.drop_corpse(m)
        m.delete()
        corpse.db.created_at = time.time() - 100
        corpse.db.scavenge_wait = 20
        said = []
        with patch.object(monsters, "corpses", return_value=[corpse]), \
             patch.object(type(self.room), "msg_contents", autospec=True,
                          side_effect=lambda room, text=None, **kw: said.append(str(text))):
            self.assertEqual(corpse_ecosystem.scavenger_feed_tick(), 1)
        self.assertFalse(collar.is_hungry(self.dog))
        self.assertIn("Rex", " ".join(said))

    def test_pools_are_plain(self):
        self.assertGreaterEqual(len(collar.HUNGRY_LINES), 20)
        for line in collar.HUNGRY_LINES + collar.COLLAR_LINES:
            self.assertNotIn("|", line)
            self.assertNotIn(chr(8212), line)
            self.assertNotIn(chr(8211), line)
