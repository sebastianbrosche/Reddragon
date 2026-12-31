"""
Gnosis hints for stuck or unaware newbies (29 Dec 2026).

  - idle in the same room for a while
  - the same failed command repeated
  - gold lying on the ground (loot, autoloot on)
  - a risen zombie in the room (dig grave before corpses rise)
  - low HP (the Fountain of Healing)

Hints are plain text, personal, and fade: each hint stops once the player
has used the suggested command, and each kind shows at most a few times.
Players who muted the Newbie channel get no hints.
"""

import random
import time

from evennia.scripts.scripts import DefaultScript

IDLE_SECONDS = 600
FAIL_REPEAT = 3
MAX_SHOWS = 2
HINT_GAP_SECONDS = 600
MAX_LEVEL = 25
SCRIPT_KEY = "onboarding_hint_ticker"

IDLE_HINTS = (
    "Gnosis [|cnewbie|n]: Still here? Type newbie to see your checklist.",
    "Gnosis [|cnewbie|n]: Lost? Type where gnosis for a path to me.",
    "Gnosis [|cnewbie|n]: Standing still is safe and useless. Try newbie.",
    "Gnosis [|cnewbie|n]: The monsters will not come to you. Sadly.",
    "Gnosis [|cnewbie|n]: Type where weapons to find the weapon shop.",
    "Gnosis [|cnewbie|n]: Need gold? Type talk gnosis quest at my shrine.",
    "Gnosis [|cnewbie|n]: Hurt? The Fountain of Healing is at warp, se, s.",
    "Gnosis [|cnewbie|n]: Type look to see what is around you.",
    "Gnosis [|cnewbie|n]: Hunting grounds: warp, se, e, then list areas.",
    "Gnosis [|cnewbie|n]: You can walk faster with commas: n, n, e.",
    "Gnosis [|cnewbie|n]: Type help for commands. I believe in you. Mostly.",
    "Gnosis [|cnewbie|n]: Sell beast parts to my sister Sisong. warp, se.",
    "Gnosis [|cnewbie|n]: Type score to see how you are doing.",
    "Gnosis [|cnewbie|n]: Stuck in a corner? Type warp to get home.",
    "Gnosis [|cnewbie|n]: Gold on the ground? Type loot.",
    "Gnosis [|cnewbie|n]: Corpses rise again. Type dig grave.",
    "Gnosis [|cnewbie|n]: Type inventory to see what you carry.",
    "Gnosis [|cnewbie|n]: Achman east of the guild raises your level.",
    "Gnosis [|cnewbie|n]: Shops are one street north of the guild.",
    "Gnosis [|cnewbie|n]: Type newbie. It is a list. Lists help.",
    "Gnosis [|cnewbie|n]: Even statues move more than you right now.",
)

FAIL_HINTS = (
    "Gnosis [|cnewbie|n]: That command is not working. Type help, or newbie.",
    "Gnosis [|cnewbie|n]: The realm did not understand that. Try help.",
    "Gnosis [|cnewbie|n]: Same mistake again. Type newbie for exact commands.",
    "Gnosis [|cnewbie|n]: Commands are short words, like look, loot, kill rat.",
    "Gnosis [|cnewbie|n]: Try where gnosis if you are lost.",
    "Gnosis [|cnewbie|n]: Spelling matters. Type newbie to see commands.",
    "Gnosis [|cnewbie|n]: That did not work. Type look to get your bearings.",
    "Gnosis [|cnewbie|n]: Stuck typing? Type warp and start fresh.",
    "Gnosis [|cnewbie|n]: Try the command exactly as the checklist shows it.",
    "Gnosis [|cnewbie|n]: Type newbie. The steps list the exact commands.",
    "Gnosis [|cnewbie|n]: If a door will not open, check the exits line.",
    "Gnosis [|cnewbie|n]: Unknown command. help lists what the realm knows.",
    "Gnosis [|cnewbie|n]: Breathe. Then type look.",
    "Gnosis [|cnewbie|n]: Three misses. Let me help: type newbie.",
    "Gnosis [|cnewbie|n]: The keyboard is fine. The command was not.",
    "Gnosis [|cnewbie|n]: Try talk gnosis when you reach my shrine.",
    "Gnosis [|cnewbie|n]: Type inventory to see what you can use.",
    "Gnosis [|cnewbie|n]: Lost and confused? where <place> gives a path.",
    "Gnosis [|cnewbie|n]: Nothing happened. Try a simpler command.",
    "Gnosis [|cnewbie|n]: I have seen this before. Type help.",
)

