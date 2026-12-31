"""
HOLM Wayfarer guild deepening (31 Dec 2026).

Wayfarer is the cheap support base: maxable within 100 guild levels and
worth much less XP (world.guild_lineup.WAYFARER_XP_MULT).

Path: Acrobat (guild levels 1 to 20, a fragile agile start), then either
  Bard path  (from guild level 5): Bard songs, a party song at 30,
             Bartender drinks from 36, later performer party songs.
  Cosmologist path (from guild level 10): items, wards, enchantment slots,
             lodestones and travel. Permanent enchants only late (78+).

Unlock order follows the Islands of Myth listed order in
/workspace/holm_research/iom_guilds/skill_order.md:
  Acrobat levels 1 to 20 map to Wayfarer guild levels 1 to 20.
  Bard levels 1 to 10 map to Wayfarer guild levels 5 to 29.
  Bannerman party songs start at 30. Bartender follows Bard from 36.
  Cosmologist borrows Navigator and Enchanter order, interleaved from 10,
  and Master Enchanter (permanent enchants) late.

Timed effects use Evennia's buffs contrib (evennia.contrib.rpg.buffs).
Teleports always ask world.room_lock.can_recall_out first.

No em dashes or en dashes.
"""

import random
import time
from collections.abc import Mapping

MAX_LEVEL = 100
BARD_PATH_LEVEL = 5
COSMO_PATH_LEVEL = 10
PARTY_SONG_LEVEL = 30

# (guild_level, ability, path, iom_source)
UNLOCKS = [
    # Acrobat (IoM Acrobat order), guild levels 1 to 20
    (1, "light", "acrobat", "Acrobat 1"),
    (1, "attack", "acrobat", "Acrobat 1"),
    (2, "darkness", "acrobat", "Acrobat 2"),
    (2, "dodge", "acrobat", "HOLM legacy, kept at 2"),
    (3, "sleight of hand", "acrobat", "Acrobat 3"),
    (3, "vaulting strike", "acrobat", "HOLM legacy, kept at 3"),
    (4, "punch", "acrobat", "Acrobat 4"),
    (4, "troupe stance", "acrobat", "HOLM legacy, kept at 4"),
    (6, "piercing weapons", "acrobat", "Acrobat 6"),
    (8, "honor of the gods", "acrobat", "Acrobat 8"),
    (10, "essence eye", "acrobat", "Acrobat 10"),
    (11, "leaping attack", "acrobat", "Acrobat 11"),
    (11, "riposte flourish", "acrobat", "HOLM legacy, kept at 11"),
    (13, "acrobat stance", "acrobat", "Acrobat 13"),
    (13, "tumbling slash", "acrobat", "HOLM legacy, kept at 13"),
    (15, "stealth", "acrobat", "Acrobat 15"),
    (17, "limber up", "acrobat", "Acrobat 17"),
    (17, "blade pirouette", "acrobat", "HOLM legacy, kept at 17"),
    (19, "trick punch", "acrobat", "Acrobat 19"),
    (20, "tumbling", "acrobat", "Acrobat 20"),
    # Bard (IoM Bard order), Wayfarer guild levels 5 to 29
    (5, "storytelling", "bard", "Bard 1"),
    (5, "disillusionment", "bard", "Bard 1"),
    (5, "eye of the beholder", "bard", "Bard 1"),
    (5, "warsong", "bard", "HOLM legacy, kept at 5"),
    (8, "song of the streets", "bard", "Bard 2"),
    (11, "demoralize", "bard", "Bard 3"),
    (11, "legend of arabidopsis", "bard", "Bard 3"),
    (14, "grithmals chant", "bard", "Bard 4"),
    (17, "hymn to mitra", "bard", "Bard 5"),
    (17, "song of sinbad", "bard", "Bard 5"),
    (20, "mithrens warsong", "bard", "Bard 6"),
    (23, "epic of endowment", "bard", "Bard 7"),
    (26, "song of spirit", "bard", "Bard 8"),
    (26, "hymn of clarity", "bard", "HOLM legacy, kept at 7, moved after song of spirit"),
    (28, "hymn of honor", "bard", "Bard 9"),
    (28, "recent performances", "bard", "Bard 9"),
    (29, "history", "bard", "Bard 10"),
    # Bannerman party songs, from 30
    (30, "hymn of rawknrhol", "bard", "Bannerman 1"),
    (32, "hymn of enlightenment", "bard", "Bannerman 2"),
    # Bartender (IoM Bartender order), from 36
    (36, "appraisal", "bard", "Bartender 1"),
    (38, "drink of inspiration", "bard", "Bartender 3"),
    (41, "hearty feast", "bard", "Bartender 4"),
    (44, "putrid drink", "bard", "Bartender 5"),
    (47, "drink of motivation", "bard", "Bartender 6"),
    (50, "foul drink", "bard", "Bartender 7"),
    (53, "bartering", "bard", "Bartender 8"),
    (56, "bartending", "bard", "Bartender 10"),
    # Later performer party songs
    (60, "ode to ona", "bard", "Bannerman 5"),
    (64, "legend of secs", "bard", "Bannerman 6"),
    (68, "glory of kreativ", "bard", "Bannerman 7"),
    (72, "epic of aurvex", "bard", "Bannerman 8"),
    (76, "legend of sear", "bard", "Bannerman 9"),
    (80, "allegory of athol", "bard", "Minstrel 2"),
    (84, "tale of achman", "bard", "Minstrel 3"),
    (88, "psalm of protection", "bard", "Minstrel 4"),
    (92, "song of destruction", "bard", "Gleeman 6"),
    (96, "song of resilience", "bard", "Gleeman 10"),
    (100, "rondel", "bard", "Troubadour 2"),
    # Cosmologist: Navigator and Enchanter order interleaved, from 10
    (10, "heavy weight", "cosmologist", "Navigator 1"),
    (10, "mastery of navigation", "cosmologist", "Navigator 1"),
    (12, "identify", "cosmologist", "Enchanter 1"),
    (12, "shrink weapon", "cosmologist", "Enchanter 1"),
    (15, "create navigation stone", "cosmologist", "Navigator 2"),
    (18, "enlarge weapon", "cosmologist", "Enchanter 2"),
    (21, "guild portal", "cosmologist", "Navigator 3"),
    (24, "mystifying levitation", "cosmologist", "Enchanter 3"),
    (24, "flame coating", "cosmologist", "Enchanter 3"),
    (24, "weapon enchanting", "cosmologist", "Enchanter 3"),
    (27, "word of recall", "cosmologist", "Navigator 4"),
    (30, "freezing touch", "cosmologist", "Enchanter 4"),
    (34, "star recall", "cosmologist", "Navigator 5 (Whisper's recall)"),
    (38, "remove enchantment", "cosmologist", "Enchanter 5"),
    (38, "armor enchanting", "cosmologist", "Enchanter 5"),
    (42, "relocate", "cosmologist", "Navigator 6"),
    (46, "strengthen armor", "cosmologist", "Enchanter 6"),
    (50, "empower weapon", "cosmologist", "Enchanter 7"),
    (55, "enchant armor", "cosmologist", "Enchanter 8"),
    (60, "summon", "cosmologist", "Navigator 10"),
    (65, "protect armor", "cosmologist", "Enchanter 10"),
    (70, "party summon", "cosmologist", "Master Navigators 10"),
    # Master Enchanter: permanent enchants, late
    (78, "create enchantment stone", "cosmologist", "Master Enchanter 2"),
    (84, "disenchant armor", "cosmologist", "Master Enchanter 3"),
    (90, "disenchant weapon", "cosmologist", "Master Enchanter 4"),
    (95, "mastery of enchanting", "cosmologist", "Master Enchanter 5"),
    (100, "enchant person", "cosmologist", "HOLM late whole person enchant"),
]

