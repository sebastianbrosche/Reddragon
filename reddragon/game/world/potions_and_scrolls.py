"""
Potions, scrolls, legendary over-cap elixirs and Wildchild racial training caps for HOLM.

Pure Python. No Evennia runtime import is needed, so this module can be unit
tested on its own and wired into commands later.

Three parts:

1. Racial training caps (RACIAL_TRAINING_CAPS). Skill max and spell max come
   straight from the offline Wildchild Islands of Myth race table
   (reference/silvanthalas/races/racetable.html, columns skm and spm) and the
   offline Hall of Races capture. HP and spell point regeneration come from the
   same table (columns hpr and the second spr) and are turned into multipliers.
   One design override: Sebastian (27 Dec 2026) remembers Mind Flayers training
   to 110 percent, so the Mind Flayer spell max is 110 instead of the table's
   100. The three quest-only super races have no published row, so their caps
   are HOLM estimates marked estimated=True.

2. Consumable catalogs (POTIONS_CATALOG, SCROLLS_CATALOG, LEGENDARY_ELIXIRS,
   ALL_CONSUMABLES). Healing and recovery potions, scrolls, and the legendary
   over-cap elixirs: Hell-Kissed Potion, Moon-Forged Draught and Archon Ichor.

3. Dynamic cooldown engine (ConsumableCooldownTracker). Potions, scrolls and
   legendary elixirs each run on their own cooldown lane, so carrying healing
   potions and healing scrolls gives a real rhythm. Buffs, gear, debuffs and
   curses shorten or lengthen cooldowns, inside a safe floor and ceiling.
"""

import copy
import re

try:
    from world import races as _races
except ImportError:  # pragma: no cover - direct import from the world folder
    import races as _races


# ---------------------------------------------------------------------------
# 1. Racial training caps
# ---------------------------------------------------------------------------

# Regeneration step (-4 to +4, Human = 0) to multiplier.
REGEN_STEP_MULT = {
    -4: 0.40,
    -3: 0.55,
    -2: 0.70,
    -1: 0.85,
    0: 1.00,
    1: 1.15,
    2: 1.35,
    3: 1.60,
    4: 2.00,
}

# Hard ceiling for any skill or spell after legendary over-cap breakthroughs.
LEGENDARY_HARD_CAP_PCT = 125
# Most over-cap bonus one character can stack on a single skill or spell.
MAX_OVERCAP_BONUS_PCT = 15

MINDFLAYER_SPELL_MAX_PCT = 110  # Sebastian design override (table lists 100).


def _caps(name, skill_max, spell_max, hp_regen_step, sp_regen_step, note,
          role, estimated=False, table_spell_max=None):
    return {
        "race": name,
        "skill_max_pct": int(skill_max),
        "spell_max_pct": int(spell_max),
        "table_spell_max_pct": int(table_spell_max if table_spell_max is not None else spell_max),
        "hp_regen_mult": REGEN_STEP_MULT[hp_regen_step],
        "mana_regen_mult": REGEN_STEP_MULT[sp_regen_step],
        "hp_regen_step": hp_regen_step,
        "mana_regen_step": sp_regen_step,
        "role": role,
        "note": note,
        "estimated": estimated,
    }


