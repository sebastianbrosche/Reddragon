"""
Tests for the steel_wayfarer Islands of Myth skill & spell sweep (31 Dec 2026).

Covers every newly implemented effect type plus full coverage verification
that all 234 listed IoM entries (25 guilds) and 6 Blacksmith skills resolve.

No em dashes or en dashes.
"""

import random
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import (
    blacksmith_guild as BS,
    guilds as G,
    prestige as P,
    traveler_guild as TG,
    way_of_steel as WS,
    wayfarer as W,
)
from commands.prestige import _match_skill_and_target


class SteelWayfarerSweepTest(EvenniaTest):
    def _make_mob(self, name="a cave troll", hp=200):
        m = create_object("typeclasses.objects.Object", key=name, location=self.room1)
        m.db.is_monster = True
        m.db.hp = hp
        m.db.max_hp = hp
        m.db.level = 10
        return m

    def _setup_steel(self):
        c = self.char1
        c.db.char_class = "Ironbound"
        c.db.level = 50
        c.db.guild_level = 20
        c.db.main_guild_levels = {"Ironbound": 20}
        c.db.max_hp = 300
        c.db.hp = 180
        c.db.max_ep = 200
        c.db.ep = 200
        c.db.steel_paths = {
            "oathknight": 10,
            "bulwark": 10,
            "bloodreaver": 10,
            "paladin": 10,
            "steel_dancer": 10,
            "spearbreaker": 10,
            "wildlander": 10,
            "lashwarden": 10,
            "aegis_master": 10,
            "crown_sovereign": 8,
        }
        return c

    def _setup_wayfarer(self, path="bard", lvl=100):
        c = self.char1
        c.db.char_class = "Wayfarer"
        c.db.main_guilds = ["Wayfarer"]
        c.db.main_guild_levels = {"Wayfarer": lvl}
        c.db.guild_level = lvl
        c.db.level = max(lvl, 1)
        c.db.wayfarer_path = path
        c.db.max_hp = 300
        c.db.hp = 200
        c.db.max_sp = 5000
        c.db.sp = 5000
        c.db.max_ep = 300
        c.db.ep = 300
        return c

    def test_full_coverage_all_listed_skills_resolve(self):
        """Every listed IoM skill/spell in steel_wayfarer resolves via guilds/prestige."""
        all_listed = [
            # Warrior + Historical Fighter
            "attack", "tanking", "weapon skill blunt", "flesh of stone",
            "honor of the gods", "weapon skill piercing", "punch",
            "weapon skill slashing", "essence eye", "weapon skill whipping",
            "forearm bash", "doublehit", "kick", "dodge", "stun", "unarmed combat",
            # Berserker, Defender, Knight
            "resist pain", "biofeedback", "strike", "body control",
            "fevered strength", "ignore pain", "enhance striking",
            "berserker rage", "berserker stance", "weapon skill shield",
            "unbalancing blow", "shield parry", "motion control", "riposte",
            "willpower", "shield deflection", "defensive stance",
            "multiweapons", "whirlwind attack", "counter dodge", "weaponmaster",
            # Barbarian, Blade Dancer, Flogger, Shield Master, Thruster, Champion
            "deathblow", "endowment of the gods", "devastating attack",
            "advanced whirlwind attack", "stunning blow", "bloodlust",
            "whirlwind strike", "blunt weapons mastery", "cry of the berserker",
            "bladed fury", "blade dance", "master of the dance", "singing blade",
            "arc of elegance", "slashing weapons mastery", "lacerate",
            "immobilize", "whipping weapons mastery", "lash of dominion",
            "lightning whip", "entangle", "fighting instinct", "weapon parry",
            "advanced parry", "enhanced deflection", "double bash",
            "shield fighting", "defenders warcry", "impale", "sharpen weapon",
            "piercing weapons mastery", "spearwind thrust", "spot weak point",
            "wrist flick", "crippling blow", "strike weakness", "weapon maneuvers",
            "stun resistance", "charge", "champion lore", "champion trance",
            # Acrobat, Bard, Juggler, Street Brawler, Bannerman, Bartender, Minstrel, Gleeman, Troubadour
            "light", "darkness", "sleight of hand", "leaping attack",
            "acrobat stance", "stealth", "limber up", "trick punch", "tumbling",
            "storytelling", "disillusionment", "eye of the beholder",
            "song of the streets", "demoralize", "legend of arabidopsis",
            "grithmals chant", "hymn to mitra", "song of sinbad",
            "mithrens warsong", "epic of endowment", "song of spirit",
            "hymn of honor", "recent performances", "history",
            "throw knife", "armor piercing", "target preference", "throwing art",
            "lower body anatomy", "upper body anatomy", "head throw", "heart throw",
            "dirty kick", "mighty blow", "tackle", "street brawling",
            "hymn of rawknrhol", "hymn of enlightenment", "ode to ona",
            "legend of secs", "battle singing", "glory of kreativ",
            "epic of aurvex", "legend of sear", "appraisal",
            "drink of inspiration", "hearty feast", "putrid drink",
            "drink of motivation", "foul drink", "bartering", "bartending",
            "trip", "please audience", "allegory of athol", "tale of achman",
            "psalm of protection", "deadly accuracy", "peripatetic entertainment",
            "funeral march", "speed throwing", "lasting memory",
            "knowledge of pressure points", "soothing melodies",
            "voice of strength", "song of destruction", "fast as the wind",
            "song of resilience", "chant of smaug", "chant of the wyrm",
            "voice control", "rondel", "power singing", "bannerman hymn",
            "minstrel rhythms",
            # Traveler, Navigator, Master Navigators, Enchanter, Master Enchanter, Blacksmith
            "tinning", "scavenge wood", "torch making", "fire building",
            "skinning", "hunting", "fishing", "camping", "herb gathering",
            "herb preservation", "awareness",
            "heavy weight", "mastery of navigation", "create navigation stone",
            "guild portal", "word of recall", "whisper's recall", "relocate", "summon",
            "party heavy weight", "mordnoch's recall", "call beacon",
            "mordnoch's spatial connection", "create shimmering portal",
            "portal preferences", "create portal of summoning", "party summon",
            "identify", "shrink weapon", "enlarge weapon", "mystifying levitation",
            "flame coating", "weapon enchanting", "freezing touch",
            "remove enchantment", "armor enchanting", "strengthen armor",
            "empower weapon", "enchant armor", "protect armor",
            "create enchantment stone", "disenchant armor", "disenchant weapon",
            "mastery of enchanting",
            "metallurgy", "field repair", "sharpen blade", "reinforce armor",
            "temper steel", "masterwork smithing",
        ]
        missing = [s for s in all_listed if P.normalize(s) is None]
        self.assertEqual(missing, [], f"Unresolved skills: {missing}")

    def test_multiword_skill_and_target_matching(self):
        key, rest = _match_skill_and_target("whirlwind strike goblin")
        self.assertEqual(key, "whirlwind strike")
        self.assertEqual(rest, "goblin")
        key2, rest2 = _match_skill_and_target("chant of smaug")
        self.assertEqual(key2, "chant of the wyrm")
        self.assertEqual(rest2, "")

    def test_way_of_steel_active_strikes_aoe_and_buffs(self):
        c = self._setup_steel()
        m1 = self._make_mob("a troll", hp=300)
        m2 = self._make_mob("a wolf", hp=300)
        rng = random.Random(7)

        # Single-target strike + bleed
        ok, msg = WS.try_use_skill(c, "impale", "troll", rng=rng)
        self.assertTrue(ok)
        self.assertLess(int(m1.db.hp), 300)
        self.assertGreater(int(m1.ndb.steel_bleed_rounds or 0), 0)

        # AoE hits both foes
        hp1, hp2 = int(m1.db.hp), int(m2.db.hp)
        ok, msg = WS.try_use_skill(c, "whirlwind strike", "", rng=rng)
        self.assertTrue(ok)
        self.assertLess(int(m1.db.hp), hp1)
        self.assertLess(int(m2.db.hp), hp2)

        # Buffs + biofeedback round_tick + essence eye + passive hooks
        ok, msg = WS.try_use_skill(c, "ignore pain", "", rng=rng)
        self.assertTrue(ok)
        self.assertIn("25%", msg)
        self.assertLess(WS.active_defense_mult(c), 0.80)

        ok, msg = WS.try_use_skill(c, "biofeedback", "", rng=rng)
        self.assertTrue(ok)
        before_hp = int(c.db.hp)
        lines = WS.round_tick(c)
        self.assertTrue(any("Biofeedback" in l for l in lines))
        self.assertGreaterEqual(int(c.db.hp), before_hp)

        ok, msg = WS.try_use_skill(c, "essence eye", "", rng=rng)
        self.assertTrue(ok)
        self.assertIn("Essence Eye", msg)
        self.assertLess(WS.ep_cost_mult(c), 1.0)
        self.assertGreater(WS.stun_resist_chance(c), 0.3)

    def test_juggler_and_street_brawler_skills(self):
        c = self._setup_wayfarer("bard", 100)
        m = self._make_mob("a bandit", hp=400)
        rng = random.Random(3)

        ok, msg = W.try_use_skill(c, "target preference", "head", rng=rng)
        self.assertTrue(ok)
        self.assertEqual(c.db.juggler_target_zone, "head")

        ok, msg = W.try_use_skill(c, "heart throw", "bandit", rng=rng)
        self.assertTrue(ok)
        self.assertLess(int(m.db.hp), 400)
        self.assertGreater(int(m.ndb.steel_bleed_rounds or 0), 0)

        hp_after = int(m.db.hp)
        ok, msg = W.try_use_skill(c, "dirty kick", "bandit", rng=rng)
        self.assertTrue(ok)
        self.assertLess(int(m.db.hp), hp_after)

        hp_after2 = int(m.db.hp)
        ok, msg = W.try_use_skill(c, "tackle", "bandit", rng=rng)
        self.assertTrue(ok)
        self.assertLess(int(m.db.hp), hp_after2)

    def test_minstrel_gleeman_troubadour_skills(self):
        c = self._setup_wayfarer("bard", 100)
        m = self._make_mob("a goblin", hp=2000)
        rng = random.Random(11)

        ok, msg = W.try_use_skill(c, "chant of smaug", "", rng=rng)
        self.assertTrue(ok)
        self.assertLess(int(m.db.hp), 2000)

        ok, msg = W.try_use_skill(c, "please audience", "", rng=rng)
        self.assertTrue(ok)
        self.assertIn("Spirits lift", msg)

        ok, msg = W.try_use_skill(c, "peripatetic entertainment", "", rng=rng)
        self.assertTrue(ok)
        self.assertIn("road show", msg)

        ok, msg = W.try_use_skill(c, "demoralize", "goblin", rng=rng)
        self.assertTrue(ok)
        self.assertGreater(int(m.ndb.steel_weakened_rounds or 0), 0)

        ok, msg = W.try_use_skill(c, "funeral march", "", rng=rng)
        self.assertTrue(ok)
        self.assertTrue(bool(msg))

    def test_master_navigators_skills(self):
        c = self._setup_wayfarer("cosmologist", 100)
        ok, msg = W.try_use_skill(c, "party heavy weight", "")
        self.assertTrue(ok)
        self.assertIn("anchor", msg)

        ok, msg = W.try_use_skill(c, "mordnoch's spatial connection", "")
        self.assertTrue(ok)
        self.assertEqual(int(c.db.navigator_spatial_anchor), int(self.room1.id))

        ok, msg = W.try_use_skill(c, "portal preferences", "public")
        self.assertTrue(ok)
        self.assertEqual(c.db.portal_preference, "public")

        ok, msg = W.try_use_skill(c, "create shimmering portal", "")
        self.assertTrue(ok)
        self.assertIn("shimmering portal", msg)

        c.move_to(self.room2, quiet=True)
        ok, msg = W.try_use_skill(c, "mordnoch's recall", "")
        self.assertTrue(ok)
        self.assertEqual(c.location, self.room1)

    def test_traveler_new_skills(self):
        c = self.char1
        c.db.freestanding_guild = TG.GUILD
        c.db.freestanding_levels = {TG.GUILD: 10}
        self.room1.key = "Green Meadow"

        # Torch making
        fw = create_object("typeclasses.objects.Object", key="a bundle of firewood", location=c)
        fw.db.traveler_firewood = True
        ok, msg = TG.try_use_skill(c, "torch making", "")
        self.assertTrue(ok)
        self.assertIn("pitch torch", msg)

        # Tinning
        food = create_object("typeclasses.objects.Object", key="a fresh fish", location=c)
        food.db.traveler_food = True
        food.db.heal_hp = 10
        ok, msg = TG.try_use_skill(c, "tinning", "fish")
        self.assertTrue(ok)
        self.assertIn("tin of", msg)

        # Skinning
        corpse = create_object("typeclasses.objects.Object", key="corpse of a wolf", location=self.room1)
        corpse.db.is_corpse = True
        ok, msg = TG.try_use_skill(c, "skinning", "wolf")
        self.assertTrue(ok)
        self.assertIn("rough hide", msg)

        # Fishing (mock random for determinism)
        with mock.patch("world.traveler_guild.random.random", return_value=0.1):
            ok, msg = TG.try_use_skill(c, "fishing", "")
        self.assertTrue(ok)
        self.assertIn("fresh fish", msg)

        # Herb preservation
        herb = create_object("typeclasses.objects.Object", key="a silverleaf sprig", location=c)
        herb.db.traveler_herb = True
        herb.db.herb_stat = "hp"
        herb.db.herb_amount = 12
        ok, msg = TG.try_use_skill(c, "herb preservation", "")
        self.assertTrue(ok)
        self.assertIn("preserved herb salve", msg)

        # Awareness
        ok, msg = TG.try_use_skill(c, "awareness", "")
        self.assertTrue(ok)
        self.assertIn("Awareness sweep", msg)

    def test_blacksmith_utility_skills(self):
        c = self.char1
        c.db.freestanding_guild = BS.GUILD
        c.db.freestanding_levels = {BS.GUILD: 10}
        c.db.gold = 100
        sword = create_object("typeclasses.objects.Object", key="iron sword", location=c)
        sword.db.wear = 60
        sword.db.value = 30

        ok, msg = BS.try_use_skill(c, "metallurgy", "sword")
        self.assertTrue(ok)
        self.assertIn("wear 60", msg)

        ok, msg = BS.try_use_skill(c, "field repair", "sword")
        self.assertTrue(ok)
        self.assertEqual(int(sword.db.wear), 10)

        ok, msg = BS.try_use_skill(c, "sharpen blade", "sword")
        self.assertTrue(ok)
        self.assertGreater(float(sword.db.smith_sharpen_until or 0), 0)

        ok, msg = BS.try_use_skill(c, "reinforce armor", "sword")
        self.assertTrue(ok)
        self.assertGreater(float(sword.db.smith_reinforce_until or 0), 0)

        ok, msg = BS.try_use_skill(c, "temper steel", "sword")
        self.assertTrue(ok)
        self.assertEqual(int(sword.db.smith_temper), 1)

        ok, msg = BS.try_use_skill(c, "masterwork smithing", "shield")
        self.assertTrue(ok)
        self.assertIn("masterwork iron shield", msg)
        self.assertEqual(int(c.db.gold), 50)
