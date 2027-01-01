
import ast
import importlib
import pkgutil
import random
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

from evennia.utils import ansi
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.preferences import strip_ansi_markup
from world import chant_data, combat, combat_display as display
from world import guilds, minimap, player_homage, spell_chant, spells
from world.formatting import apply_mud_green


def fake(name):
    return NS(key=name, db=NS(), attributes=NS(get=lambda *args, **kwargs: None))


def monster_catalog_names():
    """Read monster definitions from the shipped world data without spawning it."""
    root = Path(__file__).resolve().parent
    names = set()

    def walk(node):
        if isinstance(node, dict):
            value = node.get("key") or node.get("name")
            if isinstance(value, str) and value.strip():
                names.add(value)
            for child in node.values():
                if isinstance(child, (dict, list, tuple)):
                    walk(child)
        elif isinstance(node, (list, tuple)):
            for child in node:
                walk(child)

    def literal(node):
        if isinstance(node, (ast.Dict, ast.List, ast.Tuple)):
            if isinstance(node, ast.Dict):
                out = {}
                for k, v in zip(node.keys, node.values):
                    if isinstance(k, ast.Constant) and isinstance(k.value, (str, int)):
                        out[k.value] = literal(v)
                return out
            return [literal(v) for v in node.elts]
        if isinstance(node, ast.Constant):
            return node.value
        return None

    for path in root.rglob("*.py"):
        if path.name.startswith("test_"):
            continue
        source = path.read_text(encoding="utf-8", errors="ignore")
        if not any(word in source for word in ("MOB", "MONSTER", "BESTIARY", "BOSS")):
            continue
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, ast.Assign):
                targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
                if any(any(w in t for w in ("MOB", "MONSTER", "BESTIARY", "BOSS")) for t in targets):
                    data = literal(node.value)
                    walk(data)
    return names