LOOT_HINTS = (
    "Gnosis [|cnewbie|n]: Gold on the ground. Type loot to pick it up.",
    "Gnosis [|cnewbie|n]: Coins lying there. Type loot, or get coins.",
    "Gnosis [|cnewbie|n]: Free gold. Type loot before someone else does.",
    "Gnosis [|cnewbie|n]: Type loot to gather coins and corpse loot.",
    "Gnosis [|cnewbie|n]: Want it automatic? Type autoloot on.",
    "Gnosis [|cnewbie|n]: Gold does not jump into pockets. Type loot.",
    "Gnosis [|cnewbie|n]: Loot on the ground. Type loot.",
    "Gnosis [|cnewbie|n]: Pick that up with loot. autoloot on does it for you.",
    "Gnosis [|cnewbie|n]: Shiny coins. Type loot.",
    "Gnosis [|cnewbie|n]: Type loot after a kill to collect the gold.",
    "Gnosis [|cnewbie|n]: That gold is yours if you type loot.",
    "Gnosis [|cnewbie|n]: Coins on the floor. Type loot.",
    "Gnosis [|cnewbie|n]: Do not leave gold behind. Type loot.",
    "Gnosis [|cnewbie|n]: Type loot, or autoloot on to never forget.",
    "Gnosis [|cnewbie|n]: A pile of coins waits. Type loot.",
    "Gnosis [|cnewbie|n]: Gold on the ground is not decoration. Type loot.",
    "Gnosis [|cnewbie|n]: Type get coins or loot.",
    "Gnosis [|cnewbie|n]: Sisong likes gold. Type loot first.",
    "Gnosis [|cnewbie|n]: Loot it. Type loot.",
    "Gnosis [|cnewbie|n]: Your purse looks lonely. Type loot.",
)

GRAVE_HINTS = (
    "Gnosis [|cnewbie|n]: That zombie rose from a corpse. Bury corpses with dig grave.",
    "Gnosis [|cnewbie|n]: Unburied corpses rise. Type dig grave after a kill.",
    "Gnosis [|cnewbie|n]: A risen dead thing. Next time, dig grave.",
    "Gnosis [|cnewbie|n]: Type dig grave to stop corpses coming back.",
    "Gnosis [|cnewbie|n]: autodig on buries corpses for you.",
    "Gnosis [|cnewbie|n]: Zombies hate graves. Type dig grave.",
    "Gnosis [|cnewbie|n]: Kill it, then bury the rest. dig grave.",
    "Gnosis [|cnewbie|n]: The dead walk because nobody dug. dig grave.",
    "Gnosis [|cnewbie|n]: Type dig grave on a corpse to keep it down.",
    "Gnosis [|cnewbie|n]: Risen zombies are yesterday's corpses. dig grave.",
    "Gnosis [|cnewbie|n]: Bury corpses. Command: dig grave.",
    "Gnosis [|cnewbie|n]: Or type autodig on and forget about it.",
    "Gnosis [|cnewbie|n]: Graves are cheaper than dying. dig grave.",
    "Gnosis [|cnewbie|n]: That thing used to be a corpse. dig grave next time.",
    "Gnosis [|cnewbie|n]: Corpses left alone get up. Type dig grave.",
    "Gnosis [|cnewbie|n]: Put it down, then dig grave.",
    "Gnosis [|cnewbie|n]: A shovel beats a zombie. dig grave.",
    "Gnosis [|cnewbie|n]: Undead rise from unburied bodies. dig grave.",
    "Gnosis [|cnewbie|n]: Type bury corpse or dig grave.",
    "Gnosis [|cnewbie|n]: Keep the graveyard tidy. dig grave.",
)

