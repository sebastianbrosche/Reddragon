from unittest.mock import patch
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import overcap_play as OC
from world import guild_master_training as MT
from world import guild_menu as GM


class GuildMasterTrainingTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.key = "builder"
        self.c.db.race = "human"
        self.c.db.level = 150
        self.c.db.xp = 10 ** 12
        self.c.db.silver = 10 ** 9
        self.entrance = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.portal = create_object("typeclasses.rooms.Room", key="Portal Room")
        create_object("typeclasses.exits.Exit", key="southwest", location=self.entrance, destination=self.portal)
        self.maren = create_object("typeclasses.objects.Object", key="Maren Vale, Keeper of the Guild Hearth",
                                   location=self.entrance)
        self.old = create_object("typeclasses.objects.Object", key=OC.TRAINER_KEY, location=self.entrance)
        self.old.tags.add(OC.TRAINER_TAG, category="systems_id")
        self.c.location = self.entrance

    def join_state(self, guild="Ironbound", level=20):
        self.c.db.char_class = guild
        self.c.db.main_guilds = [guild]
        self.c.db.main_guild_levels = {guild: level}
        self.c.db.guild_level = level

    def hall(self, guild):
        return GM._find_hall(guild)

    def master(self, guild):
        return next(o for o in self.hall(guild).contents if MT.master_guild(o) == guild)

    def command(self, cls, args):
        out = []
        cmd = cls()
        cmd.caller = self.c
        cmd.args = args
        cmd.cmdstring = cls.key
        with patch.object(type(self.c), "msg", lambda _self, text=None, **kw: out.append(str(text))):
            cmd.func()
        return chr(10).join(out)

    def test_world_places_masters_and_removes_central_trainer(self):
        self.c.db.sub_guild_levels = {"evoker_of_acid": 5, "guardians": 2}
        OC.ensure_trainer()
        from evennia.objects.models import ObjectDB
        self.assertFalse(ObjectDB.objects.filter(db_key=OC.TRAINER_KEY).exists())
        self.assertTrue(ObjectDB.objects.filter(pk=self.maren.pk).exists())
        for _exit, guild in GM.PORTAL_EXITS:
            hall = self.hall(guild)
            self.assertIsNotNone(hall, guild)
            self.assertTrue(any(e.destination == hall for e in self.portal.exits), guild)
            self.assertTrue(any(e.destination == self.portal for e in hall.exits), guild)
            master = self.master(guild)
            self.assertIn(MT.TRAINING_LINE, master.db.desc)
            base, branches = MT.guild_teachings(guild)
            self.assertTrue(base or branches, guild)
        count = ObjectDB.objects.count()
        OC.ensure_trainer()
        self.assertEqual(ObjectDB.objects.count(), count)
        self.assertEqual(self.c.db.sub_guild_levels["evoker_of_acid"], 6)
        self.assertEqual(self.c.db.sub_guild_levels["guardians"], 2)

    def test_only_own_guild_master_trains_overcap(self):
        from commands.prestige import CmdTrain
        from world import quest_tp
        OC.ensure_trainer()
        self.join_state()
        self.c.db.steel_paths = {"crown_sovereign": 8}
        self.c.db.mastery = {"parry": OC.normal_ceiling(self.c, "parry")}
        self.assertTrue(MT.teaches(self.c, "Ironbound", "parry"))
        rec = quest_tp._load(self.c)
        rec["tp"] = 5000
        quest_tp._save(self.c, rec)

        for room in (self.entrance, self.hall("Dawnweaver")):
            self.c.location = room
            self.assertFalse(OC.buy_step(self.c, "parry")[0])
            self.assertFalse(MT.wish_check(self.c, False)[0])

        self.c.location = self.hall("Ironbound")
        master = self.master("Ironbound")
        self.assertTrue(MT.wish_check(self.c, False)[0])
        start = OC.raw_mastery(self.c, "parry")
        if start < 100:
            ok, msg = OC.buy_step(self.c, "parry")
            self.assertTrue(ok, msg)
            out = self.command(CmdTrain, "parry")
            self.assertEqual(OC.raw_mastery(self.c, "parry"), 100, out)
        ok, msg = OC.buy_step(self.c, "parry")
        self.assertTrue(ok, msg)
        self.assertEqual(OC.skill_cap(self.c, "parry"), 105)

        self.c.location = self.entrance
        self.command(CmdTrain, "parry")
        self.assertEqual(OC.raw_mastery(self.c, "parry"), 100)

        self.c.location = self.hall("Ironbound")
        out = self.command(CmdTrain, "parry")
        self.assertEqual(OC.raw_mastery(self.c, "parry"), 105, out)
        with patch.object(type(self.c), "msg") as msg:
            self.assertTrue(OC.try_talk(self.c, master, "training"))
            self.assertTrue(any("past 100%" in str(call) for call in msg.call_args_list))
        self.assertFalse(MT.location_check(self.c, "cure serious wounds")[0])

    def test_next_guild_requires_maxed_parent(self):
        from world import mage_guild, ashen_nightblade_skills, dawnweaver, way_of_steel
        from world.guild_lineup import BRANCH_ROOTS
        OC.ensure_trainer()
        for child, (parent, need, _lvl) in BRANCH_ROOTS.items():
            self.assertEqual(need, 20)
            self.join_state(parent, 19)
            self.c.location = self.hall(child)
            with patch("world.guild_lineup.race_bar", return_value=None):
                GM.join_guild(self.c, child, self.master(child))
                self.assertFalse(GM.member_of(self.c, child), child)
                GM.set_guild_level(self.c, parent, 20)
                msg = GM.join_guild(self.c, child, self.master(child))
                self.assertTrue(GM.member_of(self.c, child), (child, msg))
            self.assertEqual(GM.guild_level_of(self.c, parent), 20)
            self.assertEqual(GM.tree_roots(self.c), [parent])

        self.join_state("Ashen Fist", 19)
        self.c.db.sub_guild_levels = {}
        ashen_nightblade_skills.join_branch(self.c, "dragonfist_fighter")
        self.assertNotIn("dragonfist_fighter", self.c.db.sub_guild_levels)
        GM.set_guild_level(self.c, "Ashen Fist", 20)
        ashen_nightblade_skills.join_branch(self.c, "dragonfist_fighter")
        self.assertEqual(self.c.db.sub_guild_levels["dragonfist_fighter"], 1)

        self.join_state("Arcane Evoker", 20)
        levels = {"evoker_of_elements": 10, "evoker_of_ether": 10}
        self.c.db.sub_guild_levels = levels
        mage_guild.join_branch(self.c, "arch_evoker")
        self.assertNotIn("arch_evoker", self.c.db.sub_guild_levels)
        levels["evoker_of_acid"] = 6
        self.c.db.sub_guild_levels = levels
        mage_guild.join_branch(self.c, "arch_evoker")
        self.assertEqual(self.c.db.sub_guild_levels.get("arch_evoker"), 1)

        self.join_state("Dawnweaver", 19)
        self.assertFalse(dawnweaver.can_join_branch(self.c, "sun_mender")[0])
        GM.set_guild_level(self.c, "Dawnweaver", 20)
        self.assertTrue(dawnweaver.can_join_branch(self.c, "sun_mender")[0])

        self.join_state("Ironbound", 20)
        self.c.db.steel_paths = {"oathknight": 10, "bulwark": 9}
        self.assertIsNotNone(way_of_steel.join_check(self.c, "steel_dancer"))
        self.c.db.steel_paths = {"oathknight": 10, "bulwark": 10}
        self.assertIsNone(way_of_steel.join_check(self.c, "steel_dancer"))

        for mod in (mage_guild, ashen_nightblade_skills, dawnweaver):
            for key, spec in mod.BRANCHES.items():
                self.assertTrue(6 <= spec[3] <= 10, (mod.__name__, key, spec[3]))
        for key, spec in way_of_steel.BRANCHES.items():
            self.assertTrue(6 <= spec["max"] <= 10, key)
