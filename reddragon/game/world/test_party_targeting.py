"""Tests for the HOLM party P1/P2/AoE targeting rule (Sebastian, 30 Dec 2026).

  - Physical hits: 100% on Position 1 while Position 1 is alive in the room.
  - Single-target spells: Position 1 most of the time, Position 2 sometimes,
    never Position 3+ while Position 1 or 2 is alive in the room.
  - Area spells: every alive party member in the room.
  - Fallback to Position 2 when Position 1 is KO or absent.
"""

import random
from collections import Counter

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import combat, party, party_system, raid_mechanics


class PartyTargetingTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.heroes = []
        for i in range(1, 5):
            ch = create_object("typeclasses.characters.Character", key="Hero%d" % i, location=self.room1)
            ch.db.level = 20
            ch.db.max_hp = 1000
            ch.db.hp = 1000
            ch.db.holm_party_id = None
            self.heroes.append(ch)
        self.p1, self.p2, self.p3, self.p4 = self.heroes
        leader = self.p3
        party_system.create_party(leader, "Targeters")
        for m in (self.p1, self.p2, self.p4):
            party_system.invite(leader, m)
            party_system.join_party(m, leader.key)
        party_system.set_position(leader, self.p1, 1)
        party_system.set_position(leader, self.p2, 2)
        party_system.set_position(leader, self.p3, 3)
        party_system.set_position(leader, self.p4, 4)
        rec = party_system.party_of(self.p1)
        self.assertEqual([party_system.position_of(rec, m) for m in self.heroes], [1, 2, 3, 4])
        self.mob = create_object("typeclasses.objects.Object", key="ogre", location=self.room1)
        self.mob.db.is_monster = True
        self.mob.db.hp = 500

    def tearDown(self):
        try:
            for m in self.heroes:
                if party_system.party_of(m):
                    party_system.leave_party(m)
        except Exception:
            pass
        super().tearDown()

    def test_physical_always_position_1(self):
        for who in self.heroes:
            for _ in range(200):
                self.assertIs(party.get_physical_target(who, room=self.room1), self.p1)
        self.assertIs(party.get_physical_target(party_system.party_of(self.p2), room=self.room1), self.p1)

    def test_live_combat_physical_routing(self):
        counts = Counter()
        t = 1000.0
        for who in self.heroes:
            for _ in range(50):
                t += 10.0
                victim, skip = party.physical_aggro_decision(who, self.mob, now=t)
                self.assertFalse(skip)
                counts[victim.key] += 1
                # Same round: the other members' loops must not swing again.
                for other in self.heroes:
                    v2, skip2 = party.physical_aggro_decision(other, self.mob, now=t + 0.5)
                    self.assertTrue(skip2)
                    self.assertIs(v2, self.p1)
        self.assertEqual(counts["Hero1"], 200)
        self.assertEqual(sum(v for k, v in counts.items() if k != "Hero1"), 0)

    def test_spell_targets_p1_mostly_p2_sometimes(self):
        rng = random.Random(1234)
        counts = Counter()
        n = 4000
        for _ in range(n):
            victim = party.get_spell_target(self.p4, room=self.room1, rng=rng)
            counts[victim.key] += 1
        self.assertEqual(counts["Hero3"] + counts["Hero4"], 0)
        self.assertGreater(counts["Hero1"], counts["Hero2"])
        p2_share = counts["Hero2"] / float(n)
        self.assertGreater(p2_share, 0.18)
        self.assertLess(p2_share, 0.32)
        self.assertGreater(counts["Hero1"] / float(n), 0.68)

    def test_aoe_hits_whole_party_in_room(self):
        targets = party.get_aoe_targets(self.p3, room=self.room1)
        self.assertEqual(set(targets), set(self.heroes))
        self.p4.location = self.room2
        targets = party.get_aoe_targets(self.p3, room=self.room1)
        self.assertEqual(set(targets), {self.p1, self.p2, self.p3})
        self.p4.location = self.room1
        self.p2.db.hp = 0
        targets = party.get_aoe_targets(self.p1, room=self.room1)
        self.assertEqual(set(targets), {self.p1, self.p3, self.p4})

    def test_fallback_when_position_1_ko_or_absent(self):
        self.p1.db.hp = 0
        self.assertIs(party.get_physical_target(self.p3, room=self.room1), self.p2)
        for _ in range(200):
            self.assertIs(party.get_spell_target(self.p3, room=self.room1), self.p2)
        victim, _ = party.physical_aggro_decision(self.p4, self.mob, now=5000.0)
        self.assertIs(victim, self.p2)
        self.p1.db.hp = 1000
        self.p1.location = self.room2
        self.assertIs(party.get_physical_target(self.p3, room=self.room1), self.p2)
        for _ in range(200):
            self.assertIs(party.get_spell_target(self.p4, room=self.room1), self.p2)
        # Position 2 down, Position 1 up: spells always hit Position 1.
        self.p1.location = self.room1
        self.p2.db.hp = 0
        for _ in range(200):
            self.assertIs(party.get_spell_target(self.p4, room=self.room1), self.p1)
        # Both front positions down: lowest alive back position takes it.
        self.p1.db.hp = 0
        self.assertIs(party.get_physical_target(self.p4, room=self.room1), self.p3)
        self.assertIs(party.get_spell_target(self.p4, room=self.room1), self.p3)

    def test_solo_player(self):
        solo = create_object("typeclasses.characters.Character", key="Loner", location=self.room2)
        solo.db.hp = 100
        solo.db.holm_party_id = None
        self.assertIs(party.get_physical_target(solo), solo)
        self.assertIs(party.get_spell_target(solo), solo)
        self.assertEqual(party.get_aoe_targets(solo), [solo])
        self.assertIs(combat.monster_physical_target(solo), solo)

    def test_raid_boss_uses_canonical_targeting(self):
        raid_party = [self.p3, self.p1, self.p4, self.p2]
        for m, pos in ((self.p1, 1), (self.p2, 2), (self.p3, 3), (self.p4, 4)):
            m.db.party_position = pos
        self.assertIs(raid_mechanics.boss_physical_target(raid_party, room=self.room1), self.p1)
        self.assertEqual(set(raid_mechanics.boss_aoe_targets(raid_party, room=self.room1)), set(self.heroes))
        rng = random.Random(99)
        counts = Counter(
            raid_mechanics.boss_spell_target(raid_party, room=self.room1, rng=rng).key for _ in range(2000)
        )
        self.assertEqual(counts["Hero3"] + counts["Hero4"], 0)
        self.assertGreater(counts["Hero1"], counts["Hero2"])
        self.assertGreater(counts["Hero2"], 0)

        boss = create_object("typeclasses.objects.Object", key="warden", location=self.room1)
        boss.db.hp = 5000
        boss.db.max_hp = 5000
        enc = raid_mechanics.RaidEncounter(boss, raid_party, boss_kit_id="iron_warden_vaelor",
                                           room=self.room1, rng=random.Random(3))
        before = {m.key: int(m.db.hp) for m in self.heroes}
        res = None
        for _ in range(6):
            ev = enc.step_round()
            if ev.get("tank_buster"):
                res = ev["tank_buster"]
                break
        self.assertIsNotNone(res)
        self.assertEqual(res["tank"], "Hero1")
        if res.get("cleave_hit"):
            self.assertEqual(res["cleave_hit"]["target"], "Hero1")
        for m in (self.p2, self.p3, self.p4):
            self.assertEqual(int(m.db.hp), before[m.key])
        spell_counts = Counter()
        for _ in range(1000):
            for m in self.heroes:
                m.db.hp = 1000
            spell_counts[enc.single_target_spell("Shadow Bolt", 5, 9)["target"]] += 1
        self.assertEqual(spell_counts["Hero3"] + spell_counts["Hero4"], 0)
        self.assertGreater(spell_counts["Hero1"], spell_counts["Hero2"])
        self.assertGreater(spell_counts["Hero2"], 0)
        self.assertIs(combat.monster_spell_target(self.p3) in (self.p1, self.p2), True)
        self.assertEqual(set(combat.monster_aoe_targets(self.p3)), set(self.heroes))
