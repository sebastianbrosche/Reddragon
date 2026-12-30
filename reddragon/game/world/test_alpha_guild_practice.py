"""Tests for use-based gains of first (alpha) guild skills and spells."""

from unittest import mock

from commands import prestige as cmd_prestige
from world import combat, spells, prestige, guild_menu
from world import test_multitarget_combat_wave as base


def _finish_test_chant(char, rounds=None):
    """Advance a pending chant for tests concerned with the spell's result."""
    from world import spell_chant

    st = spell_chant.pending(char)
    if st is None:
        return
    count = st["remaining"] if rounds is None else rounds
    for _ in range(count):
        if st.get("done"):
            break
        spell_chant._stop_timer(st)
        st["mode"] = None
        spell_chant._advance(st)


class TestAlphaGuildPractice(base._Base):
    def setUp(self):
        super().setUp()
        prestige.ensure(self.char)
        combat.ensure_player_stats(self.char)
        spells.ensure_sp(self.char)
        self.char.db.mastery = {}
        self.char.db.practice_uses = {}
        self.char.db.main_guilds = []

    def guild(self, name, level=10):
        self.char.db.char_class = name
        self.char.db.guild_level = level
        self.char.db.main_guilds = [name] if name != "Adventurer" else []

    def sp(self, amount=100):
        self.char.db.max_sp = 100
        self.char.db.sp = amount

    def hp(self, amount=10):
        self.char.db.max_hp = 100
        self.char.db.hp = amount

    def uses(self, key):
        return int((self.char.db.practice_uses or {}).get(key, 0) or 0)

    def use(self, args):
        cmd = cmd_prestige.CmdUse()
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = "use"
        cmd.func()
        _finish_test_chant(self.char)

    def test_every_alpha_ability_uses_same_schedule(self):
        for guild in prestige.CLASS_ORDER:
            if guild not in prestige.G.GUILDS or prestige.G.is_freestanding(guild):
                continue
            self.guild(guild)
            for key in prestige.CLASSES[guild]["skills"]:
                self.guild(guild)
                if key == "quick chant":
                    self.char.db.level = 12
                    self.guild(guild, level=12)
                self.char.db.mastery = {key: 2}
                self.char.db.practice_uses = {key: 29}
                self.assertTrue(prestige.practice(self.char, key), (guild, key))
                self.assertEqual(prestige.mastery(self.char, key), 3)
                self.char.db.mastery = {key: 50}
                self.assertFalse(prestige.practice(self.char, key), (guild, key))
                self.assertEqual(prestige.mastery(self.char, key), 50)

    def test_casting_spell_counts_and_announces_plainly(self):
        self.guild("Adventurer")
        for i in range(10):
            self.sp()
            self.hp()
            spells.cast(self.char, "minor heal")
            _finish_test_chant(self.char)
        self.assertEqual(prestige.mastery(self.char, "minor heal"), 1)
        self.assertIn("Through practice, your minor heal mastery rises to 1%.", self.msgs)
        self.char.db.mastery = {"minor heal": 1}
        for i in range(19):
            self.sp()
            self.hp()
            self.use(" minor heal")
        self.assertEqual(prestige.mastery(self.char, "minor heal"), 1)
        self.sp()
        self.hp()
        self.use(" minor heal")
        self.assertEqual(prestige.mastery(self.char, "minor heal"), 2)

    def test_failed_casts_do_not_count(self):
        self.guild("Arcane Evoker")
        self.hp(100)
        self.guild("Adventurer")
        self.sp()
        spells.cast(self.char, "minor heal")   # full health
        _finish_test_chant(self.char)
        self.sp(0)
        self.hp()
        spells.cast(self.char, "minor heal")   # no spell points
        _finish_test_chant(self.char)
        self.sp()
        spells.cast(self.char, "spark")        # no target
        _finish_test_chant(self.char)
        self.assertEqual(self.uses("minor heal"), 0)
        self.assertEqual(self.uses("spark"), 0)

    def test_attack_spells_and_spellcraft(self):
        self.guild("Arcane Evoker")
        mob = self.mob("frog")
        self.sp()
        spells.cast(self.char, "spark frog")
        _finish_test_chant(self.char)
        self.sp()
        spells.cast(self.char, "fire wave")
        _finish_test_chant(self.char)
        self.sp()
        spells.cast(self.char, "arcane light")
        _finish_test_chant(self.char)
        self.assertEqual(self.uses("spark"), 1, self.text())
        self.assertEqual(self.uses("fire wave"), 1, self.text())
        self.assertEqual(self.uses("arcane light"), 1, self.text())
        self.assertEqual(self.uses("spellcraft"), 3)
        self.assertLess(int(mob.db.hp), 500)

    def test_ward_buff_and_cloud_spells(self):
        self.guild("Paladin")
        self.sp()
        spells.cast(self.char, "sanctify")
        _finish_test_chant(self.char)
        self.assertEqual(self.uses("sanctify"), 1, self.text())
        self.guild("Gilded Troupe")
        self.sp()
        spells.cast(self.char, "warsong")
        _finish_test_chant(self.char)
        self.assertEqual(self.uses("warsong"), 1, self.text())
        self.guild("Grovekeeper")
        self.sp()
        spells.cast(self.char, "thunderhead")
        _finish_test_chant(self.char)
        self.assertEqual(self.uses("thunderhead"), 1, self.text())
        self.assertEqual(self.uses("wild harmony"), 0)

    def test_active_skills_count(self):
        self.guild("Ashen Fist")
        mob = self.mob("tiger")
        self.mob("frog")
        for _ in range(10):
            self.hp()
            self.use(" focus breath")
        self.assertEqual(prestige.mastery(self.char, "focus breath"), 1, self.text())
        self.use(" tiger claw tiger")
        self.assertEqual(self.uses("tiger claw"), 1, self.text())
        self.use(" tiger claw nonexistent")
        self.assertEqual(self.uses("tiger claw"), 1)
        self.guild("Ironbound")
        self.use(" shield wall")
        self.assertEqual(self.uses("shield wall"), 1, self.text())

    def test_secondary_guild_is_trainer_only(self):
        self.guild("Nightblade")
        self.char.db.freestanding_guild = "Order of the Trap Assassin"
        self.char.db.freestanding_levels = {"Order of the Trap Assassin": 10}
        self.assertTrue(prestige.knows(self.char, "cloak of shadows"))
        for _ in range(20):
            self.hp()
            self.use(" cloak of shadows")
            prestige.practice(self.char, "survey")
            prestige.practice(self.char, "hemorrhage", chance=1.0)
        self.assertEqual(prestige.mastery(self.char, "cloak of shadows"), 0)
        self.assertEqual(self.uses("cloak of shadows"), 0)
        # Shared dodge belongs to the first guild too.
        for _ in range(10):
            prestige.practice(self.char, "dodge")
        self.assertEqual(prestige.mastery(self.char, "dodge"), 1)

        self.char.db.xp = 10 ** 6
        cmd = cmd_prestige.CmdTrain()
        cmd.caller = self.char
        cmd.args = " cloak of shadows"
        cmd.cmdstring = "train"
        cmd.func()
        self.assertEqual(prestige.mastery(self.char, "cloak of shadows"), 5, self.text())

    def test_second_main_tree_is_trainer_only(self):
        self.guild("Nightblade")
        self.char.db.main_guilds = ["Nightblade", "Paladin"]
        self.char.db.main_guild_levels = {"Nightblade": 10, "Paladin": 10}
        self.char.db.char_class = "Paladin"
        self.assertEqual(prestige.alpha_guild(self.char), "Nightblade")
        for _ in range(10):
            prestige.practice(self.char, "sanctify")
            prestige.practice(self.char, "venom coat")
        self.assertEqual(prestige.mastery(self.char, "sanctify"), 0)
        self.assertEqual(prestige.mastery(self.char, "venom coat"), 1)

    def test_cap_and_training_above_cap(self):
        self.guild("Arcane Evoker")
        self.char.db.mastery = {"spark": 49}
        self.char.db.practice_uses = {"spark": 499}
        self.mob("frog")
        self.sp()
        spells.cast(self.char, "spark frog")
        _finish_test_chant(self.char)
        self.assertEqual(prestige.mastery(self.char, "spark"), 50, self.text())
        self.sp()
        spells.cast(self.char, "spark frog")
        _finish_test_chant(self.char)
        self.assertEqual(prestige.mastery(self.char, "spark"), 50)
        self.char.db.xp = 10 ** 7
        cmd = cmd_prestige.CmdTrain()
        cmd.caller = self.char
        cmd.args = " spark"
        cmd.cmdstring = "train"
        cmd.func()
        self.assertEqual(prestige.mastery(self.char, "spark"), 55, self.text())

    def test_adventurer_needs_guild_above_cap(self):
        self.guild("Adventurer")
        self.char.db.mastery = {"minor heal": 50}
        self.char.db.xp = 10 ** 7
        cmd = cmd_prestige.CmdTrain()
        cmd.caller = self.char
        cmd.args = " minor heal"
        cmd.cmdstring = "train"
        cmd.func()
        self.assertEqual(prestige.mastery(self.char, "minor heal"), 50)
        self.assertIn("needs a guild trainer", self.text())

    def test_combat_passives_count(self):
        self.guild("Ashen Fist", 10)
        a = self.mob("frog")
        b = self.mob("goose")
        self.char.db.stats = dict(self.char.db.stats or {}, DEX=20)
        self.char.db.mastery = {"whirlwind": 20}
        combat.start_combat(self.char, a)
        combat.engage_foes(self.char, [b], announce=False)
        with mock.patch("world.combat.random.random", return_value=0.5):
            combat._combat_round(self.char)
        self.assertGreaterEqual(self.uses("unarmed strike"), 1, self.text())
        self.assertEqual(self.uses("whirlwind"), 1, self.text())
        self.assertEqual(self.uses("inner calm"), 1, self.text())

        self.guild("Nightblade")
        with mock.patch("world.combat.random.random", return_value=0.20):
            combat._monster_attacks(self.char, a, combat.settings(self.char))
        self.assertGreaterEqual(self.uses("dodge"), 1, self.text())
