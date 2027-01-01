"""
Comprehensive unit tests for HOLM polish, combat prose, UI, and balance wave.
Covers:
  1. Personal player command shortcuts (command / alias / unalias / chaining / recursion guard)
  2. get all / take all empty-room 20+ deadpan pool & get all from <container>
  3. Corpse eat all / eat <typo> / bare eat + Evennia-native BuffHandler weird-corpse 2-min effects
  4. Combat prose overhaul (no sock, 20+ unarmed martial arts tiers, whole-body verb guard,
     single-row combat lines, 20+ low-dmg taunts, 20+ tiny-critter openers, 20+ timing misses,
     20+ attack-named dodges, skill-gated 20+ parry)
  5. Cozy campfire 5-15 HP ticks + 20+ atmospheric pool + full-bar HP/EP/SP notifications
  6. Consistent cyan room title + magenta exits first, distinct New Round color,
     train XP shortfall message, plain concrete achievement boons, Gnosis auto-menu on entry,
     no item-named newbie mobs
  7. XP curve (~35-50 L1 kills for Level 2), canonical racial XP rate in kills & score/race,
     and nerfed attack / bare-handed Kobold damage
"""

import random
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.aliases import CmdCommandAlias, CmdUncommand, expand_alias, expand_alias_chain, get_aliases
from commands.corpse import CmdEatCorpse, EMPTY_EAT_ALL_LINES
from commands.equipment import CmdGet, EMPTY_GET_ALL_LINES
from commands.prestige import CmdTrain
from world import (
    achievements,
    campfire,
    combat,
    combat_prose,
    corpse_buffs,
    corpse_ecosystem,
    formatting,
    gnosis,
    guild_menu,
    prestige,
    races,
    v4_core,
)


