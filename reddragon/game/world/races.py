"""
Races, the Ghost start, and D&D style stat rolling for HOLM.

Every brand-new character starts as a Ghost: neutral baseline 10 in every
stat (STR, DEX, CON, INT, WIS, CHA). A Ghost can explore, kill monsters and
earn experience right away, without picking a name or a race first.

The playable races are adapted from the public offline archives of
Wildchild's Islands of Myth race table and race poster (see
reference/wildchild_races_mapping.md). Each Islands of Myth stat modifier
(-4 to +4) becomes one point on the baseline of 10, so a Troll (STR +4)
has a STR baseline of 14, exactly as Sebastian described.

Picking a race rolls every stat independently from -45% to +45% around that
race's baseline. The player may roll again as often as they like, then
accept the roll they want.
"""

import random

STATS = ["STR", "DEX", "CON", "STA", "INT", "WIS", "CHA"]
STAT_NAMES = {
    "STR": "Strength",
    "DEX": "Dexterity",
    "CON": "Constitution",
    "STA": "Stamina",
    "INT": "Intelligence",
    "WIS": "Wisdom",
    "CHA": "Charisma",
}

# Canonical DaranMadrox racial skill/spell learning cost multipliers (percent).
# Format: race_lower -> (skill_pct, spell_pct)
RACIAL_LEARNING_COSTS = {
    "cromagnon": (68, 84),
    "drow": (84, 80),
    "dwarf": (72, 92),
    "elf": (96, 80),
    "ent": (104, 80),
    "faerie": (88, 72),
    "gargoyle": (80, 72),
    "giant": (100, 160),
    "gnome": (84, 80),
    "goblin": (80, 128),
    "grorrark": (76, 128),
    "halfelf": (84, 76),
    "half-elf": (84, 76),
    "hobbit": (76, 96),
    "human": (80, 80),
    "kobold": (80, 84),
    "leprechaun": (84, 72),
    "lizardman": (88, 96),
    "mindflayer": (112, 72),
    "minotaur": (80, 120),
    "ogier": (92, 112),
    "phoenix": (92, 76),
    "snakeman": (96, 72),
    "thrikhren": (88, 80),
    "troll": (104, 160),
    "vampire": (88, 80),
    "vinnipier": (80, 80),
    "xorn": (88, 160),
    "celestial mage": (100, 100),
    "archangel": (100, 100),
    "archdemon": (100, 100),
    "ghyrdon": (88, 100),
    "gnoll": (92, 108),
}
NORMAL = 10          # baseline of a Ghost, and "normal" for the +/- % readout
ROLL_SPREAD = 45     # each stat rolls between -45% and +45% of the race baseline
UNCHOSEN = "Unchosen"
LEGACY_GHOST = "Ghost"
GHOST = UNCHOSEN

HP_PER_CON = 3       # max HP change per point of CON away from 10
SP_PER_MIND = 2      # max SP change per point of average INT/WIS away from 10

# Guild columns of the Islands of Myth race poster, mapped to HOLM guilds.
POSTER_GUILDS = [
    "Ironbound", "Ashen Fist", "Grovekeeper", "Sylvan Warden", "Shapeshifter",
    "Dawnweaver", "Inquisitor of Dusk", "Gilded Troupe", "Stormbinder",
    "Arcane Evoker", "Aegisweaver", "Coven of Mind", "Ossuary", "Nightblade",
]


# Carnivorous, bestial, monstrous, feral, or undead blood-feeding races that can eat raw corpses.
CORPSE_EATING_RACES = {
    "goblin",
    "grorrark",
    "kobold",
    "lizardman",
    "mindflayer",
    "thrikhren",
    "troll",
    "gnoll",
    "vampire",
    "snakeman",
    "minotaur",
    "gargoyle",
    "xorn",
}


def _race(name, iom, mods, poster, traits, special, quest_only=False, unlock_hint="", estimated=False, can_eat_corpse=None):
    mods = dict(mods or {})
    if "STA" not in mods:
        # Derive canonical physical Stamina modifier from CON/DEX profile when omitted.
        con_m = int(mods.get("CON", 0))
        dex_m = int(mods.get("DEX", 0))
        mods["STA"] = int(round((con_m * 0.7) + (dex_m * 0.3)))
    base = {s: NORMAL + int(mods.get(s, 0)) for s in STATS}
    fits = [g for g, score in zip(POSTER_GUILDS, poster) if score >= 4]
    good = [g for g, score in zip(POSTER_GUILDS, poster) if score == 3]
    if can_eat_corpse is None:
        eat_corpse = bool(iom.get("corpses", False)) or (name.lower() in CORPSE_EATING_RACES)
    else:
        eat_corpse = bool(can_eat_corpse)
    return {
        "name": name,
        "iom": iom,
        "can_eat_corpse": eat_corpse,
        "stats": base,
        "poster": dict(zip(POSTER_GUILDS, poster)),
        "best_guilds": fits,
        "good_guilds": good,
        "traits": traits,
        "special": special,
        "quest_only": quest_only,
        "unlock_hint": unlock_hint,
        "estimated": estimated,
    }


