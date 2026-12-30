"""
HOLM death and Hell overhaul, after the Islands of Myth death procedure
Sebastian pasted on 27 Dec 2026 (reference/iom_log_20261227_hell.txt).

  death      [death]: <Name> died (<Killer>). goes to every online player,
             then the IoM death lines, then the soul lands in HELL under the
             classic HELL banner.
  HELL       hub with Lucifer Morningstar, who sneers 'Enjoy your stay' when a
             soul walks back in. East Hall of Resurrection, west Hall of
             Reincarnation, south Docks of the River Acheron.
  Charon     talk to ferryman explains the toll. enter boat / board / embark /
             ferry starts a short paced crossing that charges the canonical
             ferry toll once and lands the soul at the Edge of Life.
  return     Edge of Life and four Tunnel of Flame rooms. Walking east out of
             the last tunnel returns the soul to life at the Adventurer Guild
             Entrance.
  wimpy      wimpy <percent> auto-flee when HP drops to that share.
  guards     a Valenholm City Guard you attacked remembers you for 5 minutes.

No em dashes or en dashes.
"""

import random
import time

HELL_ASCII = "\n".join((
    r"|r(\ |y|\ |530/|r)\  |Y/\|r  |530/ \|n",
    r"|530 \|r/|y \|530/ \|r/|Y__|530\ |r/|y__|530\|n",
    "|Y   H  E  L  L|n",
))


def hell_banner():
    return HELL_ASCII + "\n\n" + HELL_PROSE

HELL_PROSE = (
    "Flames lick up around you as you land in the fiery pits of the underworld. "
    "Screams of pain and anguish echo all around you, though you can see no one "
    "through the flames. Though you are dead, your hair crackles and your skin "
    "burns. Welcome to the afterlife!\n\n"
    "East, the Hall of Resurrection waits for souls who hope to return to their old "
    "bodies. West, the Hall of Reincarnation waits for souls ready for a new one. "
    "South, worn steps descend to the Docks of the River Acheron, where Charon keeps "
    "his longboat."
)

LUCIFER_DESC = (
    "Standing here in all his splendor, welcoming you to your monstrous eternity, is "
    "Satan. His glowing golden curls frame his perfect choir boy face. His rosy "
    "complexion and crystal blue eyes give him the face of an angel. He is dressed "
    "in a red cloak, and the only sign of his fall from grace are the hideous "
    "bat-like wings that protrude from his back. He looks like he is plotting his "
    "revenge, but that must be your imagination playing games with you."
)

CHARON_DESC = (
    "A stooped figure is hunched over in his boat. His cloaks are tattered and his "
    "rowing stick is slowly rotting. As he looks up at you, you see his face is that "
    "of a skull covered with a film of skin. A red glow emanates from his eye "
    "sockets and he beckons you to step aboard."
)

LONGBOAT_DESC = (
    "A long, narrow boat of black wood floats at the end of the dock, its hull wet "
    "and gleaming. Charon stands in it, leaning on his rowing stick. To cross, type "
    "enter boat, board or embark."
)

LUCIFER_SNEER = "Lucifer Morningstar sneers at you and says, 'Enjoy your stay'."

RETURN_ROOM_IDS = ("hell_edge_of_life", "hell_tunnel_1", "hell_tunnel_2", "hell_tunnel_3", "hell_tunnel_4")
TUNNEL_EXIT_ROOM = "hell_tunnel_4"
EDGE_ROOM = "hell_edge_of_life"
DOCKS_ROOM = "hell_ferry"
HUB_ROOM = "hell_hub"

CROSSING_BEAT_SECONDS = 1.2
GUARD_MEMORY_SECONDS = 300
DEFAULT_WIMPY = 25


# ------------------------------------------------------------------ helpers
def _hell_id(room):
    if room is None:
        return None
    try:
        tags = room.tags.get(category="hell_id", return_list=True) or []
    except Exception:
        return None
    return tags[0] if tags else None


def is_player(obj):
    if obj is None:
        return False
    if getattr(obj, "db_account_id", None):
        return True
    try:
        return bool(obj.is_typeclass("typeclasses.characters.Character", exact=False)) and not getattr(obj.db, "is_monster", False)
    except Exception:
        return False


def is_dead_soul(char):
    db = getattr(char, "db", None)
    if db is None:
        return False
    if getattr(db, "in_hell", False) or getattr(db, "dead", False):
        return True
    return _hell_id(getattr(char, "location", None)) is not None


def hell_room(rid):
    from evennia.utils.search import search_object_by_tag

    found = search_object_by_tag(key=rid, category="hell_id")
    return found[0] if found else None


def escape_pipes(text):
    """Evennia treats | as a colour code marker, so literal pipes are doubled."""
    return (text or "").replace("|", "||")




# ------------------------------------------------------------------ death
def death_broadcast_line(char, killer):
    kname = None
    if killer is not None:
        try:
            kname = killer.tier_name() if hasattr(killer, "tier_name") else killer.key
        except Exception:
            kname = getattr(killer, "key", None)
    kname = (kname or "misadventure").strip()
    if kname[:1].islower():
        kname = kname[0].upper() + kname[1:]
    return "[death]: %s died (%s)." % (char.key, kname)


