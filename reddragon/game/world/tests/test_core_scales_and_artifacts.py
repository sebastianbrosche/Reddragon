import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import core_scales_and_artifacts as CS  # noqa: E402

MODULE_PATH = os.path.join(GAME, "world", "core_scales_and_artifacts.py")
ROOMS = ["room_%02d" % i for i in range(20)]


class LodestoneTests(unittest.TestCase):
    def test_six_types(self):
        self.assertEqual(
            set(CS.LODESTONE_TYPES),
            {"adventurer_guild", "specific", "choice", "island", "random", "unknown"})
        self.assertFalse(CS.LODESTONE_TYPES["adventurer_guild"]["player_craftable"])
        self.assertFalse(CS.LODESTONE_TYPES["unknown"]["player_craftable"])
        for k in ("specific", "choice", "island", "random"):
            self.assertTrue(CS.LODESTONE_TYPES[k]["player_craftable"])
        self.assertIn("Valenholm", CS.LODESTONE_TYPES["adventurer_guild"]["destination_rule"])

    def test_seven_color_tiers_scale_charges(self):
        self.assertEqual(CS.LODESTONE_COLOR_ORDER,
                         ["red", "orange", "yellow", "green", "blue", "indigo", "violet"])
        charges = [CS.LODESTONE_COLORS[c]["charges"] for c in CS.LODESTONE_COLOR_ORDER]
        self.assertEqual(charges[0], 2)
        self.assertEqual(charges[-1], 18)
        self.assertEqual(charges, sorted(charges))
        self.assertEqual(len(set(charges)), 7)
        for a, b in zip(charges, charges[1:]):
            self.assertLess(a, b)

    def test_gemstone_value(self):
        cheap = CS.evaluate_gemstone_value("quartz", "tiny", "cracked")
        dear = CS.evaluate_gemstone_value("diamond", "huge", "perfect")
        self.assertLess(cheap, dear)
        self.assertLessEqual(dear, 100)
        self.assertGreater(CS.evaluate_gemstone_value("ruby", "large", "flawless"),
                           CS.evaluate_gemstone_value("ruby", "small", "flawless"))
        self.assertGreater(CS.evaluate_gemstone_value("ruby", "large", "flawless"),
                           CS.evaluate_gemstone_value("ruby", "large", "cracked"))
        # colour matters for diamond, not for ruby
        self.assertNotEqual(CS.evaluate_gemstone_value("diamond", "large", "flawless", "vivid"),
                            CS.evaluate_gemstone_value("diamond", "large", "flawless", "cloudy"))
        self.assertEqual(CS.evaluate_gemstone_value("ruby", "large", "flawless", "vivid"),
                         CS.evaluate_gemstone_value("ruby", "large", "flawless", "cloudy"))

    def test_crafting_quality_drives_color(self):
        gem = {"gem_type": "diamond", "size": "huge", "condition": "perfect", "color": "vivid"}
        best = CS.craft_lodestone(100, 100, gem, "choice", rng_roll=1.0)
        worst = CS.craft_lodestone(5, 0, {"gem_type": "quartz", "size": "tiny", "condition": "cracked"},
                                   "random", rng_roll=0.0)
        self.assertTrue(best["ok"])
        self.assertTrue(worst["ok"])
        self.assertEqual(best["lodestone"]["color"], "violet")
        self.assertEqual(best["lodestone"]["charges"], 18)
        self.assertEqual(worst["lodestone"]["color"], "red")
        self.assertEqual(worst["lodestone"]["charges"], 2)

    def test_crafting_refuses_start_and_unknown(self):
        gem = {"gem_type": "diamond", "size": "huge", "condition": "perfect"}
        for bad in ("adventurer_guild", "unknown", "start"):
            r = CS.craft_lodestone(100, 100, gem, bad)
            self.assertFalse(r["ok"], bad)
            self.assertIsNone(r["lodestone"])
        self.assertFalse(CS.craft_lodestone(100, 100, gem, "nonsense")["ok"])

    def test_crafting_type_requirement(self):
        weak = {"gem_type": "quartz", "size": "tiny", "condition": "cracked"}
        r = CS.craft_lodestone(5, 0, weak, "choice", rng_roll=0.0)
        self.assertFalse(r["ok"])

    def test_specific_bound_for_life(self):
        stone = CS.make_lodestone("specific", "green", destination="room_03")
        seen = set()
        for roll in (0.1, 0.5, 0.9):
            r = CS.use_lodestone(stone, world_rooms=ROOMS, rng_roll=roll)
            self.assertTrue(r["ok"])
            seen.add(r["destination"])
        self.assertEqual(seen, {"room_03"})

    def test_specific_crafted_gets_random_room(self):
        r = CS.craft_lodestone(80, 80, {"gem_type": "ruby", "size": "large", "condition": "flawless"},
                               "specific", rng_roll=0.3, world_rooms=ROOMS)
        self.assertTrue(r["ok"])
        self.assertIn(r["lodestone"]["destination"], ROOMS)

    def test_choice_binding_once(self):
        stone = CS.make_lodestone("choice", "blue")
        r = CS.use_lodestone(stone, world_rooms=ROOMS)
        self.assertFalse(r["ok"])
        self.assertEqual(stone["charges"], 13)
        self.assertTrue(CS.bind_choice_lodestone(stone, "room_07")["ok"])
        again = CS.bind_choice_lodestone(stone, "room_08")
        self.assertFalse(again["ok"])
        self.assertEqual(CS.use_lodestone(stone)["destination"], "room_07")
        other = CS.make_lodestone("random", "red")
        self.assertFalse(CS.bind_choice_lodestone(other, "room_01")["ok"])

    def test_adventurer_guild_destination(self):
        stone = CS.make_lodestone("adventurer_guild", "yellow")
        r = CS.use_lodestone(stone)
        self.assertEqual(r["destination"], "valenholm_adventurers_guild_entrance")

    def test_island_destination(self):
        stone = CS.make_lodestone("island", "blue", island="verdant_holm")
        r = CS.use_lodestone(stone)
        self.assertEqual(r["destination"], CS.ISLAND_DOCKS["verdant_holm"]["dock_room"])
        crafted = CS.craft_lodestone(90, 90, 90, "island", rng_roll=0.2)
        self.assertTrue(crafted["ok"])
        self.assertIn(crafted["lodestone"]["island"], CS.ISLAND_DOCKS)

    def test_random_changes_each_use(self):
        stone = CS.make_lodestone("random", "violet")
        dests = {CS.use_lodestone(stone, world_rooms=ROOMS, rng_roll=r)["destination"]
                 for r in (0.05, 0.35, 0.65, 0.95)}
        self.assertGreater(len(dests), 1)
        self.assertTrue(dests.issubset(set(ROOMS)))

    def test_unknown_only_unexplored(self):
        stone = CS.make_lodestone("unknown", "indigo", source="boss drop")
        explored = ROOMS[:18]
        for roll in (0.0, 0.5, 0.99):
            r = CS.use_lodestone(stone, world_rooms=ROOMS, explored_rooms=explored, rng_roll=roll)
            self.assertIn(r["destination"], ROOMS[18:])
        before = stone["charges"]
        r = CS.use_lodestone(stone, world_rooms=ROOMS, explored_rooms=ROOMS)
        self.assertFalse(r["ok"])
        self.assertEqual(stone["charges"], before)

    def test_charge_depletion(self):
        stone = CS.make_lodestone("adventurer_guild", "red")
        self.assertEqual(stone["charges"], 2)
        self.assertFalse(CS.use_lodestone(stone)["spent"])
        last = CS.use_lodestone(stone)
        self.assertTrue(last["spent"])
        self.assertEqual(last["charges"], 0)
        dead = CS.use_lodestone(stone)
        self.assertFalse(dead["ok"])
        self.assertEqual(stone["charges"], 0)