# mods are Islands of Myth modifiers relative to Human (0). Baseline = 10 + mod.
RACES = {}
for _r in [
    _race("Cromagnon", {"exp": 106, "dark": False, "corpses": False},
          {"STR": 1, "WIS": -3, "INT": -3, "CON": 1, "CHA": -1},
          [4, 3, 1, 2, 2, 1, 1, 2, 1, 1, 1, 1, 1, 2],
          "Living relics from the dawn of humanity. Strong and tough, with almost no gift for magic, and extremely resistant to physical harm.",
          "Beats a foe senseless, stunning it and dealing physical damage."),
    _race("Drow", {"exp": 82, "dark": True, "corpses": False},
          {"STR": 1, "WIS": 2, "INT": 1, "DEX": 2, "STA": 0, "CHA": 3},
          [2, 2, 4, 3, 3, 4, 4, 4, 3, 3, 4, 3, 3, 4],
          "Dark elves of the Underworld, feared for spellcraft and ruthless precision. Graceful, wise and fascinating, but they only heal in dark places.",
          "Sometimes casts a spell instantly."),
    _race("Dwarf", {"exp": 86, "dark": True, "corpses": False},
          {"STR": 2, "WIS": 1, "INT": -2, "DEX": 1, "CON": 2, "CHA": 0},
          [3, 3, 2, 4, 4, 2, 2, 3, 1, 1, 2, 1, 1, 3],
          "Small, heavy-set and bearded. Strong in battle and the finest weaponsmiths, hardy and very resistant to poison, but poor at magic.",
          "Sometimes finds gold or gems lying in a room."),
    _race("Elf", {"exp": 93, "dark": True, "corpses": False},
          {"STR": 0, "WIS": 3, "INT": 0, "DEX": 1, "CON": 0, "CHA": 3},
          [2, 2, 4, 2, 4, 4, 4, 4, 2, 2, 4, 2, 2, 4],
          "Slender, graceful and nearly ageless. Wise and fascinating, at home with nature and holy magic.",
          "Sometimes casts a spell instantly."),
    _race("Ent", {"exp": 88, "dark": True, "corpses": False},
          {"STR": 1, "WIS": 4, "INT": 0, "DEX": -4, "CON": 2, "STA": 2, "CHA": 2},
          [2, 1, 4, 1, 3, 4, 4, 1, 3, 3, 4, 3, 3, 1],
          "Ancient tree shepherds of the forests. Deeply wise and sturdy, but very slow, and extremely vulnerable to fire.",
          "Draws nourishment from sunlight, like eating food."),
    _race("Faerie", {"exp": 95, "dark": True, "corpses": False},
          {"STR": -3, "WIS": 3, "INT": 1, "DEX": 3, "CON": -2, "CHA": 2},
          [1, 1, 4, 1, 2, 4, 4, 3, 3, 3, 4, 3, 3, 3],
          "Tiny mystical winged folk. Frail and weak, but nimble, wise and quick to learn spells. Can fly.",
          "Sometimes gives a small heal to party companions in the room."),
    _race("Gargoyle", {"exp": 88, "dark": True, "corpses": False},
          {"STR": 0, "WIS": 0, "INT": 3, "DEX": -2, "CON": 1, "CHA": -1},
          [1, 1, 2, 1, 2, 2, 2, 1, 4, 4, 2, 4, 4, 1],
          "Living stone statues made to guard holy places. Clever and stony, resistant to physical harm, but clumsy.",
          "Makes a hideous face at an evil foe and stuns it."),
    _race("Giant", {"exp": 85, "dark": False, "corpses": False},
          {"STR": 4, "WIS": -4, "INT": -3, "DEX": 0, "CON": 4, "CHA": -1},
          [4, 3, 1, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2],
          "Huge humanoids of tremendous strength who soak up damage. Natural tanks, but not very bright and almost unable to use magic.",
          "A shouted war cry breaks a stun."),
    _race("Gnome", {"exp": 104, "dark": True, "corpses": False},
          {"STR": -2, "WIS": 4, "INT": 0, "DEX": 0, "CON": -1, "CHA": 0},
          [1, 1, 4, 1, 2, 4, 4, 1, 2, 2, 4, 2, 2, 1],
          "Small cousins of the dwarves, helpful tinkerers. Very wise and magically gifted, but weak of arm.",
          "Sometimes casts a minor protection spell on itself."),
    _race("Goblin", {"exp": 102, "dark": True, "corpses": True},
          {"STR": 0, "WIS": -1, "INT": -1, "DEX": 2, "CON": 0, "CHA": -1},
          [2, 4, 1, 2, 2, 1, 1, 2, 1, 1, 1, 1, 1, 2],
          "Mischievous little clan folk. Clever and quick, good at unarmed fighting, weak with magic.",
          "Sometimes deals extra physical damage."),
    _race("Grorrark", {"exp": 86, "dark": True, "corpses": True},
          {"STR": 2, "WIS": -2, "INT": -2, "DEX": 3, "CON": 2, "CHA": 0},
          [3, 4, 1, 2, 3, 1, 1, 3, 1, 1, 1, 1, 1, 3],
          "Lion-blooded beast folk with human reason. Fierce, strong and agile, resistant to cold but extremely vulnerable to fire.",
          "A roar stuns a foe or sends it fleeing."),
    _race("Halfelf", {"exp": 88, "dark": True, "corpses": False},
          {"STR": 2, "WIS": 1, "INT": 0, "DEX": 2, "CON": 1, "CHA": 2},
          [3, 3, 2, 4, 4, 2, 2, 3, 2, 2, 3, 2, 2, 3],
          "Children of humans and elves. Keep the human all-round ability with some elven wisdom and grace.",
          "Sometimes casts a spell instantly or earns double experience."),
    _race("Hobbit", {"exp": 99, "dark": False, "corpses": False},
          {"STR": -1, "WIS": -1, "INT": 0, "DEX": 4, "CON": 1, "CHA": 0},
          [2, 4, 1, 2, 3, 1, 1, 3, 1, 1, 1, 1, 1, 3],
          "Small, cheerful and polite folk whose courage is fierce. Extremely nimble, resistant to poison.",
          "Gains dexterity while well fed."),
    _race("Human", {"exp": 100, "dark": False, "corpses": False},
          {},
          [3, 3, 3, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3],
          "The most common and most adaptable race. Balanced in every stat, able to master skills and spells equally.",
          "Sometimes earns double experience for a kill."),
    _race("Kobold", {"exp": 130, "dark": True, "corpses": True},
          {"STR": -3, "WIS": -2, "INT": -2, "DEX": 1, "CON": -3, "CHA": -3},
          [2, 2, 1, 2, 2, 1, 1, 2, 1, 1, 1, 1, 1, 2],
          "Small dog-like tribal humanoids. Weak alone, strong in numbers, and vulnerable to many kinds of harm.",
          "Can flee a room with no penalty."),
    _race("Leprechaun", {"exp": 128, "dark": False, "corpses": False},
          {"STR": -4, "WIS": 0, "INT": 1, "DEX": 1, "CON": -3, "CHA": 1},
          [1, 1, 2, 1, 2, 2, 2, 1, 2, 2, 2, 2, 2, 1],
          "Tiny, playful and mischievous. Nimble with a quick mind for magic, but very weak.",
          "Sometimes teleports away from a blow."),
    _race("Lizardman", {"exp": 87, "dark": False, "corpses": True},
          {"STR": 1, "WIS": 1, "INT": -1, "DEX": 2, "CON": 1, "CHA": 2},
          [3, 3, 2, 4, 4, 2, 2, 4, 1, 1, 2, 1, 1, 4],
          "Savage, semi-aquatic reptilian humanoids. Strong, agile and sturdy, suited to the wild and to stealth.",
          "Regenerates faster after going near water."),
    _race("Mindflayer", {"exp": 87, "dark": True, "corpses": True},
          {"STR": -2, "WIS": 4, "INT": 4, "DEX": -1, "CON": -2, "CHA": -3},
          [1, 1, 4, 1, 2, 4, 4, 1, 4, 4, 4, 4, 4, 1],
          "Tentacled horrors of the Underworld with evil genius unmatched. Brilliant and wise, frail and repulsive.",
          "Sometimes tortures a foe's mind for psionic damage."),
    _race("Minotaur", {"exp": 92, "dark": False, "corpses": False},
          {"STR": 3, "WIS": -3, "INT": -3, "DEX": 2, "CON": 3, "STA": 3, "CHA": -1},
          [4, 3, 1, 2, 2, 1, 1, 2, 1, 1, 1, 1, 1, 2],
          "Huge bull-headed humanoids with horns, hooves and thick skin. Strong and tough, but simple-minded.",
          "Sometimes charges and gores a foe."),
    _race("Ogier", {"exp": 85, "dark": True, "corpses": False},
          {"STR": 2, "WIS": -2, "INT": -3, "DEX": 4, "CON": 3, "CHA": 0},
          [3, 4, 1, 2, 3, 1, 1, 3, 1, 1, 1, 1, 1, 3],
          "Giant expert stonemasons. Strong, tough and surprisingly quick for their size, weak at magic.",
          "Repairs its own stone and metal equipment."),
    _race("Phoenix", {"exp": 100, "dark": True, "corpses": False},
          {"STR": -1, "WIS": 0, "INT": 2, "DEX": 0, "CON": -1, "CHA": 2},
          [2, 2, 3, 2, 3, 3, 3, 2, 4, 4, 2, 4, 4, 2],
          "Legendary birds of fire that return from beyond the grave. Clever casters, extremely resistant to fire and vulnerable to cold. Can fly.",
          "Sometimes bursts into flame and burns a foe."),
    _race("Snakeman", {"exp": 96, "dark": True, "corpses": False},
          {"STR": -2, "WIS": 0, "INT": 4, "DEX": 0, "CON": -2, "CHA": -2},
          [1, 1, 2, 1, 3, 2, 2, 1, 4, 4, 2, 4, 4, 1],
          "Cold-blooded reptilian humanoids created by magic. Brilliant spellcasters, resistant to poison, frail in body.",
          "Fully regenerates at sunrise in sunlight."),
    _race("Thrikhren", {"exp": 85, "dark": True, "corpses": True},
          {"STR": -1, "WIS": 1, "INT": 4, "DEX": 1, "CON": 0, "CHA": 0},
          [2, 2, 3, 2, 3, 3, 3, 2, 4, 4, 3, 4, 4, 2],
          "Ancient mantis warriors, highly intelligent insectoids and some of the finest mages, with strong shells and sharp claws.",
          "Gains constitution for a while after eating a corpse."),
    _race("Troll", {"exp": 87, "dark": True, "corpses": True},
          {"STR": 4, "WIS": -4, "INT": -4, "DEX": 0, "CON": 4, "CHA": -2},
          [4, 3, 1, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2],
          "Tall, huge humanoids with rubbery green skin. Tremendous strength and constitution, and the best regeneration of any race, but very stupid with almost no gift for magic.",
          "Sometimes regenerates madly."),
    _race("Vampire", {"exp": 80, "dark": True, "corpses": False},
          {"STR": 0, "WIS": 2, "INT": 4, "DEX": 0, "CON": 2, "CHA": -1},
          [2, 2, 3, 3, 4, 3, 3, 2, 4, 4, 3, 4, 4, 2],
          "Pale, mysterious night folk with pointed ears. Clever, wise and tough, but they only heal in dark places and are very vulnerable to holy power.",
          "Sometimes bites a foe and leaves a bleeding wound."),
    _race("Vinnipier", {"exp": 94, "dark": False, "corpses": False},
          {"STR": 2, "WIS": -1, "INT": -1, "DEX": 3, "CON": 0, "CHA": 3},
          [3, 4, 1, 3, 3, 1, 1, 4, 1, 1, 1, 1, 1, 4],
          "A warlike offshoot of the elves. Strong, agile and fascinating, and very resistant to magic.",
          "Sometimes charms coins out of players in the room."),
    _race("Xorn", {"exp": 92, "dark": True, "corpses": False},
          {"STR": 4, "WIS": -3, "INT": -3, "DEX": 1, "CON": 2, "CHA": -2},
          [4, 3, 1, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2],
          "Wide, hulking beasts with thick green scales. Incredibly strong and resistant to fire, cold and physical harm, but hardly thinking.",
          "Can dig through stone back to the Adventurers' Guild."),
    # The three quest-unlocked super races. The archives list them and their
    # specials, but publish no stat row, so these baselines are HOLM estimates.
    _race("Celestial Mage", {"exp": 100, "dark": False, "corpses": False},
          {"STR": -1, "WIS": 3, "INT": 4, "DEX": 1, "CON": -1, "CHA": 3},
          [1, 1, 3, 2, 3, 4, 3, 2, 4, 4, 4, 4, 3, 2],
          "A rare ascended being of starlight, walking the line between Archangel and Archdemon. Brilliant at every kind of magic.",
          "Stuns foes or drains their spell points.",
          quest_only=True, estimated=True,
          unlock_hint="Earned by a rare quest that grants a vial of celestial essence."),
    _race("Ghyrdon", {"exp": 88, "dark": True, "corpses": False},
          {"STR": 2, "WIS": 3, "INT": 0, "DEX": -1, "CON": 3, "CHA": 1},
          [3, 2, 4, 3, 4, 3, 2, 2, 2, 2, 3, 2, 2, 2],
          "A rare living tree-kin of the deep groves. Hardy and wise, at peace with animals.",
          "Calms animal foes so that combat with them stops.",
          quest_only=True, estimated=True,
          unlock_hint="Earned by a rare quest that grants a piece of living bark."),
    _race("Gnoll", {"exp": 92, "dark": True, "corpses": True},
          {"STR": 2, "WIS": 0, "INT": -1, "DEX": 2, "CON": 2, "CHA": -2},
          [3, 4, 2, 3, 3, 2, 2, 3, 1, 1, 1, 1, 1, 3],
          "A rare hyena-like pack hunter of the Dark Caverns. Strong, quick and tough, with a scavenger's instincts.",
          "Sometimes casts a minor protection spell or regenerates faster.",
          quest_only=True, estimated=True,
          unlock_hint="Earned by the quest 'Unlock the Secrets of the Gnolls' (level 70 and above in the old tales)."),
]:
    RACES[_r["name"].lower()] = _r

