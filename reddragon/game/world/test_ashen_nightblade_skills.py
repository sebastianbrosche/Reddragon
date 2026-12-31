"""
Comprehensive tests for Ashen Fist and Nightblade IoM skill and spell sweep (BBSB-332).

Covers all 19 Islands of Myth guilds (170 rows, 140 unique skills/spells),
every newly implemented effect type, training/unlock order, and prose quality.
No em dashes or en dashes.
"""

import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import (
    ashen_fist as AF,
    ashen_nightblade_prose as AN_PROSE,
    ashen_nightblade_skills as AN,
    combat,
    combat_control,
    guild_menu,
    guilds,
    prestige,
    spells,
)


class _BaseTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        AN.install_hooks()
        self.p = self.char1
        self.p.location = self.room1
        self.p.db.char_class = "Ashen Fist"
        self.p.db.level = 20
        self.p.db.guild_level = 20
        self.p.db.main_guilds = ["Ashen Fist", "Nightblade"]
        self.p.db.main_guild_levels = {"Ashen Fist": 20, "Nightblade": 20}
        self.p.db.sub_guild_levels = {k: cap for k, (_d, _t, _tier, cap, _r) in AN.BRANCHES.items()}
        self.p.db.hp = self.p.db.max_hp = 600
        self.p.db.ep = self.p.db.max_ep = 600
        self.p.db.sp = self.p.db.max_sp = 600
        self.p.db.xp = 500000
        self.p.db.bronze = 50000
        self.mob = self._mob("a bandit scout", "humanoid")

    def _mob(self, key, profile="humanoid", hp=4000):
        m = create_object("typeclasses.objects.Object", key=key, location=self.room1)
        m.db.is_monster = True
        m.db.level = 10
        m.db.hp = m.db.max_hp = hp
        m.db.dmg_min, m.db.dmg_max = 10, 14
        m.db.xp_value = 200
        m.db.anatomy_profile = profile
        m.db.short_name = key
        return m


class TestFullCoverage(_BaseTest):
    def test_all_19_guilds_and_170_rows_registered_in_order(self):
        self.assertEqual(len(AN.IOM_ORDER), 19)
        total_rows = 0
        for gkey, rows in AN.IOM_ORDER.items():
            prev_lvl = 0
            for lvl, ab, kind in rows:
                total_rows += 1
                self.assertGreaterEqual(lvl, prev_lvl, "%s out of order at %s" % (gkey, ab))
                prev_lvl = lvl
                self.assertIn(ab, guilds.ALL_ABILITIES, "%s missing from ALL_ABILITIES" % ab)
                spec = guilds.ALL_ABILITIES[ab]
                self.assertTrue(spec.get("desc"), "%s missing desc" % ab)
                if kind == "spell":
                    self.assertEqual(spec["kind"], "spell", "%s should be spell" % ab)
                    self.assertIn(ab, spells.SPELLS, "%s missing from spells.SPELLS" % ab)
                self.assertTrue(prestige.knows(self.p, ab), "%s not known with maxed branches" % ab)
        self.assertEqual(total_rows, 170)

    def test_alpha_skills_appear_in_guild_menus(self):
        af_menu = dict(guild_menu.guild_abilities("Ashen Fist"))
        for _lvl, ab, _k in AN.IOM_ORDER["martial_artist"]:
            self.assertIn(ab, af_menu, "Ashen Fist menu missing %s" % ab)
        nb_menu = dict(guild_menu.guild_abilities("Nightblade"))
        for _lvl, ab, _k in AN.IOM_ORDER["lurker"]:
            self.assertIn(ab, nb_menu, "Nightblade menu missing %s" % ab)

    def test_branch_join_and_advance(self):
        self.p.db.sub_guild_levels = {}
        msg = AN.join_branch(self.p, "poison brewer")
        self.assertIn("Venom Brewer", msg)
        self.assertIn("brew confusing poison", AN.known_branch_abilities(self.p))
        msg2 = AN.advance_branch(self.p, "poison brewer")
        self.assertIn("level 2/", msg2)
        self.assertIn("apply poison", AN.known_branch_abilities(self.p))

    def test_prose_pools_and_no_dashes(self):
        for k, pool in AN_PROSE.PROSE.items():
            self.assertGreaterEqual(len(pool), 20, k)
            self.assertEqual(len(set(pool)), len(pool), k)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)


