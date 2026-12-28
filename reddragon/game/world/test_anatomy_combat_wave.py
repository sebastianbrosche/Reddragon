"""
Tests for the Monster Anatomy Engine, deadpan snarky combat prose,
possessive vs 'in the' grammar, damage-scaled hit length + crit-above layout,
low-level crit scaling, find weakness + DEX 14 gate, Wildchild guild base XP
costs, weakest-first targeting + kill all, exp command, clean reputation prose,
and ruler voice audit.
"""

import random
import re

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.combat import CmdExp, CmdKill, _find_monster, _room_monsters
from world import (
    anatomy,
    campfire,
    combat,
    combat_prose,
    corpse_ecosystem,
    dm_persona,
    ecosystem,
    prestige,
    weakspots,
)

_ANSI_RE = re.compile(r"\|[a-zA-Z0-9!\*\-\_=\[\]]")


def plain(text):
    return _ANSI_RE.sub("", str(text or ""))


class TestAnatomyAndCombatWave(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.room = create_object("typeclasses.rooms.Room", key="Test Cobble Lane")
        self.hero = create_object("typeclasses.characters.Character", key="PlaybotTester", location=self.room)
        combat.ensure_player_stats(self.hero)
        self.hero.db.race = "goblin"
        self.hero.db.level = 1
        self.hero.db.xp = 100
        self.hero.db.hp = 40
        self.hero.db.max_hp = 60

    def _mob(self, key, level=1, hp=30, short_name=None, monster_id=None, **extra):
        m = create_object("typeclasses.monsters.Monster", key=key, location=self.room)
        m.db.is_monster = True
        m.db.level = level
        m.db.hp = hp
        m.db.max_hp = hp
        m.db.short_name = short_name or key
        if monster_id:
            m.db.monster_id = monster_id
        for k, v in extra.items():
            setattr(m.db, k, v)
        return m

    # ---------------------------------------------------------- 1. Monster Anatomy Engine
    def test_anatomy_archetypes_and_overrides(self):
        goblin = self._mob("cobble goblin")
        rat = self._mob("sewer rat")
        slime = self._mob("green slime")
        spider = self._mob("cave spider")
        viper = self._mob("pit viper")
        crow = self._mob("carrion crow")
        skel = self._mob("skeletal guard")
        ghost = self._mob("restless wraith")
        golem = self._mob("iron golem")

        self.assertEqual(anatomy.archetype_for(goblin), "humanoid")
        self.assertEqual(anatomy.archetype_for(rat), "quadruped")
        self.assertEqual(anatomy.archetype_for(slime), "amorphous")
        self.assertEqual(anatomy.archetype_for(spider), "arachnid")
        self.assertEqual(anatomy.archetype_for(viper), "serpent")
        self.assertEqual(anatomy.archetype_for(crow), "avian")
        self.assertEqual(anatomy.archetype_for(skel), "skeletal")
        self.assertEqual(anatomy.archetype_for(ghost), "spectral")
        self.assertEqual(anatomy.archetype_for(golem), "construct")

        # Per-monster override
        goblin.db.anatomy_profile = "construct"
        self.assertEqual(anatomy.archetype_for(goblin), "construct")
        goblin.db.anatomy_parts = ("brass jaw",)
        self.assertEqual(anatomy.body_parts_for(goblin), ("brass jaw",))

        # Amorphous has NO humanoid limbs and produces deadpan confused hit phrases
        self.assertEqual(anatomy.body_parts_for(slime), ())
        self.assertEqual(anatomy.pick_body_part(slime), "")
        am_hit = combat_prose.format_hit_phrase("You", "slash", "slime", "__amorphous__", target=slime, rng=random.Random(1))
        self.assertIn("slime", am_hit)
        for bad in ("thigh", "ribs", "shoulder", "shin"):
            self.assertNotIn(bad, am_hit)

    def test_anatomy_dodges_fit_36_cols_and_never_split_typo(self):
        samples = [
            self._mob("goblin"), self._mob("rat"), self._mob("slime"),
            self._mob("spider"), self._mob("viper"), self._mob("crow"),
            self._mob("skeleton"), self._mob("wraith"), self._mob("golem"),
        ]
        for mob in samples:
            for p_tmpl, _ in anatomy.dodge_lines_for(mob):
                self.assertNotIn("splits and dodges", p_tmpl)
            for seed in range(12):
                p_line, r_line = anatomy.format_monster_dodge(mob, attacker_name="Kaelen", rng=random.Random(seed))
                self.assertLessEqual(len(p_line), 36, p_line)
                self.assertLessEqual(len(r_line), 36, r_line)

    def test_slime_corpse_eat_has_no_liver_or_heart(self):
        corpse = create_object("typeclasses.objects.Object", key="corpse of a green slime", location=self.room)
        corpse.db.is_corpse = True
        corpse.db.mob_level = 1
        corpse.db.species = "slime"
        ok, msg = corpse_ecosystem.eat_corpse(self.hero, corpse, rng=random.Random(7))
        self.assertTrue(ok)
        txt = plain(msg).lower()
        self.assertNotIn("liver", txt)
        self.assertNotIn("heart", txt.replace("no heart", ""))
        self.assertTrue(any(w in txt for w in ("gelatin", "jelly", "glob", "wobbly", "mass")))

    # ---------------------------------------------------------- 2. Deadpan snarky misses
    def test_deadpan_misses_pool_size_and_context_jabs(self):
        self.assertGreaterEqual(len(combat_prose.QUIRKY_MISSES), 25)
        rat = self._mob("sewer rat")
        # Zero em/en dashes and every row <= 36 cols
        for p, r in combat_prose.QUIRKY_MISSES + combat_prose.EXTENDED_MISSES + combat_prose.LOW_ATTACK_MISSES + combat_prose.NO_GUILD_MISSES:
            self.assertNotIn("\u2014", p)
            self.assertNotIn("\u2013", p)
            for row in p.format(A="You", D="goblin").split("\n"):
                self.assertLessEqual(len(row), 36, row)
        # Guildless untrained player sees guild/train jabs in rotation
        seen = set()
        for seed in range(60):
            p, _ = combat_prose.format_player_miss(rat, attacker_name="PlaybotTester", rng=random.Random(seed), char=self.hero)
            seen.add(p)
        self.assertTrue(any("Join a guild, FFS." in s for s in seen))
        self.assertTrue(any("train" in s.lower() for s in seen))
        # Trained guild veteran does NOT get 'Join a guild, FFS.'
        self.hero.db.char_class = "Ironbound"
        self.hero.db.skills = {"attack": 60}
        vet_seen = {
            combat_prose.format_player_miss(rat, attacker_name="PlaybotTester", rng=random.Random(seed), char=self.hero)[0]
            for seed in range(50)
        }
        self.assertFalse(any("guild" in s.lower() for s in vet_seen))

    # ---------------------------------------------------------- 3. Possessive vs 'in the' grammar
    def test_possessive_vs_in_the_verb_grammar(self):
        for v in ("dissect", "cleave", "shred", "mangle", "maul", "crush", "rend",
                  "sunder", "flay", "slice", "fillet", "hew", "shear", "hack",
                  "carve", "nick", "gash", "rake", "rip", "split", "bruise", "batter"):
            phrase = combat_prose.format_hit_phrase("You", v, "rat", "shoulder")
            self.assertEqual(phrase, "You %s rat's shoulder." % v, phrase)
            self.assertNotIn(" in the ", phrase)
        for v in ("stab", "strike", "jab", "punch", "kick", "hit", "poke", "whack", "smack", "wallop"):
            phrase = combat_prose.format_hit_phrase("You", v, "rat", "flank")
            self.assertEqual(phrase, "You %s rat in the flank." % v, phrase)

    # ---------------------------------------------------------- 4. Damage-scaled length & crit-above
    def test_damage_scaled_hit_length_and_crit_above_layout(self):
        s = {"number": True, "percent": True, "crit_report": True}
        # 1-3 dmg hits <= 36 cols and mostly omit body part
        rng = random.Random(42)
        omitted = sum(1 for _ in range(100) if not combat_prose.should_include_part(2, rng=rng))
        self.assertGreaterEqual(omitted, 65)
        low_line = plain(combat._hit_line("You", "goblin", "nick", "shoulder", 2, 30, s, False))
        self.assertLessEqual(len(low_line), 36, low_line)
        mid_line = plain(combat._hit_line("You", "rat", "slash", "flank", 5, 30, s, False))
        self.assertLessEqual(len(mid_line), 36, mid_line)
        high_line = plain(combat._hit_line("You", "goblin", "cleave", "shoulder", 12, 30, s, False))
        self.assertLessEqual(len(high_line), 72, high_line)
        # Critical hit announcement MUST be on its own line ABOVE the hit line
        crit_out = plain(combat._hit_line("You", "rat", "cleave", "flank", 12, 30, s, True))
        rows = crit_out.split("\n")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], "You score a CRITICAL hit!")
        self.assertNotIn("CRITICAL", rows[1])
        self.assertLessEqual(len(rows[1]), 72)

    # ---------------------------------------------------------- 5. Low-level crit & damage scaling
    def test_level_1_maxed_attack_crit_stays_realistic(self):
        self.hero.db.level = 1
        self.hero.db.skills = {"attack": 100}
        self.hero.db.stats = {"STR": 14, "DEX": 12, "CON": 12, "INT": 10, "WIS": 10, "CHA": 10}
        sword = create_object("typeclasses.objects.Object", key="starter sword", location=self.hero)
        sword.db.wielded = True
        sword.db.damage_bonus = 3
        mob = self._mob("cobble goblin", level=1, hp=200)
        # Run 30 rounds forcing crits via monkeypatch
        orig_rand = combat.random.random
        combat.random.random = lambda: 0.001  # misses? wait: use 0.5 for hit, then crit check
        # Better: test damage math directly via _player_attacks with controlled RNG
        seq = iter([0.5, 0.01] * 20)  # 0.5 passes miss/dodge, 0.01 triggers crit
        combat.random.random = lambda: next(seq, 0.5)
        try:
            max_seen = 0
            for _ in range(15):
                before = int(mob.db.hp)
                combat._player_attacks(self.hero, mob, combat.settings(self.hero))
                dealt = before - int(mob.db.hp)
                if dealt > max_seen:
                    max_seen = dealt
            self.assertGreaterEqual(max_seen, 6)
            self.assertLessEqual(max_seen, 20, "Level 1 crit too high: %d" % max_seen)
        finally:
            combat.random.random = orig_rand

    # ---------------------------------------------------------- 6. Weak-spot hints & target gate
    def test_weakspot_hint_suppressed_and_target_gated(self):
        rat = self._mob("sewer rat")
        # Untrained Level 1 gets NO weak-spot hint
        hint = combat_prose.vulnerability_hint(rat, 15, category="bladed", part="ribs", rng=random.Random(1), char=self.hero)
        self.assertEqual(hint, "")
        # Untrained cannot call shots
        ok, msg = weakspots.set_aim(self.hero, "throat")
        self.assertFalse(ok)
        self.assertIn("find weakness", msg.lower())
        # Trained but low DEX (< 14) still refused
        self.hero.db.skills = {"find weakness": 25}
        self.hero.db.stats = {"STR": 10, "DEX": 11, "CON": 10, "INT": 10, "WIS": 10, "CHA": 10}
        ok2, msg2 = weakspots.set_aim(self.hero, "throat")
        self.assertFalse(ok2)
        self.assertIn("14", msg2)
        # Trained AND DEX >= 14 succeeds AND sees weak-spot hints
        self.hero.db.stats["DEX"] = 15
        ok3, _ = weakspots.set_aim(self.hero, "throat")
        self.assertTrue(ok3)
        self.assertEqual(weakspots.get_aim(self.hero), "throat")

    # ---------------------------------------------------------- 7. Exact Wildchild base XP costs
    def test_wildchild_base_xp_costs_mapped(self):
        self.assertEqual(prestige.ability_base_xp("attack"), 28)
        self.assertEqual(prestige.ability_base_xp("parry"), 32)
        self.assertEqual(prestige.ability_base_xp("dodge"), 30)
        self.assertEqual(prestige.ability_base_xp("arcane light"), 24)
        self.assertEqual(prestige.ability_base_xp("sanctify"), 38)
        self.assertEqual(prestige.ability_base_xp("mace mastery"), 48)
        self.assertGreater(prestige.full_cost("fire wave"), prestige.full_cost("attack") * 2)
        self.assertGreater(prestige.full_cost("dawn judgment"), prestige.full_cost("fire wave"))

    # ---------------------------------------------------------- 8. Weakest-first & kill all
    def test_weakest_first_sorting_and_kill_all(self):
        relentless = self._mob("relentless cobble goblin", level=8, hp=90)
        veteran = self._mob("veteran cobble goblin", level=5, hp=60)
        seasoned = self._mob("seasoned cobble goblin", level=3, hp=40)
        normal = self._mob("cobble goblin", level=1, hp=20)
        keeper = self._mob("Guildmaster Maren", level=20, hp=500, is_guildmaster=True)

        # Plain 'goblin' MUST pick normal first
        target, err = _find_monster(self.hero, "goblin")
        self.assertIsNone(err)
        self.assertEqual(target, normal)

        # Explicit 'veteran goblin' still picks veteran
        v_target, v_err = _find_monster(self.hero, "veteran goblin")
        self.assertIsNone(v_err)
        self.assertEqual(v_target, veteran)

        # 'kill all' engages all 4 attackable goblins weakest-first and skips peaceful guildmaster
        sent = []
        self.hero.msg = lambda text="", **kw: sent.append(str(text))
        cmd = CmdKill()
        cmd.caller = self.hero
        cmd.args = "all"
        cmd.func()
        self.assertEqual(self.hero.ndb.combat_target, normal)
        queue = list(self.hero.ndb.combat_queue or [])
        self.assertEqual(queue, [seasoned, veteran, relentless])
        self.assertNotIn(keeper, queue)
        combat.stop_combat(self.hero)

    # ---------------------------------------------------------- 9. exp command & clean rep prose
    def test_exp_command_and_clean_reputation_prose(self):
        sent = []
        self.hero.msg = lambda text="", **kw: sent.append(str(text))
        cmd = CmdExp()
        cmd.caller = self.hero
        cmd.args = ""
        cmd.func()
        out = plain(sent[-1])
        self.assertIn("Level: 1", out)
        self.assertIn("XP: 100", out)
        for line in out.split("\n"):
            self.assertLessEqual(len(line), 36, line)

        # Clean reputation prose: NO raw '(rep -48)' or '(-48)'
        self.hero.db.soul = 0
        sent.clear()
        ecosystem.shift_soul(self.hero, -48, reason="slaying a street dog")
        self.assertEqual(ecosystem.soul_text(self.hero), "Tainted")
        self.assertEqual(ecosystem.reputation_prose(self.hero), "Your reputation is tainted.")
        msg = plain(sent[-1])
        self.assertIn("Your soul feels heavy.", msg)
        self.assertIn("Your reputation is tainted.", msg)
        self.assertNotIn("-48", msg)
        self.assertNotIn("(rep", msg)

    # ---------------------------------------------------------- 10. Ruler voice audit
    def test_ruler_voice_zero_em_en_dashes(self):
        for k, v in campfire.RULER_WHIM_LINES.items():
            self.assertNotIn("\u2014", v, k)
            self.assertNotIn("\u2013", v, k)
            self.assertLessEqual(len(v), 36, v)