# Ettin (Sebastian, 1 Jan 2027): two-headed giant of Frostmere.
RACES["ettin"] = _race(
    "Ettin", {"exp": 88, "dark": False, "corpses": False},
    {"STR": 3, "WIS": -2, "INT": -2, "DEX": -4, "CON": 3, "CHA": -2},
    [4, 1, 3, 1, 2, 2, 1, 1, 1, 1, 1, 1, 3, 1],
    "Two-headed giants from the Twin Cairns of Frostmere. Strong and hardy, but clumsy, and their two heads are a bigger target.",
    "Wears two helmets, one on each head, and gains the bonuses of both.",
)
RACIAL_LEARNING_COSTS["ettin"] = (100, 150)
STARTER_RACES = [r for r in RACES.values() if not r["quest_only"]]
QUEST_RACES = [r for r in RACES.values() if r["quest_only"]]

ALIASES = {
    "ettins": "ettin",
    "two-headed giant": "ettin",
    "leprecaun": "leprechaun",
    "half-elf": "halfelf",
    "half elf": "halfelf",
    "lizard man": "lizardman",
    "mind flayer": "mindflayer",
    "snake man": "snakeman",
    "cro-magnon": "cromagnon",
    "cromagnon": "cromagnon",
    "celestial": "celestial mage",
    "celestialmage": "celestial mage",
    "archangel": "celestial mage",
    "archdemon": "celestial mage",
}


