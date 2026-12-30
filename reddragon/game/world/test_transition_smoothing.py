"""Focused combat tests for the Levels 6 to 9 monster transition."""

import random
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTestCase

from world import combat as C, monster_grading as MG, races as R, spells as S, hell_overhaul as H

ARCHETYPES = (
    ("fighter", "Ironbound", "human", None),
    ("caster", "Arcane Evoker", "human", "spark"),
    ("caster mindflayer", "Coven of Mind", "mindflayer", "mind lance"),
    ("cleric", "Dawnweaver", "human", "dawn judgment"),
)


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


class TransitionSmoothingTest(EvenniaTestCase):
    def setUp(self):
        self.room = create_object("typeclasses.rooms.Room", key="transition test room")
        self.retreat = create_object("typeclasses.rooms.Room", key="transition retreat")
        self.pool = {}
        self.room.db.area_favor = "neutral"
        create_object("typeclasses.exits.Exit", key="south", location=self.room, destination=self.retreat)

    def reuse(self, slot, *args, **kwargs):
        if slot not in self.pool:
            self.pool[slot] = create_object(*args, **kwargs)
        return self.pool[slot]

    def fight(self, archetype, level=6, seed=1, wimpy=None, foes=1, favor="neutral", start_fraction=1.0):
        name, guild, race, spell = archetype
        ch = self.reuse((name, level), "typeclasses.characters.Character", key="playbot_transition", location=self.room)
        ch.db.level = level
        ch.db.guild_level = level
        ch.db.char_class = guild
        ch.db.race = race
        ch.db.stats = dict(R.RACES[race]["stats"])
        ch.db.mastery = {}
        C.ensure_player_stats(ch)
        R.apply_pools(ch)
        ch.db.hp = max(1, int(int(ch.db.max_hp) * start_fraction))
        S.restore_sp(ch)
        ch.db.wimpy = wimpy
        weapon = self.reuse((name, level, "weapon"), "typeclasses.items.GameItem", key="a rusty shortsword", location=ch)
        weapon.db.wielded = True
        weapon.db.damage_bonus = 2
        weapon.db.stats = {"tp": 6}
        armor = self.reuse((name, level, "armor"), "typeclasses.items.GameItem", key="a plain leather vest", location=ch)
        armor.db.worn_slot = "torso"
        self.room.db.area_favor = favor
        mobs = []
        for i in range(foes):
            mob = self.reuse(("mob", i), "typeclasses.monsters.Monster", key="a scarred reef prowler", location=self.room)
            mob.db.level = level
            mob.db.max_hp = 100
            mob.db.hp = 100
            mob.db.dmg_min = 33
            mob.db.dmg_max = 44
            MG.grade_monster(mob)
            mobs.append(mob)

        state = {"result": "timeout", "rounds": 0}

        def alive():
            return [m for m in mobs if m.pk and int(m.db.hp or 0) > 0]

        def engage(char, target, announce=True):
            char.ndb.combat_target = target
            char.ndb.engaged_mobs = alive()

        def monster_died(char, target, keep_engaged=False):
            target.db.hp = 0
            rest = alive()
            if rest:
                char.ndb.combat_target = rest[0]
                char.ndb.engaged_mobs = rest
            else:
                C.stop_combat(char)

        def player_died(char, target):
            state["result"] = "dead"
            state["hp"] = min(0, int(char.db.hp or 0))
            C.stop_combat(char)

        random.seed(seed)
        def add_foe(char, mob):
            engaged = list(char.ndb.engaged_mobs or [])
            if mob not in engaged:
                engaged.append(mob)
            char.ndb.engaged_mobs = engaged
            char.ndb.combat_target = engaged[0]
            return True

        with mock.patch.object(C, "start_combat", engage), \
             mock.patch.object(C, "engage_additional_mob", add_foe), \
             mock.patch.object(C, "monster_died", monster_died), \
             mock.patch.object(C, "player_died", player_died), \
             mock.patch.object(type(ch), "msg", lambda *args, **kwargs: None):
            engage(ch, mobs[0])
            for rnd in range(1, 31):
                state["rounds"] = rnd
                living = alive()
                if not living:
                    break
                engage(ch, living[0])
                from world import spell_chant

                if spell and int(ch.db.sp or 0) >= 8 and spell_chant.pending(ch) is None:
                    S.cast(ch, spell)
                living = alive()
                if not living:
                    state["result"] = "win"
                    break
                engage(ch, living[0])
                C._combat_round(ch)
                _finish_test_chant(ch, rounds=1)
                if state["result"] == "dead" or int(ch.db.hp or 0) <= 0:
                    state["result"] = "dead"
                    break
                if not alive():
                    state["result"] = "win"
                    break
                if ch.location != self.room:
                    state["result"] = "fled"
                    break
            if not alive() and state["result"] == "timeout":
                state["result"] = "win"
        state.setdefault("hp", int(ch.db.hp or 0))
        state["max_hp"] = int(ch.db.max_hp)
        C.stop_combat(ch)
        ch.location = self.room
        return state

    def test_damage_and_hp_climb_gradually(self):
        expected = {5: (5, 9), 6: (10, 15), 7: (17, 25), 8: (26, 37), 9: (36, 50), 10: (47, 64)}
        print("TABLE", {n: (MG.monster_damage_for_level(n), MG.monster_hp_for_level(n)) for n in range(5, 11)})
        for lvl, dmg in expected.items():
            self.assertEqual(MG.monster_damage_for_level(lvl), dmg)
        for lvl in range(6, 11):
            prev, cur = MG.monster_damage_for_level(lvl - 1), MG.monster_damage_for_level(lvl)
            self.assertTrue(0 < cur[0] - prev[0] <= 12)
            self.assertTrue(0 < cur[1] - prev[1] <= 15)
            self.assertGreater(MG.monster_hp_for_level(lvl), MG.monster_hp_for_level(lvl - 1))

    def test_fresh_level_6_players_win_with_hp_to_spare(self):
        for arch in ARCHETYPES:
            results = [self.fight(arch, seed=100 + i) for i in range(10)]
            print("SURVIVAL", arch[0], [(r["result"], r["rounds"], r["hp"], r["max_hp"]) for r in results])
            for r in results:
                self.assertEqual(r["result"], "win", (arch[0], r))
                self.assertGreater(r["hp"], H.DEFAULT_WIMPY / 100.0 * r["max_hp"], (arch[0], r))

    def test_default_wimpy_saves_wounded_players(self):
        deaths_default = 0
        deaths_disabled = 0
        for arch in (ARCHETYPES[0], ARCHETYPES[1], ARCHETYPES[3]):
            default = [self.fight(arch, seed=200 + i, start_fraction=0.40) for i in range(5)]
            disabled = [self.fight(arch, seed=200 + i, wimpy=0, start_fraction=0.40) for i in range(5)]
            print("WIMPY", arch[0],
                  "default", [(r["result"], r["hp"]) for r in default],
                  "disabled", [(r["result"], r["hp"]) for r in disabled])
            fled = [r for r in default if r["result"] == "fled"]
            self.assertGreaterEqual(len(fled), 3, (arch[0], default))
            for on, off in zip(default, disabled):
                if on["result"] == "fled":
                    self.assertGreater(on["hp"], 0)
                    self.assertLessEqual(on["hp"], H.DEFAULT_WIMPY / 100.0 * on["max_hp"])
                    self.assertLessEqual(off["hp"], on["hp"])
            self.assertFalse(any(r["result"] == "fled" for r in disabled))
            deaths_default += sum(r["result"] == "dead" for r in default)
            deaths_disabled += sum(r["result"] == "dead" for r in disabled)
        self.assertGreater(deaths_disabled, deaths_default)

    def test_transition_monster_keeps_injuries_when_regraded(self):
        mob = create_object("typeclasses.monsters.Monster", key="a scarred reef prowler", location=self.room)
        mob.db.level = 6
        mob.db.max_hp = 64
        mob.db.hp = 32
        mob.db.dmg_min = 33
        mob.db.dmg_max = 44
        MG.ensure_transition_grade(mob)
        self.assertEqual((mob.db.dmg_min, mob.db.dmg_max), MG.monster_damage_for_level(6))
        self.assertEqual(mob.db.hp, 32)
        # An existing monster refreshed with its old damage is corrected before combat.
        mob.db.dmg_min = 33
        mob.db.dmg_max = 44
        MG.ensure_transition_grade(mob)
        self.assertEqual((mob.db.dmg_min, mob.db.dmg_max), MG.monster_damage_for_level(6))
        self.assertEqual(mob.db.hp, 32)
