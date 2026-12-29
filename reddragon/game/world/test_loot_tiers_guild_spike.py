"""Tests for the Gnosis loot split, the second guild power spike and party XP."""

import random

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import combat, guild_spike, loot_regions, monster_grading, monsters, party_xp


def _mob(room, key="a farm goose", level=3, newbie=None):
    m = create_object("typeclasses.monsters.Monster", key=key, location=room)
    m.db.is_monster = True
    m.db.short_name = key[2:] if key.startswith("a ") else key
    m.db.level = level
    m.db.hp = m.db.max_hp = 150
    if newbie:
        m.db.newbie_area_id = newbie
    return m


class TestGnosisRegion(EvenniaTest):
    def test_region_check(self):
        gn = create_object("typeclasses.rooms.Room", key="Strawberry Patch")
        gn.db.is_newbie_area = True
        shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        tagged = create_object("typeclasses.rooms.Room", key="Tagged Room")
        tagged.tags.add("room_xx_1", category="gnosis_newbie")
        farm = create_object("typeclasses.rooms.Room", key="Old Farmyard")
        self.assertTrue(loot_regions.is_gnosis_region(gn))
        self.assertTrue(loot_regions.is_gnosis_region(shrine))
        self.assertTrue(loot_regions.is_gnosis_region(tagged))
        self.assertFalse(loot_regions.is_gnosis_region(farm))
        self.assertTrue(loot_regions.is_gnosis_region(_mob(farm, newbie="circus")))
        self.assertFalse(loot_regions.magic_drops_allowed(_mob(gn)))
        self.assertTrue(loot_regions.magic_drops_allowed(_mob(farm)))

    def test_no_magic_drops_in_gnosis_and_drops_outside(self):
        gn = create_object("typeclasses.rooms.Room", key="Circus Ring")
        gn.db.is_newbie_area = True
        farm = create_object("typeclasses.rooms.Room", key="Goose Meadow")
        for _ in range(60):
            c = monsters.drop_corpse(_mob(gn, "a circus clown", newbie="circus"))
            self.assertFalse([o for o in c.contents if getattr(o.db, "magic_drop", False)])
        found = 0
        rng = random.Random(7)
        for _ in range(300):
            c = monsters.drop_corpse(_mob(farm))
            drops = [o for o in c.contents if getattr(o.db, "magic_drop", False)]
            for d in drops:
                found += 1
                self.assertTrue(d.db.magic)
                self.assertTrue(d.db.jewelry)
                self.assertIn(d.db.jewelry_kind, ("ring", "necklace", "amulet", "charm"))
        self.assertGreater(found, 5)
        self.assertLess(found, 60)
        del rng

    def test_relics_only_from_higher_monsters(self):
        low = loot_regions.magic_drop_pool(3)
        high = loot_regions.magic_drop_pool(16)
        self.assertNotIn("relic tide charm", low)
        self.assertIn("relic tide charm", high)


class TestGuildSpike(EvenniaTest):
    def _hero(self, guild, level, gl):
        ch = create_object("typeclasses.characters.Character", key="Spike" + guild.replace(" ", ""), location=self.room1)
        combat.ensure_player_stats(ch)
        ch.db.char_class = guild
        ch.db.level = level
        ch.db.guild_level = gl
        ch.db.main_guilds = [guild] if guild != "Adventurer" else []
        ch.db.main_guild_levels = {guild: gl}
        w = create_object("typeclasses.items.GameItem", key="iron longsword", location=ch)
        w.db.wielded = True
        w.db.damage_bonus = 3
        return ch

    def test_adventurer_and_low_levels_get_no_spike(self):
        self.assertEqual(guild_spike.martial_mult(self._hero("Adventurer", 12, 10)), 1.0)
        self.assertEqual(guild_spike.martial_mult(self._hero("Ironbound", 9, 9)), 1.0)
        self.assertEqual(guild_spike.martial_mult(self._hero("Nightblade", 12, 4)), 1.0)

    def test_martial_spike_grows_with_guild_level(self):
        full = guild_spike.martial_mult(self._hero("Ironbound", 12, 10))
        half = guild_spike.martial_mult(self._hero("Paladin", 12, 7))
        self.assertAlmostEqual(full, 2.2)
        self.assertAlmostEqual(half, 1.6)
        self.assertEqual(guild_spike.caster_mult(self._hero("Arcane Evoker", 12, 10)), 1.25)
        self.assertEqual(guild_spike.caster_mult(self._hero("Adventurer", 12, 10)), 1.0)

    def test_swing_caps_and_crit_caps(self):
        self.assertEqual(monster_grading.player_swing_cap(9), 10)
        self.assertEqual(monster_grading.player_swing_cap(12), 15)
        self.assertEqual(monster_grading.player_swing_cap(15), 17)
        self.assertEqual(monster_grading.monster_hit_cap(15), 12)
        self.assertEqual([guild_spike.crit_cap(l) for l in (1, 2, 3, 10, 15)], [5, 6, 6, 20, 30])

    def test_trained_martial_member_solos_150_hp_in_8_to_15_rounds(self):
        for guild in sorted(guild_spike.MARTIAL_GUILDS):
            ch = self._hero(guild, 12, 10)
            low, high = combat.player_damage_range(ch)
            from world import prestige
            # print('DBG', guild, prestige.alpha_guild(ch), guild_spike.main_guild_of(ch), guild_spike.martial_mult(ch), combat._base_player_damage_range(ch), (low, high), ch.db.char_class)
            self.assertLessEqual(high, monster_grading.player_swing_cap(12))
            avg = (low + high) / 2.0 * 0.85  # about 85% of swings land
            rounds = 150 / avg
            self.assertGreaterEqual(rounds, 8, (guild, low, high, rounds))
            self.assertLessEqual(rounds, 15, (guild, low, high, rounds))


class TestPartyXp(EvenniaTest):
    def test_party_bonus_and_share(self):
        room = create_object("typeclasses.rooms.Room", key="Goblin Camp")
        a = create_object("typeclasses.characters.Character", key="Partya", location=room)
        b = create_object("typeclasses.characters.Character", key="Partyb", location=room)
        c = create_object("typeclasses.characters.Character", key="Partyc", location=room)
        for p in (a, b, c):
            p.db.xp = 0
            p.db.hp = 50
        gob = _mob(room, "a goblin raider", level=8)
        self.assertEqual(party_xp.share_kill_xp(a, gob, 1000), 1000)
        # print('DBG party', b.has_account, b.ndb.combat_target, party_xp.party_for_kill(a, gob), [o.key for o in room.contents])
        b.ndb.combat_target = gob
        c.ndb.combat_target = gob
        self.assertEqual(party_xp.share_kill_xp(a, gob, 1000), 1200)
        self.assertEqual(int(b.db.xp), 600)
        self.assertEqual(int(c.db.xp), 600)
        self.assertAlmostEqual(party_xp.party_bonus_mult(6), 1.30)