def ordered_starter_races():
    """Return starter races in deterministic alphabetical order for numbered menus."""
    return sorted(STARTER_RACES, key=lambda r: r["name"])


def is_unchosen_race(name):
    """True when a character has not yet chosen a race (None, empty, Unchosen, or legacy Ghost)."""
    if not name:
        return True
    low = str(name).strip().lower()
    return low in ("", UNCHOSEN.lower(), LEGACY_GHOST.lower())


def is_unchosen(char):
    """True when char has not yet locked in a playable race."""
    return is_unchosen_race(current_race(char))


def can_eat_corpse(char_or_race):
    """Return True if the character's race (or race name) can feast on raw corpses."""
    if char_or_race is None:
        return False
    if isinstance(char_or_race, str):
        rname = char_or_race
    else:
        rname = current_race(char_or_race)
    if is_unchosen_race(rname):
        return False
    spec = find_race(rname)
    if spec is None:
        return False
    return bool(spec.get("can_eat_corpse", False))


def find_race(text):
    t = " ".join((text or "").strip().lower().split())
    if not t:
        return None
    if t.isdigit():
        idx = int(t)
        starters = ordered_starter_races()
        if 1 <= idx <= len(starters):
            return starters[idx - 1]
    t = ALIASES.get(t, t)
    if t in RACES:
        return RACES[t]
    hits = [r for k, r in RACES.items() if k.startswith(t)]
    if len(hits) == 1:
        return hits[0]
    return None


