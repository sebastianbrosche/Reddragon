"""Tests for the HOLM Witch (Coven of Mind) and Unraveler branches."""

from evennia.utils.test_resources import EvenniaTest

from world import guild_menu as GM
from world import guilds
from world import heathen_witch_unraveler as HWU
from world import spells


def _mk_monster(room, key="playbot dummy", hp=500, level=3):
    from evennia.utils.create import create_object

    mob = create_object("typeclasses.monsters.Monster", key=key, location=room)
    mob.db.is_monster = True
    mob.db.hp = hp
    mob.db.max_hp = hp
    mob.db.level = level
    return mob


class WitchUnravelerTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.key = "playbot_witch"
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(str(text))

    def _witch(self, gl=20):
        self.char.db.char_class = "Coven of Mind"
        self.char.db.main_guilds = ["Coven of Mind"]
        self.char.db.main_guild_levels = {"Coven of Mind": gl}
        self.char.db.guild_level = gl
        self.char.db.level = max(gl, 20)
        spells.ensure_sp(self.char)
        self.char.db.max_sp = 200
        self.char.db.sp = 200

    def _unraveler(self, gl=20):
        self.char.db.char_class = "Inquisitor of Dusk"
        self.char.db.main_guilds = ["Inquisitor of Dusk"]
        self.char.db.main_guild_levels = {"Inquisitor of Dusk": gl}
        self.char.db.guild_level = gl
        self.char.db.level = max(gl, 20)
        spells.ensure_sp(self.char)
        self.char.db.max_sp = 200
        self.char.db.sp = 200

    def test_new_abilities_registered(self):
        for key in ("evil eye", "charge broom", "pierce thought", "offer blood", "imprison soul"):
            self.assertIn(key, guilds.ALL_ABILITIES)
        self.assertIn("charge broom", spells.SPELLS)

    def _relative_order(self, guild, iom_names):
        plan = [ab for ab, _l in GM.guild_abilities(guild)]
        positions = [plan.index(n) for n in iom_names if n in plan]
        return positions == sorted(positions), plan

    def test_witch_unlock_order_follows_iom(self):
        iom = ["arcane light", "darkness", "magic dart", "ceremony", "mind sponge", "essence eye",
               "spectral push", "magical economy", "honor of the gods", "magic blast", "psychic fury",
               "transfer object", "psychic container", "meditate", "identify", "floating disc",
               "psychic transfer", "distant sell", "evil eye", "charge broom", "wrath of the covenant",
               "nerves of fire", "lore of the elders", "recall to covenant", "remove curse",
               "summon cauldron", "fill cauldron", "stir mixture of tremors", "stir explosive mixture",
               "brewing lore", "stir poisonous mixture", "stir magical mixture", "stir corrosive mixture"]
        ok, plan = self._relative_order("Coven of Mind", iom)
        self.assertTrue(ok, plan)

    def test_unraveler_unlock_order_follows_iom(self):
        psionics = ["pierce thought", "mental tide", "mind orbit", "memory lapse", "shock", "power leak",
                    "hypnotic gaze", "arc impulse", "cytokinesis", "mind shout"]
        blood = ["hand of balance", "summon ritual dagger", "summon vessel", "offer blood", "life drain",
                 "blood brotherhood", "blood healing", "energy drain", "bloodletting", "imprison soul", "soul drain"]
        ok, plan = self._relative_order("Inquisitor of Dusk", psionics)
        self.assertTrue(ok, plan)
        ok, plan = self._relative_order("Inquisitor of Dusk", blood)
        self.assertTrue(ok, plan)

    def test_existing_unlocks_never_later(self):
        for guild, old in HWU.OLD_LEVELS.items():
            now = dict(GM.guild_abilities(guild))
            for ab, lvl in old.items():
                self.assertIn(ab, now)
                self.assertLessEqual(now[ab], lvl, "%s %s" % (guild, ab))

    def test_broom_charge_banks_sp_and_caps(self):
        self._witch()
        ok, msg = HWU.charge_broom(self.char)
        self.assertTrue(ok, msg)
        self.assertGreater(HWU.broom_charge(self.char), 0)
        self.assertLessEqual(HWU.broom_charge(self.char), HWU.broom_cap(self.char))
        self.assertLess(int(self.char.db.sp), 200)
        self.assertLessEqual(HWU.broom_cap(self.char), int(self.char.db.max_sp * 0.7))

    def test_broom_needs_witch(self):
        self.char.db.char_class = "Heathen"
        ok, msg = HWU.charge_broom(self.char)
        self.assertFalse(ok)

    def test_cauldron_brews_and_throw_cooldown_equals_duration(self):
        from world import evennia_systems as sysmod

        self._witch()
        mob = _mk_monster(self.char.location)
        HWU.handle_spell(self.char, "summon cauldron", spells.SPELLS["summon cauldron"], "")
        HWU.handle_spell(self.char, "fill cauldron", spells.SPELLS["fill cauldron"], "")
        self.assertEqual(self.char.db.witch_cauldron, "filled", self.msgs)
        HWU.handle_spell(self.char, "stir explosive mixture", spells.SPELLS["stir explosive mixture"], "")
        pots = [o for o in self.char.contents if getattr(o.db, "witch_potion", None)]
        self.assertEqual(len(pots), 1, self.msgs)
        before = int(mob.db.hp)
        ok, msg = HWU.throw_potion(self.char, "explosive %s" % mob.key)
        self.assertTrue(ok, msg)
        self.assertTrue(mob.pk is None or int(mob.db.hp or 0) < before, self.msgs)
        cd = float(sysmod.cooldowns_of(self.char).time_left("witch_potion"))
        duration = HWU.POTIONS["stir explosive mixture"]["duration"]
        self.assertAlmostEqual(cd, duration, delta=2.0)
        ok, msg = HWU.throw_potion(self.char, "")
        self.assertFalse(ok)

    def test_evil_eye_hex_does_not_stack(self):
        self._witch()
        mob = _mk_monster(self.char.location)
        HWU.set_mark(mob, "hex", 60, weaken=0.2)
        first = HWU.outgoing_damage_mult(mob)
        HWU.set_mark(mob, "hex", 60, weaken=0.2)
        self.assertAlmostEqual(first, HWU.outgoing_damage_mult(mob))
        self.assertLess(first, 1.0)

    def test_pierce_thought_damages(self):
        self._unraveler()
        mob = _mk_monster(self.char.location)
        before = int(mob.db.hp)
        HWU.handle_spell(self.char, "pierce thought", spells.SPELLS["pierce thought"], mob.key)
        self.assertTrue(mob.pk is None or int(mob.db.hp or 0) < before, self.msgs)

    def test_blood_souls_and_patron(self):
        from evennia.utils.create import create_object

        self._unraveler()
        corpse = create_object("typeclasses.items.GameItem", key="corpse of a wolf", location=self.char.location)
        corpse.db.is_corpse = True
        corpse.db.mob_level = 5
        ok, msg = HWU.collect_blood(self.char)
        self.assertFalse(ok)  # no vessel yet
        self.char.db.unraveler_vessel = True
        ok, msg = HWU.collect_blood(self.char)
        self.assertTrue(ok, msg)
        self.assertGreater(HWU.blood(self.char), 0)
        ok, msg = HWU.collect_blood(self.char)
        self.assertFalse(ok)
        ok, msg = HWU.collect_soul(self.char)
        self.assertTrue(ok, msg)
        self.assertEqual(HWU.souls(self.char), 1)
        ok, msg = HWU.choose_patron(self.char, "mordulak")
        self.assertTrue(ok, msg)
        ok, msg = HWU.choose_patron(self.char, "shirija")
        self.assertFalse(ok)  # exclusive before level 80
        ok, msg = HWU.offer(self.char, "blood")
        self.assertTrue(ok, msg)
        self.assertEqual(HWU.blood(self.char), 0)

    def test_race_bars(self):
        from world import guild_lineup as GL

        class Dummy:
            pass

        self.char.db.race = "Dwarf"
        self.char.db.char_class = "Adventurer"
        self.char.db.main_guilds = []
        self.assertIsNotNone(GL.race_bar(self.char, "Coven of Mind"))
        self.assertIsNone(GL.race_bar(self.char, "Inquisitor of Dusk"))
        self.char.db.race = "Elf"
        self.assertIsNotNone(GL.race_bar(self.char, "Heathen"))
        self.assertIsNotNone(GL.race_bar(self.char, "Inquisitor of Dusk"))
