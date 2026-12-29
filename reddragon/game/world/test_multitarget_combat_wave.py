"""
Tests for the multi-target combat and attack gains wave (29 Dec 2026).
"""

from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest, EvenniaTest

from commands import combat as cmd_combat
from commands import prestige as cmd_prestige
from commands import speedwalk as cmd_speedwalk
from world import combat, corpse_ecosystem, guild_menu, prestige, races


class _Base(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.location = self.room1
        self.char.db.level = 5
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)

    def tearDown(self):
        combat.stop_combat(self.char)
        super().tearDown()

    def mob(self, name, hp=500, level=1):
        m = create_object("typeclasses.monsters.Monster", key="a " + name, location=self.room1)
        m.db.is_monster = True
        m.db.short_name = name
        m.db.level = level
        m.db.hp = hp
        m.db.max_hp = hp
        m.db.dmg_min = 1
        m.db.dmg_max = 2
        m.db.xp_reward = 5
        return m

    def text(self):
        return "\n".join(str(m) for m in self.msgs if m is not None)


class TestEngagement(_Base):
    def test_second_attack_keeps_first(self):
        frog = self.mob("frog")
        goose = self.mob("goose")
        combat.start_combat(self.char, frog)
        combat.start_combat(self.char, goose)
        self.assertEqual(self.char.ndb.combat_target, frog)
        self.assertEqual(combat.engaged_foes(self.char), [frog, goose])

    def test_all_engaged_attack_each_round(self):
        frog = self.mob("frog")
        goose = self.mob("goose")
        mole = self.mob("mole")
        combat.start_combat(self.char, frog)
        combat.engage_foes(self.char, [goose, mole], announce=False)
        seen = []
        with mock.patch.object(combat, "_monster_attacks", side_effect=lambda c, m, s, **kw: (seen.append(m) or ([], 0))):
            combat._combat_round(self.char)
        self.assertEqual(sorted(id(m) for m in seen), sorted(id(m) for m in (frog, goose, mole)))

    def test_default_strikes_only_primary(self):
        frog = self.mob("frog")
        goose = self.mob("goose")
        combat.start_combat(self.char, frog)
        combat.engage_foes(self.char, [goose], announce=False)
        hit = []
        with mock.patch.object(combat, "_player_attacks", side_effect=lambda c, t, s, **kw: (hit.append(t) or ([], 1))):
            with mock.patch.object(combat, "_monster_attacks", return_value=([], 0)):
                combat._combat_round(self.char)
        self.assertEqual(hit, [frog])

    def test_primary_death_switches_to_next(self):
        frog = self.mob("frog")
        goose = self.mob("goose")
        combat.start_combat(self.char, frog)
        combat.engage_foes(self.char, [goose], announce=False)
        frog.db.hp = 0
        self.msgs.clear()
        combat.monster_died(self.char, frog)
        self.assertEqual(self.char.ndb.combat_target, goose)
        self.assertIn("You turn on the goose.", self.text())
        self.assertIn(self.char.id, combat._loops)

    def test_english_list(self):
        self.assertEqual(combat.english_list(["the frog", "the goose"]), "the frog and the goose")
        self.assertEqual(combat.english_list(["a", "b", "c"]), "a, b and c")


