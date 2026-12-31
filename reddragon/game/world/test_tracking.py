"""Tests for scent trails, tracking hunters and cover tracks counterplay."""

import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import tracking as T


class TrackingTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.a = self.room1
        self.b = self.room2
        self.c = create_object("typeclasses.rooms.Room", key="Track Room C")
        self.e_ab = create_object("typeclasses.exits.Exit", key="north", location=self.a, destination=self.b)
        self.e_ba = create_object("typeclasses.exits.Exit", key="south", location=self.b, destination=self.a)
        self.e_bc = create_object("typeclasses.exits.Exit", key="east", location=self.b, destination=self.c)
        self.e_cb = create_object("typeclasses.exits.Exit", key="west", location=self.c, destination=self.b)
        p = self.char1
        p.db.level = 10
        p.db.char_class = "Adventurer"
        p.db.main_guilds = []
        p.db.sub_guild_levels = {}
        p.db.hp = 100
        self.msgs = []
        p.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)
        p.location = self.a

    def _walk(self, dest, exit_obj):
        src = self.char1.location
        self.char1.location = dest
        T.record_move(self.char1, src, move_type="traverse", exit_obj=exit_obj)

    def test_trail_records_direction_in_memory(self):
        self._walk(self.b, self.e_ab)
        rows = T.trails_in(self.a)
        mine = [e for e, _f in rows if e["pid"] == self.char1.id]
        self.assertEqual(mine[0]["left"], "north")
        self.assertIsNone(self.a.attributes.get("scent_trails"))
        rows_b = [e for e, _f in T.trails_in(self.b) if e["pid"] == self.char1.id]
        self.assertEqual(rows_b[0]["arrived"], "south")

    def test_trail_fades_and_rain_speeds_fading(self):
        self._walk(self.b, self.e_ab)
        e = [e for e, _f in T.trails_in(self.a)][0]
        later = e["t"] + T.TRAIL_SECONDS * 0.6
        dry = T.freshness(self.a, e, later)
        self.a.db.raining = True
        wet = T.freshness(self.a, e, later)
        self.assertGreater(dry, 0)
        self.assertLess(wet, dry)
        self.assertEqual(T.trails_in(self.a, e["t"] + T.TRAIL_SECONDS + 1), [])

    def test_teleport_and_water_break_trail(self):
        self._walk(self.b, self.e_ab)
        src = self.char1.location
        self.char1.location = self.c
        T.record_move(self.char1, src, move_type="move")
        e = [e for e, _f in T.trails_in(self.b) if e["pid"] == self.char1.id][0]
        self.assertTrue(e.get("broken"))
        self.char1.location = self.b
        self.c.db.is_underwater = True
        self._walk(self.c, self.e_bc)
        self.assertEqual([e for e, _f in T.trails_in(self.c) if e["pid"] == self.char1.id], [])

    def test_room_cap(self):
        now = time.time()
        for i in range(T.ROOM_CAP + 10):
            T._room_trails(self.a).append({"pid": 1000 + i, "name": "x", "t": now, "strength": 1.0, "left": "north"})
        self.assertLessEqual(len(T.trails_in(self.a, now)), T.ROOM_CAP)

    def test_mist_mage_leaves_no_trail(self):
        self.char1.db.mist_form = True
        self.assertEqual(T.scent_factor(self.char1), 0.0)
        self._walk(self.b, self.e_ab)
        self.assertEqual([f for e, f in T.trails_in(self.a) if e["pid"] == self.char1.id], [])

    def test_flying_and_invisible_silent_reduce_scent(self):
        base = T.scent_factor(self.char1)
        self.char1.db.flying = True
        self.assertLess(T.scent_factor(self.char1), base)
        self.char1.db.flying = False
        self.char1.db.invisible = True
        only_invis = T.scent_factor(self.char1)
        self.char1.db.silent = True
        self.assertLess(T.scent_factor(self.char1), only_invis)

    def _nightblade(self, gl):
        self.char1.db.char_class = "Nightblade"
        self.char1.db.main_guilds = ["Nightblade"]
        self.char1.db.guild_level = gl
        self.char1.db.main_guild_levels = {"Nightblade": gl}

    def test_rogue_cover_tracks_gates_and_weakens(self):
        self.assertFalse(T.knows_skill(self.char1, "cover tracks"))
        self.assertIn("not learned", T.use_skill(self.char1, "cover tracks"))
        self._nightblade(8)
        self.assertFalse(T.knows_skill(self.char1, "cover tracks"))
        self._nightblade(9)
        self.assertTrue(T.knows_skill(self.char1, "cover tracks"))
        self.assertFalse(T.knows_skill(self.char1, "false trail"))
        self._walk(self.b, self.e_ab)
        before = [f for e, f in T.trails_in(self.a) if e["pid"] == self.char1.id][0]
        msg = T.use_skill(self.char1, "hide tracks")
        self.assertIn("seconds", msg)
        after = [f for e, f in T.trails_in(self.a) if e["pid"] == self.char1.id][0]
        self.assertLess(after, before)
        self.assertLess(T.scent_factor(self.char1), 1.0)
        self.assertIn("more seconds", T.use_skill(self.char1, "cover tracks"))

    def test_thornblade_woodsman_line_and_wayfarer(self):
        from world import druid_arts as DA

        plan = DA.thornblade_plan()
        self.assertEqual(plan["cover tracks"], 12)
        self.assertEqual(plan["false trail"], 15)
        self.assertEqual(plan["pass without trace"], 18)
        self.char1.db.char_class = "Grovekeeper"
        self.char1.db.guild_level = 12
        self.char1.db.main_guild_levels = {"Grovekeeper": 12}
        self.assertTrue(T.knows_skill(self.char1, "cover tracks"))
        self.char1.db.char_class = "Wayfarer"
        self.char1.db.main_guilds = ["Wayfarer"]
        self.char1.db.guild_level = 15
        self.char1.db.main_guild_levels = {"Wayfarer": 15}
        self.assertTrue(T.knows_skill(self.char1, "cover tracks"))

    def test_pass_without_trace_ends_trail(self):
        self._nightblade(18)
        self._walk(self.b, self.e_ab)
        T.use_skill(self.char1, "pass without trace")
        self.assertEqual(T.scent_factor(self.char1), 0.0)
        self.assertEqual([f for e, f in T.trails_in(self.a) if e["pid"] == self.char1.id], [])

    def test_false_trail_marks_decoy(self):
        self._nightblade(14)
        T.use_skill(self.char1, "false trail")
        self.char1.location = self.b
        self._walk(self.c, self.e_bc)
        e = [e for e, _f in T.trails_in(self.b) if e["pid"] == self.char1.id][0]
        self.assertEqual(e.get("decoy"), "south")

    def test_scent_command_reads_trails(self):
        from world import druid_arts as DA

        self.char2.location = self.a
        self.char2.db.level = 10
        src = self.char2.location
        self.char2.location = self.b
        T.record_move(self.char2, src, move_type="traverse", exit_obj=self.e_ab)
        self.char1.db.char_class = "Shapeshifter"
        self.char1.location = self.a
        text = DA.scent(self.char1)
        self.assertIn("leads north", text)

    def _pack(self, kind="wolf", room=None):
        spec = {"id": "test_pack", "kind": kind, "area": "none", "count": 3, "level": 9}
        room = room or self.a
        members = [T._spawn_member(spec, room) for _ in range(3)]
        return spec, {"members": members, "home": room, "state": "idle", "quarry": None,
                      "started": 0.0, "steps": 0, "last_step": 0.0, "warned": False, "respawn_at": 0.0}

    def test_pack_follows_trail_warns_and_attacks(self):
        spec, st = self._pack(room=self.c)
        # quarry walks a -> b -> c? Put quarry trail from c? Simpler: quarry walks b -> a, pack in c? 
        p = self.char1
        p.location = self.b
        self._walk(self.a, self.e_ba)
        # pack sits in b, next to quarry in a
        for m in st["members"]:
            m.location = self.b
        now = time.time()
        q = T._find_quarry(st, now)
        self.assertEqual(q, p)
        st.update({"state": "tracking", "quarry": p, "started": now, "last_step": 0.0})
        T._warn(st, "wolf", p)
        self.assertTrue(st.get("warned"), self.msgs)
        self.assertTrue(self.msgs)
        nxt = T._next_room(st, p, now)
        self.assertEqual(nxt, self.a)
        T._move_pack(st, nxt, "wolf")
        self.assertEqual(st["members"][0].location, self.a)
        T._attack(st, "wolf", p)
        self.assertEqual(p.ndb.combat_target, st["members"][0])
        from world import combat

        combat.stop_combat(p)

    def test_newbie_and_refuge_protection(self):
        self.char1.db.level = 4
        self.assertFalse(T.huntable(self.char1))
        self.char1.db.level = 5
        self.char1.location = self.a
        self.a.db.safe = True
        self.assertFalse(T.huntable(self.char1))
        self.assertTrue(T.is_refuge(self.a))
        self.a.db.safe = False
        self.a.db.illium_room = True
        self.assertTrue(T.is_refuge(self.a))

    def test_hunter_xp_fits_level(self):
        from world import monsters

        spec, st = self._pack()
        m = st["members"][0]
        self.assertEqual(m.db.xp_reward, monsters.canonical_monster_xp(9))
        self.assertEqual(len(st["members"]), 3)

    def test_help_and_no_dashes(self):
        h = T.help_dict()
        self.assertEqual(h["key"], "tracking")
        texts = [h["text"]]
        for k in T.KINDS.values():
            texts += list(k["warn"]) + list(k["arrive"]) + list(k["giveup"])
        texts += list(T.COVER_LINES) + list(T.FALSE_LINES) + list(T.TRACE_LINES)
        for t in texts:
            self.assertNotIn("\u2014", t)
            self.assertNotIn("\u2013", t)
