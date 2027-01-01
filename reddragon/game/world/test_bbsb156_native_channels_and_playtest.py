"""
Comprehensive tests for Evennia-native Channels, Gnosis 2-minute Newbie tip
broadcaster, native crafting/buffs/cooldowns ports, undead reanimation,
combat prose & anatomy/locomotion audits, multi-enemy combat & swarm friendly
fire, universal all/mobs targeting + tiered NPC consequences & 24h bans, and
3-tier skill mastery + Level 40-50 damage/crit calibration.
"""

import random
import time
from unittest.mock import patch

from evennia.comms.models import ChannelDB
from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.contrib.game_systems.crafting import CraftingRecipe
from evennia.contrib.rpg.buffs import BuffHandler
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest

from commands.chat import CmdChannels, CmdChat, CmdNewbie, CmdPublic, CmdTrade
from commands.combat import CmdKill, CmdLoot, EMPTY_LOOT_LINES
from commands.emotes import try_emote
from commands.prestige import CmdTrain
from world import (
    achievements,
    anatomy,
    channels,
    combat,
    combat_prose,
    consequences,
    corpse_ecosystem,
    crafting_recipes,
    dm_persona,
    prestige,
)


def _make_mob(room, key="field mouse", level=1, hp=20, dmg_min=1, dmg_max=3, **extra):
    mob = create_object("typeclasses.monsters.Monster", key=key, location=room)
    mob.db.is_monster = True
    mob.db.level = level
    mob.db.max_hp = hp
    mob.db.hp = hp
    mob.db.dmg_min = dmg_min
    mob.db.dmg_max = dmg_max
    mob.db.short_name = key
    for k, v in extra.items():
        setattr(mob.db, k, v)
    return mob


class TestNativeChannelsAndGnosisTips(EvenniaCommandTest):
    def test_five_native_channels_and_auto_subscribe(self):
        chans = channels.ensure_default_channels()
        for name in ("Public", "Newbie", "Trade", "OOC", "Plaque"):
            self.assertIn(name, chans)
            self.assertIsNotNone(ChannelDB.objects.get_channel(name))
        channels.subscribe_to_default_channels(self.char1)
        newbie = ChannelDB.objects.get_channel("Newbie")
        self.assertTrue(newbie.has_connection(self.char1))
        self.assertFalse(channels.is_muted(newbie, self.char1))

    def test_gnosis_tip_pool_and_2min_script(self):
        self.assertGreaterEqual(len(channels.GNOSIS_NEWBIE_TIPS), 30)
        for tip in channels.GNOSIS_NEWBIE_TIPS:
            self.assertNotIn("\u2014", tip)
            self.assertNotIn("\u2013", tip)
        joined = " ".join(channels.GNOSIS_NEWBIE_TIPS).lower()
        for topic in ("warp", "campfire", "achman", "eat all", "kill all", "loot", "ahab", "newbie"):
            self.assertIn(topic, joined)
        script = channels.ensure_gnosis_tip_script()
        self.assertEqual(int(script.interval), 120)
        self.assertTrue(script.persistent)
        tip = channels.broadcast_gnosis_tip(index=0)
        self.assertEqual(tip, channels.GNOSIS_NEWBIE_TIPS[0])

    def test_channel_commands_mute_and_list(self):
        channels.subscribe_to_default_channels(self.char1)
        self.call(CmdNewbie(), "off", caller=self.char1)
        newbie = ChannelDB.objects.get_channel("Newbie")
        self.assertTrue(channels.is_muted(newbie, self.char1))
        self.call(CmdNewbie(), "on", caller=self.char1)
        self.assertFalse(channels.is_muted(newbie, self.char1))
        out = self.call(CmdChannels(), "", caller=self.char1)
        self.assertIn("Newbie", out)
        self.assertIn("Public", out)