class TestKillAll(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        self.char1.location = self.room1
        self.msgs = []
        self.char1.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)

    def tearDown(self):
        combat.stop_combat(self.char1)
        super().tearDown()

    def _mob(self, name):
        m = create_object("typeclasses.monsters.Monster", key="a " + name, location=self.room1)
        m.db.is_monster = True
        m.db.short_name = name
        m.db.level = 1
        m.db.hp = 500
        m.db.max_hp = 500
        return m

    def test_kill_all_and_ka_all(self):
        frog = self._mob("frog")
        goose = self._mob("goose")
        cmd = cmd_combat.CmdKill()
        cmd.caller = self.char1
        cmd.args = " all"
        cmd.cmdstring = "ka"
        cmd.func()
        out = "\n".join(str(m) for m in self.msgs)
        self.assertIn("You attack the frog and the goose.", out)
        self.assertEqual(len(combat.engaged_foes(self.char1)), 2)
        self.assertIn(frog, combat.engaged_foes(self.char1))
        self.assertIn(goose, combat.engaged_foes(self.char1))

    def test_kill_named_second_adds(self):
        frog = self._mob("frog")
        goose = self._mob("goose")
        for arg in (" frog", " goose"):
            cmd = cmd_combat.CmdKill()
            cmd.caller = self.char1
            cmd.args = arg
            cmd.cmdstring = "kill"
            cmd.func()
        self.assertEqual(self.char1.ndb.combat_target, frog)
        self.assertIn(goose, combat.engaged_foes(self.char1))


class TestMultiStrike(_Base):
    def _guild(self, guild, gl, skill, pct, dex):
        prestige.ensure(self.char)
        self.char.db.char_class = guild
        self.char.db.guild_level = gl
        m = dict(self.char.db.mastery or {})
        m[skill] = pct
        self.char.db.mastery = m
        st = dict(self.char.db.stats or {})
        st["DEX"] = dex
        self.char.db.stats = st

    def test_guild_levels_pinned(self):
        self.assertEqual(dict(guild_menu.guild_abilities("Nightblade"))["flurry"], 6)
        self.assertEqual(dict(guild_menu.guild_abilities("Ashen Fist"))["whirlwind"], 6)
        nb = dict(guild_menu.guild_abilities("Nightblade"))
        self.assertEqual((nb["dodge"], nb["backstab"], nb["shadowstep"], nb["throat strike"]), (2, 4, 5, 10))
        self.assertNotIn("flurry", dict(guild_menu.guild_abilities("Ironbound")))

    def test_counts(self):
        self._guild("Nightblade", 6, "flurry", 100, 20)
        self.assertEqual(combat.multi_strike_count(self.char), 5)
        self._guild("Nightblade", 6, "flurry", 45, 20)
        self.assertEqual(combat.multi_strike_count(self.char), 2)
        self._guild("Ashen Fist", 6, "whirlwind", 100, 9)
        self.assertEqual(combat.multi_strike_count(self.char), 1)
        self._guild("Ashen Fist", 6, "whirlwind", 100, 5)
        self.assertEqual(combat.multi_strike_count(self.char), 0)

    def test_warrior_never_multistrikes(self):
        self._guild("Ironbound", 10, "flurry", 100, 20)
        self.assertEqual(combat.multi_strike_count(self.char), 0)

    def test_locked_before_guild_level(self):
        self._guild("Nightblade", 3, "flurry", 100, 20)
        self.assertEqual(combat.multi_strike_count(self.char), 0)

    def test_extra_strikes_hit_other_foes_and_cost_ep(self):
        self._guild("Nightblade", 6, "flurry", 40, 20)
        frog = self.mob("frog")
        goose = self.mob("goose")
        mole = self.mob("mole")
        rat = self.mob("rat")
        combat.start_combat(self.char, frog)
        combat.engage_foes(self.char, [goose, mole, rat], announce=False)
        combat.ensure_ep(self.char)
        self.char.db.ep = 50
        hit = []
        with mock.patch.object(combat, "_player_attacks", side_effect=lambda c, t, s, **kw: (hit.append(t) or ([], 1))):
            with mock.patch.object(combat, "_monster_attacks", return_value=([], 0)):
                combat._combat_round(self.char)
        self.assertEqual(hit, [frog, goose, mole])
        # 2 extra strikes x 2 EP, plus 3 extra foes x 1 EP
        self.assertEqual(int(self.char.db.ep), 50 - 4 - 3)


