"""
Level-up congratulations and Gnosis recommendations (31 Dec 2026).
"""

import random
import re

# Uncoloured flavor. Each line confirms the level and sends the player out.
ENCOURAGEMENT = (
    "Well done, you levelled up. Come kill some more.",
    "Another level. You are getting the hang of this. Go find more monsters.",
    "You levelled up. Not bad at all. There are plenty more creatures to deal with.",
    "Well done. A new level suits you. Go and earn the next one.",
    "You levelled up, and the local monsters are starting to worry. Keep them worried.",
    "Good work, you levelled up. Now go turn that into a few more victories.",
    "Look at you, a whole level stronger. Go kill some more before it goes to your head.",
    "You levelled up. I wrote it down. Now go give me something else to write.",
    "Well done, you levelled up. The next hunt will pay better. Go collect.",
    "That is another level earned. Take a breath, then go and hunt again.",
    "You levelled up. Even I am mildly impressed. Go and surprise me again.",
    "Well fought, you levelled up. More monsters are out there doing nothing useful. Fix that.",
    "You levelled up. Strength sticks when you use it, so go and use it.",
    "Nice work. You levelled up, and I see a hunter instead of a lost traveller. Keep hunting.",
    "You levelled up. The road is longer than it looks, but you are walking it well. Onward.",
    "Well done on the new level. Do not stop now, the monsters certainly will not.",
    "You levelled up. That was not luck twice. Go kill some more and prove it.",
    "A new level. Good. Go put your better skills to work on something that deserves it.",
    "You levelled up. I would applaud, but I am holding this ledger. Go win another fight.",
    "Well done, you levelled up. Bigger fights bring more experience. Go and get some.",
    "You levelled up. Whatever you did out there, do it again. Preferably a lot.",
    "Another level for you. Well done. Your next hunt is waiting, and it is not patient.",
    "You levelled up. The monsters have heard about you. Go and give them more to talk about.",
    "Well done. You levelled up, so stop admiring the number and go kill some more.",
)

CASTERS = {
    "mage", "arcane evoker", "evoker", "elemental", "stormbinder", "heathen",
    "necromancer", "witch", "ossuary", "inquisitor of dusk", "unraveller",
    "coven of mind", "psychic", "psionic", "dawnweaver", "cosmetologist",
    "cosmologist", "aegisweaver", "mist mage", "sorcerer", "grovekeeper",
}
FIGHTERS = {
    "way of steel", "ironbound", "warrior", "paladin", "berserker",
    "ashen fist", "martial artist", "nightblade", "shapeshifter",
    "dragon", "sylvan warden", "gilded troupe", "champion of the crown",
}

ADVICE = {
    "caster": (
        "These foes wear heavy armor, which makes your spells hit where it counts.",
        "Keep an eye on your spell points, and rest between fights when you need to.",
    ),
    "fighter": (
        "These foes resist magic, so your close combat will do well there.",
        "Go in ready to fight, and come back when your pack is full.",
    ),
    "ashen": (
        "You will not need a weapon there. Your fists will do the talking.",
        "Watch your footing, dodge their blows, and hit back.",
    ),
    "rogue": (
        "Pick off one monster at a time. Leave the whole crowd for later.",
        "Strike first, and finish one foe before starting on another.",
    ),
    "healer": (
        "A fair hunt for someone who can fight and mend the damage.",
        "Save some spell points for healing yourself.",
    ),
    "adventurer": (
        "A good place to gather experience while you decide on a guild.",
        "Use consider on each new kind of monster before you attack.",
    ),
}

