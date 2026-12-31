"""
Wave C unit tests:
1. Race-gated corpse eating (can_eat_corpse flag, Human refusal, Troll/Goblin/Vampire feast + loot spill + HP/EP/SP scaling).
2. Living corpse ecosystem (corpse metadata, Necromancer/Reaver hooks, scavenger mob feeding + loot safety + room broadcast).
3. Grave digging / corpse burial (dig grave / bury corpse, XP + piety, grave mound creation & decay, loot safety).
4. Paladin corpse purification (use purify corpse / burn corpse / purify corpse, non-Paladin refusal, SP/EP restore,
   Righteous Fervor buff, doubled bonus on undead/evil corpses, combat hook).
5. Playful socials (kick, nudge, poke, nod, bow, cheer, laugh, strictly non-combat).
6. Sovereign Achievement Rework (zero Bureaucrat / Form 44-B / Valenholm, bespoke Sovereign decrees,
   compact 1-line notification without ***** box, achievements read by title & number,
   Server-First Paladin Legendary vs second-player temporary Incarnation milestone, tier/permanence discipline).
"""

import os
import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.achievements import CmdAchievements
from commands.corpse import CmdBuryCorpse, CmdEatCorpse, CmdPurifyCorpse
from commands.emotes import try_emote
from commands.v5_commands import CmdUse
from world import achievements, combat, corpse_ecosystem as eco, monsters, races, spells