SPELLS = {
    "light", "darkness", "heavy weight", "identify", "shrink weapon",
    "create navigation stone", "enlarge weapon", "guild portal",
    "mystifying levitation", "flame coating", "word of recall",
    "freezing touch", "star recall", "remove enchantment", "relocate",
    "strengthen armor", "empower weapon", "enchant armor", "summon",
    "protect armor", "party summon", "create enchantment stone",
    "disenchant armor", "disenchant weapon", "enchant person",
}

DESCRIPTIONS = {
    "light": "light the room with a snap of the fingers",
    "darkness": "snuff the light out again",
    "sleight of hand": "pick things up without being noticed",
    "punch": "a plain punch for when the knife is elsewhere",
    "piercing weapons": "fight properly with knives and rapiers",
    "honor of the gods": "recover endurance faster",
    "essence eye": "sense when queued actions will fire",
    "leaping attack": "leap in for a hard strike, risky on a fumble",
    "acrobat stance": "balanced footing, harder to hit",
    "stealth": "move unseen",
    "limber up": "stretch into better strength, dexterity and stamina",
    "trick punch": "a dirty punch that can stun",
    "tumbling": "roll away from physical and magical blows",
    "storytelling": "hold attention, songs last longer",
    "disillusionment": "end your own songs on yourself",
    "refresh songs": "refresh every song you sang that is still playing",
}


def unlock_table(path=None):
    """[(ability, level)] for the menu, sorted by level then listed order."""
    rows = []
    for idx, (lvl, ab, p, _src) in enumerate(UNLOCKS):
        if path and p not in ("acrobat", path):
            continue
        rows.append((ab, lvl, idx))
    rows.sort(key=lambda r: (r[1], r[2]))
    return [(ab, lvl) for ab, lvl, _ in rows]


def unlock_level(ability):
    for lvl, ab, _p, _s in UNLOCKS:
        if ab == ability:
            return lvl
    return None


def ability_path(ability):
    for _lvl, ab, p, _s in UNLOCKS:
        if ab == ability:
            return p
    return None


# ------------------------------------------------------------------ state
def _gl(char, guild):
    try:
        from world import guild_menu as GM
        return int(GM.guild_level_of(char, guild) or 0)
    except Exception:
        return 0


def is_wayfarer(char):
    try:
        from world import guild_lineup as GL
        if GL.is_wayfarer(char):
            return True
    except Exception:
        pass
    cls = getattr(char.db, "char_class", None)
    mains = list(getattr(char.db, "main_guilds", None) or [])
    return cls in ("Wayfarer", "Gilded Troupe", "Cosmologist") or "Gilded Troupe" in mains or "Cosmologist" in mains


def level(char):
    """Wayfarer guild level. Old Gilded Troupe and Cosmologist characters
    (20 level guilds) are scaled up by five so their progress still counts."""
    lv = _gl(char, "Wayfarer")
    old = max(_gl(char, "Gilded Troupe"), _gl(char, "Cosmologist"))
    return max(lv, min(MAX_LEVEL, old * 5))


def path_of(char):
    p = getattr(char.db, "wayfarer_path", None)
    if p in ("bard", "cosmologist"):
        return p
    cls = getattr(char.db, "char_class", None)
    if cls == "Cosmologist":
        return "cosmologist"
    if cls == "Gilded Troupe":
        return "bard"
    return None


def path_open_level(path):
    return BARD_PATH_LEVEL if path == "bard" else COSMO_PATH_LEVEL


def knows(char, ability):
    """True if char is a Wayfarer (or old Bard or Cosmologist) of the right
    level, and on the right path. With no path chosen, both paths are open
    so existing characters keep everything they had."""
    if not is_wayfarer(char):
        return False
    need = unlock_level(ability)
    if need is None:
        return False
    if level(char) < need:
        return False
    p = ability_path(ability)
    chosen = path_of(char)
    if p in ("bard", "cosmologist") and chosen and chosen != p:
        return False
    return True


def not_known_msg(char, ability):
    if not is_wayfarer(char):
        return "That is a Wayfarer art."
    need = unlock_level(ability)
    p = ability_path(ability)
    chosen = path_of(char)
    if p in ("bard", "cosmologist") and chosen and chosen != p:
        other = "Bard" if p == "bard" else "Cosmologist"
        return "%s belongs to the %s path. You walk the other one." % (ability, other)
    return "You learn %s at Wayfarer guild level %s." % (ability, need)


def spend(char, sp=0, ep=0):
    cur_sp = int(getattr(char.db, "sp", 0) or 0)
    if cur_sp < sp:
        char.msg("You need %d spell points for that. You have %d." % (sp, cur_sp))
        return False
    if ep:
        cur_ep = getattr(char.db, "ep", None)
        if cur_ep is not None and int(cur_ep or 0) < ep:
            char.msg("You need %d endurance for that. You have %d." % (ep, int(cur_ep or 0)))
            return False
        if cur_ep is not None:
            char.db.ep = int(cur_ep or 0) - ep
    char.db.sp = cur_sp - sp
    return True


def party_here(char):
    """Party members in the same room, including char."""
    try:
        from world import party_system
        room = char.location
        party = party_system.party_of(char)
        if not party:
            return [char]
        out = [m for m in party_system.members_of(party) if m.location == room]
        if char not in out:
            out.append(char)
        return out
    except Exception:
        return [char]


def _handler(obj):
    try:
        from evennia.contrib.rpg.buffs import BuffHandler
        h = getattr(obj, "buffs", None)
        if isinstance(h, BuffHandler):
            return h
        return BuffHandler(obj)
    except Exception:
        return None


def get_buff(obj, key):
    h = _handler(obj)
    if h is None:
        return None
    try:
        b = h.get(key)
    except Exception:
        return None
    if b is None:
        return None
    try:
        if b.timeleft is not None and b.timeleft <= 0:
            return None
    except Exception:
        pass
    return b


def pick(pool, rng=None):
    return (rng or random).choice(pool)


# ------------------------------------------------------------------ buffs
from evennia.contrib.rpg.buffs import BaseBuff  # noqa: E402


class WayfarerSongBuff(BaseBuff):
    """One Bard song on one listener. One stack per song."""
    duration = 1200
    refresh = True
    unique = True
    cache = {"song": "", "power": 1.0, "bard": "", "bard_id": 0, "party": False}

    def at_expire(self, *args, **kwargs):
        try:
            song = self.cache.get("song", "")
            line = SONG_END.get(song)
            if line:
                self.owner.msg(line)
        except Exception:
            pass


class WayfarerDrinkBuff(BaseBuff):
    duration = 900
    refresh = True
    unique = True
    cache = {"drink": "", "power": 0.0}


class WayfarerWardBuff(BaseBuff):
    duration = 900
    refresh = True
    unique = True
    cache = {"ward": "", "power": 0.0}


class AcrobatBuff(BaseBuff):
    duration = 600
    refresh = True
    unique = True
    cache = {"art": ""}


# ------------------------------------------------------------------ songs
# effect: blades (damage), iron (guard), clarity (SP regen), vigor (HP regen),
# stats (plain stat lift, shown on songs)
SONG_SECONDS = 1200  # 20 minutes: Bard songs are long
PARTY_SONG_SECONDS = 1500