HIGHER_AREAS = {
    'coastlines': {'name': 'The Coastlines of Valenholm', 'mobs': {2: ['a cold-eyed wreck gull', 'a salt crab', 'a speckled salt crab'], 3: ['a burrowing sand worm'], 4: ['a barnacle lurker', 'a bloated drowned smuggler'], 5: ['a sleek reef prowler', 'a drowned smuggler'], 6: ['a scarred reef prowler', 'a barnacle-crusted boulder'], 7: ['a whispering tide wraith', 'a moaning tide wraith']}},
    'illium_outskirts': {'name': 'The Illium Holm Outskirts', 'mobs': {1: ['a brown meadow hare', 'a chattering pine squirrel', 'a fat mill rat'], 2: ['a sly hedgerow fox', 'a goblin scavenger', 'a swarm of wild bees'], 3: ['a bristly thistle boar', 'a goblin lookout', 'a black barrow crow'], 4: ['a goblin warren guard', 'a goblin tunneler', 'a goblin mule thief'], 5: ['a goblin warrior', 'Kebb, the goblin healer', 'a pale pool sprite'], 6: ['a lean pine wolf', 'one of the restless dead', 'a surly bandit toll taker'], 7: ['a bandit archer', 'a bandit cutthroat'], 8: ['Grubnak, the goblin chieftain', 'Ditch-Brawler Hobgoblin', 'Hearth-Ash Apprentice'], 9: ['the mossy barrow wight'], 10: ['Briar-Hide Stalker', 'Hedge-Road Hexer', 'Red Marta, the bandit chief'], 11: ['Hearth-Ash Imp', 'Roadside Marrow-Walker', 'Copper-Guild Deserter'], 12: ['Milestone Clay-Golem', 'Lantern-Bog Wisp', 'the barrow king'], 13: ['Foothill Cinder-Whelp', 'Ditch-Eye Aberrant', 'Boar-Tusk Marauder'], 14: ['Red-Snare Poacher Captain', 'Chapel-Bell Zealot', 'Cutpurse Enforcer'], 15: ['Ironwood Boundary Warden', 'Hearth-Iron Berserker'], 16: ['Birch-Grove Frost Druid', 'Charcoal-Kiln Chopper', 'Ink-Vault Conjurer'], 17: ['Bull-Crest Minotaur', 'Cracksteel Knight-Errant'], 18: ['Bog-King Lizardman', 'Gloom-Marsh Blood Knight', 'Harbor-Bell Champion'], 19: ['Crimson Ossuary Warden', 'Iron-Ridge Thunder Knight'], 20: ['Briar-Heart Venom Lord', 'Highland Storm-Reaver']}},
    'verdant_holm': {'name': 'Verdant Holm', 'mobs': {5: ['a giggling jungle sprite'], 6: ['a vine stalker'], 7: ['a lean fern wolf'], 8: ['an orchid mantis'], 9: ['a thorn boar'], 10: ['a drifting druid wisp'], 11: ['a shaggy bark ape'], 12: ['a canopy panther', 'a moss shambler', 'a bog basilisk hatchling'], 13: ['a root lurker'], 14: ['a temple serpent'], 15: ['a drowned acolyte', 'a fen adder', 'a root-burrowing viper'], 16: ['the panther matriarch', 'a reed stalker'], 17: ['the hollow root horror'], 18: ['a giant root centipede'], 19: ['a thorn dryad'], 20: ['a bog basilisk'], 28: ['the Elder Dryad Guardian']}},
    'sunward_twinned': {'name': 'Sunward Cape and the Twinned Holms', 'mobs': {8: ['a sun lizard'], 9: ['a dune jackal'], 10: ['a giant rock crab'], 11: ['a smuggler lookout', 'a barnacled bridge crab'], 12: ['a reef eel', 'a salt-viper'], 13: ['a corsair cutthroat'], 14: ['a cliff harpy', 'a lighthouse wrecker'], 15: ['a reef-shark'], 16: ['the corsair bosun'], 17: ['a drowned acolyte'], 18: ['the corsair first mate'], 19: ['the harpy matriarch'], 24: ['the Twin-Tide Captain']}},
    'ravenmoor': {'name': 'Ravenmoor', 'mobs': {8: ['Marsh-Viper Stalker', 'Rustblade Road Bandit'], 9: ['Moss-Shrine Acolyte', 'Quarry-Hammer Orc', 'Wharf-Rat Smuggler'], 10: ['Peat-Hound Handler'], 11: ['Lantern-Marsh Cultist', 'Millstone Goblin Chief'], 12: ['a carrion grave crow', 'Ogre Toll-Bruiser', 'Rime-Cove Corsair'], 13: ['a drowned marsh walker', 'Salt-Marsh Renegade'], 14: ['a lean bone-hound', 'Yew-Spear Outrider'], 15: ['an ash lantern wraith', 'a peat-stained moor ghoul', 'Quill-Spire Arcanist'], 16: ['a drowned mourner', 'a rust-armoured tomb skeleton'], 17: ['a veiled widow wraith', 'a skull-stair skeleton', 'Sun-Notch Heretic'], 18: ['a crypt stalker', 'a silent cloister nun', 'an ink-stained scribe wraith'], 19: ['the hanged revenant', 'a wailing nun'], 20: ['an ossuary bone guard', 'a bell-rope hanged man'], 21: ['a crawling crypt stalker', 'Valenholm Black Captain'], 22: ['the necropolis gate golem', 'a storm-worn gargoyle'], 23: ['the choirmistress of the wailing choir'], 24: ['the shade of the Silent Abbot'], 26: ['Lady Mourne, the sleeping vampire'], 28: ['the gilded reliquary guardian'], 32: ['Abbot Morvane, the Bell Revenant']}},
    'farmland': {'name': 'The Long Fields Farmland', 'mobs': {10: ['scratching hen', 'plump farm chicken', 'barn rat'], 11: ['belligerent rooster', 'barnyard goose', 'woolly ewe'], 12: ['blight crow', 'hissing gander', 'stubborn billy goat'], 13: ['mud-caked sow'], 14: ['bellwether ram', 'tusker farm hog', 'straw-stuffed scarecrow'], 15: ['prized highland bull', 'chestnut ploughhorse', 'dappled gelding'], 16: ['goblin chicken-thief', 'ploughland wight', 'iron-shod stallion'], 17: ['goblin pitchfork raider', 'goblin hex-slinger', 'Old Thunderhoof'], 18: ['goblin iron-pot bruiser', 'The Hollow Reaper'], 19: ['Warboss Grubsnout']}},
    'gossamer_swamp': {'name': 'Gossamer Fen', 'mobs': {12: ['Gossamer Bog-Weaver'], 13: ['Vitriol Mire-Slime', 'Peat-Preserved Husk'], 14: ['Silt-Mist Elemental'], 15: ['a bog hound', 'a fen leech swarm', 'Mire-Choir Acolyte'], 16: ['a silt creeper', 'a drowned watchman', "a fen will-o'-wisp"], 17: ['a mire lurker', 'a peat wight', 'a bog hag'], 18: ['a fen troll', 'a spidranox broodmother', 'a mire zealot'], 19: ['a silt golem', 'Old Druid of the Nature', 'Mistweaver'], 20: ['Huge Spidranox']}},
    'frostmere': {'name': 'Frostmere', 'mobs': {10: ['a white frost hare'], 12: ['a fat harbor seal'], 13: ['a sly rime fox'], 14: ['a lean snow wolf', 'a hungry snow wolf'], 16: ['a frost hawk'], 17: ['a crystalline frost spider'], 18: ['the snow wolf alpha', 'a pale glacier crawler', 'a frostbitten watchtower sentinel'], 19: ['a frozen watchman'], 20: ['a moaning ice wraith'], 21: ['an ice wraith of the lost patrol', 'a prowling rime hound'], 22: ['a rime hound'], 23: ['an ice shard elemental'], 24: ['a hulking crevasse yeti'], 25: ['a blue ice troll'], 27: ['the yeti den mother'], 28: ['a frost-forged sentinel'], 30: ['a frost giant warrior'], 31: ['a frost giant shieldmaiden'], 32: ['a vault sentinel'], 34: ['the Jarl of the Glacier']}},
    'obsidian_archipelago': {'name': 'Obsidian Archipelago', 'mobs': {30: ['Aether-Phase Hound'], 32: ['Astral-Silk Wayfarer'], 33: ['an astral shard elemental', 'a gravity drifter', 'Quicksilver Rift-Fiend'], 34: ['a prism warden', 'Star-Choir Hierophant'], 35: ['a null hound', 'a starlight archer'], 36: ['Astral Mirror-Demon'], 37: ['Shattered-Eye Tyrant']}},
    'The Obsidian Rift': {'name': 'The Obsidian Rift', 'mobs': {80: ['Rift-Glass Fang-Hound', 'a basalt stalker'], 84: ['Rift-Burnt Oathbreaker'], 86: ['a glass wraith'], 88: ['Glass-Vein Magma Spirit'], 92: ['Rift-Gate Basalt Titan', 'a cinder pyromancer'], 96: ['Obsidian-Silk Arch-Pyromancer'], 98: ['a sulphur behemoth'], 100: ['Rift-Chasm Brimstone Fiend'], 104: ['Obsidian Prism-Gazer'], 106: ['a vitrified golem'], 108: ['Cinder-Winged Rift Drake'], 112: ['Rift-Flame Hierophant'], 114: ['a slag warden'], 116: ['Obsidian-Crown Dreadlord'], 120: ['Caldera Heart-Archon'], 122: ['an ash seraph'], 124: ['Rift-Engine Forge Colossus'], 128: ['Rift-Depth Thought-Melter'], 130: ['an elder magma wyrm'], 132: ['Glass-Edge Rift Champion'], 136: ['Kragzor the Rift-Jailer'], 138: ['an obsidian colossus'], 140: ['Shatter-Scale Rift Behemoth'], 143: ['Malcorin the Cinder-Lich'], 144: ['Forge-Lord Karak'], 146: ['Crucible Flame-Sovereign'], 150: ['Ignis-Vael, King of the Crucible']}},
    'The Void-Torn Citadel': {'name': 'The Void-Torn Citadel', 'mobs': {152: ['Void-Rift Phase Panther', 'a static reaver'], 158: ['Void-Hollowed Sentinel'], 162: ['a null acolyte'], 164: ['Null-Aether Elemental'], 170: ['Void-Bound Brass Sentinel'], 174: ['a gravity knight'], 176: ['Citadel Void-Silk Savant'], 182: ['Null-Tongue Rift Demon'], 186: ['a rift weaver'], 188: ['Citadel Mind-Devourer'], 194: ['Null-Scale Void Drake'], 198: ['a hollow cantor'], 200: ['Eclipse-Choir Prelate'], 206: ['Void-Sworn Dread Templar'], 210: ['a void juggernaut'], 212: ['Entropy-Core Archon'], 218: ['Citadel Null-Engine'], 222: ['a chrono stalker'], 224: ['The Many-Eyed Arch-Aberrant'], 230: ['Saelen the Rift-Cleaver'], 234: ['a planar inquisitor'], 236: ['Xalvor the Void-Marquis'], 242: ['Citadel Chasm-Hound'], 244: ['an event horizon sentinel'], 248: ['Orvath the Hollow Archlich'], 252: ['Null-Light Seraph', 'Archon Veyra of the Torn Oath'], 260: ['Malakor, Sovereign of the Static']}},
    'Throne of Fallen Stars': {'name': 'Throne of Fallen Stars', 'mobs': {264: ['Star-Iron Crag Hound', 'a meteor hound'], 270: ['Star-Sworn Revenant'], 276: ['Corona Flare-Elemental'], 282: ['Astrolabe Star-Golem'], 288: ['Celestial-Silk Starweaver', 'a nebula chanter'], 294: ['Corona-Burnt Demon'], 300: ['Nebula-Veil Aberration', 'a constellation husk'], 306: ['Comet-Crest Sky Wyrm'], 312: ['Throne-Choir Arch-Cantor', 'an eclipse templar'], 318: ['Meteor-Blade Deathlord'], 324: ['Pulsar-Core Archon', 'a pulsar harbinger'], 330: ['Grand Celestial Colossus'], 336: ['Star-Void Leviathan Eye', 'a starforged seraph'], 342: ['Vaelor the Star-Breaker'], 348: ['Solarius the Scorched Fiend', 'a comet leviathan'], 354: ['Crater-King Star Behemoth'], 360: ['Astromancer-Lich Voryn', 'a zenith arbiter'], 366: ['The Seventh Star-Warden'], 370: ['Solaris the Eclipsed'], 380: ['Aurelion, the Fallen Star']}},
    'The Primordial Maw': {'name': 'The Primordial Maw', 'mobs': {384: ['Abyssal Maw-Stalker'], 385: ['a trench devourer'], 392: ['First-Age Oath-Revenant'], 398: ['a brine oracle'], 400: ['Trench-Core Primordial Flame'], 408: ['World-Engine Iron Warden'], 412: ['a world-engine automaton'], 416: ['Primordial-Silk Arch-Weaver'], 424: ['Maw-Born Primordial Demon'], 426: ['an abyssal kraken'], 432: ['Primordial Mind-Kraken'], 440: ['Mantle-Scale Elder Drake', 'a primordial hydra'], 448: ['First-Age High Hierophant'], 454: ['a tectonic juggernaut'], 456: ['Maw-Crowned Deathlord'], 464: ['Primordial Storm-Core'], 468: ['a core seraph remnant'], 472: ['The World-Engine Colossus'], 480: ['The First-Dreaming Eye'], 482: ['an elder abyssal leviathan'], 488: ['Khorvath the World-Forger'], 492: ['a genesis chronicle warden'], 496: ['Malgorath the Mantle-Fiend'], 500: ['Vorthak, Titan of the Pistons'], 502: ['Trench-Spine Leviathan'], 508: ['Xeltharion the Undying'], 510: ['Thalassa, Mother of the Trench'], 520: ['Khor-Vash, Heart of the World-Engine']}},
}