LOW_HP_HINTS = (
    "Gnosis [|cnewbie|n]: You are badly hurt. The Fountain of Healing is south of the Newbie Guild Entrance.",
    "Gnosis [|cnewbie|n]: Low health. Drink from the fountain: warp, se, s.",
    "Gnosis [|cnewbie|n]: You look half dead. Fountain: warp, se, s, drink fountain.",
    "Gnosis [|cnewbie|n]: Heal up at the Fountain of Healing. where fountain",
    "Gnosis [|cnewbie|n]: Bleeding is a bad look. Try the fountain, warp, se, s.",
    "Gnosis [|cnewbie|n]: The fountain restores HP, SP and EP. warp, se, s.",
    "Gnosis [|cnewbie|n]: Rest, drink a potion, or visit the fountain.",
    "Gnosis [|cnewbie|n]: Low HP. Type where fountain for the way.",
    "Gnosis [|cnewbie|n]: The fountain is free. Your life is not. warp, se, s.",
    "Gnosis [|cnewbie|n]: Drink fountain at the Fountain of Healing.",
    "Gnosis [|cnewbie|n]: You are hurt. Fountain south of the Newbie Guild.",
    "Gnosis [|cnewbie|n]: Retreat to the fountain before something finishes you.",
    "Gnosis [|cnewbie|n]: warp, se, s, drink fountain. Full heal.",
    "Gnosis [|cnewbie|n]: Wounded? The fountain mends everything.",
    "Gnosis [|cnewbie|n]: Consider the fountain before the grave considers you.",
    "Gnosis [|cnewbie|n]: Health low. Fountain of Healing: where fountain",
    "Gnosis [|cnewbie|n]: A potion helps. The fountain helps more.",
    "Gnosis [|cnewbie|n]: Go drink from the fountain. warp, se, s.",
    "Gnosis [|cnewbie|n]: You need healing. The fountain is close to me.",
    "Gnosis [|cnewbie|n]: Live a little longer. Fountain: warp, se, s.",
)

POOLS = {"idle": IDLE_HINTS, "fail": FAIL_HINTS, "loot": LOOT_HINTS,
         "grave": GRAVE_HINTS, "lowhp": LOW_HP_HINTS}


def _is_player(char):
    from world.onboarding import is_player

    return is_player(char)


def _muted(char):
    try:
        from world.gnosis_nudge import newbie_tips_muted

        return newbie_tips_muted(char)
    except Exception:
        return False


def _state(char):
    return dict(getattr(char.db, "hint_state", None) or {})


def _save(char, st):
    char.db.hint_state = st


def learned(char, kind):
    return bool(_state(char).get("learned_" + kind))


def mark_learned(char, kind):
    st = _state(char)
    st["learned_" + kind] = True
    _save(char, st)


def send_hint(char, kind, now=None, rng=None):
    if not _is_player(char) or _muted(char):
        return None
    from world import first_steps_pacing as pacing

    if getattr(char.db, "first_steps_off", False) and kind != "lowhp":
        return None
    paced = bool(getattr(char.db, "first_steps_active", False)) and kind != "lowhp"
    if paced and not pacing.ready(char):
        return None
    from world import gnosis_voice

    if not gnosis_voice.in_realm(char):
        return None
    from world.onboarding import level_of

    if level_of(char) > MAX_LEVEL:
        return None
    now = time.time() if now is None else now
    st = _state(char)
    if st.get("learned_" + kind):
        return None
    if int(st.get("shown_" + kind, 0)) >= MAX_SHOWS:
        return None
    important = kind == "lowhp"
    gap_key = "last_lowhp" if important else "last_any"
    if now - float(st.get(gap_key, 0) or 0) < HINT_GAP_SECONDS:
        return None
    line = (rng or random).choice(POOLS[kind])
    st["shown_" + kind] = int(st.get("shown_" + kind, 0)) + 1
    st["last_any"] = now
    if important:
        st["last_lowhp"] = now
    _save(char, st)
    if paced:
        pacing.start_cooldown(char)
    gnosis_voice.deliver(char, line, important=important, kind=kind, now=now)
    return line


def room_has_gold(room):
    if room is None:
        return False
    for o in room.contents:
        if getattr(o.db, "is_coin_pile", False):
            return True
        if getattr(o.db, "is_corpse", False) and not getattr(o.db, "looted", False):
            if int(getattr(o.db, "gold", 0) or 0) + int(getattr(o.db, "silver", 0) or 0) + int(getattr(o.db, "bronze", 0) or 0) > 0:
                return True
    return False