SONGS = {
    # key: (ability, name, effect, party, sp, ep)
    "beholder": ("eye of the beholder", "Eye of the Beholder", "stats", False, 20, 20),
    "streets": ("song of the streets", "Song of the Streets", "vigor", False, 20, 20),
    "arabidopsis": ("legend of arabidopsis", "Legend of Arabidopsis", "clarity", False, 22, 22),
    "grithmal": ("grithmals chant", "Grithmal's Chant", "iron", False, 22, 22),
    "mitra": ("hymn to mitra", "Hymn to Mitra", "clarity", False, 24, 24),
    "sinbad": ("song of sinbad", "Song of Sinbad", "vigor", False, 24, 24),
    "mithren": ("mithrens warsong", "Mithren's Warsong", "blades", False, 26, 26),
    "endowment": ("epic of endowment", "Epic of Endowment", "vigor", False, 26, 26),
    "spirit": ("song of spirit", "Song of Spirit", "clarity", False, 28, 28),
    "honor": ("hymn of honor", "Hymn of Honor", "vigor", False, 28, 28),
    "warsong": ("warsong", "Warsong", "blades", False, 12, 0),
    "clarity": ("hymn of clarity", "Hymn of Clarity", "clarity", False, 12, 0),
    "rawknrhol": ("hymn of rawknrhol", "Hymn of Rawknrhol", "blades", True, 40, 40),
    "enlightenment": ("hymn of enlightenment", "Hymn of Enlightenment", "clarity", True, 40, 40),
    "ona": ("ode to ona", "Ode to Ona", "clarity", False, 30, 30),
    "secs": ("legend of secs", "Legend of Secs", "vigor", False, 30, 30),
    "kreativ": ("glory of kreativ", "Glory of Kreativ", "iron", False, 30, 30),
    "aurvex": ("epic of aurvex", "Epic of Aurvex", "blades", False, 32, 32),
    "sear": ("legend of sear", "Legend of Sear", "blades", False, 32, 32),
    "athol": ("allegory of athol", "Allegory of Athol", "clarity", True, 45, 45),
    "achman": ("tale of achman", "Tale of Achman", "blades", True, 45, 45),
    "psalm": ("psalm of protection", "Psalm of Protection", "iron", True, 45, 45),
    "destruction": ("song of destruction", "Song of Destruction", "blades", True, 50, 50),
    "resilience": ("song of resilience", "Song of Resilience", "iron", True, 50, 50),
    "ballad": ("glory ballad", "Glory Ballad", "blades", True, 14, 0),
}

SONG_ALIASES = {
    "eye of the beholder": "beholder", "beholder": "beholder",
    "song of the streets": "streets", "streets": "streets",
    "legend of arabidopsis": "arabidopsis", "arabidopsis": "arabidopsis",
    "grithmals chant": "grithmal", "grithmal's chant": "grithmal", "grithmal": "grithmal",
    "hymn to mitra": "mitra", "mitra": "mitra",
    "song of sinbad": "sinbad", "sinbad": "sinbad",
    "mithrens warsong": "mithren", "mithren's warsong": "mithren", "mithren": "mithren",
    "epic of endowment": "endowment", "endowment": "endowment",
    "song of spirit": "spirit", "spirit": "spirit",
    "hymn of honor": "honor", "honor": "honor",
    "warsong": "warsong",
    "hymn": "clarity", "hymn of clarity": "clarity", "clarity": "clarity",
    "hymn of rawknrhol": "rawknrhol", "rawknrhol": "rawknrhol", "party": "rawknrhol",
    "hymn of enlightenment": "enlightenment", "enlightenment": "enlightenment",
    "ode to ona": "ona", "ona": "ona",
    "legend of secs": "secs", "secs": "secs",
    "glory of kreativ": "kreativ", "kreativ": "kreativ",
    "epic of aurvex": "aurvex", "aurvex": "aurvex",
    "legend of sear": "sear", "sear": "sear",
    "allegory of athol": "athol", "athol": "athol",
    "tale of achman": "achman", "achman": "achman",
    "psalm of protection": "psalm", "psalm": "psalm",
    "song of destruction": "destruction", "destruction": "destruction",
    "song of resilience": "resilience", "resilience": "resilience",
    "ballad": "ballad", "glory ballad": "ballad",
}

SONG_START = [
    "{bard} clears a throat that did not need clearing and begins {song}.",
    "{bard} starts {song}, and the room decides to listen.",
    "{bard} sings {song} with the confidence of someone owed money.",
    "{bard} picks out {song}. A few notes escape and are never found.",
    "{bard} begins {song}, slowly, as if the song might bolt.",
    "{bard} launches into {song}. The nearest chair looks moved.",
    "{bard} sings {song} to {target}, who pretends not to enjoy it.",
    "{bard} gives {target} {song}, free of charge and free of modesty.",
    "{bard} hums the first bar of {song} and then commits to the rest.",
    "{bard} performs {song}. Somewhere a critic quietly leaves.",
    "{bard} strikes up {song}, and the air feels slightly more on your side.",
    "{bard} sings {song} as if it were the only song ever written.",
    "{bard} offers {song}. Refusing would be rude, so nobody does.",
    "{bard} plays {song} with two fingers and a great deal of nerve.",
    "{bard} begins {song}. The monsters outside have not been consulted.",
    "{bard} sings {song}, and for a moment everyone stands straighter.",
    "{bard} rolls into {song} like a cart down a hill.",
    "{bard} sings {song}. It is longer than it needs to be, which is the point.",
    "{bard} starts {song}, and the tune settles over {target} like a coat.",
    "{bard} performs {song} with the calm of a person who has practised.",
    "{bard} sings {song}, hitting most of the notes and all of the feeling.",
    "{bard} gives the room {song}. The room accepts.",
]

SONG_PARTY_START = [
    "{bard} raises {song} for the whole party. Nobody is left out, not even the dog.",
    "{bard} sings {song}, loud enough for everyone here to catch it.",
    "{bard} carries {song} across the party like a banner.",
    "{bard} starts {song}. The party finds itself singing the chorus.",
    "{bard} lifts {song} over the group, and the group stands under it.",
    "{bard} sings {song} to everyone present, with no favourites.",
]

SONG_REFRESH = [
    "{bard} picks {song} back up before it can fade.",
    "{bard} slides {song} into another verse without a pause.",
    "{bard} refreshes {song}, louder, in case anyone forgot.",
    "{bard} starts {song} again. The tune is grateful.",
]

SONG_END = {
    "beholder": "Eye of the Beholder fades. You are, once again, yourself.",
    "mithren": "Mithren's Warsong fades. The goblins of Blackavar remain defeated.",
    "rawknrhol": "The Hymn of Rawknrhol fades. The party is ordinary again.",
}
SONG_END_DEFAULT = "The song fades, and the quiet returns."


def resolve_song(text):
    text = " ".join((text or "").lower().split())
    if not text:
        return None
    if text in SONG_ALIASES:
        return SONG_ALIASES[text]
    hits = [k for a, k in SONG_ALIASES.items() if a.startswith(text)]
    if len(set(hits)) == 1:
        return hits[0]
    return None


def song_buff_key(song):
    return "wayfarer_song_%s" % song


def song_duration(char, party=False):
    base = PARTY_SONG_SECONDS if party else SONG_SECONDS
    if knows(char, "storytelling"):
        base = int(base * 1.25)
    return base


def known_songs(char):
    out = []
    for key, (ability, name, _e, party, _sp, _ep) in SONGS.items():
        if ability == "glory ballad":
            if is_wayfarer(char) and level(char) >= 8 and path_of(char) != "cosmologist":
                out.append(key)
            continue
        if knows(char, ability):
            out.append(key)
    order = [ab for _l, ab, _p, _s in UNLOCKS]
    out.sort(key=lambda k: order.index(SONGS[k][0]) if SONGS[k][0] in order else 99)
    return out


def songs_text(char):
    lines = ["Your songs (sing <song> [person], sing refresh):"]
    for key in known_songs(char):
        ability, name, effect, party, sp, ep = SONGS[key]
        scope = "party" if party else "one person"
        lines.append("  %s: %s, %d SP" % (name, scope, sp))
    if len(lines) == 1:
        lines.append("  none yet")
    return "\n".join(lines)


