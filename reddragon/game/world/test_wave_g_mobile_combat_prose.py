"""
Unit tests for HOLM Wave G (mobile-first 38-col layout, MUD green + yellow aggro only,
short room descriptions + examine/search/scan/brief, Hall of Races qualitative descriptions,
3-letter ach shorthand, grouped mobs in look, short combat names + weapon-aware tiered combat prose).
"""

import random
import re
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.achievements import CmdAchievements
from commands.look import CmdReddragonLook
from commands.preferences import CmdBrief, CmdColor, CmdWidth
from commands.races import CmdAcceptRace, CmdPickRace, CmdRace
from commands.secret_entrances import CmdSearchSecret
from commands.weakspots import CmdScanWeakspot
from world import achievements, combat, combat_prose, formatting, guild_menu, player_stats, races


class TestWaveGMobileAndCombatProse(EvenniaTest):
    def _run(self, cmd_cls, args="", cmdstring=None, caller=None):
        caller = caller or self.char1
        msgs = []
        cmd = cmd_cls()
        cmd.caller = caller
        cmd.args = args
        cmd.cmdstring = cmdstring or cmd_cls.key
        with patch.object(caller, "msg", side_effect=lambda text=None, **kw: msgs.append(text[0] if isinstance(text, tuple) else str(text))):
            cmd.func()
        return "\n".join(msgs)

    # ------------------------------------------------------------ 1. Mobile-First 38-Col Layout
    def test_width_command_and_38_column_layouts(self):
        self.assertEqual(formatting.screen_width(self.char1), 38)
        out = self._run(CmdWidth, "80")
        self.assertIn("80 columns", out)
        self.assertEqual(formatting.screen_width(self.char1), 80)

        bad = self._run(CmdWidth, "10")
        self.assertIn("32 and 120", bad)

        self._run(CmdWidth, "38")
        self.assertEqual(formatting.screen_width(self.char1), 38)

        # Score is the canonical 78 column Islands of Myth box on every screen
        from evennia.utils import ansi
        sc = combat.score_text(self.char1)
        for line in sc.splitlines():
            self.assertEqual(len(ansi.parse_ansi(line, strip_ansi=True)), 78, "Score line wrong width: %r" % line)

        # Summary and xpwho fit cleanly within 38 columns
        player_stats.record_xp(self.char1, 250)
        summ = player_stats.format_summary(self.char1)
        for line in summ.splitlines():
            self.assertLessEqual(formatting.visible_len(line), 38, "Summary line too wide: %r" % line)

        xw = player_stats.format_xpwho([self.char1])
        for line in xw.splitlines():
            self.assertLessEqual(formatting.visible_len(line), 38, "xpwho line too wide: %r" % line)

        # Guild menu rule is 38 cols
        self.assertEqual(len(guild_menu.RULE), 38)

    # ------------------------------------------------------------ 2. MUD Green & Yellow Aggro Only
    def test_mud_green_default_and_yellow_strictly_for_aggro_mobs(self):
        # Character.msg wraps default body prose in |g when color is ON
        captured = []
        with patch("evennia.objects.objects.DefaultCharacter.msg", side_effect=lambda text=None, **kw: captured.append(text)):
            self.char1.msg("A quiet breeze blows.")
        self.assertTrue(captured[-1].startswith("|g"))
        self.assertTrue(captured[-1].endswith("|n"))

        room = create_object("typeclasses.rooms.Room", key="Wet Alley")
        room.db.illium_room = True
        room.db.desc = "Damp cobblestones gleam beneath the lanterns."
        item = create_object("typeclasses.items.GameItem", key="a rusty dagger", location=room)
        item.db.category = "weapon"

        calm = create_object("typeclasses.monsters.Monster", key="sewer rat", location=room)
        calm.db.is_monster = True
        calm.db.aggro = False

        aggro = create_object("typeclasses.monsters.Monster", key="goblin scout", location=room)
        aggro.db.is_monster = True
        aggro.db.aggro = True

        self.char1.location = room
        view = room.return_appearance(self.char1)

        # Ground item is soft white |w, NEVER yellow
        from world.floor_item_prose import FLOOR_ITEM_LINES
        self.assertTrue(any("|w" + line.format(item="A rusty dagger") + "|n" in view
                            for line in FLOOR_ITEM_LINES), view)
        self.assertNotIn("|ya rusty dagger", view)
        self.assertNotIn("|Ya rusty dagger", view)

        # Calm mob is green; aggro mob name is bright yellow
        self.assertIn("|gsewer rat|n", view)
        self.assertIn("|Ygoblin scout|n", view)
        # Room desc is MUD green |g
        self.assertIn("|g Damp cobblestones", view)

    # ------------------------------------------------------------ 3. Short Room Desc + Examine/Search/Scan/Brief
    def test_short_room_desc_examine_search_scan_and_brief(self):
        room = create_object("typeclasses.rooms.Room", key="Ancient Courtyard")
        room.db.desc = (
            "Moss-covered flagstones surround a cracked marble basin. "
            "Iron braziers stand cold at the four corners of the yard. "
            "Farther back, faded relief carvings recount the Third Sundering of Valenholm in intricate detail, "
            "describing the fallen sovereigns, the sunken quays, and the hidden cistern beneath the eastern arch."
        )
        self.char1.location = room

        # Normal look shows crisp short description (<= 160 chars), not the huge wall
        short_view = room.return_appearance(self.char1)
        self.assertIn("Moss-covered flagstones", short_view)
        self.assertNotIn("Third Sundering of Valenholm", short_view)

        # examine room shows full atmospheric lore
        ex_out = self._run(CmdReddragonLook, "room", cmdstring="examine")
        self.assertIn("Third Sundering of Valenholm", ex_out)

        # search and scan (no args) also show full room lore
        srch_out = self._run(CmdSearchSecret, "")
        self.assertIn("Third Sundering of Valenholm", srch_out)

        scan_out = self._run(CmdScanWeakspot, "")
        self.assertIn("Third Sundering of Valenholm", scan_out)

        # brief hides room description completely
        self._run(CmdBrief, "on")
        brief_view = room.return_appearance(self.char1)
        self.assertIn("Ancient Courtyard", brief_view)
        self.assertNotIn("Moss-covered flagstones", brief_view)
        self._run(CmdBrief, "off")

    # ------------------------------------------------------------ 4. Hall of Races + Qualitative Prose
    def test_hall_of_races_and_qualitative_descriptions(self):
        hall = races.ensure_hall_of_races()
        self.assertEqual(hall.key, "Hall of Races")
        self.assertTrue(hall.tags.has("hall_of_races", category="holm_id"))

        # Creation prompt is 38-col single column with NO raw +4/-3 stat numbers
        prompt = races.format_race_creation_prompt(self.char1)
        self.assertIn("Hall of Races", prompt)
        self.assertNotRegex(prompt, r"[+-]\d+")
        for line in prompt.splitlines():
            self.assertLessEqual(formatting.visible_len(line), 38, "Prompt line too wide: %r" % line)

        # look <race> in Hall of Races gives qualitative prose with ZERO raw stat numbers
        self.char1.location = hall
        ogier_out = self._run(CmdReddragonLook, "ogier", cmdstring="look")
        self.assertIn("Ogier", ogier_out)
        self.assertNotRegex(ogier_out, r"[+-]\d+")
        self.assertNotIn("vs normal", ogier_out)
        self.assertTrue(
            any(w in ogier_out.lower() for w in ("high", "formidable", "low", "modest", "balanced")),
            ogier_out,
        )

        # pick + accept rolls compact 38-col table and moves character out of Hall of Races
        self.char1.db.race = races.UNCHOSEN
        pick_out = self._run(CmdPickRace, "human", cmdstring="pick")
        self.assertEqual(self.char1.db.pending_race, "Human")
        for line in pick_out.splitlines():
            self.assertLessEqual(formatting.visible_len(line), 38, "Roll line too wide: %r" % line)

        acc_out = self._run(CmdAcceptRace, "", cmdstring="accept")
        self.assertEqual(races.current_race(self.char1), "Human")
        self.assertIn("Human", acc_out)

    # ------------------------------------------------------------ 5. 3-Letter Achievement Shorthand
    def test_ach_three_letter_shorthand_and_unread_instant_read(self):
        msgs = []
        with patch.object(self.char1, "msg", side_effect=lambda text=None, **kw: msgs.append(str(text))):
            ok = achievements.award(self.char1, "freak_of_nature")
        self.assertTrue(ok)
        self.assertEqual(len(msgs), 1)
        notice = msgs[0]
        # Notice is compact, uses |c (NOT |Y), and points to 'ach'
        self.assertIn("|c[Achievement]|n", notice)
        self.assertNotIn("|Y", notice)
        self.assertIn("Type |wach|n to read.", notice)

        # Bare 'ach' immediately opens newest unread Sovereign decree and marks it read
        decree = self._run(CmdAchievements, "", cmdstring="ach")
        self.assertIn("ROYAL DECREE OF VALENHOLM", decree)
        self.assertIn("Blessed Bloodline", decree)
        self.assertEqual(achievements.unread_slugs(self.char1), [])

        # Second bare 'ach' now prints crisp 38-col numbered list
        lst = self._run(CmdAchievements, "", cmdstring="ach")
        self.assertIn("1. Blessed Bloodline", lst)
        for line in lst.splitlines():
            self.assertLessEqual(formatting.visible_len(line), 38, "Ach list line too wide: %r" % line)

        # 'ach 1' reads item #1 immediately
        by_num = self._run(CmdAchievements, "1", cmdstring="ach")
        self.assertIn("ROYAL DECREE OF VALENHOLM", by_num)
        self.assertIn("Blessed Bloodline", by_num)

    # ------------------------------------------------------------ 6. Grouped Enemy Display in Look
    def test_grouped_enemy_display_with_yellow_aggro_name_only(self):
        room = create_object("typeclasses.rooms.Room", key="Rat Cellar")
        for _ in range(10):
            r = create_object("typeclasses.monsters.Monster", key="sewer rat", location=room)
            r.db.is_monster = True
            r.db.aggro = False
        for _ in range(20):
            c = create_object("typeclasses.monsters.Monster", key="cockroach", location=room)
            c.db.is_monster = True
            c.db.aggro = True

        self.char1.location = room
        view = room.return_appearance(self.char1)

        self.assertIn("Ten", view)
        self.assertIn("|gsewer rats|n", view)
        self.assertIn("|gTwenty|n |Ycockroaches|n", view)
        # Never repeats 'cockroach' 20 times
        self.assertEqual(view.lower().count("cockroach"), 1)
        self.assertEqual(view.lower().count("sewer rat"), 1)

    # ------------------------------------------------------------ 7. Short Combat Names & Weapon-Aware Tiered Prose
    def test_short_combat_names_and_weapon_aware_tiered_verbs(self):
        mob = create_object("typeclasses.monsters.Monster", key="a reborn brown sewer rat")
        mob.db.short_name = "a reborn brown sewer rat"
        mob.db.level = 5
        self.assertEqual(combat_prose.short_combat_name(mob), "rat")

        mage = create_object("typeclasses.monsters.Monster", key="a veteran shadow mage")
        mage.db.short_name = "a veteran shadow mage"
        self.assertEqual(combat_prose.short_combat_name(mage), "mage")

        # Every weapon category & tier has >= 8 distinct verbs
        for cat in ("unarmed", "bladed", "blunt", "piercing"):
            for tier in range(1, 8):
                pool = combat_prose.PLAYER_VERBS[cat][tier]
                self.assertGreaterEqual(len(set(pool)), 8, "Too few verbs for %s tier %d" % (cat, tier))

        # Unarmed vs Bladed weapon detection
        self.assertEqual(combat_prose.weapon_category(self.char1), "unarmed")
        sword = create_object("typeclasses.items.GameItem", key="an iron sword", location=self.char1)
        sword.db.wielded = True
        self.assertEqual(combat_prose.weapon_category(self.char1), "bladed")
        v1 = combat_prose.pick_player_verb(self.char1, 1, rng=random.Random(1))
        self.assertIn(v1, combat_prose.PLAYER_VERBS["bladed"][1])

        # Quirky misses
        self.assertGreaterEqual(len(combat_prose.QUIRKY_MISSES), 10)
        p_miss, r_miss = combat_prose.format_player_miss(mob, attacker_name="Kaelen", rng=random.Random(2))
        self.assertIn("rat", p_miss.lower())
        self.assertNotIn("reborn", p_miss.lower())

        # Subtle vulnerability hint on strong hit
        hint = combat_prose.vulnerability_hint(mage, 15, category="unarmed", part="ribs", force=True)
        self.assertIn("crack", hint.lower())
        self.assertIn("ribs", hint.lower())

        skel = create_object("typeclasses.monsters.Monster", key="a skeletal guard")
        sh = combat_prose.vulnerability_hint(skel, 14, category="blunt", part="chest", force=True)
        self.assertIn("bones", sh.lower())
