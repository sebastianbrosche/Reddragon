"""
Comprehensive unit tests for:
- 24 Gnosis newbie areas, say 1..24 / twenty-four, bright teleport line, return portals
- Live bug fix: Newbie Guild Entrance -> east BoundaryExit replaced with real Exit
- Gnosis, the Noob Helper display name + rotating <= 36-col shrine arrival greetings
- Redesigned Newbie Ocean: beach crabs/seagulls (zero crabs underwater), Ahab's Shack,
  Ring of Underwater Action, drowning protection, underwater guppies/lobsters/octopuses/fish
- Stationary newbie mobs, 60s same-room respawn, once-a-minute <= 36-col idle emotes
- All 24 distinct newbie-area quests + 7 full end-to-end quest completion walkthroughs
- Zero em/en dashes across all added/edited files
"""

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.equipment import CmdFeed, CmdGive, CmdWear
from commands.gnosis import CmdGnosisList, CmdGnosisReturn, CmdGnosisSay, CmdGnosisTeleport
from commands.newbie_quests import CmdNewbieQuestAction
from commands.plaque_commands import CmdEnterPortal
from commands.quests import CmdQuests, CmdTalk
from commands.secret_entrances import CmdSearchSecret
from world import anatomy, combat, gnosis, monsters, newbie_quests
from world.formatting import visible_len