def broadcast_death(char, killer):
    """Kept for callers; deaths now go to the native [Death] channel."""
    try:
        from world import death_channel

        return death_channel.announce_player_death(char, killer=killer)
    except Exception:
        pass
    line = death_broadcast_line(char, killer)
    try:
        from evennia.objects.models import ObjectDB

        for obj in ObjectDB.objects.filter(db_typeclass_path__endswith="characters.Character"):
            if obj.sessions.count():
                obj.msg(line)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        try:
            char.msg(line)
        except Exception:
            pass
    return line


def death_lines(char, killer):
    return ["You fall to the ground DEAD!"]


def after_death_lines():
    return ["You drop to the ground with an audible Thump.", "Your corpse is sucked away.", "You land in HELL."]


# ------------------------------------------------------------------ Lucifer
def on_enter_room(char, source_location):
    """Called from Character.at_post_move. Lucifer sneer, guard memory, tunnel exit."""
    if not is_player(char):
        return
    dest = char.location
    rid = _hell_id(dest)
    src = _hell_id(source_location)
    if rid == HUB_ROOM and src is not None and src != HUB_ROOM:
        char.msg(LUCIFER_SNEER)
    if src == TUNNEL_EXIT_ROOM and rid is None and getattr(char.db, "hell_returning", False):
        finish_return(char)
    guard_recognition(char)


# ------------------------------------------------------------------ Charon crossing
def charon_talk(char):
    from world.areas import hell

    carried = hell.count_moon_silt(char)
    text = ("Charon tells you: I am capable of returning you to the Land of the Living, for "
            "a fee of course. The toll is %d%% of your level's experience. Each Moon-Silt you "
            "offer lowers it by %d%%, down to %d%% with %d Moon-Silt. Please enter or board my "
            "boat if you wish to return to the living."
            % (hell.FERRY_PENALTY_PCT, hell.FERRY_SILT_DISCOUNT_PCT, hell.FERRY_PENALTY_FLOOR_PCT,
               hell.FERRY_SILT_USEFUL_MAX))
    if carried:
        text += " You carry %d Moon-Silt (offer them with: ferry <number>)." % carried
    return text


def charge_ferry_toll(char, moon_silt_count=0):
    """Apply the canonical ferry toll once. Returns (pct, xp_lost, used)."""
    from world.areas import hell

    try:
        offered = max(0, int(moon_silt_count or 0))
    except (TypeError, ValueError):
        offered = 0
    carried = hell.count_moon_silt(char)
    used = min(offered, carried, hell.FERRY_SILT_USEFUL_MAX)
    if used:
        hell._remove_moon_silt(char, used)
    pct = hell.ferry_penalty_pct(used)
    pen = hell._apply_penalty(char, pct)
    char.db.hell_returning = True
    char.db.last_return_path = "ferry"
    return pct, pen["xp_lost"], used


def _crossing_beats(char, toll):
    pct, xp_lost, used = toll
    silt = ""
    if used:
        silt = " He keeps the %d Moon-Silt you offered, so the toll is %d%%." % (used, pct)
    return [
        "You step onto the longboat.\nThe boat drifts off slowly into the fog.",
        "Charon, the Ferryman leans on his rowing stick.",
        "The fog begins to thin as you near the other side.\n\nYou feel a slight bump as the boat comes to rest.",
        ("Charon, the Ferryman sneers, 'Until we meet again, mortal...'\n"
         "Charon, the Ferryman reaches out and touches %s...%s\nYou shiver.\nYou feel drained. "
         "The crossing cost you %d experience." % (char.key, silt, xp_lost)),
    ]


def start_crossing(char, moon_silt_count=0, instant=False, scheduler=None):
    """Board Charon's longboat at the Docks of the River Acheron."""
    if not is_dead_soul(char):
        char.msg("You are alive. Only souls in Hell board Charon's longboat.")
        return False
    rid = _hell_id(char.location)
    if rid in RETURN_ROOM_IDS:
        char.msg("You have already crossed. Walk east through the Tunnel of Flame to return to the living.")
        return False
    if rid != DOCKS_ROOM:
        char.msg("Charon's longboat waits at the Docks of the River Acheron, south of HELL.")
        return False
    if getattr(char.ndb, "charon_crossing", False):
        char.msg("You are already on Charon's longboat. The fog slides past.")
        return False
    char.ndb.charon_crossing = True
    toll = charge_ferry_toll(char, moon_silt_count)
    beats = _crossing_beats(char, toll)
    if instant:
        for b in beats:
            char.msg(b)
        _arrive_edge(char)
        return True
    if scheduler is None:
        from evennia.utils import delay as scheduler

    char.msg(beats[0])
    for i, beat in enumerate(beats[1:], start=1):
        scheduler(CROSSING_BEAT_SECONDS * i, _beat, char, beat)
    scheduler(CROSSING_BEAT_SECONDS * len(beats), _arrive_edge, char)
    return True


def _beat(char, text):
    try:
        if getattr(char.ndb, "charon_crossing", False):
            char.msg(text)
    except Exception:
        pass