def _clean(text):
    text = re.sub(r"\|.", "", str(text or ""))
    return text.replace("\u2014", ",").replace("\u2013", ",")


def _plural(name):
    name = _clean(name).strip()
    art = re.match(r"^(a|an|the)\s+(.*)$", name, re.I)
    if art:
        name = art.group(2)
    if not name:
        return name
    if not name.islower():
        # Named creatures read best as written.
        return name
    irregular = {
        "mouse": "mice", "goose": "geese", "louse": "lice",
    }
    words = name.split()
    last = words[-1]
    if " of " in name or last.endswith(("s", "swarm", "pack", "shoal", "cluster")):
        return name
    if last in irregular:
        last = irregular[last]
    elif last.endswith(("wolf", "elf", "dwarf")):
        last = last + "s" if last.endswith("dwarf") else last[:-1] + "ves"
    elif last.endswith("y") and len(last) > 1 and last[-2] not in "aeiou":
        last = last[:-1] + "ies"
    elif last.endswith(("x", "ch", "sh", "z")):
        last += "es"
    else:
        last += "s"
    words[-1] = last
    return " ".join(words)


def guild_of(char):
    g = getattr(char.db, "char_class", None)
    return str(g or "Adventurer")


def style_of(guild):
    g = (guild or "Adventurer").strip().lower()
    if g in ("adventurer", "", "none"):
        return "adventurer"
    if "ashen" in g or "martial" in g:
        return "ashen"
    if g in ("nightblade", "rogue", "gilded troupe", "thief"):
        return "rogue"
    if g == "dawnweaver":
        return "healer"
    if g in CASTERS or any(w in g for w in ("mage", "witch", "necro", "heathen", "evoker", "caster", "sorcer", "elemental", "unravel")):
        return "caster"
    if g in FIGHTERS:
        return "fighter"
    try:
        from world.guild_reveal import BRANCH_ROOTS

        for name, root in BRANCH_ROOTS.items():
            if name.lower() == g and root[0] != guild:
                return style_of(root[0])
    except Exception:
        pass
    return "fighter"