def ghost_stats():
    return {s: NORMAL for s in STATS}


# ---------------------------------------------------------------- character state
def ensure_race(char):
    """Make sure the character has a race field. New characters start as Unchosen."""
    if not char.db.race or str(char.db.race).strip().lower() == LEGACY_GHOST.lower():
        char.db.race = UNCHOSEN
    if not hasattr(char.db.stats, "keys") or not char.db.stats:
        char.db.stats = ghost_stats() if is_unchosen_race(char.db.race) else dict(RACES.get(str(char.db.race).lower(), {"stats": ghost_stats()})["stats"])
    if char.db.unlocked_races is None:
        char.db.unlocked_races = []


def current_race(char):
    ensure_race(char)
    return str(char.db.race)



SMALL_RACES = frozenset({
    "kobold", "leprechaun", "hobbit", "gnome", "brownie", "pixie",
    "sprite", "imp", "goblin", "halfling", "duck",
})


def exp_rate(char):
    """Return canonical Islands of Myth racial experience rate percentage (default 100)."""
    rname = current_race(char)
    race = find_race(rname)
    if not race:
        return 100
    try:
        return int((race.get("iom") or {}).get("exp", 100) or 100)
    except (TypeError, ValueError):
        return 100


def exp_multiplier(char):
    """Return racial kill XP multiplier (e.g. Kobold 1.30, Human 1.00, Giant 0.75)."""
    return max(0.50, exp_rate(char) / 100.0)


def racial_learning_pct(race_or_char, kind="skill"):
    """Return canonical DaranMadrox learning cost percentage for a race (skill or spell)."""
    if isinstance(race_or_char, str):
        rname = race_or_char.strip().lower()
    elif race_or_char is not None:
        rname = current_race(race_or_char).strip().lower()
    else:
        rname = "human"
    pair = RACIAL_LEARNING_COSTS.get(rname, (100, 100))
    return int(pair[1] if str(kind or "skill").lower() == "spell" else pair[0])


def racial_learning_multiplier(race_or_char, kind="skill"):
    """Return racial learning cost multiplier (e.g. Human 0.80, Giant spell 1.60)."""
    return racial_learning_pct(race_or_char, kind=kind) / 100.0


def race_stat_weights(race_name):
    """Return positive random level-up weights for all 7 stats based on race baselines.

    Races with high baselines in a stat (e.g. Troll STR 14 / CON 14) receive
    much higher weight than low-baseline stats (e.g. Troll INT 6 / WIS 6),
    using a cubed baseline weighting so strengths dominate while rare off-stat
    rolls remain possible.
    """
    race = find_race(race_name)
    base = dict(race["stats"]) if race else ghost_stats()
    weights = {}
    for s in STATS:
        v = max(1, int(base.get(s, NORMAL)))
        # Cubic emphasis on racial affinity above 4 so Troll strongly favors STR/CON/STA
        # and Elf strongly favors DEX/INT/WIS.
        weights[s] = max(0.15, float(max(1, v - 4)) ** 2.6)
    return weights


