"""
Party buffs and debuffs for HOLM (Sebastian, 30 Dec 2026).

Bard (Gilded Troupe) party songs, Abjurer (Aegisweaver) party ward and
weaken, Witch (Coven of Mind) vulnerability probe and weaken.

Timed effects live on Evennia's buffs contrib (evennia.contrib.rpg.buffs):
each song and the ward is a BaseBuff on the member's BuffHandler, so the
timer, refresh and expiry are handled by Evennia. Weaken is a BaseBuff on
the monster when the monster has a buff handler, otherwise a small timed
record on the monster.

Song duration runs from 5 minutes (mastery 0%) to 8 minutes (mastery 100%).
Re-singing refreshes the timer and updates the strength.
"""

import time

from collections.abc import Mapping

from evennia.contrib.rpg.buffs import BaseBuff

SONG_MIN_SECONDS = 300
SONG_MAX_SECONDS = 480
WARD_SECONDS = 300
WEAKEN_SECONDS = 120

BARD_GUILD = "Gilded Troupe"
ABJURER_GUILD = "Aegisweaver"
WITCH_GUILD = "Coven of Mind"

SONG_SP_COST = 8
WARD_SP_COST = 14
WEAKEN_SP_COST = 8
PROBE_SP_COST = 3

ELEMENTS = ("fire", "cold", "lightning", "earth", "water", "air", "holy", "dark", "arcane", "psychic", "physical", "poison")

# Song table: key, name, what it does.
SONGS = {
    "blades": {
        "name": "Song of Blades",
        "aliases": ("blades", "song of blades", "blade"),
        "desc": "sharper strikes and surer hits",
    },
    "iron": {
        "name": "Song of Iron",
        "aliases": ("iron", "song of iron"),
        "desc": "tougher guard against blows",
    },
    "clarity": {
        "name": "Song of Clarity",
        "aliases": ("clarity", "song of clarity"),
        "desc": "faster spell point recovery",
    },
    "vigor": {
        "name": "Song of Vigor",
        "aliases": ("vigor", "song of vigor", "vigour", "song of vigour"),
        "desc": "faster healing and quicker swings",
    },
}

SONG_START_LINES = {
    "blades": (
        "{bard} strikes up the Song of Blades. Every edge in the room feels recently sharpened.",
        "{bard} plays the Song of Blades, a marching tune with no patience for shields.",
        "{bard} sings of old battles won by people who swung first and asked later.",
        "{bard} picks out the Song of Blades. Your weapon hand itches to get to work.",
        "{bard} launches into the Song of Blades, loud enough to offend a pacifist.",
    ),
    "iron": (
        "{bard} sings the Song of Iron, and your armour suddenly feels like it fits.",
        "{bard} plays the Song of Iron. Blows seem like a problem for later.",
        "{bard} hums the Song of Iron, steady as a castle door.",
        "{bard} strikes up the Song of Iron. You feel heavier, in a good way.",
        "{bard} sings of iron and stubbornness. Mostly stubbornness.",
    ),
    "clarity": (
        "{bard} plays the Song of Clarity. Your thoughts line up in neat rows.",
        "{bard} sings the Song of Clarity, and the fog behind your eyes lifts.",
        "{bard} hums a clear, cool melody. Magic feels closer to hand.",
        "{bard} sings the Song of Clarity. Even the spellcasters stop frowning.",
        "{bard} plays a quiet tune that makes thinking feel cheap.",
    ),
    "vigor": (
        "{bard} sings the Song of Vigor. Your aches pack up and leave.",
        "{bard} plays the Song of Vigor at a pace that makes standing still feel rude.",
        "{bard} strikes up the Song of Vigor. Your heart keeps the beat.",
        "{bard} sings a lively tune, and your feet start tapping on their own.",
        "{bard} plays the Song of Vigor. Tired is something other people are.",
    ),
}

SONG_END_LINES = {
    "blades": "The Song of Blades fades. Your weapon feels ordinary again.",
    "iron": "The Song of Iron fades. Your armour is just armour again.",
    "clarity": "The Song of Clarity fades. Your thoughts wander off.",
    "vigor": "The Song of Vigor fades. Your legs remember they are tired.",
}

REFRESH_LINES = (
    "{bard} picks the tune back up before it can fade.",
    "{bard} slides into the next verse without missing a beat.",
    "{bard} starts the song again, louder, in case anyone forgot.",
)


