"""Offline tests for the HOLM island ferry service."""

import time

from evennia.utils.test_resources import EvenniaTest
from evennia.utils.create import create_object

from world import ferry_service as fs


def build_world():
    q = create_object("typeclasses.rooms.Room", key="Valenholm Harbor Quays")
    q.db.room_id = "cl_quays"
    create_object("typeclasses.rooms.Room", key="Herring Landing")
    create_object("typeclasses.rooms.Room", key="Salt-Crusted Breakwater")
    create_object("typeclasses.rooms.Room", key="Wolfpine Road")
    rooms = {"Valenholm Harbor Quays": q}
    for k in fs.ISLAND_DOCKS.values():
        rooms[k] = create_object("typeclasses.rooms.Room", key=k)
    return rooms


class TimetableTests(EvenniaTest):
    def test_departures_every_minute_and_crossing_one_minute(self):
        for ri in range(len(fs.ROUTES)):
            for end in "ab":
                seq = [
                    any(fs.docked_end(fs.vessel_phase(ri, v, float(t), 0.0)) == end for v in range(fs.VESSELS))
                    for t in range(0, 720)
                ]
                deps = [t for t in range(1, 720) if seq[t - 1] and not seq[t]]
                gaps = {b - a for a, b in zip(deps, deps[1:])}
                self.assertEqual(gaps, {60}, (ri, end, gaps))
        # crossing length
        phases = [fs.vessel_phase(0, 0, float(t), 0.0)[0] for t in range(0, 180)]
        self.assertEqual(phases.count("cross_ab"), 60)
        self.assertEqual(phases.count("cross_ba"), 60)

    def test_next_departure_prediction(self):
        for ri in range(len(fs.ROUTES)):
            for end in "ab":
                seq = [
                    any(fs.docked_end(fs.vessel_phase(ri, v, float(t), 0.0)) == end for v in range(fs.VESSELS))
                    for t in range(0, 720)
                ]
                deps = [t for t in range(1, 720) if seq[t - 1] and not seq[t]]
                for t in range(0, 540, 7):
                    now = t + 0.5
                    nxt = [d for d in deps if d > now][0]
                    pred = fs.seconds_to_next_departure(ri, end, now, 0.0)
                    self.assertLessEqual(abs(pred - (nxt - now)), 1.01)

    def test_no_dashes_and_line_width(self):
        import inspect

        src = inspect.getsource(fs)
        self.assertNotIn("\u2014", src)
        self.assertNotIn("\u2013", src)
        for line in fs.CROSSING_LINES:
            self.assertLessEqual(len(line), 38, line)
        self.assertGreaterEqual(len(fs.CROSSING_LINES), 20)
        for line in fs.map_lines():
            self.assertLessEqual(len(line), 38, line)