def roll_level_up_stats(char, race_name=None, points=3, rng=None, apply=True):
    """Raise STR, DEX, and CON on level-up so max HP grows from stats.

    Returns a dict of {stat_key: gained_points} for stats that increased.
    """
    rng = rng or random
    ensure_race(char)
    rname = race_name or current_race(char)
    total_pts = max(1, int(points or 3))
    gains = {}
    core = ("STR", "DEX", "CON")
    if total_pts >= 3:
        for s in core:
            gains[s] = 1
        extra = total_pts - 3
    else:
        weights_map = race_stat_weights(rname)
        core_weights = [weights_map[s] for s in core]
        for _ in range(total_pts):
            chosen = rng.choices(core, weights=core_weights, k=1)[0]
            gains[chosen] = gains.get(chosen, 0) + 1
        extra = 0
    if extra > 0:
        weights_map = race_stat_weights(rname)
        stat_keys = list(STATS)
        weights = [weights_map[s] for s in stat_keys]
        for _ in range(extra):
            chosen = rng.choices(stat_keys, weights=weights, k=1)[0]
            gains[chosen] = gains.get(chosen, 0) + 1
    if apply and char is not None and hasattr(char, "db"):
        cur = current_stats(char)
        for s, delta in gains.items():
            cur[s] = int(cur.get(s, NORMAL)) + delta
        char.db.stats = cur
        try:
            from world import stat_engine

            stat_engine.apply_canonical_pools(char)
        except Exception:
            pass
    return gains


def is_small_race(char):
    """Return True if char belongs to a small/fragile race (affects bare-handed damage)."""
    return current_race(char).strip().lower() in SMALL_RACES


def current_stats(char):
    ensure_race(char)
    stats = dict(char.db.stats or {})
    return {s: int(stats.get(s, NORMAL)) for s in STATS}


def unlocked_races(char):
    ensure_race(char)
    return [str(x).lower() for x in (char.db.unlocked_races or [])]


def unlock_race(char, name):
    """Quest hook: call this when a player completes a race-unlock quest."""
    race = find_race(name)
    if not race:
        return False
    have = unlocked_races(char)
    if race["name"].lower() not in have:
        have.append(race["name"].lower())
        char.db.unlocked_races = have
    return True


def can_pick(char, race):
    if not race["quest_only"]:
        return True
    return race["name"].lower() in unlocked_races(char)


# ---------------------------------------------------------------- rolling
def roll_stats(race, rng=None):
    """Roll every stat independently from -45% to +45% of the race baseline."""
    rng = rng or random
    rolled, pcts = {}, {}
    for s in STATS:
        base = int(race["stats"][s])
        pct = rng.randint(-ROLL_SPREAD, ROLL_SPREAD)
        value = int(base * (100 + pct) / 100.0 + 0.5)
        rolled[s] = max(1, value)
        pcts[s] = pct
    return rolled, pcts


def pct_vs(value, base):
    return int(round((value - base) * 100.0 / float(base)))


def fmt_pct(p):
    if p > 0:
        return "|g+%d%%|n" % p
    if p < 0:
        return "|r%d%%|n" % p
    return " 0%"


def _plain_pct(p):
    return ("+%d%%" % p) if p > 0 else ("%d%%" % p)


def roll_quality(rolled):
    vals = [pct_vs(rolled[s], NORMAL) for s in STATS]
    return sum(vals) / float(len(vals))


def qualitative_stat_phrase(stat_key, value):
    """Describe a race baseline stat qualitatively with zero raw numbers."""
    name = STAT_NAMES.get(stat_key, stat_key).lower()
    v = int(value)
    if v >= 15:
        return "extraordinarily high %s" % name
    if v >= 13:
        return "formidable %s" % name
    if v >= 11:
        return "naturally high %s" % name
    if v == 10:
        return "balanced %s" % name
    if v >= 8:
        return "modest %s" % name
    if v >= 6:
        return "low %s" % name
    return "very low %s" % name


def _join_phrases(items):
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return "%s and %s" % (items[0], items[1])
    return ", ".join(items[:-1]) + ", and " + items[-1]


def qualitative_race_description(race):
    """
    Islands of Myth style qualitative trait sentence with ZERO raw stat numbers.
    """
    stats = race["stats"]
    highs = [(s, int(stats[s])) for s in STATS if int(stats[s]) > NORMAL]
    lows = [(s, int(stats[s])) for s in STATS if int(stats[s]) < NORMAL]
    highs.sort(key=lambda x: -x[1])
    lows.sort(key=lambda x: x[1])
    if not highs and not lows:
        return "Balanced across every attribute, with no sharp extremes."
    parts = []
    if highs:
        top_txt = _join_phrases([qualitative_stat_phrase(s, v) for s, v in highs[:3]])
        parts.append("Known for %s" % top_txt)
    if lows:
        low_txt = _join_phrases([qualitative_stat_phrase(s, v) for s, v in lows[:2]])
        if parts:
            parts.append("offset by %s" % low_txt)
        else:
            parts.append("Marked by %s" % low_txt)
    return ", ".join(parts) + "."


