"""Tests for party dice, party hints and party coordination."""

from unittest import mock

from evennia.utils.create import create_object

from commands import party as cmd_party
from commands.equipment import give_item
from world import combat, first_steps, party_dice, party_hints, party_social, party_system
from world import test_party_system as base


class TestPartyDice(base._PartyBase):
    def call(self, command, args="", caller=None, **kwargs):
        # Evennia returns the caller's messages instead of passing them to msg().
        caller = caller or self.char1
        out = super().call(command, args, caller=caller, **kwargs)
        if out and caller.key in self.msgs:
            self.msgs[caller.key].append(out)
        return out

    def setUp(self):
        super().setUp()
        self.make_party([self.tank, self.c])
        self.clear()

    def clear(self):
        for ch in self.players:
            self.msgs[ch.key].clear()

    def item(self, name="a black sword", location=None):
        obj = create_object("typeclasses.items.GameItem", key=name,
                            location=location or self.leader)
        obj.db.slot = "weapon"
        obj.db.category = "weapon"
        return obj

    def reset_cooldowns(self):
        for ch in self.players:
            ch.attributes.add("party_dice_cooldowns", {})
        party_system._registry().attributes.add("party_dice_cooldowns", {})

    def roll(self, values, args="", caller=None):
        with mock.patch("world.party_dice.dice.roll", side_effect=list(values)) as rolled:
            self.call(cmd_party.CmdPartyDice(), args, caller=caller or self.leader)
        return rolled

    def test_whole_party_rolls_and_item_stays_until_given(self):
        sword = self.item()
        self.tank.location = self.room2
        rolled = self.roll([20, 91, 55], "black sword")
        self.assertEqual(rolled.call_count, 3)
        for ch in (self.leader, self.tank, self.c):
            text = self.text(ch)
            self.assertIn("Hero1: 20", text)
            self.assertIn("Hero2: 91", text)
            self.assertIn("Hero2 wins the black sword.", text)
        self.assertNotIn("Hero2 wins", self.text(self.d))
        self.assertEqual(sword.location, self.leader)
        self.assertIn("give black sword to Hero2", self.text(self.leader))
        self.tank.location = self.room1
        give_item(self.leader, sword, self.tank)
        self.assertEqual(sword.location, self.tank)

    def test_only_top_ties_reroll(self):
        calls = self.roll([80, 30, 80, 40, 40, 12, 65])
        self.assertEqual(calls.call_count, 7)
        text = self.text(self.leader)
        self.assertIn("Tie at the top.", text)
        self.assertEqual(text.count("Hero2:"), 1)
        self.assertIn("Hero3 wins the roll.", text)

    def test_plain_roll_and_missing_item(self):
        self.roll([5, 6, 7], "missing axe")
        self.assertIn("Hero3 wins the roll.", self.text(self.tank))
        self.assertNotIn("missing axe", self.text(self.tank))
        self.assertIn("You aren't carrying missing axe", self.text(self.leader))

    def test_cooldown_and_visible_reroll(self):
        sword = self.item()
        self.item("a silver ring")
        self.roll([90, 10, 20], "black sword")
        with mock.patch("world.party_dice.dice.roll", side_effect=AssertionError("unexpected roll")) as rolled:
            self.call(cmd_party.CmdPartyDice(), "", caller=self.leader)
            rolled.assert_not_called()
        sword.move_to(self.tank, quiet=True)
        with mock.patch("world.party_dice.dice.roll", side_effect=AssertionError("unexpected roll")) as rolled:
            self.call(cmd_party.CmdPartyDice(), "black sword", caller=self.tank)
            rolled.assert_not_called()
        self.assertIn("dice need", self.text(self.tank))
        sword.move_to(self.leader, quiet=True)
        self.reset_cooldowns()
        self.clear()
        self.roll([10, 99, 20], "black sword")
        text = self.text(self.c)
        self.assertIn("New roll for the black sword.", text)
        self.assertIn("Earlier winner: Hero1.", text)

    def test_log_keeps_last_ten(self):
        for i in range(12):
            self.reset_cooldowns()
            self.roll([1, 3, 2] if i == 0 else [3 + i, 3, 2])
        party = party_system.party_of(self.leader)
        self.assertEqual(len(party["dice_log"]), 10)
        self.clear()
        self.call(cmd_party.CmdParty(), "dice log", caller=self.tank)
        text = self.text(self.tank)
        self.assertIn("12.", text)
        self.assertNotIn("\n2. ", text)
        self.assertEqual(party_system.party_of(self.leader)["dice_count"], 12)

    def test_requires_party_and_rolls_range(self):
        self.call(cmd_party.CmdPartyDice(), "", caller=self.d)
        self.assertIn("not in a party", self.text(self.d))
        for _ in range(30):
            rounds, winner, high = party_dice.resolve_rolls([self.leader, self.tank])
            for rnd in rounds:
                for _, value in rnd:
                    self.assertTrue(1 <= value <= 100)
        quips = party_dice.WINNER_QUIPS + party_dice.LOSER_QUIPS
        self.assertGreaterEqual(len(set(quips)), 20)
        for q in quips:
            self.assertNotIn("|", q)
            self.assertNotRegex(q, "[\u2013\u2014]")