# ------------------------------------------------------------------ buffs
class _SongBuff(BaseBuff):
    duration = SONG_MIN_SECONDS
    refresh = True
    unique = True
    cache = {"power": 0.0, "bard": ""}

    def at_expire(self, *args, **kwargs):
        try:
            self.owner.msg(SONG_END_LINES.get(self.song_key, "The song fades."))
        except Exception:
            pass


class SongOfBlades(_SongBuff):
    key = "party_song_blades"
    name = "Song of Blades"
    song_key = "blades"


class SongOfIron(_SongBuff):
    key = "party_song_iron"
    name = "Song of Iron"
    song_key = "iron"


class SongOfClarity(_SongBuff):
    key = "party_song_clarity"
    name = "Song of Clarity"
    song_key = "clarity"


class SongOfVigor(_SongBuff):
    key = "party_song_vigor"
    name = "Song of Vigor"
    song_key = "vigor"


SONG_BUFFS = {
    "blades": SongOfBlades,
    "iron": SongOfIron,
    "clarity": SongOfClarity,
    "vigor": SongOfVigor,
}


class AegisDomeBuff(BaseBuff):
    key = "party_aegis_dome"
    name = "Aegis Dome"
    duration = WARD_SECONDS
    refresh = True
    unique = True
    cache = {"reduction": 0.45}


class WeakenBuff(BaseBuff):
    key = "party_weaken"
    name = "Weakened"
    duration = WEAKEN_SECONDS
    refresh = True
    unique = False
    cache = {"origin": "", "damage_down": 0.0, "resist_down": 0.0}


def _handler(obj):
    try:
        from evennia.contrib.rpg.buffs import BuffHandler

        h = getattr(obj, "buffs", None)
        if isinstance(h, BuffHandler):
            return h
        return BuffHandler(obj)
    except Exception:
        return None


def _buff(obj, key):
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


def _cache_val(buff, key, default=0.0):
    try:
        return buff.cache.get(key, default)
    except Exception:
        return default


# ------------------------------------------------------------------ helpers
def _guilds(char):
    try:
        from world import guild_menu

        return list(guild_menu.main_guilds_of(char))
    except Exception:
        return list(getattr(char.db, "main_guilds", None) or [])


def in_guild(char, guild):
    names = [str(g).lower() for g in _guilds(char)]
    aliases = {
        BARD_GUILD: ("gilded troupe", "bard", "minstrel"),
        ABJURER_GUILD: ("aegisweaver", "abjurer"),
        WITCH_GUILD: ("coven of mind", "witch", "warlock"),
    }.get(guild, (guild.lower(),))
    return any(n in aliases for n in names)


def mastery_pct(char, skill_keys, guild):
    """Best mastery among skill_keys, else guild level scaled to 0..100."""
    best = 0
    try:
        from world import prestige

        for k in skill_keys:
            best = max(best, int(prestige.mastery(char, k) or 0))
    except Exception:
        pass
    if best <= 0:
        try:
            from world import guild_menu

            lvl = int(guild_menu.guild_level_of(char, guild) or 0)
            best = max(0, min(100, lvl * 5))
        except Exception:
            best = 0
    return max(0, min(100, best))


def song_duration(mastery):
    m = max(0, min(100, int(mastery or 0)))
    return int(round(SONG_MIN_SECONDS + (SONG_MAX_SECONDS - SONG_MIN_SECONDS) * m / 100.0))


def _scale(mastery, low, high):
    m = max(0, min(100, int(mastery or 0))) / 100.0
    return low + (high - low) * m


def _spend_sp(char, cost):
    try:
        from world import spells

        spells.ensure_sp(char)
    except Exception:
        pass
    sp = int(getattr(char.db, "sp", 0) or 0)
    if sp < cost:
        return False
    char.db.sp = sp - cost
    return True


def _listeners(char):
    """Party members in the same room (including the singer), or just char."""
    from world import party_system

    room = char.location
    party = party_system.party_of(char)
    if not party:
        return [char]
    out = [m for m in party_system.members_of(party) if m.location == room]
    if char not in out:
        out.append(char)
    return out


def resolve_song(text):
    text = " ".join((text or "").lower().split())
    if not text:
        return None
    for key, spec in SONGS.items():
        if text == key or text in spec["aliases"]:
            return key
    for key, spec in SONGS.items():
        if any(a.startswith(text) or text in a for a in spec["aliases"]):
            return key
    return None