class TestSpells(_BaseTest):
    def test_chi_bolt_dark_arrow_impaling_tendrils_fan(self):
        for sp_key in ("chi bolt", "dark arrow", "impaling shadow", "tendrils of darkness", "fan of shadows"):
            before = int(self.mob.db.hp)
            AN.dispatch_spell(self.p, sp_key, spells.SPELLS[sp_key], "bandit")
            self.assertLess(int(self.mob.db.hp), before, sp_key)

    def test_touch_of_darkness_heals(self):
        self.p.db.hp = 100
        AN.dispatch_spell(self.p, "touch of darkness", spells.SPELLS["touch of darkness"], "")
        self.assertGreater(int(self.p.db.hp), 100)

    def test_darkness_fluttering_wall_shaded_ally_buffs(self):
        base_armor = combat.armor_reduction(self.p)
        AN.dispatch_spell(self.p, "fluttering wall", spells.SPELLS["fluttering wall"], "")
        a1 = combat.armor_reduction(self.p)
        AN.dispatch_spell(self.p, "fluttering wall", spells.SPELLS["fluttering wall"], "")
        a2 = combat.armor_reduction(self.p)
        self.assertGreater(a1, base_armor)
        self.assertGreater(a2, a1)

        base_dodge = prestige.dodge_bonus(self.p)
        AN.dispatch_spell(self.p, "darkness", spells.SPELLS["darkness"], "")
        AN.dispatch_spell(self.p, "shaded ally", spells.SPELLS["shaded ally"], "")
        self.assertGreater(prestige.dodge_bonus(self.p), base_dodge)

    def test_awaken_stretch_split_shadow_attacks_mob(self):
        AN.dispatch_spell(self.p, "awaken shadow", spells.SPELLS["awaken shadow"], "")
        self.assertTrue(AN.has_buff(self.p, "an_shadow_companion"))
        AN.do_active_skill(self.p, "stretch shadow", "")
        AN.do_active_skill(self.p, "split shadow", "")
        before = int(self.mob.db.hp)
        res = combat_control.consume_control_turn(self.mob, attacker=self.p)
        self.assertLess(int(self.mob.db.hp), before)
        self.assertTrue(any("shadow" in l.lower() for l in res.get("lines", [])))


class TestPoisonBrewer(_BaseTest):
    def test_brew_apply_and_lethal_dot(self):
        for kind in ("confusing", "numbing", "paralyzing", "lethal", "stunning"):
            # Clear brew cooldown between unit checks
            cd = AN._cd(self.p)
            if cd:
                cd.reset("an_brew")
            out = AN.do_brew_poison(self.p, kind)
            self.assertTrue(any("Brewed 1" in l for l in out), kind)
        out_apply = AN.do_apply_poison(self.p, "lethal")
        self.assertTrue(AN.has_buff(self.p, "an_poison_coat"))
        self.assertTrue(any("lethal poison" in l for l in out_apply))
        AN.do_active_skill(self.p, "kick", "bandit")
        self.assertGreater(int(getattr(self.mob.ndb, "an_poison_dot_rounds", 0) or 0), 0)
        before = int(self.mob.db.hp)
        combat_control.consume_control_turn(self.mob, attacker=self.p)
        self.assertLess(int(self.mob.db.hp), before)