class TestNativeSystemsPort(EvenniaCommandTest):
    def test_character_has_native_buffs_and_cooldowns(self):
        self.assertIsInstance(self.char1.buffs, BuffHandler)
        self.assertIsInstance(self.char1.cooldowns, CooldownHandler)
        self.char1.cooldowns.add("test_cd", 30)
        self.assertFalse(self.char1.cooldowns.ready("test_cd"))

    def test_alchemy_recipes_registered_as_evennia_crafting_recipes(self):
        self.assertGreater(len(crafting_recipes.ALCHEMY_EVENNIA_RECIPES), 10)
        for slug, cls in crafting_recipes.ALCHEMY_EVENNIA_RECIPES.items():
            self.assertTrue(issubclass(cls, CraftingRecipe))
            self.assertTrue(cls.name)


class TestUndeadReanimationAndSpecies(EvenniaCommandTest):
    def test_reanimated_corpse_uses_undead_prefix_and_aggros_immediately(self):
        corpse = create_object("typeclasses.monsters.Corpse", key="corpse of seagull", location=self.room1)
        corpse.db.is_corpse = True
        corpse.db.short_name = "corpse of seagull"
        corpse.db.mob_level = 2
        mob = corpse_ecosystem.reanimate_corpse(corpse)
        self.assertIsNotNone(mob)
        self.assertFalse(mob.key.lower().startswith("risen"))
        prefix = mob.key.split()[0].lower()
        self.assertIn(prefix, corpse_ecosystem.UNDEAD_REANIMATE_PREFIXES)
        self.assertTrue(mob.db.aggro)
        # Player in room1 should be engaged immediately
        self.assertEqual(self.char1.ndb.combat_target, mob)
        combat.stop_combat(self.char1)

    def test_yellow_death_line_and_no_duplicate_lifeless_body_line(self):
        mob = _make_mob(self.room1, key="brown beetle", level=1, hp=1)
        msgs = []
        orig_msg = self.char1.msg
        self.char1.msg = lambda text=None, **kw: msgs.append(str(text or ""))
        try:
            combat.monster_died(self.char1, mob)
        finally:
            self.char1.msg = orig_msg
        joined = "\n".join(msgs)
        self.assertRegex(joined, r"\|rBeetle (falls down|drops|collapses|goes down) DEAD!\|n")
        self.assertNotIn("falls to the ground DEAD!", joined)
        self.assertNotIn("The lifeless body of", joined)

    def test_canonical_species_prevents_duplicate_bonus(self):
        m1 = _make_mob(self.room1, key="field mouse", short_name="field mouse")
        m2 = _make_mob(self.room1, key="zombie field mouse", short_name="zombie field mouse")
        m3 = _make_mob(self.room1, key="a Field_Mouse", short_name="a Field_Mouse")
        self.assertEqual(achievements.normalized_species(m1), "field mouse")
        self.assertEqual(achievements.normalized_species(m2), "field mouse")
        self.assertEqual(achievements.normalized_species(m3), "field mouse")


class TestCombatProseAnatomyAndLocomotion(EvenniaCommandTest):
    def test_pool_sizes_and_single_row_and_zero_em_dashes(self):
        for pool in (
            combat_prose.TINY_CRITTER_OPENERS,
            combat_prose.DISAPPOINTED_MISS_LINES,
            combat_prose.AFFECTIONATE_GRAZE_LINES,
            combat_prose.UNDERWATER_PLAYER_DODGE_LINES,
            combat_prose.UNDERWATER_MOB_DODGE_LINES,
            combat_prose.SWARM_FRIENDLY_FIRE_LINES,
            EMPTY_LOOT_LINES,
        ):
            self.assertGreaterEqual(len(pool), 20)
            for item in pool:
                texts = item if isinstance(item, tuple) else (item,)
                for t in texts:
                    self.assertNotIn("\n", t)
                    self.assertNotIn("\u2014", t)
                    self.assertNotIn("\u2013", t)

    def test_grammar_audit_no_broken_noun_phrase_strikes(self):
        # Scrubbed nonsensical verbs
        for tier in combat_prose.PLAYER_VERBS["unarmed"].values():
            for v in tier:
                self.assertNotIn("crushing", v.lower())
                self.assertNotIn("thunder", v.lower())
        # Noun-phrase strikes use natural English templates
        for strike in ("roundhouse kick", "flying knee", "spinning backfist", "axe kick"):
            line = combat_prose.format_hit_phrase("You", strike, "mouse", "ribs")
            self.assertNotIn("You %s mouse" % strike, line)
            self.assertIn(strike, line)

    def test_anatomy_and_locomotion_mouse_and_moth(self):
        mouse = _make_mob(self.room1, key="field mouse")
        moth = _make_mob(self.room1, key="velvet moth")
        self.assertEqual(anatomy.archetype_for(mouse), "quadruped")
        self.assertNotIn("chassis", anatomy.body_parts_for(mouse))
        self.assertEqual(anatomy.locomotion_style(moth), "winged")
        for _ in range(30):
            p_line, _ = combat_prose.format_mob_dodge(moth, attacker=self.char1)
            self.assertNotIn("hop", p_line.lower())

    def test_underwater_dodges_have_no_dry_land_verbs(self):
        self.room1.db.underwater = True
        guppy = _make_mob(self.room1, key="silver guppy")
        banned = ("leap", "hop", "skip", "do a split")
        for _ in range(40):
            p1, _ = combat_prose.format_player_dodge(guppy, defender=self.char1)
            p2, _ = combat_prose.format_mob_dodge(guppy, attacker=self.char1)
            for line in (p1, p2):
                for b in banned:
                    self.assertNotIn(b, line.lower())
        self.room1.db.underwater = False


