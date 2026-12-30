"""
Unit tests for bounded monster evolution (power_for_kills), Nemesis monsters,
equipment kill-history provenance, and hidden world discoveries.
"""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import chronicle, death_channel, discoveries, item_history, monsters, nemesis


class TestBoundedPowerForKills(EvenniaTest):
    def test_power_for_kills_monotonic_bounded_and_sane(self):
        p0 = monsters.power_for_kills(0)
        p5 = monsters.power_for_kills(5)
        p10 = monsters.power_for_kills(10)
        p20 = monsters.power_for_kills(20)
        p50 = monsters.power_for_kills(50)

        self.assertAlmostEqual(p0, 1.0, places=6)
        self.assertLess(p0, p5)
        self.assertLess(p5, p10)
        self.assertLess(p10, p20)
        self.assertLess(p20, p50)

        ceiling = 1.0 + monsters.MAX_EXTRA_POWER
        self.assertLessEqual(ceiling, 3.6)
        self.assertLess(p10, 3.0)
        self.assertLess(p20, ceiling)
        self.assertLess(p50, ceiling)
        self.assertAlmostEqual(monsters.power_for_kills(-4), 1.0, places=6)
        self.assertAlmostEqual(monsters.power_for_kills(None), 1.0, places=6)

    def test_evolution_traits_unlock_at_milestones(self):
        self.assertEqual(monsters.evolution_traits_for_kills(0), [])
        self.assertEqual(monsters.evolution_traits_for_kills(2), [])
        self.assertEqual(monsters.evolution_traits_for_kills(3), ["scarred_hide"])
        self.assertIn("relentless_pursuit", monsters.evolution_traits_for_kills(6))
        self.assertIn("keen_instinct", monsters.evolution_traits_for_kills(10))
        self.assertEqual(len(monsters.evolution_traits_for_kills(20)), 4)

    def test_scaled_stats_strictly_increase_early_and_stay_bounded(self):
        spec = {"id": "sewer_rat", "hp": 13, "dmg": [1, 3], "xp": 30, "home": "S_12_31"}
        prev_hp = 0
        for k in range(8):
            st = monsters.scaled_stats(spec, k)
            self.assertGreater(st["max_hp"], prev_hp)
            prev_hp = st["max_hp"]
        st50 = monsters.scaled_stats(spec, 50)
        self.assertLessEqual(st50["max_hp"], int(round(13 * (1.0 + monsters.MAX_EXTRA_POWER))) + 1)


class TestNemesisSystem(EvenniaTest):
    def setUp(self):
        super().setUp()
        nemesis.clear_ledger()
        self.room = create_object("typeclasses.rooms.Room", key="Titan Street")
        self.mob = create_object("typeclasses.monsters.Monster", key="a gutter goblin", location=self.room)
        self.mob.db.is_monster = True
        self.mob.db.short_name = "gutter goblin"
        self.mob.db.level = 5
        self.mob.db.max_hp = 100
        self.mob.db.hp = 100
        self.char1.location = self.room
        self.char2.location = self.room
        self.char1.db.gold = 0
        self.char2.db.gold = 0

    def test_promote_nemesis_and_rank_up(self):
        self.char1.db.last_damage_type = "fire"
        info1 = nemesis.promote_nemesis(self.mob, self.char1)
        self.assertIsNotNone(info1)
        self.assertTrue(nemesis.is_nemesis(self.mob))
        self.assertEqual(self.mob.db.nemesis_rank, 1)
        self.assertEqual(self.mob.db.nemesis_victims, [self.char1.key])
        self.assertGreater(self.mob.db.nemesis_bounty_gold, 0)
        self.assertIn(info1["epithet"], self.mob.key)
        self.assertAlmostEqual(self.mob.db.nemesis_resistances["fire"], nemesis.RESIST_STEP)
        self.assertEqual(self.mob.db.max_hp, 110)

        # Second kill raises rank, bounty, resistance, and victims.
        bounty1 = self.mob.db.nemesis_bounty_gold
        info2 = nemesis.promote_nemesis(self.mob, self.char2, damage_type="fire")
        self.assertEqual(info2["rank"], 2)
        self.assertEqual(self.mob.db.nemesis_victims, [self.char1.key, self.char2.key])
        self.assertGreater(self.mob.db.nemesis_bounty_gold, bounty1)
        self.assertAlmostEqual(self.mob.db.nemesis_resistances["fire"], nemesis.RESIST_STEP * 2)

        # Repeated promotions cap resistance and HP bonus cleanly.
        for _ in range(12):
            nemesis.promote_nemesis(self.mob, self.char1, damage_type="fire")
        self.assertLessEqual(self.mob.db.nemesis_resistances["fire"], nemesis.MAX_NEMESIS_RESIST)
        self.assertLessEqual(self.mob.db.max_hp, 150)

    def test_city_guard_cannot_become_nemesis(self):
        guard = create_object("typeclasses.monsters.Monster", key="Watchman", location=self.room)
        guard.db.is_monster = True
        guard.db.city_guard = True
        self.assertIsNone(nemesis.promote_nemesis(guard, self.char1))
        self.assertFalse(nemesis.is_nemesis(guard))

    def test_on_nemesis_slain_pays_bounty_drops_trophy_and_chronicles(self):
        nemesis.promote_nemesis(self.mob, self.char1, damage_type="cold")
        expected_bounty = self.mob.db.nemesis_bounty_gold
        expected_name = self.mob.db.nemesis_name

        res = nemesis.on_nemesis_slain(self.mob, slayer=self.char2)
        self.assertIsNotNone(res)
        self.assertEqual(res["bounty_gold"], expected_bounty)
        self.assertEqual(self.char2.db.gold, expected_bounty)
        self.assertIsNotNone(res["trophy"])
        self.assertEqual(res["trophy"].location, self.char2)
        self.assertIn(expected_name, res["trophy"].key)
        self.assertIn("Provenance:", item_history.format_provenance(res["trophy"]))

        # Idempotent on second call.
        self.assertIsNone(nemesis.on_nemesis_slain(self.mob, slayer=self.char2))
        self.assertEqual(self.char2.db.gold, expected_bounty)

        # Active ledger cleared, slain ledger populated, Chronicle updated.
        self.assertEqual(nemesis.active_nemeses(), [])
        slain = nemesis.slain_nemeses(limit=5)
        self.assertEqual(len(slain), 1)
        self.assertEqual(slain[0]["slayer"], self.char2.key)
        rec = chronicle.current_record()
        self.assertTrue(any(e["nemesis"] == expected_name for e in rec.get("nemeses_slain", [])))

    def test_death_channel_promotes_killing_monster_and_board_renders(self):
        death_channel.announce_player_death(self.char1, killer=self.mob)
        self.assertTrue(nemesis.is_nemesis(self.mob))
        board = nemesis.render_nemesis_board()
        self.assertIn(self.mob.db.nemesis_name, board)
        self.assertIn("Bounty:", board)


