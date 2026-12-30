"""Tests for the HOLM party system, Bard songs, Abjurer ward and Witch probe."""

import time
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest

from commands import party as cmd_party
from world import combat, party_buffs, party_system, party_xp


class _PartyBase(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        self.msgs = {}
        self.players = []
        for i, ch in enumerate((self.char1, self.char2)):
            self._prep(ch, "Hero%d" % (i + 1))
        for i in range(3, 6):
            ch = create_object("typeclasses.characters.Character", key="Hero%d" % i, location=self.room1)
            self._prep(ch, "Hero%d" % i)
        self.leader, self.tank, self.c, self.d, self.e = self.players[:5]

    def _prep(self, ch, name):
        ch.key = name
        ch.location = self.room1
        ch.db.level = 12
        ch.db.max_hp = 400
        ch.db.hp = 400
        ch.db.max_sp = 300
        ch.db.sp = 300
        ch.db.xp = 0
        ch.db.holm_party_id = None
        ch.db.party_score_active = False
        ch.db.main_guilds = []
        ch.db.main_guild_levels = {}
        bag = []
        self.msgs[ch.key] = bag
        ch.msg = lambda text=None, _bag=bag, **kw: _bag.append(text[0] if isinstance(text, tuple) else text)
        self.players.append(ch)
        try:
            ch.buffs.clear()
        except Exception:
            pass

    def tearDown(self):
        for ch in self.players:
            combat.stop_combat(ch)
        super().tearDown()

    def text(self, ch):
        return "\n".join(str(m) for m in self.msgs[ch.key] if m is not None)

    def mob(self, name="ogre", hp=5000, level=12):
        m = create_object("typeclasses.monsters.Monster", key="a " + name, location=self.room1)
        m.db.is_monster = True
        m.db.short_name = name
        m.db.level = level
        m.db.hp = hp
        m.db.max_hp = hp
        m.db.dmg_min = 5
        m.db.dmg_max = 8
        m.db.xp_reward = 100
        return m

    def make_party(self, members, name="Raiders"):
        party_system.create_party(self.leader, name)
        for m in members:
            party_system.invite(self.leader, m)
            party_system.join_party(m, self.leader.key)


class TestPartyCommands(_PartyBase):
    def test_create_invite_join_and_list(self):
        out = self.call(cmd_party.CmdParty(), "create Raiders", caller=self.leader)
        self.assertIn("You form Raiders", out)
        self.call(cmd_party.CmdParty(), "invite Hero2", caller=self.leader)
        self.assertIn("invites you to Raiders", self.text(self.tank))
        out = self.call(cmd_party.CmdParty(), "join Hero1", caller=self.tank)
        self.assertIn("You join Raiders in position 2", out)
        listing = self.call(cmd_party.CmdAllParties(), "", caller=self.c)
        self.assertIn("Raiders", listing)
        self.assertIn("Leader: Hero1", listing)
        self.assertIn("Tank: Hero1", listing)
        self.assertIn("Members: 2/6", listing)
        self.assertIn("Open", listing)
        listing2 = self.call(cmd_party.CmdAllParties(), "", caller=self.c, cmdstring="parties")
        self.assertIn("Raiders", listing2)

    def test_invite_only_party(self):
        self.call(cmd_party.CmdParty(), "create Secret invite", caller=self.leader)
        out = self.call(cmd_party.CmdParty(), "join Secret", caller=self.c)
        self.assertIn("invite only", out)
        listing = party_system.list_parties_text()
        self.assertIn("Invite only", listing)
        party_system.invite(self.leader, self.c)
        out = self.call(cmd_party.CmdParty(), "join Secret", caller=self.c)
        self.assertIn("You join Secret", out)

    def test_kick_leave_disband(self):
        self.make_party([self.tank, self.c])
        out = self.call(cmd_party.CmdParty(), "kick Hero3", caller=self.tank)
        self.assertIn("Only the party leader", out)
        self.call(cmd_party.CmdParty(), "kick Hero3", caller=self.leader)
        self.assertIsNone(party_system.party_of(self.c))
        self.call(cmd_party.CmdParty(), "leave", caller=self.leader)
        party = party_system.party_of(self.tank)
        self.assertIsNotNone(party)
        self.assertEqual(party_system.leader_of(party), self.tank)
        self.call(cmd_party.CmdParty(), "disband", caller=self.tank)
        self.assertIsNone(party_system.party_of(self.tank))
        self.assertIn("No parties", party_system.list_parties_text())

    def test_party_full_at_six(self):
        extra = create_object("typeclasses.characters.Character", key="Hero6", location=self.room1)
        self._prep(extra, "Hero6")
        seventh = create_object("typeclasses.characters.Character", key="Hero7", location=self.room1)
        self._prep(seventh, "Hero7")
        self.make_party([self.tank, self.c, self.d, self.e, extra])
        party_system.join_party(seventh, "Raiders")
        self.assertIsNone(party_system.party_of(seventh))
        self.assertEqual(len(party_system.party_of(self.leader)["members"]), 6)

    def test_positions_and_swap(self):
        self.make_party([self.tank, self.c])
        out = self.call(cmd_party.CmdParty(), "position Hero2 1", caller=self.leader)
        self.assertIn("Hero2 takes position 1 (tank)", out)
        party = party_system.party_of(self.leader)
        self.assertEqual(party_system.position_of(party, self.tank), 1)
        self.assertEqual(party_system.position_of(party, self.leader), 2)
        self.assertEqual(party_system.tank_of(party), self.tank)
        out = self.call(cmd_party.CmdParty(), "pos Hero3 9", caller=self.leader)
        self.assertIn("1 to 6", out)
        self.assertEqual(party_system.row_of(2), "front")
        self.assertEqual(party_system.row_of(3), "back")


class TestPartyScore(_PartyBase):
    def test_score_tracks_xp(self):
        self.make_party([self.tank, self.c])
        party_system.set_position(self.leader, self.tank, 1)
        party_xp.record_party_xp(self.leader, 120)
        party_xp.record_party_xp(self.tank, 80)
        party_xp.record_party_xp(self.c, 50)
        out = self.call(cmd_party.CmdParty(), "score", caller=self.c)
        self.assertIn("1 tank Hero2", out)
        self.assertIn("Hero1", out)
        self.assertIn("HP [", out)
        self.assertIn("SP [", out)
        self.assertIn("Party XP: 120", out)
        self.assertIn("Party XP: 80", out)
        self.assertIn("Party total XP: 250", out)
        out = self.call(cmd_party.CmdParty(), "", caller=self.c, cmdstring="pscore")
        self.assertIn("Party total XP: 250", out)

    def test_shared_kill_xp_counts_for_party_score(self):
        self.make_party([self.tank])
        mob = self.mob(hp=1)
        self.leader.ndb.combat_target = mob
        self.tank.ndb.combat_target = mob
        before = int(self.tank.db.xp or 0)
        party_xp.share_kill_xp(self.leader, mob, 100)
        gained = int(self.tank.db.xp or 0) - before
        self.assertGreater(gained, 0)
        self.assertEqual(party_xp.earned(self.tank), gained)

    def test_xp_outside_party_not_counted(self):
        party_xp.record_party_xp(self.e, 500)
        self.assertEqual(party_xp.earned(self.e), 0)


class TestTankAggro(_PartyBase):
    def _run_round(self, ch, hits_on):
        def fake(victim, mob, s, **kw):
            hits_on.append(victim)
            return (["hit"], 1)
        with mock.patch.object(combat, "_monster_attacks", side_effect=fake):
            with mock.patch.object(combat, "_player_attacks", return_value=([], 1)):
                combat._combat_round(ch)

    def test_position_one_tank_takes_aggro_when_leader_in_position_three(self):
        self.make_party([self.tank, self.c])
        party_system.set_position(self.leader, self.tank, 1)
        party_system.set_position(self.leader, self.c, 2)
        party_system.set_position(self.leader, self.leader, 3)
        party = party_system.party_of(self.leader)
        self.assertEqual(party_system.position_of(party, self.leader), 3)
        self.assertEqual(party_system.leader_of(party), self.leader)
        mob = self.mob()
        for ch in (self.leader, self.tank, self.c):
            combat.start_combat(ch, mob, announce=False)
        hits_on = []
        self._run_round(self.leader, hits_on)
        self._run_round(self.c, hits_on)
        self._run_round(self.tank, hits_on)
        self.assertEqual(hits_on, [self.tank])
        self.assertIn("turns on Hero2, the party tank", self.text(self.leader))

    def test_dead_tank_means_normal_targeting(self):
        self.make_party([self.tank])
        party_system.set_position(self.leader, self.tank, 1)
        self.tank.db.hp = 0
        mob = self.mob()
        combat.start_combat(self.leader, mob, announce=False)
        hits_on = []
        self._run_round(self.leader, hits_on)
        self.assertEqual(hits_on, [self.leader])

    def test_solo_player_unaffected(self):
        mob = self.mob()
        combat.start_combat(self.e, mob, announce=False)
        hits_on = []
        self._run_round(self.e, hits_on)
        self.assertEqual(hits_on, [self.e])

    def test_next_round_tank_hit_again(self):
        self.make_party([self.tank])
        party_system.set_position(self.leader, self.tank, 1)
        mob = self.mob()
        combat.start_combat(self.leader, mob, announce=False)
        hits_on = []
        self._run_round(self.leader, hits_on)
        mob.ndb.party_aggro = {k: v - 3.0 for k, v in mob.ndb.party_aggro.items()}
        self._run_round(self.leader, hits_on)
        self.assertEqual(hits_on, [self.tank, self.tank])


class TestBardSongs(_PartyBase):
    def setUp(self):
        super().setUp()
        self.bard = self.c
        self.bard.db.main_guilds = ["Gilded Troupe"]
        self.bard.db.main_guild_levels = {"Gilded Troupe": 10}
        self.make_party([self.tank, self.bard])

    def test_song_duration_scales_five_to_eight_minutes(self):
        self.assertEqual(party_buffs.song_duration(0), 300)
        self.assertEqual(party_buffs.song_duration(100), 480)
        self.assertEqual(party_buffs.song_duration(50), 390)

    def test_four_songs_apply_to_party_in_room(self):
        self.e.location = self.room2
        for song in ("blades", "iron", "clarity", "vigor"):
            out = self.call(cmd_party.CmdSing(), song, caller=self.bard)
            self.assertIn("You sing", out)
        for m in (self.leader, self.tank, self.bard):
            for key in ("blades", "iron", "clarity", "vigor"):
                left = party_buffs.song_timeleft(m, key)
                self.assertGreaterEqual(left, 295, (m.key, key, left))
                self.assertLessEqual(left, 480)
        self.assertEqual(party_buffs.song_timeleft(self.e, "blades"), 0)
        self.assertGreater(party_buffs.blades_damage_mult(self.tank), 1.0)
        self.assertGreater(party_buffs.iron_reduction(self.tank), 0.0)
        self.assertGreater(party_buffs.clarity_sp_regen_mult(self.tank), 1.0)
        self.assertGreater(party_buffs.vigor_hp_regen_mult(self.tank), 1.0)

    def test_mastery_sets_duration(self):
        self.bard.db.mastery = {"song of blades": 100}
        party_buffs.sing(self.bard, "blades")
        left = party_buffs.song_timeleft(self.leader, "blades")
        self.assertGreater(left, 470)
        self.assertLessEqual(left, 480)

    def test_refresh_before_expiry(self):
        party_buffs.sing(self.bard, "iron")
        buff = self.leader.buffs.get("party_song_iron")
        buff.handler.buffcache["party_song_iron"]["start"] = time.time() - 200
        before = party_buffs.song_timeleft(self.leader, "iron")
        self.assertLess(before, 200)
        party_buffs.sing(self.bard, "iron")
        after = party_buffs.song_timeleft(self.leader, "iron")
        self.assertGreater(after, before + 150)
        self.assertEqual(len([k for k in self.leader.buffs.buffcache if "party_song_iron" in k]), 1)

    def test_non_bard_cannot_sing(self):
        out = self.call(cmd_party.CmdSing(), "blades", caller=self.tank)
        self.assertIn("Only a bard", out)

    def test_song_list_when_no_song_named(self):
        out = self.call(cmd_party.CmdSing(), "", caller=self.bard)
        for name in ("blades", "iron", "clarity", "vigor"):
            self.assertIn(name, out)


class TestAbjurerWard(_PartyBase):
    def setUp(self):
        super().setUp()
        self.abj = self.d
        self.abj.db.main_guilds = ["Aegisweaver"]
        self.abj.db.main_guild_levels = {"Aegisweaver": 1}
        self.make_party([self.tank, self.abj])

    def test_party_ward_reduces_aoe_damage(self):
        boss = self.mob("dragon", level=30)
        self.tank.db.hp = 400
        raw = party_buffs.apply_aoe_damage(self.tank, 100, source=boss)
        self.assertEqual(raw, 100)
        out = self.call(cmd_party.CmdParty(), "ward", caller=self.abj)
        self.assertIn("aegis dome", (out or "").lower())
        for m in (self.leader, self.tank, self.abj):
            red = party_buffs.ward_reduction(m)
            self.assertGreaterEqual(red, 0.45)
            self.assertLessEqual(red, 0.75)
        self.tank.db.hp = 400
        dealt = party_buffs.apply_aoe_damage(self.tank, 100, source=boss)
        self.assertLessEqual(dealt, 55)
        self.assertGreaterEqual(dealt, 25)
        self.assertEqual(int(self.tank.db.hp), 400 - dealt)

    def test_ward_scales_with_mastery_to_75(self):
        self.abj.db.mastery = {"party ward": 100}
        party_buffs.cast_party_ward(self.abj)
        self.assertAlmostEqual(party_buffs.ward_reduction(self.tank), 0.75, places=3)

    def test_monster_aoe_hits_room_and_respects_ward(self):
        party_buffs.cast_party_ward(self.abj)
        boss = self.mob("dragon", level=30)
        self.e.db.hp = 400
        res = party_buffs.monster_aoe(boss, 80)
        self.assertLess(res[self.tank], 80)
        self.assertEqual(res[self.e], 80)

    def test_aegis_dome_command(self):
        self.call(cmd_party.CmdPartyWard(), "", caller=self.abj)
        self.assertGreater(party_buffs.ward_reduction(self.leader), 0)
        out = self.call(cmd_party.CmdPartyWard(), "", caller=self.tank)
        self.assertIn("Only an Abjurer", out)

    def test_abjurer_weaken(self):
        mob = self.mob()
        self.call(cmd_party.CmdWeaken(), "ogre", caller=self.abj)
        self.assertIn("aegis", party_buffs.weaken_sources(mob))
        self.assertLess(party_buffs.outgoing_damage_mult(mob), 1.0)
        self.assertLess(party_buffs.resistance_mult(mob), 1.0)


class TestWitchProbeAndWeaken(_PartyBase):
    def setUp(self):
        super().setUp()
        self.witch = self.e
        self.witch.db.main_guilds = ["Coven of Mind"]
        self.witch.db.main_guild_levels = {"Coven of Mind": 8}
        self.abj = self.d
        self.abj.db.main_guilds = ["Aegisweaver"]
        self.abj.db.main_guild_levels = {"Aegisweaver": 8}

    def test_probe_reveals_vulnerabilities(self):
        mob = self.mob("frost golem")
        mob.db.vulnerabilities = {"fire": 0.5}
        mob.db.resistances = {"cold": 0.4}
        mob.db.raid_traits = ["area frost nova", "enrage at 30%"]
        out = self.call(cmd_party.CmdProbe(), "golem", caller=self.witch)
        self.assertIn("Weak to: fire 50%", out)
        self.assertIn("cold 40%", out)
        self.assertIn("area frost nova", out)
        self.assertIn("enrage at 30%", out)

    def test_probe_infers_from_name(self):
        mob = self.mob("skeleton")
        weak, resist, traits = party_buffs.vulnerabilities_of(mob)
        self.assertIn("holy", weak)

    def test_non_witch_cannot_probe(self):
        self.mob()
        out = self.call(cmd_party.CmdProbe(), "ogre", caller=self.leader)
        self.assertIn("Only a Witch", out)

    def test_witch_and_abjurer_weaken_stack(self):
        mob = self.mob()
        party_buffs.weaken(self.witch, "ogre")
        one = party_buffs.weaken_damage_down(mob)
        self.assertGreater(one, 0)
        self.assertEqual(list(party_buffs.weaken_sources(mob)), ["coven"])
        party_buffs.weaken(self.abj, "ogre")
        both = party_buffs.weaken_damage_down(mob)
        self.assertGreater(both, one)
        self.assertLessEqual(both, party_buffs.WEAKEN_DAMAGE_CAP)
        self.assertEqual(sorted(party_buffs.weaken_sources(mob)), ["aegis", "coven"])
        # Refreshing one source does not add a third stack.
        party_buffs.weaken(self.witch, "ogre")
        self.assertAlmostEqual(party_buffs.weaken_damage_down(mob), both, places=4)

    def test_weaken_reduces_monster_hits(self):
        mob = self.mob()
        mob.db.dmg_min = 20
        mob.db.dmg_max = 20
        party_buffs.weaken(self.witch, "ogre")
        self.leader.db.hp = 400
        with mock.patch("random.random", return_value=0.99):
            combat._monster_attacks(self.leader, mob, combat.settings(self.leader))
        lost = 400 - int(self.leader.db.hp)
        self.assertGreater(lost, 0)
        self.assertLessEqual(lost, 20 * 2)


class TestNoDashes(EvenniaCommandTest):
    def test_no_em_or_en_dashes(self):
        import os

        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in ("world/party_system.py", "world/party_buffs.py", "commands/party.py"):
            with open(os.path.join(base, rel), encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, rel)
            self.assertNotIn("\u2013", text, rel)