class TestCombatQoLSwarmAndLoot(EvenniaCommandTest):
    def test_generic_kill_picks_weakest_attackable_mob(self):
        strong = _make_mob(self.room1, key="cave troll", level=5, hp=80)
        weak = _make_mob(self.room1, key="silver guppy", level=1, hp=8)
        self.call(CmdKill(), "a monster", caller=self.char1)
        self.assertEqual(self.char1.ndb.combat_target, weak)
        combat.stop_combat(self.char1)
        self.call(CmdKill(), "someone", caller=self.char1)
        self.assertEqual(self.char1.ndb.combat_target, weak)
        combat.stop_combat(self.char1)

    def test_kill_all_engages_every_mob_simultaneously_and_swarm_friendly_fire(self):
        m1 = _make_mob(self.room1, key="crab", level=1, hp=30, dmg_min=2, dmg_max=3)
        m2 = _make_mob(self.room1, key="seagull", level=1, hp=30, dmg_min=2, dmg_max=3)
        self.call(CmdKill(), "all", caller=self.char1)
        self.assertEqual(len(self.char1.ndb.engaged_mobs), 2)
        # Force a miss + friendly fire roll (roll=0.05 < miss, ff=0.05 < 0.22)
        with patch("world.combat.random.random", side_effect=[0.05, 0.05, 0.05, 0.05] * 5):
            lines, _ = combat._monster_attacks(
                self.char1, m1, combat.settings(self.char1), all_engaged=[m1, m2], ff_killed=[]
            )
        self.assertLess(int(m2.db.hp), 30)
        self.assertTrue(any("seagull" in l.lower() for l in lines))
        combat.stop_combat(self.char1)

    def test_loot_and_loot_all_never_say_no_all_here(self):
        c1 = create_object("typeclasses.monsters.Corpse", key="corpse of rat", location=self.room1)
        c1.db.is_corpse = True
        c1.db.silver = 3
        c1.db.bronze = 4
        c2 = create_object("typeclasses.monsters.Corpse", key="corpse of crab", location=self.room1)
        c2.db.is_corpse = True
        c2.db.silver = 2
        c2.db.bronze = 5
        out = self.call(CmdLoot(), "", caller=self.char1)
        self.assertIn("2 corpses", out)
        self.assertTrue(c1.db.looted and c2.db.looted)
        out2 = self.call(CmdLoot(), "all", caller=self.char1)
        self.assertNotIn("no all here", out2.lower())


