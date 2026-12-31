"""Tests for HOLM gods, alignment-gated worship, preaching and Celestial Boons."""

import time

from evennia.utils.test_resources import EvenniaTest

from world import god_worship as GW

DAY = 86400.0


class GodsTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.db.char_class = "Adventurer"
        self.c.db.main_guilds = []
        self.c.db.level = 12
        self.c.db.alignment = "Neutral"
        self.c.db.max_hp = 100
        self.c.db.hp = 50
        self.c.db.max_sp = 100
        self.c.db.sp = 50
        self.room1.db.illium_id = "landmark_ca"
        GW._MEM_CACHE.clear()

    def _dark_altar(self, slug):
        self.room1.db.illium_id = None
        self.room1.db.god_altar = slug

    def test_god_list_bands(self):
        bands = [GW.GODS[s]["band"] for s in GW.GOD_ORDER]
        self.assertEqual(bands.count("light"), 3)
        self.assertEqual(bands.count("neutral"), 2)
        self.assertEqual(bands.count("dark"), 5)
        for slug in GW.DARK_PATRONS:
            self.assertEqual(GW.GODS[slug]["band"], "dark")
        for slug in GW.GOD_ORDER:
            self.assertTrue(GW.GODS[slug]["lore"])
            self.assertTrue(GW.GODS[slug]["quest"])

    def test_worship_sets_deity(self):
        ok, msg = GW.worship(self.c, "solarius")
        self.assertTrue(ok, msg)
        self.assertEqual(self.c.db.deity, "solarius")
        self.assertEqual(self.c.db.pantheon_god, "solarius")

    def test_worship_requires_altar(self):
        self.room1.db.illium_id = None
        self.room1.key = "A Muddy Road"
        ok, msg = GW.worship(self.c, "vaelora")
        self.assertFalse(ok)
        self.assertIn("altar", msg)
        self.assertIsNone(self.c.db.deity)

    def test_holy_guild_refuses_dark(self):
        for guild in ("Dawnweaver", "Paladin", "Sun Templar", "Aegisweaver"):
            self.c.db.char_class = guild
            self.c.db.main_guilds = [guild]
            self._dark_altar("lloth")
            ok, msg = GW.worship(self.c, "lloth")
            self.assertFalse(ok, guild)
            self.assertIn("holy vows", msg)
            self.assertIsNone(self.c.db.deity)

    def test_dawnweaver_branch_refuses_dark(self):
        self.c.db.char_class = "Dawnweaver"
        self.c.db.sub_guild_levels = {"sun_mender": 2}
        self._dark_altar("vexis")
        ok, msg = GW.worship(self.c, "vexis")
        self.assertFalse(ok)
        self.assertIn("holy vows", msg)

    def test_holy_guild_may_worship_light(self):
        self.c.db.char_class = "Paladin"
        ok, msg = GW.worship(self.c, "solarius")
        self.assertTrue(ok, msg)

    def test_unraveler_own_patron_only(self):
        self.c.db.char_class = "Inquisitor of Dusk"
        self.c.db.main_guilds = ["Inquisitor of Dusk"]
        self.c.db.alignment = "Evil"
        ok, msg = GW.worship(self.c, "solarius")
        self.assertFalse(ok)
        self.assertIn("dark patron", msg)
        self.c.db.unraveler_patron = "mordulak"
        self._dark_altar("lloth")
        ok, msg = GW.worship(self.c, "lloth")
        self.assertFalse(ok)
        self.assertIn("own dark god", msg)
        self._dark_altar("mordulak")
        ok, msg = GW.worship(self.c, "iron")
        self.assertTrue(ok, msg)
        self.assertEqual(self.c.db.deity, "mordulak")

    def test_alignment_gate_on_join(self):
        self.c.db.alignment = "Demonic"
        ok, msg = GW.worship(self.c, "solarius")
        self.assertFalse(ok)
        self.assertIn("outside", msg)

    def test_drift_warns_then_goes_cold(self):
        GW.worship(self.c, "solarius")
        self.c.db.alignment = "Evil"
        first = GW.check_drift(self.c)
        self.assertIn("grows distant", first)
        self.assertFalse(self.c.db.deity_cold)
        second = GW.check_drift(self.c)
        self.assertIn("gone cold", second)
        self.assertTrue(GW.blessing_state(self.c)["cold"])
        self.assertEqual(GW.blessing_state(self.c)["amount"], 0)
        self.c.db.alignment = "Good"
        back = GW.check_drift(self.c)
        self.assertIn("warms", back)
        self.assertFalse(GW.blessing_state(self.c)["cold"])

    def test_renounce_clears_deity(self):
        GW.worship(self.c, "solarius")
        ok, msg = GW.renounce(self.c)
        self.assertTrue(ok)
        self.assertIsNone(self.c.db.deity)
        self.assertIsNone(GW.current_deity(self.c))

    def test_pantheon_plain_words(self):
        text = GW.pantheon_lines(self.c)
        self.assertIn("Light gods:", text)
        self.assertIn("Neutral gods:", text)
        self.assertIn("Dark gods:", text)
        self.assertIn("handful", text + " handful")
        self.assertNotIn("|", text)

    def test_follower_scaling_curve(self):
        self.assertAlmostEqual(GW.follower_bonus(0), 0.0)
        self.assertAlmostEqual(GW.follower_bonus(1), 0.05)
        self.assertAlmostEqual(GW.follower_bonus(10), 0.5)
        self.assertAlmostEqual(GW.follower_bonus(20), 0.75)
        self.assertAlmostEqual(GW.follower_bonus(500), 0.75)
        self.assertLess(GW.follower_bonus(15) - GW.follower_bonus(14), 0.05)

    def test_follower_tiers(self):
        self.assertEqual(GW.follower_tier(3), "handful")
        self.assertEqual(GW.follower_tier(12), "congregation")
        self.assertEqual(GW.follower_tier(40), "multitude")

    def test_blessing_buff_applied(self):
        GW.worship(self.c, "vaelora")
        h = GW._handler(self.c)
        self.assertIsNotNone(h.get(GW.BLESSING_BUFF_KEY))
        before = self.c.db.hp
        GW.blessing_tick(self.c)
        self.assertGreater(self.c.db.hp, before)

    def test_lore_entries(self):
        entries = GW.lore_entries()
        self.assertEqual(len(entries), len(GW.GOD_ORDER))
        from world import lore

        self.assertIn("god_solarius", lore.ENTRIES)

    def test_help(self):
        self.assertEqual(GW.help_dict()["key"], "gods")


class PreachTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.p = self.char1
        self.t = self.char2
        self.t.location = self.room1
        for ch in (self.p, self.t):
            ch.db.char_class = "Adventurer"
            ch.db.main_guilds = []
            ch.db.level = 12
            ch.db.alignment = "Neutral"
        self.room1.db.illium_id = "landmark_ca"
        GW.worship(self.p, "solarius")

    def test_preach_invites_same_room(self):
        ok, msg = GW.preach(self.p, self.t.key)
        self.assertTrue(ok, msg)
        self.assertEqual(len(self.t.db.preach_invites), 1)

    def test_preach_requires_same_room(self):
        self.t.location = self.room2
        ok, msg = GW.preach(self.p, self.t.key)
        self.assertFalse(ok)

    def test_conversion_credits_once(self):
        GW.preach(self.p, self.t.key)
        ok, msg = GW.worship(self.t, "solarius")
        self.assertTrue(ok, msg)
        self.assertIn("Welcome", msg)
        self.assertIn(str(self.t.id), GW.convert_records(self.p))
        ok, msg = GW.preach(self.p, self.t.key)
        self.assertFalse(ok)
        self.assertIn("nagging", msg)

    def test_conversion_after_24h_not_credited(self):
        now = time.time()
        GW.preach(self.p, self.t.key, now=now - 25 * 3600)
        ok, msg = GW.worship(self.t, "solarius", now=now)
        self.assertTrue(ok, msg)
        self.assertNotIn("Welcome", msg)
        self.assertEqual(GW.convert_records(self.p), {})

    def test_preach_respects_gates(self):
        self._dark(self.p)
        self.t.db.char_class = "Paladin"
        ok, msg = GW.preach(self.p, self.t.key)
        self.assertFalse(ok)
        self.assertIn("forbids", msg)

    def _dark(self, ch):
        GW.renounce(ch)
        ch.db.alignment = "Evil"
        self.room1.db.god_altar = "lloth"
        ok, msg = GW.worship(ch, "lloth")
        self.assertTrue(ok, msg)

    def _proven_record(self, cid, account, keys, now, **kw):
        rec = {
            "name": "c%s" % cid,
            "god": "solarius",
            "current_god": "solarius",
            "preached_at": now - 10 * DAY,
            "converted_at": now - 8 * DAY,
            "account": account,
            "account_created": now - 60 * DAY,
            "bot": False,
            "level": 12,
            "active_seconds": 4 * 3600,
            "last_active": now,
            "addr_keys": keys,
        }
        rec.update(kw)
        return rec

    def _set(self, recs):
        self.p.db.preach_converts = recs

    def test_proven_convert_counts(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, ["ip:10.0.0.1"], now)})
        self.assertEqual(GW.proven_converts(self.p, now)[0], 1)

    def test_pending_until_level_10(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, [], now, level=9)})
        self.assertEqual(GW.proven_converts(self.p, now), (0, 1))

    def test_pending_until_three_hours_active(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, [], now, active_seconds=2 * 3600)})
        self.assertEqual(GW.proven_converts(self.p, now), (0, 1))

    def test_pending_until_seven_days_faithful(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, [], now, converted_at=now - 6 * DAY)})
        self.assertEqual(GW.proven_converts(self.p, now), (0, 1))

    def test_convert_who_left_not_counted(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, [], now, current_god=None)})
        self.assertEqual(GW.proven_converts(self.p, now)[0], 0)

    def test_same_account_not_counted(self):
        now = time.time()
        mine = GW.account_id(self.p)
        self._set({"1": self._proven_record(1, mine, [], now)})
        self.assertEqual(GW.proven_converts(self.p, now)[0], 0)

    def test_bot_not_counted(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, [], now, bot=True)})
        self.assertEqual(GW.proven_converts(self.p, now)[0], 0)

    def test_new_account_within_48h_not_counted(self):
        now = time.time()
        rec = self._proven_record(1, 101, [], now)
        rec["account_created"] = rec["preached_at"] - 3600
        self._set({"1": rec})
        self.assertEqual(GW.proven_converts(self.p, now)[0], 0)

    def test_same_subnet_cluster_counts_once(self):
        now = time.time()
        self._set({
            "1": self._proven_record(1, 101, ["ip:10.1.2.3", "net:10.1.2.0/24"], now),
            "2": self._proven_record(2, 102, ["ip:10.1.2.99", "net:10.1.2.0/24"], now),
            "3": self._proven_record(3, 103, ["ip:10.1.2.50", "net:10.1.2.0/24"], now),
            "4": self._proven_record(4, 104, ["ip:192.168.5.5", "net:192.168.5.0/24"], now),
        })
        self.assertEqual(GW.proven_converts(self.p, now)[0], 2)

    def test_cluster_with_preacher_counts_once(self):
        now = time.time()
        self.p.db.worship_addr_hist = [["10.9.9.9", now]]
        self._set({
            "1": self._proven_record(1, 101, ["ip:10.9.9.40", "net:10.9.9.0/24"], now),
            "2": self._proven_record(2, 102, ["ip:10.9.9.41", "net:10.9.9.0/24"], now),
        })
        self.assertEqual(GW.proven_converts(self.p, now)[0], 1)

    def test_inactive_convert_not_counted(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, [], now, last_active=now - 8 * DAY)})
        self.assertEqual(GW.proven_converts(self.p, now)[0], 0)

    def test_boon_tiers_and_achievements(self):
        now = time.time()
        recs = {}
        for i in range(5):
            recs[str(i)] = self._proven_record(i, 200 + i, ["ip:10.%d.0.1" % (i + 20)], now)
        self._set(recs)
        count, pending, new = GW.refresh_boons(self.p, now)
        self.assertEqual(count, 5)
        self.assertTrue(new)
        self.assertEqual(self.p.db.celestial_boons.get("solarius"), 1)
        from world import achievements

        self.assertTrue(achievements.has(self.p, "celestial_boon_1"))
        self.assertEqual(GW.boon_tier(15), 2)
        self.assertEqual(GW.boon_tier(50), 3)
        self.assertEqual(GW.boon_tier(4), 0)

    def test_boon_lost_on_renounce_returns_after_seven_days(self):
        now = time.time()
        self.p.db.celestial_boons = {"solarius": 1}
        self.assertEqual(GW.active_boon_tier(self.p, now), 1)
        GW.renounce(self.p, now=now)
        GW.worship(self.p, "solarius", now=now + 60)
        self.assertEqual(GW.active_boon_tier(self.p, now + 120), 0)
        self.assertEqual(GW.active_boon_tier(self.p, now + 60 + 7 * DAY + 1), 1)

    def test_achievements_show_pending_and_skeptic(self):
        now = time.time()
        self._set({"1": self._proven_record(1, 101, [], now, level=3)})
        text = GW.achievements_lines(self.p, now)
        self.assertIn("Pending converts: 1", text)
        self.assertIn("sock puppets", text)
        self.assertNotIn("10.", text.replace("level 10", ""))

    def test_bot_names(self):
        self.t.key = "playbot_ann"
        self.assertTrue(GW.is_bot(self.t))
        self.t.key = "mapbot_1"
        self.assertTrue(GW.is_bot(self.t))