class ServiceTests(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.rooms = build_world()
        fs.ensure_ferries()

    def _set_phase(self, route_id, vessel, phase):
        """Move the clock so vessel of route is in the middle of phase."""
        from evennia.scripts.models import ScriptDB

        script = ScriptDB.objects.filter(db_key="holm_ferry_service").first()
        ri = fs.route_index(route_id)
        offset = vessel * fs.DEPART_EVERY + ri * 7
        start = {"dock_a": 0, "cross_ab": fs.DOCK_WAIT, "dock_b": fs.DOCK_WAIT + fs.CROSSING,
                 "cross_ba": 2 * fs.DOCK_WAIT + fs.CROSSING}[phase]
        length = fs.DOCK_WAIT if phase.startswith("dock") else fs.CROSSING
        target = start + length / 2.0
        script.db.epoch = time.time() - offset - target
        deck = [d for d in fs.decks_for(route_id) if int(d.db.ferry_vessel or 0) == vessel][0]
        deck.db.ferry_phase = None
        fs.tick()
        return deck

    def test_build_is_idempotent_and_routes_exist(self):
        again = fs.ensure_ferries()
        self.assertEqual(again, {"docks": 0, "decks": 0, "gangways": 0})
        for slug in fs.MAIN_DOCKS:
            self.assertIsNotNone(fs.dock_room("main:" + slug), slug)
        self.assertEqual(fs.dock_room("main:misty").key, "Misty Docks")
        total = sum(len(fs.decks_for(r)) for r in fs.ROUTES)
        self.assertEqual(total, 3 * len(fs.ROUTES))

    def test_board_only_when_docked_and_lands_on_arrival(self):
        deck = self._set_phase("misty", 0, "dock_a")
        dock = fs.dock_room("main:misty")
        self.char1.location = dock
        self.assertTrue(fs.board(self.char1, "main:misty", "misty"))
        self.assertEqual(self.char1.location, deck)
        self.assertIn("out", [e.key for e in deck.exits])
        # departure
        self._keep_epoch_and_advance(deck, "cross_ab")
        self.assertTrue(deck.db.ferry_crossing)
        self.assertNotIn("out", [e.key for e in deck.exits])
        # cannot leave mid crossing
        self.assertFalse(self.char1.move_to(dock, quiet=True))
        self.assertEqual(self.char1.location, deck)
        # arrival lands the passenger
        self._keep_epoch_and_advance(deck, "dock_b")
        self.assertEqual(self.char1.location, fs.dock_room("misty_dock"))

    def _keep_epoch_and_advance(self, deck, phase):
        from evennia.scripts.models import ScriptDB

        script = ScriptDB.objects.filter(db_key="holm_ferry_service").first()
        route_id = deck.db.ferry_route
        vessel = int(deck.db.ferry_vessel or 0)
        ri = fs.route_index(route_id)
        offset = vessel * fs.DEPART_EVERY + ri * 7
        start = {"dock_a": 0, "cross_ab": fs.DOCK_WAIT, "dock_b": fs.DOCK_WAIT + fs.CROSSING,
                 "cross_ba": 2 * fs.DOCK_WAIT + fs.CROSSING}[phase]
        length = fs.DOCK_WAIT if phase.startswith("dock") else fs.CROSSING
        script.db.epoch = time.time() - offset - (start + length / 2.0)
        fs.tick()

    def test_board_refused_when_no_ferry_docked(self):
        # put every vessel away from end a
        route_id = "gnosis"
        dock = fs.dock_room("main:gnosis")
        self.char1.location = dock
        found_gap = False
        for vessel in range(fs.VESSELS):
            pass
        # shift clock until no ferry is docked at end a
        from evennia.scripts.models import ScriptDB

        script = ScriptDB.objects.filter(db_key="holm_ferry_service").first()
        base = time.time()
        for step in range(0, 180):
            script.db.epoch = base - step
            if fs.docked_deck(route_id, "main:gnosis") is None:
                found_gap = True
                break
        self.assertTrue(found_gap)
        self.assertFalse(fs.board(self.char1, "main:gnosis", route_id))
        self.assertEqual(self.char1.location, dock)

    def test_pets_follow_owner_aboard(self):
        deck = self._set_phase("ravenmoor", 0, "dock_a")
        dock = fs.dock_room("main:ravenmoor")
        self.char1.location = dock
        pet = create_object("typeclasses.monsters.Monster", key="a loyal dog", location=dock)
        pet.db.following_char_id = self.char1.id
        self.assertTrue(fs.board(self.char1, "main:ravenmoor", "ravenmoor"))
        from world import delayed_followers
        self.assertEqual(pet.location, dock)
        delayed_followers.arrive(pet.pk)
        self.assertEqual(pet.location, deck)

    def test_reload_lands_passengers_at_dock(self):
        deck = self._set_phase("frostmere", 1, "cross_ab")
        self.char1.location = fs.dock_room("main:frostmere")
        deck.ndb.ferry_release = True
        self.char1.move_to(deck, quiet=True)
        deck.ndb.ferry_release = False
        moved = fs.land_everyone_safely()
        self.assertGreaterEqual(moved, 1)
        self.assertEqual(self.char1.location, fs.dock_room("frostmere_anchorage"))

    def test_legacy_exit_becomes_gangway(self):
        quays = self.rooms["Valenholm Harbor Quays"]
        gnosis = self.rooms["Gnosis Timber Pier"]
        ex = create_object("typeclasses.exits.Exit", key="ferry gnosis", location=quays, destination=gnosis)
        fs.ensure_ferries()
        ex.refresh_from_db()
        self.assertEqual(ex.db.ferry_route, "gnosis")
        self.assertNotEqual(ex.destination, gnosis)

    def test_schedule_text(self):
        lines = fs.schedule_lines(fs.dock_room("ironcoast_pier"))
        text = "\n".join(lines)
        self.assertIn("next departure in", text)
        self.assertIn("Ashenreach", text)
        self.assertIn("Ironcoast Docks", text)
        for line in lines:
            self.assertLessEqual(len(line), 60, line)