def format_qualitative_race_sheet(char, race):
    """
    Clean 38-column qualitative race inspection sheet for 'look <race>' and 'race <race>'.
    Contains ZERO raw stat numbers (+4, -3, 10, etc.).
    """
    from world.formatting import divider, screen_width, wrap_plain

    w = screen_width(char)
    enr = enriched(race["name"])
    title = race["name"] + (" (quest)" if race["quest_only"] else "")
    lines = ["|c%s|n" % title, divider(char)]
    lines.extend(wrap_plain(qualitative_race_description(race), width=w))
    lore = (enr.get("description") if enr else None) or race.get("traits") or ""
    if lore:
        lines.append("")
        lines.extend(wrap_plain(lore, width=w))
    lines.append("")
    lines.extend(wrap_plain("Special: %s" % race["special"], width=w))
    if enr and isinstance(enr.get("perk"), dict) and enr["perk"].get("name"):
        perk = enr["perk"]
        lines.extend(wrap_plain("Perk: %s (%s)" % (perk.get("name", ""), perk.get("summary", "")), width=w))
    try:
        from world import guild_reveal
        def _fits_ok(_names):
            from world import guild_lineup as _G2
            return [g for g in guild_reveal.base_fits(_names, char)
                    if not _G2._race_blocked_from(race["name"], g)]
        _best = _fits_ok(race["best_guilds"])
        _good = _fits_ok(race["good_guilds"])
    except Exception:
        _best, _good = race["best_guilds"], race["good_guilds"]
    if _best:
        fits = ", ".join(_best)
    elif _good:
        fits = ", ".join(_good)
    else:
        fits = "any path"
    lines.extend(wrap_plain("Guild fits: %s" % fits, width=w))
    try:
        from world import guild_lineup as _GL
        for _rl in _GL.race_lines(race["name"]):
            lines.extend(wrap_plain(_rl, width=w))
    except Exception:
        pass
    if race["quest_only"]:
        unlocked = can_pick(char, race)
        status = "Unlocked." if unlocked else "Locked."
        lines.extend(wrap_plain("Unlock: %s %s" % (race["unlock_hint"], status), width=w))
    lines.append(divider(char))
    lines.append("Choose: |wpick %s|n" % race["name"].lower())
    return "\n".join(lines)


def ensure_hall_of_races():
    """Find or create the Hall of Races room for fresh Unchosen characters."""
    from evennia.utils.create import create_object
    from evennia.utils.search import search_object_by_tag

    found = search_object_by_tag(key="hall_of_races", category="holm_id")
    if found:
        return found[0]
    room = create_object("typeclasses.rooms.Room", key="Hall of Races")
    room.tags.add("hall_of_races", category="holm_id")
    room.db.short_desc = (
        "Tall marble pedestals ring this quiet hall, each holding a carved statue of a mortal race."
    )
    starters = ", ".join(r["name"] for r in ordered_starter_races())
    room.db.desc = (
        "Tall marble pedestals ring this quiet hall, each holding a carved statue of a mortal race. "
        "Soft lantern light gleams across the plinths: %s. "
        "Type 'look <race>' to study a statue's nature, or 'pick <race>' to take its form."
        % starters
    )
    return room


def format_roll(race, rolled, pcts=None, title=None, char=None):
    """Render a compact 38-column stat roll table that never wraps on a phone."""
    from world.formatting import divider, screen_width

    w = screen_width(char)
    art = "an" if race["name"][0] in "AEIOU" else "a"
    hdr = title or ("Roll: %s %s" % (art, race["name"]))
    bar = divider(char, width=w)
    human_race = find_race("human")
    human_base = dict(human_race["stats"]) if human_race else {s: NORMAL for s in STATS}
    lines = ["|c%s|n" % hdr[:w], "Stat   vs race  vs human", bar]
    vr_list = []
    vh_list = []
    for s in STATS:
        base = int(race["stats"][s])
        hbase = int(human_base.get(s, NORMAL) or NORMAL)
        val = int(rolled[s])
        vr = pcts[s] if pcts and s in pcts else pct_vs(val, base)
        vh = pct_vs(val, hbase)
        vr_list.append(vr)
        vh_list.append(vh)
        lines.append("%-4s   %7s   %8s" % (s, _plain_pct(vr), _plain_pct(vh)))
    avg_race = int(round(sum(vr_list) / float(len(vr_list) or 1)))
    avg_human = int(round(sum(vh_list) / float(len(vh_list) or 1)))
    lines.append(bar)
    lines.append("Avg: %s vs race, %s vs human" % (_plain_pct(avg_race), _plain_pct(avg_human)))
    from world.guild_lineup import race_lines
    lines.extend(race_lines(race["name"]))
    return "\n".join(lines)


