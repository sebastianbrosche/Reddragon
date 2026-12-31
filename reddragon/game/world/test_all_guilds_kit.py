"""End-to-end tests for all 16 main guilds (L1 to L20), 4 freestanding guilds,
all 199 spells, all fighter/utility/trap skills, and Farmland/Swamp combat balance."""

from unittest import mock

from evennia.utils.create import create_object

from commands import prestige as cmd_prestige
from world import (
    combat,
    freestanding_guilds as FG,
    guild_kit_expansion as GKE,
    guild_menu as GM,
    guild_spike,
    guilds as G,
    prestige as P,
    spell_chant as SC,
    spells as S,
)
from world import test_multitarget_combat_wave as base


class TestAllGuildsKit(base._Base):
    def setUp(self):
        super().setUp()
        SC.ACTIVE.clear()
        SC.RESOLVING.clear()
        SC.IN_ROUND.clear()
        self.char.location.db.outdoors = True
        P.ensure(self.char)
        combat.ensure_player_stats(self.char)
        S.ensure_sp(self.char)
        patcher = mock.patch.object(combat, "_monster_attacks", return_value=([], 0))
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        for st in list(SC.ACTIVE.values()):
            SC._clear(st)
        super().tearDown()

    def _fresh_mob(self, name="training dummy", hp=5000, level=15):
        m = self.mob(name, hp=hp, level=level)
        m.db.fixed_custom_stats = True
        m.db.hp = hp
        m.db.max_hp = hp
        return m

    def test_all_16_main_guilds_cover_levels_1_to_20_and_clean_prose(self):
        self.assertEqual(len(G.PLAYABLE_GUILDS), 18)
        for guild in G.PLAYABLE_GUILDS:
            abs_list = GM.guild_abilities(guild)
            levels = {lvl for _, lvl in abs_list}
            missing = [l for l in range(1, 21) if l not in levels]
            self.assertEqual(missing, [], f"{guild} missing levels: {missing}")
            for ab, lvl in abs_list:
                self.assertIn(ab, P.SKILLS, f"{guild} {ab} missing from prestige.SKILLS")
                spec = G.ALL_ABILITIES[ab]
                if spec["kind"] == "spell":
                    self.assertIn(ab, S.SPELLS, f"{guild} spell {ab} missing from spells.SPELLS")
                for field in ("desc", "chant", "flourish"):
                    txt = str(spec.get(field, "") or "")
                    self.assertNotIn("\u2014", txt, f"em dash in {ab}.{field}")
                    self.assertNotIn("\u2013", txt, f"en dash in {ab}.{field}")

        for pool_name in (
            "STRIKE_FLAVOR_LINES",
            "WARD_FLAVOR_LINES",
            "BUFF_FLAVOR_LINES",
            "TRAP_FLAVOR_LINES",
            "UTILITY_FLAVOR_LINES",
        ):
            pool = getattr(GKE, pool_name)
            self.assertGreaterEqual(len(set(pool)), 20, pool_name)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
                self.assertNotIn("|", line, f"color code in flavor line: {line}")

    def test_freestanding_spells_registered_and_elven_racial_and_rock_rain_outdoors(self):
        # Travelers' light and all Navigator spells registered
        for sp in (
            "light", "call beacon", "navigation stone", "shimmering portal",
            "guild portal", "summon", "party summon", "teleport",
            "word of recall", "read tidal rift", "heavy weight", "party heavy weight",
        ):
            self.assertIn(sp, S.SPELLS, f"Freestanding spell {sp} not in spells.SPELLS")

        # Elven racial +5% instant-cast chance
        self.char.db.char_class = "Arcane Evoker"
        self.char.db.main_guilds = ["Arcane Evoker"]
        self.char.db.level = 15
        GM.set_guild_level(self.char, "Arcane Evoker", 15)
        GM.set_mastery(self.char, "quick chant", 100)
        self.char.db.race = "Human"
        self.assertAlmostEqual(SC.instant_chance(self.char), 0.0)
        for race in ("Elf", "Drow", "Halfelf"):
            self.char.db.race = race
            self.assertAlmostEqual(SC.instant_chance(self.char), 0.05, msg=race)
        GM.set_mastery(self.char, "quick chant", 115)
        self.assertAlmostEqual(SC.instant_chance(self.char), 0.20)

        # Rock rain outdoors only
        self.char.db.char_class = "Grovekeeper"
        self.char.db.main_guilds = ["Grovekeeper"]
        self.char.db.level = 15
        GM.set_guild_level(self.char, "Grovekeeper", 15)
        GM.mark_learned(self.char, "Grovekeeper", ["rock rain"])
        self.char.db.max_sp = 500
        self.char.db.sp = 500
        mob = self._fresh_mob("bog toad", hp=500, level=13)
        self.char.location.db.outdoors = False
        self.char.location.db.indoors = True
        self.char.msg = mock.Mock()
        S.cast(self.char, "rock rain")
        self.assertIsNone(SC.pending(self.char))
        msgs = " ".join(str(c.args[0]) for c in self.char.msg.call_args_list)
        self.assertIn("open sky", msgs)

        # Outdoors works
        self.char.location.db.indoors = False
        self.char.location.db.outdoors = True
        with mock.patch("world.spell_chant.random.random", return_value=0.99):
            S.cast(self.char, "rock rain")
        self.assertIsNotNone(SC.pending(self.char))
        st = SC.before_combat_round(self.char)
        SC.after_combat_round(self.char, st)
        st = SC.before_combat_round(self.char)
        SC.after_combat_round(self.char, st)
        self.assertLess(int(mob.db.hp), 500)

    def test_end_to_end_join_advance_train_and_use_every_guild(self):
        mob = self._fresh_mob("iron dummy", hp=50000, level=15)
        use_cmd = cmd_prestige.CmdUse()
        use_cmd.caller = self.char

        all_guilds = list(G.PLAYABLE_GUILDS) + list(G.FREESTANDING_GUILD_ORDER)
        tested_abilities = set()

        for guild in all_guilds:
            is_fs = guild in G.FREESTANDING_GUILD_ORDER
            # Reset test char cleanly for this guild
            for st in list(SC.ACTIVE.values()):
                SC._clear(st)
            self.char.db.char_class = "Arcane Evoker" if is_fs else "Adventurer"
            self.char.db.main_guilds = ["Arcane Evoker"] if is_fs else []
            self.char.db.main_guild_levels = {"Arcane Evoker": 20} if is_fs else {}
            self.char.db.freestanding_guild = None
            self.char.db.freestanding_levels = {}
            self.char.db.learned_by_guild = {}
            self.char.db.mastery = {}
            self.char.db.level = 20
            self.char.db.xp = 50_000_000
            self.char.db.coins = 50_000_000
            self.char.db.gold = 500_000
            self.char.db.bronze = 50_000_000
            self.char.db.max_hp = 2000
            self.char.db.hp = 1000
            self.char.db.max_sp = 2000
            self.char.db.sp = 2000
            self.char.ndb.aoe_cd = {}

            # 1. Join guild
            # Branch guilds open only after rising in their base, so stand in the base first.
            from world import guild_reveal as _GR
            _root = _GR.BRANCH_ROOTS.get(guild)
            if _root and not is_fs:
                self.char.db.char_class = _root[0]
                self.char.db.main_guilds = [_root[0]]
                self.char.db.main_guild_levels = {_root[0]: GM.max_level_for(_root[0])}
                self.char.db.guild_level = 20
            if guild == "Order of the Trap Assassin":
                # Secret guild: reachable once discovered on the rogue side.
                self.char.db.guild_discoveries = ["Order of the Trap Assassin"]
            msg = GM.join_guild(self.char, guild)
            if guild == "Sylvan Warden":
                # Ranger is closed for now (Sebastian, 31 Dec 2026). Content stays.
                self.assertFalse(GM.member_of(self.char, guild))
                self.assertIn("rangers are not taking anyone", msg)
                continue
            self.assertTrue(GM.member_of(self.char, guild), f"join_guild failed for {guild}: {msg}")

            # 2. Advance guild levels up to max (20 for main, 10 for Travelers, 20 for others)
            target_gl = 10 if guild == "Travelers' Guild" else 20
            for _ in range(target_gl):
                cur_gl = GM.guild_level_of(self.char, guild)
                if cur_gl >= target_gl:
                    break
                GM.advance_guild(self.char, guild)
                if GM.guild_level_of(self.char, guild) == cur_gl:
                    break

            # 3. Claim all new skills and spells
            GM.get_new(self.char, guild, "skill")
            GM.get_new(self.char, guild, "spell")

            # 4. Train first trainable skill or spell once
            abs_list = GM.guild_abilities(guild)
            first_ab = abs_list[0][0]
            first_kind = GM.ability_kind(first_ab)
            t_msg = GM.train_once(self.char, guild, first_ab, first_kind)
            self.assertGreater(GM.raw_mastery(self.char, first_ab), 0, f"train_once failed for {guild}/{first_ab}: {t_msg}")

            # 5. Cast or use EVERY ability in this guild
            for ab, req_lvl in abs_list:
                if req_lvl > GM.guild_level_of(self.char, guild):
                    continue
                if ab in tested_abilities:
                    continue
                tested_abilities.add(ab)
                spec = G.ALL_ABILITIES[ab]
                self.char.db.hp = 1000
                self.char.db.sp = 2000
                self.char.ndb.aoe_cd = {}
                mob.db.hp = 50000
                if spec["kind"] == "spell":
                    if spec.get("style") == "cloud":
                        S.cast(self.char, ab)
                    else:
                        with mock.patch("world.spell_chant.random.random", return_value=0.99):
                            S.cast(self.char, f"{ab} {mob.key}" if spec.get("style") in ("attack", "drain") else ab)
                        # Advance 2 rounds if chanting
                        for _ in range(3):
                            st = SC.before_combat_round(self.char)
                            if st is None:
                                break
                            SC.after_combat_round(self.char, st)
                        self.assertIsNone(SC.pending(self.char), f"Chant stuck for {guild}/{ab}")
                else:
                    # Fighter / utility / trap skill must stay instant (no chant)
                    use_cmd.args = f"{ab} {mob.key}" if spec.get("style") == "strike" else ab
                    use_cmd.func()
                    self.assertIsNone(SC.pending(self.char), f"Skill {guild}/{ab} should be instant")

        self.assertGreaterEqual(len(tested_abilities), 220)

    def test_farmland_and_swamp_combat_balance_all_16_guilds(self):
        """Simulate L12 Farmland (112 HP) and L18 Gossamer Swamp (420 HP) fights for every main guild."""
        for guild in G.PLAYABLE_GUILDS:
            for label, lvl, mob_hp, max_rounds in (("farm", 12, 112, 12), ("swamp", 18, 420, 22)):
                for st in list(SC.ACTIVE.values()):
                    SC._clear(st)
                self.char.db.char_class = guild
                self.char.db.main_guilds = [guild]
                self.char.db.main_guild_levels = {guild: lvl}
                self.char.db.guild_level = lvl
                self.char.db.level = lvl
                self.char.db.race = "Human"
                combat.ensure_player_stats(self.char)
                S.ensure_sp(self.char)
                self.char.db.hp = self.char.db.max_hp
                self.char.db.sp = self.char.db.max_sp
                unlocked = [ab for ab, req in GM.guild_abilities(guild) if req <= lvl]
                GM.mark_learned(self.char, guild, unlocked)
                for ab in unlocked:
                    GM.set_mastery(self.char, ab, 75)

                from world import celestial

                def _castable(ab):
                    # Skip phase-gated spells the current sky does not allow
                    # (Cosmologist umbral eclipse is closed most of the time).
                    if ab in celestial.PHASE_GATES:
                        return bool(celestial.gate_check(ab)[0])
                    return True

                best_spell = next(
                    (ab for ab in reversed(unlocked)
                     if G.ALL_ABILITIES[ab]["kind"] == "spell"
                     and G.ALL_ABILITIES[ab].get("style") in ("attack", "drain")
                     and _castable(ab)),
                    None,
                )
                best_strike = next(
                    (ab for ab in reversed(unlocked)
                     if G.ALL_ABILITIES[ab]["kind"] == "skill"
                     and G.ALL_ABILITIES[ab].get("style") == "strike"),
                    None,
                )
                mob = self._fresh_mob(f"{label}_mob", hp=mob_hp, level=lvl)
                rounds = 0
                max_hit = 0
                while int(mob.db.hp or 0) > 0 and rounds < max_rounds:
                    rounds += 1
                    hp_before = int(mob.db.hp or 0)
                    st = SC.before_combat_round(self.char)
                    if st is not None:
                        SC.after_combat_round(self.char, st)
                    elif best_spell and int(self.char.db.sp or 0) >= P.spell_cost(self.char, best_spell, S.SPELLS[best_spell]["cost"]):
                        S.cast(self.char, f"{best_spell} {mob.key}")
                        st2 = SC.before_combat_round(self.char)
                        if st2 is not None:
                            SC.after_combat_round(self.char, st2)
                    elif best_strike:
                        m = P.mastery(self.char, best_strike)
                        bp = float(G.ALL_ABILITIES[best_strike].get("power", 1.5))
                        cmd_prestige._special_strike(self.char, mob, best_strike, bp + 1.0 * m / 100.0, 0.12 + 0.18 * m / 100.0, False)
                    dealt = max(0, hp_before - int(mob.db.hp or 0))
                    max_hit = max(max_hit, dealt)
                self.assertLessEqual(int(mob.db.hp or 0), 0, f"{guild} failed to kill {label} mob in {max_rounds} rounds")
                cap = guild_spike.crit_cap(lvl)
                if best_spell is None:
                    s_cap = guild_spike.strike_cap(self.char, crit=True)
                    self.assertLessEqual(max_hit, s_cap, f"{guild} {label} martial hit {max_hit} > cap {s_cap}")
                else:
                    # Sebastian 30 Dec: the tight 1.65x spell cap is gone. Only the
                    # loose safety ceiling remains, and spells must beat fighter crits.
                    spell_cap = int(round(cap * S.SINGLE_SAFETY_CAP_MULT))
                    self.assertLessEqual(max_hit, spell_cap, f"{guild} {label} spell hit {max_hit} > cap {spell_cap}")
                    self.assertGreater(max_hit, cap, f"{guild} {label} spell hit {max_hit} should beat fighter crit cap {cap}")
                print(f"BENCH {guild:<20} {label:<5} rds={rounds:>2} max_hit={max_hit:>2} sp_used={self.char.db.max_sp - int(self.char.db.sp or 0):>3} kit={best_spell or best_strike}")
                try:
                    if mob.pk:
                        mob.delete()
                except Exception:
                    pass