def favored(style):
    if style == "caster":
        return "caster"
    if style in ("fighter", "ashen", "rogue"):
        return "fighter"
    return "neutral"


def _band(area):
    nums = [int(n) for n in re.findall(r"\d+", str(area.get("level_band") or ""))]
    if not nums:
        return 1, 1
    return nums[0], nums[-1]


def _pick_mobs(mobs, level):
    """Two different monsters at or just below the player's level."""
    usable = [(lv, n) for lv, n in mobs if n and lv <= level]
    if not usable:
        return []
    usable.sort(key=lambda x: (-x[0]))
    out = []
    seen = set()
    for lv, n in usable:
        p = _plural(n)
        if p.lower() not in seen:
            seen.add(p.lower())
            out.append(p)
        if len(out) == 2:
            break
    return out


def _newbie_candidates(level):
    from importlib import import_module
    from world import gnosis

    out = []
    from world import newbie_rotation as nr
    for area in nr.open_areas():
        lo, hi = _band(area)
        if level < lo or level > hi:
            continue
        try:
            mod = import_module("world.gnosis_maps." + area["id"])
            specs = mod.MOBS
            placed = []
            for room in area.get("rooms") or []:
                if room.get("peaceful"):
                    continue
                for m in room.get("mobs") or []:
                    if isinstance(m, str) and m not in placed:
                        placed.append(m)
        except Exception:
            continue
        mobs = []
        for mid in placed:
            s = specs.get(mid) or {}
            if s.get("boss") or s.get("is_boss") or s.get("elite"):
                continue
            lv = int(s.get("level") or 1)
            mobs.append((lv, s.get("short") or s.get("key") or mid))
        # Prefer common lower-case animals and monsters over named ones.
        common = [m for m in mobs if m[1] and str(m[1]).islower()]
        chosen = _pick_mobs(common or mobs, level)
        if not chosen:
            continue
        aliases = [a for a in area.get("aliases") or [] if not str(a).isdigit()]
        out.append({
            "id": area["id"],
            "name": area["name"],
            "mobs": chosen,
            "portal": aliases[0] if aliases else area["id"],
            "upper": hi,
            "lower": lo,
        })
    return out


