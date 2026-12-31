"""Focused tests for the staged slot machine, creation gate, combat text and starter HP."""
import itertools
import random
from collections import Counter
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import onboarding as cmd_onb
from world import build_onboarding, onboarding_quests, shop_economy, slot_machine as sm


class TestSlotRebuild(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.db.level = 3
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)
        self.shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        self.fountain = build_onboarding.ensure_fountain()
        self.slot = build_onboarding.ensure_slot_room()
        self.char.location = self.slot
        for obj in list(self.char.contents):
            obj.delete()
        shop_economy.add_purse(self.char, 1000)
        self.tasks = []

        def fake_delay(seconds, callback, *args, **kwargs):
            self.tasks.append((seconds, callback, args))

        p = mock.patch("world.slot_machine.delay", side_effect=fake_delay)
        p.start()
        self.addCleanup(p.stop)

    def text(self):
        return "\n".join(str(m) for m in self.msgs if m is not None)

    def finish(self):
        tasks, self.tasks = self.tasks, []
        for _, callback, args in tasks:
            callback(*args)

    def force(self, wheels, entry=None, tier=0):
        with mock.patch.object(sm, "spin_wheels", return_value=(list(wheels), entry, tier)):
            return sm.pull(self.char)

    def run_cmd(self, cls, args, cs):
        cmd = cls()
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = cs
        cmd.raw_string = cs + args
        cmd.session = None
        cmd.func()

    def test_placement_and_description(self):
        exits = lambda room: {e.key: e.destination for e in room.exits}
        self.assertEqual(exits(self.shrine).get("north"), self.fountain)
        self.assertEqual(exits(self.shrine).get("south"), self.slot)
        self.assertEqual(exits(self.fountain).get("south"), self.shrine)
        self.assertEqual(exits(self.slot).get("north"), self.shrine)
        machine = sm.machine_here(self.char)
        self.assertIsNotNone(machine)
        self.assertIn("slot", onboarding_quests.STEP_IDS)
        desc = machine.db.desc
        self.assertIn("Type pull", desc)
        self.assertIn("10 gold", desc)
        for word in ("spin", "gamble", "press button", "play to"):
            self.assertNotIn(word, desc.lower())
        for line in (desc + "\n" + self.slot.db.desc).splitlines():
            self.assertLessEqual(len(line), 38, line)

    def test_verbs_pull(self):
        from commands import newbie_quests as nq, races, hexing
        for cls, args, cs in (
            (cmd_onb.CmdSlotPull, "", "spin"), (cmd_onb.CmdSlotPull, "", "gamble"),
            (cmd_onb.CmdSlotPull, " button", "press"), (cmd_onb.CmdSlotPull, " lever", "pull"),
            (nq.CmdNewbieQuestAction, "", "pull"), (nq.CmdNewbieQuestAction, " lever", "pull"),
            (races.CmdPickRace, "", "play"), (hexing.CmdSmear, " button", "press"),
        ):
            before = shop_economy.purse(self.char)
            self.run_cmd(cls, args, cs)
            self.assertEqual(shop_economy.purse(self.char), before - 10, (cs, args, self.text()))
            self.finish()

    def test_real_command_dispatch_and_race_pick(self):
        from evennia.commands.cmdhandler import cmdhandler
        from commands.default_cmdsets import CharacterCmdSet
        from world import races

        self.char.cmdset.add_default(CharacterCmdSet(), persistent=False)
        for line in ("pull", "pull lever", "play", "spin", "gamble", "press button"):
            before = shop_economy.purse(self.char)
            cmdhandler(self.char, line, callertype="object", session=self.session)
            self.assertEqual(shop_economy.purse(self.char), before - 10, (line, self.text()))
            self.finish()

        hall = races.ensure_hall_of_races()
        self.char.location = hall
        self.char.db.race = races.UNCHOSEN
        race = races.STARTER_RACES[0]["name"]
        for line in ("pick " + race, "play " + race):
            self.char.db.pending_race = None
            before = shop_economy.purse(self.char)
            cmdhandler(self.char, line, callertype="object", session=self.session)
            self.assertEqual(self.char.db.pending_race, race, (line, self.text()))
            self.assertEqual(shop_economy.purse(self.char), before)
            self.assertFalse(self.tasks)

    def test_stages_and_busy(self):
        before = shop_economy.purse(self.char)
        self.assertEqual(self.force(["SWORD"] * 3, "weapon"), "spinning")
        self.assertEqual(shop_economy.purse(self.char), before - 10)
        self.assertEqual([t[0] for t in self.tasks], [1.5, 3.0, 4.0, 5.5])
        self.assertEqual(list(self.char.contents), [])
        self.assertNotIn("slot", list(self.char.db.onboarding_steps or []))
        self.assertIsNone(sm.pull(self.char))
        self.assertIsNone(sm.pull(self.char))
        self.assertEqual(self.text().count("The wheels are still turning."), 1)
        old = list(self.tasks)
        self.finish()
        out = self.text()
        positions = [out.index(x) for x in (
            "You drop 10 gold in", "The first wheel stops: [SWORD]",
            "The second wheel stops: [SWORD]", "[SWORD] [SWORD] [SWORD]",
            "Three swords: weapon.", "You win: Iron shortsword.",
            "Starter set: 1 of 7.", "Gold left:")]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("slot", self.char.db.onboarding_steps or [])
        self.assertNotIn("[Newbie]", out)
        for _, callback, args in old:
            callback(*args)
        self.assertEqual(len(list(self.char.contents)), 1)
        self.assertEqual(shop_economy.purse(self.char), before - 10)

    def test_set_fills_missing_slots_and_completes(self):
        from commands.equipment import do_wear
        sword = sm._give(self.char, "weapon", 0)
        vest = sm._give(self.char, "body", 0)
        do_wear(self.char, vest, quiet_if_worn=True)
        rng = random.Random(4)
        pulls = 0
        while not sm.is_complete(self.char) and pulls < 100:
            shop_economy.add_purse(self.char, 10)
            sm.pull(self.char, rng)
            self.finish()
            pulls += 1
        self.assertTrue(sm.is_complete(self.char))
        owned = sm.owned_items(self.char)
        self.assertEqual({k: len(v) for k, v in owned.items()}, {k: 1 for k in sm.STARTER_SET})
        self.assertEqual(self.text().count("Your starter set is complete."), 1)
        self.assertIn("Starter set: 7 of 7.", self.text())
        for entry, objs in owned.items():
            if entry != "weapon":
                do_wear(self.char, objs[0], quiet_if_worn=True)
                self.assertTrue(objs[0].db.worn_slot, entry)

        before = shop_economy.purse(self.char)
        self.force(["BOOT"] * 3)
        self.finish()
        self.assertEqual(shop_economy.purse(self.char), before + 15)
        self.force(["GEM"] * 3, None, 2)
        self.finish()
        self.assertEqual(len(list(self.char.contents)), 7)
        self.assertTrue(sword.db.magic)
        self.assertEqual(self.text().count("Your starter set is complete."), 1)

    def test_results_match_wheels(self):
        for wheels in itertools.product(("SKULL", "BOOT", "SWORD", "COIN", "GEM"), repeat=3):
            result = sm.evaluate(wheels)
            if result == "gold":
                self.assertEqual(wheels.count("COIN"), 2)
            elif result == "junk":
                self.assertTrue(len(set(wheels)) > 1 or wheels[0] == "SKULL")
            else:
                self.assertEqual(len(set(wheels)), 1)
        for wheels, gold in (
            (["SKULL"] * 3, 0), (["SWORD", "SWORD", "BOOT"], 0),
            (["COIN", "SKULL", "COIN"], 10), (["COIN"] * 3, 200),
        ):
            before = shop_economy.purse(self.char)
            self.force(wheels)
            self.finish()
            self.assertEqual(shop_economy.purse(self.char), before - 10 + gold)

        rng = random.Random(12)
        counts = Counter()
        n = 1500
        with mock.patch.object(sm, "owned_items", return_value={k: [] for k in sm.STARTER_SET}):
            for _ in range(n):
                wheels, _, _ = sm.spin_wheels(self.char, rng)
                counts[sm.evaluate(wheels)] += 1
        gear = (counts["gear"] + counts["jackpot"]) / n
        self.assertTrue(15 <= 7 / gear <= 25, counts)
        returned = counts["gold"] * 10 + counts["coins"] * 200
        self.assertGreaterEqual(returned / (10 * n), 0.72)

        self.force(["GEM"] * 3, "ring", 2)
        self.msgs = []
        self.finish()
        out = self.text()
        self.assertIn("|cMoonstone ring|n", out)
        plain = out.replace("|cMoonstone ring|n", "Moonstone ring")
        self.assertNotIn("|", plain)
        for line in plain.splitlines():
            self.assertLessEqual(len(line), 38, line)

    def test_inventory_change_during_spin(self):
        self.force(["SWORD"] * 3, "weapon")
        sm._give(self.char, "weapon", 0)
        before = shop_economy.purse(self.char)
        self.finish()
        self.assertEqual(len(sm.owned_items(self.char)["weapon"]), 1)
        self.assertEqual(shop_economy.purse(self.char), before + 10)

    def test_cost_and_elsewhere(self):
        shop_economy.add_purse(self.char, 9 - shop_economy.purse(self.char))
        self.msgs = []
        self.assertIsNone(sm.pull(self.char))
        self.assertEqual(self.tasks, [])
        self.assertEqual(self.text(), "A pull costs 10 gold; you have 9.")
        self.char.location = self.shrine
        self.assertIsNone(sm.pull(self.char))
        self.assertEqual(shop_economy.purse(self.char), 9)

    def test_flavor_pool(self):
        self.assertGreaterEqual(len(sm.JUNK_LINES), 20)
        self.assertGreaterEqual(len(sm.WIN_LINES), 20)
        for line in sm.JUNK_LINES + sm.WIN_LINES + sm.CLINK_LINES:
            self.assertLessEqual(len(line), 38, line)
            self.assertNotIn("|", line)
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)
        for line in sm.WOBBLE_LINES:
            self.assertLessEqual(len(line % "SWORD"), 38, line)


