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
    # Juggler (IoM Juggler order), Wayfarer levels 21 to 30
    (21, "throw knife", "acrobat", "Juggler 1"),
    (22, "armor piercing", "acrobat", "Juggler 2"),
    (23, "target preference", "acrobat", "Juggler 3"),
    (24, "throwing art", "acrobat", "Juggler 4"),
    (25, "lower body anatomy", "acrobat", "Juggler 5"),
    (26, "upper body anatomy", "acrobat", "Juggler 6"),
    (27, "head throw", "acrobat", "Juggler 7"),
    (28, "motion control", "acrobat", "Juggler 8"),
    (30, "heart throw", "acrobat", "Juggler 10"),
    # Street Brawler (IoM Street Brawler order), Wayfarer levels 22 to 31
    (22, "dirty kick", "acrobat", "Street Brawler 5"),
    (25, "mighty blow", "acrobat", "Street Brawler 7"),
    (27, "tackle", "acrobat", "Street Brawler 8"),
    (31, "street brawling", "acrobat", "Street Brawler 10"),
    # Bannerman combat singing
    (64, "battle singing", "bard", "Bannerman 6"),
    # Minstrel (IoM Minstrel 1 before Allegory of Athol at 80)
    (78, "trip", "bard", "Minstrel 1"),
    (78, "please audience", "bard", "Minstrel 1"),
    # Gleeman (IoM Gleeman order around Song of Destruction 92 and Song of Resilience 96)
    (89, "deadly accuracy", "bard", "Gleeman 1"),
    (90, "peripatetic entertainment", "bard", "Gleeman 2"),
    (90, "funeral march", "bard", "Gleeman 2"),
    (91, "speed throwing", "bard", "Gleeman 3"),
    (91, "lasting memory", "bard", "Gleeman 4"),
    (92, "knowledge of pressure points", "bard", "Gleeman 5"),
    (92, "soothing melodies", "bard", "Gleeman 5"),
    (92, "voice of strength", "bard", "Gleeman 6"),
    (95, "fast as the wind", "bard", "Gleeman 9"),
    # Troubadour (IoM Troubadour order around Rondel at 100)
    (97, "chant of the wyrm", "bard", "Troubadour 1 (Chant of Smaug)"),
    (97, "voice control", "bard", "Troubadour 1"),
    (98, "power singing", "bard", "Troubadour 2"),
    (99, "bannerman hymn", "bard", "Troubadour 3"),
    (100, "minstrel rhythms", "bard", "Troubadour 4"),
    # Master Navigators (IoM Master Navigators order before Party Summon at 70)
    (35, "party heavy weight", "cosmologist", "Master Navigators 1"),
    (44, "waystone recall", "cosmologist", "Master Navigators 3 (Mordnoch's recall)"),
    (48, "call beacon", "cosmologist", "Master Navigators 4"),
    (52, "spatial anchor", "cosmologist", "Master Navigators 5 (Mordnoch's spatial connection)"),
    (56, "create shimmering portal", "cosmologist", "Master Navigators 6"),
    (62, "portal preferences", "cosmologist", "Master Navigators 7"),
    (66, "create portal of summoning", "cosmologist", "Master Navigators 9"),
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
    "funeral": ("funeral march", "Funeral March", "debuff", True, 35, 20),
    "soothing": ("soothing melodies", "Soothing Melodies", "vigor", True, 35, 20),
    "strength": ("voice of strength", "Voice of Strength", "blades", True, 40, 25),
    "wind": ("fast as the wind", "Fast as the Wind", "iron", True, 42, 25),
    "bannerman_hymn": ("bannerman hymn", "Bannerman Hymn", "blades", True, 48, 30),
    "minstrel_rhythms": ("minstrel rhythms", "Minstrel Rhythms", "clarity", True, 48, 30),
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
    "funeral march": "funeral", "funeral": "funeral",
    "soothing melodies": "soothing", "soothing": "soothing",
    "voice of strength": "strength",
    "fast as the wind": "wind",
    "bannerman hymn": "bannerman_hymn",
    "minstrel rhythms": "minstrel_rhythms",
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
    "That slot on {item} is already taken. Nothing stacks there.",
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


def _locked_msg(mover, voluntary=True):
    from world import travel_eligibility

    reason = travel_eligibility.blocked_reason(mover, voluntary=voluntary)
    if reason:
        return travel_eligibility.MESSAGES.get(reason, travel_eligibility.DEFAULT_MESSAGE)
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


def _teleport(mover, dest, why, voluntary=True):
    blocked = _locked_msg(mover, voluntary=voluntary)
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
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(char, voluntary=True):
        return None
    if not knows(char, "guild portal"):
        return not_known_msg(char, "guild portal")
    if not spend(char, 30):
        return None
    _teleport(char, _adventurer_guild(), pick(TRAVEL_LINES))
    return None


