"""Standalone tests for HOLM Sensory Combat and Room Geometry.

Run from the repo root:
    /workspace/reddragon/venv/bin/python tests/test_sensory_geometry.py
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "game"))

from world import sensory_geometry as sg  # noqa: E402


class TestRoomGeometry(unittest.TestCase):
    def test_presets_exist(self):
        for key in ("open_plaza", "street", "tavern_hall", "narrow_corridor", "cockroach_tunnel"):
            self.assertIn(key, sg.PRESETS)

    def test_preset_values(self):
        self.assertEqual(sg.OPEN_PLAZA.enclosure, "open")
        self.assertEqual(sg.STREET.enclosure, "semi_enclosed")
        self.assertEqual(sg.TAVERN_HALL.enclosure, "enclosed")
        self.assertEqual(sg.NARROW_CORRIDOR.width_m, 1.2)
        self.assertEqual(sg.COCKROACH_TUNNEL.width_m, 0.9)
        self.assertEqual(sg.COCKROACH_TUNNEL.ceiling_m, 1.6)
        self.assertEqual(sg.COCKROACH_TUNNEL.enclosure, "tunnel")
        self.assertEqual(sg.COCKROACH_TUNNEL.name, "Maggot-Lair Cockroach Tunnel")

    def test_preset_lookup_by_name(self):
        self.assertIs(sg.preset("Narrow Corridor"), sg.NARROW_CORRIDOR)
        self.assertIs(sg.preset("maggot-lair cockroach tunnel"), sg.COCKROACH_TUNNEL)
        with self.assertRaises(KeyError):
            sg.preset("moon")

    def test_validation(self):
        with self.assertRaises(ValueError):
            sg.RoomGeometry(0, 3.0)
        with self.assertRaises(ValueError):
            sg.RoomGeometry(3.0, -1)
        with self.assertRaises(ValueError):
            sg.RoomGeometry(3.0, 3.0, "tight")
        with self.assertRaises(ValueError):
            sg.RoomGeometry(3.0, 3.0, "open", "loud")
        with self.assertRaises(ValueError):
            sg.RoomGeometry(3.0, 3.0, "open", "quiet", "mist")

    def test_vocabularies(self):
        self.assertEqual(sg.ENCLOSURES, ("open", "semi_enclosed", "enclosed", "tunnel"))
        self.assertEqual(sg.SOUND_MASKS, ("quiet", "surf_roar", "thunderstorm", "screams", "market_din"))
        self.assertEqual(sg.SIGHT_MASKS, ("clear", "fog", "smoke", "darkness", "blinding_spray"))

    def test_tags_round_trip(self):
        tags = sg.COCKROACH_TUNNEL.with_masks("screams", "darkness").to_tags()
        rebuilt = sg.geometry_from_tags(tags)
        self.assertEqual(rebuilt.width_m, 0.9)
        self.assertEqual(rebuilt.sound_mask, "screams")
        self.assertEqual(rebuilt.sight_mask, "darkness")
        fallback = sg.geometry_from_tags({})
        self.assertEqual(fallback.width_m, sg.OPEN_PLAZA.width_m)

    def test_with_masks_keeps_geometry(self):
        stormy = sg.STREET.with_masks(sound_mask="thunderstorm")
        self.assertEqual(stormy.width_m, sg.STREET.width_m)
        self.assertEqual(stormy.sound_mask, "thunderstorm")
        self.assertEqual(stormy.sight_mask, "clear")
        self.assertEqual(sg.STREET.sound_mask, "quiet")


class TestWideArc(unittest.TestCase):
    def test_classification(self):
        for s in ("whirlwind", "cleave", "sweep", "Whirlwind"):
            self.assertEqual(sg.classify_attack(s), "wide_arc")
        for w in ("greatsword", "halberd", "Great Sword"):
            self.assertEqual(sg.classify_attack(weapon=w), "wide_arc")
        self.assertEqual(sg.classify_attack("whirlwind", "dagger"), "wide_arc")

    def test_open_rooms_allow_full_swing(self):
        for room in (sg.OPEN_PLAZA, sg.STREET, sg.TAVERN_HALL):
            r = sg.resolve_geometry(room, "whirlwind")
            self.assertTrue(r.allowed)
            self.assertFalse(r.blocked)
            self.assertFalse(r.penalized)
            self.assertEqual(r.damage_multiplier, 1.0)

    def test_narrow_corridor_penalizes(self):
        r = sg.resolve_geometry(sg.NARROW_CORRIDOR, "cleave")
        self.assertTrue(r.allowed)
        self.assertTrue(r.penalized)
        self.assertFalse(r.blocked)
        self.assertEqual(r.damage_multiplier, sg.WIDE_ARC_PENALTY_MULTIPLIER)
        self.assertIn("scrapes stone", r.message)
        self.assertIn("1.2 m", r.message)

    def test_cockroach_tunnel_blocks(self):
        for skill, weapon in (("whirlwind", None), ("sweep", None), (None, "greatsword"), (None, "halberd")):
            r = sg.resolve_geometry(sg.COCKROACH_TUNNEL, skill, weapon)
            self.assertTrue(r.blocked, (skill, weapon))
            self.assertFalse(r.allowed)
            self.assertEqual(r.damage_multiplier, 0.0)
            self.assertIn("stone", r.message)
            self.assertIn("0.9 m", r.message)

    def test_low_ceiling_penalizes_wide_room(self):
        cellar = sg.RoomGeometry(5.0, 2.0, "enclosed")
        r = sg.resolve_geometry(cellar, "whirlwind")
        self.assertTrue(r.penalized)
        self.assertIn("ceiling", r.message)
        crawl = sg.RoomGeometry(5.0, 1.5, "enclosed")
        self.assertTrue(sg.resolve_geometry(crawl, "whirlwind").blocked)

    def test_threshold_is_two_meters(self):
        self.assertFalse(sg.resolve_geometry(sg.RoomGeometry(2.0, 3.0, "enclosed"), "sweep").penalized)
        self.assertTrue(sg.resolve_geometry(sg.RoomGeometry(1.99, 3.0, "enclosed"), "sweep").penalized)


class TestPiercingRanged(unittest.TestCase):
    def test_classification(self):
        for w in ("bow", "crossbow", "dagger", "spear"):
            self.assertEqual(sg.classify_attack(weapon=w), "piercing_ranged")

    def test_bonus_in_narrow_corridor(self):
        for w in ("bow", "crossbow", "dagger", "spear"):
            r = sg.resolve_geometry(sg.NARROW_CORRIDOR, weapon=w)
            self.assertEqual(r.accuracy_bonus, sg.NARROW_ACCURACY_BONUS)
            self.assertEqual(r.crit_bonus, sg.NARROW_CRIT_BONUS)
            self.assertTrue(r.allowed)

    def test_stronger_bonus_in_tunnel(self):
        r = sg.resolve_geometry(sg.COCKROACH_TUNNEL, weapon="spear")
        self.assertEqual(r.accuracy_bonus, sg.TUNNEL_ACCURACY_BONUS)
        self.assertEqual(r.crit_bonus, sg.TUNNEL_CRIT_BONUS)
        self.assertGreater(r.accuracy_bonus, sg.NARROW_ACCURACY_BONUS)

    def test_no_bonus_in_wide_rooms(self):
        for room in (sg.OPEN_PLAZA, sg.STREET, sg.TAVERN_HALL):
            r = sg.resolve_geometry(room, weapon="bow")
            self.assertEqual(r.accuracy_bonus, 0.0)
            self.assertEqual(r.crit_bonus, 0.0)
        self.assertTrue(sg.resolve_geometry(sg.RoomGeometry(1.5, 3.0), weapon="bow").accuracy_bonus > 0)
        self.assertEqual(sg.resolve_geometry(sg.RoomGeometry(1.6, 3.0), weapon="bow").accuracy_bonus, 0.0)


class TestBackblast(unittest.TestCase):
    def test_classification(self):
        for s in ("fireball", "meteor", "detonate"):
            self.assertEqual(sg.classify_attack(s), "explosive")

    def test_no_backblast_in_open_or_semi(self):
        for room in (sg.OPEN_PLAZA, sg.STREET):
            r = sg.resolve_geometry(room, "fireball", caster="Mira", allies=["Bram"])
            self.assertFalse(r.backblast)
            self.assertEqual(r.backblast_hits, [])
            self.assertEqual(sg.backblast_damage(40, r), 0.0)

    def test_backblast_in_enclosed_and_tunnel(self):
        for room in (sg.TAVERN_HALL, sg.NARROW_CORRIDOR, sg.COCKROACH_TUNNEL):
            for spell in ("fireball", "meteor", "detonate"):
                r = sg.resolve_geometry(room, spell, caster="Mira", allies=["Bram", "Rook"])
                self.assertTrue(r.backblast, (room.name, spell))
                self.assertEqual(r.backblast_hits, ["Mira", "Bram", "Rook"])
                self.assertIn("BACKBLAST", r.message)
                self.assertIn("rebounds off the walls", r.message)

    def test_tunnel_rebounds_harder(self):
        enc = sg.resolve_geometry(sg.TAVERN_HALL, "fireball")
        tun = sg.resolve_geometry(sg.COCKROACH_TUNNEL, "fireball")
        self.assertEqual(sg.backblast_damage(40, enc), 20.0)
        self.assertEqual(sg.backblast_damage(40, tun), 30.0)

    def test_wards_protect(self):
        r = sg.resolve_geometry(sg.COCKROACH_TUNNEL, "meteor", caster="Mira", allies=["Bram", "Rook"], warded=["bram"])
        self.assertEqual(r.backblast_hits, ["Mira", "Rook"])
        full = sg.resolve_geometry(sg.TAVERN_HALL, "detonate", caster="Mira", allies=["Bram"], warded=["Mira", "Bram"])
        self.assertTrue(full.backblast)
        self.assertEqual(full.backblast_hits, [])
        self.assertIn("wards hold", full.message)

    def test_caster_not_duplicated(self):
        r = sg.resolve_geometry(sg.TAVERN_HALL, "fireball", caster="Mira", allies=["Mira", "Bram"])
        self.assertEqual(r.backblast_hits, ["Mira", "Bram"])


class TestNormalAttacks(unittest.TestCase):
    def test_normal_attack_unaffected(self):
        r = sg.resolve_geometry(sg.COCKROACH_TUNNEL, "attack", "mace")
        self.assertEqual(r.category, "normal")
        self.assertTrue(r.allowed)
        self.assertEqual(r.damage_multiplier, 1.0)


class TestSoundMasking(unittest.TestCase):
    def test_quiet_room_hears_arrival(self):
        a = sg.arrival_perception(sg.OPEN_PLAZA, arriver="A guard")
        self.assertTrue(a.heard)
        self.assertTrue(a.detected)
        self.assertFalse(a.silent)
        self.assertTrue(sg.footsteps_audible(sg.OPEN_PLAZA))
        self.assertTrue(sg.verbal_cues_audible(sg.OPEN_PLAZA))

    def test_every_noise_masks_footsteps(self):
        for mask in ("surf_roar", "thunderstorm", "screams", "market_din"):
            room = sg.STREET.with_masks(sound_mask=mask)
            self.assertTrue(sg.sound_masked(room))
            self.assertFalse(sg.footsteps_audible(room))
            self.assertFalse(sg.verbal_cues_audible(room))
            a = sg.arrival_perception(room, arriver="A guard")
            self.assertFalse(a.heard)
            self.assertTrue(a.silent)
            # Clear sight still spots the arrival visually.
            self.assertTrue(a.seen)
            self.assertTrue(a.detected)

    def test_stealth_unheard_even_when_quiet(self):
        a = sg.arrival_perception(sg.OPEN_PLAZA, arrival_is_stealthy=True, arriver="A cutpurse")
        self.assertFalse(a.heard)
        self.assertTrue(a.seen)

    def test_ambush_silent_and_unseen_when_both_masked(self):
        room = sg.COCKROACH_TUNNEL.with_masks("screams", "darkness")
        a = sg.arrival_perception(room, arrival_is_stealthy=True, arriver="A giant roach")
        self.assertFalse(a.heard)
        self.assertFalse(a.seen)
        self.assertFalse(a.detected)
        self.assertIn("neither hear nor see", a.message)

    def test_ambush_in_noise_and_dark_spotted_with_lantern(self):
        room = sg.COCKROACH_TUNNEL.with_masks("screams", "darkness")
        a = sg.arrival_perception(room, ["lantern"], arrival_is_stealthy=True, arriver="A giant roach")
        self.assertTrue(a.seen)
        self.assertTrue(a.detected)
        self.assertFalse(a.heard)


class TestSightMasking(unittest.TestCase):
    OCC = ["Mira", "Bram", "Brood Queen"]

    def test_clear_sight(self):
        self.assertEqual(sg.visible_occupants(sg.TAVERN_HALL, self.OCC, observer="Mira"), self.OCC)
        aim = sg.ranged_targeting(sg.TAVERN_HALL)
        self.assertFalse(aim.impaired)
        self.assertEqual(aim.accuracy_penalty, 0.0)

    def test_every_sight_mask_hides_and_impairs(self):
        for mask in ("fog", "smoke", "darkness", "blinding_spray"):
            room = sg.STREET.with_masks(sight_mask=mask)
            self.assertTrue(sg.sight_masked(room))
            self.assertEqual(sg.visible_occupants(room, self.OCC, observer="Mira"), ["Mira"])
            self.assertEqual(sg.visible_occupants(room, self.OCC), [])
            aim = sg.ranged_targeting(room)
            self.assertTrue(aim.impaired)
            self.assertGreater(aim.accuracy_penalty, 0.0)

    def test_darkness_penalty_is_worst(self):
        p = sg.SIGHT_RANGED_PENALTY
        self.assertGreater(p["darkness"], p["fog"])
        self.assertGreater(p["darkness"], p["smoke"])

    def test_true_sight_and_tremorsense_pierce_all(self):
        for mask in ("fog", "smoke", "darkness", "blinding_spray"):
            room = sg.STREET.with_masks(sight_mask=mask)
            for counter in ("true_sight", "tremorsense", "True Sight"):
                self.assertEqual(sg.visible_occupants(room, self.OCC, [counter]), self.OCC)
                self.assertFalse(sg.ranged_targeting(room, [counter]).impaired)

    def test_lights_only_help_darkness(self):
        dark = sg.STREET.with_masks(sight_mask="darkness")
        fog = sg.STREET.with_masks(sight_mask="fog")
        for light in ("torch", "lantern", "arcane light"):
            self.assertTrue(sg.sight_revealed(dark, [light]))
            self.assertFalse(sg.sight_revealed(fog, [light]))
        self.assertTrue(sg.sight_revealed(sg.STREET.with_masks(sight_mask="smoke"), ["flare"]))
        self.assertFalse(sg.sight_revealed(fog, ["flare"]))

    def test_gust_clears_fog_smoke_spray_not_darkness(self):
        for mask in ("fog", "smoke", "blinding_spray"):
            self.assertTrue(sg.sight_revealed(sg.STREET.with_masks(sight_mask=mask), ["gust of wind"]))
        self.assertFalse(sg.sight_revealed(sg.STREET.with_masks(sight_mask="darkness"), ["gust_of_wind"]))

    def test_echolocation_fails_in_noise(self):
        quiet_dark = sg.STREET.with_masks(sight_mask="darkness")
        noisy_dark = sg.STREET.with_masks("thunderstorm", "darkness")
        self.assertTrue(sg.sight_revealed(quiet_dark, ["echolocation"]))
        self.assertFalse(sg.sight_revealed(noisy_dark, ["echolocation"]))
        self.assertTrue(sg.sight_revealed(noisy_dark, ["tremorsense"]))

    def test_heard_but_unseen_arrival(self):
        room = sg.STREET.with_masks(sight_mask="fog")
        a = sg.arrival_perception(room, arriver="A sailor")
        self.assertTrue(a.heard)
        self.assertFalse(a.seen)
        self.assertTrue(a.detected)

    def test_sense_lines(self):
        self.assertEqual(sg.room_sense_lines(sg.STREET), [])
        lines = sg.room_sense_lines(sg.STREET.with_masks("surf_roar", "blinding_spray"))
        self.assertEqual(len(lines), 2)


class TestNoDashes(unittest.TestCase):
    def test_sources_have_no_em_or_en_dashes(self):
        paths = [os.path.join(ROOT, "game", "world", "sensory_geometry.py"), os.path.abspath(__file__)]
        for p in paths:
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, p)
            self.assertNotIn("\u2013", text, p)

    def test_messages_have_no_dashes(self):
        rooms = list(sg.PRESETS.values())
        msgs = []
        for room in rooms:
            for skill, weapon in (("whirlwind", None), (None, "halberd"), (None, "spear"), ("fireball", None)):
                msgs.append(sg.resolve_geometry(room, skill, weapon, caster="Mira", allies=["Bram"]).message)
            for snd in sg.SOUND_MASKS:
                for sight in sg.SIGHT_MASKS:
                    r2 = room.with_masks(snd, sight)
                    msgs.append(sg.arrival_perception(r2).message)
                    msgs.append(sg.arrival_perception(r2, arrival_is_stealthy=True).message)
                    msgs.append(sg.ranged_targeting(r2).message)
        for m in msgs:
            self.assertNotIn("\u2014", m)
            self.assertNotIn("\u2013", m)


if __name__ == "__main__":
    unittest.main(verbosity=2)
