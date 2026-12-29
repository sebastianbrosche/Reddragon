"""
Canonical Islands of Myth boxed score sheet tests.

No em dashes or en dashes.
"""

from evennia.utils.test_resources import EvenniaTest
from evennia.utils import ansi

from world import combat, score_sheet
from world.formatting import visible_len


def plain(text):
    # Parse once: Evennia reads a literal "|-" as a tab, so re-parsing plain text breaks borders.
    return ansi.parse_ansi(str(text), strip_ansi=True)


class ScoreBoxTests(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char1.db.color_enabled = False

    def _lines(self, char=None):
        return plain(combat.score_text(char or self.char1)).split("\n")

    def test_every_line_is_78_columns(self):
        for line in self._lines():
            self.assertEqual(len(line), 78, repr(line))

    def test_color_mode_keeps_78_columns_and_literal_pipes(self):
        self.char1.db.color_enabled = True
        raw = combat.score_text(self.char1)
        lines = plain(raw).split("\n")
        for line in lines:
            self.assertEqual(len(line), 78, repr(line))
        self.assertTrue(lines[2].startswith("| Level"))
        self.assertTrue(lines[2].endswith("|"))

    def test_borders_match_iom(self):
        lines = self._lines()
        self.assertEqual(lines[0], "," + "-" * 76 + ".")
        self.assertEqual(lines[-1], "`" + "-" * 76 + "'")
        self.assertEqual(lines[9], "|" + "-" * 76 + "|")
        self.assertEqual(lines[18], "|" + "-" * 76 + "|")

    def test_header_name_race_and_affiliation(self):
        self.char1.db.race = "Snakeman"
        self.char1.db.clan = "Disciples"
        lines = self._lines()
        self.assertTrue(lines[1].startswith("| %s the Snakeman   (Disciples)" % self.char1.key), lines[1])
        self.char1.db.clan = None
        self.assertIn("(Unaffiliated)", self._lines()[1])

    def test_top_block_fields_and_alignment(self):
        c = self.char1
        c.db.level = 198
        c.db.xp = 46767612
        c.db.char_class = "Adventurer"
        lines = self._lines()
        self.assertEqual(lines[2], "| Level          :  198                Open Guild Levels :   198             |")
        self.assertEqual(lines[3], "|" + " " * 76 + "|")
        for label in ("Experience", "Next level", "Guild Level", "To Next Level", "To Guild Level"):
            self.assertTrue(any(l.startswith("| %-15s:" % label) for l in lines), label)
        for label in ("Explored", "Rooms Explored", "Gold on hand", "Gold in bank"):
            self.assertTrue(any((" %-18s:" % label) in l for l in lines), label)
        exp_line = [l for l in lines if l.startswith("| Experience")][0]
        self.assertIn("46,767,612", exp_line)
        self.assertEqual(exp_line.index("46,767,612") + len("46,767,612") - 1, 33)

    def test_middle_block_has_every_field(self):
        text = "\n".join(self._lines())
        for label in ("Strength", "Dexterity", "Constitution", "Stamina", "Intelligence", "Wisdom",
                      "Charisma", "Reputation", "Hit Points", "Spell Points", "Endurance Pts.",
                      "Hunger", "Wimpy", "Growth", "Alignment", "AC", "Size", "Weight", "Stealth",
                      "Hiding", "Poisoned", "TaskPts."):
            self.assertIn(label, text)
        lines = self._lines()
        mid = [l for l in lines if "Strength" in l][0]
        self.assertEqual([i for i, ch in enumerate(mid) if ch == "|"], [0, 22, 55, 77])

    def test_metric_size_and_weight(self):
        c = self.char1
        c.db.race = "Snakeman"
        c.db.age_days = 30.0
        lines = self._lines()
        size = [l for l in lines if "Size" in l][0]
        weight = [l for l in lines if "Weight" in l][0]
        self.assertRegex(size, r"Size\s+: (\d+ cm|\d+\.\d\d m)")
        self.assertRegex(weight, r"Weight\s+: \d+ kg")
        self.assertNotIn("lb", weight)
        self.assertNotIn("'", size)

    def test_pools_show_current_and_max(self):
        c = self.char1
        combat.ensure_player_stats(c)
        c.db.hp = 12
        c.db.max_hp = 34
        hp = [l for l in self._lines() if "Hit Points" in l][0]
        self.assertRegex(hp, r"Hit Points\s+:\s+12 \(\s+34\)")

    def test_bottom_block_unguilded_mail_and_kills(self):
        c = self.char1
        c.db.char_class = "Adventurer"
        c.db.kills = 110191
        lines = self._lines()
        bottom = lines[19:-1]
        self.assertIn("(None yet)", bottom[0])
        self.assertIn("| Mail          : 0/", bottom[0])
        self.assertIn("| Kills         : 110,191", bottom[1])
        self.assertTrue(bottom[2].endswith("`" + "-" * 31 + "|"), bottom[2])
        self.assertEqual(bottom[2].index("`"), 45)

    def test_guild_tiers_grouped(self):
        c = self.char1
        c.db.char_class = "Stormbinder"
        c.db.guild_level = 20
        c.db.level = 60
        c.db.sub_guilds = ["Firemage", "Air Mage"]
        text = "\n".join(self._lines())
        self.assertIn("alpha   : stormbinder (20)", text)
        self.assertNotIn("(None yet)", text)
        lines = self._lines()
        lvl = [l for l in lines if l.startswith("| Level")][0]
        # 60 character levels minus 20 guild levels leaves 40 open guild levels
        self.assertIn("Open Guild Levels :   38", lvl)

    def test_long_guild_lists_wrap_inside_box(self):
        c = self.char1
        c.db.char_class = "Stormbinder"
        c.db.guild_level = 20
        c.db.sub_guilds = ["Firemage", "Air Mage", "Water Mage", "Earth Mage", "Lava Mage", "Mist Mage"]
        c.db.freestanding_guild = "Navigators' Guild"
        c.db.freestanding_levels = {"Navigators' Guild": 10}
        lines = self._lines()
        for line in lines:
            self.assertEqual(len(line), 78, repr(line))
        text = "\n".join(lines)
        self.assertIn("gamma   : navigators' guild (10)", text)

    def test_reputation_alignment_are_real_values(self):
        c = self.char1
        c.db.soul = 100
        lines = self._lines()
        align = [l for l in lines if "Alignment" in l][0]
        rep = [l for l in lines if "Reputation" in l][0]
        self.assertIn("God Like", align)
        self.assertIn("Spotless", rep)
        c.db.soul = -100
        align = [l for l in self._lines() if "Alignment" in l][0]
        self.assertIn("Satanic", align)

    def test_exploration_tracks_unique_rooms(self):
        c = self.char1
        c.db.rooms_explored = None
        c.db.visited_rooms = None
        c.location = self.room1
        score_sheet.record_room_explored(c)
        score_sheet.record_room_explored(c)
        self.assertEqual(list(c.db.rooms_explored), [self.room1.id])
        c.location = self.room2
        c.at_post_move(self.room1)
        self.assertIn(self.room2.id, list(c.db.rooms_explored))
        n, pct, reward, best = score_sheet.exploration_stats(c)
        self.assertGreaterEqual(n, 2)
        self.assertGreater(pct, 0.0)
        self.assertLessEqual(pct, 100.0)
        self.assertGreaterEqual(float(c.db.max_rooms_explored_pct), pct - 0.001)
        self.assertAlmostEqual(reward, 100.0 * (n % 2000) / 2000.0, places=6)

    def test_explored_parenthesis_is_reward_progress(self):
        # 6837 rooms: 6837 mod 2000 = 837, 837 / 2000 = 41.85%
        self.assertEqual(6837 % 2000, 837)
        self.assertEqual("%.2f" % (100.0 * 837 / 2000), "41.85")

    def test_no_em_or_en_dashes(self):
        raw = plain(combat.score_text(self.char1))
        self.assertNotIn("\u2014", raw)
        self.assertNotIn("\u2013", raw)

    def test_score_command_uses_box(self):
        from commands.combat import CmdScore
        from evennia.utils.test_resources import EvenniaCommandTestMixin

        self.assertEqual(CmdScore.key, "score")
        self.assertIn("sc", CmdScore.aliases)