def word_of_recall(char):
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(char, voluntary=True):
        return None
    if not knows(char, "word of recall"):
        return not_known_msg(char, "word of recall")
    if not spend(char, 25):
        return None
    _teleport(char, _adventurer_guild(), pick(TRAVEL_LINES))
    return None


def star_recall(char):
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(char, voluntary=True):
        return None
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
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(char, voluntary=True):
        return None
    if not knows(char, "relocate"):
        return not_known_msg(char, "relocate")
    dest = getattr(char.db, "wayfarer_star_mark", None)
    if dest is None:
        return "You have no star mark. Use mark star first."
    if not spend(char, 45):
        return None
    movers = party_here(char) if "party" in (text or "").lower() else [char]
    for m in movers:
        _teleport(m, dest, pick(TRAVEL_LINES), voluntary=(m is char))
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
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(char, voluntary=True):
        return None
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
        from world import travel_eligibility

        if not travel_eligibility.can_move_player(t):
            out.append("%s can't be summoned now." % t.key)
            continue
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
        if _teleport(t, char.location, "%s calls you across the stars." % char.key, voluntary=False):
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


# ------------------------------------------------------------------ Juggler, Brawler, Minstrel, Gleeman, Troubadour, Master Navigators (31 Dec 2026)

THROW_LINES = (
    "The knife turns once in the air and lands where it was invited.",
    "A flick of the wrist, a silver line, and a complaint from the target.",
    "The blade spins flat and true, like a coin thrown by a miser.",
    "You release on the exhale; the knife arrives before the argument.",
    "A clean throw, the sort jugglers practice when nobody is watching.",
    "The hilt leaves your fingers and the point introduces itself.",
    "Steel flashes end over end and finds the gap in the guard.",
    "You toss the blade casually, which somehow makes it worse.",
    "A neat spin, a dull thud, and a sudden change in posture.",
    "The knife flies straight as a surveyor's line.",
    "You throw without looking twice, because once was enough.",
    "The blade catches the light, then catches the target.",
    "A practised flick sends iron humming across the room.",
    "The point arrives first; the rest of the joke follows.",
    "You balance the weight on two fingers and let gravity vote.",
    "The knife bites home and stays to think about it.",
    "A quick arc of steel, small and deeply personal.",
    "Your throw lands with the quiet click of good craftsmanship.",
    "The blade crosses the room faster than an apology.",
    "You send the steel spinning, and it keeps its appointment.",
    "A sharp little errand, delivered on time.",
)

BRAWL_LINES = (
    "Nothing in the manuals covers this, which is why it works.",
    "A street-grade lesson in balance and bad manners.",
    "You fight like someone who has paid for a broken stool before.",
    "No honour was consulted in the making of that blow.",
    "Quick, ugly, and deeply effective.",
    "You step in low and let the alley teach the rest.",
    "A practical strike, priced for the neighbourhood.",
    "The blow lands where knights pretend nobody aims.",
    "You close the distance and make a persuasive point.",
    "Less fencing, more physics, and all of it loud.",
    "You lean into the hit and collect full value.",
    "A sturdy brawler's greeting, delivered at close range.",
    "The target expected a duel and got a tavern exit.",
    "You hit first and leave the etiquette for later.",
    "A solid thump that rearranges the foe's priorities.",
    "Your footing stays messy and your aim stays honest.",
    "The blow rattles teeth that were already nervous.",
    "A brisk, unchivalrous settlement of accounts.",
    "You drive forward and take the room's floor as an ally.",
    "No poetry, just knuckles and good timing.",
    "The strike lands square and ends the polite part.",
)

WYRM_CHANT_LINES = (
    "Your voice drops an octave and heat rolls across the floor.",
    "The old dragon-verse shakes dust from the rafters in a wave of fire.",
    "You hold the high note until the air itself catches.",
    "A resonant blast of ember-song sweeps every foe in reach.",
    "The chant cracks like a dry log and blooms into flame.",
    "You sing the wyrm's refrain, and the room warms past comfort.",
    "Fire answers the cadence, curling across every enemy here.",
    "The chorus smells of brimstone and old gold.",
    "Your voice carries a furnace behind the melody.",
    "Every syllable lands like a coal dropped in dry straw.",
    "The chant rolls outward in a bright, scorching tide.",
    "You finish the verse and the air shimmers with heat.",
    "A fierce old troubadour chord, backed by real flame.",
    "The wyrm-song rattles armour and singes fur alike.",
    "Heat gathers on the downbeat and breaks over the room.",
    "You throw the refrain forward like a torch in a wind.",
    "The verse burns clean and leaves ash on the flagstones.",
    "A note sharp enough to light a lantern at ten paces.",
    "The melody climbs, and sparks follow it across the foes.",
    "You sing as if the dragon were still listening.",
    "A scorching refrain that nobody asks for an encore of.",
)