def songs_text():
    lines = ["Bard party songs (last 5 to 8 minutes):"]
    for key, spec in SONGS.items():
        lines.append("  sing %s: %s" % (key, spec["desc"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ songs
def sing(bard, text, rng=None):
    import random

    rng = rng or random
    # Wayfarer songs (31 Dec 2026) answer first for Wayfarers.
    try:
        from world import wayfarer as _wf

        handled, wmsg = _wf.sing(bard, text, rng)
        if handled:
            return (wmsg is None), wmsg
    except Exception:
        pass
    if not in_guild(bard, BARD_GUILD):
        return False, "Only a bard of the Gilded Troupe can sing party songs."
    key = resolve_song(text)
    if not key:
        return False, songs_text()
    if not _spend_sp(bard, SONG_SP_COST):
        return False, "You are too drained to sing. You need %d SP." % SONG_SP_COST
    mastery = mastery_pct(bard, (SONGS[key]["name"].lower(), key + " song", "singing"), BARD_GUILD)
    duration = song_duration(mastery)
    power = mastery / 100.0
    buff_cls = SONG_BUFFS[key]
    listeners = _listeners(bard)
    refreshed = 0
    for m in listeners:
        h = _handler(m)
        if h is None:
            continue
        if _buff(m, buff_cls.key) is not None:
            refreshed += 1
        h.add(buff_cls, duration=duration, to_cache={"power": power, "bard": bard.key})
    line = rng.choice(SONG_START_LINES[key]).format(bard=bard.key)
    mins = duration / 60.0
    for m in listeners:
        if m is bard:
            m.msg("You sing the %s for your party (%d here). It lasts %.1f minutes." % (
                SONGS[key]["name"], len(listeners), mins))
        else:
            m.msg(line)
        if refreshed and m is not bard:
            m.msg(rng.choice(REFRESH_LINES).format(bard=bard.key))
    if bard.location:
        bard.location.msg_contents(line, exclude=listeners)
    return True, None


def song_power(char, key):
    b = _buff(char, SONG_BUFFS[key].key)
    if b is None:
        return None
    return float(_cache_val(b, "power", 0.0) or 0.0)


def song_timeleft(char, key):
    b = _buff(char, SONG_BUFFS[key].key)
    if b is None:
        return 0
    try:
        return int(b.timeleft or 0)
    except Exception:
        return 0


def blades_damage_mult(char):
    p = song_power(char, "blades")
    try:
        from world import wayfarer as _wf

        _extra = _wf.blades_bonus(char) + _wf.enchant_damage_bonus(char)
    except Exception:
        _extra = 0.0
    return (1.0 if p is None else 1.0 + _scale(p * 100, 0.08, 0.18)) + _extra


def blades_hit_bonus(char):
    p = song_power(char, "blades")
    return 0.0 if p is None else _scale(p * 100, 0.04, 0.10)


def iron_reduction(char):
    p = song_power(char, "iron")
    try:
        from world import wayfarer as _wf

        _extra = _wf.iron_bonus(char) + _wf.enchant_guard_bonus(char) + _wf.ward_bonus(char)
    except Exception:
        _extra = 0.0
    return min(0.6, (0.0 if p is None else _scale(p * 100, 0.08, 0.18)) + _extra)


def clarity_sp_regen_mult(char):
    p = song_power(char, "clarity")
    try:
        from world import wayfarer as _wf

        _extra = _wf.clarity_bonus(char) + _wf.enchant_wit_regen(char)
    except Exception:
        _extra = 0.0
    return (1.0 if p is None else 1.0 + _scale(p * 100, 0.25, 0.50)) + _extra


def vigor_hp_regen_mult(char):
    p = song_power(char, "vigor")
    try:
        from world import wayfarer as _wf

        _extra = _wf.vigor_bonus(char)
    except Exception:
        _extra = 0.0
    return (1.0 if p is None else 1.0 + _scale(p * 100, 0.25, 0.50)) + _extra


def vigor_extra_swing_chance(char):
    p = song_power(char, "vigor")
    return 0.0 if p is None else _scale(p * 100, 0.10, 0.25)


# ------------------------------------------------------------------ ward
def cast_party_ward(caster, rng=None):
    if not in_guild(caster, ABJURER_GUILD):
        return False, "Only an Abjurer of the Aegisweaver guild can raise the party ward."
    if not _spend_sp(caster, WARD_SP_COST):
        return False, "You need %d SP to raise the party ward." % WARD_SP_COST
    mastery = mastery_pct(caster, ("party ward", "aegis dome", "prismatic dome", "warding veil"), ABJURER_GUILD)
    reduction = _scale(mastery, 0.45, 0.75)
    members = _listeners(caster)
    for m in members:
        h = _handler(m)
        if h is not None:
            h.add(AegisDomeBuff, duration=WARD_SECONDS, to_cache={"reduction": reduction})
    pct = int(round(reduction * 100))
    caster.msg("You raise an aegis dome over your party. Area spells hit %d%% softer for 5 minutes." % pct)
    for m in members:
        if m is not caster:
            m.msg("%s raises an aegis dome over the party. Area spells hit %d%% softer." % (caster.key, pct))
    return True, None


def ward_reduction(char):
    b = _buff(char, AegisDomeBuff.key)
    if b is None:
        return 0.0
    return float(_cache_val(b, "reduction", 0.45) or 0.45)


def apply_aoe_damage(victim, amount, source=None):
    """Damage a player with a boss or monster area spell, reduced by the party ward.

    Returns the damage actually dealt. Boss scripts and raid simulations
    should route area spell damage through this function.
    """
    amount = max(0, int(amount or 0))
    red = ward_reduction(victim)
    dealt = amount
    if red > 0 and amount > 0:
        dealt = max(1, int(round(amount * (1.0 - red))))
        victim.msg("The aegis dome absorbs %d of the area blast." % (amount - dealt))
    victim.db.hp = int(victim.db.hp or 0) - dealt
    return dealt


def monster_aoe(mob, amount, room=None, exclude=()):
    """Hit every player in the room with an area spell. Returns {player: dealt}."""
    from world import party_system

    room = room or getattr(mob, "location", None)
    out = {}
    if room is None:
        return out
    for obj in list(room.contents):
        if obj in exclude or not party_system.is_player(obj):
            continue
        if int(getattr(obj.db, "hp", 0) or 0) <= 0:
            continue
        out[obj] = apply_aoe_damage(obj, amount, source=mob)
    return out


# ------------------------------------------------------------------ weaken
def _weaken_records(mob, now=None):
    now = time.time() if now is None else now
    recs = getattr(mob.db, "party_weaken", None)
    recs = dict(recs) if isinstance(recs, Mapping) else {}
    live = {k: v for k, v in recs.items() if float(v.get("until", 0)) > now}
    return live


def weaken_sources(mob):
    """Active weaken sources on a monster: {'aegis': {...}, 'coven': {...}}."""
    out = {}
    h = None
    try:
        from evennia.contrib.rpg.buffs import BuffHandler

        if hasattr(mob, "buffs"):
            h = mob.buffs
    except Exception:
        h = None
    if h is not None:
        try:
            for b in h.get_by_type(WeakenBuff).values() if hasattr(h, "get_by_type") else []:
                src = _cache_val(b, "origin", "")
                out[src] = {
                    "damage_down": float(_cache_val(b, "damage_down", 0.0)),
                    "resist_down": float(_cache_val(b, "resist_down", 0.0)),
                }
        except Exception:
            pass
    for src, rec in _weaken_records(mob).items():
        out.setdefault(src, rec)
    return out


WEAKEN_DAMAGE_CAP = 0.35
WEAKEN_RESIST_CAP = 0.40


def weaken_damage_down(mob):
    total = sum(float(v.get("damage_down", 0.0)) for v in weaken_sources(mob).values())
    return min(WEAKEN_DAMAGE_CAP, total)


def weaken_resist_down(mob):
    total = sum(float(v.get("resist_down", 0.0)) for v in weaken_sources(mob).values())
    return min(WEAKEN_RESIST_CAP, total)


def outgoing_damage_mult(mob):
    """Multiplier on a monster's damage after weaken debuffs."""
    try:
        return 1.0 - weaken_damage_down(mob)
    except Exception:
        return 1.0


def resistance_mult(mob):
    """Multiplier on a monster's resistances after weaken (1.0 = unchanged)."""
    try:
        return 1.0 - weaken_resist_down(mob)
    except Exception:
        return 1.0


def _find_monster(char, text):
    from world import combat

    text = (text or "").strip()
    room = char.location
    if room is None:
        return None
    mobs = [o for o in room.contents if combat.is_monster(o) and int(o.db.hp or 0) > 0]
    if not text:
        cur = getattr(char.ndb, "combat_target", None)
        return cur if cur in mobs else None
    low = text.lower()
    for m in mobs:
        names = [m.key.lower(), str(m.db.short_name or "").lower()]
        if low in names:
            return m
    for m in mobs:
        names = [m.key.lower(), str(m.db.short_name or "").lower()]
        if any(low in n or any(w.startswith(low) for w in n.split()) for n in names):
            return m
    return None


def _apply_weaken(mob, source, damage_down, resist_down):
    h = None
    try:
        if hasattr(mob, "buffs"):
            h = mob.buffs
    except Exception:
        h = None
    if h is not None:
        h.add(
            WeakenBuff,
            key="party_weaken_" + source,
            duration=WEAKEN_SECONDS,
            to_cache={"origin": source, "damage_down": damage_down, "resist_down": resist_down},
        )
        return
    recs = _weaken_records(mob)
    recs[source] = {
        "damage_down": damage_down,
        "resist_down": resist_down,
        "until": time.time() + WEAKEN_SECONDS,
    }
    mob.db.party_weaken = recs


def weaken(caster, text):
    abj = in_guild(caster, ABJURER_GUILD)
    witch = in_guild(caster, WITCH_GUILD)
    if not (abj or witch):
        return False, "Only an Abjurer or a Witch knows how to weaken a foe."
    mob = _find_monster(caster, text)
    if mob is None:
        return False, "Weaken what? Name a monster here."
    if not _spend_sp(caster, WEAKEN_SP_COST):
        return False, "You need %d SP to weaken a foe." % WEAKEN_SP_COST
    name = str(mob.db.short_name or mob.key)
    done = []
    if abj:
        m = mastery_pct(caster, ("weaken", "disrupt arcana"), ABJURER_GUILD)
        _apply_weaken(mob, "aegis", _scale(m, 0.10, 0.20), _scale(m, 0.08, 0.15))
        done.append("aegis")
    if witch:
        m = mastery_pct(caster, ("weaken", "clairvoyance"), WITCH_GUILD)
        _apply_weaken(mob, "coven", _scale(m, 0.10, 0.18), _scale(m, 0.12, 0.22))
        done.append("coven")
    dd = int(round(weaken_damage_down(mob) * 100))
    rd = int(round(weaken_resist_down(mob) * 100))
    if "coven" in done and "aegis" not in done:
        caster.msg("You whisper a coven hex over %s. Its strength and resistances fray." % name)
    else:
        caster.msg("You lay a weakening seal on %s. Its strength and resistances fray." % name)
    caster.msg("%s is weakened: damage down %d%%, resistances down %d%%." % (name.capitalize(), dd, rd))
    if caster.location:
        caster.location.msg_contents("%s weakens %s." % (caster.key, name), exclude=[caster])
    return True, None


# ------------------------------------------------------------------ probe
_NAME_HINTS = {
    "fire": (("frost", "ice", "snow", "water", "mire"), ("fire", "flame", "ember")),
    "frost": (("fire", "flame"), ("frost", "ice", "cold")),
    "ice": (("fire", "flame"), ("ice", "frost", "cold")),
    "skeleton": (("holy", "blunt"), ("poison", "dark")),
    "undead": (("holy",), ("poison", "dark")),
    "ghoul": (("holy", "fire"), ("poison", "dark")),
    "zombie": (("holy", "fire"), ("poison",)),
    "golem": (("lightning",), ("physical",)),
    "ooze": (("fire", "cold"), ("physical",)),
    "slime": (("fire", "cold"), ("physical",)),
    "wisp": (("arcane",), ("physical",)),
    "troll": (("fire",), ()),
    "hound": (("cold",), ()),
    "spider": (("fire",), ("poison",)),
    "demon": (("holy",), ("dark", "fire")),
    "plant": (("fire",), ()),
    "briar": (("fire",), ()),
    "treant": (("fire",), ()),
}


def vulnerabilities_of(mob):
    """Return (weak, resist, traits) for a monster.

    Uses explicit db.vulnerabilities / db.resistances / db.raid_traits when
    the monster has them, otherwise infers from area resists and name hints.
    """
    weak, resist, traits = {}, {}, []
    db = mob.db
    explicit_w = getattr(db, "vulnerabilities", None)
    explicit_r = getattr(db, "resistances", None)
    if isinstance(explicit_w, Mapping):
        weak.update({str(k).lower(): float(v) for k, v in explicit_w.items()})
    elif hasattr(explicit_w, "__iter__") and not isinstance(explicit_w, (str, Mapping)):
        weak.update({str(k).lower(): 0.25 for k in explicit_w})
    if isinstance(explicit_r, Mapping):
        resist.update({str(k).lower(): float(v) for k, v in explicit_r.items()})
    elif hasattr(explicit_r, "__iter__") and not isinstance(explicit_r, (str, Mapping)):
        resist.update({str(k).lower(): 0.25 for k in explicit_r})
    if not weak and not resist:
        name = (str(mob.key) + " " + str(getattr(db, "short_name", "") or "")).lower()
        for hint, (w, r) in _NAME_HINTS.items():
            if hint in name:
                for e in w:
                    weak.setdefault(e, 0.25)
                for e in r:
                    resist.setdefault(e, 0.25)
    try:
        mr = float(getattr(db, "magic_resist", 0) or 0)
        pr = float(getattr(db, "physical_resist", 0) or 0)
        if mr > 0:
            resist.setdefault("arcane", mr)
        if pr > 0:
            resist.setdefault("physical", pr)
    except Exception:
        pass
    darwin = getattr(db, "darwin_resist", None)
    if hasattr(darwin, "items"):
        for k, v in darwin.items():
            try:
                if float(v) > 0:
                    resist[str(k).lower()] = max(resist.get(str(k).lower(), 0.0), float(v))
            except Exception:
                pass
    rt = getattr(db, "raid_traits", None)
    if (isinstance(rt, (list, tuple)) or hasattr(rt, "__iter__") and not isinstance(rt, (str, Mapping))):
        traits.extend(str(t) for t in rt)
    for attr, label in (
        ("swamp_mechanics", None),
        ("boss", "boss"),
        ("is_boss", "boss"),
        ("sovereign", "sovereign boss"),
    ):
        val = getattr(db, attr, None)
        if attr == "swamp_mechanics" and (isinstance(val, (list, tuple)) or hasattr(val, "__iter__") and not isinstance(val, (str, Mapping))):
            traits.extend(str(v).replace("_", " ") for v in val)
        elif val and label:
            traits.append(label)
    try:
        from world import combat

        prof = combat.endgame_multi_attack_profile(mob)
        if prof:
            traits.append("multi attack")
    except Exception:
        pass
    seen = []
    for t in traits:
        if t not in seen:
            seen.append(t)
    return weak, resist, seen


def probe(caster, text):
    if not in_guild(caster, WITCH_GUILD):
        return False, "Only a Witch of the Coven of Mind can probe a foe's weaknesses."
    mob = _find_monster(caster, text)
    if mob is None:
        return False, "Probe what? Name a monster here."
    if not _spend_sp(caster, PROBE_SP_COST):
        return False, "You need %d SP to probe a foe." % PROBE_SP_COST
    weak, resist, traits = vulnerabilities_of(mob)
    name = str(mob.db.short_name or mob.key)
    lines = ["You probe %s and read its nature." % name]
    if weak:
        lines.append("Weak to: " + ", ".join(
            "%s %d%%" % (k, int(round(v * 100))) for k, v in sorted(weak.items())))
    else:
        lines.append("Weak to: nothing you can sense.")
    rd = weaken_resist_down(mob)
    if resist:
        parts = []
        for k, v in sorted(resist.items()):
            pct = int(round(v * 100))
            if rd > 0:
                parts.append("%s %d%% (weakened to %d%%)" % (k, pct, int(round(pct * (1 - rd)))))
            else:
                parts.append("%s %d%%" % (k, pct))
        lines.append("Resists: " + ", ".join(parts))
    else:
        lines.append("Resists: nothing in particular.")
    lines.append("Traits: " + (", ".join(traits) if traits else "none special"))
    try:
        from world import mob_reboot_kits
        lines.extend(mob_reboot_kits.format_mob_scout_lines(mob, detailed=True))
    except Exception:
        pass
    srcs = weaken_sources(mob)
    if srcs:
        lines.append("Weakened by: " + ", ".join(sorted(srcs)))
    caster.msg("\n".join(lines))
    return True, None


def active_songs_text(char):
    lines = []
    for key, cls in SONG_BUFFS.items():
        left = song_timeleft(char, key)
        if left > 0:
            lines.append("%s: %d:%02d left" % (SONGS[key]["name"], left // 60, left % 60))
    if ward_reduction(char) > 0:
        lines.append("Aegis Dome: active")
    return "\n".join(lines) if lines else "No party songs or wards on you."