# race key (same keys as world.races.RACES) -> caps
# Single canonical runtime source of truth for racial training caps (imported by world.race_traits_full.FULL_RACE_TRAITS).
RACIAL_TRAINING_CAPS = {
    "cromagnon": _caps("Cromagnon", 90, 70, 0, -3,
                       "Dawn-age brute with a tough hide and a slow grasp of magic.", "bruiser"),
    "drow": _caps("Drow", 95, 100, -1, 3,
                  "Dark elf duelist whose spellcraft runs deep and recovers fast.", "caster"),
    "dwarf": _caps("Dwarf", 100, 85, 0, -1,
                   "Stout smith and warrior who masters every weapon skill but learns spells slowly.", "bruiser"),
    "elf": _caps("Elf", 95, 95, 0, 3,
                 "Graceful all-rounder with steady hands and quick spell recovery.", "balanced"),
    "ent": _caps("Ent", 90, 95, 0, 3,
                 "Slow, ancient tree shepherd with deep roots in nature magic.", "caster"),
    "faerie": _caps("Faerie", 95, 100, -1, 3,
                    "Tiny winged caster, frail in body and gifted in spellcraft.", "caster"),
    "gargoyle": _caps("Gargoyle", 90, 95, -2, 4,
                      "Living stone guardian, slow to mend but quick to refill its spells.", "caster"),
    "ettin": _caps("Ettin", 90, 30, 1, -3,
                   "Two-headed Frostmere giant, strong and clumsy.", "tank"),
    "giant": _caps("Giant", 95, 20, 2, -4,
                   "Mountain of muscle that soaks up blows and barely understands a spell.", "tank"),
    "gnome": _caps("Gnome", 85, 95, 0, 3,
                   "Wise little tinkerer, weak of arm and clever with magic.", "caster"),
    "goblin": _caps("Goblin", 95, 60, 0, -2,
                    "Quick clan fighter who trusts fists and blades over spells.", "martial"),
    "grorrark": _caps("Grorrark", 100, 80, 0, -3,
                      "Lion-blooded brawler with a full skill ceiling and modest magic.", "martial"),
    "halfelf": _caps("Halfelf", 95, 95, 0, 0,
                     "Balanced child of two peoples, even in skill and spell.", "balanced"),
    "hobbit": _caps("Hobbit", 100, 75, 0, -3,
                    "Nimble, brave folk hero who masters skills but rarely spells.", "martial"),
    "human": _caps("Human", 95, 95, 0, 0,
                   "Adaptable and even, able to master skills and spells alike.", "balanced"),
    "kobold": _caps("Kobold", 90, 75, 0, -3,
                    "Small pack scavenger, modest in skill and weaker in magic.", "martial"),
    "leprechaun": _caps("Leprechaun", 80, 90, -2, 2,
                        "Tiny trickster with a light touch for spells and a low skill ceiling.", "caster"),
    "lizardman": _caps("Lizardman", 95, 90, 0, 0,
                       "Savage swamp hunter, solid with weapons and fair with magic.", "martial"),
    "mindflayer": _caps("Mindflayer", 90, MINDFLAYER_SPELL_MAX_PCT, -2, 4,
                        "Frail, brilliant psionic horror with unmatched mana flow and the highest spell ceiling.",
                        "blaster", table_spell_max=100),
    "minotaur": _caps("Minotaur", 100, 50, 1, -4,
                      "Horned charger with a perfect skill ceiling and little patience for spells.", "tank"),
    "ogier": _caps("Ogier", 95, 60, 0, -3,
                   "Giant stonemason, strong and quick, with a weak gift for magic.", "bruiser"),
    "phoenix": _caps("Phoenix", 90, 95, -1, 3,
                     "Fire bird reborn from ash, a clever caster that fears the cold.", "caster"),
    "snakeman": _caps("Snakeman", 95, 100, -1, 4,
                      "Magic-born serpent caster, frail in body and rich in spell power.", "blaster"),
    "thrikhren": _caps("Thrikhren", 95, 95, -2, 3,
                       "Ancient mantis mage, sharp of claw and mind alike.", "caster"),
    "troll": _caps("Troll", 90, 10, 4, -4,
                   "Rubbery brute with the best regeneration alive and almost no magic at all.", "tank"),
    "vampire": _caps("Vampire", 95, 100, -1, 3,
                     "Night scholar, tough and clever, with deep spell reserves.", "caster"),
    "vinnipier": _caps("Vinnipier", 100, 80, 1, -1,
                       "Warlike elf offshoot, a master of blades and charms.", "martial"),
    "xorn": _caps("Xorn", 90, 25, 1, -3,
                  "Scaled stone dweller, hugely strong and hardly thinking.", "tank"),
    # Quest-only super races: no published Wildchild row, HOLM estimates.
    "celestial mage": _caps("Celestial Mage", 90, 105, -1, 4,
                            "Ascended starlight caster with a spell ceiling above mortal races.",
                            "blaster", estimated=True),
    "ghyrdon": _caps("Ghyrdon", 95, 90, 1, 1,
                     "Living tree-kin of the deep groves, hardy and calm.", "balanced", estimated=True),
    "gnoll": _caps("Gnoll", 100, 75, 1, -1,
                   "Hyena pack hunter, strong and quick, with modest magic.", "martial", estimated=True),
}

