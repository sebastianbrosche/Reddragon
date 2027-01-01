import time
import types
from contextlib import ExitStack
from unittest.mock import patch

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import combat, monsters, monster_grading as mg, monster_respawn as mr
from world import corpse_ecosystem as ce, gnosis


class DamageCapsRespawnTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        monsters.set_respawn_delay(None)
        self.c = self.char1
        self.c.key = "playbot_caps"
        self.rooms = self.chain(8, "respawn_test_area")
        self.c.location = self.rooms[0]
        combat.ensure_player_stats(self.c)
        self.c.db.level = 6
        self.c.db.hp = self.c.db.max_hp = 1000
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

    def chain(self, n, area):
        rooms = []
        for i in range(n):
            r = create_object("typeclasses.rooms.Room", key="%s room %d" % (area, i))
            r.db.area_id = area
            if rooms:
                self.link(rooms[-1], r)
            rooms.append(r)
        return rooms

    def link(self, a, b):
        create_object("typeclasses.exits.Exit", key="east", location=a, destination=b)
        create_object("typeclasses.exits.Exit", key="west", location=b, destination=a)

    def mob(self, level=5, room=None):
        m = create_object("typeclasses.monsters.Monster", key="a test slime", location=room or self.rooms[0])
        m.db.is_monster = True
        m.db.level = level
        m.db.base_level = 10
        m.db.starter_ward = False
        m.db.hp = m.db.max_hp = 100
        m.db.dmg_min = m.db.dmg_max = 100
        m.db.surge_tier = "elite"
        return m

    def expire(self, key):
        scr, data = mr._load()
        rec = data[key]
        rec["due"] = time.time() - 1
        data[key] = rec
        mr._save(scr, data)
        return rec

    def test_damage_caps_and_live_existing_monsters(self):
        expected = {1: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 8, 7: 10, 8: 10, 9: 10, 10: 12}
        for level, cap in expected.items():
            self.assertEqual(mg.monster_hit_cap(level), cap)
            for tier in mg.SURGE_TIERS:
                lo, hi = mg.monster_damage_for_level(level, tier)
                self.assertLessEqual(lo, hi)
                self.assertLessEqual(hi, cap)
        prev_cap = 12
        for level in range(11, 75):
            cap = mg.monster_hit_cap(level)
            self.assertGreater(cap, prev_cap)
            prev_cap = cap
        self.assertEqual(mg.monster_hit_cap(15), 22)
        self.assertEqual(mg.monster_hit_cap(20), 34)
        self.assertEqual(mg.monster_hit_cap(40), 102)
        self.assertIsNone(mg.monster_hit_cap(75))

        m = self.mob(level=6)
        m.db.hp = 40
        mg.grade_monster(m)
        self.assertLessEqual(m.db.dmg_max, 8)
        self.assertLess(m.db.hp, m.db.max_hp)

        m = self.mob(level=4)
        mg.sync_all_monsters()
        self.assertLessEqual(m.db.dmg_max, 6)

    def test_actual_critical_double_attacks_are_capped(self):
        class Force:
            def __init__(self):
                self.n = 0

            def __getattr__(self, name):
                import random
                return getattr(random, name)

            def random(inner):
                return 0.99

            def choice(inner, seq):
                if list(seq) == [1, 1, 2]:
                    return 2
                return seq[0]

        for level in range(1, 11):
            m = self.mob(level=level)
            cap = mg.monster_hit_cap(level)
            self.c.db.hp = self.c.db.max_hp = 1000
            # Force two swings, then make the critical roll succeed on alternate reads.
            with ExitStack() as st:
                st.enter_context(patch.object(combat, "armor_reduction", return_value=0))
                st.enter_context(patch.object(combat, "wound_miss", return_value=False))
                st.enter_context(patch.object(combat, "is_gentle_starter", return_value=False))
                st.enter_context(patch.object(combat.random, "choice", side_effect=Force().choice))
                rolls = iter([0.99, 0.0] * 10)
                st.enter_context(patch.object(combat.random, "random", side_effect=lambda: next(rolls, 0.99)))
                before = int(self.c.db.hp)
                lines, hits = combat._monster_attacks(self.c, m, {"defend": False})
            dealt = before - int(self.c.db.hp)
            self.assertGreater(dealt, 0)
            self.assertLessEqual(dealt, int(cap * 1.5))
            m.delete()

    def test_room_selection_limits_and_player_preference(self):
        start = self.rooms[0]
        other = create_object("typeclasses.rooms.Room", key="Other area")
        other.db.area_id = "elsewhere"
        self.link(start, other)
        safe = self.rooms[2]
        safe.db.safe = True
        found = mr.candidates(start)
        self.assertEqual({r.id for r, d in found}, {self.rooms[i].id for i in (1, 3, 4, 5)})
        for _ in range(30):
            r, d = mr.choose_room(start)
            self.assertNotEqual(r, start)
            self.assertTrue(1 <= d <= 5)

        # Occupy every candidate except one.
        players = []
        self.c.db_account_id = self.account.id
        self.c.save()
        for r in (self.rooms[1], self.rooms[3], self.rooms[4]):
            p = create_object("typeclasses.characters.Character", key="playbot_occupy", location=r)
            p.db_account = None
            players.append(p)
        with patch.object(mr, "has_player", side_effect=lambda r: r in (self.rooms[1], self.rooms[3], self.rooms[4])):
            for _ in range(10):
                self.assertEqual(mr.choose_room(start)[0], self.rooms[5])
        with patch.object(mr, "has_player", return_value=True):
            self.assertIsNotNone(mr.choose_room(start)[0])

    def test_town_slot_waits_and_moves(self):
        rooms = self.chain(3, "unused")
        for i, r in enumerate(rooms):
            r.db.area_id = None
            r.db.illium_room = True
            r.db.map_zone = "illium"
            r.db.illium_kind = "street"
            r.db.illium_id = "TEST_TOWN_%d" % i
            r.tags.add("TEST_TOWN_%d" % i, category="illium_id")
        spec = {
            "id": "test_town_slime", "key": "a test town slime", "short": "test town slime",
            "home": "TEST_TOWN_0", "hp": 12, "dmg": [1, 2], "xp": 100,
            "weight_kg": 1, "desc": "A slime.", "playground": True,
        }
        self.stack.enter_context(patch.object(monsters, "load_roster", return_value={"monsters": [spec]}))
        scr, slots = monsters.get_slots()
        sid = "slot_test_town_slime"
        slots[sid] = {"slot_id": sid, "monster_id": spec["id"], "home_room_key": spec["home"],
                      "kill_count": 5, "current_room_key": spec["home"], "respawn_at": None,
                      "pending_delay": None, "monster_id_dbref": None, "darwin_resist": {}}
        monsters._save_slots(scr, slots)
        with self.captureOnCommitCallbacks(execute=True):
            m = monsters.spawn_slot(sid, room=rooms[0])
            wait = monsters.on_monster_death(m)
        self.assertTrue(60 <= wait <= 360)
        self.assertIsNone(monsters._monster_for_slot(sid))
        monsters.ensure_slots()
        self.assertIsNone(monsters._monster_for_slot(sid))
        from evennia.scripts.taskhandler import TASK_HANDLER
        self.assertTrue(any(t[1] == mr.timed_town_respawn and t[2][0] == sid and t[4]
                            for t in TASK_HANDLER.tasks.values()))
        scr, slots = monsters.get_slots()
        old_due = slots[sid]["respawn_at"]
        mr.timed_town_respawn(sid, old_due)
        self.assertIsNone(monsters._monster_for_slot(sid))
        due = time.time() - 1
        slots[sid]["respawn_at"] = due
        monsters._save_slots(scr, slots)
        mr.timed_town_respawn(sid, due)
        new = monsters._monster_for_slot(sid)
        self.assertIsNotNone(new)
        self.assertIn(new.location, rooms[1:])
        self.assertEqual(new.db.level, 7)
        self.assertLessEqual(new.db.dmg_max, 10)
        mr.timed_town_respawn(sid, due)
        self.assertEqual(sum(1 for o in monsters.living_monsters() if o.db.spawn_slot_id == sid), 1)

        # Permanent cockroach slots use the same rule.
        roach_spec = dict(spec, id="test_perm_roach", fixed_cockroach=True, hp=3, xp=50)
        with patch.object(monsters, "load_roster", return_value={"monsters": [spec, roach_spec]}):
            scr, slots = monsters.get_slots()
            rid = "slot_test_perm_roach"
            slots[rid] = dict(slots[sid], slot_id=rid, monster_id=roach_spec["id"], kill_count=0,
                              current_room_key=spec["home"], respawn_at=None, monster_id_dbref=None)
            monsters._save_slots(scr, slots)
            r = monsters.spawn_slot(rid)
            self.assertEqual((r.db.hp, r.db.xp_reward), (3, 50))
            kill = r.location
            monsters.on_monster_death(r)
            scr, slots = monsters.get_slots()
            slots[rid]["respawn_at"] = time.time() - 1
            monsters._save_slots(scr, slots)
            r2 = monsters.do_respawn(rid)
            self.assertIsNotNone(r2)
            self.assertNotEqual(r2.location, kill)
            self.assertEqual((r2.db.max_hp, r2.db.xp_reward), (3, 50))

    def test_fresh_cloud_road_waits(self):
        rooms = self.chain(2, "unused_cloud")
        for i, r in enumerate(rooms):
            r.db.area_id = None
            r.db.illium_room = True
            r.db.map_zone = "illium"
            r.db.illium_kind = "street"
            r.db.illium_id = monsters.CLOUD_ROAD_ID if i == 0 else "TEST_CLOUD_%d" % i
            r.tags.add(r.db.illium_id, category="illium_id")
        spec = {"id": "test_fresh", "key": "a fresh slime", "short": "fresh slime",
                "home": monsters.CLOUD_ROAD_ID, "hp": 12, "dmg": [1, 2], "xp": 100,
                "weight_kg": 1, "desc": "A slime.", "playground": True}
        with patch.object(monsters, "load_roster", return_value={"monsters": [spec]}):
            m = monsters.spawn_fresh_cloud_road_starter(spec)
            self.assertIsNotNone(m)
            wait = monsters.on_monster_death(m)
            self.assertTrue(60 <= wait <= 360)
            monsters.ensure_cloud_road_starters()
            key = "fresh:test_fresh"
            self.assertIsNotNone(mr.pending(key))
            self.expire(key)
            new = mr.run_pending(key)
            self.assertIsNotNone(new)
            self.assertEqual(new.location, rooms[1])
            monsters.ensure_cloud_road_starters()
            copies = [o for o in monsters.living_monsters() if o.db.monster_id == "test_fresh"]
            self.assertEqual(len(copies), 1)

    def test_newbie_respawn_survives_area_sync(self):
        area = gnosis.NEWBIE_AREAS[0]
        with patch.object(gnosis, "NEWBIE_AREAS", [area]):
            gnosis.ensure_gnosis_and_newbie_areas()
            rspec = area["rooms"][0]
            home = gnosis._find_by_tag("room_" + rspec["id"])
            mob_id = rspec["mobs"][0]
            slot = "newbie_%s_%s_%s" % (area["id"], rspec["id"], mob_id)
            m = gnosis._find_by_tag(slot)
            total = sum(1 for o in monsters.living_monsters() if o.db.newbie_area_id == area["id"])
            wait = monsters.on_monster_death(m)
            self.assertTrue(60 <= wait <= 360)
            self.assertIsNone(gnosis._find_by_tag(slot))
            gnosis.ensure_gnosis_and_newbie_areas()
            self.assertIsNone(gnosis._find_by_tag(slot))
            key = "newbie:" + slot
            mr._slot_callbacks.clear()
            mr.tick()
            self.assertIsNotNone(mr.pending(key))
            self.expire(key)
            mr.tick()
            new = gnosis._find_by_tag(slot)
            self.assertIsNotNone(new)
            self.assertNotEqual(new.location, home)
            self.assertEqual(new.location.db.area_id, area["id"])
            dest = new.location
            gnosis.ensure_gnosis_and_newbie_areas()
            again = gnosis._find_by_tag(slot)
            self.assertIsNotNone(again)
            self.assertEqual(again.id, new.id)
            self.assertEqual(again.location, dest)
            total2 = sum(1 for o in monsters.living_monsters() if o.db.newbie_area_id == area["id"])
            self.assertEqual(total, total2)

    def test_area_dungeon_and_ecosystem(self):
        from world.areas import loader
        from world import undercroft, ecosystem

        mod = types.ModuleType("world.areas._test_respawn_area")
        mod.AREA_ID = "respawn_test_area"
        mod.TAG = "respawn_test_id"
        mod.MONSTER_TAG = "respawn_test_monster"
        mod.ROOMS = [{"id": "rt_%d" % i, "title": r.key, "desc": "Test"} for i, r in enumerate(self.rooms)]
        for i, r in enumerate(self.rooms):
            r.tags.add("rt_%d" % i, category=mod.TAG)
        mod.MONSTERS = [{"id": "rt_wolf", "key": "a test wolf", "room": "rt_0", "level": 3,
                         "hp": 20, "dmg": [2, 4], "xp": 20}]
        import sys
        with patch.dict(sys.modules, {mod.__name__: mod}):
            loader.spawn_area_module(mod)
            m = loader._find_by_tag("rt_wolf", mod.MONSTER_TAG)
            wait = monsters.on_monster_death(m)
            self.assertTrue(60 <= wait <= 360)
            loader.spawn_area_module(mod)
            self.assertIsNone(loader._find_by_tag("rt_wolf", mod.MONSTER_TAG))
            key = "area:respawn_test_monster:rt_wolf"
            self.expire(key)
            new = mr.run_pending(key)
            self.assertIsNotNone(new)
            self.assertNotEqual(new.location, self.rooms[0])
            self.assertEqual(new.location.db.area_id, "respawn_test_area")

        undercroft.sync_undercroft(spawn=True)
        spec = undercroft.load_data()["monsters"][0]
        m = undercroft._monster_for(spec["id"])
        kill = m.location
        undercroft.on_dungeon_death(m, killer=self.c)
        undercroft.maintenance()
        undercroft.sync_undercroft(spawn=True)
        self.assertIsNone(undercroft._monster_for(spec["id"]))
        key = "undercroft:" + spec["id"]
        self.expire(key)
        new = mr.run_pending(key)
        self.assertIsNotNone(new)
        self.assertNotEqual(new.location, kill)
        self.assertTrue(new.location.db.undercroft_room)

        # City animals: keep the ecosystem's own species and identifiers.
        city = self.chain(2, "unused_eco")
        for i, r in enumerate(city):
            r.db.area_id = None
            r.db.illium_room = True
            r.db.illium_kind = "street"
            r.db.map_zone = "illium"
        cat = dict(ecosystem.STRAY_CAT_SPECS[0])
        with patch.object(ecosystem, "_find_room", return_value=city[0]), \
             patch.object(ecosystem, "STRAY_CAT_SPECS", [cat]), \
             patch.object(ecosystem, "STREET_DOG_SPECS", []):
            m = ecosystem._spawn_eco_mob(cat, "cat")
            wait = monsters.on_monster_death(m)
            self.assertTrue(60 <= wait <= 360)
            self.assertIsNone(ecosystem._spawn_eco_mob(cat, "cat"))
            key = "ecosystem:" + cat["eco_id"]
            self.expire(key)
            new = mr.run_pending(key)
            self.assertIsNotNone(new)
            self.assertEqual(new.location, city[1])

    def test_corpse_fates_unchanged_and_temporary_creatures_do_not_respawn(self):
        class Pick:
            def __init__(self, fate):
                self.fate = fate
            def choice(self, seq):
                return self.fate
            def __getattr__(self, name):
                import random
                return getattr(random, name)

        room = self.rooms[0]
        before = set(mr.all_pending())
        for fate in ("rot", "roaches", "undead"):
            m = self.mob(level=1, room=room)
            corpse = monsters.drop_corpse(m)
            m.delete()
            self.assertEqual(ce.resolve_corpse_fate(corpse, rng=Pick(fate)), "roaches")
        m = self.mob(level=1, room=room)
        ce.reanimate_corpse(monsters.drop_corpse(m))
        m.delete()
        roaches = [o for o in room.contents if o.db.corpse_roach_expires_at]
        self.assertTrue(3 <= len(roaches) <= 7)
        undead = [o for o in room.contents if o.db.is_reanimated]
        self.assertEqual(len(undead), 1)
        self.assertLessEqual(undead[0].db.dmg_max, 3)
        for o in roaches + undead:
            self.assertEqual(monsters.on_monster_death(o), 0)
            self.assertFalse(ObjectDB.objects.filter(id=o.id).exists() if o.id else False)
        self.assertEqual(set(mr.all_pending()), before)

        m = self.mob(level=1, room=room)
        corpse = monsters.drop_corpse(m)
        corpse.db.eaten = True
        self.assertIsNone(ce.resolve_corpse_fate(corpse, now=time.time() + 1000))
