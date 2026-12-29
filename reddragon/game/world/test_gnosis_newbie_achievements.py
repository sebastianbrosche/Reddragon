"""
Unit tests for Gnosis the Newbie Guide, all 12 classic Wildchild newbie areas
(including Jensid Land), and the Achievement System Overhaul.
"""

import os

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.achievements import CmdAchievements
from commands.gnosis import CmdGnosisList, CmdGnosisReturn, CmdGnosisTeleport
from commands.plaque_commands import CmdEnterPortal
from commands.quests import CmdTalk
from world import achievements, anatomy, combat, gnosis, monsters
from world.formatting import visible_len


class TestGnosisNewbieAreasAndAchievements(EvenniaTest):
    def setUp(self):
        super().setUp()
        achievements.reset_server_first()
        self.stats = gnosis.ensure_gnosis_and_newbie_areas()
        self.ag = ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()
        self.player = create_object(
            "typeclasses.characters.Character",
            key="playbot_gnosis_tester",
            location=self.ag,
        )
        combat.ensure_player_stats(self.player)
        self.msgs = []
        self.player.msg = lambda text="", **kw: self.msgs.append(str(text))

    def _run_cmd(self, cls, cmdstring, args=""):
        self.msgs.clear()
        cmd = cls()
        cmd.caller = self.player
        cmd.cmdstring = cmdstring
        cmd.args = args
        cmd.func()
        return "\n".join(self.msgs)

    def _find_exit(self, room, direction):
        low = direction.lower()
        for ex in room.exits:
            names = [(ex.key or "").lower()] + [a.lower() for a in ex.aliases.all()]
            if low in names:
                return ex
        return None

    def test_warp_se_e_reaches_gnosis_and_peaceful(self):
        self.assertIsNotNone(self.ag)
        se_ex = self._find_exit(self.ag, "se")
        self.assertIsNotNone(se_ex, "Adventurer Guild Entrance must have se exit")
        nge = se_ex.destination
        self.assertIsNotNone(nge)
        self.assertEqual(nge.key, "Newbie Guild Entrance")

        e_ex = self._find_exit(nge, "e")
        self.assertIsNotNone(e_ex, "Newbie Guild Entrance must have e exit")
        shrine = e_ex.destination
        self.assertIsNotNone(shrine)
        self.assertEqual(shrine.key, "Gnosis's Shrine")
        self.assertNotEqual(shrine, nge, "East exit must not self-loop")

        w_ex = self._find_exit(shrine, "w")
        self.assertIsNotNone(w_ex)
        self.assertEqual(w_ex.destination, nge)

        npc = gnosis.gnosis_in_room(shrine)
        self.assertIsNotNone(npc, "Gnosis must stand in Gnosis's Shrine")
        self.assertFalse(combat.is_attackable_mob(npc), "Gnosis must be excluded from kill all")
        self.assertTrue(getattr(npc.db, "is_peaceful", False))
        self.assertTrue(getattr(npc.db, "no_attack", False))

    def test_gnosis_commands_and_all_12_areas_roundtrip(self):
        shrine = gnosis.get_shrine()
        self.player.move_to(shrine, quiet=True)

        # talk gnosis / ask gnosis / list areas all return <= 36-col output
        talk_out = self._run_cmd(CmdTalk, "talk", "gnosis")
        self.assertIn("Jensid Land", talk_out)
        for line in talk_out.splitlines():
            self.assertLessEqual(visible_len(line), 36, "Gnosis menu line > 36 cols: %r" % line)

        ask_out = self._run_cmd(CmdTalk, "ask", "gnosis jensid")
        self.assertIn("Jensid Land", ask_out)

        list_out = self._run_cmd(CmdGnosisList, "list areas", "")
        self.assertIn("Newbie Garden", list_out)

        # look gnosis desc <= 36 cols per line
        npc = gnosis.get_gnosis()
        for line in str(npc.db.desc).splitlines():
            self.assertLessEqual(visible_len(line), 36, "Gnosis desc line > 36 cols: %r" % line)

        # Round-trip every single Wildchild newbie area (teleport + return portal)
        self.assertEqual(len(gnosis.NEWBIE_AREAS), 24)
        for idx, area in enumerate(gnosis.NEWBIE_AREAS):
            self.player.move_to(shrine, quiet=True)
            if idx % 3 == 0:
                self._run_cmd(CmdGnosisTeleport, "teleport", area["aliases"][0])
            elif idx % 3 == 1:
                self._run_cmd(CmdGnosisTeleport, "go", area["name"])
            else:
                self._run_cmd(CmdEnterPortal, "enter", area["aliases"][0])
            self.assertEqual(
                getattr(self.player.location.db, "area_id", None),
                area["id"],
                "Failed to teleport to %s" % area["name"],
            )
            self.assertTrue(getattr(self.player.location.db, "has_gnosis_return_portal", False))
            self.assertIsNotNone(self._find_exit(self.player.location, "portal"))

            # Return back to Gnosis's Shrine
            if idx % 2 == 0:
                self._run_cmd(CmdGnosisReturn, "return", "")
            else:
                self._run_cmd(CmdEnterPortal, "enter", "portal")
            self.assertEqual(self.player.location, shrine)

    def test_newbie_mobs_level_xp_loot_anatomy_and_idempotency(self):
        # Idempotent re-seeding creates zero duplicate mobs
        before = ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster").count()
        gnosis.ensure_gnosis_and_newbie_areas()
        after = ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster").count()
        self.assertEqual(before, after, "Re-seeding newbie areas must not duplicate mobs")

        newbie_mobs = [
            m for m in ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster")
            if getattr(m.db, "newbie_area_id", None)
        ]
        self.assertGreaterEqual(len(newbie_mobs), 40)
        distinct_species = {achievements.normalized_species(m) for m in newbie_mobs}
        self.assertGreaterEqual(len(distinct_species), 35)

        for mob in newbie_mobs:
            lvl = int(mob.db.level or 0)
            xp = int(mob.db.xp_reward or 0)
            self.assertIn(lvl, (1, 2, 3, 4, 5), "%s level out of 1..5: %d" % (mob.key, lvl))
            self.assertGreaterEqual(xp, 120, "%s xp < 120: %d" % (mob.key, xp))
            self.assertLessEqual(xp, 540, "%s xp > 540: %d" % (mob.key, xp))
            arch = getattr(mob.db, "anatomy_profile", None)
            self.assertIn(arch, anatomy.ANATOMY_PROFILES, "%s invalid anatomy %r" % (mob.key, arch))
            spec = gnosis.NEWBIE_MOBS[mob.db.monster_id]
            self.assertEqual(
                monsters.is_sentient_monster(mob),
                bool(spec["sentient"]),
                "%s sentient mismatch" % mob.key,
            )

    def _make_mob(self, key, mob_id=None):
        mon = create_object("typeclasses.monsters.Monster", key=key, location=self.ag)
        mon.db.is_monster = True
        mon.db.monster_id = mob_id or key.lower().replace(" ", "_")
        mon.db.short_name = key
        mon.db.level = 1
        return mon

    def test_slime_never_triggers_vermin_nemesis_and_rat_tiers(self):
        slime = self._make_mob("mossy slime", "mossy_slime")
        for _ in range(105):
            achievements.on_kill(self.player, slime, unarmed=False)

        self.assertFalse(achievements.has(self.player, "rat_catcher"))
        self.assertFalse(achievements.has(self.player, "vermin_nemesis"))
        self.assertTrue(achievements.has(self.player, "slime_mop"))
        self.assertTrue(achievements.has(self.player, "gelatin_bane"))

        # Now test rats: 10 kills grants nothing; 50 grants Rat Catcher; 100 grants Vermin Nemesis
        rat = self._make_mob("barn rat", "barn_rat")
        for _ in range(10):
            achievements.on_kill(self.player, rat, unarmed=False)
        self.assertFalse(achievements.has(self.player, "rat_catcher"))
        self.assertFalse(achievements.has(self.player, "vermin_nemesis"))

        for _ in range(40):
            achievements.on_kill(self.player, rat, unarmed=False)
        self.assertTrue(achievements.has(self.player, "rat_catcher"))
        self.assertFalse(achievements.has(self.player, "vermin_nemesis"))

        sewer_rat = self._make_mob("sewer rat", "sewer_rat")
        for _ in range(50):
            achievements.on_kill(self.player, sewer_rat, unarmed=False)
        self.assertTrue(achievements.has(self.player, "vermin_nemesis"))
        self.assertFalse(achievements.has(self.player, "plague_of_rats"))

        for _ in range(150):
            achievements.on_kill(self.player, rat, unarmed=False)
        self.assertTrue(achievements.has(self.player, "plague_of_rats"))

    def test_generic_species_and_explorer_25_50_100_achievements(self):
        # Generic 50/100/250 on a non-named species (plump toad)
        toad = self._make_mob("plump toad", "plump_toad")
        for _ in range(50):
            achievements.on_kill(self.player, toad, unarmed=False)
        self.assertTrue(achievements.has(self.player, "species_hunter_50"))
        self.assertFalse(achievements.has(self.player, "species_hunter_100"))

        for _ in range(50):
            achievements.on_kill(self.player, toad, unarmed=False)
        self.assertTrue(achievements.has(self.player, "species_hunter_100"))

        for _ in range(150):
            achievements.on_kill(self.player, toad, unarmed=False)
        self.assertTrue(achievements.has(self.player, "species_hunter_250"))

        # Distinct-species explorer milestones: 25, 50, 100
        # We already killed 1 species (plump toad); kill 24 more -> 25
        for i in range(24):
            m = self._make_mob("wild critter %d" % i, "wild_critter_%d" % i)
            achievements.on_kill(self.player, m, unarmed=False)
        self.assertEqual(achievements.distinct_species_count(self.player), 25)
        self.assertTrue(achievements.has(self.player, "field_naturalist"))
        self.assertFalse(achievements.has(self.player, "bestiary_hunter"))
        self.assertGreater(achievements.xp_mult(self.player), 1.0)

        for i in range(24, 49):
            m = self._make_mob("wild critter %d" % i, "wild_critter_%d" % i)
            achievements.on_kill(self.player, m, unarmed=False)
        self.assertEqual(achievements.distinct_species_count(self.player), 50)
        self.assertTrue(achievements.has(self.player, "bestiary_hunter"))
        self.assertFalse(achievements.has(self.player, "apex_cataloguer"))

        for i in range(49, 99):
            m = self._make_mob("wild critter %d" % i, "wild_critter_%d" % i)
            achievements.on_kill(self.player, m, unarmed=False)
        self.assertEqual(achievements.distinct_species_count(self.player), 100)
        self.assertTrue(achievements.has(self.player, "apex_cataloguer"))

    def test_ach_decree_36_col_wrapping_and_no_em_dashes(self):
        self.player.db.race = "Human"
        self.player.db.char_class = "Warrior"
        for slug in achievements.ACHIEVEMENTS:
            decree = achievements.format_decree(
                self.player,
                slug,
                ctx={"foe": "barn rat", "guild": "Warrior", "stat": "STR +40%"},
            )
            self.assertNotIn("\u2014", decree, "Em dash in decree %s" % slug)
            self.assertNotIn("\u2013", decree, "En dash in decree %s" % slug)
            for line in decree.splitlines():
                vlen = visible_len(line)
                self.assertLessEqual(
                    vlen,
                    36,
                    "Decree %s line exceeds 36 cols (%d): %r" % (slug, vlen, line),
                )
            # Check body lines have no stray single-word 'Valenholm' line
            for line in decree.splitlines():
                self.assertNotEqual(
                    line.strip(),
                    "Valenholm",
                    "Stray single-word Valenholm line in %s" % slug,
                )

        # Also check source files for zero em/en dashes
        base = "/workspace/reddragon/game"
        for rel in (
            "world/gnosis.py",
            "commands/gnosis.py",
            "world/achievements.py",
            "commands/achievements.py",
        ):
            with open(os.path.join(base, rel), encoding="utf-8") as fh:
                src = fh.read()
            self.assertNotIn("\u2014", src, "Em dash in %s" % rel)
            self.assertNotIn("\u2013", src, "En dash in %s" % rel)

    def test_say_number_or_name_teleports_only_at_gnosis(self):
        from commands.gnosis import CmdGnosisSay
        from commands.look import CmdReddragonLook

        shrine = gnosis.get_shrine()
        self.player.move_to(shrine, quiet=True)

        menu = self._run_cmd(CmdTalk, "talk", "gnosis")
        self.assertIn("say 1", menu)
        self.assertIn(" 1. Jensid Land", menu)
        self.assertIn("12. Termite Forest", menu)
        for line in menu.splitlines():
            self.assertLessEqual(visible_len(line), 36, "menu line > 36: %r" % line)

        look_out = self._run_cmd(CmdReddragonLook, "look", "gnosis")
        self.assertIn("say 1", look_out)
        self.assertIn("12. Termite Forest", look_out)

        cases = (
            ("say", "1", "jensid_land"),
            ("say", "one", "jensid_land"),
            ("say", "jensid", "jensid_land"),
            ("'", "2", "newbie_garden"),
            ('"', "two", "newbie_garden"),
            ("say", "twelve", "termite_forest"),
            ("teleport", "1", "jensid_land"),
            ("portal", "one", "jensid_land"),
            ("go", "2", "newbie_garden"),
        )
        for verb, arg, area_id in cases:
            self.player.move_to(shrine, quiet=True)
            if verb in ("teleport", "portal", "go"):
                self._run_cmd(CmdGnosisTeleport, verb, arg)
            else:
                self._run_cmd(CmdGnosisSay, verb, arg)
            self.assertEqual(
                getattr(self.player.location.db, "area_id", None),
                area_id,
                "%s %s did not reach %s (at %s)" % (verb, arg, area_id, self.player.location.key),
            )

        self.player.move_to(shrine, quiet=True)
        self._run_cmd(CmdEnterPortal, "enter", "1")
        self.assertEqual(getattr(self.player.location.db, "area_id", None), "jensid_land")

        # Saying a number outside Gnosis's Shrine is ordinary speech.
        self.player.move_to(self.ag, quiet=True)
        out = self._run_cmd(CmdGnosisSay, "say", "1")
        self.assertEqual(self.player.location, self.ag)
        self.assertIn("1", out)
        out_word = self._run_cmd(CmdGnosisSay, "say", "one")
        self.assertEqual(self.player.location, self.ag)
        self.assertIn("one", out_word.lower())

        # Unrelated speech in the shrine stays speech.
        self.player.move_to(shrine, quiet=True)
        chat = self._run_cmd(CmdGnosisSay, "say", "hello there")
        self.assertEqual(self.player.location, shrine)
        self.assertIn("hello there", chat.lower())
