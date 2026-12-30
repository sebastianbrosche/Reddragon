"""
Unit tests for HOLM Wave E:
  1. Elemental terrain, altitude & lightning wet-ground backfire
  2. Druid 3-Cloud Toolkit (Thunderhead, Drenching Squall, Acid Mist + Fire detonation)
  3. 4-Tier progressive mastery-gated help <spell/skill>
  4. Spectrum Vision Layer: Ultraviolet Sight & Infrared Sight
"""

import random
import time
from evennia.utils.create import create_object
from evennia.utils.test_resources import BaseEvenniaTest

from typeclasses.characters import Character
from typeclasses.items import GameItem
from typeclasses.monsters import Monster
from typeclasses.rooms import Room


def _run_cmd(cmd_cls, caller, args="", cmdstring=None):
    msgs = []
    orig_msg = caller.msg

    def _cap(text=None, **kwargs):
        if isinstance(text, tuple):
            msgs.append(str(text[0]))
        elif text is not None:
            msgs.append(str(text))
        return orig_msg(text=text, **kwargs)

    caller.msg = _cap
    try:
        cmd = cmd_cls()
        cmd.caller = caller
        cmd.args = args
        cmd.cmdstring = cmdstring or cmd.key
        cmd.raw_string = "%s %s" % (cmd.cmdstring, args) if args else cmd.cmdstring
        cmd.parse()
        cmd.func()
    finally:
        caller.msg = orig_msg
    return "\n".join(msgs)


def _finish_test_chant(char, rounds=None):
    """Advance a pending chant for tests concerned with the spell's result."""
    from world import spell_chant

    st = spell_chant.pending(char)
    if st is None:
        return
    count = st["remaining"] if rounds is None else rounds
    for _ in range(count):
        if st.get("done"):
            break
        spell_chant._stop_timer(st)
        st["mode"] = None
        spell_chant._advance(st)