def _power(char):
    lv = level(char)
    p = 0.6 + 0.4 * min(1.0, lv / 60.0)
    if knows(char, "storytelling"):
        p += 0.05
    return round(min(1.1, p), 3)


def _apply_song(bard, target, song, duration, party):
    h = _handler(target)
    if h is None:
        return False
    key = song_buff_key(song)
    refreshed = get_buff(target, key) is not None
    h.add(WayfarerSongBuff, key=key, duration=duration, to_cache={
        "song": song, "power": _power(bard), "bard": bard.key,
        "bard_id": int(getattr(bard, "id", 0) or 0), "party": party,
    })
    return refreshed


def sing(bard, args, rng=None):
    """Returns (handled, message). handled False means: not a Wayfarer song,
    let the older Bard song command answer."""
    args = (args or "").strip()
    low = " ".join(args.lower().split())
    if not is_wayfarer(bard):
        return False, None
    # Old Gilded Troupe bards keep the older party songs (blades, iron,
    # clarity, vigor) and their song list.
    _mains = list(getattr(bard.db, "main_guilds", None) or [])
    legacy = (getattr(bard.db, "char_class", None) == "Gilded Troupe" or "Gilded Troupe" in _mains) and "Wayfarer" not in list(getattr(bard.db, "main_guilds", None) or [])
    if legacy and (low in ("", "list", "songs") or low.split(" ")[0] in ("blades", "iron", "clarity", "vigor", "blade", "vigour") or low in ("song of blades", "song of iron", "song of clarity", "song of vigor", "song of vigour")):
        return False, None
    if low in ("", "list", "songs"):
        return True, songs_text(bard)
    if low in ("refresh", "refresh songs", "encore"):
        return True, refresh_songs(bard, rng)
    song_text, target_text = low, ""
    if " to " in low:
        song_text, target_text = low.split(" to ", 1)
    else:
        words = low.split()
        for n in range(len(words), 0, -1):
            if resolve_song(" ".join(words[:n])):
                song_text = " ".join(words[:n])
                target_text = " ".join(words[n:])
                break
    song = resolve_song(song_text)
    if song is None:
        return False, None
    ability, name, effect, party, sp, ep = SONGS[song]
    if song == "ballad":
        if not (level(bard) >= 8 and path_of(bard) != "cosmologist"):
            return True, "You learn the glory ballad at Wayfarer guild level 8."
    elif not knows(bard, ability):
        if ability in ("warsong", "hymn of clarity") and level(bard) >= (5 if ability == "warsong" else 7):
            pass
        else:
            return True, not_known_msg(bard, ability)
    if party:
        listeners = party_here(bard)
    else:
        if target_text:
            target = bard.search(target_text)
            if not target:
                return True, None
            if target.location != bard.location:
                return True, "They are not here to hear it."
            listeners = [target]
        else:
            listeners = party_here(bard) if level(bard) >= PARTY_SONG_LEVEL and song in ("warsong", "clarity") else [bard]
    if not spend(bard, sp, ep):
        return True, None
    duration = song_duration(bard, party)
    refreshed_any = False
    for m in listeners:
        if _apply_song(bard, m, song, duration, party):
            refreshed_any = True
    if party or len(listeners) > 1:
        line = pick(SONG_PARTY_START, rng).format(bard=bard.key, song=name)
    else:
        tgt = listeners[0]
        line = pick(SONG_START, rng).format(bard=bard.key, song=name,
                                            target="you" if tgt is bard else tgt.key)
    mins = duration // 60
    bard.msg("You sing %s. It lasts about %d minutes." % (name, mins))
    for m in listeners:
        if m is not bard:
            m.msg(line)
    if refreshed_any:
        for m in listeners:
            m.msg(pick(SONG_REFRESH, rng).format(bard=bard.key, song=name))
    if bard.location:
        bard.location.msg_contents(line, exclude=list(listeners) + [bard])
    _remember_performance(bard, song, listeners)
    return True, None


def _remember_performance(bard, song, listeners):
    log = list(getattr(bard.db, "wayfarer_performances", None) or [])
    for m in listeners:
        log.append((time.time(), song, m.key))
    bard.db.wayfarer_performances = log[-30:]


def refresh_songs(bard, rng=None):
    """Refresh every song this bard sang that is still playing on the party
    or on anyone in the room. One command, small cost."""
    if not is_wayfarer(bard):
        return "That is a Wayfarer art."
    targets = list(party_here(bard))
    if bard.location:
        for o in bard.location.contents:
            if o not in targets and getattr(o, "db", None) is not None and hasattr(o.db, "hp") and not getattr(o.db, "is_monster", False):
                targets.append(o)
    todo = []
    for m in targets:
        h = _handler(m)
        if h is None:
            continue
        try:
            _all = h.all
            buffs = list(_all.values()) if isinstance(_all, dict) else list(_all)
        except Exception:
            buffs = []
        for b in buffs:
            try:
                if not str(getattr(b, "buffkey", None) or getattr(b, "key", "")).startswith("wayfarer_song_"):
                    continue
                if int(b.cache.get("bard_id", 0) or 0) != int(bard.id or 0):
                    continue
                todo.append((m, b.cache.get("song", ""), bool(b.cache.get("party", False))))
            except Exception:
                continue
    if not todo:
        return "None of your songs are still playing here."
    cost = 4 * len(todo)
    if not spend(bard, cost):
        return None
    names = []
    for m, song, party in todo:
        if song not in SONGS:
            continue
        _apply_song(bard, m, song, song_duration(bard, party), party)
        names.append("%s on %s" % (SONGS[song][1], "you" if m is bard else m.key))
    return "You refresh %d song%s: %s." % (len(names), "" if len(names) == 1 else "s", ", ".join(names))


def active_songs(char):
    out = []
    h = _handler(char)
    if h is None:
        return out
    try:
        _all = h.all
        buffs = list(_all.values()) if isinstance(_all, dict) else list(_all)
    except Exception:
        return out
    for b in buffs:
        try:
            key = str(getattr(b, "buffkey", None) or getattr(b, "key", ""))
            if key.startswith("wayfarer_song_"):
                out.append((key[len("wayfarer_song_"):], int(b.timeleft or 0), float(b.cache.get("power", 1.0))))
        except Exception:
            continue
    return out


def _effect_power(char, effect):
    best = 0.0
    for song, _left, power in active_songs(char):
        spec = SONGS.get(song)
        if spec and spec[2] == effect:
            best = max(best, power)
    return best


def blades_bonus(char):
    p = _effect_power(char, "blades")
    return 0.0 if p <= 0 else 0.10 * p


def iron_bonus(char):
    p = _effect_power(char, "iron")
    return 0.0 if p <= 0 else 0.10 * p


def clarity_bonus(char):
    p = _effect_power(char, "clarity")
    return 0.0 if p <= 0 else 0.30 * p


def vigor_bonus(char):
    p = _effect_power(char, "vigor")
    return 0.0 if p <= 0 else 0.30 * p


def disillusion(char):
    if not knows(char, "disillusionment"):
        return not_known_msg(char, "disillusionment")
    h = _handler(char)
    n = 0
    for song, _l, _p in active_songs(char):
        try:
            h.remove(song_buff_key(song))
            n += 1
        except Exception:
            pass
    return "You end %d song%s on yourself." % (n, "" if n == 1 else "s")


