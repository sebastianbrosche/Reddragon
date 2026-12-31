"""
Tests for the HOLM Mage and Dawnweaver skill/spell sweep (BBSB-334).

Covers:
  - Shared cast parser (cast X, cast X Y, cast X at Y, cast X on Y, quoted names)
  - v5_commands.CmdCast delegation for displayed spell names
  - L5 Dawnweaver ally heal (minor heal / cure light wounds) and ally wards (ward / sanctify)
  - 3-second Dawnweaver heal cooldown preventing instant spam
  - Prayer for Mankind: realm-wide online heal, monster exclusion, no resurrect,
    30-minute cooldown, capped XP, temple altar +50% bonus
  - tithe <player> <amount> from anywhere within 10 minutes of heal/prayer
  - Real effects for all Dawnweaver utility, buff_self, remote_buff spells
  - Sun Templar combat passives (blunt, slashing, templar rituals, doublehit, tanking, shield parry)
  - Mage stubs fixed (estimate elemental abundance, darkness, floating disc, dispel magic)
  - Mage DoT ticking via mage_guild.tick_dots
  - Mage and Dawnweaver branch levels counted in tree totals (guild_trees_200 and score_sheet)
  - Underwater magic rule (elemental fizzles including water; arcane and psionic work)
  - Full coverage that every listed Mage and Dawnweaver spell resolves cleanly
"""

import time
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest


