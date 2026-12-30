"""Tests for the native [Death] channel and ghost party pruning."""

from evennia.comms.models import ChannelDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import combat, death_channel, party_system


def _text(value):
    if isinstance(value, tuple):
        value = value[0]
    return "" if value is None else str(value)


class DeathChannelTests(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.chan = death_channel.ensure_death_channel()
        self.seen = []
        bag = self.seen
        self.char1.msg = lambda text=None, **kw: bag.append(_text(text))
        self.account.msg = lambda text=None, **kw: bag.append(_text(text))
        death_channel.subscribe(self.char1, self.chan)

    def mob(self, key="a cave goblin"):
        m = create_object("typeclasses.monsters.Monster", key=key, location=self.room1)
        m.db.is_monster = True
        m.db.short_name = key
        m.db.level = 3
        m.db.hp = 10
        m.db.max_hp = 10
        return m

    def lines(self):
        return "\n".join(self.seen)

    def test_channel_is_native_and_read_only(self):
        chan = death_channel.get_death_channel()
        self.assertIsNotNone(chan)
        self.assertEqual(chan.key, "Death")
        self.assertTrue(chan.is_typeclass("typeclasses.channels.Channel", exact=False))
        self.assertEqual(ChannelDB.objects.filter(db_key__iexact="Death").count(), 1)
        self.assertIn("send:perm(Builder)", chan.locks.get())
        # Test accounts are Developers, so check ordinary player accounts.
        self.assertFalse(chan.access(self.account2, "send", default=False))
        self.assertTrue(chan.access(self.account2, "listen", default=False))
        self.assertFalse(chan.access(self.char2, "send", default=False))
        death_channel.ensure_death_channel()
        self.assertEqual(ChannelDB.objects.filter(db_key__iexact="Death").count(), 1)

    def test_monster_death_broadcasts(self):
        goblin = self.mob()
        self.char1.db.max_hp = 50
        self.char1.db.hp = 0
        combat.player_died(self.char1, goblin)
        text = self.lines()
        self.assertIn("|r[Death]|n", text)
        self.assertIn(self.char1.key, text)
        self.assertIn("cave goblin", text)
        self.assertNotIn("[death]:", text)

    def test_exploding_box_death_broadcasts(self):
        self.char1.db.max_hp = 50
        self.char1.db.hp = 0
        combat.player_died(self.char1, None, cause="an exploding box")
        text = self.lines()
        self.assertIn("|r[Death]|n", text)
        self.assertIn(self.char1.key, text)
        self.assertIn("an exploding box", text)

    def test_exploding_box_object_killer(self):
        box = create_object("typeclasses.objects.Object", key="an exploding box", location=self.room1)
        line = death_channel.announce_player_death(self.char1, killer=box)
        self.assertIn("an exploding box", line)
        self.assertTrue(line.startswith("|r[Death]|n "))

    def test_unknown_cause_fallback(self):
        line = death_channel.format_death_line(self.char1)
        self.assertTrue(line.startswith("|r[Death]|n %s " % self.char1.key))

    def test_pool_size_and_no_dashes(self):
        self.assertGreaterEqual(len(death_channel.ALL_LINES), 24)
        self.assertEqual(len(set(death_channel.ALL_LINES)), len(death_channel.ALL_LINES))
        for line in death_channel.ALL_LINES:
            self.assertNotIn(chr(0x2014), line)
            self.assertNotIn(chr(0x2013), line)
        for path in ("world/death_channel.py",):
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            self.assertNotIn(chr(0x2014), src)
            self.assertNotIn(chr(0x2013), src)

    def test_login_subscribes(self):
        self.chan.disconnect(self.account)
        self.account.at_post_login()
        self.assertTrue(self.chan.has_connection(self.account))


class GhostPartyTests(EvenniaTest):
    def setUp(self):
        super().setUp()
        for ch in (self.char1, self.char2):
            ch.db.level = 5
            ch.db.holm_party_id = None

    def test_prune_removes_orphans_keeps_live(self):
        party_system.create_party(self.char1, "Gnosis Wardens")
        party_system.invite(self.char1, self.char2)
        party_system.join_party(self.char2, self.char1.key)
        ghost_leader = create_object("typeclasses.characters.Character", key="playbot_raid_ghost", location=self.room1)
        party_system.create_party(ghost_leader, "playbot_raid_ghost")
        ghost_leader.delete()
        names_before = [p.get("name") for p in party_system._all_raw().values()]
        self.assertIn("playbot_raid_ghost", names_before)
        removed = party_system.prune_stale_parties()
        self.assertIn("playbot_raid_ghost", removed)
        text = party_system.list_parties_text()
        self.assertIn("Gnosis Wardens", text)
        self.assertNotIn("playbot_raid_ghost", text)
        self.assertNotIn("Leader: ?", text)

    def test_missing_leader_promotes_member(self):
        party_system.create_party(self.char1, "Goblin Busters")
        party_system.invite(self.char1, self.char2)
        party_system.join_party(self.char2, self.char1.key)
        pid = self.char2.db.holm_party_id
        parties = party_system._all_raw()
        parties[str(pid)]["leader"] = 99999999
        party_system._save_all(parties)
        party_system.prune_stale_parties()
        party = party_system._all_raw().get(str(pid))
        self.assertIsNotNone(party)
        self.assertIn(int(party["leader"]), [self.char1.id, self.char2.id])
