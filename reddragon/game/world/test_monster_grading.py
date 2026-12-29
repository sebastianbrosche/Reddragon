"""
Focused tests for HOLM monster grading, guild balance, L15 AoEs, area tags,
Cleric dawn judgment undead bonus, and Diablo 2 style surges.
"""

import re
import unittest
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import (
    canonical_levels as CL,
    combat as C,
    gnosis as GN,
    guild_menu as GM,
    guilds as G,
    monster_grading as MG,
    prestige as P,
    races as R,
    spells as S,
)


def _strip_ansi(text):
    return re.sub(r"\|[a-zA-Z0-9\[]", "", text or "")


class TestMonsterGradingAndGuildBalance(EvenniaTest):
    def _make_char(self, key, guild, level=1, race="mindflayer", mastery_pct=50):
        ch = create_object("typeclasses.characters.Character", key=key, location=self.room1)
        rstats = dict(R.RACES[race]["stats"])
        ch.db.race = race
        ch.db.stats = rstats
        ch.db.char_class = guild
        ch.db.level = level
        ch.db.guild_level = min(20, level)
        ch.db.mastery = {k: mastery_pct for k in G.ABILITIES}
        ch.db.max_hp = MG.caster_baseline_hp(level) if race == "mindflayer" else (60 + 10 * (level - 1) + 5 * min(20, level))
        ch.db.hp = ch.db.max_hp
        ch.db.max_sp = S.max_sp_for_level(level) + R.sp_bonus(rstats)
        ch.db.sp = ch.db.max_sp
        ch.attributes.add("race_hp_bonus", R.hp_bonus(rstats))
        ch.attributes.add("race_sp_bonus", R.sp_bonus(rstats))
        return ch

    def test_xp_curve_and_training_consistency(self):
        # Levels 1 to 5 keep 125 to 540 XP.
        self.assertEqual(MG.monster_xp_for_level(1), 125)
        self.assertEqual(MG.monster_xp_for_level(5), 540)
        # Strictly monotonic L1..L100.
        prev = 0
        for lvl in range(1, 101):
            xp = MG.monster_xp_for_level(lvl)
            self.assertGreater(xp, prev, f"Non-monotonic at L{lvl}")
            prev = xp
        # Above L9, exact ~25 same-level kills per Adv+Guild level.
        for lvl in (10, 15, 20, 30, 50, 60, 100):
            kpl = MG.kills_per_level_at(lvl)
            self.assertAlmostEqual(kpl, 25.0, delta=0.2, msg=f"L{lvl} kills/lvl={kpl}")
        # Training curve untouched in world/prestige.py.
        self.assertEqual(P.step_cost_5pct(0, ability="attack"), 500)
        self.assertAlmostEqual(P.cost_between(0, 50, ability="attack"), 30125, delta=500)
        self.assertAlmostEqual(P.full_cost(ability="attack"), 558000, delta=2000)
        self.assertEqual(P.HIGHBIE_TRAIN_MULT, 5.0)

    def test_guild_spell_damage_within_20_percent(self):
        for lvl in (1, 5, 10, 15, 30, 60, 100):
            dmgs = []
            for gname in G.GUILD_ORDER:
                if G.is_freestanding(gname) or gname == "Adventurer":
                    continue
                ch = self._make_char(f"sim_{gname}_{lvl}", gname, level=lvl, race="mindflayer", mastery_pct=50)
                avail = P.class_skills(ch)
                best = None
                for ab in avail:
                    sp = S.SPELLS.get(ab)
                    if not sp or sp["kind"] not in ("attack", "drain", "aoe"):
                        continue
                    mid = (sp["low"] + lvl + sp["high"] + 2 * lvl) / 2.0
                    val = S._scaled(ch, mid, ab)
                    if best is None or val > best:
                        best = val
                if best is not None:
                    dmgs.append((gname, best))
                ch.delete()
            self.assertTrue(len(dmgs) >= 8)
            lo = min(d for _, d in dmgs)
            hi = max(d for _, d in dmgs)
            spread = (hi - lo) / float(max(1, lo))
            self.assertLessEqual(spread, 0.20, f"L{lvl} spread {spread:.2%} > 20%: {dmgs}")

    def test_mindflayer_two_cast_kill_and_caster_survival(self):
        for lvl in (6, 10, 15, 30, 60, 100):
            hp = MG.monster_hp_for_level(lvl, "standard")
            dlo, dhi = MG.monster_damage_for_level(lvl, "standard")
            avg_mob_dmg = (dlo + dhi) / 2.0
            mf_hp = MG.caster_baseline_hp(lvl)
            surv_rounds = mf_hp / avg_mob_dmg
            self.assertGreaterEqual(surv_rounds, 3.0, f"L{lvl} survival {surv_rounds:.2f} < 3")
            self.assertLessEqual(surv_rounds, 4.0, f"L{lvl} survival {surv_rounds:.2f} > 4")
            mf_cast = MG.mindflayer_baseline_cast(lvl)
            casts_needed = hp / mf_cast
            self.assertLessEqual(casts_needed, 2.0, f"L{lvl} casts {casts_needed:.2f} > 2")
            # Room for 1 misfire: 3 casts <= survival rounds.
            self.assertGreaterEqual(surv_rounds, 3.0)

    def test_cleric_dawn_judgment_newbie_and_undead_bonus(self):
        cleric = self._make_char("cleric_bot", "Dawnweaver", level=1, race="human", mastery_pct=50)
        self.assertIn("dawn judgment", P.class_skills(cleric))
        living = create_object("typeclasses.monsters.Monster", key="barn rat", location=self.room1)
        living.db.level = 1
        living.db.max_hp = 100
        living.db.hp = 100
        undead = create_object("typeclasses.monsters.Monster", key="risen skeleton", location=self.room1)
        undead.db.level = 1
        undead.db.max_hp = 100
        undead.db.hp = 100
        undead.db.is_undead = True
        S._hit(cleric, living, 20, "dawn judgment")
        S._hit(cleric, undead, 20, "dawn judgment")
        living_dmg = 100 - int(living.db.hp)
        undead_dmg = 100 - int(undead.db.hp)
        self.assertEqual(living_dmg, 20)
        self.assertEqual(undead_dmg, 30)  # +50% undead bonus

    def test_every_guild_gets_level_15_aoe(self):
        for gname in G.GUILD_ORDER:
            if G.is_freestanding(gname) or gname == "Adventurer":
                continue
            aoe_key = G.GUILD_L15_AOE.get(gname)
            self.assertIsNotNone(aoe_key, f"{gname} missing GUILD_L15_AOE")
            self.assertEqual(GM.unlock_level(gname, aoe_key), 15, f"{gname} {aoe_key} not L15")
            ch14 = self._make_char(f"c14_{gname}", gname, level=14)
            ch15 = self._make_char(f"c15_{gname}", gname, level=15)
            self.assertNotIn(aoe_key, P.class_skills(ch14))
            self.assertIn(aoe_key, P.class_skills(ch15))
            ch14.delete()
            ch15.delete()

    def test_area_tags_split_and_gnosis_38_columns(self):
        g_counts = {"fighter": 0, "caster": 0, "neutral": 0}
        for aid, tag in MG.GNOSIS_AREA_TAGS.items():
            g_counts[tag] += 1
        self.assertEqual(g_counts, {"fighter": 8, "caster": 8, "neutral": 8})
        all_counts = MG.all_area_tag_counts()
        total = sum(all_counts.values())
        for k, v in all_counts.items():
            frac = v / float(total)
            self.assertGreater(frac, 0.25, f"{k} too low: {all_counts}")
            self.assertLess(frac, 0.42, f"{k} too high: {all_counts}")
        menu = GN.gnosis_menu_text()
        for line in menu.splitlines():
            self.assertLessEqual(len(_strip_ansi(line)), 38, f"Gnosis menu line > 38: {line!r}")
        talk = GN.gnosis_talk_text("troll cave")
        self.assertIn("Favors casters", " ".join(talk.split()))
        for line in talk.splitlines():
            self.assertLessEqual(len(_strip_ansi(line)), 38, f"Gnosis talk line > 38: {line!r}")

    def test_surges_and_power_spikes(self):
        std_xp = MG.monster_xp_for_level(30, "standard")
        elite_xp = MG.monster_xp_for_level(30, "elite")
        dragon_xp = MG.monster_xp_for_level(60, "dragon")
        std60_xp = MG.monster_xp_for_level(60, "standard")
        self.assertEqual(elite_xp, int(round(std_xp * 2.5)))
        self.assertEqual(dragon_xp, int(round(std60_xp * 4.0)))
        self.assertEqual(MG.power_spike_tier(15)[1], 1.00)
        self.assertEqual(MG.power_spike_tier(30)[1], 1.20)
        self.assertEqual(MG.power_spike_tier(60)[1], 1.40)
        self.assertEqual(MG.power_spike_tier(100)[1], 1.65)