_EXTRA_ALIASES = {
    "dark elf": "drow",
    "darkelf": "drow",
    "halfling": "hobbit",
    "mind flayer": "mindflayer",
    "mind-flayer": "mindflayer",
    "illithid": "mindflayer",
    "high elf": "elf",
}


def normalize_race_key(race_key):
    """Return the canonical races.py key for a race name, or None."""
    t = " ".join(str(race_key or "").strip().lower().replace("_", " ").split())
    if not t:
        return None
    if t in _EXTRA_ALIASES:
        return _EXTRA_ALIASES[t]
    found = _races.find_race(t)
    if found:
        return found["name"].lower()
    compact = t.replace(" ", "").replace("-", "")
    for key in RACIAL_TRAINING_CAPS:
        if key.replace(" ", "") == compact:
            return key
    return None


def get_racial_caps(race_key):
    """Return a copy of the training caps for a race. Ghost uses the Human row."""
    t = " ".join(str(race_key or "").strip().lower().split())
    if t == "ghost":
        caps = copy.deepcopy(RACIAL_TRAINING_CAPS["human"])
        caps["race"] = "Ghost"
        caps["note"] = "Unformed spirit with the even Human ceilings until a race is chosen."
        return caps
    key = normalize_race_key(race_key)
    if key is None or key not in RACIAL_TRAINING_CAPS:
        raise KeyError("Unknown race: %r" % (race_key,))
    return copy.deepcopy(RACIAL_TRAINING_CAPS[key])


def _kind(kind):
    k = str(kind or "").strip().lower()
    if k in ("skill", "skills"):
        return "skill"
    if k in ("spell", "spells"):
        return "spell"
    raise ValueError("kind must be 'skill' or 'spell', got %r" % (kind,))


def compute_effective_cap(race_key, kind, overcap_bonus=0):
    """Racial max for skill or spell plus legendary over-cap bonus, hard capped."""
    caps = get_racial_caps(race_key)
    base = caps[_kind(kind) + "_max_pct"]
    bonus = max(0, int(overcap_bonus or 0))
    bonus = min(bonus, MAX_OVERCAP_BONUS_PCT)
    return min(base + bonus, max(base, LEGENDARY_HARD_CAP_PCT))


# ---------------------------------------------------------------------------
# 2. Consumable catalogs
# ---------------------------------------------------------------------------

LANE_POTION = "potion"
LANE_SCROLL = "scroll"
LANE_LEGENDARY = "legendary_elixir"
COOLDOWN_LANES = (LANE_POTION, LANE_SCROLL, LANE_LEGENDARY)


def _item(key, name, category, desc, weight_kg, cooldown_s, effects, copper, **extra):
    d = {
        "key": key,
        "name": name,
        "category": category,
        "lane": category,
        "desc": desc,
        "weight_kg": float(weight_kg),
        "base_cooldown_s": float(cooldown_s),
        "effects": effects,
        "copper_value": int(copper),
    }
    d.update(extra)
    return d


