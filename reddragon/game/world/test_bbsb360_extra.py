"""Additional BBSB-360 tests: tiger shred, interrupts, procs and calibration."""

import time
from unittest.mock import patch

from world.test_bbsb360_combat import TestCombat360
from world import ashen_fist as AF, ashen_martial as AM, combat_control
from world import combat_support as S, high_combat as H, monster_grading as MG
from world import caster_focus as F, caster_procs as C, gear_blessings as G, spells, spell_chant


class TestExtra360(TestCombat360):
    def setUp(self):
        super().setUp()
        self.p.db.mastery = dict(self.p.db.mastery or {})

    def test_tiger_shred_sustained_and_adaptive(self):
        m = dict(self.p.db.mastery or {})
        m["tiger shred"] = 20
        self.p.db.mastery = m
        low = AM.shred_chance(self.p)
        m["tiger shred"] = 100
        self.p.db.mastery = m
        high = AM.shred_chance(self.p)
        self.assertAlmostEqual(low, 0.20)
        self.assertAlmostEqual(high, 0.60)
        self.assertGreater(AM.SKILLS["tiger shred"][1], AM.SKILLS["furnace roar"][1])
        self.assertEqual(AM.SKILLS["tiger shred"][3:5], (0, 0))

        before = self.mob.db.hp
        with patch.object(AM.random, "random", return_value=0.0):
            lines = AM.tiger_shred_proc(self.p, self.mob, 100)
        self.assertLess(self.mob.db.hp, before)
        self.assertIn("|YYour tiger claws tear in a flurry.|n", lines)
        self.assertEqual(AM.tiger_shred_proc(self.p, self.mob, 100), [])

        self.mob.ndb.ashen_shred_learned = 8
        with patch.object(AM.random, "random", return_value=0.0):
            self.assertTrue(AM.learned_shred(self.mob, True))
        AM.learned_shred(self.mob, False)
        self.assertEqual(self.mob.ndb.ashen_shred_learned, 7)
        self.mob.ndb.ashen_shred_learned = 0
        AM.use(self.p, "tiger shred", self.mob)
        self.assertIn("Your tiger claws tear in a flurry.", self.text())

    def _chant(self, char, callback):
        with patch.object(spell_chant, "_schedule"):
            spell_chant.start(char, "spark", {"cast_rounds": 2}, callback)
        self.assertIsNotNone(spell_chant.pending(char))
        return spell_chant.pending(char)

    def test_stun_breaks_chants_both_ways(self):
        fired = []
        st = self._chant(self.mob, lambda: fired.append("monster"))
        self.msgs.clear()
        self.assertTrue(combat_control.apply_stun(self.mob, 1, attacker=self.p)["applied"])
        self.assertIsNone(spell_chant.pending(self.mob))
        spell_chant._advance(st)
        self.assertEqual(fired, [])
        self.assertEqual(self.msgs, ["You interrupt its chant."])

        st = self._chant(self.p, lambda: fired.append("player"))
        other = self.monster("orc")
        self.msgs.clear()
        self.assertTrue(combat_control.apply_stun(self.p, 1, attacker=other)["applied"])
        self.assertIsNone(spell_chant.pending(self.p))
        spell_chant._advance(st)
        self.assertEqual(fired, [])
        self.assertEqual(self.msgs, ["The stun breaks your chant."])

    def test_stun_breaks_skills_and_resistance_does_not(self):
        AM.use(self.p, "furnace roar", self.mob)
        self.assertTrue(self.p.ndb.ashen_windup)
        self.p.db.stun_resistance = 100
        self.assertFalse(combat_control.apply_stun(self.p, 1, attacker=self.mob)["applied"])
        self.assertTrue(self.p.ndb.ashen_windup)
        self.p.db.stun_resistance = None
        self.msgs.clear()
        self.assertTrue(combat_control.apply_stun(self.p, 1, attacker=self.mob)["applied"])
        self.assertFalse(self.p.ndb.ashen_windup)
        self.assertEqual(self.msgs, ["The stun breaks your skill."])

        self.mob.ndb.channeling_aoe = True
        self.msgs.clear()
        combat_control.apply_stun(self.mob, 1, attacker=self.p)
        self.assertFalse(self.mob.ndb.channeling_aoe)
        self.assertEqual(self.msgs, ["You interrupt its chant."])

    def test_focus_charges_ring_and_later_discharges(self):
        self.guild(self.p, "Arcane Evoker", 20)
        self.p.db.mastery = {F.SKILL: 100}
        ring = self.item("silver ring", "finger", int=2)
        key = next(k for k, v in spells.SPELLS.items() if v.get("kind") == "attack" and "low" in v)
        spec = spells.SPELLS[key]
        cast = F.per_cast(lambda char, k, sp: spells._scaled(char, 100, k))
        with patch.object(F.random, "random", return_value=0.0):
            cast(self.p, key, spec)
            cast(self.p, key, spec)
        self.assertEqual(ring.db.caster_charge, 2)
        self.msgs.clear()
        with patch.object(F.random, "random", return_value=0.99):
            released = cast(self.p, key, spec)
        self.assertEqual(ring.db.caster_charge, 0)
        plain = spells._scaled(self.p, 100, key)
        self.assertGreater(released, plain)
        self.assertIn("Your ring pours into your spell.", self.msgs)

    def test_cloak_spiders_scholar_size_and_apprentice(self):
        from world.test_bbsb360_combat import Fixed
        self.item("dark cloak", "back", int=2)

        class Zero(Fixed):
            def __init__(self):
                self.value = 0.0
        G.trigger(self.p, self.mob, 100, spell=True, rng=Zero())
        self.p.ndb.holm_blessing_at = None
        G.trigger(self.p, self.mob, 100, spell=True, rng=Zero())
        self.assertIn("Your cloak bursts into |YSPIDERS|n!", self.msgs)

        from world import stat_engine
        before = stat_engine.stat(self.p, "INT")
        S.chorus(self.p, "scholar")
        self.assertEqual(stat_engine.stat(self.p, "INT"), before + 3)
        S.remove(self.p, "song_scholar")

        self.guild(self.p, "Wayfarer", 30)
        S.chorus(self.p, "mountain")
        self.assertIn("You tower over your own shadow.", self.text())
        S.remove(self.p, "song_mountain")
        self.assertIn("You return to your normal size.", self.text())

        ap = self.monster("an apprentice", 20)
        ap.db.max_hp = 1000
        ap.db.hp = 650
        dmg, notes = S.physical_bonus(self.p, ap, 100)
        self.assertEqual(dmg, 100)
        self.assertTrue(AM.apprentice_pain(ap))
        self.assertEqual(S.physical_bonus(self.p, ap, 100)[0], 75)
        ap.ndb.holm_pain_until = time.time() - 1
        self.assertTrue(any("feeling pain" in l for l in AM.heavy_start(ap)))
        self.assertEqual(S.physical_bonus(self.p, ap, 100)[0], 100)

    def test_warlock_xp_toughness_calibration(self):
        x = H.WARLOCK_XP / float(H.APPRENTICE_XP)
        self.assertEqual(H.toughness_for_xp(1), 1)
        self.assertGreater(H.toughness_for_xp(x), x)
        self.assertAlmostEqual(H.xp_for_toughness(H.toughness_for_xp(x)), x)
        w = self.monster("a warlock", 50)
        w.db.fixed_custom_stats = False
        w.db.surge_tier = "standard"
        with patch.object(H, "roll_variance", return_value=0.0):
            MG.grade_monster(w)
        self.assertEqual(w.db.max_hp, round(480 * x ** H.TOUGHNESS_EXPONENT * (1.0 - H.monster_avoidance(w))))
        base = MG.monster_xp_for_level(50)
        self.assertEqual(w.db.xp_reward, round(base * x))
        self.p.db.level = 50
        self.assertEqual(H.difficulty_xp(self.p, w, w.db.xp_reward), w.db.xp_reward)

        old = self.monster("an old warlock", 50)
        old.db.fixed_custom_stats = False
        old.db.surge_tier = "standard"
        old.db.max_hp = MG.legacy_monster_hp(50)
        old.db.hp = old.db.max_hp // 2
        old.db.xp_reward = base
        with patch.object(H, "roll_variance", return_value=0.0):
            MG.ensure_transition_grade(old)
        self.assertEqual(old.db.max_hp, w.db.max_hp)
        self.assertEqual(old.db.xp_reward, w.db.xp_reward)
        self.assertLess(old.db.hp, old.db.max_hp)
        hp = old.db.hp
        MG.ensure_transition_grade(old)
        self.assertEqual(old.db.hp, hp)

        early = self.monster("a warlock", 30)
        early.db.fixed_custom_stats = False
        MG.grade_monster(early)
        self.assertFalse(early.db.holm_warlock_calibrated)

    def test_avoidance_curve(self):
        values = [H.avoidance_curve(s, s)[2] for s in (0, 25, 50, 75, 100, 125, 150, 1000)]
        self.assertEqual(values[0], 0)
        self.assertEqual(values, sorted(values))
        self.assertLessEqual(values[-1], H.AVOID_CAP)
        self.p.db.level = 50
        self.p.db.mastery = {"crane return": 125, "inner calm": 125, "ashen hide": 125}
        d, p = H.monk_avoidance(self.p, 0.13, 0.0)
        total = 1 - (1 - d) * (1 - p)
        self.assertGreater(total, 0.42)
        self.assertLess(total, 0.56)
        self.assertEqual(H.monk_avoidance(self.p, 0.80, 0.80), (0.80, 0.80))
        self.p.db.level = 20
        self.assertEqual(H.monk_avoidance(self.p, 0.13, 0.0), (0.13, 0.0))

    def test_avoidance_in_combat(self):
        from world import combat
        self.p.db.level = 50
        self.p.db.mastery = {"dodge": 125, "parry": 125}
        self.mob.db.max_hp = self.mob.db.hp = 50000
        with patch.object(H, "monk_avoidance", wraps=H.monk_avoidance) as spy:
            self.p.ndb.combat_target = self.mob
            self.p.ndb.engaged_mobs = [self.mob]
            for _ in range(3):
                combat.combat_round(self.p)
            self.assertTrue(spy.called)


# Run inherited tests only once, in their original class.
for _name in list(TestCombat360.__dict__):
    if _name.startswith("test_"):
        setattr(TestExtra360, _name, None)