VALID_TARGET_ZONES = ("head", "heart", "torso", "legs")


def _wf_cooldown(char, key, seconds):
    try:
        from evennia.contrib.game_systems.cooldowns import CooldownHandler
        cd = CooldownHandler(char, db_attribute="wayfarer_cooldowns")
        if not cd.ready(key):
            return False, cd.time_left(key)
        cd.add(key, seconds)
        return True, 0
    except Exception:
        return True, 0


def _wf_find_foe(char, target_text):
    from world import combat
    loc = getattr(char, "location", None)
    if not loc:
        return None
    foes = [o for o in loc.contents if combat.is_monster(o) and int(getattr(o.db, "hp", 0) or 0) > 0]
    if not foes:
        return None
    q = (target_text or "").strip().lower()
    if q:
        for f in foes:
            if q in str(f.key).lower():
                return f
        return None
    cur = getattr(getattr(char, "ndb", None), "combat_target", None)
    return cur if cur in foes else foes[0]


def _wf_stun(char, target, chance, rng=None):
    roller = rng or random
    if roller.random() >= max(0.0, min(0.55, chance)):
        return ""
    try:
        from world import combat_control
        res = combat_control.apply_stun(target, rounds=1, is_crit=False, attacker=char)
        return res.get("line") or ""
    except Exception:
        return ""


def set_target_preference(char, zone):
    if not knows(char, "target preference"):
        return not_known_msg(char, "target preference")
    z = (zone or "").strip().lower()
    if not z:
        cur = str(getattr(char.db, "juggler_target_zone", "torso") or "torso")
        return "Target preference: %s. Choose: head, heart, torso, or legs." % cur
    if z not in VALID_TARGET_ZONES:
        return "Choose a target zone: head, heart, torso, or legs."
    char.db.juggler_target_zone = z
    return "You set your throwing target preference to %s." % z