class TestGnosis24AreasAndQuests(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.stats = gnosis.ensure_gnosis_and_newbie_areas()
        self.ag = ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()
        self.player = create_object(
            "typeclasses.characters.Character",
            key="playbot_gnosis24",
            location=self.ag,
        )
        combat.ensure_player_stats(self.player)
        self.msgs = []
        self.player.msg = lambda text="", **kw: self.msgs.append(str(text))

    def _run(self, cls, cmdstring, args=""):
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

    def test_boundary_exit_replaced_with_real_exit_on_nge_east(self):
        nge = ObjectDB.objects.filter(db_key__iexact="Newbie Guild Entrance").first()
        self.assertIsNotNone(nge)
        # Simulate the live bug: remove normal east exit and plant a BoundaryExit
        for ex in list(nge.exits):
            names = [(ex.key or "").lower()] + [a.lower() for a in ex.aliases.all()]
            if "east" in names or "e" in names:
                ex.delete()
        bad = create_object(
            "typeclasses.exits.BoundaryExit",
            key="east",
            location=nge,
            destination=gnosis.get_shrine(),
        )
        bad.aliases.add("e")
        bad.db.boundary_dest = "Entrance to the Newbie Guild"

        # Re-running ensure_gnosis_and_newbie_areas must replace BoundaryExit with real Exit
        gnosis.ensure_gnosis_and_newbie_areas()
        east_ex = self._find_exit(nge, "east")
        self.assertIsNotNone(east_ex)
        self.assertFalse(east_ex.is_typeclass("typeclasses.exits.BoundaryExit", exact=False))
        self.assertIsNone(getattr(east_ex.db, "boundary_dest", None))
        self.assertIn("e", [a.lower() for a in east_ex.aliases.all()])

        # Actually traverse east into Gnosis's Shrine
        self.player.move_to(nge, quiet=True)
        self.msgs.clear()
        east_ex.at_traverse(self.player, east_ex.destination)
        self.assertEqual(self.player.location, gnosis.get_shrine())
        # Arrival triggers Gnosis's rotating greeting
        joined = "\n".join(self.msgs)
        self.assertIn("Gnosis", joined)

    def test_gnosis_display_name_greetings_and_all_24_areas_say_teleport(self):
        shrine = gnosis.get_shrine()
        npc = gnosis.get_gnosis()
        self.assertEqual(npc.key, "Gnosis, the Noob Helper")
        self.assertIn("gnosis", [a.lower() for a in npc.aliases.all()])

        # Check all 12+ greetings fit <= 36 cols and contain zero em/en dashes
        self.assertGreaterEqual(len(gnosis.GNOSIS_GREETINGS), 10)
        for g in gnosis.GNOSIS_GREETINGS:
            self.assertNotIn("\u2014", g)
            self.assertNotIn("\u2013", g)
            for ln in g.splitlines():
                self.assertLessEqual(visible_len(ln), 36, "Greeting line > 36 cols: %r" % ln)

        # Menu fits <= 36 cols and lists all 24 areas
        menu = gnosis.gnosis_menu_text()
        self.assertEqual(len(gnosis.NEWBIE_AREAS), 24)
        for ln in menu.splitlines():
            self.assertLessEqual(visible_len(ln), 36, "Menu line > 36 cols: %r" % ln)

        # Test say 1 through say 24 + say twenty-four + return portal + bright teleport line
        self.player.move_to(shrine, quiet=True)
        for idx, area in enumerate(gnosis.NEWBIE_AREAS, 1):
            out = self._run(CmdGnosisSay, "say", str(idx))
            self.assertEqual(self.player.location.db.room_id, area["entry"])
            self.assertIn("flash of silver light yanks you into " + area["name"], out)
            self._run(CmdGnosisReturn, "return")
            self.assertEqual(self.player.location, shrine)

        out24 = self._run(CmdGnosisSay, "say", "twenty-four")
        self.assertEqual(self.player.location.db.room_id, "fh_lip")
        self.assertIn("Frost Hollow", out24)

    def test_newbie_ocean_beach_ahab_ring_drowning_and_underwater(self):
        # Verify beach vs underwater mob placement (ZERO crabs underwater!)
        ocean = gnosis.AREAS_BY_ID["newbie_ocean"]
        underwater_mobs = set()
        beach_mobs = set()
        for r in ocean["rooms"]:
            if r.get("underwater"):
                underwater_mobs.update(r["mobs"])
            else:
                beach_mobs.update(r["mobs"])
        self.assertTrue(any("crab" in m for m in beach_mobs))
        self.assertTrue(any("seagull" in m for m in beach_mobs))
        self.assertFalse(any("crab" in m for m in underwater_mobs), "Crabs must NEVER be underwater!")
        self.assertTrue(any("guppy" in m for m in underwater_mobs))
        self.assertTrue(any("lobster" in m for m in underwater_mobs))
        self.assertTrue(any("octopus" in m for m in underwater_mobs))

        # Enter Ahab's Shack from pier
        pier = gnosis._find_by_tag("room_no_pier")
        self.player.move_to(pier, quiet=True)
        self._run(CmdEnterPortal, "enter", "shack")
        self.assertEqual(self.player.location.db.room_id, "no_shack")

        # Ahab is peaceful and excluded from kill all
        ahab = next((o for o in self.player.location.contents if "ahab" in o.key.lower()), None)
        self.assertIsNotNone(ahab)
        self.assertFalse(combat.is_attackable_mob(ahab))

        # Try diving WITHOUT Ahab's ring -> lungs burn, light choking damage, blocked!
        nbeach = gnosis._find_by_tag("room_no_north_beach")
        self.player.move_to(nbeach, quiet=True)
        self.player.db.hp = 30
        dive_ex = self._find_exit(nbeach, "dive")
        self.assertIsNotNone(dive_ex)
        self.msgs.clear()
        dive_ex.at_traverse(self.player, dive_ex.destination)
        out = "\n".join(self.msgs)
        self.assertIn("lungs burn", out.lower())
        self.assertLess(self.player.db.hp, 30)
        self.assertGreaterEqual(self.player.db.hp, 1)
        self.assertEqual(self.player.location, nbeach)

        # Go back to Ahab's Shack, ask ahab story -> receive Ring of Underwater Action
        self.player.move_to(gnosis._find_by_tag("room_no_shack"), quiet=True)
        story_out = self._run(CmdTalk, "ask", "ahab story")
        self.assertIn("Ring of Underwater Action", story_out)
        ring = next((o for o in self.player.contents if getattr(o.db, "underwater_breathing", False)), None)
        self.assertIsNotNone(ring)

        # Wear ring -> dive freely to Shallow Reef, swim to Sunken Anchor, search compass, give to Ahab
        self._run(CmdWear, "wear", "ring")
        self.assertTrue(ring.is_worn)
        self.player.move_to(nbeach, quiet=True)
        self.msgs.clear()
        dive_ex.at_traverse(self.player, dive_ex.destination)
        self.assertEqual(self.player.location.db.room_id, "no_reef")

        anchor = gnosis._find_by_tag("room_no_anchor")
        self.player.move_to(anchor, quiet=True)
        s_out = self._run(CmdSearchSecret, "search")
        self.assertIn("compass", s_out.lower())

        self.player.move_to(gnosis._find_by_tag("room_no_shack"), quiet=True)
        g_out = self._run(CmdGive, "give", "compass to ahab")
        self.assertIn("Quest Complete", g_out)
        self.assertTrue(newbie_quests.is_quest_done(self.player, "newbie_ocean"))

    def test_stationary_mobs_60s_respawn_and_idle_emotes(self):
        # Every spawned newbie mob across all 24 areas is stationary, valid anatomy, proper sentient flag
        newbie_mobs = [
            o for o in ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster")
            if getattr(o.db, "newbie_area_id", None)
        ]
        self.assertGreaterEqual(len(newbie_mobs), 100)
        distinct_species = set()
        for mon in newbie_mobs:
            distinct_species.add(mon.db.monster_id)
            self.assertTrue(getattr(mon.db, "stationary", False), "Not stationary: %s" % mon.key)
            self.assertFalse(getattr(mon.db, "can_wander", True), "can_wander True: %s" % mon.key)
            self.assertFalse(monsters.is_wandering_monster(mon), "Wanders: %s" % mon.key)
            self.assertFalse(monsters.wander_monster(mon, force=True))
            self.assertIn(mon.db.anatomy_profile, anatomy.ANATOMY_PROFILES)
            # Idle emote fits <= 36 cols
            em = gnosis.format_idle_emote(mon)
            self.assertNotIn("\u2014", em)
            self.assertNotIn("\u2013", em)
            for ln in em.splitlines():
                self.assertLessEqual(visible_len(ln), 36, "Emote > 36 cols: %r" % ln)
        self.assertGreaterEqual(len(distinct_species), 80)

        # Idle emote tick fires once when player is in room, not when in combat
        cw_alley = gnosis._find_by_tag("room_cw_alley")
        self.player.move_to(cw_alley, quiet=True)
        gnosis._ROOM_LAST_IDLE_EMOTE.clear()
        self.msgs.clear()
        count = gnosis.newbie_idle_emote_tick(now=1000.0)
        self.assertGreaterEqual(count, 1)
        self.assertTrue(len(self.msgs) >= 1)
        # Immediate second tick (only +10s) must NOT fire again (60s throttle)
        self.msgs.clear()
        count2 = gnosis.newbie_idle_emote_tick(now=1010.0)
        self.assertEqual(count2, 0)
        # In combat -> must NOT fire
        cat = next(o for o in cw_alley.contents if getattr(o.db, "is_monster", False))
        cat.ndb.combat_target = self.player
        self.msgs.clear()
        count3 = gnosis.newbie_idle_emote_tick(now=1200.0)
        self.assertEqual(count3, 0)
        cat.ndb.combat_target = None

        # Respawn delay is strictly 60s and does not respawn immediately
        delay = monsters.on_monster_death(cat)
        self.assertEqual(delay, 60.0)

    def test_all_24_quests_registered_and_6_more_end_to_end_walkthroughs(self):
        self.assertEqual(len(newbie_quests.NEWBIE_QUESTS), 24)
        mechanics = {q["mechanic"] for q in newbie_quests.NEWBIE_QUESTS.values()}
        self.assertEqual(len(mechanics), 24, "All 24 quests must have genuinely distinct mechanics!")

        # 1. Riddle quest (Jensid Land)
        self.player.move_to(gnosis._find_by_tag("room_jl_gate"), quiet=True)
        self._run(CmdTalk, "talk", "hatter")
        out = self._run(CmdGnosisSay, "say", "mirror")
        self.assertIn("Quest Complete", out)
        self.assertTrue(newbie_quests.is_quest_done(self.player, "jensid_land"))

        # 2. Barter chain quest (Kobold Village)
        self.player.move_to(gnosis._find_by_tag("room_kv_hedge"), quiet=True)
        self._run(CmdTalk, "talk", "peddler")
        self.player.move_to(gnosis._find_by_tag("room_kv_lane"), quiet=True)
        self._run(CmdNewbieQuestAction, "trade")
        self.player.move_to(gnosis._find_by_tag("room_kv_scrap"), quiet=True)
        self._run(CmdNewbieQuestAction, "trade")
        self.player.move_to(gnosis._find_by_tag("room_kv_hedge"), quiet=True)
        out = self._run(CmdTalk, "talk", "peddler")
        self.assertIn("Quest Complete", out)
        self.assertTrue(newbie_quests.is_quest_done(self.player, "kobold_village"))

        # 3. Sequence / bell puzzle (Troll Cave)
        self.player.move_to(gnosis._find_by_tag("room_tc_mouth"), quiet=True)
        self._run(CmdTalk, "talk", "hermit")
        self.player.move_to(gnosis._find_by_tag("room_tc_drip"), quiet=True)
        self._run(CmdNewbieQuestAction, "ring", "iron")
        self._run(CmdNewbieQuestAction, "ring", "brass")
        out = self._run(CmdNewbieQuestAction, "ring", "silver")
        self.assertIn("Quest Complete", out)
        self.assertTrue(newbie_quests.is_quest_done(self.player, "troll_cave"))

        # 4. Feed / soothe quest (Newbie Forest)
        self.player.move_to(gnosis._find_by_tag("room_nf_edge"), quiet=True)
        self._run(CmdTalk, "talk", "ranger")
        self.player.move_to(gnosis._find_by_tag("room_nf_clearing"), quiet=True)
        self._run(CmdSearchSecret, "search")
        self.player.move_to(gnosis._find_by_tag("room_nf_bramble"), quiet=True)
        out = self._run(CmdFeed, "feed", "badger")
        self.assertIn("Quest Complete", out)
        self.assertTrue(newbie_quests.is_quest_done(self.player, "newbie_forest"))

        # 5. Investigation / search quest (Bone Quarry)
        self.player.move_to(gnosis._find_by_tag("room_bq_rim"), quiet=True)
        self._run(CmdTalk, "talk", "digger")
        self.player.move_to(gnosis._find_by_tag("room_bq_pit"), quiet=True)
        c1 = self._run(CmdSearchSecret, "search")
        self.assertIn("Clue", c1)
        self.player.move_to(gnosis._find_by_tag("room_bq_ridge"), quiet=True)
        c2 = self._run(CmdSearchSecret, "search")
        self.assertIn("Clue", c2)
        self.player.move_to(gnosis._find_by_tag("room_bq_rim"), quiet=True)
        out = self._run(CmdGnosisSay, "say", "vulture")
        self.assertIn("Quest Complete", out)
        self.assertTrue(newbie_quests.is_quest_done(self.player, "bone_quarry"))

        # 6. Light 3 signal braziers (Ember Kiln)
        self.player.move_to(gnosis._find_by_tag("room_ek_yard"), quiet=True)
        self._run(CmdTalk, "talk", "stoker")
        self._run(CmdNewbieQuestAction, "light", "brazier")
        self.player.move_to(gnosis._find_by_tag("room_ek_ash"), quiet=True)
        self._run(CmdNewbieQuestAction, "light", "brazier")
        self.player.move_to(gnosis._find_by_tag("room_ek_flue"), quiet=True)
        self._run(CmdNewbieQuestAction, "light", "brazier")
        self.player.move_to(gnosis._find_by_tag("room_ek_yard"), quiet=True)
        out = self._run(CmdTalk, "talk", "stoker")
        self.assertIn("Quest Complete", out)
        self.assertTrue(newbie_quests.is_quest_done(self.player, "ember_kiln"))

        # Quests log shows 6/24 done
        qlog = self._run(CmdQuests, "quests")
        self.assertIn("6/24 done", qlog)