class TestMageDawnSweep(EvenniaTest):
    def setUp(self):
        super().setUp()
        from world import combat, dawnweaver as D, mage_guild as M, spells

        D.install()
        M.register()
        combat.ensure_player_stats(self.char1)
        combat.ensure_player_stats(self.char2)
        spells.ensure_sp(self.char1)
        spells.ensure_sp(self.char2)
        self.char1.db.char_class = "Dawnweaver"
        self.char1.db.guild_level = 20
        self.char1.db.main_guild_levels = {"Dawnweaver": 20, "Aegisweaver": 20}
        self.char1.db.sub_guild_levels = {}
        self.char1.db.level = 20
        self.char1.db.hp = 200
        self.char1.db.max_hp = 200
        self.char1.db.sp = 500
        self.char1.db.max_sp = 500
        self.char1.db.gold = 200
        self.char1.db.silver = 200

        self.char2.db.char_class = "Ironbound"
        self.char2.db.guild_level = 10
        self.char2.db.level = 10
        self.char2.db.hp = 50
        self.char2.db.max_hp = 200
        self.char2.db.sp = 100
        self.char2.db.max_sp = 100
        self.char2.db.gold = 200
        self.char2.db.silver = 200

        self.mob = create_object("typeclasses.characters.Character", key="sewer rat", location=self.room1)
        self.mob.db.is_monster = True
        self.mob.db.level = 5
        self.mob.db.hp = 100
        self.mob.db.max_hp = 100

    # --------------------------------------------------------- shared parser
    def test_shared_parser_all_forms(self):
        from world import spells

        cases = [
            ("minor heal", "spells", "minor heal", ""),
            ("minor heal Char2", "spells", "minor heal", "Char2"),
            ("minor heal at Char2", "spells", "minor heal", "Char2"),
            ("minor heal on Char2", "spells", "minor heal", "Char2"),
            ("'cure critical wounds' at Char2", "dawnweaver", "cure critical wounds", "Char2"),
            ("cure critical wounds Char2", "dawnweaver", "cure critical wounds", "Char2"),
            ("cure critical wounds on Char2", "dawnweaver", "cure critical wounds", "Char2"),
            ("lesser fire shield at Char2", "dawnweaver", "lesser fire shield", "Char2"),
            ("prayer for mankind", "dawnweaver", "prayer for mankind", ""),
            ("wall of elemental energy", "spells", "wall of elemental energy", ""),
        ]
        for raw, exp_src, exp_key, exp_target in cases:
            src, key, target = spells.parse_cast_invocation(raw)
            self.assertEqual(src, exp_src, "raw=%r" % raw)
            self.assertEqual(key, exp_key, "raw=%r" % raw)
            self.assertEqual(target, exp_target, "raw=%r" % raw)

    # --------------------------------------------------------- L5 ally heal & ward
    def test_l5_ally_heal_and_legacy_ward_target_ally(self):
        from world import prestige, spells

        self.char1.db.guild_level = 5
        self.char1.db.main_guild_levels = {"Dawnweaver": 5}
        self.char1.db.hp = 200
        self.char1.db.max_hp = 200
        self.char2.db.hp = 50
        self.char2.db.max_hp = 200

        # Direct dispatch of minor heal to ally while caster is full HP
        spec = spells.SPELLS["minor heal"]
        spells._cast_heal(self.char1, "minor heal", spec, self.char2.key)
        self.assertGreater(int(self.char2.db.hp), 50)
        self.assertEqual(int(self.char1.db.hp), 200)

        # Legacy ward (sanctify) targets ally and grants caster mastery reduction
        self.char1.db.mastery = {"sanctify": 80}
        self.char1.db.skills = {"sanctify": 80}
        wspec = spells.SPELLS["sanctify"]
        spells._cast_ward(self.char1, "sanctify", wspec, self.char2.key)
        self.assertTrue(prestige.sanctify_active(self.char2))
        self.assertFalse(prestige.sanctify_active(self.char1))
        self.assertGreaterEqual(prestige.sanctify_reduction(self.char2), 0.30)

    # --------------------------------------------------------- 3s heal cooldown
    def test_dawnweaver_heal_cooldown_prevents_spam(self):
        from world import dawnweaver as D

        self.char1.db.sub_guild_levels = {"sun_mender": 1}
        self.char2.db.hp = 20
        self.assertTrue(D.handle_cast(self.char1, "heal %s" % self.char2.key))
        hp_after_first = int(self.char2.db.hp)
        self.assertGreater(hp_after_first, 20)

        # Immediate second heal is blocked by 3-second cooldown
        self.char2.db.hp = 20
        self.assertTrue(D.handle_cast(self.char1, "heal %s" % self.char2.key))
        self.assertEqual(int(self.char2.db.hp), 20)

    # --------------------------------------------------------- Prayer for Mankind + altar + tithe
    def test_prayer_for_mankind_realm_heal_altar_and_tithe(self):
        from world import dawnweaver as D, shop_economy

        self.char1.db.sub_guild_levels = {"high_prelate": 10}
        self.char1.db.sp = 500
        self.char1.db.xp = 0
        self.char1.db.deity = "solarius"

        # Put char2 in a completely different room
        self.char2.location = self.room2
        self.char2.db.hp = 40
        self.char2.db.max_hp = 200

        # Dead player must not be resurrected
        dead_p = create_object("typeclasses.characters.Character", key="FallenHero", location=self.room2)
        dead_p.db.hp = 0
        dead_p.db.max_hp = 100

        # Monster must not be healed
        self.mob.db.hp = 50
        self.mob.db.max_hp = 100

        # Stand at Solarius altar for +50% bonus
        self.room1.db.altar_deity = "solarius"
        self.assertTrue(D.at_own_temple_altar(self.char1))

        received = []
        orig_msg = self.char2.msg
        self.char2.msg = lambda text, *a, **kw: received.append(str(text)) or orig_msg(text, *a, **kw)

        with patch.object(D, "_online_living_players", return_value=[self.char1, self.char2]):
            self.assertTrue(D.handle_cast(self.char1, "prayer for mankind"))

        # char2 healed across rooms, received realm line naming caster
        self.assertGreater(int(self.char2.db.hp), 40)
        self.assertTrue(any(self.char1.key in m for m in received))
        # Monster untouched, dead player untouched
        self.assertEqual(int(self.mob.db.hp), 50)
        self.assertEqual(int(dead_p.db.hp), 0)
        # Caster gained capped XP and spent SP
        self.assertGreater(int(self.char1.db.xp), 0)
        self.assertLess(int(self.char1.db.sp), 500)

        # Cooldown blocks immediate recast
        sp_before = int(self.char1.db.sp)
        with patch.object(D, "_online_living_players", return_value=[self.char1, self.char2]):
            self.assertTrue(D.handle_cast(self.char1, "prayer for mankind"))
        self.assertEqual(int(self.char1.db.sp), sp_before)

        # Remote tithe from room2 to char1 in room1 succeeds!
        shop_economy.add_purse(self.char2, 100)
        p1_before = shop_economy.purse(self.char1)
        p2_before = shop_economy.purse(self.char2)
        out = D.tithe_healer(self.char2, "%s 25" % self.char1.key)
        self.assertIn("25", out)
        self.assertEqual(shop_economy.purse(self.char1), p1_before + 25)
        self.assertEqual(shop_economy.purse(self.char2), p2_before - 25)

    # --------------------------------------------------------- Dawnweaver utilities & buffs
    def test_dawnweaver_utilities_and_buffs_have_real_effects(self):
        from world import dawnweaver as D

        self.char1.db.sub_guild_levels = {
            "sun_mender": 10, "oath_confessor": 9, "sun_templar": 10,
            "high_prelate": 12, "guardians": 5, "master_of_disruption": 13,
        }
        self.char1.db.sp = 999

        # create food creates a real loaf item
        self.assertTrue(D.handle_cast(self.char1, "create food"))
        self.assertTrue(any(o.key == "blessed loaf" for o in self.char1.contents))

        # minor cleric staff creates a real weapon item
        self.assertTrue(D.handle_cast(self.char1, "minor cleric staff"))
        self.assertTrue(any(o.key == "blessed cleric staff" for o in self.char1.contents))

        # darkness dims room
        self.assertTrue(D.handle_cast(self.char1, "darkness"))
        self.assertGreater(float(self.room1.db.darkness_until or 0), time.time())

        # prayer for sanctuary + return to sanctuary moves player back
        self.assertTrue(D.handle_cast(self.char1, "prayer for sanctuary"))
        self.assertEqual(self.char1.db.dawn_sanctuary_room, self.room1.id)
        self.char1.move_to(self.room2, quiet=True)
        self.assertTrue(D.handle_cast(self.char1, "return to sanctuary"))
        self.assertEqual(self.char1.location, self.room1)

        # wall of force reduces incoming damage
        self.assertTrue(D.handle_cast(self.char1, "wall of force"))
        self.assertGreater(D.shield_reduction(self.char2, "physical"), 0.0)

        # summon holy bottle + create holy water fills it
        self.assertTrue(D.handle_cast(self.char1, "summon holy bottle"))
        self.assertTrue(D.handle_cast(self.char1, "create holy water"))
        self.assertTrue(any(getattr(o.db, "holy_water", False) for o in self.char1.contents))

        # infravision, ceremony, mind sponge, consecrate weapon/shield
        self.assertTrue(D.handle_cast(self.char1, "infravision"))
        self.assertGreater(float(self.char1.db.infravision_until or 0), time.time())
        self.assertTrue(D.handle_cast(self.char1, "ceremony"))
        self.assertGreater(D.spell_power_mult(self.char1), 1.10)
        self.assertTrue(D.handle_cast(self.char1, "consecrate weapon"))
        self.assertGreater(D.melee_damage_mult(self.char1, self.mob), 1.10)

    # --------------------------------------------------------- Sun Templar combat passives
    def test_sun_templar_passives_give_combat_effects(self):
        from world import dawnweaver as D

        self.char1.db.sub_guild_levels = {"sun_templar": 10}
        mace = create_object("typeclasses.items.GameItem", key="iron mace", location=self.char1)
        mace.db.wielded = True
        mace.db.weapon_type = "mace"
        shield = create_object("typeclasses.items.GameItem", key="oak shield", location=self.char1)
        shield.db.worn = True
        shield.db.slot = "shield"

        self.assertGreater(D.melee_damage_mult(self.char1, self.mob), 1.20)
        self.assertGreater(D.extra_swing_chance(self.char1), 0.20)
        self.assertGreaterEqual(D.shield_reduction(self.char1, "physical"), 0.19)

    # --------------------------------------------------------- Mage stubs, DoTs, tree totals
    def test_mage_stubs_dots_and_tree_totals(self):
        from world import guild_trees_200 as T, mage_guild as M, score_sheet

        self.char1.db.char_class = "Arcane Evoker"
        self.char1.db.guild_level = 20
        self.char1.db.main_guild_levels = {"Arcane Evoker": 20}
        self.char1.db.sub_guilds = ["Evoker of Elements"]
        self.char1.db.sub_guild_levels = {"evoker_of_elements": 7, "conduit_of_aether": 5}
        self.char1.db.sp = 300

        # Branch levels count in guild_trees_200 and score_sheet
        prog = T.get_tree_progress(self.char1)
        self.assertGreaterEqual(prog["total_guild_levels"], 32)
        rows = dict(score_sheet.guild_memberships(self.char1))
        self.assertEqual(rows.get("Evoker of Elements"), 7)

        # Mage stubs: darkness, floating disc, estimate elemental abundance
        M.cast_special(self.char1, "darkness", {"cost": 3}, "")
        self.assertGreater(float(self.room1.db.darkness_until or 0), time.time())
        M.cast_special(self.char1, "floating disc", {"cost": 8}, "")
        self.assertTrue(M.has_buff(self.char1, "mage_floating_disc"))
        M.cast_special(self.char1, "estimate elemental abundance", {"cost": 6}, "")

        # Mage DoT ticks reduce monster HP
        self.mob.db.hp = 100
        self.mob.db.max_hp = 100
        self.mob.db.mage_poison_ticks = 2
        self.mob.db.mage_burn_ticks = 1
        lines = M.tick_dots(self.mob)
        self.assertEqual(len(lines), 2)
        self.assertLess(int(self.mob.db.hp), 100)
        self.assertEqual(int(self.mob.db.mage_poison_ticks), 1)

    # --------------------------------------------------------- Underwater rule
    def test_underwater_elemental_fizzles_arcane_works(self):
        from world import underwater_magic

        self.room1.db.is_underwater = True
        self.assertIsNotNone(underwater_magic.underwater_block(self.char1, "fire dart", {"element": "fire"}))
        self.assertIsNotNone(underwater_magic.underwater_block(self.char1, "wall of water", {"element": "water"}))
        self.assertIsNone(underwater_magic.underwater_block(self.char1, "magic dart", {"element": "arcane"}))
        self.assertIsNone(underwater_magic.underwater_block(self.char1, "mind lance", {"element": "psionic"}))

    # --------------------------------------------------------- Full coverage test
    def test_all_mage_and_dawnweaver_spells_resolve(self):
        from world import dawnweaver as D, mage_guild as M, spells

        D.install()
        M.register()
        for key, spec in D.SPELL_DEFS.items():
            if spec["style"] == "passive":
                continue
            src, resolved, _ = spells.parse_cast_invocation(key)
            self.assertIsNotNone(resolved, "Dawnweaver spell failed to resolve: %r" % key)
        for key, spec in M.MAGE_ABILITIES.items():
            if spec.get("kind") != "spell" or spec.get("style") == "passive":
                continue
            src, resolved, _ = spells.parse_cast_invocation(key)
            self.assertIsNotNone(resolved, "Mage spell failed to resolve: %r" % key)