def throw_knife(char, target_text="", mode="throw knife", rng=None):
    """Juggler thrown knife attack (throw knife, head throw, heart throw)."""
    if not knows(char, mode):
        return not_known_msg(char, mode)
    roller = rng or random
    cd_base = {"throw knife": 4, "head throw": 10, "heart throw": 15}.get(mode, 5)
    if knows(char, "speed throwing"):
        cd_base = max(2, int(round(cd_base * 0.75)))
    ready, left = _wf_cooldown(char, "wf_" + mode.replace(" ", "_"), cd_base)
    if not ready:
        return "%s needs %d more seconds." % (mode.capitalize(), max(1, int(round(left))))
    ep_cost = {"throw knife": 6, "head throw": 12, "heart throw": 16}.get(mode, 8)
    if knows(char, "motion control"):
        ep_cost = max(2, int(round(ep_cost * 0.85)))
    if not spend(char, ep=ep_cost):
        return "You need %d endurance for %s." % (ep_cost, mode)
    target = _wf_find_foe(char, target_text)
    if target is None:
        return "There is no target here for %s." % mode

    from world import combat
    low, high = combat.player_damage_range(char)
    mult = {"throw knife": 1.35, "head throw": 1.65, "heart throw": 2.05}.get(mode, 1.35)
    if knows(char, "throwing art"):
        mult *= 1.12
    if knows(char, "armor piercing"):
        mult *= 1.15
    zone = str(getattr(char.db, "juggler_target_zone", "torso") or "torso")
    if mode == "head throw":
        zone = "head"
    elif mode == "heart throw":
        zone = "heart"
    if zone == "legs" and knows(char, "lower body anatomy"):
        mult *= 1.15
    elif zone in ("torso", "head", "heart") and knows(char, "upper body anatomy"):
        mult *= 1.15
    crit_chance = 0.08 + (0.08 if knows(char, "deadly accuracy") else 0.0)
    is_crit = roller.random() < crit_chance
    if is_crit:
        mult *= 1.45 if knows(char, "knowledge of pressure points") else 1.30

    dmg = max(1, int(round(roller.randint(low, high) * mult)))
    try:
        from world import guild_spike
        dmg = min(dmg, guild_spike.crit_cap(getattr(char.db, "level", 1) or 1))
    except Exception:
        pass
    target.db.hp = int(target.db.hp or 0) - dmg
    lines = ["You hurl a blade at %s (%s) for %d damage%s. %s" % (
        target.key, zone, dmg, " (critical!)" if is_crit else "", pick(THROW_LINES, roller))]

    if mode == "head throw" or (knows(char, "knowledge of pressure points") and is_crit):
        sl = _wf_stun(char, target, 0.25 if mode == "head throw" else 0.15, roller)
        if sl:
            lines.append(sl)
    if mode == "heart throw":
        target.ndb.steel_bleed_rounds = 3
        target.ndb.steel_bleed_dmg = max(3, dmg // 4)
        target.ndb.steel_bleed_owner = char
        lines.append("%s bleeds heavily from the heart throw." % str(target.key).capitalize())
    if zone == "legs" and knows(char, "lower body anatomy"):
        target.ndb.steel_weakened_rounds = max(2, int(getattr(target.ndb, "steel_weakened_rounds", 0) or 0))
    if knows(char, "speed throwing") and int(target.db.hp) > 0 and roller.random() < 0.22:
        extra = max(1, int(round(dmg * 0.45)))
        target.db.hp = int(target.db.hp) - extra
        lines.append("A second quick knife catches %s for %d more damage." % (target.key, extra))

    if int(target.db.hp) <= 0:
        combat.monster_died(char, target)
    elif not combat.in_combat(char):
        combat.start_combat(char, target, announce=False)
    return "\n".join(lines)


def brawler_strike(char, key, target_text="", rng=None):
    """Street Brawler / Acrobat melee skills: dirty kick, mighty blow, tackle, leaping attack, trip."""
    if not knows(char, key):
        return not_known_msg(char, key)
    roller = rng or random
    specs = {
        "dirty kick": (8, 1.35, 8, "stun25"),
        "mighty blow": (14, 1.80, 12, "heavy"),
        "tackle": (10, 1.40, 12, "weaken"),
        "leaping attack": (10, 1.55, 8, "leap"),
        "trip": (8, 1.15, 10, "trip"),
        "punch": (4, 1.15, 3, "punch"),
    }
    ep_cost, mult, cd_secs, tag = specs.get(key, (8, 1.3, 6, "heavy"))
    ready, left = _wf_cooldown(char, "wf_" + key.replace(" ", "_"), cd_secs)
    if not ready:
        return "%s needs %d more seconds." % (key.capitalize(), max(1, int(round(left))))
    if not spend(char, ep=ep_cost):
        return "You need %d endurance for %s." % (ep_cost, key)
    target = _wf_find_foe(char, target_text)
    if target is None:
        return "There is no target here for %s." % key

    from world import combat
    low, high = combat.player_damage_range(char)
    if knows(char, "street brawling"):
        mult *= 1.14
    dmg = max(1, int(round(roller.randint(low, high) * mult)))
    try:
        from world import guild_spike
        dmg = min(dmg, guild_spike.crit_cap(getattr(char.db, "level", 1) or 1))
    except Exception:
        pass
    target.db.hp = int(target.db.hp or 0) - dmg
    lines = ["You land %s on %s for %d damage. %s" % (
        key, target.key, dmg, pick(BRAWL_LINES, roller))]
    if tag == "stun25":
        sl = _wf_stun(char, target, 0.25, roller)
        if sl:
            lines.append(sl)
    elif tag in ("weaken", "trip"):
        target.ndb.steel_weakened_rounds = max(3, int(getattr(target.ndb, "steel_weakened_rounds", 0) or 0))
        sl = _wf_stun(char, target, 0.20, roller)
        if sl:
            lines.append(sl)
        else:
            lines.append("%s stumbles off balance." % str(target.key).capitalize())
    if int(target.db.hp) <= 0:
        combat.monster_died(char, target)
    elif not combat.in_combat(char):
        combat.start_combat(char, target, announce=False)
    return "\n".join(lines)


def chant_of_the_wyrm(char, rng=None):
    """Troubadour AoE fire chant (IoM Chant of Smaug, HOLM name Chant of the Wyrm)."""
    if not knows(char, "chant of the wyrm"):
        return not_known_msg(char, "chant of the wyrm")
    ready, left = _wf_cooldown(char, "wf_chant_wyrm", 12)
    if not ready:
        return "Chant of the Wyrm needs %d more seconds." % max(1, int(round(left)))
    sp_cost = 45
    if knows(char, "voice control"):
        sp_cost = int(round(sp_cost * 0.80))
    if not spend(char, sp=sp_cost):
        return "You need %d SP to sing Chant of the Wyrm." % sp_cost
    from world import combat
    loc = getattr(char, "location", None)
    foes = [o for o in (loc.contents if loc else []) if combat.is_monster(o) and int(getattr(o.db, "hp", 0) or 0) > 0]
    if not foes:
        return "There are no foes here to hear the Chant of the Wyrm."
    roller = rng or random
    base_low = 25 + int(getattr(char.db, "level", 1) or 1) * 3
    base_high = 45 + int(getattr(char.db, "level", 1) or 1) * 5
    mult = 1.25 if knows(char, "power singing") else 1.0
    lines = [pick(WYRM_CHANT_LINES, roller)]
    for foe in list(foes):
        if int(getattr(foe.db, "hp", 0) or 0) <= 0:
            continue
        dmg = max(5, int(round(roller.randint(base_low, base_high) * mult)))
        foe.db.hp = int(foe.db.hp or 0) - dmg
        lines.append("  %s takes %d fire damage from Chant of the Wyrm." % (foe.key, dmg))
        if int(foe.db.hp) <= 0:
            combat.monster_died(char, foe, keep_engaged=True)
        elif not combat.in_combat(char):
            combat.start_combat(char, foe, announce=False)
    return "\n".join(lines)


def please_audience(char):
    """Minstrel social performance: restores party morale (HP/SP regen bump)."""
    if not knows(char, "please audience"):
        return not_known_msg(char, "please audience")
    ready, left = _wf_cooldown(char, "wf_please_audience", 60)
    if not ready:
        return "Give the crowd %d more seconds before another encore." % max(1, int(round(left)))
    if not spend(char, sp=15):
        return "You need 15 SP to please the audience."
    targets = party_here(char)
    for m in targets:
        mx_hp = int(getattr(m.db, "max_hp", 100) or 100)
        mx_sp = int(getattr(m.db, "max_sp", 50) or 50)
        m.db.hp = min(mx_hp, int(getattr(m.db, "hp", mx_hp) or 0) + max(5, mx_hp // 12))
        m.db.sp = min(mx_sp, int(getattr(m.db, "sp", mx_sp) or 0) + max(4, mx_sp // 12))
    return "You play to the room. Spirits lift and the party catches its breath."


def peripatetic_entertainment(char):
    """Gleeman travelling show: party-wide vigor buff + morale recovery."""
    if not knows(char, "peripatetic entertainment"):
        return not_known_msg(char, "peripatetic entertainment")
    ready, left = _wf_cooldown(char, "wf_peripatetic", 90)
    if not ready:
        return "The troupe needs %d more seconds before setting up again." % max(1, int(round(left)))
    if not spend(char, sp=25, ep=15):
        return "You need 25 SP and 15 EP for peripatetic entertainment."
    dur = int(round(180 * (1.35 if knows(char, "lasting memory") else 1.0)))
    for m in party_here(char):
        h = _handler(m)
        if h:
            h.add(WayfarerSongBuff, key="wayfarer_song_peripatetic", duration=dur,
                  to_cache={"song": "peripatetic", "effect": "vigor", "power": 0.10})
    return "You put on a brisk road show. The whole party steps lighter for %ds." % dur


def demoralize_foe(char, target_text=""):
    """Bard demoralize: weakens an enemy's outgoing attacks for 4 rounds."""
    if not knows(char, "demoralize"):
        return not_known_msg(char, "demoralize")
    ready, left = _wf_cooldown(char, "wf_demoralize", 20)
    if not ready:
        return "Demoralize needs %d more seconds." % max(1, int(round(left)))
    if not spend(char, sp=15):
        return "You need 15 SP to demoralize a foe."
    target = _wf_find_foe(char, target_text)
    if target is None:
        return "There is nobody here to demoralize."
    target.ndb.steel_weakened_rounds = max(4, int(getattr(target.ndb, "steel_weakened_rounds", 0) or 0))
    return "You deliver a dry, devastating critique of %s. It fights noticeably worse." % target.key


def storytelling(char):
    """Bard storytelling: grants a modest party clarity buff out of combat."""
    if not knows(char, "storytelling"):
        return not_known_msg(char, "storytelling")
    ready, left = _wf_cooldown(char, "wf_storytelling", 60)
    if not ready:
        return "Your throat needs %d more seconds before another tale." % max(1, int(round(left)))
    dur = int(round(180 * (1.35 if knows(char, "lasting memory") else 1.0)))
    for m in party_here(char):
        h = _handler(m)
        if h:
            h.add(WayfarerSongBuff, key="wayfarer_song_story", duration=dur,
                  to_cache={"song": "storytelling", "effect": "clarity", "power": 0.06})
    return "You spin a dry old tale. Everyone listening thinks a little clearer for %ds." % dur


def history_lore(char, target_text=""):
    """Bard history: inspect lore/tier/weakness of a monster or room."""
    if not knows(char, "history"):
        return not_known_msg(char, "history")
    target = _wf_find_foe(char, target_text)
    if target is not None:
        lvl = int(getattr(target.db, "level", 1) or 1)
        hp = int(getattr(target.db, "hp", 0) or 0)
        mx = int(getattr(target.db, "max_hp", hp) or hp)
        xp = int(getattr(target.db, "xp_reward", 0) or 0)
        return "History recalls %s: level %d, %d/%d HP, roughly %d XP." % (target.key, lvl, hp, mx, xp)
    loc = getattr(char, "location", None)
    return "You recall the road history of %s. Keep your purse close." % (loc.key if loc else "nowhere")


def sleight_of_hand(char, target_text=""):
    """Acrobat sleight of hand: quietly pick up an item in the room without announcing it."""
    if not knows(char, "sleight of hand"):
        return not_known_msg(char, "sleight of hand")
    loc = getattr(char, "location", None)
    if not loc:
        return "There is nothing here to palm."
    q = (target_text or "").strip().lower()
    for obj in loc.contents:
        if obj is char or getattr(obj.db, "is_monster", False) or getattr(obj, "has_account", False):
            continue
        if not q or q in str(obj.key).lower():
            if hasattr(obj, "move_to"):
                obj.move_to(char, quiet=True)
                return "You palm %s cleanly without drawing a single glance." % obj.key
    return "Nothing loose here fits your fingers."


def party_heavy_weight(char):
    """Master Navigators 1: anchor the whole party against forced summoning."""
    if not knows(char, "party heavy weight"):
        return not_known_msg(char, "party heavy weight")
    if not spend(char, sp=35):
        return "You need 35 SP for party heavy weight."
    until = time.time() + 600
    members = party_here(char)
    for m in members:
        m.db.heavy_weight_until = until
    return "You anchor %d party member(s) against summoning for 10 minutes." % len(members)


def spatial_anchor(char):
    """Master Navigators 5 (IoM Mordnoch's spatial connection): bind this room for waystone recall & portals."""
    if not knows(char, "spatial anchor"):
        return not_known_msg(char, "spatial anchor")
    loc = getattr(char, "location", None)
    if not loc:
        return "You have nowhere to anchor."
    if not spend(char, sp=30):
        return "You need 30 SP to bind a spatial anchor."
    char.db.navigator_spatial_anchor = int(loc.id)
    char.db.navigator_spatial_anchor_name = str(loc.key)
    return "You thread a spatial anchor into %s. Waystone recall and shimmering portals now point here." % loc.key


def call_beacon(char):
    """Master Navigators 4: plant or check a navigator beacon in this room."""
    if not knows(char, "call beacon"):
        return not_known_msg(char, "call beacon")
    loc = getattr(char, "location", None)
    if not loc:
        return "Nowhere to raise a beacon."
    if not spend(char, sp=25):
        return "You need 25 SP to raise a beacon."
    char.db.navigator_beacon_id = int(loc.id)
    char.db.navigator_beacon_name = str(loc.key)
    return "A faint navigator beacon hums in %s." % loc.key


def _anchor_room(char):
    from evennia.objects.models import ObjectDB
    for attr in ("navigator_spatial_anchor", "navigator_beacon_id", "wayfarer_star_room"):
        rid = getattr(char.db, attr, None)
        if rid:
            room = ObjectDB.objects.filter(id=int(rid)).first()
            if room is not None:
                return room
    return None


def waystone_recall(char):
    """Master Navigators 3 (IoM Mordnoch's recall): recall to bound spatial anchor or beacon."""
    if not knows(char, "waystone recall"):
        return not_known_msg(char, "waystone recall")
    from world import travel_eligibility

    if not travel_eligibility.travel_allowed(char, notify=False):
        return travel_eligibility.deny(char)
    dest = _anchor_room(char)
    if dest is None:
        return "No spatial anchor or beacon bound yet. Use spatial anchor or call beacon first."
    if not spend(char, sp=35):
        return "You need 35 SP for waystone recall."
    if _teleport(char, dest, "You fold space along your waystone thread."):
        return "You step out at %s." % dest.key
    return _locked_msg(char) or "The room refuses to let you fold space."


def portal_preferences(char, mode=""):
    """Master Navigators 7: set who may use your shimmering portals (party|public|private)."""
    if not knows(char, "portal preferences"):
        return not_known_msg(char, "portal preferences")
    m = (mode or "").strip().lower()
    if not m:
        cur = str(getattr(char.db, "portal_preference", "party") or "party")
        return "Portal preference: %s. Options: party, public, private." % cur
    if m not in ("party", "public", "private"):
        return "Choose portal preferences: party, public, or private."
    char.db.portal_preference = m
    return "Your portals are now set to %s access." % m


def create_shimmering_portal(char):
    """Master Navigators 6: open a shimmering portal object in the room to the bound anchor."""
    if not knows(char, "create shimmering portal"):
        return not_known_msg(char, "create shimmering portal")
    locked = _locked_msg(char)
    if locked:
        return locked
    dest = _anchor_room(char)
    if dest is None:
        return "Bind a spatial anchor or beacon first."
    if not spend(char, sp=50):
        return "You need 50 SP to open a shimmering portal."
    from evennia.utils.create import create_object
    pref = str(getattr(char.db, "portal_preference", "party") or "party")
    portal = create_object("typeclasses.objects.Object", key="a shimmering portal", location=char.location)
    portal.db.desc = "A shimmering portal to %s (%s access), woven by %s." % (dest.key, pref, char.key)
    portal.db.portal_dest_id = int(dest.id)
    portal.db.portal_owner_id = int(char.id or 0)
    portal.db.portal_access = pref
    portal.db.portal_expires = time.time() + 180
    return "A shimmering portal to %s opens here (%s access, 3 minutes)." % (dest.key, pref)


def create_portal_of_summoning(char, target_text=""):
    """Master Navigators 9: open a summoning portal calling a target to this room."""
    if not knows(char, "create portal of summoning"):
        return not_known_msg(char, "create portal of summoning")
    if not (target_text or "").strip():
        return "Summon whom through the portal? Usage: use create portal of summoning <player>"
    return summon(char, target_text, party=False) or "The summoning portal flickers out."


WAYFARER_ALIASES = {
    "weapon skill piercing": "piercing weapons",
    "whispers recall": "star recall",
    "whisper's recall": "star recall",
    "mordnochs recall": "waystone recall",
    "mordnoch's recall": "waystone recall",
    "mordnochs spatial connection": "spatial anchor",
    "mordnoch's spatial connection": "spatial anchor",
    "chant of smaug": "chant of the wyrm",
}

WAYFARER_PASSIVE_SET = {
    "attack", "dodge", "piercing weapons", "honor of the gods", "stealth",
    "mastery of navigation", "weapon enchanting", "armor enchanting",
    "mastery of enchanting", "bartering", "bartending", "armor piercing",
    "throwing art", "lower body anatomy", "upper body anatomy", "motion control",
    "street brawling", "battle singing", "deadly accuracy", "speed throwing",
    "lasting memory", "knowledge of pressure points", "voice control", "power singing",
}


def register_abilities(guilds_mod=None):
    """Register every Wayfarer, Acrobat, Bard, Juggler, Brawler, Navigator and Enchanter ability."""
    if guilds_mod is None:
        from world import guilds as guilds_mod
    for _lvl, name, _path, _src in UNLOCKS:
        if name not in guilds_mod.ALL_ABILITIES:
            kind = "spell" if name in SPELLS else "skill"
            style = "passive" if name in WAYFARER_PASSIVE_SET else ("aoe" if name == "chant of the wyrm" else "utility")
            entry = {
                "kind": kind,
                "origin": "wayfarer",
                "style": style,
                "cost": 0,
                "power": 1.0,
                "desc": DESCRIPTIONS.get(name, name.capitalize() + "."),
            }
            guilds_mod.ABILITIES.setdefault(name, dict(entry))
            guilds_mod.ALL_ABILITIES[name] = dict(entry)
            if name not in guilds_mod.ALL_ABILITY_ORDER:
                guilds_mod.ALL_ABILITY_ORDER.append(name)
        guilds_mod.ABILITY_ALIASES.setdefault(name.replace(" ", "_"), name)
    for alias, canon in WAYFARER_ALIASES.items():
        guilds_mod.ABILITY_ALIASES.setdefault(alias, canon)
        guilds_mod.ABILITY_ALIASES.setdefault(alias.replace(" ", "_"), canon)


def try_use_skill(char, key, target_text="", rng=None):
    """Execute any active Wayfarer / Acrobat / Bard / Juggler / Brawler / Navigator / Enchanter skill."""
    k = " ".join(str(key or "").lower().replace("_", " ").split())
    k = WAYFARER_ALIASES.get(k, k)
    unlock_names = {ab for _l, ab, _p, _s in UNLOCKS}
    if k not in unlock_names:
        return False, ""
    if k in WAYFARER_PASSIVE_SET:
        return False, ""
    if not knows(char, k):
        if is_wayfarer(char):
            return True, not_known_msg(char, k)
        return False, ""

    # Songs
    if k in SONG_ALIASES:
        return True, sing(char, k + (" " + target_text if target_text else ""), rng=rng) or ""
    if k == "rondel":
        return True, refresh_songs(char, rng=rng) or ""
    # Drinks
    if k in ("drink of inspiration", "hearty feast", "putrid drink", "drink of motivation", "foul drink"):
        return True, brew(char, k) or ""
    # Juggler
    if k in ("throw knife", "head throw", "heart throw"):
        return True, throw_knife(char, target_text, mode=k, rng=rng)
    if k == "target preference":
        return True, set_target_preference(char, target_text)
    # Street Brawler / Acrobat strikes
    if k in ("dirty kick", "mighty blow", "tackle", "leaping attack", "trip", "punch"):
        return True, brawler_strike(char, k, target_text, rng=rng)
    if k == "trick punch":
        target = _wf_find_foe(char, target_text)
        if target is None:
            return True, "There is no target here for trick punch."
        return True, trick_punch(char, target, rng=rng)
    if k in ("acrobat stance", "limber up", "tumbling"):
        return True, acrobat_art(char, k)
    if k == "sleight of hand":
        return True, sleight_of_hand(char, target_text)
    if k == "light":
        char.db.light_until = time.time() + 600
        return True, "You snap your fingers and a crisp mote of light hovers above your shoulder."
    if k == "darkness":
        char.db.light_until = 0
        return True, "You snuff the light out with a dry gesture."
    if k == "essence eye":
        from world import way_of_steel as _ws
        return True, _ws._resolve_essence_eye(char)
    # Bard / Minstrel / Gleeman / Troubadour
    if k == "chant of the wyrm":
        return True, chant_of_the_wyrm(char, rng=rng)
    if k == "please audience":
        return True, please_audience(char)
    if k == "peripatetic entertainment":
        return True, peripatetic_entertainment(char)
    if k == "demoralize":
        return True, demoralize_foe(char, target_text)
    if k == "storytelling":
        return True, storytelling(char)
    if k == "history":
        return True, history_lore(char, target_text)
    if k == "disillusionment":
        return True, disillusion(char)
    if k == "recent performances":
        return True, recent_performances(char)
    # Navigator / Master Navigators
    if k == "heavy weight":
        return True, heavy_weight(char, char) or ""
    if k == "party heavy weight":
        return True, party_heavy_weight(char)
    if k == "create navigation stone":
        return True, make_lodestone(char, target_text or "stone") or ""
    if k == "guild portal":
        return True, guild_portal(char) or ""
    if k == "word of recall":
        return True, word_of_recall(char) or ""
    if k == "star recall":
        return True, star_recall(char) or ""
    if k == "relocate":
        return True, relocate(char, target_text) or ""
    if k == "summon":
        return True, summon(char, target_text, party=False) or ""
    if k == "party summon":
        return True, summon(char, target_text, party=True) or ""
    if k == "waystone recall":
        return True, waystone_recall(char)
    if k == "call beacon":
        return True, call_beacon(char)
    if k == "spatial anchor":
        return True, spatial_anchor(char)
    if k == "create shimmering portal":
        return True, create_shimmering_portal(char)
    if k == "portal preferences":
        return True, portal_preferences(char, target_text)
    if k == "create portal of summoning":
        return True, create_portal_of_summoning(char, target_text)
    # Enchanter / Master Enchanter
    if k == "mystifying levitation":
        h = _handler(char)
        if h:
            h.add(WayfarerWardBuff, key="wayfarer_levitation", duration=300, to_cache={"ward": "levitation", "power": 0.04})
        return True, "You drift a palm's breadth off the ground for 5 minutes."
    if k in ("identify", "appraisal"):
        if not (target_text or "").strip():
            return True, "Use %s on which carried item?" % k
        item = char.search(target_text.strip(), location=char)
        if not item:
            return True, ""
        return True, (identify(char, item) if k == "identify" else appraisal(char, item)) or ""
    if k in ("shrink weapon", "enlarge weapon", "flame coating", "freezing touch",
             "strengthen armor", "empower weapon", "enchant armor", "protect armor"):
        if not (target_text or "").strip():
            return True, "Use %s on which item? Usage: use %s <item>" % (k, k)
        item = char.search(target_text.strip(), location=char)
        if not item:
            return True, ""
        ek = "enchant power" if k == "enchant armor" else ("protect elemental" if k == "protect armor" else k)
        return True, enchant_item(char, item, ek) or ""
    if k == "remove enchantment":
        if not (target_text or "").strip():
            return True, "Remove enchantment from which item?"
        item = char.search(target_text.strip(), location=char)
        if not item:
            return True, ""
        return True, remove_enchantment(char, item) or ""
    if k == "create enchantment stone":
        return True, make_enchantment_stone(char, target_text or "empower weapon") or ""
    if k in ("disenchant armor", "disenchant weapon"):
        if not (target_text or "").strip():
            return True, "Disenchant which item?"
        item = char.search(target_text.strip(), location=char)
        if not item:
            return True, ""
        return True, disenchant(char, item, "armor" if "armor" in k else "weapon") or ""
    if k == "enchant person":
        target = char.search(target_text.strip()) if (target_text or "").strip() else char
        if not target:
            return True, ""
        return True, enchant_person(char, target) or ""
    return False, ""