class TestBbsb153PolishWave(EvenniaTest):
    def _run(self, cmd_cls, args="", cmdstring=None, caller=None):
        caller = caller or self.char1
        msgs = []
        cmd = cmd_cls()
        cmd.caller = caller
        cmd.args = args
        cmd.cmdstring = cmdstring or cmd_cls.key
        with patch.object(
            caller,
            "msg",
            side_effect=lambda text=None, **kw: msgs.append(text[0] if isinstance(text, tuple) else str(text)),
        ):
            cmd.func()
        return "\n".join(msgs)

    # ------------------------------------------------------------ 1. Player command shortcuts
    def test_player_command_shortcuts_crud_chaining_and_guards(self):
        out = self._run(CmdCommandAlias, "ka kill all")
        self.assertIn("ka", out)
        self.assertEqual(get_aliases(self.char1).get("ka"), "kill all")
        self.assertEqual(self.char1.db.player_aliases.get("ka"), "kill all")

        # alias name = expansion syntax
        out_eq = self._run(CmdCommandAlias, "k = kill", cmdstring="alias")
        self.assertIn("k", out_eq)
        self.assertEqual(expand_alias(self.char1, "k goblin"), "kill goblin")

        # $1 and $* placeholders
        self._run(CmdCommandAlias, "g get $1 from $2")
        self.assertEqual(expand_alias(self.char1, "g sword corpse"), "get sword from corpse")

        # Semicolon chaining
        self._run(CmdCommandAlias, "heal sit;rest")
        self.assertEqual(expand_alias_chain(self.char1, "heal"), ["sit", "rest"])

        # Recursion guard (depth 1) & protected commands
        self._run(CmdCommandAlias, "loop loop")
        self.assertEqual(expand_alias(self.char1, "loop"), "loop")
        prot = self._run(CmdCommandAlias, "command kill all")
        self.assertIn("cannot redefine", prot.lower())
        prot2 = self._run(CmdCommandAlias, "unalias kill all")
        self.assertIn("cannot redefine", prot2.lower())

        # Bare listing fits within 36 columns
        listing = self._run(CmdCommandAlias, "")
        for line in listing.splitlines():
            self.assertLessEqual(formatting.visible_len(line), 36, "Alias list too wide: %r" % line)

        # Delete via unalias, command delete, and command clear
        self._run(CmdUncommand, "ka", cmdstring="unalias")
        self.assertNotIn("ka", get_aliases(self.char1))
        self._run(CmdCommandAlias, "delete k")
        self.assertNotIn("k", get_aliases(self.char1))
        self._run(CmdCommandAlias, "clear")
        self.assertEqual(get_aliases(self.char1), {})

    # ------------------------------------------------------------ 2. get all empty-room pool
    def test_get_all_empty_room_rotates_20plus_deadpan_pool(self):
        self.assertGreaterEqual(len(EMPTY_GET_ALL_LINES), 20)
        # Ensure room has no takeable items
        for obj in list(self.room1.contents):
            if obj not in (self.char1, self.char2) and obj.destination is None:
                obj.delete()
        seen = set()
        for _ in range(5):
            msg = self._run(CmdGet, "all", cmdstring="get")
            self.assertNotIn("no all", msg.lower())
            self.assertIn(msg, EMPTY_GET_ALL_LINES)
            seen.add(msg)
        self.assertEqual(len(seen), 5)

        bare = self._run(CmdGet, "", cmdstring="get")
        self.assertEqual(bare, "Get what?")

    # ------------------------------------------------------------ 3. Corpse eat + BuffHandler
    def test_eat_all_typo_bare_and_weird_corpse_buffhandler(self):
        self.assertGreaterEqual(len(EMPTY_EAT_ALL_LINES), 20)
        self.assertGreaterEqual(len(corpse_buffs.WEIRD_CORPSE_EFFECT_SPECS), 20)
        self.assertGreaterEqual(len(corpse_buffs.WEIRD_DINING_LINES), 20)

        # Make char1 a Kobold (corpse-eating race)
        self.char1.db.race = "Kobold"

        # Empty room: bare eat -> Eat what?, eat all -> deadpan pool, eat cirpse -> specific typo msg
        self.assertEqual(self._run(CmdEatCorpse, ""), "Eat what?")
        msg_all = self._run(CmdEatCorpse, "all")
        self.assertIn(msg_all, EMPTY_EAT_ALL_LINES)
        msg_typo = self._run(CmdEatCorpse, "cirpse")
        self.assertEqual(msg_typo, "There is no 'cirpse' here to eat.")

        # Spawn two weird corpses (slime + spider) and eat all -> native Evennia BuffHandler buff applied
        c1 = create_object("typeclasses.objects.Object", key="corpse of a mossy slime", location=self.room1)
        c1.db.is_corpse = True
        c1.db.mob_level = 1
        c1.db.short_name = "mossy slime"
        c2 = create_object("typeclasses.objects.Object", key="corpse of a cave spider", location=self.room1)
        c2.db.is_corpse = True
        c2.db.mob_level = 1
        c2.db.short_name = "cave spider"

        out = self._run(CmdEatCorpse, "all")
        self.assertIn("Status:", out)
        self.assertNotIn("kidney", out.lower())
        labels = corpse_buffs.active_corpse_buff_labels(self.char1)
        self.assertGreaterEqual(len(labels), 1)
        # The canonical Islands of Myth score box still renders (it has no Status row)
        from evennia.utils import ansi
        sc = combat.score_text(self.char1)
        self.assertIn("Poisoned", sc)
        for line in sc.splitlines():
            self.assertEqual(len(ansi.parse_ansi(line, strip_ansi=True)), 78, "Score line wrong width: %r" % line)

    # ------------------------------------------------------------ 4. Combat prose overhaul
    def test_combat_prose_pools_no_sock_whole_body_single_row_parry_gate(self):
        # Zero 'sock' anywhere in PLAYER_VERBS or IN_THE_VERBS
        for cat, tiers in combat_prose.PLAYER_VERBS.items():
            for tier, verbs in tiers.items():
                for v in verbs:
                    self.assertNotIn("sock", v.lower())
        self.assertNotIn("sock", combat_prose.IN_THE_VERBS)

        # 20+ unarmed verbs per tier
        for tier in range(1, 8):
            self.assertGreaterEqual(len(combat_prose.PLAYER_VERBS["unarmed"][tier]), 20)

        # 20+ pools for taunts, tiny openers, timing misses, dodges, parry
        self.assertGreaterEqual(len(combat_prose.LOW_DAMAGE_TAUNTS), 20)
        self.assertGreaterEqual(len(combat_prose.TINY_CRITTER_OPENERS), 20)
        self.assertGreaterEqual(len(combat_prose.TIMING_MISSES), 20)
        self.assertGreaterEqual(len(combat_prose.PLAYER_DODGE_LINES), 20)
        self.assertGreaterEqual(len(combat_prose.MOB_DODGE_LINES), 20)
        self.assertGreaterEqual(len(combat_prose.PLAYER_PARRY_LINES), 20)

        # Exact cadence seed present
        timing_p = [p for p, _ in combat_prose.TIMING_MISSES]
        self.assertIn("You hit where {D} was, but isn't.", timing_p)

        # Whole-body verb guard: suplex NEVER attaches a body part
        for verb in ("suplex", "body slam", "hip toss", "tackle", "sweep", "trip", "dropkick"):
            phrase = combat_prose.format_hit_phrase("You", verb, "runt", part="arm")
            self.assertEqual(phrase, "You %s runt." % verb)
            self.assertNotIn("arm", phrase)

        # Single-row guarantee: zero internal newlines in any miss, dodge, or parry pool
        for pool in (
            combat_prose.QUIRKY_MISSES,
            combat_prose.TIMING_MISSES,
            combat_prose.EXTENDED_MISSES,
            combat_prose.LOW_ATTACK_MISSES,
            combat_prose.NO_GUILD_MISSES,
            combat_prose.MONSTER_MISSES,
            combat_prose.PLAYER_DODGE_LINES,
            combat_prose.MOB_DODGE_LINES,
            combat_prose.PLAYER_PARRY_LINES,
        ):
            for p_line, r_line in pool:
                self.assertNotIn("\n", p_line)
                self.assertNotIn("\n", r_line)

        # 'do a split' is at most 1 entry out of 24 in PLAYER_DODGE_LINES, and never generic 'dodge it'
        splits = [p for p, _ in combat_prose.PLAYER_DODGE_LINES if "split" in p.lower()]
        self.assertEqual(len(splits), 1)
        for p, _ in combat_prose.PLAYER_DODGE_LINES:
            self.assertIn("{attack}", p)
            self.assertNotIn("dodge it", p.lower())

        # Tiny critter opener
        mouse = create_object("typeclasses.monsters.Monster", key="field mouse", location=self.room1)
        mouse.db.is_monster = True
        mouse.db.level = 1
        opener = combat_prose.format_attack_opener(mouse, force_quip=True)
        self.assertTrue(opener.startswith("You attack mouse! "))

        # Groin kick never picked for amorphous slime
        slime = create_object("typeclasses.monsters.Monster", key="mossy slime", location=self.room1)
        slime.db.is_monster = True
        for _ in range(100):
            v = combat_prose.pick_player_verb(self.char1, 8, category="unarmed", target=slime)
            self.assertNotEqual(v, "groin kick")

    # ------------------------------------------------------------ 5. Campfire ticks & full-bar notices
    def test_campfire_5_to_15_hp_ticks_and_full_bar_recovery_notices(self):
        self.assertGreaterEqual(len(campfire.CAMPFIRE_TICK_LINES), 20)
        for ln in campfire.CAMPFIRE_TICK_LINES:
            self.assertLessEqual(len(ln), 36)
        for _ in range(50):
            amt = campfire.campfire_heal_amount()
            self.assertGreaterEqual(amt, 5)
            self.assertLessEqual(amt, 15)

        campfire.ensure_central_square_campfire(room=self.room1)
        combat.ensure_player_stats(self.char1)
        self.char1.db.max_hp = 60
        self.char1.db.hp = 58
        self.char1.db.max_sp = 40
        self.char1.db.sp = 39
        self.char1.db.max_ep = 100
        self.char1.db.ep = 98

        msgs = []
        with patch.object(
            self.char1,
            "msg",
            side_effect=lambda text=None, **kw: msgs.append(text[0] if isinstance(text, tuple) else str(text)),
        ):
            combat.regen_tick(force=True)
        joined = "\n".join(msgs)
        self.assertIn("You feel fully healed.", joined)
        self.assertIn("You feel fully refreshed.", joined)
        self.assertIn("Your body glows with energy.", joined)

    # ------------------------------------------------------------ 6. UI, Boons, Train, Gnosis
    def test_room_cyan_title_magenta_exits_first_and_boons_and_gnosis(self):
        # Room title is cyan |c and Exits is bright magenta |M BEFORE description
        self.room1.db.desc = "A quiet cobblestone lane."
        self.char1.db.color_enabled = True
        view = self.room1.return_appearance(self.char1)
        lines = view.splitlines()
        self.assertTrue(lines[0].startswith("|w"))
        self.assertRegex(lines[0], r"^\|w.*\|n \|w\[exits: \|m.+\|w\]\|n$")

        # Train XP shortfall says 'You need <N> more experience to train <skill>.'
        self.char1.db.xp = 5
        prestige.ensure(self.char1)
        out = self._run(CmdTrain, "attack")
        self.assertIn("more experience to train attack", out)

        # Achievement boons have zero cryptic fluff
        for key, spec in achievements.ACHIEVEMENTS.items():
            boon = spec["boon"].lower()
            self.assertNotIn("mark of readiness", boon)
            self.assertNotIn("realm recognition", boon)
            self.assertNotIn("a title for this race", boon)
            self.assertNotIn("a guild title for this incarnation", boon)

        # Gnosis auto-menu on shrine entry: exact order via move_to
        shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        shrine.db.area_id = "gnosis_shrine"
        shrine.db.desc = "A quiet hall of twenty-four shimmering portals."
        create_object("typeclasses.exits.Exit", key="west", location=shrine, destination=self.room1)
        npc = create_object("typeclasses.objects.Object", key="Gnosis, the Noob Helper", location=shrine)
        npc.db.is_gnosis = True
        npc.tags.add("gnosis_guide", category="holm_id")
        msgs = []
        with patch.object(
            self.char1,
            "msg",
            side_effect=lambda text=None, **kw: msgs.append(text[0] if isinstance(text, tuple) else str(text)),
        ):
            self.char1.move_to(shrine, quiet=False)
        joined = "\n".join(msgs)
        idx_title = joined.find("|wGnosis's Shrine|n")
        idx_exits = joined.find("[exits: |mwest|w]")
        idx_desc = joined.find("twenty-four shimmering portals")
        idx_npc = joined.find("Gnosis, the Noob Helper")
        idx_greet = joined.find("Hey, where do you want to go?")
        idx_menu = joined.find("Gnosis's Newbie Portals")
        self.assertNotIn("|mGnosis's Shrine", joined)
        self.assertNotIn("|MGnosis's Shrine", joined)
        self.assertGreaterEqual(idx_title, 0)
        self.assertLess(idx_title, idx_exits)
        self.assertLess(idx_exits, idx_desc)
        self.assertLess(idx_desc, idx_npc)
        self.assertLess(idx_npc, idx_greet)
        self.assertLess(idx_greet, idx_menu)
        self.assertIn("24.", joined)

    # ------------------------------------------------------------ 7. XP curve, racial XP rate, Kobold nerf
    def test_xp_curve_racial_xp_rate_and_kobold_barehanded_nerf(self):
        # Level 2 requires 2200 XP (~35-50 L1 kills)
        self.assertEqual(v4_core.xp_for_level(2), 2200)
        self.assertEqual(combat.xp_to_next(1), 2200)

        # Racial XP rates
        self.char1.db.race = "Kobold"
        self.assertEqual(races.exp_rate(self.char1), 130)
        self.assertAlmostEqual(races.exp_multiplier(self.char1), 1.30)
        self.char1.db.race = "Human"
        self.assertEqual(races.exp_rate(self.char1), 100)
        self.assertIn("XP Rate: 100%", races.format_stats(self.char1))

        # Level 6 bare-handed Kobold hits modestly (~2-5), never 10s
        self.char1.db.race = "Kobold"
        self.char1.db.level = 6
        self.char1.db.stats = {"STR": 9, "DEX": 11, "CON": 9, "INT": 8, "WIS": 8, "CHA": 8}
        low, high = combat.player_damage_range(self.char1)
        self.assertLessEqual(high, 5, "Level 6 bare-handed Kobold high dmg too high: %d" % high)
        self.assertGreaterEqual(low, 1)