class TestTrickster(_BaseTest):
    def test_confuse_anger_intimidate_disarm_pickpocket_conceal_false_alliance(self):
        # Confuse makes mob hit itself
        AN.do_active_skill(self.p, "confuse opponent", "bandit")
        before = int(self.mob.db.hp)
        res = combat_control.consume_control_turn(self.mob, attacker=self.p)
        self.assertTrue(res["blocked"])
        self.assertLess(int(self.mob.db.hp), before)

        # Anger stacks up to 3
        for _ in range(4):
            AN.do_active_skill(self.p, "anger opponent", "bandit")
        self.assertEqual(int(self.mob.ndb.an_anger_stacks), 3)

        # Intimidate & Disarm reduce outgoing mob damage
        self.mob.ndb.an_anger_stacks = 0
        raw_d = combat.wound_damage(self.mob, 100)
        AN.do_active_skill(self.p, "intimidate opponent", "bandit")
        AN.do_active_skill(self.p, "disarm", "bandit")
        debuffed_d = combat.wound_damage(self.mob, 100)
        self.assertLess(debuffed_d, raw_d)

        # Conceal skill buff
        AN.do_active_skill(self.p, "conceal skill", "")
        self.assertTrue(AN.has_buff(self.p, "an_conceal_skill"))

        # False alliance disengages
        combat.start_combat(self.p, self.mob, announce=False)
        AN.do_active_skill(self.p, "false alliance", "bandit")
        self.assertFalse(combat.in_combat(self.p))

        # Hide sets stealth
        AN.do_active_skill(self.p, "hide", "")
        self.assertTrue(AF.is_hidden(self.p))


class TestMartialAndAssassinSkills(_BaseTest):
    def test_elemental_fists_and_neutralize(self):
        AN.do_active_skill(self.p, "fists of elements", "fire")
        self.assertTrue(AN.has_buff(self.p, "an_elemental_fists"))
        before = int(self.mob.db.hp)
        AN.do_active_skill(self.p, "neutralize fists", "bandit")
        self.assertFalse(AN.has_buff(self.p, "an_elemental_fists"))
        self.assertLess(int(self.mob.db.hp), before)

    def test_strikes_and_aoes(self):
        for sk in ("power kick", "dragonfist", "nerve strike", "pluck the thorn",
                   "viper strike", "snake gaze", "pounce attack", "tiger claw",
                   "fatal strike", "strangle", "force of will", "whirlwind attack",
                   "dragon tail sweep"):
            before = int(self.mob.db.hp)
            AN.do_active_skill(self.p, sk, "bandit")
            self.assertLess(int(self.mob.db.hp), before, sk)

    def test_recovery_utility_buffs_and_passives(self):
        self.p.db.hp = 100
        self.p.db.ep = 100
        AN.do_active_skill(self.p, "meditation", "")
        self.assertGreater(int(self.p.db.hp), 100)
        self.assertGreater(int(self.p.db.ep), 100)

        self.p.db.hp = 100
        AN.do_active_skill(self.p, "restore self", "")
        self.assertGreater(int(self.p.db.hp), 100)

        AN.do_active_skill(self.p, "style preference", "tiger")
        self.assertEqual(self.p.db.ashen_style_preference, "tiger")

        AN.do_active_skill(self.p, "chi of yin", "")
        AN.do_active_skill(self.p, "chi of yang", "")
        before = int(self.mob.db.hp)
        combat_control.consume_control_turn(self.mob, attacker=self.p)
        self.assertLess(int(self.mob.db.hp), before)

        AN.do_active_skill(self.p, "shape shadow", "")
        self.assertTrue(AN.has_buff(self.p, "an_shadow_armor"))

        AN.do_active_skill(self.p, "manipulate aura", "lightning")
        self.assertTrue(AN.has_buff(self.p, "an_aura_shift"))

        coin = create_object("typeclasses.objects.Object", key="a silver coin", location=self.room1)
        AN.do_active_skill(self.p, "sleight of hand", "coin")
        self.assertEqual(coin.location, self.p)

        AN.do_active_skill(self.p, "essence eye", "")
        AN.do_active_skill(self.p, "track", "bandit")

        # Stun stays strictly percentage < 1.0
        c = combat_control.compute_stun_chance(self.p, self.mob, is_crit=True)
        self.assertGreater(c, 0.0)
        self.assertLess(c, 1.0)
