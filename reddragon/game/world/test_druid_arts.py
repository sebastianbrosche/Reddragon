"""Tests for HOLM Druid deepening: IoM skill order, forms, crystals, Thornblade enchants."""
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import druid_arts as DA
from world import guild_menu as GM


class DruidArtsTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.key = "playbot_druid"
        self.char.db.char_class = "Shapeshifter"
        self.char.db.main_guilds = ["Shapeshifter"]
        self.char.db.main_guild_levels = {"Shapeshifter": 20}
        self.char.db.guild_level = 20
        self.char.db.level = 30
        self.char.db.sp = 40000
        self.char.db.max_sp = 40000
        self.char.db.hp = 500
        self.char.db.max_hp = 500
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(str(text))

    def _mob(self, hp=5000):
        mob = create_object("typeclasses.monsters.Monster", key="moss troll", location=self.char.location)
        mob.db.is_monster = True
        mob.db.hp = hp
        mob.db.max_hp = hp
        mob.db.level = 10
        mob.db.dmg_min = 1
        mob.db.dmg_max = 2
        return mob

    def _weapon(self, kind):
        name = "Leaf blade" if kind == "leaf blade" else "Root staff"
        w = create_object("typeclasses.items.GameItem", key=name, location=self.char)
        w.db.druid_weapon = kind
        w.db.wielded = True
        return w

    def test_base_order_follows_iom(self):
        plan = dict(GM.guild_abilities("Shapeshifter"))
        keys = [k for _l, _i, k in DA.DRUID_BASE_ORDER]
        levels = [plan[k] for k in keys]
        self.assertEqual(levels, sorted(levels))
        self.assertEqual(plan["attack"], 1)
        self.assertEqual(plan["spirit wind"], plan["honor of the gods"])
        self.assertEqual(plan["rock rain"], plan["herb gathering"])
        self.assertLess(plan["thorn cloud"], plan["call dryad"])

    def test_thornblade_order_follows_iom(self):
        plan = dict(GM.guild_abilities("Grovekeeper"))
        keys = [k for _l, _i, k in DA.THORNBLADE_ORDER]
        levels = [plan[k] for k in keys]
        self.assertEqual(levels, sorted(levels))
        self.assertEqual(plan["carve leafblade"], plan["whittle rootstaff"])
        self.assertLess(plan["camping"], plan["carve leafblade"])

    def test_forms_need_quest(self):
        self.char.db.druid_branch = "beast"
        out = DA.shift(self.char, "bear")
        self.assertIn("not earned", out)
        self.assertIsNone(DA.current_form(self.char))
        self.char.db.druid_forms = ["bear"]
        DA.shift(self.char, "bear")
        self.assertEqual(DA.current_form(self.char), "bear")
        self.assertLess(DA.form_taken_mult(self.char), 1.0)
        DA.shift(self.char, "back")
        self.assertIsNone(DA.current_form(self.char))

    def test_form_quest_spawns_trial_and_win(self):
        self.char.db.druid_branch = "beast"
        self.char.location.db.indoors = False
        out = DA.form_quest_start(self.char, "wolf")
        self.assertIn("trial", out)
        self.assertEqual(self.char.db.druid_form_quest, "wolf")
        from evennia.objects.models import ObjectDB
        trial = ObjectDB.objects.get(id=self.char.db.druid_form_trial)
        trial.delete()
        DA.check_trial(self.char)
        self.assertIn("wolf", DA.earned_forms(self.char))

    def test_dragon_needs_animals(self):
        self.char.db.druid_branch = "beast"
        out = DA.form_quest_start(self.char, "dragon")
        self.assertIn("missing", out)

    def test_crystal_installments_and_burst(self):
        self.char.db.druid_branch = "stones"
        DA.forge(self.char, "pay 5000")
        self.assertIn("5000 of 15000", DA.crystal_text(self.char))
        DA.forge(self.char, "")
        self.assertIn("size", DA.crystal_text(self.char))
        gem = create_object("typeclasses.items.GameItem", key="Ruby", location=self.char)
        gem.db.is_gem = True
        gem.db.value = 180
        DA.forge(self.char, "gems")
        DA.merge_crystals(self.char)
        DA.drain_crystal(self.char)
        mob = self._mob()
        before = mob.db.hp
        out = DA.gem_spell(self.char, "troll")
        self.assertLess(mob.db.hp, before)
        self.assertIn("charge", out)

    def test_empty_crystal_refuses(self):
        self.char.db.druid_branch = "stones"
        DA.forge(self.char, "")
        st = DA._adept_state(self.char)
        st["charge"] = 0
        DA._save_crystal(self.char, st)
        self._mob()
        self.assertIn("empty", DA.gem_spell(self.char, "troll"))

    def test_leaf_hits_harder_than_staff(self):
        leaf = self._weapon("leaf blade")
        m_leaf = DA.weapon_damage_mult(self.char)
        leaf.db.wielded = False
        self._weapon("root staff")
        m_staff = DA.weapon_damage_mult(self.char)
        self.assertGreater(m_leaf, m_staff)

    def test_staff_holds_infusion_and_ward_leaf_does_not(self):
        self.char.db.druid_branch = "thorn"
        leaf = self._weapon("leaf blade")
        self.assertIn("no ward", DA.ward(self.char, "bark"))
        leaf.db.wielded = False
        staff = self._weapon("root staff")
        DA.infuse(self.char, "fire")
        DA.ward(self.char, "bark")
        data = DA._enchants(staff)
        self.assertEqual(data["infusion"], "fire")
        self.assertEqual(data["ward"], "bark")
        self.assertLess(DA.weapon_taken_mult(self.char), 1.0)

    def test_scout(self):
        self._mob()
        out = DA.scout(self.char, "troll")
        self.assertIn("Suggested infusion", out)

    def test_companion_and_camp(self):
        out = DA.companion_command(self.char, "call wolf")
        self.assertIn("wolf", out)
        self.assertEqual(len(DA.companions(self.char)), 1)
        self.char.location.db.indoors = False
        self.assertIn("campfire", DA.camp(self.char))

    def test_pools_have_twenty_lines_and_no_dashes(self):
        for pool in (DA.SHIFT_LINES, DA.REVERT_LINES, DA.CALL_LINES, DA.INFUSE_LINES, DA.CRYSTAL_LINES):
            self.assertGreaterEqual(len(pool), 20)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