POTIONS_CATALOG = {
    "minor_healing_potion": _item(
        "minor_healing_potion", "Minor Healing Potion", LANE_POTION,
        "A thumb-sized vial of pale rose liquid that closes small cuts and takes the sting out of a bruise.",
        0.15, 12.0, {"heal_hp": 25}, 8),
    "lesser_healing_potion": _item(
        "lesser_healing_potion", "Lesser Healing Potion", LANE_POTION,
        "A small glass vial of clear crimson liquid, warm to the touch and quick to knit torn flesh.",
        0.20, 15.0, {"heal_hp": 60}, 20),
    "healing_potion": _item(
        "healing_potion", "Healing Potion", LANE_POTION,
        "A sturdy flask of deep red draught that smells of crushed yarrow and settles a bad wound in moments.",
        0.30, 18.0, {"heal_hp": 120}, 45),
    "greater_healing_potion": _item(
        "greater_healing_potion", "Greater Healing Potion", LANE_POTION,
        "A heavy bottle of ruby liquid that glows faintly, brewed for fighters who walk out of boss lairs bleeding.",
        0.40, 22.0, {"heal_hp": 260}, 110),
    "superior_healing_potion": _item(
        "superior_healing_potion", "Superior Healing Potion", LANE_POTION,
        "A crystal phial of bright scarlet elixir, thick as honey, that pulls a dying adventurer back from the edge.",
        0.45, 28.0, {"heal_hp": 520}, 280),
    "mana_draft": _item(
        "mana_draft", "Mana Draft", LANE_POTION,
        "A slim blue vial that tastes of cold rain and fills an emptied mind with fresh spell power.",
        0.20, 15.0, {"restore_mana": 50}, 22),
    "greater_mana_elixir": _item(
        "greater_mana_elixir", "Greater Mana Elixir", LANE_POTION,
        "A cobalt elixir swirling with silver threads, prized by blasters who burn through their reserves.",
        0.35, 24.0, {"restore_mana": 160}, 120),
    "stamina_tonic": _item(
        "stamina_tonic", "Stamina Tonic", LANE_POTION,
        "A bitter green tonic of marsh root that steadies shaking arms and brings breath back to tired lungs.",
        0.25, 15.0, {"restore_stamina": 80}, 18),
    "venombane_antidote": _item(
        "venombane_antidote", "Venombane Antidote", LANE_POTION,
        "A cloudy amber draught that burns the tongue and drives spider and serpent venom out of the blood.",
        0.20, 20.0, {"cure": ["poison", "venom"], "heal_hp": 10}, 30),
}

SCROLLS_CATALOG = {
    "scroll_of_mending": _item(
        "scroll_of_mending", "Scroll of Mending", LANE_SCROLL,
        "A strip of soft vellum inked with a gentle prayer that knits wounds when the words are read aloud.",
        0.05, 20.0, {"heal_hp": 70}, 25),
    "scroll_of_greater_healing": _item(
        "scroll_of_greater_healing", "Scroll of Greater Healing", LANE_SCROLL,
        "A wide sheet of blessed parchment whose gold letters flare with warm light and close deep wounds.",
        0.08, 30.0, {"heal_hp": 280}, 130),
    "scroll_of_cleansing": _item(
        "scroll_of_cleansing", "Scroll of Cleansing", LANE_SCROLL,
        "A pale scroll that smells of rain on stone and washes poison, curses and clinging sickness away.",
        0.05, 25.0, {"cure": ["poison", "venom", "curse", "disease"]}, 60),
    "scroll_of_restoration": _item(
        "scroll_of_restoration", "Scroll of Restoration", LANE_SCROLL,
        "A silver-edged scroll that restores body, mind and breath together in one steady surge.",
        0.08, 35.0, {"heal_hp": 150, "restore_mana": 80, "restore_stamina": 60}, 160),
    "scroll_of_valenholm_recall": _item(
        "scroll_of_valenholm_recall", "Scroll of Valenholm Recall", LANE_SCROLL,
        "A travel scroll marked with the seal of Valenholm that folds the road and sets the reader safely in the city.",
        0.05, 60.0, {"recall": "Valenholm"}, 90),
    "scroll_of_stone_ward": _item(
        "scroll_of_stone_ward", "Scroll of Stone Ward", LANE_SCROLL,
        "A grey scroll that hardens the reader's skin like granite for a short while.",
        0.06, 45.0, {"buff": "stone_ward", "damage_reduction_pct": 20, "duration_s": 60.0}, 75),
}

