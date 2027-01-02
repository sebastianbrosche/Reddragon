"""Players in creation, first-session tutorials and OOC are not pulled away."""

from types import SimpleNamespace
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import consequences, delayed_followers, interlude_events, llm_ruler
from world import room_lock, travel_eligibility as travel, wayfarer


class TestTravelEligibility(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.p = self.char1
        self.other = self.char2
        self.hall = create_object("typeclasses.rooms.Room", key="Hall of Races")
        self.hall.tags.add("hall_of_races", category="holm_id")
        self.hub = create_object("typeclasses.rooms.Room", key="Tidebell Square")
        for c in (self.p, self.other):
            c.account = None
            c.location = self.room1
            c.db.race = "Human"
            c.db.level = 1
            c.db.character_creation_pending = False
            c.db.character_creation_finished = True
            c.db.first_steps_active = False
            c.db.benefit_asides = None
            c.ndb.combat_target = None
            c.messages = []
            c.msg = lambda text=None, _c=c, **kw: _c.messages.append(str(text))

    def set_tutorial(self, c):
        c.db.first_steps_active = True
        c.db.first_steps_off = False
        c.db.first_steps_done = ["race"]
        c.db.benefit_asides = {"active": True}

    def protected(self):
        def hall():
            self.p.location = self.hall

        def unfinished():
            self.p.location = self.room1
            self.p.db.race = "Unchosen"
            self.p.db.character_creation_finished = False
            self.p.db.benefit_asides = {"active": True}

        def pending():
            self.p.db.character_creation_pending = True

        def tutorial():
            self.set_tutorial(self.p)

        def tutorial_room():
            self.p.location = create_object("typeclasses.rooms.Room", key="Tutorial Chamber")

        def ooc():
            room = create_object("typeclasses.rooms.Room", key="Quiet room")
            room.db.is_ooc = True
            self.p.location = room

        def ooc_name():
            self.p.location = create_object("typeclasses.rooms.Room", key="OOC Lounge")

        return (("hall", hall), ("unchosen", unfinished), ("pending", pending),
                ("tutorial", tutorial), ("tutorial room", tutorial_room),
                ("ooc", ooc), ("ooc name", ooc_name))

    def reset(self):
        self.p.location = self.room1
        self.p.db.race = "Human"
        self.p.db.character_creation_pending = False
        self.p.db.first_steps_active = False
        self.p.db.benefit_asides = None
        self.p.db.character_creation_finished = True

    def sessions(self):
        return [SimpleNamespace(puppet=self.p), SimpleNamespace(puppet=self.other)]

    def test_shared_check(self):
        self.assertTrue(travel.can_move_player(self.p))
        for name, prepare in self.protected():
            self.reset()
            prepare()
            with self.subTest(name=name):
                self.assertFalse(travel.can_move_player(self.p))

    def test_completed_or_later_session_is_eligible(self):
        self.set_tutorial(self.p)
        self.assertFalse(travel.can_move_player(self.p))
        self.assertTrue(travel.can_move_player(self.p, voluntary=True))
        self.p.db.first_steps_done = ["race", "look", "move", "kill"]
        self.assertTrue(travel.can_move_player(self.p))
        self.set_tutorial(self.p)
        self.p.db.benefit_asides = {"active": False}
        self.assertTrue(travel.can_move_player(self.p))

    def test_interlude_and_quiet_ruler_interlude_skip_protected(self):
        sessions = self.sessions()
        for announce in (True, False):
            for name, prepare in self.protected():
                self.reset()
                prepare()
                self.other.location = self.room2
                source = self.p.location
                self.p.messages = []
                self.p.msg = lambda text=None, **kw: self.p.messages.append(str(text))
                with self.subTest(announce=announce, name=name):
                    with patch("evennia.server.sessionhandler.SESSIONS.get_sessions", return_value=sessions):
                        if announce:
                            interlude_events.start_interlude("clockwork_brass_parade")
                        else:
                            llm_ruler._start_quiet_interlude("clockwork_brass_parade")
                    self.assertEqual(self.p.location, source)
                    self.assertEqual(self.other.location, self.hub)
                    self.assertFalse(self.p.messages)

    def test_tick_does_not_start_for_only_protected_players(self):
        from evennia.server.models import ServerConfig

        ServerConfig.objects.conf(interlude_events.INTERLUDE_CONFIG_KEY, value=None)
        ServerConfig.objects.conf("holm_last_interlude_at", value=0)
        self.p.location = self.hall
        with patch("evennia.server.sessionhandler.SESSIONS.get_sessions",
                   return_value=[SimpleNamespace(puppet=self.p)]):
            with patch.object(interlude_events, "start_interlude") as start:
                interlude_events._interlude_tick()
        start.assert_not_called()

    def test_summons_and_teleports(self):
        with patch.object(wayfarer, "knows", return_value=True), patch.object(wayfarer, "spend", return_value=True):
            for name, prepare in self.protected():
                self.reset()
                prepare()
                source = self.p.location
                with self.subTest(name=name):
                    with patch.object(self.other, "search", return_value=self.p):
                        result = wayfarer.summon(self.other, self.p.key)
                    self.assertIn("can't be summoned", result)
                    self.assertEqual(self.p.location, source)
                    if name != "tutorial":
                        self.assertFalse(room_lock.can_recall_out(self.p, self.p.location)[0])
                        self.assertFalse(wayfarer._teleport(self.p, self.room2, "A flash."))
                        self.assertEqual(self.p.location, source)
        self.reset()
        with patch.object(self.p, "at_look", return_value=""):
            self.assertTrue(wayfarer._teleport(self.p, self.room2, "A flash."))
        self.assertEqual(self.p.location, self.room2)

    def test_party_following_and_ejection(self):
        self.p.location = self.hall
        self.assertIsNone(consequences._eject_from_room(self.p, self.hall))
        self.assertEqual(self.p.location, self.hall)
        self.other.location = self.room2
        state = {"leader": self.other.id, "kind": "party", "route": []}
        with patch.object(delayed_followers, "_valid", return_value=True),                 patch.object(delayed_followers, "_arrive_party") as arrive:
            self.p.db.delayed_follow = state
            self.assertFalse(delayed_followers.arrive(self.p.pk))
            arrive.assert_not_called()

    def test_accepting_race_still_leaves_hall(self):
        from typeclasses.characters import adventurer_guild_start

        self.p.location = self.hall
        self.p.db.character_creation_pending = True
        self.p.db.character_creation_finished = False
        dest = adventurer_guild_start()
        if dest is None:
            dest = self.room1
        self.assertTrue(self.p.move_to(dest, quiet=True))
        self.assertEqual(self.p.location, dest)
        self.assertFalse(self.p.db.character_creation_pending)

    def test_ruler_excludes_protected_players(self):
        self.p.location = self.hall
        with patch.object(llm_ruler, "_online", return_value=[self.p, self.other]):
            snapshot = llm_ruler._snapshot(0)
        text = str(snapshot)
        self.assertIn(str(self.other.key), text)
        online = snapshot.get("online") if isinstance(snapshot, dict) else None
        if online is not None:
            self.assertNotIn(str(self.p.key), [x.get("name") for x in online])