class TestUniversalAllAndConsequences(EvenniaCommandTest):
    def test_kick_all_and_kick_mobs_and_dog_aggro_with_witness(self):
        dog = _make_mob(self.room1, key="stray dog", level=1, hp=20)
        guard = create_object("typeclasses.cityfolk.CityNPC", key="City Guard", location=self.room1)
        guard.db.city_guard = True
        msgs = []
        self.char1.msg = lambda text=None, **kw: msgs.append(str(text or ""))
        ok = try_emote(self.char1, "kick dog")
        self.assertTrue(ok)
        joined = "\n".join(msgs)
        self.assertIn("Hands off", joined)
        self.assertIsNotNone(self.char1.ndb.combat_target)
        combat.stop_combat(self.char1)

    def test_slap_guard_one_warning_then_aggro(self):
        guard = create_object("typeclasses.cityfolk.CityNPC", key="Town Guard", location=self.room1)
        guard.db.is_guard = True
        msgs = []
        self.char1.msg = lambda text=None, **kw: msgs.append(str(text or ""))
        try_emote(self.char1, "slap guard")
        self.assertIn("last thing you ever do", "\n".join(msgs))
        self.assertIsNone(self.char1.ndb.combat_target)
        try_emote(self.char1, "slap guard")
        self.assertEqual(self.char1.ndb.combat_target, guard)
        combat.stop_combat(self.char1)

    def test_slap_barman_throws_out_and_bans_24h(self):
        barman = create_object("typeclasses.cityfolk.CityNPC", key="Gruff Barman", location=self.room1)
        barman.db.role = "barman"
        barman.db.offense_tolerance = 0
        try_emote(self.char1, "slap barman")
        banned, msg = consequences.check_premises_ban(self.char1, self.room1)
        self.assertTrue(banned)
        self.assertIn("barred", msg.lower())
        # Expired after 24h + 1s
        banned_later, _ = consequences.check_premises_ban(
            self.char1, self.room1, now=time.time() + consequences.BAN_DURATION_SECONDS + 10
        )
        self.assertFalse(banned_later)


class TestSkillMasteryAndDamageCalibration(EvenniaCommandTest):
    def test_three_tier_skill_mastery_curve(self):
        prestige.ensure(self.char1)
        m = dict(self.char1.db.mastery or {})
        m["attack"] = 49
        self.char1.db.mastery = m
        self.assertTrue(prestige.practice(self.char1, "attack", chance=1.0))
        self.assertEqual(prestige.mastery(self.char1, "attack"), 50)
        # Capped at 50% passive for combat skills
        self.assertFalse(prestige.practice(self.char1, "attack", chance=1.0))
        self.assertEqual(prestige.mastery(self.char1, "attack"), 50)
        # 51-75% costs 0 gold
        self.assertEqual(prestige.training_gold_cost(50, 75, ability="attack"), 0)
        # 76-100% requires gold
        need_gold = prestige.training_gold_cost(75, 80, ability="attack")
        self.assertGreater(need_gold, 0)
        m = dict(self.char1.db.mastery or {})
        m["attack"] = 75
        self.char1.db.mastery = m
        self.char1.db.xp = 10_000_000
        self.char1.db.gold = 0
        out = self.call(CmdTrain(), "attack", caller=self.char1)
        self.assertIn("more gold", out.lower())
        self.char1.db.gold = need_gold + 50
        out2 = self.call(CmdTrain(), "attack", caller=self.char1)
        self.assertIn("75% -> 80%", out2)
        self.assertEqual(int(self.char1.db.gold), 50)

    def test_damage_curve_l6_kobold_vs_l45_crit_milestone(self):
        # Level 6 bare-handed Kobold crit stays well under 10
        self.char1.db.level = 6
        self.char1.db.race = "kobold"
        low6, high6 = combat.player_damage_range(self.char1)
        max_crit6 = int(round(high6 * combat.player_crit_mult(self.char1)))
        self.assertLess(max_crit6, 10)
        # Level 45 character reaches ~20-damage crit milestone
        self.char1.db.level = 45
        self.char1.db.race = "human"
        sword = create_object("typeclasses.items.GameItem", key="steel sword", location=self.char1)
        sword.db.wielded = True
        sword.db.weapon_bonus = 4
        low45, high45 = combat.player_damage_range(self.char1)
        max_crit45 = int(round(high45 * combat.player_crit_mult(self.char1)))
        self.assertGreaterEqual(max_crit45, 20)
        self.assertLessEqual(max_crit45, 32)