def _higher_candidates(level):
    out = []
    tolerance = max(1, int(level * 0.15))
    for aid, data in HIGHER_AREAS.items():
        mobs = []
        for lv, names in data["mobs"].items():
            if level - tolerance <= int(lv) <= level:
                for n in names:
                    if "queen" in n.lower():
                        continue
                    mobs.append((int(lv), n))
        common = [m for m in mobs if re.sub(r"^(a|an|the) ", "", m[1]).islower()]
        chosen = _pick_mobs(common or mobs, level)
        if chosen:
            out.append({
                "id": aid, "name": data["name"], "mobs": chosen, "portal": None,
                "upper": max(lv for lv, _ in mobs), "lower": min(lv for lv, _ in mobs),
                "gap": 0,
            })
    if out:
        return out
    # No close match: use the nearest area below the player's level.
    best = []
    for aid, data in HIGHER_AREAS.items():
        mobs = [(int(lv), n) for lv, names in data["mobs"].items() for n in names if int(lv) <= level]
        chosen = _pick_mobs(mobs, level)
        if chosen:
            top = max(lv for lv, _ in mobs)
            best.append((top, {
                "id": aid, "name": data["name"], "mobs": chosen, "portal": None,
                "upper": top, "lower": top,
            }))
    if best:
        best.sort(key=lambda x: -x[0])
        return [best[0][1]]
    return []