class TestPartyHints(base._PartyBase):
    def call(self, command, args="", caller=None, **kwargs):
        # Evennia returns the caller's messages instead of passing them to msg().
        caller = caller or self.char1
        out = super().call(command, args, caller=caller, **kwargs)
        if out and caller.key in self.msgs:
            self.msgs[caller.key].append(out)
        return out

    def setUp(self):
        super().setUp()

    def clear(self):
        for ch in self.players:
            self.msgs[ch.key].clear()

    def join(self):
        self.call(cmd_party.CmdParty(), "create Raiders", caller=self.leader)
        self.call(cmd_party.CmdParty(), "join Hero1", caller=self.tank)

    def test_create_and_join_show_once(self):
        self.join()
        created = self.text(self.leader)
        joined = self.text(self.tank)
        self.assertLess(created.index("You form Raiders"), created.index("party invite <player>"))
        self.assertLess(joined.index("You join Raiders"), joined.index("party invite <player>"))
        for text in (created, joined):
            self.assertIn("Position 1 takes all physical hits.", text)
            self.assertIn("party position <player> <1-6>", text)
            self.assertIn("party follow", text)
            self.assertIn("pt <message>", text)
            self.assertIn("party leave", text)
            self.assertNotIn("|", text)
        self.call(cmd_party.CmdParty(), "leave", caller=self.tank)
        self.clear()
        self.call(cmd_party.CmdParty(), "join Hero1", caller=self.tank)
        self.assertNotIn("party follow", self.text(self.tank))
        self.call(cmd_party.CmdParty(), "help", caller=self.tank)
        self.assertIn("party follow", self.text(self.tank))
        self.assertIn("party dice <item>", self.text(self.tank))

    def test_disable_and_learned_hints(self):
        self.tank.db.first_steps_done = ["party_follow"]
        self.join()
        self.assertNotIn("To walk with your leader", self.text(self.tank))
        self.call(cmd_party.CmdParty(), "hints off", caller=self.leader)
        self.clear()
        mob = self.mob()
        combat.start_combat(self.leader, mob, announce=False)
        self.assertNotIn("party assist", self.text(self.leader))
        self.assertIn("party assist", self.text(self.tank))
        self.call(cmd_party.CmdParty(), "help", caller=self.leader)
        self.assertIn("HOLM party guide", self.text(self.leader))
        self.call(cmd_party.CmdParty(), "hints on", caller=self.leader)
        self.assertTrue(party_hints.enabled(self.leader))
        first_steps.toggle_text(self.c, "off")
        self.assertFalse(party_hints.enabled(self.c))

    def test_first_fight_boss_loot_and_death(self):
        self.join()
        self.clear()
        mob = self.mob("dragon")
        mob.db.is_boss = True
        combat.start_combat(self.leader, mob, announce=False)
        for ch in (self.leader, self.tank):
            self.assertIn("party assist", self.text(ch))
            self.assertIn("share XP", self.text(ch))
        self.clear()
        combat.stop_combat(self.leader)
        combat.start_combat(self.leader, mob, announce=False)
        self.assertNotIn("party assist", self.text(self.tank))

        ctx = party_hints.before_kill(self.leader, mob)
        corpse = create_object("typeclasses.monsters.Corpse", key="corpse", location=self.room1)
        corpse.db.is_corpse = True
        sword = create_object("typeclasses.items.GameItem", key="a black sword", location=corpse)
        sword.db.slot = "weapon"
        party_hints.after_kill(ctx)
        self.assertIn("party dice black sword", self.text(self.leader))
        self.assertIn("party dice black sword", self.text(self.tank))
        self.clear()
        sword.move_to(self.leader, quiet=True)
        self.assertNotIn("party dice", self.text(self.leader))

        combat.player_died(self.tank, mob)
        self.assertIn("You died. The party is still", self.text(self.tank))
        self.clear()
        self.tank.db.in_hell = False
        combat.player_died(self.tank, mob)
        self.assertNotIn("You died. The party is still", self.text(self.tank))

    def test_actual_boss_death_and_pickup(self):
        self.join()
        self.clear()
        mob = self.mob("giant")
        mob.db.is_boss = True

        def drop(monster, *args, **kwargs):
            corpse = create_object("typeclasses.monsters.Corpse", key="giant corpse",
                                   location=monster.location)
            corpse.db.is_corpse = True
            ring = create_object("typeclasses.items.GameItem", key="a gold ring", location=corpse)
            ring.db.slot = "left finger"
            return corpse

        with mock.patch("world.monsters.drop_corpse", side_effect=drop):
            combat.monster_died(self.leader, mob)
        self.assertIn("party dice gold ring", self.text(self.leader))
        self.assertIn("party dice gold ring", self.text(self.tank))

    def test_pickup_fallback(self):
        self.join()
        self.clear()
        ring = create_object("typeclasses.items.GameItem", key="a gold ring", location=self.room1)
        ring.db.party_boss_loot = [party_system.party_of(self.leader)["id"]]
        ring.move_to(self.tank, quiet=True)
        self.assertIn("party dice gold ring", self.text(self.tank))

    def test_chat_is_private(self):
        self.join()
        self.tank.location = self.room2
        self.clear()
        self.call(cmd_party.CmdPartyChat(), "hello friends", caller=self.leader)
        self.assertIn("hello friends", self.text(self.tank))
        self.assertIn("|mparty|n", self.text(self.tank))
        self.assertNotIn("hello friends", self.text(self.c))
        pid = party_system.party_of(self.leader)["id"]
        self.call(cmd_party.CmdParty(), "leave", caller=self.tank)
        self.clear()
        cmd = cmd_party.CmdParty()
        self.call(cmd, "chat anyone here", caller=self.leader)
        self.assertNotIn("anyone here", self.text(self.tank))
        self.call(cmd_party.CmdParty(), "disband", caller=self.leader)
        self.assertIsNone(party_social._channel(pid))

    def test_assist_and_follow(self):
        self.join()
        mob = self.mob()
        combat.start_combat(self.leader, mob, announce=False)
        self.call(cmd_party.CmdParty(), "assist", caller=self.tank)
        self.assertEqual(self.tank.ndb.combat_target, mob)
        combat.stop_combat(self.leader)
        combat.stop_combat(self.tank)

        exit_obj = create_object("typeclasses.exits.Exit", key="partyway",
                                 location=self.room1, destination=self.room2)
        self.call(cmd_party.CmdParty(), "join Hero1", caller=self.c)
        self.call(cmd_party.CmdParty(), "follow", caller=self.tank)
        self.call(cmd_party.CmdParty(), "follow Hero2", caller=self.c)
        self.call(cmd_party.CmdParty(), "follow Hero2", caller=self.leader)
        self.assertIn("circles", self.text(self.leader))
        # An offline follower stays behind.
        exit_obj.at_traverse(self.leader, self.room2)
        self.assertEqual(self.leader.location, self.room2)
        self.assertEqual(self.tank.location, self.room1)
        exit_obj.location = self.room1
        self.leader.location = self.room1
        from world import delayed_followers
        with mock.patch.object(type(self.tank.sessions), "count", return_value=1):
            exit_obj.at_traverse(self.leader, self.room2)
            self.assertEqual(self.tank.location, self.room1)
            delayed_followers.arrive(self.tank.pk)
            delayed_followers.arrive(self.c.pk)
        self.assertEqual(self.tank.location, self.room2)
        self.assertEqual(self.c.location, self.room2)

        back = create_object("typeclasses.exits.Exit", key="partyback",
                             location=self.room2, destination=self.room1)
        back.locks.add("traverse:id(%d) OR id(%d)" % (self.leader.id, self.c.id))
        with mock.patch.object(type(self.tank.sessions), "count", return_value=1):
            back.at_traverse(self.leader, self.room1)
            if delayed_followers.pending(self.c):
                delayed_followers.arrive(self.c.pk)
        self.assertIn("You cannot follow Hero1", self.text(self.tank).replace("\n", " "))
        self.assertEqual(self.leader.location, self.room1)
        self.assertEqual(self.tank.location, self.room2)

    def test_help_and_hint_text(self):
        from commands.smart_help import CmdSmartHelp

        out = self.call(CmdSmartHelp(), "pdice", caller=self.leader)
        self.assertIn("Roll party dice", out)
        out = self.call(CmdSmartHelp(), "party", caller=self.leader)
        self.assertIn("HOLM party guide", out)
        for hid in party_hints.HINTS:
            text = party_hints.format_hint(hid)
            self.assertNotIn("|", text)
            self.assertNotRegex(text, "[\u2013\u2014]")
            for line in text.splitlines():
                self.assertLessEqual(len(line), 38, line)
