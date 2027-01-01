import time
from unittest.mock import patch

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import movement, nomatch
from world import (corpse_cockroaches as cc, corpse_ecosystem as eco, delayed_followers,
                   lore, monster_respawn, monsters, short_replies)


class TestBBSB356(EvenniaTest):
    def setUp(self):
        super().setUp()
        cc.reset_memory()
        delayed_followers._pending.clear()
        self.a = create_object("typeclasses.rooms.Room", key="Test meadow")
        self.b = create_object("typeclasses.rooms.Room", key="Test field")
        self.c = create_object("typeclasses.rooms.Room", key="Test hill")
        self.ab = create_object("typeclasses.exits.Exit", key="north", location=self.a, destination=self.b)
        self.bc = create_object("typeclasses.exits.Exit", key="north", location=self.b, destination=self.c)
        self.player = self.char1
        self.player.location = self.a

    def tearDown(self):
        cc.reset_memory()
        delayed_followers._pending.clear()
        cc._scheduled.clear()
        super().tearDown()

    def corpse(self):
        mon = create_object("typeclasses.monsters.Monster", key="a test rat", location=self.a)
        mon.db.short_name = "test rat"
        mon.db.level = 1
        mon.db.hp = 10
        return monsters.drop_corpse(mon)

    def test_corpse_is_eaten_and_loot_survives(self):
        corpse = self.corpse()
        now = time.time()
        self.assertFalse(corpse.db.decay_at)
        self.assertGreaterEqual(corpse.db.roach_arrive_at - now, 29)
        self.assertLessEqual(corpse.db.roach_arrive_at - now, 90)
        item = create_object("typeclasses.objects.Object", key="test dagger", location=corpse)
        corpse.db.gold = 3
        corpse.db.looted = False
        arrival = float(corpse.db.roach_arrive_at)
        cc.process(corpse, arrival - 1)
        self.assertEqual(cc.active_roaches(self.a), [])
        cc.process(corpse, arrival)
        roaches = cc.active_roaches(self.a)
        self.assertGreaterEqual(len(roaches), 3)
        self.assertLessEqual(len(roaches), 7)
        for r in roaches:
            self.assertLessEqual(r.db.hp, 3)
            self.assertLessEqual(r.db.dmg_max, 2)
            self.assertGreaterEqual(r.db.xp_reward, 10)
            self.assertLessEqual(r.db.xp_reward, 30)
            self.assertTrue(monster_respawn.temporary(r))
        self.assertEqual(item.location, corpse)
        finish = float(corpse.db.roach_finish_at)
        self.assertGreaterEqual(finish - arrival, 120)
        self.assertLessEqual(finish - arrival, 180)
        cc.process(corpse, finish - 1)
        self.assertTrue(corpse.pk)
        pk = corpse.pk
        cc.process(corpse, finish)
        self.assertFalse(ObjectDB.objects.filter(id=pk).exists())
        self.assertEqual(item.location, self.a)
        self.assertTrue(any(o.db.is_coin_pile for o in self.a.contents))
        self.assertTrue(all(r.db.corpse_roach_leaving for r in roaches))

    def test_old_decay_timer_is_disabled_and_player_corpse_is_untouched(self):
        old = self.corpse()
        old.db.decay_at = time.time() - 100
        player_corpse = self.corpse()
        player_corpse.db.is_player_corpse = True
        player_corpse.db.decay_at = time.time() + 5000
        monsters.maintenance_tick()
        self.assertTrue(ObjectDB.objects.filter(id=old.pk).exists())
        self.assertFalse(old.db.decay_at)
        self.assertEqual(float(player_corpse.db.decay_at) > time.time(), True)
        cc.process(player_corpse, time.time() + 1000)
        self.assertFalse(player_corpse.db.roach_started)

    def test_room_cap_and_adaptation(self):
        now = time.time()
        corpses = [self.corpse() for _ in range(8)]
        for c in corpses:
            cc.process(c, float(c.db.roach_arrive_at))
        self.assertLessEqual(len(cc.active_roaches(self.a)), cc.ROOM_CAP)
        for c in corpses:
            cc.process(c, now + 1000)
        self.assertFalse(any(ObjectDB.objects.filter(id=c.pk).exists() for c in corpses if c.pk))
        for r in list(self.a.contents) + list(self.b.contents):
            if r.pk and r.db.corpse_roach_expires_at:
                r.delete()

        cc._set_pressure("player:%d" % self.player.pk, 42, time.time())
        c = self.corpse()
        c.db.corpse_killer_id = self.player.pk
        spawned = cc.arrive(c)
        self.assertEqual(len(spawned), 1)
        self.assertLess(cc.pressure("player:%d" % self.player.pk, time.time() + 7200), 42)
        # Cleanup still completes after the roaming farmer leaves.
        self.assertTrue(cc.finish(c))
        self.assertIn("corpse_cockroaches", cc.ADAPTIVE_FEATURES)

    def test_killed_crew_is_replaced_without_decaying_corpse(self):
        c = self.corpse()
        cc.process(c, float(c.db.roach_arrive_at))
        for r in cc.active_roaches(self.a):
            r.delete()
        now = time.time()
        cc.process(c, now + 10)
        self.assertTrue(ObjectDB.objects.filter(id=c.pk).exists())
        self.assertFalse(c.db.roach_started)

    def test_lore_and_lines(self):
        corpse = self.corpse()
        item = create_object("typeclasses.objects.Object", key="test dagger", location=corpse)
        arrival = float(corpse.db.roach_arrive_at)
        with patch.object(type(self.a), "msg_contents", autospec=True) as first, \
             patch.object(type(self.player), "msg", autospec=True) as direct:
            cc.process(corpse, arrival)
            roaches = cc.active_roaches(self.a)
            self.assertGreaterEqual(len(roaches), 3)
            expected = "A corpse lies on the ground.\n%d feasting cockroaches." % len(roaches)
            view = self.a.return_appearance(self.player)
            self.assertIn(expected, view)
            self.assertEqual(view.count("cockroach"), 1)
            for r in roaches[1:]:
                r.delete()
            self.assertIn("A corpse lies on the ground.\n1 feasting cockroach.",
                          self.a.return_appearance(self.player))
            finish = float(corpse.db.roach_finish_at)
            cc.process(corpse, finish - 1)
            cc.process(corpse, finish)
            self.assertEqual(item.location, self.a)
            self.assertNotIn("A corpse lies on the ground.", self.a.return_appearance(self.player))
            survivor = roaches[0]
            survivor.move_to(self.b, quiet=True)
            cc.scatter_expired(survivor)
            self.assertEqual(first.call_args_list, [])
            # The moving cockroach itself receives the destination description.
            self.assertEqual([call for call in direct.call_args_list if call.args[0] == self.player], [])
        for name in ("ARRIVAL_LINES", "EATING_LINES", "FINISHED_LINES"):
            self.assertFalse(hasattr(cc, name))
        self.assertIn("cockroaches", lore.ENTRIES)
        from world import island_species
        self.assertTrue(all(island_species.allowed("pest", i) for i in island_species.ISLANDS))

    def test_respawn_limits_and_boss_exceptions(self):
        from world import boss_lairs, gossamer_swamp, midhigh_engine, respawn_limits, tracking
        monsters.set_respawn_delay(None)
        for _ in range(50):
            self.assertLessEqual(monster_respawn.random_delay(), 300)
        self.assertLessEqual(midhigh_engine.MINIBOSS_RESPAWN_SECONDS, 300)
        self.assertLessEqual(gossamer_swamp.MINIBOSS_RESPAWN_SECONDS, 300)
        self.assertLessEqual(boss_lairs.GUARD_RESPAWN_SECONDS, 300)
        self.assertLessEqual(tracking.PACK_RESPAWN_SECONDS, 300)
        self.assertEqual(midhigh_engine.BOSS_RESPAWN_SECONDS, 720)
        self.assertEqual(boss_lairs.BOSS_RESPAWN_SECONDS, 1800)

        now = time.time()
        from types import SimpleNamespace
        script = midhigh_engine.ensure_area_respawn_script(
            SimpleNamespace(AREA_ID="test356", __name__="world.gossamer_swamp"))
        script.db.queue = [
            {"mob_id": "normal", "room_id": "x", "due": now + 480},
            {"mob_id": "boss", "room_id": "x", "due": now + 720},
        ]
        respawn_limits.limit_queue(script, {"normal": {}, "boss": {"is_boss": True}}, "due", "mid", now)
        q = list(script.db.queue)
        self.assertLessEqual(q[0]["due"], now + 300)
        self.assertEqual(q[1]["due"], now + 720)

        monster_respawn.add("test356", "area", self.a)
        scr, data = monster_respawn._load()
        data["test356"]["delay"] = 360.0
        data["test356"]["due"] = now - 10 + 360
        monster_respawn._save(scr, data)
        with patch.object(monster_respawn, "run_pending"):
            monster_respawn.tick(now)
        self.assertLessEqual(monster_respawn.pending("test356")["due"], now + 300)
        monster_respawn.remove("test356")

    def test_short_command_replies(self):
        values = list(short_replies.EXACT.values()) + [s for _, s in short_replies.PATTERNS]
        values += [movement.NO_EXIT_MSG, nomatch.UNKNOWN_MSG]
        values += [movement.blocked_exit_message(r) for r in (self.a, self.b, self.c)]
        for room_name in ("dark cave", "deep forest", "wide lake"):
            room = create_object("typeclasses.rooms.Room", key=room_name)
            values.append(movement.blocked_exit_message(room))
        for value in values:
            self.assertLessEqual(len(value), 36, value)
            self.assertNotIn("\n", value)
            self.assertNotRegex(value, "[\u2013\u2014]")

        samples = {
            "It doesn't seem possible to go that direction.": "You can't go that way.",
            "Could not find 'an extremely long object name'.": "You don't see that here.",
            "Your current animal form cannot carry items. Shift back first.": "Shift back to carry items.",
            "You are not carrying an extremely long named object.": "You aren't carrying that.",
            "You do not have enough spell points to cast Fireball.": "Not enough SP.",
            "You see no extremely long monster name here to fight.": "No such target here.",
            "Command 'something very long and unknown' is not available.": "Unknown command.",
        }
        for old, new in samples.items():
            self.assertEqual(short_replies.shorten(old), new)
        self.player.move_to(self.a, quiet=True)
        self.player.execute_cmd("south")
        sent = []
        with patch.object(type(self.player).__bases__[0], "msg", side_effect=lambda **kw: sent.append(kw)):
            self.player.msg("There is no enormously long object name here.")
        self.assertTrue(sent)
        self.assertIn("You don't see that here.", str(sent[-1]))

    def test_native_search_and_exit_errors(self):
        from server.conf.at_search import at_search_result
        with patch.object(self.player, "msg") as msg:
            self.assertIsNone(at_search_result([], self.player, query="missing thing"))
            msg.assert_called_with("You don't see that here.")
            self.ab.at_failed_traverse(self.player)
            msg.assert_called_with("You can't go that way.")

    def test_named_dog_follows_after_delay_to_current_room(self):
        dog = create_object("typeclasses.monsters.Monster", key="a street dog", location=self.a)
        dog.db.is_monster = True
        dog.db.eco_species = "dog"
        dog.db.short_name = "street dog"
        dog.db.monster_id = "street_dog"
        dog.db.hp = 10
        dog.db.following_char_id = self.player.id
        dog.db.companion_name = "Biscuit"
        with patch("evennia.utils.utils.delay") as delay:
            with self.captureOnCommitCallbacks(execute=True):
                delayed_followers.schedule(dog, self.player, kind="dog")
            self.assertEqual(dog.location, self.a)
            self.assertEqual(delay.call_count, 1)
            wait = delay.call_args[0][0]
            self.assertGreaterEqual(wait, 1)
            self.assertLessEqual(wait, 10)
            delayed_followers.schedule(dog, self.player, kind="dog")
            self.player.location = self.c
            delay.call_args[0][1]()
        self.assertEqual(dog.location, self.c)
        self.assertEqual(delayed_followers.arrival_line(dog), "Biscuit catches up.")

    def test_following_is_cancelled_when_pet_stops_following(self):
        dog = create_object("typeclasses.monsters.Monster", key="a street dog", location=self.a)
        dog.db.hp = 10
        dog.db.following_char_id = self.player.id
        self.player.location = self.b
        delayed_followers.schedule(dog, self.player, kind="dog")
        dog.db.following_char_id = None
        delayed_followers.arrive(dog.pk)
        self.assertEqual(dog.location, self.a)