def recommend(char, rng=None):
    rng = rng or random
    level = max(1, int(char.db.level or 1))
    guild = guild_of(char)
    style = style_of(guild)
    want = favored(style)

    candidates = []
    if level <= 5:
        candidates = _newbie_candidates(level)
    if not candidates:
        candidates = _higher_candidates(level)
    if not candidates:
        candidates = _newbie_candidates(min(level, 5))
    if not candidates:
        return None

    from world.monster_grading import area_favor_tag

    current = getattr(getattr(char, "location", None), "db", None)
    current = getattr(current, "area_id", None) if current is not None else None
    previous = getattr(char.db, "level_up_last_area", None)

    def score(c):
        tag = area_favor_tag(c["id"])
        s = 0
        if tag == want:
            s += 4
        elif tag == "neutral":
            s += 2
        else:
            s -= 3
        if level <= 5:
            # Favour a hunting ground that opens up at this new level.
            if c["lower"] == level:
                s += 3
            elif level >= c["upper"]:
                s -= 1
        if c["id"] == previous:
            s -= 2
        if current and c["id"] == current:
            s -= 2
        return s

    scored = [(score(c), c) for c in candidates]
    top = max(s for s, _ in scored)
    choice = rng.choice([c for s, c in scored if s == top])
    choice = dict(choice)
    choice["guild"] = guild
    choice["style"] = style
    choice["favor"] = area_favor_tag(choice["id"])
    return choice