def room_has_risen(room):
    if room is None:
        return False
    for o in room.contents:
        if getattr(o.db, "is_reanimated", False) and int(getattr(o.db, "hp", 1) or 0) > 0:
            return True
    return False


def low_hp(char):
    try:
        hp = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 0)
        return mx > 0 and hp > 0 and hp * 100 < mx * 35
    except Exception:
        return False


def on_enter(char):
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    room = getattr(char, "location", None)
    char.ndb.hint_room_id = getattr(room, "id", None)
    char.ndb.hint_room_since = time.time()
    from world import gnosis_voice

    if not gnosis_voice.in_realm(char):
        return None
    # Shrine arrival delivers death advice in person through the greeting.
    if getattr(room.db, "area_id", None) != "gnosis_shrine" and getattr(char.db, "gnosis_death_pending", False):
        gnosis_voice.check_progress(char)
    if room_has_gold(room):
        send_hint(char, "loot")
    if room_has_risen(room):
        send_hint(char, "grave")
    if low_hp(char):
        send_hint(char, "lowhp")


def note_command(char, raw, failed=False):
    """Track activity, learned commands and repeated failures."""
    if not _is_player(char):
        return
    now = time.time()
    char.ndb.hint_last_cmd = now
    text = (raw or "").strip().lower()
    verb = text.split()[0] if text else ""
    if verb in ("loot", "autoloot", "get", "take") and not failed:
        if verb in ("loot", "autoloot") or "coin" in text:
            mark_learned(char, "loot")
            try:
                from world import onboarding_quests

                onboarding_quests.mark_step(char, "loot")
            except Exception:
                pass
    if (verb in ("bury", "dig", "autodig", "autobury") or text.startswith("dig grave")) and not failed:
        mark_learned(char, "grave")
    if verb in ("drink", "sip", "quaff") and "fountain" in text:
        mark_learned(char, "lowhp")
    if failed:
        last = getattr(char.ndb, "hint_fail_text", None)
        count = int(getattr(char.ndb, "hint_fail_count", 0) or 0)
        count = count + 1 if last == text else 1
        char.ndb.hint_fail_text = text
        char.ndb.hint_fail_count = count
        if count >= FAIL_REPEAT:
            char.ndb.hint_fail_count = 0
            send_hint(char, "fail", now)
    else:
        char.ndb.hint_fail_count = 0


def check_idle(char, now=None):
    now = time.time() if now is None else now
    room = getattr(char, "location", None)
    rid = getattr(room, "id", None)
    if getattr(char.ndb, "hint_room_id", None) != rid:
        char.ndb.hint_room_id = rid
        char.ndb.hint_room_since = now
        return None
    last = getattr(char.ndb, "hint_last_cmd", None) or getattr(char.ndb, "hint_room_since", None)
    if last is None:
        char.ndb.hint_last_cmd = now
        char.ndb.hint_room_since = now
        return None
    since = max(float(last), float(getattr(char.ndb, "hint_room_since", 0) or 0))
    if now - since >= IDLE_SECONDS:
        char.ndb.hint_last_cmd = now
        return send_hint(char, "idle", now)
    if room_has_gold(room):
        return send_hint(char, "loot", now)
    if room_has_risen(room):
        return send_hint(char, "grave", now)
    return None


def tick():
    from evennia.objects.models import ObjectDB

    now = time.time()
    for char in ObjectDB.objects.filter(db_typeclass_path__endswith="characters.Character"):
        try:
            if char.sessions.count() and _is_player(char):
                from world import gnosis_voice

                gnosis_voice.check_progress(char)
                check_idle(char, now)
        except Exception:
            continue


class OnboardingHintTicker(DefaultScript):
    """Checks online players every 60 seconds for idle or unaware newbies."""

    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "Gnosis stuck and awareness hints."
        self.interval = 60
        self.persistent = True
        self.start_delay = True

    def at_repeat(self, **kwargs):
        tick()


def ensure_hint_script():
    from evennia.utils.search import search_script
    from evennia.utils.create import create_script

    found = list(search_script(SCRIPT_KEY))
    if found:
        script = found[0]
        if not script.is_active:
            script.start()
        return script
    return create_script(OnboardingHintTicker, key=SCRIPT_KEY, persistent=True, autostart=True)
