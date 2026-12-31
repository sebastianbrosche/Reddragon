"""
Regression tests and headless combat simulations for the Dec 31 combat audit.

Tests only use builder/playbot-safe dummy test objects created inside EvenniaTest.
"""

import random
import time
from types import SimpleNamespace
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from typeclasses.characters import Character
from typeclasses.monsters import Corpse, Monster
from typeclasses.rooms import Room


def _make_char(key, room, level=10, hp=200, sp=120, char_class="Ironbound"):
    char = create_object(Character, key=key, location=room)
    char.db.level = level
    char.db.hp = hp
    char.db.max_hp = hp
    char.db.sp = sp
    char.db.max_sp = sp
    char.db.ep = 100
    char.db.max_ep = 100
    char.db.xp = 0
    char.db.char_class = char_class
    char.db.skills = {}
    char.db.stats = {"str": 14, "dex": 14, "con": 14, "int": 14, "wis": 14}
    return char


def _make_mob(key, room, level=10, hp=150, dmin=5, dmax=10, xp=500):
    mob = create_object(Monster, key=key, location=room)
    mob.db.is_monster = True
    mob.db.short_name = key
    mob.db.level = level
    mob.db.hp = hp
    mob.db.max_hp = hp
    mob.db.dmg_min = dmin
    mob.db.dmg_max = dmax
    mob.db.xp_reward = xp
    return mob


