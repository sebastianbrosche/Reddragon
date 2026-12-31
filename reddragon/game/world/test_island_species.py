"""Tests for island-specific species, spawn guarding and live migration."""

from evennia.objects.models import ObjectDB
from evennia.server.models import ServerConfig
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import island_species as S
from world import island_species_runtime as R


class IslandSpeciesTests(EvenniaTest):
    def room(self, island, key=None):
        r = create_object("typeclasses.rooms.Room", key=key or ("Test " + island))
        r.db.island_id = island
        return r

    def monster(self, name, room):
        return create_object("typeclasses.monsters.Monster", key=name, location=room)

    def anchor(self, key, category, island):
        r = self.room(island)
        r.tags.add(key, category=category)
        return r

    def build_anchors(self):
        self.anchor("ashenreach_serpent_cove", "island_dock_room", "ashenreach_archipelago")
        self.anchor("vh_campfire", "verdant_id", "verdant_holm")
        self.anchor("ef_misty_dock", "elf_forest_room", "misty_islands")

    def test_palettes_and_exclusive_races(self):
        for island, data in S.ISLANDS.items():
            for rep in list(data[1:3]) + list(S.VARIANTS[island]):
                self.assertTrue(S.allowed(S.classify(rep), island), (island, rep))
        for island in S.ISLANDS:
            for pest in ("a harbor seagull", "a city pigeon", "a juggling imp", "a sewer rat"):
                self.assertEqual(S.reskin_name(pest, island), pest)
            elf = S.reskin_name("an elven scout", island)
            dragon = S.reskin_name("a red dragon", island)
            self.assertEqual(S.classify(elf) == "elf", island == "misty_islands")
            self.assertEqual(S.classify(dragon) == "dragon", island == "gloomhollow_isle")
            demon = S.reskin_name("a horned demon", island)
            self.assertEqual(S.classify(demon) == "demon", island == "gloomhollow_isle")
            ogre = S.reskin_name("an ogre brute", island)
            self.assertEqual(S.classify(ogre) == "ogre", island == "verdant_holm")

    def test_display_guard_preserves_gameplay(self):
        frost = self.room("frostmere")
        mob = self.monster("a sneaky goblin", frost)
        mob.aliases.add("goblin")
        mob.tags.add("goblin")
        mob.tags.add("sneaky_goblin_id", category="test_spawn_id")
        mob.db.short_name = "sneaky goblin"
        mob.db.desc = "A sneaky goblin hides behind a rock."
        values = {
            "level": 12, "xp_reward": 25000, "hp": 80, "max_hp": 100,
            "room_lock": "engaged", "dharan_drops": ["ring_a", "sword_b"],
            "signature_drops": ["ring_a"], "monster_id": "sneaky_goblin",
        }
        for k, v in values.items():
            setattr(mob.db, k, v)

        shown = mob.get_display_name(self.char1)
        self.assertNotIn("goblin", mob.key)
        self.assertIn("troll", mob.key)
        self.assertNotIn("goblin", mob.db.desc)
        self.assertNotIn("goblin", list(mob.aliases.all()))
        self.assertTrue(mob.tags.has("sneaky_goblin_id", category="test_spawn_id"))
        for k, v in values.items():
            actual = getattr(mob.db, k)
            if isinstance(v, list):
                actual = list(actual)
            self.assertEqual(actual, v, k)
        self.assertFalse(R.enforce(mob, force=True))
        self.assertTrue(shown)

    def test_delayed_spawn_guard(self):
        from typeclasses.monsters import _grade_spawned_monster
        mob = self.monster("an elven ranger", self.room("verdant_holm"))
        mob.db.level = 10
        mob.db.hp = 20
        mob.db.max_hp = 20
        _grade_spawned_monster(mob.pk)
        self.assertNotEqual(S.classify(mob.key), "elf")

    def test_companions_and_story_outliers_are_kept(self):
        frost = self.room("frostmere")
        pet = self.monster("a raised goblin", frost)
        pet.db.is_pet = True
        self.assertFalse(R.enforce(pet, force=True))
        self.assertEqual(pet.key, "a raised goblin")

        orc = self.monster("Quarry-Hammer Orc", self.room("aethelgard"))
        R.enforce(orc, force=True)
        self.assertEqual(orc.key, "Quarry-Hammer Orc")
        self.assertIn("exiled clan", orc.db.desc)

    def test_area_packs_relocate_elves_and_preserve_loot(self):
        from world.areas import subareas_registry
        pack = subareas_registry.load_pack("everrest/elven_camp")
        self.assertEqual(pack["island"], "misty_islands")
        self.assertTrue(all(r["island"] == "misty_islands" for r in pack["rooms"]))
        self.assertTrue(any(S.classify(m["key"]) == "elf" for m in pack["monsters"]))
        self.assertEqual(S.violations(pack), [])

        source = {
            "pack_id": "test", "name": "Test", "island": "frostmere",
            "rooms": [{"key": "r1", "name": "Snow Field", "island": "frostmere"}],
            "monsters": [{"id": "m1", "key": "a goblin", "room": "r1", "xp": 500,
                          "loot": ["gold ring"], "room_lock": "engaged"}],
        }
        out = S.normalize_area_pack(source)
        m = out["monsters"][0]
        self.assertEqual(m["id"], "m1")
        self.assertEqual(m["xp"], 500)
        self.assertEqual(m["loot"], ["gold ring"])
        self.assertEqual(m["room_lock"], "engaged")
        self.assertEqual(source["monsters"][0]["key"], "a goblin")
        self.assertEqual(S.violations(out), [])

    def test_migration_builds_homes_and_runs_once(self):
        from world import boss_lairs
        self.build_anchors()
        mob = self.monster("a green dragon", self.room("sunward_cape"))
        mob.db.xp_reward = 1234
        boss_lairs.build_lair("lair_tiamat_sanctum")
        ServerConfig.objects.conf(R.CONFIG_KEY, delete=True)

        result = R.migrate()
        self.assertGreaterEqual(result["reskinned"], 1)
        mob.refresh_from_db()
        self.assertNotEqual(S.classify(mob.key), "dragon")
        self.assertEqual(mob.db.xp_reward, 1234)

        deep = R.home_room("dc_dragon_deep")
        self.assertEqual(R.island_of(deep), "gloomhollow_isle")
        self.assertEqual(R.island_of(R.home_room("ot_square")), "verdant_holm")
        self.assertEqual(R.island_of(R.home_room("me_camp_2")), "misty_islands")

        entrance = R._tag("lair_tiamat_sanctum_secret_in", "boss_lair_exit")
        self.assertEqual(entrance.location, deep)
        tiamat = [
            o for o in ObjectDB.objects.filter(
                db_tags__db_category="boss_lair_mob")
            if o.key.startswith("Tiamat")
        ]
        self.assertTrue(tiamat)
        self.assertEqual(R.island_of(tiamat[0].location), "gloomhollow_isle")
        self.assertEqual(tiamat[0].db.xp_reward, 20000000)

        self.assertEqual(R.migrate(), {"skipped": True})
        again = R.migrate(force=True)
        self.assertEqual(again["reskinned"], 0)

        # Rebuilding the lair must keep the new entrance.
        boss_lairs.build_lair("lair_tiamat_sanctum")
        entrance = R._tag("lair_tiamat_sanctum_secret_in", "boss_lair_exit")
        self.assertEqual(entrance.location, deep)

    def test_non_dragon_raid_boss_stays_in_lair(self):
        room = self.room("aethelgard")
        boss = self.monster("a vampire duke", room)
        boss.db.is_raid_boss = True
        self.assertFalse(R.enforce(boss, force=True))
        self.assertEqual(boss.location, room)
        self.assertEqual(boss.key, "a vampire duke")
