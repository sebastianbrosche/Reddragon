"""
Tests for HOLM Druid family skill and spell sweep (BBSB-335).

Covers:
  * Full coverage of all 20 IoM Druid/Shapeshifter/Woodsman guilds (208 unique
    skills and spells) in ALL_ABILITIES, trainable guild plans, and spell/use
    dispatch.
  * Cat and bird form carry-nothing enforcement (drop on shift, get/wear/wield
    refused while shifted, allowed after shift back).
  * Every newly implemented effect archetype: Animal Tamer, Herbalist, Weather
    Watcher, Shaman of Soil, Chanter of Deep Earth, Shapeshifter/Beast/Dragon,
    Woodsman/Sylvan, and tracking reuse.

No em dashes or en dashes.
"""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest


class TestDruidSweep(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.room = self.room1
        self.room.key = "Whispering Pinewood"
        self.room.db.outdoors = True
        self.room.db.indoors = False
        self.char.db.char_class = "Shapeshifter"
        self.char.db.main_guilds = ["Shapeshifter"]
        self.char.db.guild_level = 20
        self.char.db.level = 30
        self.char.db.hp = 200
        self.char.db.max_hp = 250
        self.char.db.sp = 250
        self.char.db.max_sp = 250
        self.char.db.druid_branch = "beast"
        self.char.db.druid_forms = ["wolf", "cat", "falcon", "bear", "tiger", "eagle", "dragon"]

    def _teach(self, char, *abilities):
        from world import prestige as P
        P.ensure(char)
        sk = dict(char.db.skills or {})
        for ab in abilities:
            sk[ab] = 50
        char.db.skills = sk

    def test_full_iom_coverage_and_trainable_plans(self):
        from world import guilds as G, guild_kit_expansion as GKE, spells as SP, druid_sweep as DS

        druid_plans = set()
        for gname in ("Shapeshifter", "Grovekeeper", "Sylvan Warden"):
            druid_plans.update(GKE.GUILD_LEVEL_PLANS.get(gname, {}).keys())

        # Every ability in SWEEP_ABILITIES and DRUID_SUBTREE_ORDERS must exist
        # in ALL_ABILITIES and be trainable in at least one Druid-family guild.
        all_listed = set(DS.SWEEP_ABILITIES.keys())
        for entries in DS.DRUID_SUBTREE_ORDERS.values():
            for _lvl, ab in entries:
                all_listed.add(ab)

        for ab in sorted(all_listed):
            self.assertIn(ab, G.ALL_ABILITIES, f"Missing from ALL_ABILITIES: {ab}")
            self.assertIn(ab, druid_plans, f"Missing from Druid trainable plans: {ab}")
            spec = G.ALL_ABILITIES[ab]
            if spec["kind"] == "spell":
                self.assertIn(ab, SP.SPELLS, f"Spell missing from spells.SPELLS: {ab}")

    def test_no_em_or_en_dashes_in_druid_sweep(self):
        import inspect
        from world import druid_sweep as DS
        src = inspect.getsource(DS)
        self.assertNotIn("\u2014", src)
        self.assertNotIn("\u2013", src)

    def test_cat_and_bird_carry_nothing_enforced(self):
        from world import druid_arts as DA
        from commands.equipment import CmdGet, CmdWear, CmdWield

        sword = create_object("typeclasses.items.GameItem", key="iron sword", location=self.char)
        sword.db.category = "weapon"
        cloak = create_object("typeclasses.items.GameItem", key="moss cloak", location=self.char)
        cloak.db.category = "armor"
        cloak.db.slot = "cloak"

        # Shift into cat: must drop carried items to the room
        out = DA.shift(self.char, "cat")
        self.assertIn("cannot carry items", out.lower())
        self.assertEqual(sword.location, self.room)
        self.assertEqual(cloak.location, self.room)
        self.assertTrue(DA.carry_blocked(self.char))

        # Trying to get while in cat form is blocked
        msgs = []
        self.char.msg = lambda text="", **kw: msgs.append(str(text))
        cmd_get = CmdGet()
        cmd_get.caller = self.char
        cmd_get.args = "iron sword"
        cmd_get.cmdstring = "get"
        cmd_get.func()
        self.assertTrue(any("cannot carry" in m.lower() for m in msgs))
        self.assertEqual(sword.location, self.room)

        # Trying to wear/wield while in falcon form is blocked
        DA.shift(self.char, "falcon")
        msgs.clear()
        cmd_wield = CmdWield()
        cmd_wield.caller = self.char
        cmd_wield.args = "iron sword"
        cmd_wield.cmdstring = "wield"
        cmd_wield.func()
        self.assertTrue(any("cannot wield" in m.lower() for m in msgs))

        msgs.clear()
        cmd_wear = CmdWear()
        cmd_wear.caller = self.char
        cmd_wear.args = "moss cloak"
        cmd_wear.cmdstring = "wear"
        cmd_wear.func()
        self.assertTrue(any("cannot wear" in m.lower() for m in msgs))

        # Shift back: carry_blocked is False
        DA.shift(self.char, "back")
        self.assertFalse(DA.carry_blocked(self.char))

    def test_herbalist_gather_and_mix(self):
        from world import druid_sweep as DS, spells as SP

        self._teach(self.char, "find herbs", "mix healing balm", "mix potion of the warrior")
        msgs = []
        self.char.msg = lambda text="", **kw: msgs.append(str(text))

        self.assertTrue(DS.handle_use(self.char, "find herbs", ""))
        herbs = [o for o in self.char.contents if getattr(o.db, "druid_herb", False)]
        self.assertEqual(len(herbs), 1)

        self.assertTrue(DS.handle_spell(self.char, "mix potion of the warrior", SP.SPELLS["mix potion of the warrior"], ""))
        potions = [o for o in self.char.contents if "warrior" in o.key.lower()]
        self.assertEqual(len(potions), 1)
        self.assertGreater(DS.passive_outgoing_mult(self.char), 1.0)

    def test_animal_tamer_trainer_healer(self):
        from world import druid_arts as DA, druid_sweep as DS, spells as SP

        self._teach(self.char, "call for wolf", "recall animal", "animal training", "teach bravery", "mend beast", "groom")
        msgs = []
        self.char.msg = lambda text="", **kw: msgs.append(str(text))

        self.assertTrue(DS.handle_spell(self.char, "call for wolf", SP.SPELLS["call for wolf"], ""))
        comps = DA.companions(self.char)
        self.assertTrue(len(comps) >= 1)

        self.assertTrue(DS.handle_use(self.char, "animal training", ""))
        self.assertGreater(float(comps[0].db.trained_bonus or 0.0), 0.0)

        self.assertTrue(DS.handle_use(self.char, "teach bravery", ""))
        self.assertIn("bravery", comps[0].db.trained_traits)

        comps[0].db.hp = 10
        comps[0].db.max_hp = 80
        self.assertTrue(DS.handle_spell(self.char, "mend beast", SP.SPELLS["mend beast"], ""))
        self.assertGreater(int(comps[0].db.hp), 10)

    def test_weather_watcher_soil_shaman_deep_earth(self):
        from world import druid_sweep as DS, spells as SP

        msgs = []
        self.char.msg = lambda text="", **kw: msgs.append(str(text))

        # Weather
        self.assertTrue(DS.handle_spell(self.char, "call clouds", SP.SPELLS["call clouds"], ""))
        self.assertEqual(self.room.db.weather, "storm")
        self.assertTrue(DS.handle_use(self.char, "weather sense", ""))
        self.assertTrue(DS.handle_spell(self.char, "clear clouds", SP.SPELLS["clear clouds"], ""))
        self.assertEqual(self.room.db.weather, "clear")
        self.assertTrue(DS.handle_spell(self.char, "living lightningrod", SP.SPELLS["living lightningrod"], ""))
        self.assertIsNotNone(DS._get_buff(self.char, "druid_lightningrod"))

        # Shaman of Soil: grow personal tree + homecoming
        self.assertTrue(DS.handle_spell(self.char, "grow personal tree", SP.SPELLS["grow personal tree"], ""))
        self.assertIsNotNone(self.char.db.druid_personal_tree)
        self.char.move_to(self.room2, quiet=True)
        self.assertEqual(self.char.location, self.room2)
        self.assertTrue(DS.handle_spell(self.char, "homecoming", SP.SPELLS["homecoming"], ""))
        self.assertEqual(self.char.location, self.room)

        # Chanter of Deep Earth: crystal attunement + ritual of creation
        self.assertTrue(DS.handle_spell(self.char, "crystal attunement", SP.SPELLS["crystal attunement"], "fire"))
        self.assertGreater(DS.passive_outgoing_mult(self.char), 1.0)
        self.assertLess(DS.passive_incoming_mult(self.char), 1.0)
        self.assertTrue(DS.handle_use(self.char, "ritual of creation", ""))

    def test_woodsman_sylvan_and_tracking_reuse(self):
        from world import druid_sweep as DS, spells as SP

        self._teach(
            self.char, "scavenge wood", "weave twigshield", "spiritual transfer",
            "memorize location", "pathfinding", "prepare weapon", "prepare shield",
            "avenging fury", "nightvision", "cover tracks", "false trail", "pass without trace",
        )
        msgs = []
        self.char.msg = lambda text="", **kw: msgs.append(str(text))

        self.assertTrue(DS.handle_use(self.char, "scavenge wood", ""))
        self.assertTrue(any(getattr(o.db, "druid_wood", False) for o in self.char.contents))

        self.assertTrue(DS.handle_use(self.char, "weave twigshield", ""))
        self.assertTrue(any("twig shield" in o.key.lower() for o in self.char.contents))

        hp_before = int(self.char.db.hp)
        self.char.db.sp = 50
        self.assertTrue(DS.handle_use(self.char, "spiritual transfer", ""))
        self.assertLess(int(self.char.db.hp), hp_before)
        self.assertGreater(int(self.char.db.sp), 50)

        self.assertTrue(DS.handle_use(self.char, "memorize location", ""))
        self.assertEqual(self.char.db.druid_memorized_room[0], self.room.id)
        self.assertTrue(DS.handle_use(self.char, "pathfinding", ""))

        self.assertTrue(DS.handle_use(self.char, "prepare weapon", ""))
        self.assertTrue(DS.handle_use(self.char, "prepare shield", ""))
        self.assertTrue(DS.handle_use(self.char, "avenging fury", ""))
        self.assertTrue(DS.handle_spell(self.char, "nightvision", SP.SPELLS["nightvision"], ""))

        # Tracking reuse (delegates to world/tracking.py)
        self.assertTrue(DS.handle_use(self.char, "cover tracks", ""))
        self.assertTrue(DS.handle_use(self.char, "hide tracks", ""))
        self.assertTrue(DS.handle_use(self.char, "false trail", ""))
        self.assertTrue(DS.handle_use(self.char, "pass without trace", ""))
