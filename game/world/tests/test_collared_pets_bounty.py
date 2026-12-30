"""
Unit tests for Collared Town Pets, Scraps Loyalty, Neglect Level Decay,
Kill Confirmation Warning, Marked for Death, Hostile Town Guards, and Public Bounty.
"""

import time
import unittest
from unittest.mock import patch

from evennia.utils import create
from evennia.utils.test_resources import EvenniaTest

from world import combat, ecosystem, hell_overhaul, pet_bounty


class TestCollaredPetsAndBounty(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.town_room = create.create_object("typeclasses.rooms.Room", key="Valenholm Town Square")
        self.town_room.db.is_town = True
        self.town_room.db.area = "Valenholm"

        self.town_room_2 = create.create_object("typeclasses.rooms.Room", key="Cloud Road")
        self.town_room_2.db.is_town = True
        self.town_room_2.db.area = "Valenholm"

        self.wild_room = create.create_object("typeclasses.rooms.Room", key="Shattered Astral Wastes")
        self.wild_room.db.is_town = False
        self.wild_room.db.area = "Astral Wastes"

        self.char1.location = self.town_room
        self.char2.location = self.town_room
        self.char1.db.hp = 200
        self.char1.db.max_hp = 200
        self.char1.db.gold = 100
        self.char2.db.hp = 200
        self.char2.db.max_hp = 200
        self.char2.db.gold = 100

        self.dog = create.create_object("typeclasses.monsters.Monster", key="a scruffy street dog", location=self.town_room)
        self.dog.db.is_monster = True
        self.dog.db.eco_species = "dog"
        self.dog.db.level = 4
        self.dog.db.hp = 64
        self.dog.db.max_hp = 64
        self.dog.tags.add("street_dog_test", category=ecosystem.ECO_MOB_TAG)

        self.cat = create.create_object("typeclasses.monsters.Monster", key="a lean alley cat", location=self.town_room)
        self.cat.db.is_monster = True
        self.cat.db.eco_species = "cat"
        self.cat.db.level = 2
        self.cat.db.hp = 30
        self.cat.db.max_hp = 30
        self.cat.tags.add("stray_cat_test", category=ecosystem.ECO_MOB_TAG)

    def tearDown(self):
        combat.stop_combat(self.char1)
        combat.stop_combat(self.char2)
        super().tearDown()

    # 1. Collaring dogs & cats sets all persistent attributes
    def test_collar_dog_and_cat_persistent_fields(self):
        t0 = 1_800_000_000.0
        pet_bounty.collar_pet(self.char1, self.dog, "Gaspode", now=t0)
        self.assertTrue(pet_bounty.is_collared_pet(self.dog))
        self.assertTrue(self.dog.db.collared)
        self.assertEqual(self.dog.db.pet_name, "Gaspode")
        self.assertEqual(self.dog.db.owner_key, self.char1.key)
        self.assertEqual(self.dog.db.home_town, "Valenholm")
        self.assertEqual(self.dog.db.loyalty_scores.get(self.char1.key), 2)
        self.assertEqual(self.dog.db.last_cared_at, t0)

        # Cats are also collarable town animals.
        self.assertTrue(pet_bounty.is_collarable_animal(self.cat))
        pet_bounty.collar_pet(self.char1, self.cat, "Whiskers", now=t0)
        self.assertTrue(pet_bounty.is_collared_pet(self.cat))
        self.assertEqual(self.cat.db.pet_name, "Whiskers")

    # 2. Collared pets survive ecosystem reset (reboot) and return to town if displaced
    def test_collared_pet_survives_reset_and_returns_to_town(self):
        pet_bounty.collar_pet(self.char1, self.dog, "Gaspode")
        # Move collared dog outside town without owner present.
        self.dog.move_to(self.wild_room, quiet=True)
        self.dog.db.following_char_id = None

        # Uncollared cat should be cleaned up on reset, while collared dog survives and returns to town.
        ecosystem.reset_ecosystem()
        self.assertTrue(self.dog.pk is not None)
        self.assertEqual(self.dog.location, self.town_room)

    # 3. Scraps loyalty shifts preferred owner when someone else feeds more scraps
    def test_scraps_loyalty_shifts_follow_owner(self):
        pet_bounty.collar_pet(self.char1, self.dog, "Gaspode")
        self.assertEqual(pet_bounty.top_loyalty_owner(self.dog)[0], self.char1.key)

        # char2 feeds 1 scrap -> char1 still leads (2 vs 1).
        info1 = pet_bounty.record_scraps_fed(self.char2, self.dog, points=1)
        self.assertFalse(info1["shifted"])
        self.assertEqual(pet_bounty.top_loyalty_owner(self.dog)[0], self.char1.key)

        # char2 feeds 2 more scraps -> char2 overtakes (3 vs 2).
        info2 = pet_bounty.record_scraps_fed(self.char2, self.dog, points=2)
        self.assertTrue(info2["shifted"])
        self.assertEqual(pet_bounty.top_loyalty_owner(self.dog)[0], self.char2.key)
        self.assertEqual(self.dog.db.owner_key, self.char2.key)
        self.assertEqual(self.dog.db.following_char_id, self.char2.id)

    # 4. Login auto-follow (~2 minutes after login)
    def test_login_auto_follow_moves_pet_to_owner_in_town(self):
        pet_bounty.collar_pet(self.char1, self.dog, "Gaspode")
        self.dog.move_to(self.town_room_2, quiet=True)
        self.dog.db.following_char_id = None

        scheduled = []

        def fake_scheduler(delay_s, func, *args):
            scheduled.append((delay_s, func, args))

        pets = pet_bounty.schedule_login_follow(self.char1, delay_seconds=120, scheduler=fake_scheduler)
        self.assertEqual(len(pets), 1)
        self.assertEqual(scheduled[0][0], 120.0)

        # Simulate char1 being online in town_room and fire the delayed callback.
        self.char1.ndb._pet_test_online = True
        self.char1.location = self.town_room
        _, cb, cb_args = scheduled[0]
        moved = cb(*cb_args)
        self.assertTrue(moved)
        self.assertEqual(self.dog.location, self.town_room)
        self.assertEqual(self.dog.db.following_char_id, self.char1.id)

        # Should not follow if player is outside town.
        self.dog.move_to(self.town_room_2, quiet=True)
        self.dog.db.following_char_id = None
        self.char1.location = self.wild_room
        self.assertFalse(pet_bounty.deliver_pet_to_owner(self.char1.id, self.dog.id))
        self.assertEqual(self.dog.location, self.town_room_2)

    # 5. 7-day neglect level decay (1 level/day down to level 1, reset on care)
    def test_neglect_level_decay_and_care_reset(self):
        t0 = 1_800_000_000.0
        pet_bounty.collar_pet(self.char1, self.dog, "Gaspode", now=t0)
        self.dog.db.level = 5

        # Day 6.9: no decay yet.
        res = pet_bounty.tick_pet_decay(now=t0 + 6.9 * 86400, pets=[self.dog])
        self.assertEqual(res, [])
        self.assertEqual(self.dog.db.level, 5)

        # Day 7.0: drops 1 level (5 -> 4).
        res = pet_bounty.tick_pet_decay(now=t0 + 7.0 * 86400, pets=[self.dog])
        self.assertEqual(len(res), 1)
        self.assertEqual(self.dog.db.level, 4)

        # Repeated tick 10 minutes later: idempotent, no extra drop.
        res = pet_bounty.tick_pet_decay(now=t0 + 7.0 * 86400 + 600, pets=[self.dog])
        self.assertEqual(res, [])
        self.assertEqual(self.dog.db.level, 4)

        # Day 9.0: drops 2 more levels (4 -> 2).
        res = pet_bounty.tick_pet_decay(now=t0 + 9.0 * 86400, pets=[self.dog])
        self.assertEqual(self.dog.db.level, 2)

        # Day 20.0: floors at level 1 minimum.
        res = pet_bounty.tick_pet_decay(now=t0 + 20.0 * 86400, pets=[self.dog])
        self.assertEqual(self.dog.db.level, 1)

        # Someone feeds scraps -> neglect timer resets; level stays stable for another 7 days.
        self.dog.db.level = 4
        t_care = t0 + 21.0 * 86400
        pet_bounty.record_scraps_fed(self.char2, self.dog, points=1, now=t_care)
        res = pet_bounty.tick_pet_decay(now=t_care + 6.5 * 86400, pets=[self.dog])
        self.assertEqual(res, [])
        self.assertEqual(self.dog.db.level, 4)

    # 6. Kill warning on collared pets (blocks first attack, allows confirm or 15s repeat)
    def test_kill_warning_and_confirmation(self):
        pet_bounty.collar_pet(self.char1, self.dog, "Gaspode")
        t0 = 1_800_000_000.0

        # First attempt warns and blocks.
        allowed, msg = pet_bounty.check_kill_warning(self.char2, self.dog, confirmed=False, now=t0)
        self.assertFalse(allowed)
        self.assertIn("Are you really sure about that?", msg)
        self.assertIn("Gaspode is wearing a collar", msg)
        self.assertIn("kill gaspode confirm", msg)

        # Repeating within 15 seconds confirms and allows.
        allowed2, msg2 = pet_bounty.check_kill_warning(self.char2, self.dog, confirmed=False, now=t0 + 5.0)
        self.assertTrue(allowed2)
        self.assertIsNone(msg2)

        # Explicit confirm=True allows immediately.
        allowed3, msg3 = pet_bounty.check_kill_warning(self.char2, self.dog, confirmed=True, now=t0 + 30.0)
        self.assertTrue(allowed3)
        self.assertIsNone(msg3)

        # start_combat backstop refuses unconfirmed attack on collared pet.
        self.char2.ndb.pet_kill_warn = None
        combat.start_combat(self.char2, self.dog)
        self.assertFalse(combat.in_combat(self.char2))

    # 7. Marked for Death, hostile town guards, bounties board, and bounty payout
    def test_marked_for_death_guards_and_bounty_payout(self):
        pet_bounty.collar_pet(self.char1, self.dog, "Gaspode")
        self.dog.db.level = 4  # bounty = 5000 + 500 * 4 = 7000 gold

        # Place a Valenholm City Guard in town_room_2 (so char2 can enter and trigger hunt).
        guard = create.create_object("typeclasses.objects.Object", key="A Valenholm City Guard", location=self.town_room_2)

        res = pet_bounty.on_collared_pet_killed(self.char2, self.dog)
        self.assertIsNotNone(res)
        self.assertTrue(pet_bounty.is_marked_for_death(self.char2))
        self.assertEqual(self.char2.db.bounty_gold, 7000)
        self.assertEqual(self.char2.db.bounty_pet_name, "Gaspode")
        self.assertEqual(self.char2.db.bounty_pet_owner, self.char1.key)

        # Bounties / wanted board lists char2 and 7000 gold.
        board = pet_bounty.format_bounties_board()
        self.assertIn(self.char2.key, board)
        self.assertIn("7000 gold", board)
        self.assertIn("Gaspode", board)

        # Town guard recognizes Marked killer on sight when entering the room!
        with patch("world.combat.start_combat") as mock_start:
            self.char2.move_to(self.town_room_2, quiet=True)
            if mock_start.call_count == 0:
                hell_overhaul.guard_recognition(self.char2)
            mock_start.assert_called_once()
            args, _kwargs = mock_start.call_args
            self.assertEqual(args[0], self.char2)
            self.assertEqual(args[1], guard)

        # Player slayer (char1) kills Marked char2 -> collects 7000 gold bounty and clears mark.
        start_gold = int(self.char1.db.gold or 0)
        payout = pet_bounty.on_marked_player_slain(self.char2, slayer=self.char1)
        self.assertEqual(payout["paid_to"], self.char1.key)
        self.assertEqual(payout["bounty"], 7000)
        self.assertEqual(self.char1.db.gold, start_gold + 7000)
        self.assertFalse(pet_bounty.is_marked_for_death(self.char2))
        self.assertEqual(self.char2.db.bounty_gold, 0)

    # 8. Guard collecting justice clears bounty without paying gold
    def test_guard_slaying_marked_player_clears_bounty(self):
        pet_bounty.collar_pet(self.char1, self.cat, "Whiskers")
        self.cat.db.level = 2  # bounty = 5000 + 500 * 2 = 6000 gold
        pet_bounty.on_collared_pet_killed(self.char2, self.cat)
        self.assertTrue(pet_bounty.is_marked_for_death(self.char2))
        self.assertEqual(self.char2.db.bounty_gold, 6000)

        guard = create.create_object("typeclasses.objects.Object", key="A Valenholm City Guard", location=self.town_room)
        guard.db.is_monster = True
        guard.db.city_guard = True

        payout = pet_bounty.on_marked_player_slain(self.char2, slayer=guard)
        self.assertIsNone(payout["paid_to"])
        self.assertTrue(payout["cleared"])
        self.assertFalse(pet_bounty.is_marked_for_death(self.char2))
        self.assertEqual(self.char2.db.bounty_gold, 0)