class SpellbookRingTests(unittest.TestCase):
    BOOKS = [
        "barkskin", "clairvoyance", "condition orbit", "carrier pigeon",
        "continual darkness", "continual light", "create food", "create nav stone",
        "cure light wounds", "diagnose", "distant sell", "enlarge weapon",
        "estimate worth", "heal all in mud", "heavy weight", "identify",
        "magical void", "remove scar", "shrink weapon", "know alignment",
        "mana drain", "prayer for mankind", "remove poison",
    ]
    RINGS = ["Air Shield", "Barkskin", "Create Food", "Darkness", "Distant Sell",
             "Flame Blade", "Guild Portal", "Identify", "Light", "Mist Form"]

    def test_spellbook_catalog(self):
        self.assertEqual(len(CS.SPELLBOOKS), 23)
        self.assertEqual([b["spell"] for b in CS.SPELLBOOKS.values()], self.BOOKS)
        for b in CS.SPELLBOOKS.values():
            self.assertEqual(b["slot"], "right_hand")
            self.assertEqual(b["material"], "leather")
            self.assertEqual(b["weight_kg"], 0.45)
            self.assertIn(b["spell"], b["desc"])

    def test_ring_catalog(self):
        self.assertEqual(len(CS.RINGS_OF_KNOWLEDGE), 10)
        self.assertEqual([r["spell"] for r in CS.RINGS_OF_KNOWLEDGE.values()], self.RINGS)
        for r in CS.RINGS_OF_KNOWLEDGE.values():
            self.assertEqual(r["slot"], "finger")
            self.assertEqual(r["material"], "silver")
            self.assertEqual(r["weight_kg"], 0.45)
            self.assertIn(r["spell"], r["desc"])

    def test_every_book_grants_75(self):
        for b in CS.SPELLBOOKS.values():
            self.assertEqual(CS.granted_spell_pct([b], b["spell"]), 75)

    def test_every_ring_grants_75(self):
        for r in CS.RINGS_OF_KNOWLEDGE.values():
            self.assertEqual(CS.granted_spell_pct([r], r["spell"]), 75)
            self.assertEqual(CS.granted_spell_pct([r], r["spell"].upper()), 75)

    def test_not_granted(self):
        self.assertEqual(CS.granted_spell_pct([], "identify"), 0)
        self.assertEqual(CS.granted_spell_pct([CS.SPELLBOOKS["barkskin"]], "identify"), 0)
        self.assertEqual(CS.granted_spell_pct([{"key": "iron_sword", "spell": "identify"}], "identify"), 0)
        self.assertEqual(CS.granted_spell_pct([CS.RINGS_OF_KNOWLEDGE["mist_form"]], "flame blade"), 0)

    def test_effective_pct(self):
        self.assertEqual(CS.effective_spell_pct(20, [CS.SPELLBOOKS["identify"]], "identify"), 75)
        self.assertEqual(CS.effective_spell_pct(90, [CS.SPELLBOOKS["identify"]], "identify"), 90)
        self.assertEqual(CS.effective_spell_pct(20, [], "identify"), 20)


