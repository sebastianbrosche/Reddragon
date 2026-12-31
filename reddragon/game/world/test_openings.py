"""Tests for the shared learnable Openings skill."""

import random
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.openings import CmdOpenings
from world import ashen_fist, combat, combat_control, guilds, guild_menu, openings, openings_prose, spells


class Fixed:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value

    def choice(self, seq):
        return seq[0]


class TestOpenings(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.p = self.char1
        self.p.key = "builder"
        self.p.location = self.room1
        self.p.db.hp = self.p.db.max_hp = 500
        self.p.db.ep = self.p.db.max_ep = 500
        self.p.db.mastery = {}
        self.p.db.guild_menu_learned = {}
        self.p.db.sub_guild_levels = {}
        self._guild("Ashen Fist", 7)
        self.mob = self._mob("a bandit", "humanoid")
        self.msgs = []

    def tearDown(self):
        try:
            combat.stop_combat(self.p)
            openings.clear(self.p)
        finally:
            super().tearDown()

    def _guild(self, guild, level):
        self.p.db.char_class = guild
        self.p.db.level = 20
        self.p.db.guild_level = level
        self.p.db.main_guilds = [guild]
        self.p.db.main_guild_levels = {guild: level}

    def _mob(self, key, profile):
        m = create_object("typeclasses.monsters.Monster", key=key, location=self.room1)
        m.db.is_monster = True
        m.db.level = 7
        m.db.hp = m.db.max_hp = 500
        m.db.dmg_min, m.db.dmg_max = 2, 4
        m.db.xp_value = 100
        if profile:
            m.db.anatomy_profile = profile
        return m

    def _learn(self, guild="Ashen Fist"):
        guild_menu.mark_learned(self.p, guild, ["openings"])

    def _fight(self, planned=1):
        self.p.ndb.combat_target = self.mob
        self.p.ndb.engaged_mobs = [self.mob]
        self.p.ndb.openings_fight = {
            "planned": planned, "shown": 0, "window": None, "ready": None, "pause": 0,
        }
        self.p.ndb.openings_rolled = True

    def _has_cmdset(self):
        return any(getattr(c, "key", None) == openings.CMDSET_KEY for c in self.p.cmdset.cmdset_stack)

    def _letter(self):
        return self.p.ndb.openings_fight["window"]["letter"]

    def _prime(self):
        openings.show(self.p, self.mob)
        self.assertTrue(openings.respond(self.p, self._letter()))

    def test_learning_at_first_plateau(self):
        self.assertFalse(openings.learned(self.p))
        self.assertIsNone(openings.begin(self.p, rng=Fixed(0)))
        for guild, level in openings.UNLOCK.items():
            self.assertEqual(dict(guild_menu.guild_abilities(guild))["openings"], level, guild)
        self.assertEqual(dict(guild_menu.guild_abilities("Arcane Evoker"))["openings"], 7)
        self.assertEqual(dict(guild_menu.guild_abilities("Ashen Fist"))["openings"], 7)
        spec = guilds.ALL_ABILITIES["openings"]
        self.assertTrue(spec["desc"])
        self.assertTrue(spec["pitch"])
        self.assertNotIn("\n", spec["pitch"])

        self._guild("Ashen Fist", 6)
        self.p.db.xp = 10 ** 12
        self.p.db.level = 6
        res = guild_menu.advance_guild(self.p, "Ashen Fist")
        self.assertIn("Character Level 7", res)
        self.assertFalse(openings.learned(self.p))
        self.p.db.level = 7
        guild_menu.advance_guild(self.p, "Ashen Fist")
        self.assertTrue(openings.learned(self.p))
        self.assertIsNotNone(openings.profile(self.p))

    def test_every_branch_unlocks_at_seven(self):
        for guild in openings.UNLOCK:
            with self.subTest(guild=guild):
                self.p.db.mastery = {}
                self.p.db.guild_menu_learned = {}
                table = dict(guild_menu.guild_abilities(guild))
                self.assertEqual(table["openings"], 7)
                for level in (1, 2, 3, 5, 6):
                    self._guild(guild, level)
                    self.p.db.xp = 10 ** 12
                    guild_menu.get_new(self.p, guild, "skill")
                    self.assertFalse(openings.learned(self.p), (guild, level))
                    self.assertIsNone(openings.profile(self.p))
                    tip = openings.master_teaser(self.p, guild)
                    self.assertIn("Guild Level 7", tip)
                    self.assertIn("%d more" % (7 - level), tip)
                    self.assertIn(tip.split(". ")[0], " ".join(
                        line.strip(" |") for line in guild_menu.information_text(self.p, guild).splitlines()))
                self._guild(guild, 6)
                self.p.db.xp = 10 ** 12
                guild_menu.advance_guild(self.p, guild)
                self.assertTrue(openings.learned(self.p), guild)
                self.assertIsNotNone(openings.profile(self.p), guild)
                self.assertEqual(openings.master_teaser(self.p, guild), "")

    def test_abjurer_path_unlocks_at_seven(self):
        from world import dawnweaver
        self._guild("Dawnweaver", 20)
        self.p.db.xp = 10 ** 15
        self.p.db.sub_guild_levels = {"irrifletta": 2}
        for expected in range(3, 7):
            dawnweaver.advance_branch(self.p, "irrifletta")
            self.assertEqual(int(self.p.db.sub_guild_levels["irrifletta"]), expected)
            self.assertFalse(openings.learned(self.p))
        dawnweaver.advance_branch(self.p, "irrifletta")
        self.assertTrue(openings.learned(self.p))
        self.assertEqual(openings.profile(self.p)["strength"], "small")

    def test_existing_character_can_claim(self):
        self._guild("Arcane Evoker", 12)
        self.assertIsNone(openings.profile(self.p))
        guild_menu.get_new(self.p, "Arcane Evoker", "skill")
        self.assertEqual(openings.profile(self.p)["strength"], "full")

    def test_guild_strengths(self):
        expected = {
            "Ashen Fist": "full", "Arcane Evoker": "full", "Stormbinder": "medium",
            "Coven of Mind": "small", "Inquisitor of Dusk": "small", "Nightblade": "small",
            "Aegisweaver": "small", "Cosmologist": "small", "Dawnweaver": None,
            "Ironbound": None,
        }
        for guild, strength in expected.items():
            self._guild(guild, 10)
            self._learn(guild)
            prof = openings.profile(self.p)
            self.assertEqual(prof["strength"] if prof else None, strength, guild)
        self._guild("Dawnweaver", 20)
        self.assertNotIn("openings", dict(guild_menu.guild_abilities("Dawnweaver")))
        self.p.db.sub_guild_levels = {"irrifletta": 7}
        self.assertEqual(openings.profile(self.p)["strength"], "small")

    def test_frequency_and_second_opening(self):
        self._learn()
        rng = random.Random(4)
        counts = [openings.begin(self.p, rng=rng)["planned"] for _ in range(400)]
        self.assertTrue(150 < sum(1 for c in counts if c) < 250)
        self.assertLessEqual(max(counts), 1)
        self._guild("Ashen Fist", 20)
        counts = [openings.begin(self.p, rng=rng)["planned"] for _ in range(400)]
        self.assertIn(2, counts)
        self.assertLessEqual(max(counts), 2)

    def test_countdown_expires_without_penalty(self):
        self._learn()
        self._fight()
        with mock.patch.object(self.p, "msg") as msg:
            for _ in range(5):
                openings.after_round(self.p, rng=Fixed(0))
        lines = [c.args[0] for c in msg.call_args_list]
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].endswith("\n###"))
        self.assertEqual(lines[1:], ["##", "#"])
        self.assertFalse(self._has_cmdset())
        self.assertIsNone(self.p.ndb.openings_fight["ready"])
        self.assertEqual(self.p.db.hp, 500)
        self.assertEqual(self.mob.db.hp, 500)

    def test_temporary_letter_command(self):
        self._learn()
        self._fight()
        openings.show(self.p, self.mob, rng=Fixed(0))
        sets = [c for c in self.p.cmdset.cmdset_stack if getattr(c, "key", None) == openings.CMDSET_KEY]
        self.assertEqual(len(sets), 1)
        self.assertFalse(getattr(sets[0], "persistent", False))
        letter = self._letter()
        self.assertEqual([c.key for c in sets[0]], [letter.lower()])
        self.assertNotIn(letter.lower(), "nsewudli")
        with mock.patch.object(self.p, "msg"):
            self.p.execute_cmd(letter.lower())
        self.assertFalse(self._has_cmdset())
        self.assertIsNotNone(openings.quick(self.p, self.mob))

    def test_letter_with_arguments_keeps_normal_command(self):
        self._learn()
        self._fight()
        from commands.openings import OpeningCmdSet
        openings.show(self.p, self.mob)
        openings.remove_cmdset(self.p)
        self.p.ndb.openings_fight["window"]["letter"] = "K"
        self.p.cmdset.add(OpeningCmdSet(cmdsetobj=self.p, letter="K"), persistent=False)
        from commands.combat import CmdKill
        with mock.patch.object(CmdKill, "func") as kill:
            with mock.patch.object(self.p, "msg"):
                self.p.execute_cmd("k bandit")
        self.assertTrue(kill.called)
        self.assertIsNotNone(self.p.ndb.openings_fight["window"])

    def test_melee_crit_once(self):
        self._learn()
        self._fight()
        self._prime()
        with mock.patch.object(combat, "player_swing_count", return_value=2):
            with mock.patch.object(combat_control, "check_stun_on_hit", wraps=combat_control.check_stun_on_hit) as stun:
                lines, hits = combat._player_attacks(self.p, self.mob, combat.settings(self.p))
        self.assertGreaterEqual(hits, 1)
        self.assertEqual(sum("You strike through the opening." in l for l in lines), 1)
        self.assertTrue(stun.call_args_list[0].kwargs.get("is_crit"))
        self.assertIsNone(openings.quick(self.p, self.mob))

    def test_skills_and_spells(self):
        self._learn()
        self._fight()
        self._prime()
        with mock.patch.object(combat_control, "check_stun_on_hit", return_value={}) as stun:
            _, line, crit = ashen_fist._hit(self.p, self.mob, 1.0)
        self.assertTrue(crit)
        self.assertIn("opening", line)
        self.assertTrue(stun.call_args.kwargs["is_crit"])

        self._guild("Arcane Evoker", 7)
        self._prime()
        self.mob.db.hp = 500
        with mock.patch.object(combat_control, "check_stun_on_hit", return_value={}):
            with mock.patch.object(self.p, "msg"):
                spells._hit(self.p, self.mob, 20, "magic dart")
        boosted = 500 - int(self.mob.db.hp)
        self.mob.db.hp = 500
        with mock.patch.object(self.p, "msg"):
            spells._hit(self.p, self.mob, 20, "magic dart")
        normal = 500 - int(self.mob.db.hp)
        self.assertGreater(boosted, normal)
        self.assertIsNone(openings.quick(self.p, self.mob))

    def test_size_and_strength_scaling(self):
        self._learn()
        tiny = self._mob("a rat", "quadruped")
        boss = self._mob("a great dragon", "quadruped")
        boss.db.xp_value = boss.db.xp_reward = 600000
        boss.db.hp = boss.db.max_hp = 100000
        self.assertEqual(openings.size_scale(self.p, tiny), 0)
        self.assertGreater(openings.size_scale(self.p, boss), 0)
        vals = []
        for strength in ("full", "medium", "small"):
            ready = {"strength": strength}
            small = openings.melee_damage(self.p, tiny, 10, 20, ready)
            big = openings.melee_damage(self.p, boss, 10, 20, ready)
            self.assertGreater(big, small)
            vals.append(small)
        self.assertGreater(vals[0], vals[1])
        self.assertGreater(vals[1], vals[2])

    def test_boss_stun_limits_remain(self):
        self._learn()
        self.mob.db.xp_value = self.mob.db.xp_reward = 100000
        self.mob.ndb.stun_immune_rounds = 3
        line = openings.stun(self.p, self.mob, {"strength": "full"}, rng=Fixed(0))
        self.assertEqual(line, "")
        self.assertFalse(self.mob.ndb.stunned)

    def test_prompt_variety_and_anatomy(self):
        self.assertEqual(openings.body_type(self.mob), "humanoid")
        self.assertEqual(openings.body_type(self._mob("a wolf", "quadruped")), "beast")
        self.assertEqual(openings.body_type(self._mob("a crow", "avian")), "winged")
        self.assertEqual(openings.body_type(self._mob("a green slime", "amorphous")), "generic")
        self.assertEqual(openings.body_type(self._mob("a fire elemental", None)), "generic")
        for body, pool in openings_prose.PROMPTS.items():
            self.assertGreaterEqual(len(set(pool)), 20, body)

        self._learn()
        self._fight()
        rng = random.Random(2)
        longmob = self._mob("a tremendously enormous armored sentinel", "humanoid")
        seen = []
        letters = set()
        for _ in range(60):
            line, letter = openings.make_prompt(self.p, longmob, openings.profile(self.p), rng=rng)
            self.assertLessEqual(len(line), 38, line)
            self.assertNotIn(letter.lower(), "nsewudli")
            if seen:
                self.assertNotEqual(seen[-1][1], letter)
            seen.append((line, letter))
            letters.add(letter)
        self.assertGreater(len(letters), 2)

        self._guild("Arcane Evoker", 7)
        self.mob.db.vulnerabilities = ["fire"]
        mage = dict(openings.profile(self.p))
        lines = [openings.make_prompt(self.p, self.mob, mage, rng=rng)[0] for _ in range(30)]
        self.assertTrue(any("fire" in l for l in lines), lines)
        self._guild("Aegisweaver", 7)
        line, _ = openings.make_prompt(self.p, self.mob, openings.profile(self.p), rng=rng)
        self.assertTrue(any(line == t + " " + line[-2:] for t in openings_prose.PROMPTS["abjurer"]), line)

    def test_toggle_and_stop_cleanup(self):
        self._learn()
        self._fight()
        openings.show(self.p, self.mob)
        cmd = CmdOpenings()
        cmd.caller = self.p
        cmd.args = " off"
        with mock.patch.object(self.p, "msg"):
            cmd.func()
        self.assertFalse(openings.enabled(self.p))
        self.assertFalse(self._has_cmdset())
        self.assertIsNone(openings.begin(self.p, rng=Fixed(0)))
        openings.toggle(self.p, "on")
        self.assertTrue(openings.enabled(self.p))
        self._fight()
        openings.show(self.p, self.mob)
        combat.stop_combat(self.p)
        self.assertFalse(self._has_cmdset())
        self.assertIsNone(self.p.ndb.openings_fight)

    def test_start_combat_rolls_once(self):
        self._learn()
        with mock.patch.object(self.p, "msg"):
            combat.start_combat(self.p, self.mob, announce=False)
            state = self.p.ndb.openings_fight
            self.assertIsNotNone(state)
            other = self._mob("a wolf", "quadruped")
            combat.start_combat(self.p, other, announce=False)
            self.assertIs(self.p.ndb.openings_fight, state)
            combat.combat_round(self.p)
