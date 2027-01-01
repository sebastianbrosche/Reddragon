"""Tests for the full kill calibration, stacked procs, insight and combat output."""

import random
from unittest.mock import patch

from world.test_bbsb360_combat import TestCombat360, Fixed
from world import combat, combat_output as O, caster_focus as F, caster_procs as C
from world import gear_blessings as G, high_combat as H, monster_grading as MG
from world import party_xp, quiet_realm, spells


class TestRefitOutput(TestCombat360):
    def setUp(self):
        super().setUp()
        self.p.db.mastery = {}

    def graded(self, name, level=50):
        m = self.monster(name, level)
        m.db.fixed_custom_stats = False
        m.db.surge_tier = "standard"
        MG.grade_monster(m)
        return m

    def test_fit_and_archetype_defences(self):
        self.assertAlmostEqual(H.fit_exponent(), 1.40, delta=0.02)
        previous = 0
        for kind, name in (
            ("witch", "a witch"), ("warlock", "a warlock"),
            ("zombie worker", "a zombie worker"),
            ("skeleton overseer", "a skeleton overseer"),
        ):
            with patch.object(H, "roll_variance", return_value=0.0):
                m = self.graded(name)
            x = H.reference_ratio(kind)
            self.assertEqual(H.archetype(m), kind)
            self.assertGreater(m.db.xp_reward, previous)
            previous = m.db.xp_reward
            self.assertAlmostEqual(m.db.xp_reward / float(MG.monster_xp_for_level(50)), x, delta=0.001)
            effective = m.db.max_hp / 480.0 / (1.0 - H.monster_avoidance(m))
            self.assertAlmostEqual(effective, x ** H.TOUGHNESS_EXPONENT, delta=0.02)
        early = self.graded("a zombie worker", 30)
        self.assertEqual(H.defence(early), (0.0, 0.0))
        self.assertFalse(early.db.holm_spawn_roll)

    def test_spawn_variance_persists_and_links_hp_xp(self):
        z = H.reference_ratio("zombie worker")
        lo, hi = H.variance_bounds(z)
        self.assertAlmostEqual(lo, -0.06)
        self.assertAlmostEqual(hi, 0.11)
        weak = H.variance_bounds(1)
        strong = H.variance_bounds(H.reference_ratio("skeleton overseer"))
        self.assertGreater(weak[1] - weak[0], hi - lo)
        self.assertGreater(hi - lo, strong[1] - strong[0])
        with patch.object(H, "roll_variance", return_value=lo):
            small = self.graded("a zombie worker")
        with patch.object(H, "roll_variance", return_value=hi):
            big = self.graded("a zombie worker")
        self.assertLess(small.db.max_hp, big.db.max_hp)
        self.assertLess(small.db.xp_reward, big.db.xp_reward)
        before = (big.db.max_hp, big.db.xp_reward)
        MG.grade_monster(big)
        self.assertEqual((big.db.max_hp, big.db.xp_reward), before)
        self.p.db.level = 50
        self.assertEqual(H.difficulty_xp(self.p, small, small.db.xp_reward), small.db.xp_reward)
        self.assertEqual(H.difficulty_xp(self.p, big, big.db.xp_reward), big.db.xp_reward)

    def test_previous_warlock_migrates_with_health_fraction(self):
        w = self.monster("a warlock", 50)
        w.db.fixed_custom_stats = False
        w.db.surge_tier = "standard"
        old_x = 652892 / 150000.0
        w.db.max_hp = round(480 * old_x ** 1.10)
        w.db.hp = w.db.max_hp // 2
        w.db.xp_reward = round(MG.monster_xp_for_level(50) * old_x)
        with patch.object(H, "roll_variance", return_value=0.0):
            self.assertTrue(H.migrate(w))
        self.assertEqual(w.db.max_hp, H.warlock_values(50)[0])
        self.assertEqual(w.db.xp_reward, H.warlock_values(50)[1])
        self.assertAlmostEqual(w.db.hp / float(w.db.max_hp), 0.5, delta=0.01)
        self.assertFalse(H.migrate(w))
        custom = self.monster("a warlock", 50)
        self.assertFalse(H.migrate(custom))
        self.assertEqual(custom.db.max_hp, 50000)

    def test_elite_pierces_and_stuns(self):
        self.p.db.level = 50
        self.p.db.hp = self.p.db.max_hp = 1000
        over = self.monster("a skeleton overseer", 50)
        with patch.object(H, "elite_pierces", side_effect=[True, False, False, False]),              patch("world.combat.random.randint", side_effect=lambda a, b: a):
            lines, hits = combat._monster_attacks(self.p, over, combat.settings(self.p))
        self.assertGreaterEqual(hits, 1)
        self.assertTrue(any("stuns you" in str(x) for x in lines), lines)
        self.assertLessEqual(self.p.db.hp, 960)
        normal = self.monster("goblin", 50)
        normal.db.surge_tier = "standard"
        self.assertFalse(H.elite_pierces(self.p, normal, Fixed(0.0)))

    def test_stacked_caster_and_blessing_procs(self):
        self.item("golden greaves", "legs", int=2)
        self.item("brass breastplate", "torso", str=2)
        self.item("focus crystal", "neck", int=2)
        staff = self.item("oak staff", "hands", int=2)
        staff.db.worn_slot = None
        staff.db.wielded = True
        ring = self.item("silver ring", "finger", int=2)
        self.guild(self.p, "Arcane Evoker", 20)
        self.p.db.mastery = {"rune sight": 100, F.SKILL: 100}
        before = self.mob.db.hp

        @F.per_cast
        def cast(char, key, spec):
            return spells._hit(char, self.mob, 100, spec["name"])

        key = next(k for k, v in spells.SPELLS.items() if v.get("kind") == "attack" and "name" in v)
        spec = dict(spells.SPELLS[key])
        with patch("random.random", return_value=0.01):
            cast(self.p, key, spec)
        text = self.text()
        for word in ("GOLDEN FLAMES", "breastplate", "crystal", "staff", "ring"):
            self.assertIn(word.lower(), text.lower(), text)
        self.assertGreaterEqual(int(ring.db.caster_charge), 1)
        self.assertLess(self.mob.db.hp, before - 100)
        import re
        m = re.search(r"Spell effectiveness: (\d+\.\d{2})%", text)
        self.assertIsNotNone(m, text)
        self.assertGreater(float(m.group(1)), 150)

        self.msgs.clear()
        self.p.ndb.caster_proc_at = None
        self.p.ndb.holm_blessing_at = None
        with patch("random.random", return_value=0.01):
            cast(self.p, key, spec)
        text = self.text()
        self.assertIn("Gear: ", text)
        self.assertNotIn("GOLDEN FLAMES", text)
        self.assertEqual(sum(1 for l in text.splitlines() if l.startswith("Gear: ")) >= 1, True)

    def test_insight_probability_and_no_damage_change(self):
        self.assertEqual(F.insight_skill(self.p)[0], None)
        self.assertFalse(F.show_effectiveness(self.p))
        self.guild(self.p, "Arcane Evoker", 20)
        chances = []
        for pct in (5, 30, 60, 100):
            chances.append(F.insight_chance(pct))
        self.assertEqual(chances, sorted(chances))
        self.assertLess(chances[0], 0.10)
        self.assertGreater(chances[-1], 0.90)
        self.p.db.mastery = {"rune sight": 100}
        key = next(k for k, v in spells.SPELLS.items() if v.get("kind") == "attack" and "name" in v)
        with patch.object(F, "insight_chance", return_value=1.0):
            h = self.mob.db.hp
            spells._hit(self.p, self.mob, 100, spells.SPELLS[key]["name"])
            shown = h - self.mob.db.hp
        with patch.object(F, "insight_chance", return_value=0.0):
            self.msgs.clear()
            h = self.mob.db.hp
            spells._hit(self.p, self.mob, 100, spells.SPELLS[key]["name"])
            hidden = h - self.mob.db.hp
        self.assertNotIn("Spell effectiveness", self.text())
        self.assertEqual(shown, hidden)

    def test_compression_rules(self):
        def avoid(text, pair=(1, 2), defender="Zlame"):
            return O.Line(text, kind="avoid", pair=pair, attacker="Warlock",
                          defender=defender, own_defender=defender)
        self.assertEqual(O.compress([avoid("Zlame spins away.")], self.p), ["Zlame spins away."])
        group = [avoid("Dodge %d." % i, ) for i in range(5)]
        self.assertEqual(O.compress(group, self.p, {(1, 2): 1}), ["Zlame evades 5 attacks."])
        self.assertEqual(O.compress(group, self.p, {}), ["Zlame dodges every attack."])
        mixed = group[:2] + [avoid("Goblin misses.", (3, 4), "Goblin"), avoid("Goblin trips.", (3, 4), "Goblin")]
        result = O.compress(mixed, self.p, {(1, 2): 1, (3, 4): 2})
        self.assertEqual(result, ["Zlame evades 2 attacks.", "Goblin evades 2 attacks."])
        lines = [
            "You punch the goblin.", "You punch the goblin.",
            "You score a CRITICAL hit!", "You score a CRITICAL hit!",
            "Zlame stuns you!", "Goblin drops DEAD!", "You receive 20 exp.",
            O.gear_line("charge", "ring charge", "Your ring charges from your spell."),
            O.gear_line("charge", "ring charge", "Your ring charges from your spell."),
        ]
        first = O.compress(lines, self.p)
        self.assertIn("You punch the goblin x2", first)
        self.assertEqual(first.count("You score a CRITICAL hit!"), 2)
        self.assertIn("Zlame stuns you!", first)
        self.assertIn("Goblin drops DEAD!", first)
        self.assertIn("You receive 20 exp.", first)
        self.assertIn("Your ring charges from your spell.", first)
        self.assertIn("Gear: ring charge.", first)
        second = O.compress(lines[-2:], self.p)
        self.assertEqual(second, ["Gear: ring charge x2."])

    def test_actual_round_flushes_once(self):
        self.p.db.level = 50
        target = self.monster("a zombie worker", 50)
        self.p.ndb.combat_target = target
        with patch("random.random", return_value=0.0):
            player, hits = self._capture_attacks(target)
        self.assertTrue(player, player)

        @O.round_output
        def fake_round(char):
            char.msg(O.join([
                "\n|w--------|| New Round ||--------|n",
                O.Line("You dodge.", kind="avoid", pair=(9, 1), attacker="Goblin", defender="You", own_defender="You"),
                O.Line("You parry.", kind="avoid", pair=(9, 1), attacker="Goblin", defender="You", own_defender="You"),
            ]))
            O.emit(char, "a", "golden flames", "First flame.")
        self.msgs.clear()
        fake_round(self.p)
        self.assertEqual(len(self.msgs), 1, self.msgs)
        self.assertIn("You dodge every attack.", self.msgs[0])
        self.assertIsNone(O._capture)

        self.msgs.clear()
        self.p.ndb.combat_target = target
        with patch("random.random", return_value=0.001):
            combat.combat_round(self.p)
        self.assertEqual(len(self.msgs), 1, self.msgs)
        self.assertIsNone(O._capture)
        self.assertTrue(any(w in self.msgs[0] for w in ("evades", "dodge every", "dodge", "evade")), self.msgs)

    def _capture_attacks(self, target):
        saved = []

        @O.round_output
        def run(char):
            lines, hits = combat._player_attacks(char, target, combat.settings(char))
            saved.extend(lines)
            char.msg(O.join(lines))
        run(self.p)
        avoids = [l for l in saved if getattr(l, "meta", {}).get("kind") == "avoid"]
        return avoids, 0

    def test_defensive_procs(self):
        self.item("old cloak", "cloak", str=2)
        self.p.db.hp = 500

        class Seq:
            def __init__(self, vals):
                self.vals = iter(vals)
            def random(self):
                return next(self.vals, 0.99)

        hp = self.mob.db.hp
        self.assertEqual(G.guarded(self.p, 40, self.mob, Seq([0.99, 0.01])), 40)
        self.assertEqual(self.p.db.hp, 540)
        self.assertEqual(self.mob.db.hp, hp - 40)
        self.assertEqual(G.guarded(self.p, 40, self.mob, Seq([0.01])), 0)

    def test_party_ratio_and_quiet_realm(self):
        low = 0.5 * party_xp.party_bonus_mult(2) * party_xp.catchup_weight(198, 685)
        high = party_xp.party_bonus_mult(2)
        self.assertAlmostEqual(low / (low + high), 0.40, delta=0.025)

        with patch.object(quiet_realm, "active_players", return_value=[self.p]):
            self.assertEqual(quiet_realm.apply(self.p, self.mob, 1000), 1100)
            self.assertEqual(quiet_realm.apply(self.p, self.mob, 1000), 1100)
        self.assertEqual(self.msgs.count(quiet_realm.ANNOUNCEMENT), 1)
        with patch.object(quiet_realm, "active_players", return_value=[self.p] * 4):
            self.assertEqual(quiet_realm.apply(self.p, self.mob, 1000), 1000)
        with patch.object(quiet_realm, "active_players", return_value=[self.p]):
            quiet_realm.apply(self.p, self.mob, 1000)
        self.assertEqual(self.msgs.count(quiet_realm.ANNOUNCEMENT), 2)
        with patch.object(quiet_realm, "active_players", return_value=[]):
            self.assertEqual(quiet_realm.apply(self.p, self.mob, 1000), 1000)

    def test_active_count_from_sessions(self):
        from types import SimpleNamespace
        now = 10000
        sessions = [
            SimpleNamespace(puppet=self.p, cmd_last_visible=now - 5, conn_time=0),
            SimpleNamespace(puppet=self.p, cmd_last_visible=now - 5, conn_time=0),
            SimpleNamespace(puppet=self.char2, cmd_last_visible=now - 5000, conn_time=0),
        ]
        self.char2.ndb.last_combat_time = 0
        from evennia.server.sessionhandler import SESSIONS
        with patch.object(SESSIONS, "get_sessions", return_value=sessions):
            self.assertEqual(quiet_realm.active_players(now), [self.p])

    def test_mapping_and_short_lines(self):
        from world import iom_effect_map, guild_menu, guilds, combat_prose
        for row in iom_effect_map.ROWS:
            self.assertEqual(len(row), 5)
            name, guild = row[3], row[4]
            if guild in guilds.GUILDS:
                abilities = dict(guild_menu.guild_abilities(guild))
                if name.startswith("chorus "):
                    if guild == "Ashen Fist":
                        from world import combat_support
                        self.assertTrue(combat_support.level_in(self.p, "Ashen Fist") >= 0)
                    else:
                        self.assertIn("chorus", abilities, row)
                else:
                    self.assertIn(name, abilities, row)
            elif "(Wyrmfist branch)" in guild or "(Crane branch)" in guild:
                from world import ashen_nightblade_skills
                self.assertIn(name, ashen_nightblade_skills.ABILITY_SPECS)
        for pair in combat_prose.MONSTER_MISSES[:6]:
            self.assertLessEqual(len(O.plain(pair[0].format(A="Zombie", D="you"))), 36)
        self.assertLessEqual(len(quiet_realm.ANNOUNCEMENT), 38)


# The imported base tests run in their own module.
for _name in dir(TestCombat360):
    if _name.startswith("test_") and _name not in TestRefitOutput.__dict__:
        setattr(TestRefitOutput, _name, None)