LEGENDARY_ELIXIRS = {
    "hell_kissed_elixir": _item(
        "hell_kissed_elixir", "Hell-Kissed Potion", LANE_LEGENDARY,
        "A black glass flask veined with ember light, said to be cooled in the rivers of Hell. "
        "It burns a chosen skill or spell past the limit your race was born with.",
        0.50, 240.0,
        {"overcap_pct": 10, "overcap_kind": "chosen", "duration": "permanent"},
        5000, legendary=True, needs_target=True),
    "moon_forged_draught": _item(
        "moon_forged_draught", "Moon-Forged Draught", LANE_LEGENDARY,
        "A silver draught distilled under all Three Moons that teaches the hands a grace beyond their racial limit.",
        0.40, 240.0,
        {"overcap_pct": 5, "overcap_kind": "skill", "duration": "until_reboot"},
        3000, legendary=True, needs_target=True),
    "archon_ichor": _item(
        "archon_ichor", "Archon Ichor", LANE_LEGENDARY,
        "A drop of luminous ichor from a fallen sky archon that widens a spell beyond its racial ceiling "
        "and floods the drinker with a brief surge of mana.",
        0.40, 240.0,
        {"overcap_pct": 5, "overcap_kind": "spell", "duration": "until_reboot",
         "mana_surge_mult": 2.0, "mana_surge_s": 120.0},
        3200, legendary=True, needs_target=True),
}

ALL_CONSUMABLES = {}
ALL_CONSUMABLES.update(POTIONS_CATALOG)
ALL_CONSUMABLES.update(SCROLLS_CATALOG)
ALL_CONSUMABLES.update(LEGENDARY_ELIXIRS)

_ITEM_ALIASES = {
    "hell kissed potion": "hell_kissed_elixir",
    "hell-kissed potion": "hell_kissed_elixir",
    "hell kissed elixir": "hell_kissed_elixir",
    "moon forged draught": "moon_forged_draught",
    "antidote": "venombane_antidote",
    "recall scroll": "scroll_of_valenholm_recall",
}


def find_consumable(item_key):
    """Resolve an item key, name or common alias to a catalog entry, or None."""
    t = " ".join(str(item_key or "").strip().lower().split())
    if not t:
        return None
    k = t.replace(" ", "_").replace("-", "_")
    if k in ALL_CONSUMABLES:
        return ALL_CONSUMABLES[k]
    if t in _ITEM_ALIASES:
        return ALL_CONSUMABLES[_ITEM_ALIASES[t]]
    hits = [v for v in ALL_CONSUMABLES.values() if v["name"].lower() == t]
    if len(hits) == 1:
        return hits[0]
    hits = [v for kk, v in ALL_CONSUMABLES.items()
            if kk.startswith(k) or v["name"].lower().startswith(t)]
    if len(hits) == 1:
        return hits[0]
    return None


# ---------------------------------------------------------------------------
# 3. Dynamic cooldown engine
# ---------------------------------------------------------------------------

COOLDOWN_FLOOR_S = 3.0
COOLDOWN_CEILING_S = 300.0


class CooldownModifier:
    """A temporary or lasting change to consumable cooldowns.

    pct is negative to shorten (buffs, gear) and positive to lengthen
    (debuffs, curses). lanes limits which lanes it touches; None means all.
    expires_at is an absolute time, or None for as long as it is equipped.
    """

    def __init__(self, key, pct, lanes=None, expires_at=None, label=None):
        self.key = key
        self.pct = float(pct)
        if lanes is None:
            self.lanes = None
        else:
            if isinstance(lanes, str):
                lanes = (lanes,)
            for lane in lanes:
                if lane not in COOLDOWN_LANES:
                    raise ValueError("Unknown cooldown lane: %r" % (lane,))
            self.lanes = tuple(lanes)
        self.expires_at = expires_at
        self.label = label or key.replace("_", " ")

    def active(self, now):
        return self.expires_at is None or now < self.expires_at

    def applies_to(self, lane, now):
        return self.active(now) and (self.lanes is None or lane in self.lanes)

    def __repr__(self):
        return "CooldownModifier(%r, %+g%%)" % (self.key, self.pct)