def _arrive_edge(char):
    char.ndb.charon_crossing = False
    edge = hell_room(EDGE_ROOM)
    if edge is None:
        char.msg("The fog will not lift. Type resurrect to return to life.")
        return
    char.move_to(edge, quiet=True)
    char.msg("You step from the boat.")
    try:
        char.execute_cmd("look")
    except Exception:
        pass


# ------------------------------------------------------------------ return to life
def finish_return(char):
    char.db.hell_returning = False
    char.db.in_hell = False
    char.db.dead = False
    char.db.is_dead = False
    char.db.hell_room = None
    try:
        if char.db.max_hp is not None:
            char.db.hp = int(char.db.max_hp)
    except Exception:
        pass
    try:
        from world import spells

        spells.restore_sp(char)
    except Exception:
        pass
    char.msg("You enter the land of the living once more.")


def on_return_walk_arrival(char, source_location):
    """If a returning soul reaches the guild by the tunnel exit, restore life."""
    if getattr(char.db, "hell_returning", False) and _hell_id(source_location) == TUNNEL_EXIT_ROOM \
            and _hell_id(char.location) is None:
        finish_return(char)
        return True
    return False


# ------------------------------------------------------------------ wimpy
def get_wimpy(char):
    try:
        v = char.db.wimpy
        return DEFAULT_WIMPY if v is None else max(0, min(100, int(v)))
    except Exception:
        return DEFAULT_WIMPY


def wimpy_threshold_hit(char):
    pct = get_wimpy(char)
    if pct <= 0:
        return False
    try:
        hp, mx = int(char.db.hp), int(char.db.max_hp or 0)
    except Exception:
        return False
    return mx > 0 and hp > 0 and hp * 100 <= pct * mx


def check_wimpy(char, shock_chance=0.2, rng=None):
    """Auto-flee when HP is at or below wimpy percent. Returns True if the player fled."""
    if not wimpy_threshold_hit(char):
        return False
    rng = rng or random
    room = char.location
    exits = [e for e in (room.exits if room else []) if e.destination is not None]
    if not exits:
        char.msg("You try to FLEE, but there is nowhere to run.")
        return False
    ex = rng.choice(exits)
    from world import combat, room_lock, spell_chant

    spell_chant.cancel(char, "flee")
    lock_state = room_lock.get_room_lock_state(room, char)
    if lock_state["locked"]:
        res = room_lock.attempt_locked_flee(char, room, rng=rng)
        if res["message"]:
            char.msg(res["message"])
        if not res["escaped"]:
            return False
    combat.stop_combat(char)
    char.msg("You yell 'Exit stage %s'!" % ex.key)
    char.msg("You run away!")
    char.ndb.reddragon_brief = True
    char.ndb._room_lock_flee_pass = True
    try:
        ex.at_traverse(char, ex.destination)
    finally:
        char.ndb._room_lock_flee_pass = False
        char.ndb.reddragon_brief = False
    char.msg("You run into the room huffing and puffing.")
    if not getattr(char.db, "wimpy_hint_shown", False):
        char.db.wimpy_hint_shown = True
        char.msg("You can change this with wimpy <percent>")
    return True


# ------------------------------------------------------------------ guard memory
def is_city_guard(obj):
    if obj is None:
        return False
    name = (getattr(obj, "key", "") or "").lower()
    return "valenholm" in name and ("guard" in name or "watchman" in name)


def make_guard_fightable(guard):
    """Give a Valenholm City Guard combat stats so it can be fought (and remember attackers)."""
    if not is_city_guard(guard) or guard.db.is_monster:
        return guard
    guard.db.is_monster = True
    guard.db.city_guard = True
    guard.db.short_name = guard.key
    guard.db.proper_name = True
    guard.db.level = 25
    guard.db.max_hp = 900
    guard.db.hp = 900
    guard.db.dmg_min = 14
    guard.db.dmg_max = 24
    guard.db.xp_reward = 0
    guard.db.attack_verb = "strikes"
    return guard


def guard_tier_name(self):
    return self.key


def remember_guard_attack(char, target):
    if not is_city_guard(target):
        return
    mem = dict(target.db.guard_memory or {})
    mem[str(char.id)] = time.time()
    target.db.guard_memory = mem


def guard_recognition(char):
    room = char.location
    if room is None or is_dead_soul(char):
        return
    try:
        from world import pet_bounty
        if pet_bounty.is_marked_for_death(char):
            if pet_bounty.guard_hunt_marked(char) is not None:
                return
    except Exception:
        pass
    now = time.time()
    for obj in list(room.contents):
        if not is_city_guard(obj):
            continue
        mem = dict(obj.db.guard_memory or {})
        stamp = mem.get(str(char.id))
        if not stamp:
            continue
        if now - float(stamp) > GUARD_MEMORY_SECONDS:
            mem.pop(str(char.id), None)
            obj.db.guard_memory = mem
            continue
        from world import combat

        if combat.in_combat(char):
            continue
        make_guard_fightable(obj)
        char.msg("%s recognizes %s and attacks!" % (obj.key, char.key))
        combat.start_combat(char, obj, announce=False)
        return