def enriched(race_name):
    """Return enriched lore/metrics/perk dict from races_enriched, or {}."""
    if is_unchosen_race(race_name):
        return {}
    try:
        from world.content_packs.races_enriched import get_enriched
        return get_enriched(str(race_name).lower()) or {}
    except Exception:
        return {}


def format_stats(char):
    """Render a compact 38-column character race and stat sheet."""
    from world.formatting import divider, screen_width

    ensure_race(char)
    race_name = current_race(char)
    stats = current_stats(char)
    race = RACES.get(race_name.lower())
    enr = enriched(race_name)
    w = screen_width(char)
    bar = divider(char, width=w)
    lines = ["|cRace: %s|n (XP Rate: %d%%)" % (race_name, exp_rate(char))]
    if enr and isinstance(enr.get("perk"), dict) and enr["perk"].get("name"):
        lines.append("Perk: %s" % enr["perk"]["name"])
    if is_unchosen_race(race_name):
        lines.append("No race chosen yet.")
        lines.append("Use |wlook <race>|n or |wpick <race>|n.")
    lines.append("Stat  Val Base  vs10")
    lines.append(bar)
    for s in STATS:
        base = int(race["stats"][s]) if race else NORMAL
        vn = pct_vs(stats[s], NORMAL)
        lines.append("%-4s %4d %4d %5s" % (s, stats[s], base, _plain_pct(vn)))
    avg = roll_quality(stats)
    lines.append(bar)
    lines.append("Overall: %s vs normal" % _plain_pct(int(round(avg))))
    try:
        from world import stat_engine

        lines.extend(stat_engine.derived_lines(char))
    except Exception:
        pass
    if race:
        from world.guild_lineup import race_lines
        lines.extend(race_lines(race["name"]))
    return "\n".join(lines)


# ---------------------------------------------------------------- derived pools
def hp_bonus(stats):
    return int(round((int(stats.get("CON", NORMAL)) - NORMAL) * HP_PER_CON))


def sp_bonus(stats):
    """Max SP shift from WIS, the stat that drives spell points (2 SP per WIS point away from 10)."""
    return int(round((int(stats.get("WIS", NORMAL)) - NORMAL) * SP_PER_MIND))


def apply_pools(char):
    """Re-apply the race bonus on top of the current level-based max HP and max SP."""
    from world import combat, spells

    combat.ensure_player_stats(char)
    spells.ensure_sp(char)
    stats = current_stats(char)
    ghost = is_unchosen_race(current_race(char))
    level = int(char.db.level or 1)
    if not ghost:
        try:
            from world import stat_engine

            stat_engine.apply_canonical_pools(char)
            return
        except Exception:
            pass
    base_hp = combat.BASE_MAX_HP
    base_sp = spells.max_sp_for_level(level)
    new_hp_bonus = 0 if ghost else hp_bonus(stats)
    if ghost:
        new_sp_bonus = 0
    else:
        try:
            from world import stat_engine

            new_sp_bonus = stat_engine.max_sp(char, base_sp) - base_sp
        except Exception:
            new_sp_bonus = sp_bonus(stats)
    old_hp_bonus = int(char.db.race_hp_bonus or 0)
    old_sp_bonus = int(char.db.race_sp_bonus or 0)
    if old_hp_bonus and int(char.db.max_hp) == base_hp:
        old_hp_bonus = 0
    if old_sp_bonus and int(char.db.max_sp) == base_sp:
        old_sp_bonus = 0
    char.db.max_hp = max(10, int(char.db.max_hp) - old_hp_bonus + new_hp_bonus)
    char.db.max_sp = max(5, int(char.db.max_sp) - old_sp_bonus + new_sp_bonus)
    char.db.race_hp_bonus = new_hp_bonus
    char.db.race_sp_bonus = new_sp_bonus
    if char.db.hp is not None:
        char.db.hp = min(int(char.db.hp), int(char.db.max_hp))
    if char.db.sp is not None:
        char.db.sp = min(int(char.db.sp), int(char.db.max_sp))


def reset_to_ghost(char, reason="reincarnation"):
    """Return the character to Ghost form so it can pick a new race and roll again."""
    ensure_race(char)
    from world import ettin
    ettin.release_second_head(char)
    char.db.race = GHOST
    char.db.stats = ghost_stats()
    char.db.pending_race = None
    char.db.pending_stats = None
    char.db.pending_pcts = None
    apply_pools(char)
    char.db.hp = int(char.db.max_hp)
    char.db.sp = int(char.db.max_sp)


def format_race_creation_prompt(char=None):
    """
    Return a clean 38-column Hall of Races guide with ZERO raw stat numbers.
    """
    from world.formatting import divider

    starters = ordered_starter_races()
    bar = divider(char)
    lines = [
        "|cHall of Races|n",
        bar,
        "Study a statue: |wlook <race>|n",
        "Choose a form:  |wpick <race>|n",
        bar,
    ]
    for r in starters:
        lines.append("  %s" % r["name"])
    lines.append(bar)
    lines.append("Type a name or |wpick <race>|n,")
    lines.append("then |waccept|n to enter Valenholm.")
    return "\n".join(lines)