class TestWaveCCorpsesAndAchievements(EvenniaTest):
    def setUp(self):
        super().setUp()
        achievements.reset_server_first()
        self.room = create_object("typeclasses.rooms.Room", key="Valenholm Cobble Lane")
        self.player = create_object("typeclasses.characters.Character", key="Kaelen", location=self.room)
        self.other = create_object("typeclasses.characters.Character", key="Bram", location=self.room)
        combat.ensure_player_stats(self.player)
        spells.ensure_sp(self.player)
        eco.ensure_ep(self.player)
        combat.ensure_player_stats(self.other)
        spells.ensure_sp(self.other)
        eco.ensure_ep(self.other)
        self.msgs = []
        self.other_msgs = []
        self.player.msg = lambda text="", **kw: self.msgs.append(str(text))
        self.other.msg = lambda text="", **kw: self.other_msgs.append(str(text))

    def tearDown(self):
        achievements.reset_server_first()
        super().tearDown()

    def _spawn_monster(self, key="sewer rat", short_name="a sewer rat", level=3, is_undead=False, is_evil=False):
        mon = create_object("typeclasses.monsters.Monster", key=key, location=self.room)
        mon.db.short_name = short_name
        mon.db.monster_id = key.replace(" ", "_")
        mon.db.level = level
        mon.db.hp = 20 + level * 10
        mon.db.max_hp = 20 + level * 10
        mon.db.is_monster = True
        mon.db.is_undead = is_undead
        mon.db.is_evil = is_evil
        return mon

    # ------------------------------------------------------------ Item 1: Race-gated eat corpse
    def test_race_can_eat_corpse_flags(self):
        # Every race in world/races.py must expose a boolean can_eat_corpse property.
        self.assertGreaterEqual(len(races.RACES), 25)
        for key, spec in races.RACES.items():
            self.assertIn("can_eat_corpse", spec, "Missing can_eat_corpse on %s" % key)
            self.assertIsInstance(spec["can_eat_corpse"], bool)

        for feral in ("troll", "goblin", "kobold", "lizardman", "gnoll", "vampire", "minotaur"):
            self.assertTrue(races.can_eat_corpse(feral), "%s should be able to eat corpses" % feral)
        for refined in ("human", "elf", "dwarf", "hobbit", "gnome", "faerie", "celestial mage"):
            self.assertFalse(races.can_eat_corpse(refined), "%s should NOT be able to eat corpses" % refined)
        self.assertFalse(races.can_eat_corpse("Unchosen"))

    def test_eat_corpse_human_refused_and_troll_feasts_with_loot_preserved(self):
        mon = self._spawn_monster(key="sewer rat", short_name="a sewer rat", level=4)
        corpse = monsters.drop_corpse(mon)
        corpse.db.silver = 7
        corpse.db.bronze = 12
        dagger = create_object("typeclasses.objects.Object", key="rusty dagger", location=corpse)

        # Human cannot eat corpse
        self.player.db.race = "Human"
        cmd = CmdEatCorpse()
        cmd.caller = self.player
        cmd.args = "corpse"
        cmd.func()
        self.assertTrue(any("stomach turns" in m.lower() for m in self.msgs))
        self.assertEqual(corpse.location, self.room)

        # Troll can eat corpse, restores HP/EP/SP, spills loot to floor
        self.msgs.clear()
        self.player.db.race = "Troll"
        self.player.db.max_hp = 200
        self.player.db.hp = 50
        self.player.db.max_ep = 100
        self.player.db.ep = 30
        self.player.db.max_sp = 100
        self.player.db.sp = 20

        cmd2 = CmdEatCorpse()
        cmd2.caller = self.player
        cmd2.args = "corpse"
        cmd2.func()

        self.assertGreater(self.player.db.hp, 50)
        self.assertGreater(self.player.db.ep, 30)
        self.assertGreater(self.player.db.sp, 20)
        self.assertTrue(any("devour" in m.lower() for m in self.msgs))
        # Loot was dropped onto room floor, never destroyed!
        self.assertEqual(dagger.location, self.room)
        coin_piles = [o for o in self.room.contents if getattr(o.db, "is_coin_pile", False)]
        self.assertEqual(len(coin_piles), 1)
        self.assertEqual(coin_piles[0].db.silver, 7)
        self.assertEqual(coin_piles[0].db.bronze, 12)
        # Corpse consumed
        self.assertFalse(any(getattr(o.db, "is_corpse", False) for o in self.room.contents))

    # ------------------------------------------------------------ Item 2: Corpse metadata & Scavengers
    def test_corpse_metadata_and_necro_hooks(self):
        mon = self._spawn_monster(key="crypt skeleton", short_name="a crypt skeleton", level=6, is_undead=True, is_evil=True)
        corpse = monsters.drop_corpse(mon)
        self.assertEqual(corpse.db.mob_level, 6)
        self.assertEqual(corpse.db.mob_key, "crypt_skeleton")
        self.assertTrue(corpse.db.is_undead)
        self.assertTrue(corpse.db.is_evil)
        self.assertTrue(corpse.db.necro_reagent_ready)
        self.assertTrue(corpse.db.can_animate_zombie)
        self.assertTrue(eco.can_animate_corpse(corpse))

        ok, msg = eco.harvest_necro_reagent(self.player, corpse)
        self.assertTrue(ok)
        self.assertIn("bone essence", msg.lower())
        self.assertFalse(corpse.db.necro_reagent_ready)

    def test_scavenger_feeds_on_unburied_corpse_and_preserves_loot(self):
        prey = self._spawn_monster(key="sewer rat", short_name="a sewer rat", level=2)
        corpse = monsters.drop_corpse(prey)
        corpse.db.bronze = 9
        ring = create_object("typeclasses.objects.Object", key="brass ring", location=corpse)
        prey.delete()

        mongrel = self._spawn_monster(key="stray mongrel", short_name="a stray mongrel", level=2)
        mongrel.db.max_hp = 50
        mongrel.db.hp = 20

        fed = eco.scavenger_feed_tick(now=time.time() + 30, force=True)
        self.assertEqual(fed, 1)
        self.assertGreater(mongrel.db.hp, 20)
        self.assertEqual(ring.location, self.room)
        self.assertFalse(any(getattr(o.db, "is_corpse", False) for o in self.room.contents))
        self.assertTrue(any("tears into the corpse" in m.lower() for m in self.msgs))

    # ------------------------------------------------------------ Item 3: dig grave / bury corpse
    def test_dig_grave_and_bury_corpse(self):
        mon = self._spawn_monster(key="alley cat", short_name="an alley cat", level=3)
        corpse = monsters.drop_corpse(mon)
        corpse.db.silver = 3
        xp_before = int(self.player.db.xp or 0)

        cmd = CmdBuryCorpse()
        cmd.caller = self.player
        cmd.args = "grave"
        cmd.func()

        self.assertGreater(int(self.player.db.xp or 0), xp_before)
        self.assertEqual(int(self.player.db.piety or 0), 1)
        self.assertFalse(any(getattr(o.db, "is_corpse", False) for o in self.room.contents))
        mounds = [o for o in self.room.contents if getattr(o.db, "is_grave_mound", False)]
        self.assertEqual(len(mounds), 1)
        # Coins preserved on floor
        coin_piles = [o for o in self.room.contents if getattr(o.db, "is_coin_pile", False)]
        self.assertEqual(len(coin_piles), 1)
        # Mound cleans up after decay
        removed = eco.cleanup_grave_mounds(now=time.time() + 300)
        self.assertEqual(removed, 1)

    # ------------------------------------------------------------ Item 4: Paladin Corpse Purification
    def test_paladin_purify_corpse_and_undead_double_bonus(self):
        # Non-Paladin refused
        mon1 = self._spawn_monster(key="sewer rat", short_name="a sewer rat", level=3)
        c1 = monsters.drop_corpse(mon1)
        self.player.db.char_class = "Adventurer"
        cmd = CmdPurifyCorpse()
        cmd.caller = self.player
        cmd.args = "corpse"
        cmd.func()
        self.assertTrue(any("only sworn paladins" in m.lower() for m in self.msgs))
        self.assertEqual(c1.location, self.room)

        # Paladin via 'use purify corpse' on ordinary corpse
        self.msgs.clear()
        self.player.db.char_class = "Paladin"
        self.player.db.max_sp = 100
        self.player.db.sp = 10
        self.player.db.max_ep = 100
        self.player.db.ep = 10
        use_cmd = CmdUse()
        use_cmd.caller = self.player
        use_cmd.args = "purify corpse"
        use_cmd.func()

        self.assertTrue(any("silver-gold flame" in m.lower() for m in self.msgs))
        self.assertGreater(self.player.db.sp, 10)
        self.assertGreater(self.player.db.ep, 10)
        fervor_normal = eco.righteous_fervor_bonuses(self.player)
        self.assertTrue(fervor_normal["active"])
        self.assertFalse(fervor_normal["doubled"])
        self.assertAlmostEqual(fervor_normal["damage_mult"], 1.15)

        # Paladin via 'burn corpse' on undead corpse gets DOUBLED fervor
        self.msgs.clear()
        undead = self._spawn_monster(key="crypt ghoul", short_name="a crypt ghoul", level=5, is_undead=True, is_evil=True)
        c2 = monsters.drop_corpse(undead)
        cmd2 = CmdPurifyCorpse()
        cmd2.caller = self.player
        cmd2.args = "corpse"
        cmd2.func()

        self.assertTrue(any("doubled" in m.lower() for m in self.msgs))
        fervor_undead = eco.righteous_fervor_bonuses(self.player)
        self.assertTrue(fervor_undead["active"])
        self.assertTrue(fervor_undead["doubled"])
        self.assertGreater(fervor_undead["damage_mult"], fervor_normal["damage_mult"])
        self.assertGreater(fervor_undead["hit_bonus"], fervor_normal["hit_bonus"])

    # ------------------------------------------------------------ Item 5: Playful Socials
    def test_playful_socials_kick_nudge_poke_non_combat(self):
        rat = self._spawn_monster(key="sewer rat", short_name="a sewer rat", level=1)

        # nudge player
        self.assertTrue(try_emote(self.player, "nudge Bram"))
        self.assertTrue(any("nudge bram in the ribs" in m.lower() for m in self.msgs))
        self.assertTrue(any("kaelen nudges you in the ribs" in m.lower() for m in self.other_msgs))

        # kick monster now provokes instant monster aggro (tiered consequences)
        self.msgs.clear()
        self.assertTrue(try_emote(self.player, "kick sewer rat"))
        self.assertTrue(any("boot to the flank" in m.lower() for m in self.msgs))
        self.assertTrue(combat.in_combat(self.player))
        combat.stop_combat(self.player)

        # kick player (playful)
        self.msgs.clear()
        self.other_msgs.clear()
        self.assertTrue(try_emote(self.player, "kick Bram"))
        self.assertTrue(any("playful kick in the shin" in m.lower() for m in self.msgs))
        self.assertTrue(any("gives you a playful kick in the shin" in m.lower() for m in self.other_msgs))

        # poke, nod, bow, cheer, laugh all work
        for social in ("poke Bram", "nod Bram", "bow Bram", "cheer", "laugh"):
            self.assertTrue(try_emote(self.player, social), "Social failed: %s" % social)

    # ------------------------------------------------------------ Item 6: Sovereign Achievements
    def test_sovereign_achievements_compact_notice_decree_and_server_first(self):
        # First player ever to join Paladin gets Server-First Legendary Boon
        self.player.db.race = "Human"
        self.player.db.char_class = "Paladin"
        self.msgs.clear()
        achievements.on_join_guild(self.player, "Paladin")

        self.assertTrue(achievements.has(self.player, "first_paladin"))
        self.assertEqual(achievements.ACHIEVEMENTS["first_paladin"]["lifespan"], "legendary")
        # Compact 1-line notification, NO ***** banner box!
        self.assertEqual(len(self.msgs), 1)
        notice = self.msgs[0]
        self.assertIn("[Achievement]", notice)
        self.assertIn("First Oath of the Silver Dawn", notice)
        self.assertIn("Type |wach|n to read.", notice)
        self.assertNotIn("*****", notice)
        self.assertNotIn("\n", notice)

        # achievements read <title> and <number> show full bespoke Sovereign decree
        self.msgs.clear()
        cmd = CmdAchievements()
        cmd.caller = self.player
        cmd.args = "read First Oath of the Silver Dawn"
        cmd.func()
        decree = "\n".join(self.msgs)
        self.assertIn("ROYAL DECREE OF VALENHOLM", decree)
        self.assertIn("High Sovereign Valen", decree)
        self.assertNotIn("Bureaucrat", decree)
        self.assertNotIn("Form 44-B", decree)
        self.assertNotIn("Illium", decree)

        self.msgs.clear()
        cmd_num = CmdAchievements()
        cmd_num.caller = self.player
        cmd_num.args = "read 1"
        cmd_num.func()
        self.assertIn("First Oath of the Silver Dawn", "\n".join(self.msgs))

        # Second player to join Paladin gets temporary Incarnation 'Oathbound', NOT Server-First Legendary
        self.other.db.race = "Dwarf"
        self.other.db.char_class = "Paladin"
        self.other_msgs.clear()
        achievements.on_join_guild(self.other, "Paladin")

        self.assertFalse(achievements.has(self.other, "first_paladin"))
        self.assertTrue(achievements.has(self.other, "oathbound"))
        self.assertEqual(achievements.ACHIEVEMENTS["oathbound"]["lifespan"], "incarnation")
        self.assertIn("[Achievement]", self.other_msgs[0])
        self.assertIn("Oathbound", self.other_msgs[0])

    def test_zero_bureaucrat_form44b_or_illium_in_achievements(self):
        base = "/workspace/reddragon/game"
        for rel in ("world/achievements.py", "commands/achievements.py"):
            with open(os.path.join(base, rel), encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("Bureaucrat", text, "Bureaucrat leaked in %s" % rel)
            self.assertNotIn("Form 44-B", text, "Form 44-B leaked in %s" % rel)
            self.assertNotIn("form_44b", text.lower(), "form_44b leaked in %s" % rel)
            # No player-facing Valenholm strings (internal room tag 'illium_id' is allowed)
            for line in text.splitlines():
                if "illium_id" in line:
                    continue
                self.assertNotIn("illium", line.lower(), "Illium leaked in %s: %s" % (rel, line))

        # Tier discipline: every legendary achievement must be either server_first or late_game.
        for slug, spec in achievements.ACHIEVEMENTS.items():
            if spec["lifespan"] == "legendary":
                self.assertTrue(
                    spec.get("server_first") or spec.get("late_game"),
                    "Legendary achievement %s must be server_first or late_game" % slug,
                )