class TestDisplayAndChants(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.location = self.room1
        self.char.db.level = 1
        self.char.db.xp = 0
        combat.ensure_player_stats(self.char)
        self.char2.location = self.room2
        self.msgs = []

    def capture(self):
        self.char.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)

    def mob(self, name="a rat"):
        m = create_object("typeclasses.monsters.Monster", key=name, location=self.room1)
        m.db.is_monster = True
        m.db.level = 1
        m.db.hp = m.db.max_hp = 100
        m.db.xp_reward = 20
        return m

    def test_every_spell_has_unique_short_fixed_chant(self):
        keys = set(spells.SPELLS)
        keys.update(k for k, a in guilds.ALL_ABILITIES.items() if a.get("kind") == "spell")
        seen = {}
        languages = set()
        for guild, (language, roots, endings) in chant_data.GUILD_LANGUAGES.items():
            self.assertNotIn(language, languages, guild)
            languages.add(language)
        for key, (guild, words) in chant_data.SPELL_CHANTS.items():
            with self.subTest(spell=key):
                line = chant_data.line(key)
                self.assertEqual(line, "You chant: " + words)
                self.assertLessEqual(len(line), 36)
                self.assertLessEqual(len(words), 25)
                self.assertNotIn(words, seen)
                seen[words] = key
                language, roots, endings = chant_data.GUILD_LANGUAGES[guild]
                for word in words.split():
                    self.assertTrue(any(word == r + e for r in roots for e in endings), (key, word))
        for key in keys:
            with self.subTest(spell=key):
                self.assertTrue(chant_data.line(key), key)
        self.assertEqual(chant_data.GUILD_LANGUAGES[chant_data.SPELL_CHANTS["fire wave"][0]][0], "Greek")
        for key, ability in guilds.ALL_ABILITIES.items():
            if ability.get("kind") == "skill" and key not in spells.SPELLS:
                normal = str(key).strip().lower().replace("_", " ")
                self.assertNotIn(normal, chant_data.SPELL_CHANTS, key)
                self.assertEqual(chant_data.line(key), "")

    def test_cast_announces_chant_once(self):
        self.capture()
        key = "fire wave"
        with mock.patch.object(spell_chant, "_schedule"):
            spell_chant.start(self.char, key, spells.SPELLS[key],
                              lambda: spells._chant(self.char, "", "Done.", key))
        st = spell_chant.ACTIVE.get(self.char.id)
        if st is not None:
            st["remaining"] = 1
            spell_chant._advance(st)
        chants = [m for m in self.msgs if isinstance(m, str) and m.startswith("You chant:")]
        self.assertEqual(chants, [chant_data.line(key)])
        text = "\n".join(str(m) for m in self.msgs)
        self.assertNotIn("You begin to chant", text)
        self.assertNotIn("You finish the chant", text)
        self.assertNotIn("You mutter", text)

    def test_damage_curve_and_prefix(self):
        for tier, hp in ((1, 1), (2, 2), (3, 3), (7, 26), (11, 53)):
            self.assertEqual(display.damage_tier(hp), tier)
            self.assertAlmostEqual(display.hp_for_tier(tier), hp)
        values = [display.damage_tier(d) for d in range(0, 2000)]
        self.assertEqual(values, sorted(values))
        self.assertGreater(display.hp_for_tier(20), display.hp_for_tier(15))
        m = self.mob()
        self.char.db.hp = self.char.db.max_hp = 200
        m.db.hp = 20
        line = combat._prefix(26, combat._pct_max(m, 26),
                              {"number": True, "blocks": True, "percent": True},
                              attacker=m, defender=self.char, own_hit=False)
        self.assertEqual(strip_ansi_markup(line).strip(), "[ 7] A/D ( 13%)")
        self.assertIn("|rA|n", line)
        self.assertIn("|bD|n", line)
        line = combat._prefix(53, 100, {"number": True, "blocks": True, "percent": True},
                              attacker=self.char, defender=m)
        self.assertEqual(strip_ansi_markup(line).strip(), "[11] A/D ( 53%)")

    def test_every_monster_death_line_fits_phone(self):
        from evennia.objects.models import ObjectDB
        self.mob()
        names = monster_catalog_names()
        self.assertGreater(len(names), 100)
        targets = [fake(n) for n in sorted(names)]
        for row in ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster"):
            targets.append(row)

        class Fixed:
            def __init__(self, index):
                self.index = index
            def choice(self, choices):
                return choices[self.index % len(choices)]

        for target in targets:
            for index in range(len(display.DEATH_VARIANTS)):
                line = display.death_line(target, Fixed(index))
                self.assertLessEqual(len(line), 36, (target.key, line))
                self.assertTrue(line.endswith("DEAD!"), (target.key, line))
                self.assertNotIn("\n", line)
                self.assertIsNotNone(display.parse_death_line(line))
        colored = display.colored_death_line(fake("a goblin"))
        self.assertTrue(colored.startswith("|rGoblin "))
        self.assertTrue(colored.endswith(" DEAD!|n"))

    def test_solo_kill_records(self):
        self.capture()
        first = self.mob()
        first.db.hp = 0
        combat.monster_died(self.char, first)
        best = int(self.char.db.best_solo_kill_xp or 0)
        self.assertGreater(best, 0, self.msgs)
        self.assertEqual(sum("New solo kill XP record!" in str(m) for m in self.msgs), 1, self.msgs)
        self.assertTrue(any("|rRat " in str(m) for m in self.msgs), self.msgs)

        self.msgs.clear()
        self.assertFalse(display.record_solo_kill(self.char, best))
        self.assertFalse(display.record_solo_kill(self.char, best - 1))
        self.assertTrue(display.record_solo_kill(self.char, best + 10))
        line = self.msgs[-1]
        self.assertEqual(line, "|530New solo kill XP record!|n")
        self.assertLessEqual(len(strip_ansi_markup(line)), 36)

        self.msgs.clear()
        self.char2.location = self.room1
        self.char2.db.hp = self.char2.db.max_hp = 100
        shared = self.mob()
        shared.db.xp_reward = 50000
        self.char2.ndb.combat_target = shared
        with mock.patch("world.party_xp.party_for_kill", return_value=[self.char2]):
            shared.db.hp = 0
            combat.monster_died(self.char, shared)
        self.assertEqual(int(self.char.db.best_solo_kill_xp), best + 10)
        self.assertFalse(any("New solo kill XP record!" in str(m) for m in self.msgs))

    def test_room_map_and_homage(self):
        entry = player_homage.PLACES[0]
        room = self.room1
        room.key = entry[0]
        room.tags.add(entry[1][0], category=entry[1][1])
        room.db.desc = "A quiet lane."
        other = create_object("typeclasses.rooms.Room", key="Northern Forest")
        ex = create_object("typeclasses.exits.Exit", key="north", location=room, destination=other)
        text = room.return_appearance(self.char)
        self.assertIn("|wNailman Street|n", text)
        self.assertIn("|m", text)
        self.assertIn("Nailman Street, named for a hero who never stopped.", text)

        m = self.mob()
        m.db.desc = "A grey rat."
        self.assertIn("|wA grey rat.|n", m.return_appearance(self.char))

        grid = minimap.render(self.char, room)
        self.assertIn("*", grid)
        self.assertIn("?", grid)
        self.assertTrue(all(len(strip_ansi_markup(x)) <= 36 for x in grid.splitlines()))
        self.char.db.visited_rooms = [other.id]
        self.assertIn("|gT|n", minimap.render(self.char, room))

        npc_entry = next(e for e in player_homage.NPCS if e[0] == "A Watchman of Valenholm")
        npc = create_object("typeclasses.cityfolk.CityNPC", key=npc_entry[0], location=room)
        npc.tags.add(npc_entry[1][0], category=npc_entry[1][1])
        self.assertEqual(npc.get_display_name(self.char), npc_entry[3])
        self.assertIn(npc_entry[3], player_homage.rewrite_for_player(self.char, npc.key + " says hello."))

        protected = create_object("typeclasses.cityfolk.CityNPC", key="Sisong", location=room)
        protected.tags.add(npc_entry[1][0], category=npc_entry[1][1])
        self.assertIsNone(player_homage.entry_for(protected))

        entries = list(player_homage.NPCS) + list(player_homage.PLACES)
        heroes = [e[2] for e in entries] + [e[0] for e in player_homage.NEW_NPCS]
        self.assertEqual(len(heroes), 145)
        self.assertEqual(len(set(heroes)), 145)
        self.assertNotIn("Adolf", heroes)
        for e in entries:
            self.assertFalse(any(p in e[0].lower() for p in player_homage.PROTECTED))
        player_homage.install_aliases()
        self.assertTrue(npc.aliases.get(npc_entry[2]))