class TestCombatAuditDec31(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.arena = create_object(Room, key="Audit Arena")
        self.escape_room = create_object(Room, key="Audit Escape")

    def test_corpse_ecosystem_safe_float_handles_corrupted_attrs(self):
        from world import corpse_ecosystem

        corpse = create_object(Corpse, key="corpse of a goblin", location=self.arena)
        corpse.db.is_corpse = True
        # Simulate corrupted SaverList / SaverDict values seen in server.log
        corpse.db.created_at = {"bad": 1}
        corpse.db.rise_at = [1, 2, 3]
        corpse.db.scavenge_wait = {"oops": True}

        self.assertEqual(corpse_ecosystem._safe_float(corpse.db.created_at, 0.0), 0.0)
        self.assertEqual(corpse_ecosystem._safe_float(corpse.db.rise_at, 0.0), 0.0)

        # Must not raise TypeError
        corpse_ecosystem.scavenger_feed_tick(now=time.time())
        corpse_ecosystem.reanimation_tick(now=time.time())
        self.assertIsInstance(corpse.db.created_at, float)
        self.assertIsInstance(corpse.db.rise_at, float)

    def test_monster_died_idempotent_no_double_xp(self):
        from world import combat

        hero = _make_char("playbot_audit_1", self.arena, level=15, hp=300)
        mob = _make_mob("audit_boar", self.arena, level=10, hp=0, xp=400)
        mob.db.no_corpse = True

        combat.monster_died(hero, mob)
        xp_after_first = int(hero.db.xp or 0)
        self.assertGreater(xp_after_first, 0)

        # Second call must be a complete no-op
        combat.monster_died(hero, mob)
        self.assertEqual(int(hero.db.xp or 0), xp_after_first)

    def test_l80_auto_blood_burn_kills_once_not_twice(self):
        from world import combat, combat_control

        hero = _make_char("playbot_audit_l80", self.arena, level=85, hp=1500)
        hero.db.blood_bar = 100
        combat_control.set_tuned_blood_burn(hero, "titan_rend")
        mob = _make_mob("audit_ogre", self.arena, level=20, hp=40, xp=1000)
        mob.db.no_corpse = True
        hero.ndb.combat_target = mob
        hero.ndb.engaged_mobs = [mob]

        death_calls = []
        orig_died = combat.monster_died

        def counting_died(c, t, *a, **kw):
            death_calls.append(t.pk)
            return orig_died(c, t, *a, **kw)

        with patch.object(combat, "monster_died", side_effect=counting_died):
            combat._combat_round(hero)

        self.assertEqual(len(death_calls), 1)

    def test_titan_rend_and_iron_bulwark_effects_and_decay(self):
        from world import combat

        hero = _make_char("playbot_audit_bb", self.arena, level=85, hp=2000)
        mob = _make_mob("audit_golem", self.arena, level=20, hp=5000, dmin=40, dmax=40, xp=1000)
        hero.ndb.combat_target = mob
        hero.ndb.engaged_mobs = [mob]

        # Verify titan_rend_rounds and blood_bulwark_rounds decrement per round
        mob.ndb.titan_rend_rounds = 3
        hero.ndb.blood_bulwark_rounds = 3
        combat._combat_round(hero)
        self.assertEqual(int(mob.ndb.titan_rend_rounds), 2)
        self.assertEqual(int(hero.ndb.blood_bulwark_rounds), 2)

    def test_bloodburn_rejects_dead_target(self):
        from world import blood_bar

        hero = _make_char("playbot_audit_dead", self.arena, level=20, hp=400)
        hero.db.blood_bar = 100
        mob = _make_mob("audit_corpse_mob", self.arena, level=10, hp=0, xp=100)
        hero.ndb.combat_target = mob
        ok, msg = blood_bar.execute_bloodburn(hero)
        self.assertFalse(ok)
        self.assertEqual(int(hero.db.blood_bar), 100)

    def test_spell_cannot_bypass_divine_avatar_immortality(self):
        from world import pantheon, spells

        caster = _make_char("playbot_audit_mage", self.arena, level=30, hp=400, sp=300, char_class="Arcane Evoker")
        god = _make_mob("audit_god", self.arena, level=80, hp=5000, xp=50000)
        god.db.is_divine_avatar = True
        god.db.invulnerable = True

        with patch.object(pantheon, "is_invulnerable_avatar", return_value=True):
            died = spells._hit(caster, god, 500, "fireball")
        self.assertFalse(died)
        self.assertEqual(int(god.db.hp), 5000)

    def test_dual_effect_potion_no_infinite_heal_on_cooldown(self):
        from evennia.objects.objects import DefaultObject as Item
        from world import wands

        hero = _make_char("playbot_audit_pot", self.arena, level=10, hp=50)
        hero.db.max_hp = 200
        pot1 = create_object(Item, key="tonic of might", location=hero)
        pot1.attributes.add("shop_potion", True)
        pot1.db.effect = {"heal_hp": 40, "buff_stat": "STR", "duration": 60}
        pot2 = create_object(Item, key="tonic of might", location=hero)
        pot2.attributes.add("shop_potion", True)
        pot2.db.effect = {"heal_hp": 40, "buff_stat": "STR", "duration": 60}

        self.assertTrue(wands.drink_shop_potion(hero, pot1))
        self.assertEqual(int(hero.db.hp), 90)
        # Second drink while on cooldown must NOT heal
        self.assertFalse(wands.drink_shop_potion(hero, pot2))
        self.assertEqual(int(hero.db.hp), 90)

    def test_sanguine_elixir_cooldown_matches_duration(self):
        from evennia.objects.objects import DefaultObject as Item
        from world import bloodmancer

        hero = _make_char("playbot_audit_elix", self.arena, level=15, hp=300)
        hero.db.blood_bar = 0
        e1 = create_object(Item, key="sanguine elixir", location=hero)
        e2 = create_object(Item, key="sanguine elixir", location=hero)

        ok1, _ = bloodmancer.drink_sanguine_elixir(hero, e1)
        self.assertTrue(ok1)
        self.assertEqual(int(hero.db.blood_bar), 45)
        ok2, msg2 = bloodmancer.drink_sanguine_elixir(hero, e2)
        self.assertFalse(ok2)
        self.assertIn("Try again", msg2)
        self.assertEqual(int(hero.db.blood_bar), 45)

    def test_party_xp_no_double_multiplier_leak(self):
        from world import party_xp

        killer = _make_char("playbot_audit_dragon", self.arena, level=20, hp=500)
        mate = _make_char("playbot_audit_mate", self.arena, level=20, hp=500)
        mob = _make_mob("audit_wolf", self.arena, level=20, hp=100, xp=1000)
        killer.ndb.combat_target = mob
        mate.ndb.combat_target = mob

        # Killer has 0.3x personal XP (300) while base_xp is 1000.
        # Mate should share from base_xp (1000), not 300.
        killer_xp = party_xp.share_kill_xp(killer, mob, 300, base_xp=1000)
        self.assertEqual(killer_xp, int(round(300 * 1.10)))
        self.assertGreaterEqual(int(mate.db.xp or 0), 500)

    def test_party_member_killed_by_mob_reboot_aoe_dies_cleanly(self):
        from world import combat, mob_reboot_kits

        tank = _make_char("playbot_audit_tank", self.arena, level=25, hp=1000)
        healer = _make_char("playbot_audit_healer", self.arena, level=25, hp=10)
        boss = _make_mob("audit_boss", self.arena, level=25, hp=2000, dmin=5, dmax=10, xp=10000)

        fake_rk = {
            "triggered": True,
            "lines": ["The boss unleashes a shockwave!"],
            "room_lines": [],
            "per_target_lines": {healer: ["The shockwave blasts you for 50 damage!"]},
            "total_damage": 50,
        }

        def fake_exec(mob, target, room=None, **kw):
            healer.db.hp = -40
            return fake_rk

        died_victims = []
        with patch.object(mob_reboot_kits, "execute_mob_reboot_turn", side_effect=fake_exec), \
             patch.object(combat, "player_died", side_effect=lambda v, m, **kw: died_victims.append(v)):
            combat._monster_attacks(tank, boss, combat.settings(tank))

        self.assertIn(healer, died_victims)

    def test_headless_party_targeting_and_no_perma_stun(self):
        from world import combat_control, party

        p1 = _make_char("playbot_sim_p1", self.arena, level=30, hp=600)
        p2 = _make_char("playbot_sim_p2", self.arena, level=30, hp=600)
        p3 = _make_char("playbot_sim_p3", self.arena, level=30, hp=600)
        p1.db.party_position = 1
        p2.db.party_position = 2
        p3.db.party_position = 3
        grp = [p1, p2, p3]
        rng = random.Random(42)

        # 1. Physical targeting: 100% P1
        for _ in range(50):
            self.assertIs(party.get_physical_target(grp, room=self.arena), p1)

        # 2. Single-target spell targeting: ~75% P1, ~25% P2, 0% P3
        hits = {p1: 0, p2: 0, p3: 0}
        for _ in range(400):
            t = party.get_spell_target(grp, room=self.arena, rng=rng)
            hits[t] += 1
        self.assertEqual(hits[p3], 0)
        self.assertGreater(hits[p1], 240)
        self.assertGreater(hits[p2], 60)

        # 3. AoE targeting: all 3
        self.assertEqual(set(party.get_aoe_targets(grp, room=self.arena)), {p1, p2, p3})

        # 4. Anti-perma-stun simulation over 30 rounds vs eq boss
        boss = _make_mob("audit_eq_boss", self.arena, level=35, hp=50000, xp=100000)
        locked_rounds = 0
        max_streak = 0
        streak = 0
        for _ in range(30):
            combat_control.check_stun_on_hit(p1, boss, is_crit=True, rng=rng)
            ctrl = combat_control.consume_control_turn(boss, attacker=p1)
            if ctrl.get("blocked"):
                locked_rounds += 1
                streak += 1
                max_streak = max(max_streak, streak)
            else:
                streak = 0
        self.assertLessEqual(max_streak, 2)
        self.assertLess(locked_rounds, 15)
