import time
from unittest.mock import patch
from evennia.utils.create import create_object
from world import combat, dog_companion as dc, monsters, corpse_ecosystem, monster_grading
from world import test_dog_companion as base


class DogGrowthTest(base.DogCompanionTest):
    pass

# Reuse the fixture without rerunning the original tests.
for _n in list(vars(base.DogCompanionTest)):
    if _n.startswith("test_"):
        setattr(DogGrowthTest, _n, None)


class TestDogGrowth(DogGrowthTest):
    def setUp(self):
        super().setUp()
        self.loyal()
        self.dog.db.hp = self.dog.db.max_hp = 100
        self.dog.db.starter_hp_grade = None
        self.dog.db.companion_growth = True

    def corpse(self, name="a goblin", wait=25):
        m = self.mob(name)
        c = monsters.drop_corpse(m)
        m.delete()
        c.db.created_at = time.time() - 100
        c.db.scavenge_wait = wait
        item = create_object("typeclasses.objects.Object", key="a healing potion", location=c)
        item.db.dropped_healing_potion = True
        c.db.gold = 3
        c.db.looted = False
        return c, item

    def feed_corpses(self, now=None, force=False):
        mine = [o for o in self.room.contents if o.db.is_corpse]
        mine += [o for o in self.c.contents if o.db.is_corpse]
        with patch.object(monsters, "corpses", return_value=mine):
            return corpse_ecosystem.scavenger_feed_tick(now=now, force=force)

    def kill(self, target, killer=None):
        killer = killer or self.c
        target.db.hp = 0
        return combat.monster_died(killer, target)

    def test_regeneration(self):
        self.dog.db.hp = 10
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 12)
        fire = create_object("typeclasses.objects.Object", key="a crackling campfire", location=self.room)
        fire.db.is_campfire = True
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 18)

        goblin = self.mob("goblin")
        self.fight(goblin)
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 18)
        combat.stop_combat(self.c)

        goblin.ndb.combat_target = self.dog
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 18)
        goblin.ndb.combat_target = None

        self.dog.db.hp = 99
        self.dog.db.wound = {"kind": "player"}
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 100)
        self.assertFalse(self.dog.db.wound)
        self.dog.db.hp = 0
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 0)

    def test_small_dog_fractional_regeneration(self):
        self.dog.db.max_hp = 19
        self.dog.db.hp = 1
        for _ in range(25):
            dc.companion_regen_tick()
        self.assertIn(self.dog.db.hp, (10, 11))
        self.dog.db.hp = 1
        self.dog.db.companion_regen_frac = 0
        fire = create_object("typeclasses.objects.Object", key="a crackling campfire", location=self.room)
        fire.db.is_campfire = True
        for _ in range(10):
            dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 12)

    def test_wild_dog_does_not_get_companion_regeneration(self):
        self.dog.db.following_char_id = None
        self.dog.db.loyal_to = None
        self.dog.db.hp = 10
        dc.companion_regen_tick()
        self.assertEqual(self.dog.db.hp, 10)

    def test_maintenance_calls_regeneration(self):
        import inspect
        self.assertIn("dog_companion.companion_regen_tick()", inspect.getsource(monsters.maintenance_tick))

    def test_corpse_wait_combat_and_loot(self):
        self.dog.db.hp = 20
        c, item = self.corpse("a green slime")
        start = c.db.created_at
        self.assertEqual(self.feed_corpses(now=start + 19), 0)
        self.assertEqual(self.feed_corpses(now=start + 24.9), 0)
        goblin = self.mob("wolf")
        self.fight(goblin)
        self.assertEqual(self.feed_corpses(now=start + 30), 0)
        self.assertTrue(c.pk)
        combat.stop_combat(self.c)

        said = []
        with patch.object(type(self.room), "msg_contents", autospec=True,
                          side_effect=lambda room, text=None, **kw: said.append(str(text))), \
             patch("world.puke.maybe_puke") as puke:
            self.assertEqual(self.feed_corpses(now=start + 30), 1)
            puke.assert_called_once()
            self.assertEqual(puke.call_args[0][0], self.dog)
            self.assertIn("slime", puke.call_args[0][1])
        self.assertFalse(c.pk)
        self.assertEqual(self.dog.db.hp, 48)
        self.assertEqual(item.location, self.room)
        coins = [o for o in self.room.contents if o.db.is_coin_pile]
        self.assertEqual(len(coins), 1)
        self.assertEqual(coins[0].db.gold, 3)
        lines = [s for s in said if "street dog" in s.lower()]
        self.assertTrue(lines, said)
        self.assertTrue(all("|" not in s for s in lines))
        # No hard wraps: the client wraps prose (Sebastian 29 Dec).
        self.assertTrue(all("\n" not in s for s in lines), lines)

    def test_buried_and_carried_corpses(self):
        c, item = self.corpse()
        c.db.buried = True
        c2, item2 = self.corpse()
        c2.location = self.c
        self.assertEqual(self.feed_corpses(now=time.time()), 0)
        self.assertTrue(c.pk and c2.pk)

    def test_xp_all_kill_types_and_absent_dog(self):
        goblin = self.mob("goblin")
        self.c.db.level = 20
        self.kill(goblin)
        self.assertEqual(self.dog.db.companion_xp, 1)
        self.dog.db.companion_xp = dc.xp_needed(1) - 1

        rat = self.mob("sewer rat", 20)
        rat.db.weight_kg = 1
        self.fight(rat)
        self.c.ndb.dog_assist_rounds = 1
        with patch("world.puke.maybe_puke"):
            self.assertEqual(dc.combat_assist(self.c, rng=base.Rng(value=0.1)), "swallow")
        self.assertEqual(self.dog.db.level, 2)
        self.assertEqual(self.dog.db.companion_xp, 0)
        self.assertEqual(self.dog.db.max_hp, 125)

        weak = self.mob("goblin", 1, 3)
        self.fight(weak)
        self.c.ndb.dog_assist_rounds = 1
        self.assertEqual(dc.combat_assist(self.c, rng=base.Rng()), "bite")
        self.assertEqual(self.dog.db.companion_xp, 1)

        self.dog.location = self.north
        self.kill(self.mob("goblin"))
        self.assertEqual(self.dog.db.companion_xp, 1)
        self.dog.location = self.room
        self.kill(self.mob("goblin"), killer=self.other)
        self.assertEqual(self.dog.db.companion_xp, 1)

    def test_levels_caps_persistence_and_look(self):
        said = []
        self.c.db.level = 20
        self.dog.db.companion_xp = dc.xp_needed(1) - 1
        self.dog.db.hp = 50
        with patch.object(type(self.c), "msg", autospec=True,
                          side_effect=lambda obj, text=None, **kw: said.append(str(text))):
            self.kill(self.mob("goblin", 30, 11))
        self.assertEqual(self.dog.db.level, 2)
        self.assertEqual(self.dog.db.max_hp, 125)
        self.assertEqual(self.dog.db.hp, 75)
        level_lines = [s for s in said if "looks tougher" in s]
        self.assertEqual(len(level_lines), 1, said)
        self.assertNotIn("|", level_lines[0])

        self.dog.move_to(self.north, quiet=True)
        self.dog.move_to(self.room, quiet=True)
        from world.monster_grading import MONSTER_HIT_CAPS

        caps = MONSTER_HIT_CAPS
        prev_hp = 0
        for level in range(1, 11):
            if level > dc.dog_level(self.dog):
                self.dog.db.companion_xp = dc.xp_needed(dc.dog_level(self.dog)) - 1
                self.kill(self.mob("goblin"))
            if dc.dog_level(self.dog) == level:
                self.assertGreaterEqual(self.dog.db.max_hp, prev_hp)
                prev_hp = self.dog.db.max_hp
            monster_grading.grade_monster(self.dog)
            monster_grading.grade_starter_hp(self.dog)
            monster_grading.ensure_transition_grade(self.dog)
        self.assertEqual(self.dog.db.level, 10)
        self.kill(self.mob("goblin", 30, 20))
        self.assertEqual(self.dog.db.level, 10)
        self.assertEqual(self.dog.db.companion_xp, 0)
        self.assertEqual(self.dog.db.max_hp, 100 + 9 * 25)

        # Never above the owner (Sebastian 29 Dec).
        self.dog.db.level = 2
        self.c.db.level = 2
        self.dog.db.companion_xp = dc.xp_needed(2) - 1
        self.kill(self.mob("goblin"))
        self.assertEqual(self.dog.db.level, 2)
        self.assertEqual(self.dog.db.companion_xp, dc.xp_needed(2) - 1)

        class High:
            def randint(self, a, b):
                return b
        prev = None
        for level in range(1, 11):
            self.dog.db.level = level
            self.assertLessEqual(dc.bite_damage(self.dog, High()), caps[level])
            r = dc.assist_rounds(self.dog)
            if prev:
                self.assertLessEqual(sum(r), sum(prev))
            prev = r
            self.c.ndb.dog_assist_rounds = None
            foe = self.mob("goblin", 100, 7)
            self.fight(foe)
            rng = base.Rng()
            dc.combat_assist(self.c, rng=rng)
            self.assertEqual(rng.ranges[0], r)
            combat.stop_combat(self.c)
            foe.delete()
        self.assertEqual(dc.ASSIST_ROUNDS[1], (3, 8))
        self.assertEqual(dc.ASSIST_ROUNDS[10], (2, 4))

        stored = self.dog.attributes.get("level")
        self.assertEqual(stored, 10)
        from commands.look import CmdReddragonLook
        self.dog.aliases.add("dog")
        self.dog.db.hp = 10
        out = []
        with patch.object(type(self.c), "msg", autospec=True,
                          side_effect=lambda obj, text=None, **kw: out.append(str(text))):
            cmd = CmdReddragonLook()
            cmd.caller = self.c
            cmd.cmdstring = "look"
            cmd.args = "dog"
            cmd.raw_string = "look dog"
            cmd.session = self.session
            cmd.func()
        text = "\n".join(out)
        self.assertIn("Level 10. Condition: critical.", text)
        self.assertIn("companion of", self.dog.get_display_name(self.c))
        self.assertFalse(combat.is_attackable_mob(self.dog))
