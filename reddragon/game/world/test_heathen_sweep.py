"""Tests for the HOLM Heathen skill and spell sweep (Unraveller, Coven, Necro sub-branches)."""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.witch_unraveler import witch_unraveler_commands
from world import guild_menu as GM
from world import guilds
from world import heathen_sweep as HS
from world import heathen_witch_unraveler as HWU
from world import necro_subbranches as NS
from world import prestige as P
from world import spells


def _mk_mob(room, key="playbot dummy", hp=500, level=10, alignment="good"):
    mob = create_object("typeclasses.monsters.Monster", key=key, location=room)
    mob.db.is_monster = True
    mob.db.hp = hp
    mob.db.max_hp = hp
    mob.db.level = level
    mob.db.alignment = alignment
    return mob


def _mk_corpse(room, key="corpse of a goblin", level=8):
    c = create_object("evennia.objects.objects.DefaultObject", key=key, location=room)
    c.db.is_corpse = True
    c.db.mob_level = level
    c.db.level = level
    return c


class HeathenSweepTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.key = "playbot_heathen"
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(str(text))
        self.char.db.level = 30
        self.char.db.max_hp = 300
        self.char.db.hp = 200
        self.char.db.max_sp = 400
        self.char.db.sp = 400

    def _set_guild(self, gname, gl=20):
        self.char.db.char_class = gname
        self.char.db.main_guilds = [gname]
        self.char.db.main_guild_levels = {gname: gl}
        self.char.db.guild_level = gl

    def _cast(self, key, target=""):
        spec = spells.SPELLS[key]
        return HWU.handle_spell(self.char, key, spec, target)

    def test_all_sweep_and_necro_abilities_registered_and_trainable(self):
        coven_plan = dict(GM.guild_abilities("Coven of Mind"))
        unrav_plan = dict(GM.guild_abilities("Inquisitor of Dusk"))
        oss_plan = dict(GM.guild_abilities("Ossuary"))

        for key, spec in HS.SWEEP_ABILITIES.items():
            self.assertIn(key, guilds.ALL_ABILITIES)
            self.assertIn(key, P.SKILLS)
            if spec["kind"] == "spell":
                self.assertIn(key, spells.SPELLS)
            self.assertTrue(key in coven_plan or key in unrav_plan, f"{key} missing from training plans")
            for field in ("desc", "chant", "flourish"):
                txt = str(spec.get(field, "") or "")
                self.assertNotIn("\u2014", txt)
                self.assertNotIn("\u2013", txt)

        for key, spec in NS.NECRO_SUB_ABILITIES.items():
            self.assertIn(key, guilds.ALL_ABILITIES)
            self.assertIn(key, P.SKILLS)
            if spec["kind"] == "spell":
                self.assertIn(key, spells.SPELLS)
            self.assertIn(key, oss_plan, f"{key} missing from Ossuary plan")
            for field in ("desc", "chant", "flourish"):
                txt = str(spec.get(field, "") or "")
                self.assertNotIn("\u2014", txt)
                self.assertNotIn("\u2013", txt)

        # Prose pools: 20+ lines, no dashes, no color codes
        for pool in (HS.TORTURE_LINES, HS.PATRON_LINES, HS.PSYCHIC_LINES, NS.NECRO_SUB_LINES):
            self.assertGreaterEqual(len(set(pool)), 20)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
                self.assertNotIn("|", line)

    def test_stub_fixes_real_effects(self):
        self._set_guild("Coven of Mind")
        mob = _mk_mob(self.room1)

        # darkness applies room shroud + blinds mob
        self.assertTrue(self._cast("darkness"))
        self.assertIsNotNone(HWU.get_mark(self.char, "darkness_shroud"))
        self.assertLess(HWU.outgoing_damage_mult(mob), 1.0)

        # psychic container creates real carried container
        self.assertTrue(self._cast("psychic container"))
        self.assertTrue(any(getattr(o.db, "psychic_container", False) for o in self.char.contents))

        # floating disc sets timed mark
        self.assertTrue(self._cast("floating disc"))
        self.assertIsNotNone(HWU.get_mark(self.char, "floating_disc"))

        # identify + distant sell on a carried item
        gem = create_object("evennia.objects.objects.DefaultObject", key="ruby shard", location=self.char)
        gem.db.value = 100
        self.char.db.gold = 0
        self.assertTrue(self._cast("identify", "ruby"))
        self.assertIn("ruby shard", self.msgs[-1])
        self.assertTrue(self._cast("distant sell", "ruby"))
        self.assertGreater(int(self.char.db.gold), 0)

        # transfer object moves item to another character in the room
        coin = create_object("evennia.objects.objects.DefaultObject", key="silver ring", location=self.char)
        self.char2.location = self.room1
        self.assertTrue(self._cast("transfer object", "silver ring %s" % self.char2.key))
        self.assertEqual(coin.location, self.char2)

        # blood brotherhood + armor of scorn set real damage reduction marks
        self._set_guild("Inquisitor of Dusk")
        self.assertTrue(self._cast("blood brotherhood"))
        self.assertTrue(self._cast("armor of scorn"))
        self.assertLess(HS.damage_taken_mult(self.char), 0.85)

    def test_unraveler_torture_patrons_and_rituals(self):
        self._set_guild("Inquisitor of Dusk")
        mob = _mk_mob(self.room1, hp=800, alignment="good")

        # Harmer + alignment bonus
        hp0 = mob.db.hp
        self.assertTrue(self._cast("harm good", "playbot"))
        self.assertLess(mob.db.hp, hp0)

        # Torturer active skills + magical rack
        self.assertTrue(self._cast("create magical rack"))
        ok, _ = HS.use_active_skill(self.char, "thumb screws", "playbot")
        self.assertTrue(ok)
        self.assertLess(HWU.outgoing_damage_mult(mob), 1.0)
        ok, _ = HS.use_active_skill(self.char, "rack", "playbot")
        self.assertTrue(ok)
        self.assertGreater(HWU.incoming_damage_mult(mob), 1.0)
        ok, msg = HS.use_active_skill(self.char, "interrogation", "playbot")
        self.assertTrue(ok)
        self.assertIn("Interrogation", msg)

        # Ritual circle + high priest rituals
        ok, _ = HS.use_active_skill(self.char, "draw ritual circle")
        self.assertTrue(ok)
        self.assertTrue(HS.in_ritual_circle(self.char))
        self.assertTrue(self._cast("ritual of protection"))
        self.assertTrue(self._cast("ritual of death"))
        self.assertTrue(self._cast("will of the gods", "playbot"))

        # Conjure food & staff
        self.assertTrue(self._cast("minor cleric staff"))
        self.assertTrue(self._cast("create food"))
        names = [o.key for o in self.char.contents]
        self.assertIn("dark ritual staff", names)
        self.assertIn("dark ration", names)

    def test_coven_talisman_dreams_and_scouting(self):
        self._set_guild("Coven of Mind")
        # Out of combat sleep trance works cleanly
        ok, _ = HS.use_active_skill(self.char, "sleep trance")
        self.assertTrue(ok)
        mob = _mk_mob(self.room1, hp=600)

        # Talisman create + charge + spend
        self.assertTrue(self._cast("create etheral talisman"))
        ok, _ = HS.use_active_skill(self.char, "charge talisman", "30")
        self.assertTrue(ok)
        self.assertEqual(HS.talisman_charge(self.char), 30)
        self.assertTrue(self._cast("spontaneous combustion", "playbot"))
        self.assertEqual(HS.talisman_charge(self.char), 20)
        self.assertTrue(self._cast("mind vortex"))
        self.assertEqual(HS.talisman_charge(self.char), 8)

        # Dreams + wards + sleep trance (out of combat)
        self.char.db.sp = 100
        self.assertTrue(self._cast("dream of wellsprings"))
        self.assertGreater(self.char.db.sp, 100)
        self.assertTrue(self._cast("deflect"))
        self.assertLess(HS.damage_taken_mult(self.char), 0.90)
        # While in combat, sleep trance refuses cleanly
        ok, _ = HS.use_active_skill(self.char, "sleep trance")
        self.assertFalse(ok)

    def test_necro_subbranches_and_core_bridges(self):
        self._set_guild("Ossuary")
        mob = _mk_mob(self.room1, hp=700)
        c1 = _mk_corpse(self.room1, "corpse of a wolf", level=6)
        c2 = _mk_corpse(self.room1, "corpse of a bear", level=10)

        # Combine corpses merges two corpses into a higher-level one
        self.assertTrue(self._cast("combine corpses"))
        self.assertGreater(int(c1.db.level), 6)

        # Consume brain restores SP + buff
        self.char.db.sp = 100
        self.assertTrue(self._cast("consume brain"))
        self.assertGreater(self.char.db.sp, 100)
        self.assertIsNotNone(HWU.get_mark(self.char, "consumed_brain"))

        # Bone Mage, Voodooist, Scourge attacks + wards
        hp0 = mob.db.hp
        self.assertTrue(self._cast("disjoint bones", "playbot"))
        self.assertTrue(self._cast("voodoo curse", "playbot"))
        self.assertTrue(self._cast("scourge frenzy"))
        self.assertLess(mob.db.hp, hp0)
        self.assertTrue(self._cast("circle of protection"))
        self.assertLess(NS.necro_damage_taken_mult(self.char), 0.90)

        # Active skills: bond preference & lich status
        ok, msg = NS.use_active_skill(self.char, "bond preference", "defense")
        self.assertTrue(ok)
        self.assertIn("defense", msg)
        ok, msg = NS.use_active_skill(self.char, "lich status")
        self.assertTrue(ok)
        self.assertIn("Lich status", msg)

    def test_active_commands_registered(self):
        cmd_keys = {c.key for c in witch_unraveler_commands()}
        for expected in ("thumb screws", "rack", "interrogation", "intimidation", "taunt",
                         "draw ritual circle", "sacrifice corpse", "join hands",
                         "charge talisman", "sleep trance", "bond preference"):
            self.assertIn(expected, cmd_keys)

    def test_every_listed_iom_heathen_skill_resolves(self):
        iom_names = ["anatomy","animate abomination","animate mummy","animate skeletal mage","animate skeletal warrior","animate vampire","animate wraith","animate zombie","appoint acolyte of lloth","appoint acolyte of mordulak","appoint acolyte of shirija","appoint acolyte of talakh","arc impulse","armor of scorn","arrow of darkness","assess person","astral projection","astral walk","attack","augment","avatar of lloth","avatar of mordulak","avatar of shirija","avatar of talakh","berserk","blood brotherhood","blood fire","blood healing","blood magic","blood restoration","blood spray","blood storm","bloodletting","blunt weapons mastery","bond preference","bone fusion","brewing lore","burning aura","casting","cause light wounds","ceremony","charge broom","charge talisman","circle of protection","clairvoyance","cloud of blood","combine corpses","coming of age","consume brain","consume flesh","consume muscle tissue","corpse speech","create etheral talisman","create food","create magical rack","create psychic container","cytokinesis","dark ritual","darkflame","darkness","dead speak","deflect","determine effectiveness","diagnose","diffuse magic","disjoint bones","distant sell","draw ritual circle","dream of anticipation","dream of delaeus","dream of faeries","dream of titans","dream of wellsprings","dreamweaving lore","energy drain","energy field","essence eye","etheral shield","ethereal bonding","evil eye","evil heart","exchange soul","feel web","fill cauldron","fist of talakh","floating disc","hand of balance","hands of the dead","harm body","harm good","hematology","high energy focus","honor of the gods","hypnotic gaze","identify","images of torture","imprison soul","inflict harm","interrogation","intimidation","join hands","kaha o tinana","know alignment","lethargy of shirija","levitate","lich status","lich transformation","life drain","life leech","light","lore of the elders","lore of the watchers","magic blast","magic dart","magical brand","magical economy","mana drain","massive scab","mastery of mummification","mastery of the mind","mastery of the realm","meditate","memory lapse","mental eye","mental tide","mind blast","mind fusion","mind lash","mind orbit","mind power","mind shout","mind sponge","mind surge","mind vortex","minion control","minion information","minor cleric staff","mould body","nerves of fire","nightmare of hemophilia","nightmare of lucifer","nightmare of medusa","nightmare of oedipus","nightmare of vertigo","offer blood","osteology","parenga","peel flesh","philosophy","pierce thought","plague of stones","power leak","prayer to grithmal","prayer to kali","prayer to loke","prayer to mordulak","prayer to morgoth","protection from good","psychic fury","psychic gaze","psychic manipulation","psychic transfer","pupuhi","quick chant","rack","recall minion","recall to covenant","recurring nightmare","regeneration pile","remove curse","repair undead","return to limbo","ritual circle lore","ritual of binding","ritual of death","ritual of draining","ritual of incarnation","ritual of protection","ritual of torture","roro","rotting limbs","sacrifice corpse","sacrifice to lloth","sacrifice to mordulak","sacrifice to shirija","sacrifice to talakh","scar","shock","silken parachute","sleep trance","soul drain","soul steal","speak with magi","speak with priest","speak with rogue","speak with warrior","spectral push","spider bite","spin web","spontaneous combustion","stench of death","stir corrosive mixture","stir explosive mixture","stir magical mixture","stir mixture of tremors","stir poisonous mixture","strengthen immunity","summon carrion crawlers","summon cauldron","summon leech","summon lizard","summon ritual dagger","summon spiders","summon undead","summon vessel","summon vultures","synergy","talisman ceremonies","talk to varya","taunt","tauoranga","thumb screws","torokaha","transfer object","true belief in lloth","true belief in mordulak","true belief in shirija","true belief in talakh","tumatarau","unholy essence","unholy prayer","unholy sacrifice","unholy shield","vampiric touch","voodoo curse","voodooism","weapon skill blunt","weaponmaster","will of the gods","willing convert","worship of lloth","worship of mordulak","worship of shirija","worship of talakh","wrath of the covenant"]
        special_map = {
            "light": "arcane light",
            "create psychic container": "psychic container",
        }
        missing = []
        for raw in iom_names:
            cand = special_map.get(raw, raw)
            resolved = guilds.ABILITY_ALIASES.get(cand, cand)
            if resolved not in guilds.ALL_ABILITIES:
                missing.append(raw)
        self.assertEqual(missing, [], f"Unresolved IoM Heathen abilities: {missing}")
