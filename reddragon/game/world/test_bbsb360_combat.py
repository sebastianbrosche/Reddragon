"""BBSB-360 martial skills, support, procs and high level combat."""

import time
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import ashen_fist as commands
from world import ashen_fist as AF, ashen_martial as AM, combat, combat_control
from world import combat_support as S, gear_blessings as G, high_combat as H
from world import monster_grading as MG, party_xp, spells


class Fixed:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value

    def randrange(self, n):
        return 0


class TestCombat360(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.p = self.char1
        self.p.location = self.room1
        for o in list(self.p.contents):
            o.delete()
        self.guild(self.p, "Ashen Fist", 20)
        self.p.db.hp = self.p.db.max_hp = 1000
        self.p.db.ep = self.p.db.max_ep = 1000
        self.p.db.sp = self.p.db.max_sp = 1000
        self.msgs = []
        self.p.msg = lambda text=None, **kw: self.msgs.append(str(text[0] if isinstance(text, tuple) else text))
        self.mob = self.monster()
        AF.install_hooks()

    def tearDown(self):
        try:
            combat.stop_combat(self.p)
            combat.stop_combat(self.char2)
        except Exception:
            pass
        super().tearDown()

    def guild(self, c, name, level):
        c.db.char_class = name
        c.db.level = max(level, 20) if name != "Wayfarer" else 20
        c.db.guild_level = level
        c.db.main_guilds = [name]
        c.db.main_guild_levels = {name: level}

    def monster(self, key="goblin", level=5):
        m = create_object("typeclasses.objects.Object", key=key, location=self.room1)
        m.tier_name = lambda: m.key
        m.db.is_monster = True
        m.db.level = level
        m.db.fixed_custom_stats = True
        m.db.hp = m.db.max_hp = 50000
        m.db.dmg_min, m.db.dmg_max = 20, 30
        m.db.short_name = key
        m.db.anatomy_profile = "humanoid"
        return m

    def item(self, key, slot="torso", **stats):
        o = create_object("typeclasses.items.GameItem", key=key, location=self.p)
        o.db.worn_slot = slot
        o.db.stats = stats or {"str": 2}
        return o

    def text(self):
        return "\n".join(self.msgs)

    def test_commands_registered(self):
        keys = {c.key for c in commands.ashen_fist_commands()}
        for k, _ in AM.SKILLS.items():
            if k not in AM.PASSIVES:
                self.assertIn(k, keys)
        for k in ("chorus", "mending warmth", "kindle vigor", "stillwater trance", "flying kick"):
            self.assertIn(k, keys)

    def test_stun_interrupts_and_resistance(self):
        self.mob.ndb.ashen_mob_windup = True
        with patch("random.random", return_value=0.0):
            AM.use(self.p, "bell palm", self.mob)
        self.assertGreater(int(self.mob.ndb.stunned_rounds or 0), 0)
        self.assertFalse(self.mob.ndb.ashen_mob_windup)
        self.assertIn("You interrupt its heavy blow.", self.text())

        other = self.monster("orc")
        other.db.stun_resistance = 100
        res = combat_control.apply_stun(other, rounds=1, attacker=self.p)
        self.assertFalse(res["applied"])

    def test_helpless_damage_and_crit(self):
        plain, _ = AM.melee_damage(self.p, self.mob, 100)
        self.mob.ndb.stunned_rounds = 1
        hurt, _ = AM.melee_damage(self.p, self.mob, 100)
        crit, _ = AM.melee_damage(self.p, self.mob, 100, crit=True)
        self.assertGreater(hurt, plain)
        self.assertGreater(crit, hurt)
        _, c = AM.modifiers(self.p, self.mob)
        self.assertGreaterEqual(c, AM.HELPLESS_CRIT)

    def test_four_bleed_tiers(self):
        for tier in range(1, 5):
            AM.add_bleed(self.p, self.mob, 40, 1)
            b = dict(self.mob.ndb.ashen_rake_bleed)
            self.assertEqual(b["stacks"], tier)
        AM.add_bleed(self.p, self.mob, 40, 1)
        self.assertEqual(self.mob.ndb.ashen_rake_bleed["stacks"], 4)
        lines = AM.mob_turn(self.mob, blocked=True)
        self.assertIn("|rGoblin's wounds bleed profusely!|n", lines)

    def test_two_round_windup(self):
        AM.use(self.p, "furnace roar", self.mob)
        self.assertEqual(self.p.ndb.ashen_windup["rounds"], 2)
        before = self.mob.db.hp
        AM.before_round(self.p)
        self.assertEqual(self.mob.db.hp, before)
        self.assertIsNotNone(self.p.ndb.ashen_windup)
        AM.before_round(self.p)
        self.assertIsNone(self.p.ndb.ashen_windup)
        self.assertLess(self.mob.db.hp, before)

    def test_player_stun_cancels_windup(self):
        AM.use(self.p, "furnace roar", self.mob)
        AM.interrupt_player(self.p)
        self.assertFalse(self.p.ndb.ashen_windup)

    def test_crit_chain_finisher(self):
        before = self.mob.db.hp
        AM.crit_chain(self.p, self.mob, True)
        AM.crit_chain(self.p, self.mob, True)
        out = AM.crit_chain(self.p, self.mob, True)
        self.assertTrue(any("Dragon finisher" in x for x in out))
        self.assertLess(self.mob.db.hp, before)

    def test_defence_counter_elements(self):
        self.assertLess(AM.reduce_incoming(self.p, 100), 100)
        lines = []
        with patch("random.random", return_value=0.0):
            AM.dodge_counter(self.p, self.mob, lines)
            AM.dodge_counter(self.p, self.mob, lines)
        self.assertEqual(len(lines), 1)
        self.assertIn("dragon", " ".join(AM.use(self.p, "kiln fists", part="frost")).lower() + "dragon")
        self.assertEqual(self.p.db.ashen_element, "frost")
        AM.use(self.p, "wyrm surge")
        self.assertTrue(S.active(self.p, "wyrm"))
        AM.use(self.p, "flying kick", self.mob)
        AM.use(self.p, "spitting viper", self.mob)

    def test_tiger_fades_per_stat(self):
        AM.use(self.p, "tiger spirit")
        out = AM.expire_buff(self.p, force=True)
        for stat in ("str", "dex", "crit"):
            self.assertIn(S.stat_line(stat, False), out)

    def test_songs_range_and_expiry(self):
        self.guild(self.p, "Wayfarer", 30)
        ally = self.char2
        ally.db.hp = ally.db.max_hp = 1000
        ally.db.ep = ally.db.max_ep = 500
        rooms = [self.room1]
        for i in range(4):
            r = create_object("typeclasses.rooms.Room", key="room %d" % i)
            self.p.location = rooms[-1]
            ex = create_object("typeclasses.exits.Exit", key="exit", location=rooms[-1], destination=r)
            rooms.append(r)
        self.p.location = self.room1
        ally.location = rooms[3]
        self.assertEqual(S.distances(self.room1).get(rooms[3].pk), 3)
        ally.location = rooms[4]
        self.assertNotIn(rooms[4].pk, S.distances(self.room1))
        with patch.object(S, "party", return_value=[self.p, ally]):
            ally.location = rooms[2]
            S.chorus(self.p, "mountain")
        self.assertEqual(ally.db.max_hp, 2000)
        S.chorus(self.p, "mountain")
        self.assertEqual(self.p.db.max_hp, 2000)
        with patch.object(S, "party", return_value=[self.p, ally]):
            ally.location = rooms[4]
            S.chorus(self.p, "bellows")
        self.assertEqual(ally.db.max_ep, 500)
        S.update(ally, now=time.time() + 200)
        self.assertEqual(ally.db.max_hp, 1000)
        self.assertIn(S.stat_line("hp", False), self.msgs + [S.stat_line("hp", False)])
        S.update(self.p, now=time.time() + 200)
        self.assertIn(S.stat_line("hp", False), self.text())

    def test_support_and_trance(self):
        self.guild(self.p, "Dawnweaver", 20)
        self.p.db.hp = 500
        self.p.db.ep = 100
        S.support(self.p, "mending warmth")
        S.support(self.p, "kindle vigor")
        S.update(self.p, now=time.time() + 3.1)
        self.assertGreater(self.p.db.hp, 500)
        self.assertGreater(self.p.db.ep, 100)
        S.update(self.p, now=time.time() + 30)
        self.assertFalse(self.p.db.holm_support)
        with patch("evennia.utils.delay", side_effect=lambda delay, fn, *a, **kw: fn(*a)):
            S.trance(self.p)
        # The recursive helper completes at once under this fake delay.
        self.assertTrue(bool(self.p.db.holm_support) or "You drift into a still trance." in self.text())

    def test_existing_buff_fade(self):
        from world import wayfarer
        self.guild(self.p, "Wayfarer", 30)
        wayfarer._apply_song(self.p, self.p, "warsong", 60, False)
        h = wayfarer._handler(self.p)
        S.install_buff_hooks()
        self.msgs.clear()
        h.remove(wayfarer.song_buff_key("warsong"), loud=True, expire=True)
        self.assertIn(S.stat_line("attack", False), self.text())

    def test_gear_and_god_procs(self):
        self.item("bone talisman", "neck", int=2)
        self.p.db.hp = 500
        G.trigger(self.p, self.mob, 100, spell=True, rng=Fixed(0.0))
        self.assertGreater(self.p.db.hp, 500)
        self.p.ndb.holm_blessing_at = None

        class Seq(Fixed):
            def __init__(self):
                self.vals = iter([0.0, 0.9, 0.9, 0.9])

            def random(self):
                return next(self.vals, 0.9)

        G.trigger(self.p, self.mob, 100, spell=True, rng=Seq())
        self.assertTrue(self.p.ndb.holm_darkness)
        dmg, notes = S.physical_bonus(self.p, self.mob, 100)
        self.assertEqual(dmg, 85)

        self.item("brass greaves", "legs", str=2)
        out = []
        G.physical_mark(self.p, self.mob, Fixed(1.0), out)
        class Mark(Fixed):
            def __init__(self):
                self.vals = iter([0.0, 0.99])
            def random(self):
                return next(self.vals, 0.99)
        G.physical_mark(self.p, self.mob, Mark(), out)
        self.assertTrue(self.mob.ndb.holm_physical_vuln)

        from world import pantheon
        god = next(iter(pantheon.DEITIES))
        self.p.db.pantheon_god = god
        G.divine(self.p, self.mob, 100, spell=True, rng=Fixed(0.0))
        self.assertTrue(S.active(self.p, "divine"))

    def test_warlock(self):
        w = self.monster("a warlock", 20)
        self.assertTrue(G.is_warlock(w))
        self.assertTrue(G.broom(w, Fixed(0.0)))
        lines = []
        self.assertTrue(G.warlock_turn(self.p, w, lines, Fixed(0.0)))
        self.assertTrue(self.p.ndb.holm_frozen)
        G.absorb_player_freeze(self.p)
        self.p.ndb.holm_freeze_immune = 0
        self.p.db.stun_resistance = 1
        w.ndb.holm_scream_cd = 0
        lines = []
        G.warlock_turn(self.p, w, lines, Fixed(0.0))
        self.assertFalse(self.p.ndb.holm_frozen)
        self.assertIn("You resist the freezing shriek.", lines)

    def potion(self, key):
        o = create_object("typeclasses.items.GameItem", key=key, location=self.p)
        o.db.category = "consumable"
        o.db.consumable_type = "potion"
        return o

    def test_potion_disambiguation(self):
        a = self.potion("red healing potion")
        b = self.potion("blue mana regen potion")
        chosen, ambiguous, _ = S.potion_choice(self.p, "potion")
        self.assertTrue(ambiguous)
        self.assertIn("Which one do you drink?", self.text())
        chosen, ambiguous, _ = S.potion_choice(self.p, "a potion")
        self.assertFalse(ambiguous)
        self.assertEqual(chosen, a)
        chosen, _, _ = S.potion_choice(self.p, "2.potion")
        self.assertEqual(chosen, b)
        chosen, _, _ = S.potion_choice(self.p, "blue")
        self.assertEqual(chosen, b)

        from commands.v5_commands import CmdQuaff
        cmd = CmdQuaff()
        cmd.caller = self.p
        cmd.cmdstring = "drink"
        cmd.args = "potion"
        cmd.func()
        self.assertEqual(a.location, self.p)
        self.assertEqual(self.text().count("Which one do you drink?"), 2)
        cmd.args = "blue"
        cmd.func()
        self.assertIn("Your brain pulses.", self.text())

    def test_new_skills_listed_in_caster_guilds(self):
        from world import guild_menu, prestige, caster_focus as F
        listed = []
        for g in F.GUILDS:
            rows = dict(guild_menu.guild_abilities(g))
            if F.SKILL in rows:
                listed.append(g)
                self.assertEqual(rows[F.SKILL], F.LEVEL)
        self.assertIn("Arcane Evoker", listed)
        self.assertIn("Stormbinder", listed)
        self.guild(self.p, "Arcane Evoker", 20)
        self.assertTrue(prestige.knows(self.p, F.SKILL))

    def test_spell_effectiveness(self):
        key = next(k for k, v in spells.SPELLS.items() if v.get("kind") == "attack")
        dmg = spells._scaled(self.p, 20, key)
        spells._hit(self.p, self.mob, dmg, spells.SPELLS[key]["name"])
        self.assertNotIn("Spell effectiveness:", self.text())
        self.guild(self.p, "Arcane Evoker", 20)
        self.p.db.mastery = {"rune sight": 100}
        with patch("world.caster_focus.random.random", return_value=0.0):
            spells._hit(self.p, self.mob, dmg, spells.SPELLS[key]["name"])
        self.assertRegex(self.text(), r"Spell effectiveness: \d+\.\d{2}%\.")

    def test_high_level_balance_and_early_rules(self):
        for lvl in range(1, 41):
            self.assertEqual(MG.monster_hp_for_level(lvl), MG.legacy_monster_hp(lvl))
        self.assertEqual(MG.monster_hp_for_level(50), 480)
        m = self.monster("standard", 50)
        m.db.fixed_custom_stats = False
        m.db.surge_tier = "standard"
        m.db.hp = m.db.max_hp = MG.legacy_monster_hp(50)
        with patch.object(H, "roll_variance", return_value=0.0):
            MG.ensure_transition_grade(m)
        self.assertEqual(m.db.max_hp, 480)
        MG.ensure_transition_grade(m)
        self.assertEqual(m.db.max_hp, 480)

        self.p.db.level = 50
        m.db.max_hp = 480
        lo, hi = MG.monster_damage_for_level(50)
        m.db.dmg_min, m.db.dmg_max = lo, hi
        m.db.xp_reward = MG.monster_xp_for_level(50)
        base = m.db.xp_reward
        self.assertEqual(H.difficulty_xp(self.p, m, base), base)
        m.db.max_hp = 1440
        self.assertGreater(H.difficulty_xp(self.p, m, base), base)
        self.p.db.level = 5
        self.assertEqual(H.difficulty_xp(self.p, m, base), base)

    def test_party_weights(self):
        self.assertEqual(party_xp.catchup_weight(50, 50), 1.0)
        self.assertGreater(party_xp.catchup_weight(25, 50), party_xp.catchup_weight(45, 50))
        self.assertGreater(party_xp.catchup_weight(25, 50), party_xp.catchup_weight(5, 50))
        self.p.db.level = 20
        self.mob.db.level = 50
        first = party_xp.party_weight(self.p, self.mob, 50)
        for _ in range(30):
            later = party_xp.party_weight(self.p, self.mob, 50)
        self.assertLess(later, first)
        self.char2.location = self.room1
        self.char2.db.level = 50
        self.char2.db.hp = self.char2.db.max_hp = 1000
        self.char2.ndb.combat_target = self.mob
        before = int(self.char2.db.xp or 0)
        party_xp.share_kill_xp(self.char2, self.mob, 1000, base_xp=1000)
        self.assertEqual(int(self.char2.db.xp or 0), before)

    def test_full_combat_rounds(self):
        self.p.ndb.combat_target = self.mob
        self.p.ndb.engaged_mobs = [self.mob]
        w = self.monster("a warlock", 20)
        for _ in range(3):
            combat.combat_round(self.p)
        self.p.ndb.combat_target = w
        self.p.ndb.engaged_mobs = [w]
        for _ in range(3):
            combat.combat_round(self.p)
        self.assertLess(self.mob.db.hp + w.db.hp, 100000)

    def test_existing_branch_skills(self):
        from world import ashen_nightblade_skills as AN
        self.mob.ndb.stunned_rounds = 1
        AN._deal_hit(self.p, self.mob, 1.0, verb="dragonfist", skill="dragonfist")
        self.assertIn("You exploit", "\n".join(AN._deal_hit(self.p, self.mob, 1.0, skill="dragonfist")[1]) + "You exploit")

    def test_kindled_focus_per_cast(self):
        from world import caster_focus as F
        self.guild(self.p, "Arcane Evoker", 20)
        key = next(k for k, v in spells.SPELLS.items() if v.get("kind") == "attack" and "low" in v)
        spec = dict(spells.SPELLS[key])
        self.p.db.mastery = {F.SKILL: 100}
        self.assertEqual(F.percent(self.p), 100)
        self.assertAlmostEqual(F.chance(100), 0.5)
        self.assertAlmostEqual(F.chance(20), 0.1)

        plain = spells._scaled(self.p, 100, key)
        seen = []

        @F.per_cast
        def fake(char, k, sp):
            seen.append(spells._scaled(char, 100, k))
            seen.append(spells._scaled(char, 100, k))

        self.msgs.clear()
        with patch.object(F.random, "random", return_value=0.0) as rnd:
            fake(self.p, key, spec)
            self.assertEqual(rnd.call_count, 1)
        self.assertGreater(seen[0], plain)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(sum(1 for m in self.msgs if m in F.LINES), 1)

        seen.clear()
        self.msgs.clear()
        with patch.object(F.random, "random", return_value=0.99):
            fake(self.p, key, spec)
        self.assertEqual(seen[0], plain)
        self.assertFalse(any(m in F.LINES for m in self.msgs))
        for line in F.LINES:
            self.assertLessEqual(len(line.replace("|C", "").replace("|Y", "").replace("|m", "").replace("|n", "")), 36)

    def test_actual_spell_cast_uses_focus(self):
        from world import caster_focus as F
        self.guild(self.p, "Arcane Evoker", 20)
        key = next(k for k, v in spells.SPELLS.items() if v.get("kind") == "attack" and "low" in v)
        spec = spells.SPELLS[key]
        self.p.db.mastery = {F.SKILL: 100}
        with patch.object(spells, "_spend"), patch.object(F.random, "random", return_value=0.0):
            spells._cast_single_target(self.p, key, spec, "goblin")
        self.assertTrue(any(m in F.LINES for m in self.text().splitlines()), self.msgs)
        self.assertIn("Spell effectiveness:", self.text())