class TestCreationAndOtherFixes(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)
        self.tasks = []

    def text(self):
        return "\n".join(str(m) for m in self.msgs if m is not None)

    def test_creation_blocks_rewards_until_leaving_hall(self):
        from commands import races as cr
        from world import achievements, character_creation, city_quests, races, shop_tour, quests

        hall = races.ensure_hall_of_races()
        dest = create_object("typeclasses.rooms.Room", key="Test starting guild")
        self.char.location = hall
        self.char.db.race = races.UNCHOSEN
        self.char.db.xp = 0
        self.char.db.ach_reboot = {}
        self.char.db.ach_incarnation = {}
        self.char.db.ach_legendary = {}
        self.char.db.onboarding_steps = []
        race = races.STARTER_RACES[0]
        pcts = {s: -30 for s in races.STATS}
        stats = races.ghost_stats()
        self.char.db.pending_race = race["name"]
        self.char.db.pending_stats = stats
        self.char.db.pending_pcts = pcts

        def run(cls):
            cmd = cls()
            cmd.caller, cmd.args, cmd.cmdstring = self.char, "", cls.key
            cmd.raw_string, cmd.session = cls.key, None
            cmd.func()

        achievements.on_roll(self.char, stats, pcts, race)
        self.assertFalse(achievements.has(self.char, "cursed_by_the_dice"))
        self.assertFalse(onboarding_quests.mark_step(self.char, "fountain"))
        onboarding_quests.checklist_text(self.char)
        self.assertEqual(list(self.char.db.onboarding_steps or []), [])
        city_quests.grant_xp(self.char, 100)
        from commands.wave3_commands import record_visit
        record_visit(self.char)
        self.assertEqual(int(self.char.db.xp or 0), 0)
        self.assertFalse(achievements.claim_server_first("first_paladin", self.char))

        with mock.patch("typeclasses.characters.adventurer_guild_start", return_value=dest), \
             mock.patch("evennia.utils.utils.delay", side_effect=lambda sec, cb, *a, **kw: self.tasks.append((cb, a))):
            run(cr.CmdAcceptRace)
        self.assertEqual(self.char.location, dest, self.text())
        self.assertTrue(character_creation.rewards_allowed(self.char))
        self.assertTrue(self.char.db.character_creation_finished)
        self.assertGreater(int(self.char.db.xp or 0), 0)
        self.assertFalse(achievements.has(self.char, "cursed_by_the_dice"))
        for cb, args in self.tasks:
            cb(*args)
        self.assertTrue(achievements.has(self.char, "cursed_by_the_dice"))
        self.assertTrue(onboarding_quests.mark_step(self.char, "fountain"))

    def test_existing_character_keeps_rewards(self):
        from world import achievements, character_creation, races
        self.char.db.race = races.STARTER_RACES[0]["name"]
        self.char.location = races.ensure_hall_of_races()
        self.assertTrue(character_creation.rewards_allowed(self.char))
        self.assertTrue(achievements.award(self.char, "cursed_by_the_dice"))

    def test_starter_monster_hp(self):
        from world import monster_grading as mg, gnosis
        room = self.room1
        for lvl, (lo, hi) in mg.STARTER_HP_RANGES.items():
            values = set()
            for _ in range(30):
                mob = create_object("typeclasses.monsters.Monster", key="test monster", location=room)
                mob.db.level = lvl
                mob.db.hp = mob.db.max_hp = 100
                mob.db.xp_reward = 123
                mg.grade_monster(mob)
                hp = int(mob.db.max_hp)
                self.assertTrue(lo <= hp <= hi, (lvl, hp))
                self.assertEqual(mob.db.hp, hp)
                self.assertEqual(mob.db.xp_reward, 123)
                mg.grade_monster(mob)
                self.assertEqual(mob.db.max_hp, hp)
                values.add(hp)
                mob.delete()
            self.assertGreater(len(values), 1)
        self.assertEqual(mg.monster_hp_for_level(6), 64)

        for mid, spec in gnosis.NEWBIE_MOBS.items():
            lvl = int(spec["level"])
            if lvl <= 5:
                mob = gnosis._spawn_newbie_mob("test", "testroom", mid, room, slot_id="test_slot_" + mid)
                lo, hi = mg.STARTER_HP_RANGES[lvl]
                self.assertTrue(lo <= mob.db.max_hp <= hi)
                self.assertEqual(mob.db.xp_reward, int(spec["xp"]))
                hp = mob.db.max_hp
                gnosis.sync_newbie_mob_stats(mob, spec)
                self.assertEqual(mob.db.max_hp, hp)
                mob.delete()
                break

        wounded = create_object("typeclasses.monsters.Monster", key="wounded", location=room)
        wounded.db.level = 2
        wounded.db.max_hp = 40
        wounded.db.hp = 20
        mg.grade_starter_hp(wounded)
        self.assertLess(wounded.db.hp, wounded.db.max_hp)
        self.assertGreater(wounded.db.hp, 0)

    def test_undead_first_kills_share_species(self):
        from world import achievements, reboot_meta

        def mob(name, undead=False):
            m = create_object("typeclasses.monsters.Monster", key=name, location=self.char.location)
            m.db.short_name = name
            m.db.is_undead = undead
            return m

        self.char.db.reboot_species_kills = None
        self.char.db.ach_trail_species = None
        groups = {
            "zombie": ("zombie rat", "a zombie cat"),
            "ghoul": ("ghoul hound", "ghoul tabby"),
            "skeleton": ("skeletal frog", "tomb skeleton"),
            "wraith": ("ash wraith", "wraith fox"),
            "ghost": ("ghostly crab", "ghost of a sailor"),
            "undead": ("undead minnow", "undead toad"),
        }
        for kind, names in groups.items():
            first, second = [mob(n, True) for n in names]
            self.assertEqual(achievements.first_kill_species(first), kind)
            self.assertEqual(achievements.first_kill_species(second), kind)
            self.assertEqual(reboot_meta.species_first_kill_bonus(self.char, first), 1.0)
            self.assertEqual(reboot_meta.species_first_kill_bonus(self.char, second), 0.0)

        rat = mob("a rat")
        rat.db.short_name = "rat"
        self.assertEqual(reboot_meta.species_first_kill_bonus(self.char, rat), 1.0)
        self.assertEqual(reboot_meta.species_first_kill_bonus(self.char, rat), 0.0)
        self.assertIsNone(achievements.undead_species(mob("crypt bone beetle")))

        rid = reboot_meta.reboot_id()
        self.char.db.reboot_species_kills = {"reboot_id": rid, "species": ["zombie_rat"]}
        self.assertEqual(reboot_meta.species_first_kill_bonus(self.char, mob("zombie cat", True)), 0.0)