class ScaleTests(unittest.TestCase):
    def test_condition_scale(self):
        self.assertEqual(CS.EQUIPMENT_CURRENT_CONDITIONS, [
            "Mint", "Near-mint", "Excellent", "Great", "Good", "Scratched",
            "Heavily scratched", "Battered", "Damaged", "Heavily damaged",
            "About to break", "Broken"])
        self.assertEqual(CS.EQUIPMENT_MAX_CONDITIONS, [
            "Brand new", "Good as new", "Seen some use", "Well repaired",
            "Patched a few times", "Heavily used", "Hastily repaired",
            "Heavily decayed", "Nearly worn out", "Almost ruined", "Defective", "Broken"])
        flagged = [r["current"] for r in CS.EQUIPMENT_CONDITION_SCALE if r["repair_pyro_threshold"]]
        self.assertEqual(flagged, ["Heavily scratched"])

    def test_decay_to_broken(self):
        item = {"condition": "Mint", "max_condition": "Brand new"}
        CS.decay_equipment(item, 3)
        self.assertEqual(item["condition"], "Great")
        CS.decay_equipment(item, 50)
        self.assertEqual(item["condition"], "Broken")
        self.assertTrue(item["broken"])
        self.assertEqual(item["max_condition"], "Brand new")

    def test_repair_respects_max_ceiling(self):
        item = {"condition": "Good", "max_condition": "Well repaired"}
        CS.repair_equipment(item, 10)
        self.assertEqual(item["condition"], "Great")
        self.assertEqual(item["max_condition"], "Well repaired")

    def test_repair_lowers_ceiling_past_threshold(self):
        item = {"condition": "Battered", "max_condition": "Brand new"}
        CS.repair_equipment(item, 20)
        self.assertEqual(item["max_condition"], "Good as new")
        self.assertEqual(item["condition"], "Near-mint")
        light = {"condition": "Scratched", "max_condition": "Brand new"}
        CS.repair_equipment(light, 20)
        self.assertEqual(light["condition"], "Mint")

    def test_hunger(self):
        self.assertEqual([h["tier"] for h in CS.HUNGER_SCALE],
                         ["Stuffed", "Full", "Content", "Peckish", "Hungry", "Craving", "Starved"])
        self.assertEqual(CS.get_hunger_tier(100)["tier"], "Stuffed")
        self.assertEqual(CS.get_hunger_tier(0)["tier"], "Starved")
        self.assertEqual(CS.get_hunger_tier(100)["regen_multiplier"], 1.15)
        self.assertEqual(CS.get_hunger_tier(0)["regen_multiplier"], 0.25)
        mults = [CS.get_hunger_tier(p)["regen_multiplier"] for p in range(100, -1, -1)]
        self.assertEqual(mults, sorted(mults, reverse=True))
        tiers = {CS.get_hunger_tier(p)["tier"] for p in range(0, 101)}
        self.assertEqual(len(tiers), 7)
        for row in CS.HUNGER_SCALE:
            self.assertEqual(CS.get_hunger_tier(row["min_pct"])["tier"], row["tier"])

    def test_alignment(self):
        self.assertEqual(CS.ALIGNMENT_SCALE, [
            "God Like", "Saint", "Holy man", "Good", "Slightly Good", "Neutral",
            "Slightly Evil", "Evil", "Very Evil", "Demonic", "Satanic"])
        self.assertEqual(CS.get_alignment_label(1000), "God Like")
        self.assertEqual(CS.get_alignment_label(5000), "God Like")
        self.assertEqual(CS.get_alignment_label(0), "Neutral")
        self.assertEqual(CS.get_alignment_label(-1000), "Satanic")
        self.assertEqual(CS.get_alignment_label(-5000), "Satanic")
        labels = [CS.get_alignment_label(s) for s in range(1000, -1001, -10)]
        order = [CS.ALIGNMENT_SCALE.index(l) for l in labels]
        self.assertEqual(order, sorted(order))
        self.assertEqual(set(labels), set(CS.ALIGNMENT_SCALE))

    def test_armor_class(self):
        self.assertEqual(CS.ARMOR_CLASS_SCALE,
                         ["None", "Low", "Average", "High", "Vhigh", "Great", "Super", "BEST"])
        self.assertEqual(CS.get_armor_class_label(0), "None")
        self.assertEqual(CS.get_armor_class_label(-5), "None")
        self.assertEqual(CS.get_armor_class_label(10000), "BEST")
        labels = [CS.get_armor_class_label(a) for a in range(0, 200)]
        order = [CS.ARMOR_CLASS_SCALE.index(l) for l in labels]
        self.assertEqual(order, sorted(order))
        self.assertEqual(set(labels), set(CS.ARMOR_CLASS_SCALE))
        for th, name in zip(CS.ARMOR_CLASS_THRESHOLDS, CS.ARMOR_CLASS_SCALE):
            self.assertEqual(CS.get_armor_class_label(th), name)

    def test_damage_scale(self):
        self.assertEqual(CS.DAMAGE_SCALE, [
            "None", "Almost nothing", "Negligible", "Noticeable", "Extremely low",
            "Very low", "Low", "Small", "Under average", "Average", "Above average",
            "Important", "Impressive", "High", "Very high", "Extremely high",
            "Enormous", "HUGE", "Incredible"])
        self.assertEqual(len(CS.DAMAGE_SCALE), 19)
        self.assertEqual(CS.get_damage_label(0), "None")
        self.assertEqual(CS.get_damage_label(1), "Almost nothing")
        self.assertEqual(CS.get_damage_label(9999), "Incredible")
        labels = [CS.get_damage_label(d) for d in range(0, 250)]
        order = [CS.DAMAGE_SCALE.index(l) for l in labels]
        self.assertEqual(order, sorted(order))
        self.assertEqual(set(labels), set(CS.DAMAGE_SCALE))

    def test_damage_types(self):
        self.assertEqual(CS.DAMAGE_TYPES, {
            "acid": "acid", "asph": "asphyxiation", "cold": "cold", "elec": "electric",
            "fire": "fire", "holy": "holy", "mag": "magical", "phys": "physical",
            "pois": "poison", "psi": "psionic", "unho": "unholy"})
        self.assertEqual(len(CS.DAMAGE_TYPES), 11)

    def test_statistics(self):
        self.assertEqual(list(CS.STATISTICS_SCALE),
                         ["str", "dex", "con", "sta", "int", "wis", "cha", "hpr", "spr", "epr"])


