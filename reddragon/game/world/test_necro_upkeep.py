"""Tests for Necromancer leash, upkeep, golems, costs, Witch synergy and Dragons."""

import random
import time
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import combat, necromancer as N, necro_upkeep as U


class NecroKitTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.db.char_class = "Ossuary"
        self.c.db.main_guilds = ["Ossuary"]
        self.c.db.sub_guilds = []
        self.c.db.main_guild_levels = {"Ossuary": 20}
        self.c.db.guild_level = 20
        self.c.db.level = 100
        self.c.db.race = "Human"
        self.c.db.max_hp = 1000
        self.c.db.hp = 1000
        self.c.db.max_sp = 1000
        self.c.db.sp = 1000
        self.c.db.silver = 100000
        self.c.db.necro_minions = []
        self.c.db.necro_leashes = []
        self.c.db.necro_supplies = 0
        self.c.db.xp = 0
        self.home = self.c.location
        self.chain = [self.home]
        for i in range(6):
            room = create_object("typeclasses.rooms.Room", key="leash room %d" % (i + 1))
            self.link(self.chain[-1], room)
            self.chain.append(room)
        self.online = mock.patch.object(U, "online", return_value=True)
        self.online.start()
        self.addCleanup(self.online.stop)
        random.seed(7)

    def link(self, a, b):
        create_object("typeclasses.exits.Exit", key="east", location=a, destination=b)
        create_object("typeclasses.exits.Exit", key="west", location=b, destination=a)

    def tearDown(self):
        combat.stop_combat(self.c)
        super().tearDown()

    def corpse(self, level=100):
        c = create_object("typeclasses.monsters.Corpse", key="corpse of goblin", location=self.c.location)
        c.db.is_corpse = True
        c.db.short_name = "goblin"
        c.db.mob_level = level
        c.db.created_at = time.time()
        c.db.rise_at = time.time() + 120
        return c

    def raise_(self, kind="skeleton"):
        self.corpse()
        return N.raise_minion(self.c, kind)

    def mob(self, hp=100000, damage=1, xp=1000):
        m = create_object("typeclasses.monsters.Monster", key="a test brute", location=self.c.location)
        m.db.is_monster = True
        m.db.hp = hp
        m.db.max_hp = hp
        m.db.level = 100
        m.db.dmg_min = damage
        m.db.dmg_max = damage
        m.db.xp_reward = xp
        return m

    def leave_fight(self, hp=100000, damage=1):
        self.raise_()
        m = self.mob(hp=hp, damage=damage)
        self.c.ndb.combat_target = m
        self.c.ndb.engaged_mobs = [m]
        self.c.ndb.necro_last_input = time.time()
        self.c.move_to(self.chain[1], quiet=True)
        return m

    def step(self, seconds=3):
        now = time.time()
        for l in U.leashes(self.c):
            l["last"] = now - seconds
            U.put_leash(self.c, l)
        U.tick(self.c, now)

    def minion(self, i=0):
        return N._find_obj(N.records(self.c)[i]["obj_id"])

    def set_condition(self, value, i=0):
        N._update_record(self.c, N.records(self.c)[i]["id"], condition=float(value))

    def test_leash_scaling_and_unlock(self):
        self.c.db.main_guild_levels = {"Ossuary": 6}
        self.assertEqual(U.leash_seconds(self.c), 0)
        self.c.db.main_guild_levels = {"Ossuary": 7}
        self.c.db.level = 10
        self.assertEqual(U.leash_seconds(self.c), 15)
        self.c.db.main_guild_levels = {"Ossuary": 20}
        self.c.db.level = 100
        self.assertEqual(U.leash_seconds(self.c), 90)
        self.c.db.necro_lich = True
        self.assertEqual(U.leash_seconds(self.c), 105)

    def test_minions_fight_remotely_and_award_owner(self):
        m = self.leave_fight(hp=100000)
        self.assertEqual(self.minion().location, self.home)
        self.step()
        self.assertLess(int(m.db.hp), 100000)
        m.db.hp = 1
        before = int(self.c.db.xp or 0)
        self.step()
        self.assertGreater(int(self.c.db.xp or 0), before)
        self.assertTrue(any(getattr(o.db, "is_corpse", False) for o in self.home.contents))
        self.assertEqual(self.minion().location, self.chain[1])
        self.assertEqual(U.leashes(self.c), [])

    def test_expiry_returns_or_crumbles(self):
        self.leave_fight()
        self.step(seconds=200)
        self.assertEqual(self.minion().location, self.chain[1])
        self.assertEqual(N.records(self.c)[0]["state"], "active")

        far = create_object("typeclasses.rooms.Room", key="leash room 7")
        self.link(self.chain[6], far)
        self.c.ndb.combat_target = None
        m = self.mob()
        self.c.ndb.combat_target = m
        self.c.ndb.engaged_mobs = [m]
        self.c.move_to(far, quiet=True)
        self.assertTrue(U.leashes(self.c))
        self.step(seconds=200)
        self.assertEqual(N.records(self.c)[0]["state"], "fallen")

    def test_recall_offline_and_idle(self):
        self.leave_fight()
        self.assertIn("return", N.recall(self.c, ""))
        self.assertEqual(self.minion().location, self.chain[1])

        m = self.mob()
        self.c.ndb.combat_target = m
        self.c.move_to(self.chain[2], quiet=True)
        self.c.ndb.necro_last_input = time.time() - 301
        self.step()
        self.assertEqual(U.leashes(self.c), [])
        self.assertEqual(self.minion().location, self.chain[2])

        self.c.ndb.necro_last_input = time.time()
        m = self.mob()
        self.c.ndb.combat_target = m
        self.c.move_to(self.chain[3], quiet=True)
        with mock.patch.object(U, "online", return_value=False):
            self.step()
        self.assertEqual(U.leashes(self.c), [])
        self.assertEqual(self.minion().location, self.chain[3])

    def test_locked_room_holds_minions(self):
        self.raise_()
        m = self.mob(hp=100000)
        m.db.room_lock = "sealed"
        self.c.ndb.combat_target = m
        self.c.ndb.engaged_mobs = [m]
        self.c.move_to(self.chain[1], quiet=True)
        self.assertTrue(U.leashes(self.c))
        self.step(seconds=200)
        self.assertEqual(self.minion().location, self.home)
        self.assertIn("locked", U.recall_command(self.c, ""))
        self.assertIn("locked", N.store(self.c, "1"))
        self.assertEqual(self.minion().location, self.home)
        m.db.hp = 0
        self.step()
        self.assertEqual(self.minion().location, self.chain[1])

    def test_no_skill_minions_follow(self):
        self.c.db.main_guild_levels = {"Ossuary": 1}
        self.leave_fight()
        from world import delayed_followers
        self.assertTrue(delayed_followers.pending(self.minion()))
        delayed_followers.arrive(self.minion().pk)
        self.assertEqual(self.minion().location, self.chain[1])
        self.assertEqual(U.leashes(self.c), [])

    def test_upkeep_light_for_one_heavy_for_horde(self):
        self.c.db.necro_lich = False
        self.raise_("skeleton")
        recs = N.records(self.c)
        single = U.decay_per_second(self.c, recs[0], 1)
        minutes_to_weak = 70.0 / single / 60.0
        self.assertGreaterEqual(minutes_to_weak, 10)
        self.assertLessEqual(minutes_to_weak, 15)

        self.c.db.necro_lich = True
        for kind in ("zombie", "ghoul", "abomination", "mummy"):
            self.raise_(kind)
        self.assertEqual(N.active_count(self.c), 5)
        recs = N.records(self.c)
        total = sum(U.decay_per_second(self.c, r, 5) * U.care_cost(self.c, r, 5) for r in recs)
        self.assertGreater(total / single, 20)

    def test_specific_care_and_neglect(self):
        self.c.db.necro_lich = True
        self.raise_("zombie")
        self.raise_("vampire")
        self.raise_("skeleton")
        for i in range(3):
            self.set_condition(20, i)
        self.assertIn("wants blood", U.tend(self.c, "vampire with spell"))
        hp = int(self.c.db.hp)
        self.assertIn("blood", U.tend(self.c, "vampire with blood"))
        self.assertLess(int(self.c.db.hp), hp)
        self.assertIn("patch", U.tend(self.c, "zombie with spell"))
        self.corpse()
        self.assertIn("bone", U.tend(self.c, "skeleton with corpse"))
        self.assertTrue(all(U.condition(r) > 99.9 for r in N.records(self.c)))

        self.set_condition(0.1, 0)
        now = time.time()
        self.c.ndb.necro_upkeep_at = now - 60
        U.advance_upkeep(self.c, now)
        self.assertEqual(N.records(self.c)[0]["state"], "fallen")
        self.assertIn("upkeep", N.minions_text(self.c))

    def test_remote_minion_decays_and_cannot_be_tended(self):
        self.leave_fight()
        now = time.time()
        self.c.ndb.necro_upkeep_at = now - 60
        U.advance_upkeep(self.c, now)
        self.assertLess(U.condition(N.records(self.c)[0]), 100)
        self.corpse()
        self.assertIn("out of reach", U.tend(self.c, "skeleton with spell"))
        self.assertIn("not here", N.repair(self.c, "skeleton"))

    def test_stored_minion_upkeep_paused(self):
        self.raise_()
        N.store(self.c, "1")
        self.set_condition(80)
        now = time.time()
        self.c.ndb.necro_upkeep_at = now - 60
        U.advance_upkeep(self.c, now)
        self.assertEqual(U.condition(N.records(self.c)[0]), 80)
        self.assertIn("paused", N.minions_text(self.c))

    def test_golem_tanks_solo_never_party(self):
        from world import party_system

        self.raise_("abomination")
        self.corpse()
        self.assertIn("bone golem", U.summon_golem(self.c, "bone"))
        golem = self.minion(1)
        self.assertEqual(golem.db.necro_kind, "bone golem")
        self.assertGreaterEqual(int(golem.db.max_hp), 4 * int(self.c.db.max_hp))
        self.assertIn("One golem", U.summon_golem(self.c, "iron"))
        m = self.mob(damage=100)
        self.assertTrue(N.absorb_physical(self.c, m))
        self.assertEqual(int(golem.db.hp), int(golem.db.max_hp) - 50)
        self.assertIn("upkeep", N.minions_text(self.c))

        p, msg = party_system.create_party(self.char2, "test party")
        self.assertIsNotNone(p, msg)
        ok, msg = party_system.join_party(self.c, self.char2.key)
        self.assertTrue(ok, msg)
        before = int(golem.db.hp)
        self.assertFalse(N.absorb_physical(self.c, m))
        from world import party
        victim, _skip = party.physical_aggro_decision(self.c, m)
        self.assertNotEqual(victim, golem)
        self.assertEqual(int(golem.db.hp), before)

        # A distant party golem does not draw hits either.
        self.c.ndb.combat_target = m
        self.c.ndb.engaged_mobs = [m]
        self.c.move_to(self.chain[1], quiet=True)
        U.tick(self.c, time.time() + 1)
        self.assertEqual(int(golem.db.hp), before)

    def test_other_golem_variants(self):
        self.assertIn("iron golem", U.summon_golem(self.c, "iron"))
        N.release(self.c, "iron golem")
        self.assertIn("blood golem", U.summon_golem(self.c, "blood"))
        N.release(self.c, "blood golem")
        self.corpse()
        self.assertIn("flesh golem", U.summon_golem(self.c, "flesh"))

    def test_witch_synergy_only_while_engaged(self):
        from world import heathen_witch_unraveler as W

        self.c.db.main_guilds = ["Ossuary", "Coven of Mind"]
        self.c.db.necro_lich = True
        m = self.mob()
        self.assertEqual(U.witch_bonus(self.c), 0)
        self.raise_("skeleton")
        self.assertEqual(U.witch_bonus(self.c), 0)
        self.c.ndb.combat_target = m
        self.assertAlmostEqual(U.witch_bonus(self.c), 0.15)
        for kind in ("zombie", "ghoul", "abomination", "mummy"):
            self.raise_(kind)
        self.assertAlmostEqual(U.witch_bonus(self.c), 0.40)
        with mock.patch("world.spells._hit", return_value=False) as hit, \
                mock.patch.object(W, "_engage"):
            W.deal(self.c, m, 100, "evil eye")
            witch = hit.call_args[0][2]
            W.deal(self.c, m, 100, "pierce thought")
            other = hit.call_args[0][2]
        expected = round(100 * N.spell_power_mult(self.c) * 1.4)
        self.assertEqual(witch, expected)
        self.assertEqual(other, 100)
        self.assertIn("Witch synergy", N.minions_text(self.c))
        self.c.db.main_guilds = ["Ossuary"]
        self.assertEqual(U.witch_bonus(self.c), 0)

    def test_training_is_most_expensive(self):
        from world import guild_menu as GM, guild_trees_200 as T, prestige as P

        necro_level = GM.guild_level_price(self.c, "Ossuary", 10)
        other = GM.guild_level_price(self.c, "Coven of Mind", 10)
        self.assertAlmostEqual(necro_level / other, 1.75, delta=0.02)
        n = P.step_cost_5pct(20, ability="animate dead", char=self.c)
        self.c.db.char_class = "Ironbound"
        self.c.db.main_guilds = ["Ironbound"]
        self.c.db.main_guild_levels = {"Ironbound": 20}
        f = P.step_cost_5pct(20, ability="animate dead", char=self.c)
        self.assertAlmostEqual(n / float(f), 1.75, delta=0.02)

        first = T.tree_total_xp("necromancer", 1)["total_xp"]
        others = [T.tree_total_xp(k, 1)["total_xp"] for k, t in T.TREES_200.items()
                  if k not in ("necromancer", "omega_sorcerer")]
        self.assertGreater(first, max(others))
        self.assertLess(first, 2_000_000_000)
        self.assertAlmostEqual(T.tree_total_xp("necromancer", 2)["total_xp"] / float(first), 10, delta=0.01)

    def test_dragon_forms_cannot_party(self):
        from world import party_system as PS, party_social, party_xp, extreme_classes

        d = self.char2
        d.db.char_class = "Shapeshifter"
        d.db.main_guilds = ["Shapeshifter"]
        d.db.level = 100
        p, msg = PS.create_party(self.c, "dragon test")
        self.assertIsNotNone(p, msg)

        extreme_classes.enter_dragon_form(d)
        self.assertIsNone(PS.create_party(d)[0])
        ok, msg = PS.invite(self.c, d)
        self.assertFalse(ok)
        self.assertIn("dragon", msg)
        ok, msg = PS.join_party(d, self.c.key)
        self.assertFalse(ok)
        self.assertEqual(msg, PS.DRAGON_PARTY_LINE)
        self.assertEqual(party_social.follow(d, "leader"), (False, PS.DRAGON_PARTY_LINE))

        m = self.mob()
        d.move_to(self.c.location, quiet=True)
        d.ndb.combat_target = m
        self.c.ndb.combat_target = m
        dx = int(d.db.xp or 0)
        self.assertEqual(party_xp.share_kill_xp(d, m, 100), 100)
        self.assertEqual(party_xp.share_kill_xp(self.c, m, 100), 100)
        self.assertEqual(int(d.db.xp or 0), dx)

        extreme_classes.leave_dragon_form(d)
        self.assertTrue(PS.join_party(d, self.c.key)[0])
        # Shifting into the Shapeshifter dragon form removes the player from the party.
        d.db.druid_form = "dragon"
        extreme_classes.enter_dragon_form(d)
        self.assertIsNone(PS.party_of(d))
        self.assertEqual(extreme_classes.dragon_xp_multiplier(d), 0.28)
        d.db.druid_form = None
        extreme_classes.leave_dragon_form(d)
        self.assertEqual(extreme_classes.dragon_xp_multiplier(self.c), 1.0)

    def test_benchmark_sustained_damage(self):
        from world import spells as S, guilds as G, guild_menu as GM, prestige as P
        from world import heathen_witch_unraveler as W, extreme_classes

        c = self.c
        rounds = 40
        normal = self.mob(hp=10 ** 9)
        boss = self.mob(hp=10 ** 9, xp=20_000_000)

        def setup(guild):
            c.db.char_class = guild
            c.db.main_guilds = [guild]
            c.db.sub_guilds = []
            c.db.main_guild_levels = {guild: 20}
            c.db.guild_level = 20
            c.db.level = 100
            c.db.max_hp = 1000
            c.db.hp = 1000
            c.db.max_sp = S.max_sp_for_level(100)
            c.db.sp = c.db.max_sp
            c.db.necro_lich = False
            c.db.dragon_form = False
            c.db.active_form = None
            c.db.druid_form = None
            c.db.v5_form = None
            unlocked = [ab for ab, req in GM.guild_abilities(guild) if req <= 20]
            GM.mark_learned(c, guild, unlocked)
            for ab in unlocked:
                GM.set_mastery(c, ab, 95)

        def best_spell(guild):
            cands = []
            for ab, req in GM.guild_abilities(guild):
                spec = S.SPELLS.get(ab)
                if spec and spec.get("kind") == "attack" and "low" in spec and "high" in spec:
                    cands.append(ab)
            if not cands:
                cands = ["magic blast"]
            return max(cands, key=lambda ab: S._scaled(
                c, (S.SPELLS[ab]["low"] + S.SPELLS[ab]["high"]) / 2.0 + 1.5 * 100, ab))

        def spell_avg(key):
            spec = S.SPELLS[key]
            vals = [S._scaled(c, S._spell_damage(c, spec["low"], spec["high"]), key) for _ in range(rounds)]
            return sum(vals) / float(len(vals))

        def sustain(key):
            """Fraction of rounds a caster can keep casting, including rest after the pool empties."""
            spec = S.SPELLS[key]
            cost = max(1, int(P.spell_cost(c, key, spec.get("cost", 1))))
            pool = int(c.db.max_sp)
            casts = max(1, pool // cost)
            c.db.posture = "resting"
            c.db.sp = 0
            c.ndb.combat_target = None
            c.ndb.last_combat_time = None
            t = time.time() + 1000
            rest = 0
            while int(c.db.sp or 0) < pool and rest < 3000:
                rest += 25
                S.regen_sp_one(c, now=t + rest)
            c.db.posture = "standing"
            c.db.sp = pool
            fight = casts * combat.ROUND_SECONDS
            return fight / float(fight + rest), rest

        def physical(target):
            total = 0
            for _ in range(rounds):
                target.db.hp = 10 ** 9
                target.db.max_hp = 10 ** 9
                combat._player_attacks(c, target, combat.settings(c))
                total += 10 ** 9 - int(target.db.hp)
            return total / float(rounds)

        results = {}
        burst = {}
        rests = {}
        for guild in ("Arcane Evoker", "Stormbinder"):
            setup(guild)
            key = best_spell(guild)
            avg = spell_avg(key)
            frac, rest = sustain(key)
            burst[guild] = avg
            results[guild] = avg * frac
            rests[guild] = rest

        from world.benchmark_arena import average_weapon_bonus_for_level

        weapon = create_object("typeclasses.items.GameItem", key="benchmark sword", location=c)
        weapon.db.category = "weapon"
        weapon.db.slot = "weapon"
        weapon.db.weapon_family = "sword"
        weapon.db.weapon_type = "sword"
        weapon.db.damage_type = "slash"
        weapon.db.damage_bonus = average_weapon_bonus_for_level(100)
        weapon.db.stats = {}
        weapon.db.wielded = True
        for guild in ("Ironbound", "Ashen Fist"):
            setup(guild)
            for passive in ("attack", "double hit", "multi hit"):
                GM.set_mastery(c, passive, 95)
            results[guild] = burst[guild] = physical(normal)

        setup("Shapeshifter")
        for passive in ("attack", "double hit", "multi hit"):
            GM.set_mastery(c, passive, 95)
        weapon.delete()
        c.db.druid_form = "dragon"
        c.db.v5_form = "dragon"
        extreme_classes.enter_dragon_form(c)
        results["Dragon"] = burst["Dragon"] = physical(normal)
        dragon_boss = physical(boss)
        c.db.druid_form = None
        c.db.v5_form = None
        extreme_classes.leave_dragon_form(c)

        setup("Ossuary")
        c.db.necro_lich = True
        nkey = best_spell("Ossuary")
        nfrac, nrest = sustain(nkey)
        c.ndb.combat_target = normal

        def minion_total():
            total = 0
            count = max(1, U._rate_count(N.records(c)))
            recs = {r["obj_id"]: r for r in N.records(c)}
            for _ in range(10):
                for m in N.active_minions(c):
                    total += U.minion_damage(c, m, rec=recs.get(m.id), count=count)
            return total / 10.0

        def necro_score():
            spell = spell_avg(nkey)
            mins = minion_total()
            # Minions keep fighting while the caster withdraws is limited; count
            # personal casting downtime conservatively for both.
            return mins + spell * nfrac, mins + spell

        self.raise_("vampire")
        one = necro_score()
        for kind in ("wraith", "mummy", "bone archer", "abomination"):
            self.raise_(kind)
        self.assertIn("iron golem", U.summon_golem(c, "iron"))
        c.ndb.combat_target = normal
        for m in N.active_minions(c):
            spec = N.MINION_TYPES[m.db.necro_kind]
            for kind in spec["gear"]:
                item = create_object("typeclasses.objects.Object", key="endgame %s" % kind, location=m)
                item.db.category = kind
                if kind == "armor":
                    item.db.slot = "chest"
        horde = necro_score()

        c.db.main_guilds = ["Ossuary", "Coven of Mind"]
        GM.set_mastery(c, "nerves of fire", 95)
        with mock.patch.object(W, "_engage"), mock.patch.object(S, "_hit", side_effect=lambda ch, t, a, s: captured.append(a) or False):
            captured = []
            for _ in range(rounds):
                W.deal(c, normal, W.caster_power(c, "nerves of fire", 20), "nerves of fire")
        witch = sum(captured) / float(len(captured))
        with_witch = max(horde[0], minion_total() + witch * nfrac)
        no_witch_necro = horde

        print("\nNECRO BENCHMARK damage per 3 second round, level 100")
        for k in results:
            print("  %-28s burst %8.1f  sustained %8.1f" % (k, burst[k], results[k]))
        print("  %-28s burst %8.1f  sustained %8.1f" % ("Necromancer, one minion", one[1], one[0]))
        print("  %-28s burst %8.1f  sustained %8.1f" % ("Necromancer, full horde", no_witch_necro[1], no_witch_necro[0]))
        print("  %-28s burst %8.1f  sustained %8.1f" % (
            "Necromancer, horde + Witch", minion_total() + max(witch, spell_avg(nkey)), with_witch))
        print("  Witch nerves of fire: %.1f; Necromancer %s: %.1f; cast fraction %.2f" % (
            witch, nkey, spell_avg(nkey), nfrac))
        print("  %-28s burst %8.1f" % ("Dragon, 20M XP boss", dragon_boss))

        # During minion fights the horde does not need spell points, but upkeep
        # consumes some time. Apply a 10 percent allowance for tending.
        results["Necromancer"] = with_witch * 0.90
        self.assertGreater(horde[0], one[0] * 3)
        for k, v in results.items():
            if k != "Necromancer":
                self.assertGreater(results["Necromancer"], v, (k, results))
        for k in ("Arcane Evoker", "Stormbinder", "Ironbound", "Ashen Fist"):
            self.assertGreater(results["Necromancer"], burst[k], (k, burst))

        recs = {r["obj_id"]: r for r in N.records(c)}
        count = max(1, U._rate_count(N.records(c)))
        necro_boss = max(witch, spell_avg(nkey)) + sum(
            U.minion_damage(c, m, rec=recs.get(m.id), count=count, target=boss)
            for m in N.active_minions(c) for _ in range(10)) / 10.0
        print("  %-28s burst %8.1f" % ("Necromancer, 20M XP boss", necro_boss))
        self.assertGreaterEqual(dragon_boss, necro_boss)
        conservative = with_witch * nfrac
        print("  Necromancer if whole horde rests with him: %.1f" % conservative)
        for k, v in results.items():
            if k != "Necromancer":
                self.assertGreater(conservative, v, (k, results))


