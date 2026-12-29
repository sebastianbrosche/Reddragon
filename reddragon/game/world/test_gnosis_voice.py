import time
from unittest.mock import patch
from types import SimpleNamespace

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import gnosis, gnosis_voice as gv, gnosis_nudge, onboarding, onboarding_hints, channels, beast_parts


class TestGnosisVoice(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.key = "playbot_gnosis"
        self.c.db.level = 3
        self.c.db.max_hp = 100
        self.c.db.hp = 100
        self.shrine = create_object("typeclasses.rooms.Room", key="Test Gnosis Shrine")
        self.shrine.db.area_id = "gnosis_shrine"
        self.shrine.tags.add(gnosis.SHRINE_TAG, category=gnosis.GNOSIS_TAG_CAT)
        self.npc = create_object("typeclasses.objects.Object", key="Gnosis, the Noob Helper", location=self.shrine)
        self.npc.db.is_gnosis = True
        self.npc.db.is_peaceful = True
        self.npc.tags.add(gnosis.GNOSIS_NPC_TAG, category=gnosis.GNOSIS_TAG_CAT)
        self.area = create_object("typeclasses.rooms.Room", key="Test Gnosis Area")
        self.area.db.area_id = "circus"
        self.outside = create_object("typeclasses.rooms.Room", key="Test Outside")
        self.outside.db.area_id = "coastlines"
        self.c.location = self.area
        self.out = []
        self.original = type(self.c).msg

        me = self

        def capture(obj, text=None, from_obj=None, **kwargs):
            if obj == me.c and text is not None:
                value = text[0] if isinstance(text, tuple) else text
                me.out.append((str(value), from_obj))

        self.p = patch.object(type(self.c), "msg", autospec=True, side_effect=capture)
        self.p.start()
        self.addCleanup(self.p.stop)

    def texts(self):
        return [" ".join(t.split()) for t, _ in self.out]

    def test_realm_and_local_speech(self):
        for a in gnosis.NEWBIE_AREAS:
            self.area.db.area_id = a["id"]
            self.assertTrue(gv.in_realm(self.c), a["id"])
        self.assertTrue(gv.room_in_realm(self.shrine))
        self.c.location = self.outside
        self.assertFalse(gv.in_realm(self.c))
        self.assertIsNone(gv.deliver(self.c, "Danger.", important=True))
        self.assertIsNone(gv.deliver(self.c, "Idle chatter."))
        self.assertEqual(self.out, [])
        self.assertEqual(gv.pending(self.c), [])

        self.c.location = self.shrine
        gv.deliver(self.c, 'Gnosis [|cnewbie|n]: Hello there.')
        self.assertTrue(self.texts()[-1].startswith('Gnosis says: "Hello there."'))
        self.assertEqual(self.out[-1][1], self.npc)
        for line in self.out[-1][0].splitlines():
            self.assertLessEqual(len(line), 38)

    def test_tells_and_first_parts(self):
        part = beast_parts.make_part("rat_tail", self.c)
        tells = [t for t in self.texts() if "Gnosis tells you:" in t]
        self.assertEqual(len(tells), 1, self.texts())
        self.assertIn("rat tail", tells[0].lower())
        self.assertNotIn("|", tells[0])
        self.assertEqual(self.out[0][1], self.npc)

        self.c.db.gnosis_item_tip_at = 0
        self.out.clear()
        beast_parts.make_part("rat_tail", self.c)
        self.assertFalse(any("Gnosis" in t for t in self.texts()), self.texts())

        self.c.db.hp = 10
        onboarding_hints.send_hint(self.c, "lowhp")
        self.assertTrue(any(t.startswith("Gnosis tells you:") for t in self.texts()), self.texts())

        self.c.location = self.outside
        self.out.clear()
        self.c.db.gnosis_item_tip_at = 0
        beast_parts.make_part("cat_whiskers", self.c)
        self.assertIsNone(onboarding_hints.send_hint(self.c, "lowhp", now=time.time() + 5000))
        self.assertFalse(any("Gnosis" in t for t in self.texts()), self.texts())

    def test_queue_limit_stale_and_arrival(self):
        now = time.time()
        gv.deliver(self.c, "First idle tip.", kind="idle", now=now)
        gv.deliver(self.c, "Second failed tip.", kind="fail", now=now)
        gv.deliver(self.c, "Third path tip.", kind="path", now=now)
        self.assertEqual([e["kind"] for e in gv.pending(self.c)], ["fail", "path"])
        self.assertEqual(self.out, [])

        q = list(self.c.db.gnosis_shrine_queue)
        self.c.db.gnosis_shrine_queue = [
            {"body": "Old tip.", "kind": "idle", "at": now - gv.QUEUE_TTL - 1},
            {"body": "Fresh tip.", "kind": "path", "at": now},
        ]
        self.c.move_to(self.shrine, quiet=True)
        joined = "\n".join(self.texts())
        self.assertIn('Gnosis says: "Fresh tip."', joined)
        self.assertNotIn("Old tip.", joined)
        self.assertEqual(gv.pending(self.c), [])

    def test_death_advice_on_return(self):
        onboarding.add_scar(self.c, None, "Circus")
        self.assertTrue(self.c.db.gnosis_death_pending)
        self.c.move_to(self.outside, quiet=True)
        self.assertFalse(any("Gnosis" in t for t in self.texts()), self.texts())
        self.c.move_to(self.area, quiet=True)
        self.assertTrue(any(t.startswith("Gnosis tells you:") for t in self.texts()), self.texts())
        self.assertFalse(self.c.db.gnosis_death_pending)

        self.c.location = self.outside
        onboarding.add_scar(self.c, None, "Outside")
        self.assertFalse(self.c.db.gnosis_death_pending)

    def test_channel_tips(self):
        from commands.movement import CmdWarp
        self.assertEqual(CmdWarp.key, "warp")
        chan = channels.ensure_default_channels()["Newbie"]
        channels.subscribe_to_default_channels(self.c)
        session = SimpleNamespace(get_puppet=lambda: self.c)

        self.assertGreaterEqual(len(channels.GNOSIS_NEWBIE_TIPS), 20)
        with patch("evennia.server.sessionhandler.SESSION_HANDLER.get_sessions", return_value=[]):
            self.assertIsNone(channels.broadcast_gnosis_tip())
        with patch("evennia.server.sessionhandler.SESSION_HANDLER.get_sessions", return_value=[session]):
            self.c.db.level = 40
            self.assertIsNone(channels.broadcast_gnosis_tip())
            self.c.db.level = 3
            with patch.object(type(chan), "msg", return_value=None) as sent:
                tip = channels.broadcast_gnosis_tip()
                self.assertEqual(tip, "Type warp to get back to the Adventurers' Guild.")
                self.assertEqual(sent.call_count, 1)
                flat = " ".join(str(sent.call_args[0][0]).split())
                self.assertTrue(flat.startswith("Gnosis [|cnewbie|n]:"), flat)
                self.assertIsNone(channels.broadcast_gnosis_tip())
                self.assertEqual(sent.call_count, 1)

    def test_prefixes(self):
        self.assertEqual(
            gv.body_of('Gnosis glances at your pack. "Sell those." (You carry 6.)'),
            "Sell those. (You carry 6.)")
        self.assertEqual(gv.body_of('Gnosis tells you: "Stop."'), "Stop.")