class EffectMessageTests(unittest.TestCase):
    STATS = {
        "str": ("You feel stronger.", "You feel weaker."),
        "dex": ("You feel agile.", "You feel slower."),
        "con": ("Your muscles swell.", "Your muscles shrink."),
        "sta": ("You feel more endurant.", "You feel a bit drained."),
        "int": ("Your brain feels like a sponge.", "You are a little confused."),
        "wis": ("You feel witty.", "You feel less witty."),
        "cha": ("You feel more charismatic.", "You seem less of a leader."),
        "hpr": ("Your heart beats an extra beat.", "Your heart skips a beat."),
        "spr": ("Your brain pulses.", "Your brain slows down."),
        "epr": ("You feel refreshed.", "You feel tired."),
        "height": ("Your body grows.", "Your body shrinks."),
        "weight": ("You feel heavier than air.", "You feel lighter than air."),
        "infravision": ("You no longer require light to see.", "You require light to see."),
    }
    RESISTS = {
        "acid": ("Your skin becomes resistant.", "Your skin becomes less resistant."),
        "asphyxiation": ("Your throat clears.", "Your throat clogs back up."),
        "cold": ("You feel warm.", "You feel less resist to cold."),
        "electric": ("You feel less conductive.", "You feel more conductive."),
        "fire": ("You feel cool.", "You feel less resistant to fire."),
        "holy": ("You feel closer to the good gods.", "You feel further from the good gods."),
        "magic": ("You feel arcane power.", "You feel a loss of arcane power."),
        "physical": ("You feel resistant.", "You feel less resistant."),
        "poison": ("You feel your internals strengthen.", "You feel your internals weaken."),
        "psionic": ("You feel your brain structure align.", "You feel your brain lose focus."),
        "shadow": ("You feel less afraid of the dark.", "You feel more afraid of the dark."),
        "unholy": ("You feel closer to the evil gods.", "You feel further from the evil gods."),
    }

    def test_counts(self):
        self.assertEqual(set(CS.STAT_EFFECT_MESSAGES), set(self.STATS))
        self.assertEqual(set(CS.RESISTANCE_EFFECT_MESSAGES), set(self.RESISTS))

    def test_every_stat_message(self):
        for key, (up, down) in self.STATS.items():
            self.assertEqual(CS.get_effect_message(key, True), up, key)
            self.assertEqual(CS.get_effect_message(key, False), down, key)

    def test_every_resistance_message(self):
        for key, (up, down) in self.RESISTS.items():
            self.assertEqual(CS.get_effect_message(key, True), up, key)
            self.assertEqual(CS.get_effect_message(key, False), down, key)

    def test_aliases(self):
        self.assertEqual(CS.get_effect_message("strength"), "You feel stronger.")
        self.assertEqual(CS.get_effect_message("pois", False), "You feel your internals weaken.")

    def test_full_pools(self):
        self.assertEqual(CS.get_effect_message("full_hps"), "You feel fully healed.")
        self.assertEqual(CS.get_effect_message("full sps"), "Your body glows with magical energy.")
        self.assertEqual(CS.get_effect_message("full_eps"), "You feel refreshed.")
        self.assertIsNone(CS.get_effect_message("luck"))


class LockTests(unittest.TestCase):
    def test_no_banned_text(self):
        for path in (MODULE_PATH, os.path.abspath(__file__)):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn(chr(0x2014), text, path)
            self.assertNotIn(chr(0x2013), text, path)
            self.assertNotIn("Ill" + "ium", text, path)
            self.assertNotIn("0.9" + " m", text, path)
            self.assertNotIn("islandsof" + "myth.org", text, path)
            self.assertNotIn("pou" + "nd", text.lower(), path)

    def test_pure_python(self):
        with open(MODULE_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("import even" + "nia", text)
        self.assertNotIn("from even" + "nia", text)


if __name__ == "__main__":
    unittest.main()