KNOWN_MODIFIERS = {
    "alchemist_satchel": CooldownModifier("alchemist_satchel", -20, lanes=(LANE_POTION, LANE_LEGENDARY),
                                         label="Alchemist satchel"),
    "quick_hands_buff": CooldownModifier("quick_hands_buff", -15, label="Quick hands"),
    "scribe_focus_buff": CooldownModifier("scribe_focus_buff", -20, lanes=(LANE_SCROLL,), label="Scribe focus"),
    "frost_chill_debuff": CooldownModifier("frost_chill_debuff", +30, label="Frost chill"),
    "potion_sickness": CooldownModifier("potion_sickness", +40, lanes=(LANE_POTION, LANE_LEGENDARY),
                                       label="Potion sickness"),
    "boss_ward_suppression": CooldownModifier("boss_ward_suppression", +50, label="Boss ward suppression"),
    "curse_of_slow_blood": CooldownModifier("curse_of_slow_blood", +25, label="Curse of slow blood"),
}


def make_modifier(key, now=None, duration_s=None, pct=None, lanes=None):
    """Build a fresh modifier from KNOWN_MODIFIERS, optionally timed."""
    if key not in KNOWN_MODIFIERS:
        if pct is None:
            raise KeyError("Unknown cooldown modifier: %r" % (key,))
        base = CooldownModifier(key, pct, lanes=lanes)
    else:
        base = KNOWN_MODIFIERS[key]
    expires = None
    if duration_s is not None:
        if now is None:
            raise ValueError("now is required when duration_s is given")
        expires = float(now) + float(duration_s)
    return CooldownModifier(base.key, base.pct if pct is None else pct,
                            lanes=base.lanes if lanes is None else lanes,
                            expires_at=expires, label=base.label)


class ConsumableCooldownTracker:
    """Tracks one cooldown per lane and the modifiers acting on them."""

    def __init__(self):
        self.ready_at = {lane: 0.0 for lane in COOLDOWN_LANES}
        self.modifiers = []

    def add_modifier(self, modifier):
        self.modifiers = [m for m in self.modifiers if m.key != modifier.key]
        self.modifiers.append(modifier)
        return modifier

    def remove_modifier(self, key):
        before = len(self.modifiers)
        self.modifiers = [m for m in self.modifiers if m.key != key]
        return len(self.modifiers) != before

    def prune(self, now):
        self.modifiers = [m for m in self.modifiers if m.active(now)]

    def total_pct(self, lane, now):
        return sum(m.pct for m in self.modifiers if m.applies_to(lane, now))

    def effective_cooldown(self, lane, base_cooldown_s, now):
        if lane not in COOLDOWN_LANES:
            raise ValueError("Unknown cooldown lane: %r" % (lane,))
        raw = float(base_cooldown_s) * (1.0 + self.total_pct(lane, now) / 100.0)
        # Legendary elixirs keep a long rhythm, but never longer than the ceiling.
        ceiling = COOLDOWN_CEILING_S
        floor = COOLDOWN_FLOOR_S
        return round(min(max(raw, floor), ceiling), 2)

    def remaining(self, lane, now):
        return round(max(0.0, self.ready_at.get(lane, 0.0) - float(now)), 2)

    def is_ready(self, lane, now):
        return self.remaining(lane, now) <= 0.0

    def start(self, lane, cooldown_s, now):
        self.ready_at[lane] = float(now) + float(cooldown_s)

    def status_lines(self, now):
        names = {LANE_POTION: "Potions", LANE_SCROLL: "Scrolls", LANE_LEGENDARY: "Legendary elixirs"}
        lines = []
        for lane in COOLDOWN_LANES:
            rem = self.remaining(lane, now)
            pct = self.total_pct(lane, now)
            state = "ready" if rem <= 0 else "ready in %.1f s" % rem
            mod = "" if pct == 0 else " (modifiers %+g%%)" % pct
            lines.append("%s: %s%s" % (names[lane], state, mod))
        return lines


# ---------------------------------------------------------------------------
# Using a consumable
# ---------------------------------------------------------------------------

def _pool(state, cur, mx, amount):
    before = state.get(cur, 0)
    top = state.get(mx, before)
    after = min(top, before + amount)
    state[cur] = after
    return after - before