class TestWaveEWeatherMasteryVision(BaseEvenniaTest):
    character_typeclass = Character
    room_typeclass = Room

    def setUp(self):
        super().setUp()
        self.dry_room = create_object(Room, key="Dry Cobble Street")
        self.dry_room.db.desc = "Dry flagstones stretch cleanly."
        self.wet_room = create_object(Room, key="Misty Swamp Crossing")
        self.wet_room.db.terrain = "swamp"
        self.wet_room.db.desc = "Knee-deep marsh water pools around reeds."
        self.peak_room = create_object(Room, key="High Mountain Ridge")
        self.peak_room.db.terrain = "mountain"
        self.peak_room.db.altitude = "high"
        self.peak_room.db.desc = "Wind howls across the exposed peak."
        self.crypt_room = create_object(Room, key="Sunken Crypt")
        self.crypt_room.db.terrain = "crypt"
        self.crypt_room.db.dark = True
        self.crypt_room.db.uv_clue = "Violet runes read: step softly past the third pillar."
        self.crypt_room.db.hidden_trap = "Arcane frost-wire across the threshold."
        self.crypt_room.db.blood_curse_residue = "Faint crimson circle beside the altar."

        self.mage = create_object(Character, key="TestMage", location=self.wet_room)
        self.mage.db.char_class = "Stormbinder"
        self.mage.db.guild_level = 10
        self.mage.db.level = 5
        self.mage.db.hp = 100
        self.mage.db.max_hp = 100
        self.mage.db.sp = 80
        self.mage.db.max_sp = 80
        self.mage.db.mastery = {}

        self.druid = create_object(Character, key="TestDruid", location=self.dry_room)
        self.druid.db.char_class = "Grovekeeper"
        self.druid.db.guild_level = 10
        self.druid.db.level = 5
        self.druid.db.hp = 100
        self.druid.db.max_hp = 100
        self.druid.db.sp = 80
        self.druid.db.max_sp = 80
        self.druid.db.mastery = {}

    def _make_mob(self, key, room, hp=200, undead=False):
        mob = create_object(Monster, key=key, location=room)
        mob.db.is_monster = True
        mob.db.hp = hp
        mob.db.max_hp = hp
        mob.db.level = 2
        mob.db.is_undead = undead
        return mob

    # ------------------------------------------------------------ 1. Terrain & Lightning
    def test_terrain_detection_helpers(self):
        from world import environment as env

        self.assertFalse(env.is_wet_room(self.dry_room))
        self.assertTrue(env.is_wet_room(self.wet_room))
        self.assertTrue(env.is_high_altitude(self.peak_room))
        self.assertFalse(env.is_high_altitude(self.dry_room))
        self.assertTrue(env.is_dark_cave(self.crypt_room))
        self.assertFalse(env.is_dark_cave(self.dry_room))

        # Temporary wet_until from Drenching Squall makes a dry room wet.
        self.dry_room.db.wet_until = time.time() + 60
        self.assertTrue(env.is_wet_room(self.dry_room))

    def test_lightning_wet_boost_backfire_and_insulated_boots(self):
        from world import environment as env

        # Low mastery on wet ground: +35% damage and high backfire risk.
        self.mage.db.mastery = {"lightning bolt": 10}
        chance_low = env.wet_backfire_chance(self.mage, self.wet_room, "lightning bolt")
        self.assertGreater(chance_low, 0.40)

        # Higher mastery lowers backfire risk.
        self.mage.db.mastery = {"lightning bolt": 70}
        chance_mid = env.wet_backfire_chance(self.mage, self.wet_room, "lightning bolt")
        self.assertLess(chance_mid, chance_low)
        self.assertGreater(chance_mid, 0.0)

        # 100% mastery: 0% backfire!
        self.mage.db.mastery = {"lightning bolt": 100}
        self.assertEqual(env.wet_backfire_chance(self.mage, self.wet_room, "lightning bolt"), 0.0)

        # Dry ground: 0% backfire even at 0% mastery.
        self.mage.db.mastery = {"lightning bolt": 0}
        self.assertEqual(env.wet_backfire_chance(self.mage, self.dry_room, "lightning bolt"), 0.0)

        # Insulated boots counter wet-ground backfire completely!
        boots = create_object(GameItem, key="rubber-soled dwarf boots", location=self.mage)
        boots.db.insulated = True
        boots.db.worn = True
        self.assertTrue(env.has_insulated_boots(self.mage))
        self.assertEqual(env.wet_backfire_chance(self.mage, self.wet_room, "lightning bolt"), 0.0)

        # Remove boots and force backfire with deterministic rng -> hits caster and uninsulated ally.
        boots.delete()
        ally_bare = create_object(Character, key="WetAlly", location=self.wet_room)
        ally_bare.db.hp = 50
        ally_safe = create_object(Character, key="BootedAlly", location=self.wet_room)
        ally_safe.db.hp = 50
        safe_boots = create_object(GameItem, key="insulated boots", location=ally_safe)
        safe_boots.db.insulated = True
        safe_boots.db.worn = True

        class _AlwaysZeroRng:
            def random(self):
                return 0.0

        res = env.resolve_lightning_environment(
            self.mage, self.wet_room, 20, spell_key="lightning bolt", rng=_AlwaysZeroRng()
        )
        self.assertEqual(res["damage"], 27)  # 20 * 1.35
        self.assertTrue(res["backfired"])
        self.assertGreater(res["backfire_damage"], 0)
        self.assertTrue(any("waterlogged ground" in m for m in res["messages"]))

        splashed = env.apply_wet_backfire(self.mage, self.wet_room, res["backfire_damage"])
        self.assertLess(self.mage.db.hp, 100)
        self.assertIn(ally_bare, splashed)
        self.assertLess(ally_bare.db.hp, 50)
        self.assertNotIn(ally_safe, splashed)
        self.assertEqual(ally_safe.db.hp, 50)

    def test_high_altitude_lightning_boost(self):
        from world import environment as env

        self.mage.location = self.peak_room
        res = env.resolve_lightning_environment(self.mage, self.peak_room, 20, spell_key="lightning bolt")
        self.assertEqual(res["damage"], 26)  # 20 * 1.30
        self.assertTrue(res["high_altitude"])
        self.assertFalse(res["backfired"])
        self.assertTrue(any("mountain air" in m for m in res["messages"]))

    # ------------------------------------------------------------ 2. Druid 3-Cloud Toolkit
    def test_druid_thunderhead_boosts_lightning_and_arcs(self):
        from commands.druid_clouds import CmdCloud
        from world import druid_clouds, spells

        out = _run_cmd(CmdCloud, self.druid, "thunderhead")
        _finish_test_chant(self.druid)
        self.assertIn("thunderhead", out.lower())
        cloud = druid_clouds.get_active_cloud(self.dry_room)
        self.assertIsNotNone(cloud)
        self.assertEqual(cloud["type"], "thunderhead")
        self.assertIn("Thunderhead", self.dry_room.return_appearance(self.druid))

        # Allied Lightning Mage in same room gets +40% boost and extra arc splash onto 2nd target.
        self.mage.location = self.dry_room
        self.mage.db.mastery = {"lightning bolt": 100}
        mob1 = self._make_mob("target one", self.dry_room, hp=200)
        mob2 = self._make_mob("target two", self.dry_room, hp=200)
        msgs = []
        orig = self.mage.msg
        self.mage.msg = lambda text=None, **kw: msgs.append(str(text))
        try:
            spells.cast(self.mage, "lightning bolt target one")
            _finish_test_chant(self.mage)
        finally:
            self.mage.msg = orig
        joined = "\n".join(msgs)
        self.assertIn("thunderhead", joined.lower())
        self.assertLess(mob1.db.hp, 200)
        self.assertLess(mob2.db.hp, 200)

    def test_druid_squall_soaks_room_dampens_fire_and_douses_bloodburn(self):
        from world import druid_clouds, environment as env

        self.mage.location = self.dry_room
        self.mage.db.bloodburn_active = True
        ok, msg = druid_clouds.summon_cloud(self.druid, "squall")
        self.assertTrue(ok)
        self.assertTrue(env.is_wet_room(self.dry_room))
        self.assertFalse(self.mage.db.bloodburn_active)

        fres = druid_clouds.handle_fire_in_cloud(self.mage, self.dry_room, 20)
        self.assertAlmostEqual(fres["mult"], 0.75)
        self.assertFalse(fres["detonated"])

    def test_druid_acid_mist_strips_armor_and_detonates_on_fire(self):
        from world import druid_clouds, spells

        ok, _ = druid_clouds.summon_cloud(self.druid, "acid mist")
        self.assertTrue(ok)
        self.assertAlmostEqual(druid_clouds.acid_mist_physical_mult(self.dry_room), 1.20)

        # Casting Fire Wave inside Acid Mist detonates the mist and consumes it!
        self.mage.location = self.dry_room
        mob = self._make_mob("armored orc", self.dry_room, hp=250)
        msgs = []
        orig = self.mage.msg
        self.mage.msg = lambda text=None, **kw: msgs.append(str(text))
        try:
            spells.cast(self.mage, "fire wave")
            _finish_test_chant(self.mage)
        finally:
            self.mage.msg = orig
        joined = "\n".join(msgs)
        self.assertIn("Acid Mist Detonation", joined)
        self.assertIsNone(druid_clouds.get_active_cloud(self.dry_room))
        self.assertLess(mob.db.hp, 230)

    # ------------------------------------------------------------ 3. Progressive Mastery Help
    def test_progressive_mastery_help_four_tiers(self):
        from commands.smart_help import CmdSmartHelp
        from world.mastery_help import render_mastery_help

        # Tier 1 (10%): 1-line summary only, no Tactical/Synergies/Master Secrets.
        self.mage.db.mastery = {"lightning bolt": 10}
        t1 = _run_cmd(CmdSmartHelp, self.mage, "lightning bolt")
        self.assertIn("jagged bolt", t1)
        self.assertNotIn("[Tactical Mechanics]", t1)
        self.assertNotIn("[Synergies & Counters]", t1)
        self.assertNotIn("[Master Secrets]", t1)
        self.assertIn("Next insight at 25%", t1)

        # Tier 2 (40%): unlocks Tactical Mechanics.
        self.mage.db.mastery = {"lightning bolt": 40}
        t2 = render_mastery_help(self.mage, "lightning bolt")
        self.assertIn("[Tactical Mechanics]", t2)
        self.assertNotIn("[Synergies & Counters]", t2)
        self.assertIn("Next insight at 60%", t2)

        # Tier 3 (75%): unlocks Synergies & Counters.
        self.mage.db.mastery = {"lightning bolt": 75}
        t3 = render_mastery_help(self.mage, "lightning bolt")
        self.assertIn("[Tactical Mechanics]", t3)
        self.assertIn("[Synergies & Counters]", t3)
        self.assertNotIn("[Master Secrets]", t3)
        self.assertIn("Next insight at 90%", t3)

        # Tier 4 (100%): unlocks Master Secrets & MAXED footer.
        self.mage.db.mastery = {"lightning bolt": 100}
        t4 = render_mastery_help(self.mage, "lightning bolt")
        self.assertIn("[Master Secrets]", t4)
        self.assertIn("MAXED (100%)", t4)

        # Fallback for other spells & skills works cleanly too.
        for topic in ("thunderhead", "squall", "acid mist", "alchemy", "purify corpse", "ultraviolet sight", "infrared sight", "bloodburn", "minor heal"):
            out = render_mastery_help(self.mage, topic)
            self.assertIsNotNone(out, "Expected progressive help for %s" % topic)
            self.assertIn("Mastery:", out)

    # ------------------------------------------------------------ 4. Spectrum Vision (UV & IR)
    def test_ultraviolet_sight_mindflayer_and_hidden_clues(self):
        from commands.vision import CmdUltraviolet

        flayer = create_object(Character, key="TestFlayer", location=self.crypt_room)
        flayer.db.race = "Mindflayer"

        # Normal vision does NOT see UV clues.
        normal_look = self.crypt_room.return_appearance(flayer)
        self.assertNotIn("[Ultraviolet]", normal_look)

        # Train & activate UV.
        train_out = _run_cmd(CmdUltraviolet, flayer, "train")
        self.assertIn("ultraviolet", train_out.lower())
        on_out = _run_cmd(CmdUltraviolet, flayer, "on")
        self.assertIn("Ultraviolet Sight ON", on_out)

        uv_look = self.crypt_room.return_appearance(flayer)
        self.assertIn("[Ultraviolet]", uv_look)
        self.assertIn("third pillar", uv_look)
        self.assertIn("frost-wire", uv_look)
        self.assertIn("crimson circle", uv_look)

        # Normal human adventurer cannot toggle UV without training/mastery.
        human = create_object(Character, key="PlainHuman", location=self.crypt_room)
        human.db.race = "Human"
        human.db.char_class = "Adventurer"
        deny = _run_cmd(CmdUltraviolet, human, "on")
        self.assertIn("Mind Flayers", deny)

    def test_infrared_sight_warm_vs_undead_in_dark_crypt(self):
        from commands.vision import CmdInfrared

        drow = create_object(Character, key="TestDrow", location=self.crypt_room)
        drow.db.race = "Drow"
        warm_sneak = create_object(Character, key="HiddenBandit", location=self.crypt_room)
        warm_sneak.db.hiding = True
        skeleton = self._make_mob("ancient skeleton", self.crypt_room, hp=50, undead=True)

        on_out = _run_cmd(CmdInfrared, drow, "on")
        self.assertIn("Infrared Sight ON", on_out)

        ir_look = self.crypt_room.return_appearance(drow)
        self.assertIn("[Infrared]", ir_look)
        self.assertIn("Warm silhouette: HiddenBandit (hidden, in the dark)", ir_look)
        self.assertIn("ancient skeleton: No heat signature (undead/cold)", ir_look)

        # Ranger/Assassin guild combo (Nightblade) also unlocks IR even as a Human.
        assassin = create_object(Character, key="HumanAssassin", location=self.crypt_room)
        assassin.db.race = "Human"
        assassin.db.char_class = "Nightblade"
        ok_out = _run_cmd(CmdInfrared, assassin, "on")
        self.assertIn("Infrared Sight ON", ok_out)