class TestItemHistoryProvenance(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.room = create_object("typeclasses.rooms.Room", key="Cloud Road")
        self.char1.location = self.room
        self.char2.location = self.room

    def test_plain_item_has_no_invented_provenance(self):
        plain = create_object("typeclasses.items.GameItem", key="a rusty spoon", location=self.room)
        plain.move_to(self.char1, quiet=True)
        self.assertEqual(item_history.format_provenance(plain), "")
        self.assertNotIn("Provenance:", plain.return_appearance(self.char1))

    def test_rare_weapon_tracks_owners_and_notable_kills(self):
        blade = create_object("typeclasses.items.GameItem", key="Ashbringer", location=self.room)
        blade.db.category = "weapon"
        blade.db.rarity = "legendary"
        blade.db.desc = "A heavy blade forged from blackened meteoric iron."

        blade.move_to(self.char1, quiet=True)
        hist = item_history.get_history(blade)
        self.assertEqual(hist["first_owner"], self.char1.key)
        self.assertEqual(hist["owner_count"], 1)

        blade.move_to(self.char2, quiet=True)
        hist = item_history.get_history(blade)
        self.assertEqual(hist["first_owner"], self.char1.key)
        self.assertEqual(hist["owners"], [self.char1.key, self.char2.key])
        self.assertEqual(hist["owner_count"], 2)

        # Trash mob (< 50k XP) is ignored.
        blade.db.wielded = True
        trash = create_object("typeclasses.monsters.Monster", key="a tiny rat", location=self.room)
        trash.db.xp_value = 120
        self.assertEqual(item_history.record_notable_kill_for_character(self.char2, trash), [])

        # Boss (>= 50k XP) is recorded with date and moon.
        boss = create_object("typeclasses.monsters.Monster", key="Tiamat", location=self.room)
        boss.db.xp_value = 20_000_000
        boss.db.is_boss = True
        updated = item_history.record_notable_kill_for_character(self.char2, boss, when=1767225600.0)
        self.assertEqual(updated, [blade])

        appearance = blade.return_appearance(self.char2)
        self.assertIn("Provenance: First carried by %s (2 bearers)." % self.char1.key, appearance)
        self.assertIn("Notable kill: Tiamat (2026-01-01, under ", appearance)


class TestHiddenWorldDiscoveries(EvenniaTest):
    def setUp(self):
        super().setUp()
        discoveries.clear_ledger()
        self.char1.db.gold = 0
        self.char1.db.xp = 0
        self.char1.db.task_points = 0
        self.char2.db.gold = 0
        self.char2.db.xp = 0
        self.char2.db.task_points = 0

    def test_at_least_fifteen_handcrafted_discoveries(self):
        self.assertGreaterEqual(len(discoveries.DISCOVERIES), 15)
        for did, spec in discoveries.DISCOVERIES.items():
            self.assertEqual(did, spec["id"])
            self.assertTrue(spec["title"])
            self.assertTrue(spec["area"])
            self.assertTrue(spec["room_match"])
            self.assertGreater(spec["first_task_points"], 0)

    def test_first_and_repeat_discoverer_flow(self):
        room = create_object("typeclasses.rooms.Room", key="The Moonwell Clearing")
        room.db.area_name = "Elf Forest of Misty Islands"
        room.db.landmark = "The Moonwell Clearing"
        self.char1.location = room
        self.char2.location = room

        res1 = discoveries.investigate_room(self.char1)
        self.assertEqual(res1["status"], "first")
        self.assertEqual(res1["title"], "Witness of the Moonwell")
        self.assertEqual(self.char1.db.task_points, 10)
        self.assertEqual(self.char1.db.gold, 220)
        self.assertIn("Witness of the Moonwell", self.char1.db.discovery_titles)

        # Chronicle recorded the first discovery.
        rec = chronicle.current_record()
        self.assertTrue(any(d["discoverer"] == self.char1.key for d in rec.get("discoveries", [])))

        # Same character gets 'already'.
        res_dup = discoveries.investigate_room(self.char1)
        self.assertEqual(res_dup["status"], "already")
        self.assertEqual(self.char1.db.task_points, 10)

        # Second character gets repeat XP/gold and credits first discoverer.
        res2 = discoveries.investigate_room(self.char2)
        self.assertEqual(res2["status"], "repeat")
        self.assertEqual(res2["first_discoverer"], self.char1.key)
        self.assertEqual(self.char2.db.gold, 70)
        self.assertEqual(self.char2.db.xp, 1800)
        self.assertIn(self.char1.key, res2["message"])

        # Discovery log shows the uncovered secret without spoiling the rest.
        log = discoveries.render_discovery_log()
        self.assertIn("1 of %d uncovered" % len(discoveries.DISCOVERIES), log)
        self.assertIn(self.char1.key, log)

    def test_empty_room_gives_deadpan_message_and_area_hint(self):
        empty = create_object("typeclasses.rooms.Room", key="Quiet Trail")
        empty.db.area_name = "Elf Forest of Misty Islands"
        self.char1.location = empty
        res = discoveries.investigate_room(self.char1)
        self.assertEqual(res["status"], "none")
        self.assertIn("nothing hidden", res["message"].lower())
        self.assertIn("Elf Forest of Misty Islands", res["message"])


class TestCommandsAndDeathHookIntegration(EvenniaTest):
    def setUp(self):
        super().setUp()
        nemesis.clear_ledger()
        discoveries.clear_ledger()
        self.room = create_object("typeclasses.rooms.Room", key="The Moonwell Clearing")
        self.room.db.area_name = "Elf Forest of Misty Islands"
        self.room.db.landmark = "The Moonwell Clearing"
        self.char1.location = self.room
        self.char2.location = self.room
        self.char1.db.gold = 0
        self.char2.db.gold = 0
        self.char1.db.task_points = 0

    def test_on_monster_death_settles_nemesis_and_logs_weapon_kill(self):
        mob = create_object("typeclasses.monsters.Monster", key="a dusk wolf", location=self.room)
        mob.db.is_monster = True
        mob.db.short_name = "dusk wolf"
        mob.db.level = 12
        mob.db.max_hp = 200
        mob.db.hp = 200
        nemesis.promote_nemesis(mob, self.char1, damage_type="slash")
        expected_bounty = mob.db.nemesis_bounty_gold
        expected_name = mob.db.nemesis_name

        blade = create_object("typeclasses.items.GameItem", key="Moonfang", location=self.char2)
        blade.db.category = "weapon"
        blade.db.rarity = "rare"
        blade.db.wielded = True
        item_history.record_owner(blade, self.char2)

        mob.db.last_attacker = self.char2
        monsters.on_monster_death(mob, killing_damage_type="slash")

        self.assertEqual(self.char2.db.gold, expected_bounty)
        hist = item_history.get_history(blade)
        self.assertEqual(len(hist["notable_kills"]), 1)
        self.assertEqual(hist["notable_kills"][0]["foe"], expected_name)
        self.assertTrue(hist["notable_kills"][0]["nemesis"])

    def test_nemesis_and_investigate_commands(self):
        from commands.nemesis import CmdNemesis
        from commands.discoveries import CmdInvestigate

        captured = []
        orig_msg = self.char1.msg
        self.char1.msg = lambda text, *a, **kw: captured.append(str(text))
        try:
            cmd_n = CmdNemesis()
            cmd_n.caller = self.char1
            cmd_n.args = ""
            cmd_n.cmdstring = "nemesis"
            cmd_n.func()
            self.assertTrue(any("Active Nemesis Bounties" in m for m in captured))

            captured.clear()
            cmd_i = CmdInvestigate()
            cmd_i.caller = self.char1
            cmd_i.args = ""
            cmd_i.cmdstring = "investigate"
            cmd_i.func()
            self.assertTrue(any("First Discovery" in m for m in captured))

            captured.clear()
            cmd_i.args = "log"
            cmd_i.func()
            self.assertTrue(any("World Discoveries" in m and "1 of" in m for m in captured))
        finally:
            self.char1.msg = orig_msg