def _target_kind(state, target, forced):
    skills = state.setdefault("skills", {})
    spells = state.setdefault("spells", {})
    if forced in ("skill", "spell"):
        return forced
    in_sk = target in skills
    in_sp = target in spells
    if in_sk and not in_sp:
        return "skill"
    if in_sp and not in_sk:
        return "spell"
    hint = state.get("target_kinds", {}).get(target)
    if hint in ("skill", "spell"):
        return hint
    if in_sk and in_sp:
        return None  # ambiguous
    return "skill"


def _apply_overcap(item, state, target_skill, target_kind):
    eff = item["effects"]
    if not target_skill:
        return False, "Name the skill or spell to break its limit, for example: quaff %s <skill>." % item["name"].lower(), {}
    target = " ".join(str(target_skill).strip().lower().split())
    forced = eff.get("overcap_kind")
    kind = _target_kind(state, target, None if forced == "chosen" else forced)
    if kind is None:
        return False, "%s is both a skill and a spell. Say which one you mean." % target, {}
    race = state.get("race", "human")
    racial = get_racial_caps(race)[kind + "_max_pct"]
    overcaps = state.setdefault("overcaps", {}).setdefault(kind, {})
    durations = state.setdefault("overcap_durations", {}).setdefault(kind, {})
    old_bonus = int(overcaps.get(target, 0))
    old_cap = compute_effective_cap(race, kind, old_bonus)
    add = int(eff["overcap_pct"])
    new_bonus = min(old_bonus + add, MAX_OVERCAP_BONUS_PCT)
    new_cap = compute_effective_cap(race, kind, new_bonus)
    if new_cap <= old_cap:
        return False, "Your %s is already at the legendary limit of %d%%." % (target, old_cap), {}
    overcaps[target] = new_bonus
    if eff.get("duration") == "permanent" or durations.get(target) == "permanent":
        durations[target] = "permanent"
    else:
        durations[target] = eff.get("duration", "until_reboot")
    book = state.setdefault("skills" if kind == "skill" else "spells", {})
    before = int(book.get(target, 0))
    gained = new_cap - old_cap
    after = min(before + gained, new_cap)
    if before >= old_cap:
        after = new_cap if before + gained >= new_cap else before + gained
    book[target] = max(before, after)
    info = {
        "target": target,
        "kind": kind,
        "racial_cap_pct": racial,
        "old_cap_pct": old_cap,
        "new_cap_pct": new_cap,
        "value_before_pct": before,
        "value_after_pct": book[target],
        "overcap_bonus_pct": new_bonus,
        "duration": durations[target],
    }
    lasts = "The breakthrough is permanent." if durations[target] == "permanent" else "The breakthrough lasts until the next reboot."
    line = ("You drink the %s and fire races through your veins. Your %s breaks past its racial limit of %d%%: "
            "the ceiling rises to %d%% and your mastery climbs from %d%% to %d%%. %s") % (
        item["name"], target, racial, new_cap, before, book[target], lasts)
    return True, line, info