class TestAttackGains(_Base):
    def test_everyone_has_attack(self):
        prestige.ensure(self.char)
        self.char.db.char_class = "Adventurer"
        self.assertTrue(prestige.knows(self.char, "attack"))
        self.assertIn("attack", prestige.available(self.char))

    def test_kill_schedule(self):
        prestige.ensure(self.char)
        self.char.db.char_class = "Adventurer"
        self.char.db.mastery = {}
        self.char.db.practice_uses = {}
        gains = []
        for i in range(1, 31):
            if prestige.practice_kill(self.char, "attack"):
                gains.append((i, prestige.mastery(self.char, "attack")))
        self.assertEqual(gains, [(10, 1), (30, 2)])

    def test_practice_caps_at_50(self):
        prestige.ensure(self.char)
        self.char.db.mastery = {"dodge": 50}
        self.char.db.char_class = "Nightblade"
        self.char.db.guild_level = 5
        for _ in range(2000):
            prestige.practice(self.char, "dodge")
        self.assertEqual(prestige.mastery(self.char, "dodge"), 50)

    def test_training_past_50_needs_guild(self):
        prestige.ensure(self.char)
        self.char.db.char_class = "Adventurer"
        self.char.db.mastery = {"attack": 50}
        self.char.db.xp = 10 ** 7
        cmd = cmd_prestige.CmdTrain()
        cmd.caller = self.char
        cmd.args = " attack"
        cmd.cmdstring = "train"
        cmd.func()
        self.assertEqual(prestige.mastery(self.char, "attack"), 50)
        self.assertIn("needs a guild trainer", self.text())


class TestStamina(_Base):
    def test_crowd_drains_ep(self):
        mobs = [self.mob(n) for n in ("frog", "goose", "mole")]
        combat.start_combat(self.char, mobs[0])
        combat.engage_foes(self.char, mobs[1:], announce=False)
        combat.ensure_ep(self.char)
        self.char.db.ep = 40
        with mock.patch.object(combat, "_monster_attacks", return_value=([], 0)):
            combat._combat_round(self.char)
        self.assertEqual(int(self.char.db.ep), 38)

    def test_exhausted_hits_weaker(self):
        combat.ensure_ep(self.char)
        self.char.db.ep = 0
        self.assertEqual(combat.apply_exhaustion(self.char, 10), 5)
        self.char.db.ep = 5
        self.assertEqual(combat.apply_exhaustion(self.char, 10), 10)

    def test_exhausted_cannot_flee_or_speedwalk(self):
        frog = self.mob("frog")
        combat.start_combat(self.char, frog)
        combat.ensure_ep(self.char)
        self.char.db.ep = 0
        cmd = cmd_combat.CmdFlee()
        cmd.caller = self.char
        cmd.args = ""
        cmd.cmdstring = "flee"
        cmd.func()
        self.assertIn("too exhausted to flee", self.text())
        self.assertEqual(self.char.ndb.combat_target, frog)
        combat.stop_combat(self.char)
        self.msgs.clear()
        self.assertEqual(cmd_speedwalk.run_speedwalk(self.char, "east", 3, True), 0)
        self.assertIn("too exhausted to run", self.text())

    def test_hint_pool_size(self):
        self.assertGreaterEqual(len(combat.EXHAUSTED_HINTS), 20)
        for line in combat.EXHAUSTED_HINTS:
            self.assertLessEqual(len(line), 64)

    def test_digging_grave_costs_ep(self):
        combat.ensure_ep(self.char)
        self.char.db.ep = 30
        corpse = create_object("typeclasses.objects.Object", key="frog corpse", location=self.room1)
        corpse.db.is_corpse = True
        corpse_ecosystem.bury_corpse(self.char, corpse)
        self.assertEqual(int(self.char.db.ep), 30 - corpse_ecosystem.DIG_GRAVE_EP)

    def test_race_stamina(self):
        self.assertEqual(races.RACES["minotaur"]["stats"]["STA"], 13)
        self.assertEqual(races.RACES["ent"]["stats"]["STA"], 12)
        w = races.race_stat_weights("Ent")
        self.assertGreater(w["STA"], races.race_stat_weights("Faerie")["STA"])