def snapshot(char):
    def num(k):
        try:
            return int(getattr(char.db, k, 0) or 0)
        except (TypeError, ValueError):
            return 0
    return {
        "level": num("level") or 1,
        "max_hp": num("max_hp"),
        "max_sp": num("max_sp"),
    }


def _phrase(mobs):
    if len(mobs) >= 2:
        return "%s and %s" % (mobs[0], mobs[1])
    return mobs[0] if mobs else "monsters"


def build_message(char, before, rng=None):
    rng = rng or random
    after = snapshot(char)
    level = after["level"]
    name = _clean(char.key)
    lines = ["|yCongratulations, %s! You reached level %d!|n" % (name, level)]

    changes = []
    for label, key in (("HP", "max_hp"), ("SP", "max_sp")):
        gain = after[key] - int(before.get(key, 0))
        if gain > 0:
            changes.append("+%d max %s (%d)" % (gain, label, after[key]))
        elif after[key] > 0:
            changes.append("Max %s: %d" % (label, after[key]))
    if changes:
        lines.append(", ".join(changes))

    last = getattr(char.db, "level_up_last_line", None)
    pool = [i for i in range(len(ENCOURAGEMENT)) if i != last]
    idx = rng.choice(pool)
    char.db.level_up_last_line = idx
    lines.append('Gnosis: "%s"' % ENCOURAGEMENT[idx])

    rec = recommend(char, rng)
    if rec:
        char.db.level_up_last_area = rec["id"]
        guild = rec["guild"]
        if rec["style"] == "adventurer":
            intro = "Go kill %s in %s." % (_phrase(rec["mobs"]), rec["name"])
        else:
            intro = "For your guild, %s, I recommend %s. Go kill %s there." % (
                guild, rec["name"], _phrase(rec["mobs"])
            )
        style = rec["style"]
        advice_pool = ADVICE.get(style) or ADVICE["adventurer"]
        if style in ("caster", "fighter") and rec["favor"] != favored(style):
            advice = advice_pool[1]
        else:
            advice = rng.choice(advice_pool)
        lines.append('Gnosis: "%s %s"' % (intro, advice))
        if rec.get("portal"):
            lines.append("There: type portal %s at Gnosis's Shrine (warp, se, e)." % rec["portal"])
    return "\n".join(lines)


def celebrate(char, before):
    try:
        if char is None or getattr(char.db, "is_monster", False):
            return None
        after = snapshot(char)
        if after["level"] <= int(before["level"]):
            return None
        msg = build_message(char, before)
        char.msg(msg)
        from world import first_steps, first_steps_pacing

        if first_steps.active(char):
            first_steps_pacing.start_cooldown(char)
        return msg
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return None


def install():
    import functools

    from commands import playground
    from world import city_quests

    orig = playground.CmdAdvance._advance_level
    if not getattr(orig, "_level_up_cheer", False):
        @functools.wraps(orig)
        def advance(self, caller, *a, **kw):
            before = snapshot(caller)
            res = orig(self, caller, *a, **kw)
            celebrate(caller, before)
            return res

        advance._level_up_cheer = True
        playground.CmdAdvance._advance_level = advance

    orig_xp = city_quests.grant_xp
    if not getattr(orig_xp, "_level_up_cheer", False):
        @functools.wraps(orig_xp)
        def grant_xp(char, amount, *a, **kw):
            from world import combat

            before = snapshot(char) if char.db.level is not None else None
            ups = orig_xp(char, amount, *a, **kw)
            if ups:
                before = char.ndb.level_up_before or before
                char.ndb.level_up_before = None
                if before:
                    # Quest text is returned and displayed by the caller, so
                    # speak after the current command has shown that text.
                    from twisted.internet import reactor

                    if reactor.running:
                        from evennia.utils import delay

                        delay(0.2, celebrate, char, before)
                    else:
                        celebrate(char, before)
            return ups

        grant_xp._level_up_cheer = True
        city_quests.grant_xp = grant_xp