def recent_performances(char, target=None):
    if not knows(char, "recent performances"):
        return not_known_msg(char, "recent performances")
    target = target or char
    rows = []
    for song, left, _p in active_songs(target):
        rows.append("  %s: %d min left" % (SONGS.get(song, (0, song))[1], max(1, left // 60)))
    head = "Songs still playing on %s:" % ("you" if target is char else target.key)
    return "\n".join([head] + (rows or ["  none"]))


# ------------------------------------------------------------------ acrobat
ACROBAT_LINES = {
    "light": [
        "You snap your fingers. The dark gives up without a fight.",
        "You snap your fingers and light arrives, slightly late but willing.",
        "Light blooms at your fingertips, pleased to be invited.",
        "You snap. The shadows leave the room in an orderly fashion.",
    ],
    "darkness": [
        "You snap your fingers. The light takes the hint.",
        "Darkness folds in, quietly, like a curtain with manners.",
        "You snap, and the room forgets it was ever lit.",
        "The light goes out. You look innocent, which fools nobody.",
    ],
    "sleight": [
        "Your hand moves. The object is elsewhere. Nobody saw the middle.",
        "You palm it with the ease of long practice and no shame.",
        "It was there. Now it is yours. The room has no comment.",
    ],
    "essence eye": [
        "You narrow your eyes. The rhythm of the fight becomes readable.",
        "You watch the pauses between blows and learn their timing.",
        "The fight slows down for your eyes only.",
    ],
    "stealth": [
        "You step where the floor does not complain.",
        "You become a rumour of a person.",
        "You slip into the quiet part of the room.",
    ],
}

TRICK_PUNCH_LINES = [
    "You throw a trick punch. It lands where it was not expected.",
    "Your fist takes a shortcut past the guard.",
    "You feint high and punch low, which is the oldest trick and still works.",
    "A dirty little punch, delivered with a clean conscience.",
]

TUMBLE_LINES = [
    "You tumble aside. The blow hits the space you just left.",
    "You roll under the swing and come up somewhere safer.",
    "You fold, spin and unfold, and the attack misses all three.",
]


def acrobat_art(char, art):
    if not knows(char, art):
        return not_known_msg(char, art)
    if art in ("light", "darkness"):
        if not spend(char, 4):
            return None
        if char.location:
            char.location.db.wayfarer_lit = (art == "light")
    elif art == "limber up":
        if not spend(char, 0, 10):
            return None
        h = _handler(char)
        if h:
            h.add(AcrobatBuff, key="wayfarer_limber", duration=900, to_cache={"art": "limber up"})
        return "You limber up. Everything bends a little better than before."
    elif art == "acrobat stance":
        h = _handler(char)
        if h:
            h.add(AcrobatBuff, key="wayfarer_stance", duration=1800, to_cache={"art": "acrobat stance"})
        return "You settle into the acrobat stance, light on your feet."
    pool = ACROBAT_LINES.get(art) or ACROBAT_LINES.get(art.replace("sleight of hand", "sleight"))
    return pick(pool) if pool else "You use %s." % art


def trick_punch(char, target, rng=None):
    rng = rng or random
    if not knows(char, "trick punch"):
        return not_known_msg(char, "trick punch")
    if target is None:
        return "Trick punch whom?"
    if not spend(char, 0, 8):
        return None
    dmg = 4 + level(char) // 2 + rng.randint(0, 4)
    try:
        target.db.hp = int(target.db.hp or 0) - dmg
    except Exception:
        pass
    line = "%s (%d damage)" % (pick(TRICK_PUNCH_LINES, rng), dmg)
    # Percentage stun, never perma: combat_control enforces immunity windows.
    chance = min(0.30, 0.12 + level(char) * 0.002)
    if rng.random() < chance:
        try:
            from world import combat_control
            res = combat_control.apply_stun(target, rounds=1, attacker=char)
            if res.get("applied"):
                line += " The trick punch leaves %s stunned." % target.key
        except Exception:
            pass
    return line


def acrobat_dodge_bonus(char):
    """Agile: acrobats dodge more. Small, capped."""
    try:
        if not is_wayfarer(char):
            return 0.0
        lv = level(char)
        bonus = 0.03 + min(0.05, lv * 0.002)
        if get_buff(char, "wayfarer_stance") is not None:
            bonus += 0.03
        if lv >= 20:
            bonus += 0.03  # tumbling
        return min(0.14, bonus)
    except Exception:
        return 0.0


def acrobat_taken_mult(char):
    """Fragile: acrobats take a little more damage. Tumbling softens it."""
    try:
        if not is_wayfarer(char):
            return 1.0
        mult = 1.12
        if level(char) >= 20:
            mult = 1.06
        return mult
    except Exception:
        return 1.0


# ------------------------------------------------------------------ bartender
DRINKS = {
    # key: (ability, name, effect, value in gold)
    "inspiration": ("drink of inspiration", "drink of inspiration", "spells", 40),
    "feast": ("hearty feast", "hearty feast", "food", 15),
    "putrid": ("putrid drink", "putrid drink", "regen stop", 30),
    "motivation": ("drink of motivation", "drink of motivation", "skills", 40),
    "foul": ("foul drink", "foul drink", "hinder", 30),
}

BREW_LINES = [
    "You mix {drink}. It smells like ambition and citrus.",
    "You brew {drink}. The flask fogs up, embarrassed.",
    "You bottle {drink}. It settles with a small, confident sigh.",
    "You shake {drink} until it agrees to be a drink.",
    "You pour {drink}. It is the colour of a decision.",
    "You finish {drink} and hold it up to the light. The light declines.",
    "You brew {drink}, tasting nothing, because you know better.",
    "{drink} is ready. It looks harmless, which is how it gets you.",
    "You cork {drink}. The cork seems relieved.",
    "You stir {drink} three times clockwise and once for luck.",
    "You decant {drink}. Somewhere a tavern keeper nods.",
    "You label {drink} carefully, because the last one was a mistake.",
    "You brew {drink}. It bubbles once, politely.",
    "You finish {drink}. It is stronger than it looks, and it looks strong.",
    "You bottle {drink} and wipe the rim, like a professional.",
    "You mix {drink}. The spoon comes out cleaner than it went in.",
    "You brew {drink} with the patience of someone paid by the bottle.",
    "You pour {drink}. It glows faintly, or perhaps that is the lamp.",
    "You make {drink}. It will sell, and it knows it.",
    "You finish {drink}. A good drink, and a better price.",
    "You cork {drink} and set it down as if it might run.",
]


def resolve_drink(text):
    text = " ".join((text or "").lower().split())
    table = {
        "inspiration": "inspiration", "drink of inspiration": "inspiration",
        "feast": "feast", "hearty feast": "feast",
        "putrid": "putrid", "putrid drink": "putrid",
        "motivation": "motivation", "drink of motivation": "motivation",
        "foul": "foul", "foul drink": "foul",
    }
    if text in table:
        return table[text]
    hits = {v for k, v in table.items() if k.startswith(text)} if text else set()
    return hits.pop() if len(hits) == 1 else None


def brew(char, text):
    key = resolve_drink(text)
    if not key:
        known = [DRINKS[k][1] for k in DRINKS if knows(char, DRINKS[k][0])]
        return "Brew what? You can brew: %s." % (", ".join(known) or "nothing yet")
    ability, name, effect, value = DRINKS[key]
    if not knows(char, ability):
        return not_known_msg(char, ability)
    if not spend(char, 15):
        return None
    from evennia.utils.create import create_object
    item = create_object("typeclasses.items.GameItem", key=name, location=char)
    item.db.consumable_type = "flask"
    item.db.wayfarer_drink = key
    item.db.value = value * 2  # shops pay half of value
    item.db.brewed_by = char.key
    item.db.desc = "A labelled flask of %s, brewed by %s. Drink it, or sell it for gold." % (name, char.key)
    item.aliases.add(key)
    return pick(BREW_LINES).format(drink=name)


def drink_item(char, item):
    """Apply a brewed drink. Returns message."""
    key = getattr(item.db, "wayfarer_drink", None)
    if key not in DRINKS:
        return None
    ability, name, effect, _v = DRINKS[key]
    h = _handler(char)
    if key in ("inspiration", "motivation"):
        # Only one inspiration or motivation drink active at a time.
        for other in ("inspiration", "motivation"):
            if get_buff(char, "wayfarer_drink_%s" % other) is not None and h:
                try:
                    h.remove("wayfarer_drink_%s" % other)
                except Exception:
                    pass
        if h:
            h.add(WayfarerDrinkBuff, key="wayfarer_drink_%s" % key, duration=900,
                  to_cache={"drink": key, "power": 0.10})
        item.delete()
        return "You drink the %s. Your %s come easier for a while." % (name, effect)
    if key == "feast":
        mx = int(getattr(char.db, "max_hp", 0) or 0)
        char.db.hp = min(mx, int(getattr(char.db, "hp", 0) or 0) + max(5, mx // 10))
        item.delete()
        return "You eat the hearty feast. It is hearty, and it is a feast."
    item.delete()
    return "You drink the %s. It is meant for monsters, and your stomach files a complaint." % name


def throw_drink(char, text):
    """throw <putrid|foul> at <monster>"""
    low = " ".join((text or "").lower().split())
    target_text = ""
    if " at " in low:
        low, target_text = low.split(" at ", 1)
    elif " " in low:
        low, target_text = low.split(" ", 1)
    key = resolve_drink(low)
    if key not in ("putrid", "foul"):
        return "Throw a putrid drink or a foul drink at a monster."
    ability = DRINKS[key][0]
    if not knows(char, ability):
        return not_known_msg(char, ability)
    flask = None
    for o in char.contents:
        if getattr(o.db, "wayfarer_drink", None) == key:
            flask = o
            break
    if flask is None:
        return "You have no %s. Brew one first." % DRINKS[key][1]
    if not target_text:
        return "Throw it at whom?"
    target = char.search(target_text)
    if not target:
        return None
    flask.delete()
    until = time.time() + 120
    if key == "putrid":
        target.db.regen_stopped_until = until
        return "You hurl the putrid drink over %s. Its wounds stop closing." % target.key
    target.db.fouled_until = until
    return "You splash the foul drink over %s. Its limbs turn sluggish." % target.key


def appraisal(char, item):
    if not knows(char, "appraisal"):
        return not_known_msg(char, "appraisal")
    if item is None:
        return "Appraise what?"
    val = int(getattr(item.db, "value", 0) or 0)
    try:
        from world import evennia_systems
        shop = int(evennia_systems.sell_value(item) or 0)
    except Exception:
        shop = max(1, val // 2)
    return "%s: worth about %d gold, a shop pays about %d gold." % (item.key, max(val, shop * 2), shop)


# ------------------------------------------------------------------ cosmologist
TEMP_ENCHANT_SECONDS = 3600  # temporary enchants last a long session
LATE_PERSON_LEVEL = 100

# enchant name -> (ability, slot, applies to, effect)
ENCHANTS = {
    "shrink weapon": ("shrink weapon", "size", "weapon", "lighter, for weaker arms"),
    "enlarge weapon": ("enlarge weapon", "size", "weapon", "heavier, hits harder"),
    "flame coating": ("flame coating", "coating", "weapon", "adds fire"),
    "freezing touch": ("freezing touch", "coating", "weapon", "adds cold"),
    "empower weapon": ("empower weapon", "power", "weapon", "more damage"),
    "strengthen armor": ("strengthen armor", "reinforce", "armor", "sturdier"),
    "enchant power": ("enchant armor", "stat", "armor", "power: strength and health"),
    "enchant speed": ("enchant armor", "stat", "armor", "speed: dexterity and stamina"),
    "enchant wit": ("enchant armor", "stat", "armor", "wit: intelligence, wisdom and spell recovery"),
    "protect elemental": ("protect armor", "protection", "armor", "elemental protection"),
    "protect magical": ("protect armor", "protection", "armor", "magical protection"),
    "protect mystical": ("protect armor", "protection", "armor", "mystical protection"),
}

ENCHANT_LINES = [
    "You trace a line of starlight along {item}. It accepts {ench}.",
    "You murmur over {item}. It takes {ench} and says nothing.",
    "Runes settle into {item}. {ench} holds, for now.",
    "You work {ench} into {item}, patiently, like a jeweller with a grudge.",
    "{item} warms under your hands and keeps {ench}.",
    "You press a thumb to {item}. {ench} sinks in.",
    "The stars lend {item} a little of their patience. {ench} takes.",
    "You finish {ench} on {item}. It looks the same, which is how you know it worked.",
    "{item} hums once. {ench} is in place.",
    "You tie a small knot of light around {item}. {ench} stays tied.",
    "You breathe on {item}. Frost, fire or neither, {ench} settles.",
    "{item} accepts {ench} with the dignity of good craftsmanship.",
    "You chalk a sign on {item}. The sign fades. {ench} does not.",
    "You lay {ench} into {item}, one careful stroke at a time.",
    "{item} drinks in {ench} like dry ground drinks rain.",
    "You close your hand around {item}. When you open it, {ench} is there.",
    "A faint ring of moonlight circles {item}. {ench} is done.",
    "You whisper to {item}. It listens, and takes {ench}.",
    "{item} is finished. {ench} sits on it like a well made coat.",
    "You set {ench} into {item}. The work is quiet and complete.",
    "You polish {item} with starlight. {ench} remains when the shine fades.",
]

SLOT_FULL_LINES = [
    "But that {kind} is already enchanted there! Remove the enchantment first.",
    "{item} already holds an enchantment in that slot.",
    "That slot on {item} is taken. Nothing stacks there.",
]


def is_weapon(item):
    if getattr(item.db, "wielded", False):
        return True
    cat = str(getattr(item.db, "category", "") or "").lower()
    if cat == "weapon":
        return True
    return bool(getattr(item.db, "damage", None) or getattr(item.db, "dmg_max", None)) and cat != "armor"


def item_kind(item):
    return "weapon" if is_weapon(item) else "armor"


def _slots(item):
    s = getattr(item.db, "wayfarer_enchants", None)
    # Evennia wraps saved dicts in _SaverDict, which is a Mapping, not a dict.
    return dict(s) if isinstance(s, Mapping) else {}


def active_enchants(item, now=None):
    now = now or time.time()
    out = {}
    slots = _slots(item)
    changed = False
    for slot, rec in slots.items():
        if not isinstance(rec, Mapping):
            changed = True
            continue
        until = rec.get("until")
        if rec.get("permanent") or until is None or float(until) > now:
            out[slot] = rec
        else:
            changed = True
    if changed:
        item.db.wayfarer_enchants = out
    return out


def resolve_enchant(text):
    text = " ".join((text or "").lower().split())
    if text in ENCHANTS:
        return text
    short = {
        "shrink": "shrink weapon", "enlarge": "enlarge weapon",
        "flame": "flame coating", "freezing": "freezing touch", "freeze": "freezing touch",
        "empower": "empower weapon", "strengthen": "strengthen armor",
        "power": "enchant power", "speed": "enchant speed", "wit": "enchant wit",
        "elemental": "protect elemental", "magical": "protect magical", "mystical": "protect mystical",
        "enchant armor power": "enchant power", "enchant armor speed": "enchant speed",
        "enchant armor wit": "enchant wit",
    }
    if text in short:
        return short[text]
    return None


def enchant_item(char, item, ench, permanent=False):
    if item is None:
        return "Enchant what?"
    spec = ENCHANTS.get(ench)
    if not spec:
        return None
    ability, slot, applies, desc = spec
    if not knows(char, ability):
        return not_known_msg(char, ability)
    kind = item_kind(item)
    if applies != kind:
        return "%s only works on %s." % (ench, "a weapon" if applies == "weapon" else "armor")
    current = active_enchants(item)
    if slot in current:
        return pick(SLOT_FULL_LINES).format(kind=kind, item=item.key)
    if slot == "coating" and getattr(item.db, "magic_damage", None):
        return "%s already has magical damage. A coating will not take." % item.key
    cost = 40 if not permanent else 400
    if not spend(char, cost):
        return None
    rec = {"name": ench, "desc": desc, "permanent": bool(permanent)}
    if not permanent:
        rec["until"] = time.time() + TEMP_ENCHANT_SECONDS
    current[slot] = rec
    item.db.wayfarer_enchants = current
    line = pick(ENCHANT_LINES).format(item=item.key, ench=ench)
    if permanent:
        line += " It is permanent."
    else:
        line += " It lasts about an hour."
    return line


def remove_enchantment(char, item):
    if not knows(char, "remove enchantment"):
        return not_known_msg(char, "remove enchantment")
    if item is None:
        return "Remove enchantments from what?"
    slots = active_enchants(item)
    temp = {k: v for k, v in slots.items() if not v.get("permanent")}
    if not temp:
        return "%s has no temporary enchantments." % item.key
    if not spend(char, 30):
        return None
    item.db.wayfarer_enchants = {k: v for k, v in slots.items() if v.get("permanent")}
    return "You lift %d temporary enchantment%s from %s." % (len(temp), "" if len(temp) == 1 else "s", item.key)


def identify(char, item):
    if not knows(char, "identify"):
        return not_known_msg(char, "identify")
    if item is None:
        return "Identify what?"
    if not spend(char, 15):
        return None
    lines = ["%s (%s):" % (item.key, item_kind(item))]
    stats = getattr(item.db, "stats", None)
    if isinstance(stats, dict) and stats:
        lines.append("  stats: %s" % ", ".join("%s %s" % (k, v) for k, v in stats.items()))
    slots = active_enchants(item)
    if not slots:
        lines.append("  enchantment slots: all empty")
    for slot, rec in slots.items():
        if rec.get("permanent"):
            left = "permanent"
        else:
            left = "%d min left" % max(1, int((float(rec.get("until", 0)) - time.time()) // 60))
        lines.append("  %s slot: %s (%s)" % (slot, rec.get("name"), left))
    return "\n".join(lines)


def disenchant(char, item, kind):
    ability = "disenchant armor" if kind == "armor" else "disenchant weapon"
    if not knows(char, ability):
        return not_known_msg(char, ability)
    if item is None:
        return "Disenchant what?"
    if item_kind(item) != kind:
        return "That is not %s." % ("armor" if kind == "armor" else "a weapon")
    if getattr(item, "is_equipped", False):
        return "Take it off first."
    if not spend(char, 60):
        return None
    from evennia.utils.create import create_object
    ess = create_object("typeclasses.items.GameItem", key="magical essence", location=char)
    ess.db.value = 60
    ess.db.wayfarer_essence = True
    ess.db.desc = "A pinch of magical essence, drawn out of an item that no longer exists."
    name = item.key
    item.delete()
    char.db.wayfarer_essence_count = int(getattr(char.db, "wayfarer_essence_count", 0) or 0) + 1
    return "You unmake %s. A pinch of magical essence remains." % name


def make_enchantment_stone(char, text):
    """Late: a stone that lays a permanent enchant into one slot."""
    if not knows(char, "create enchantment stone"):
        return not_known_msg(char, "create enchantment stone")
    ench = resolve_enchant(text)
    if not ench:
        return "Create enchantment stone <enchant>, for example: create enchantment stone wit."
    essence = [o for o in char.contents if getattr(o.db, "wayfarer_essence", False)]
    if not essence:
        return "You need magical essence. Disenchant an unwanted item first."
    if not spend(char, 200):
        return None
    essence[0].delete()
    from evennia.utils.create import create_object
    stone = create_object("typeclasses.items.GameItem", key="enchantment stone of %s" % ench, location=char)
    stone.db.wayfarer_stone = ench
    stone.db.value = 400
    stone.db.desc = "A smooth stone holding a permanent %s. Use it on the right item." % ench
    return "You press magical essence into a stone. It holds a permanent %s." % ench


def use_enchantment_stone(char, stone, item):
    ench = getattr(stone.db, "wayfarer_stone", None)
    if not ench:
        return None
    if not knows(char, "create enchantment stone"):
        return not_known_msg(char, "create enchantment stone")
    msg = enchant_item(char, item, ench, permanent=True)
    if msg and ("permanent" in msg):
        stone.delete()
    return msg


def enchant_person(char, target):
    if level(char) < LATE_PERSON_LEVEL or path_of(char) == "bard":
        return "Enchanting a whole person needs Wayfarer guild level 100 on the Cosmologist path."
    if target is None:
        return "Enchant whom?"
    if not spend(char, 1500):
        return None
    count = 0
    for obj in list(target.contents):
        if getattr(obj, "is_equipped", False):
            slots = active_enchants(obj)
            slot = "power" if item_kind(obj) == "weapon" else "protection"
            if slot in slots:
                continue
            slots[slot] = {"name": "empower weapon" if slot == "power" else "protect magical",
                           "desc": "whole person enchant", "permanent": False,
                           "until": time.time() + TEMP_ENCHANT_SECONDS}
            obj.db.wayfarer_enchants = slots
            count += 1
    return "You enchant everything %s is wearing. %d pieces take the work." % (target.key, count)


def enchant_damage_bonus(char):
    """Weapon empower, enlarge and coatings add damage."""
    bonus = 0.0
    try:
        for obj in char.contents:
            if not getattr(obj.db, "wielded", False):
                continue
            slots = active_enchants(obj)
            if "power" in slots:
                bonus += 0.08
            if slots.get("size", {}).get("name") == "enlarge weapon":
                bonus += 0.05
            if "coating" in slots:
                bonus += 0.05
    except Exception:
        pass
    return bonus


def enchant_guard_bonus(char):
    bonus = 0.0
    try:
        for obj in char.contents:
            if not getattr(obj.db, "worn_slot", None):
                continue
            slots = active_enchants(obj)
            if "protection" in slots:
                bonus += 0.03
            if "reinforce" in slots:
                bonus += 0.02
    except Exception:
        pass
    return min(0.20, bonus)


def enchant_wit_regen(char):
    try:
        for obj in char.contents:
            if getattr(obj, "is_equipped", False):
                rec = active_enchants(obj).get("stat")
                if rec and rec.get("name") == "enchant wit":
                    return 0.25
    except Exception:
        pass
    return 0.0


# ------------------------------------------------------------------ travel
TRAVEL_LINES = [
    "The stars turn, and you are somewhere else.",
    "Space folds once, neatly, and lets you out.",
    "You step along a line only you can see.",
    "The world blinks. You do not.",
    "A thin silver thread pulls you across the distance.",
]


def _locked_msg(mover):
    try:
        from world import room_lock
        ok, msg = room_lock.can_recall_out(mover, mover.location)
        return None if ok else (msg or "The room holds you. No magic carries you out.")
    except Exception:
        return None


def _adventurer_guild():
    try:
        from evennia.objects.models import ObjectDB
        dest = ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()
        if not dest:
            dest = ObjectDB.objects.filter(db_key__icontains="Adventurer Guild Entrance").first()
        return dest
    except Exception:
        return None


def _teleport(mover, dest, why):
    blocked = _locked_msg(mover)
    if blocked:
        mover.msg(blocked)
        return False
    if dest is None:
        mover.msg("The way there is lost.")
        return False
    if mover.location == dest:
        mover.msg("You are already there.")
        return False
    mover.move_to(dest, quiet=True, move_type="teleport")
    mover.msg("%s You arrive at %s." % (why, dest.key))
    try:
        mover.msg(mover.at_look(dest))
    except Exception:
        pass
    return True


def mark_star(char):
    char.db.wayfarer_star_mark = char.location
    return "You mark %s with a small star." % (char.location.key if char.location else "nowhere")


def make_lodestone(char, text):
    """create navigation stone [guild|here]: a tradable lodestone."""
    if not knows(char, "create navigation stone"):
        return not_known_msg(char, "create navigation stone")
    gem = None
    for o in char.contents:
        k = (o.key or "").lower()
        if getattr(o.db, "is_gem", False) or "gem" in k or "crystal" in k:
            gem = o
            break
    if not spend(char, 60):
        return None
    dest = _adventurer_guild()
    label = "Adventurer Guild"
    if "here" in (text or "").lower():
        dest = char.location
        label = dest.key if dest else "here"
    if gem is not None:
        gem.delete()
    from evennia.utils.create import create_object
    stone = create_object("typeclasses.items.GameItem", key="lodestone to %s" % label, location=char)
    stone.db.is_lodestone = True
    stone.db.destination_room = dest
    stone.db.charges = 3
    stone.db.value = 150
    stone.db.desc = "A lodestone bound to %s. Rub it to travel there. It has 3 uses." % label
    stone.aliases.add("lodestone")
    used = " You set the gem into it." if gem is not None else ""
    return "You pour starlight into a lodestone bound to %s.%s Rub it to travel." % (label, used)


def guild_portal(char):
    if not knows(char, "guild portal"):
        return not_known_msg(char, "guild portal")
    if not spend(char, 30):
        return None
    _teleport(char, _adventurer_guild(), pick(TRAVEL_LINES))
    return None


def word_of_recall(char):
    if not knows(char, "word of recall"):
        return not_known_msg(char, "word of recall")
    if not spend(char, 25):
        return None
    _teleport(char, _adventurer_guild(), pick(TRAVEL_LINES))
    return None


def star_recall(char):
    if not knows(char, "star recall"):
        return not_known_msg(char, "star recall")
    dest = getattr(char.db, "wayfarer_star_mark", None)
    if dest is None:
        return "You have no star mark. Use mark star first."
    if not spend(char, 30):
        return None
    _teleport(char, dest, pick(TRAVEL_LINES))
    return None


def relocate(char, text):
    """Relocate to your star mark, or bring the party there."""
    if not knows(char, "relocate"):
        return not_known_msg(char, "relocate")
    dest = getattr(char.db, "wayfarer_star_mark", None)
    if dest is None:
        return "You have no star mark. Use mark star first."
    if not spend(char, 45):
        return None
    movers = party_here(char) if "party" in (text or "").lower() else [char]
    for m in movers:
        _teleport(m, dest, pick(TRAVEL_LINES))
    return None


def heavy_weight(char, target):
    if not knows(char, "heavy weight"):
        return not_known_msg(char, "heavy weight")
    target = target or char
    if not spend(char, 20):
        return None
    target.db.heavy_weight_until = time.time() + 600
    return "%s grows heavy. No magic will carry %s anywhere for a while." % (
        "You" if target is char else target.key, "you" if target is char else "them")


def summon(char, text, party=False):
    ability = "party summon" if party else "summon"
    if not knows(char, ability):
        return not_known_msg(char, ability)
    if not text:
        return "Summon whom?"
    targets = []
    if party:
        targets = [m for m in party_here_any(char) if m is not char]
    else:
        t = char.search(text, global_search=True)
        if not t:
            return None
        targets = [t]
    if not targets:
        return "Nobody in your party can be summoned."
    if not spend(char, 60 if party else 40):
        return None
    out = []
    for t in targets:
        if float(getattr(t.db, "heavy_weight_until", 0) or 0) > time.time():
            out.append("%s is too heavy to summon." % t.key)
            continue
        same_party = t in party_here_any(char)
        consent = int(getattr(t.db, "wayfarer_summon_ok_by", 0) or 0) == int(char.id or 0)
        if not same_party and not consent:
            t.msg("%s wants to summon you. Type accept summon to allow it." % char.key)
            t.db.wayfarer_summon_pending = int(char.id or 0)
            out.append("%s must accept the summon first." % t.key)
            continue
        if _teleport(t, char.location, "%s calls you across the stars." % char.key):
            out.append("%s arrives." % t.key)
    return "\n".join(out)


def party_here_any(char):
    try:
        from world import party_system
        party = party_system.party_of(char)
        if not party:
            return [char]
        out = list(party_system.members_of(party))
        if char not in out:
            out.append(char)
        return out
    except Exception:
        return [char]


def accept_summon(char):
    pending = int(getattr(char.db, "wayfarer_summon_pending", 0) or 0)
    if not pending:
        return "Nobody is trying to summon you."
    char.db.wayfarer_summon_ok_by = pending
    char.db.wayfarer_summon_pending = 0
    return "You agree to be summoned. It lasts for the next summon only."


def ward(char, kind):
    ability = {"rune ward": "rune ward", "moon ward": "moon ward"}.get(kind, kind)
    if not is_wayfarer(char) or path_of(char) == "bard":
        return "Wards are a Cosmologist art."
    need = 12 if kind == "rune ward" else 34
    if level(char) < need:
        return "You learn %s at Wayfarer guild level %d." % (kind, need)
    if not spend(char, 20):
        return None
    targets = party_here(char) if kind == "moon ward" else [char]
    for m in targets:
        h = _handler(m)
        if h:
            h.add(WayfarerWardBuff, key="wayfarer_ward", duration=900, to_cache={"ward": kind, "power": 0.06})
        if m is not char:
            m.msg("%s lays a %s over you." % (char.key, kind))
    return "You lay a %s. It is protective, and nothing else." % kind


def ward_bonus(char):
    b = get_buff(char, "wayfarer_ward")
    if b is None:
        return 0.0
    try:
        return float(b.cache.get("power", 0.0) or 0.0)
    except Exception:
        return 0.0


# ------------------------------------------------------------------ status
def status(char):
    lv = level(char)
    p = path_of(char)
    pname = {"bard": "Bard (songs and drinks)", "cosmologist": "Cosmologist (items, wards, travel)"}.get(p, "not chosen")
    lines = ["Wayfarer guild level %d of %d." % (lv, MAX_LEVEL), "Path: %s." % pname]
    if not p and lv >= BARD_PATH_LEVEL:
        lines.append("Choose with: wayfarer path bard | cosmologist")
    nxt = [(ab, l) for ab, l in unlock_table(p) if l > lv]
    if nxt:
        lines.append("Next: %s at %d." % (nxt[0][0], nxt[0][1]))
    songs = active_songs(char)
    if songs:
        lines.append("Songs on you: %s" % ", ".join(
            "%s %dm" % (SONGS.get(s, (0, s))[1], max(1, t // 60)) for s, t, _ in songs))
    return "\n".join(lines)


def choose_path(char, text):
    text = (text or "").strip().lower()
    if text in ("bard", "songs", "bartender"):
        p = "bard"
    elif text in ("cosmologist", "cosmo", "enchanter", "navigator"):
        p = "cosmologist"
    else:
        return "Choose: wayfarer path bard, or wayfarer path cosmologist."
    if not is_wayfarer(char):
        return "Only a Wayfarer chooses a Wayfarer path."
    if level(char) < path_open_level(p):
        return "The %s path opens at Wayfarer guild level %d." % (p, path_open_level(p))
    cur = path_of(char)
    if cur == p:
        return "You already walk the %s path." % p
    if cur and cur != p:
        return "You already walk the %s path. Changing paths needs the unlearn perk and a guild master's leave." % cur
    char.db.wayfarer_path = p
    return "You choose the %s path." % ("Bard" if p == "bard" else "Cosmologist")