def use_consumable(item_key, tracker, player_state, now, target_skill=None, target_kind=None):
    """Use a potion, scroll or legendary elixir.

    Returns a dict with ok, reason, item, lane, cooldown_s, ready_in_s,
    applied, and message (a MUD prose line).
    """
    now = float(now)
    item = find_consumable(item_key)
    result = {"ok": False, "reason": None, "item": None, "lane": None, "cooldown_s": 0.0,
              "ready_in_s": 0.0, "applied": {}, "message": ""}
    if item is None:
        result["reason"] = "unknown_item"
        result["message"] = "You have no such potion or scroll."
        return result
    lane = item["lane"]
    result["item"] = item["key"]
    result["lane"] = lane
    tracker.prune(now)
    rem = tracker.remaining(lane, now)
    if rem > 0:
        lane_word = {LANE_POTION: "stomach is still settling from your last potion",
                     LANE_SCROLL: "voice is still hoarse from your last scroll",
                     LANE_LEGENDARY: "blood is still burning from the last legendary elixir"}[lane]
        result["reason"] = "cooldown"
        result["ready_in_s"] = rem
        result["message"] = "Your %s. Wait %.1f s." % (lane_word, rem)
        return result

    eff = item["effects"]
    applied = {}
    if item.get("needs_target"):
        if target_kind and target_skill:
            player_state.setdefault("target_kinds", {})[" ".join(str(target_skill).lower().split())] = target_kind
        ok, line, info = _apply_overcap(item, player_state, target_skill, target_kind)
        if not ok:
            result["reason"] = "needs_target" if not target_skill else "no_effect"
            result["message"] = line
            return result
        applied["overcap"] = info
        if "mana_surge_mult" in eff:
            player_state.setdefault("buffs", {})["mana_surge"] = {
                "mult": eff["mana_surge_mult"], "until": now + eff["mana_surge_s"]}
            applied["mana_surge"] = {"mult": eff["mana_surge_mult"], "duration_s": eff["mana_surge_s"]}
            line += " Mana surges through you for %d s." % int(eff["mana_surge_s"])
        message = line
    else:
        parts = []
        if "heal_hp" in eff:
            healed = _pool(player_state, "hp", "max_hp", eff["heal_hp"])
            applied["healed_hp"] = healed
            parts.append("restoring %d health" % healed)
        if "restore_mana" in eff:
            got = _pool(player_state, "mana", "max_mana", eff["restore_mana"])
            applied["restored_mana"] = got
            parts.append("restoring %d mana" % got)
        if "restore_stamina" in eff:
            got = _pool(player_state, "stamina", "max_stamina", eff["restore_stamina"])
            applied["restored_stamina"] = got
            parts.append("restoring %d stamina" % got)
        if "cure" in eff:
            conds = player_state.setdefault("conditions", [])
            cured = [c for c in conds if c in eff["cure"]]
            player_state["conditions"] = [c for c in conds if c not in eff["cure"]]
            applied["cured"] = cured
            parts.append("cleansing " + (", ".join(cured) if cured else "nothing harmful"))
        if "buff" in eff:
            player_state.setdefault("buffs", {})[eff["buff"]] = {
                "damage_reduction_pct": eff.get("damage_reduction_pct", 0),
                "until": now + eff.get("duration_s", 0)}
            applied["buff"] = eff["buff"]
            parts.append("hardening your skin like granite for %d s" % int(eff.get("duration_s", 0)))
        if "recall" in eff:
            if player_state.get("in_combat"):
                result["reason"] = "in_combat"
                result["message"] = "You cannot read the %s while fighting." % item["name"]
                return result
            player_state["location"] = eff["recall"]
            applied["recall"] = eff["recall"]
            parts.append("carrying you safely to %s" % eff["recall"])
        verb = "drink" if lane == LANE_POTION else "read"
        subject = "You drink the %s" % item["name"] if verb == "drink" else "You read the %s aloud" % item["name"]
        message = subject + (", " + ", ".join(parts) if parts else "") + "."

    cd = tracker.effective_cooldown(lane, item["base_cooldown_s"], now)
    tracker.start(lane, cd, now)
    result.update(ok=True, reason="used", cooldown_s=cd, ready_in_s=cd, applied=applied, message=message)
    return result


def expire_reboot_overcaps(player_state):
    """Call on the daily reboot: drop until_reboot breakthroughs and clamp values."""
    dropped = []
    durations = player_state.get("overcap_durations", {})
    for kind in ("skill", "spell"):
        book = player_state.get("skills" if kind == "skill" else "spells", {})
        overcaps = player_state.get("overcaps", {}).get(kind, {})
        for target in list(overcaps):
            if durations.get(kind, {}).get(target) == "until_reboot":
                del overcaps[target]
                durations.get(kind, {}).pop(target, None)
                racial = get_racial_caps(player_state.get("race", "human"))[kind + "_max_pct"]
                if target in book and book[target] > racial:
                    book[target] = racial
                dropped.append((kind, target))
    return dropped


def format_racial_caps_line(race_key):
    c = get_racial_caps(race_key)
    return "%s: skills up to %d%%, spells up to %d%%. %s" % (
        c["race"], c["skill_max_pct"], c["spell_max_pct"], c["note"])


_DASH_RE = re.compile("[\u2013\u2014]")


def contains_banned_dash(text):
    return bool(_DASH_RE.search(text or ""))
