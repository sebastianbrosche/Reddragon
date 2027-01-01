"""Two-round spell chanting and the quick chant skill.

In combat, chants advance at the end of each existing combat round. Outside
combat, Evennia's non-persistent delay runs the same interval. Spell points
are spent only when a spell resolves, so a cancelled chant costs nothing.
"""

import random

START_LINES = (
    "You begin to chant. Try to look as though you know where this is going.",
    "You begin a solemn chant while magic takes its time finding its shoes.",
    "You start chanting, and the air politely waits to see what happens next.",
    "You launch into an incantation with the confidence of someone who read half the page.",
    "You begin chanting. Somewhere, a grammar teacher leans forward.",
    "You start weaving the first syllables together. They seem willing, mostly.",
    "You begin to chant in a voice reserved for royalty and people ordering soup.",
    "You clear your throat and begin chanting. The spell warms up reluctantly.",
    "You start chanting, carefully arranging words that would rather be left alone.",
    "You begin your chant. Magic, as usual, declines to be rushed.",
    "You murmur the opening of a chant and pretend the pause is dramatic.",
    "You begin chanting with great conviction and a reasonable grasp of pronunciation.",
    "You start the chant. The universe takes out a pen to make notes.",
    "You begin to chant, counting syllables on fingers you hope nobody is watching.",
    "You intone the first lines of your chant. A nearby speck of dust seems impressed.",
    "You begin chanting, and a little magic comes over to see what the fuss is about.",
    "You start your chant. Patience is a virtue, which makes this excellent practice.",
    "You begin chanting in the ancient tongue. It sounds ancient, anyway.",
    "You draw breath and begin chanting while the spell considers your application.",
    "You start chanting. The first half goes splendidly, as first halves often do.",
    "You begin to chant, giving everyone ample warning and very little explanation.",
    "You start chanting softly. Loudly would risk showing off before the spell works.",
)

QUICK_LINES = (
    "Your chant snaps shut a round early.",
    "You skip a verse. The spell does not appear to have noticed.",
    "Your chant finishes early, which is suspicious but welcome.",
    "The last syllables trip over each other and somehow arrive first.",
    "You cut the chant short. Magic shrugs and gets on with it.",
    "Your incantation skips ahead like a reader looking for the ending.",
    "You finish chanting before the sentence has time to object.",
    "The chant takes a shortcut. You decide not to ask which one.",
    "You clip the ending off your chant, and the spell still turns up.",
    "Your chant is done a round early. Brevity, for once, is appreciated.",
    "You compress the chant into record time. No refunds for unused syllables.",
    "The spell finishes early and looks rather proud of itself.",
    "You hurry through the chant with the grace of a practiced liar.",
    "Your chant wraps up early. Somewhere, a tutor frowns without knowing why.",
    "You swallow the final refrain. The magic works anyway.",
    "Your words arrive ahead of schedule and bring the spell with them.",
    "You end the chant a round early. The rhyme scheme will recover.",
    "The chant jumps to its conclusion. You were going to say that anyway.",
    "You deliver the abridged edition. It is just as magical and less tedious.",
    "Your chant snaps into place before anyone can get comfortable.",
    "You finish a round early, saving the room from several more syllables.",
    "The chant closes early. Efficiency has struck, and you were ready.",
)

INSTANT_LINES = (
    "The spell goes off before you remember to chant. Efficient, if a little startling.",
    "You think about casting, and the spell is already done. Saving breath counts as exercise.",
    "Your spell leaps out without a single syllable. The silence is almost rude.",
    "Instant magic. You had prepared such a lovely speech, too.",
    "The spell happens immediately, sparing everyone the recital.",
    "You release the spell before your lips agree on the first word.",
    "No chant, no delay. Magic has apparently learned to read your mind and kept the secret.",
    "Your spell arrives without warning, including to you.",
    "You cast instantly. Somewhere, a choir is out of work.",
    "The spell skips the entire chant and still expects full credit.",
    "You blink, and the spell is finished. Time has filed no objection.",
    "Your magic acts before you say a word, as magic sometimes does when it is showing off.",
    "The spell completes itself in an instant. You take a graceful bow anyway.",
    "You cast without chanting. The ancient words remain available for emergencies.",
    "Your spell is already over. You were just getting into character.",
    "Magic answers your thought before you can turn it into a chant.",
    "The spell flashes into being with no introduction whatsoever.",
    "You cast in the blink of an eye. Pronunciation was not required.",
    "Your spell goes off at once, like it had somewhere else to be.",
    "Not a word is spoken, and the spell is done. A rare victory for quiet.",
    "You intend to chant, but the spell has already left. Rude, yet effective.",
    "The instant spell saves you two whole rounds of sounding mysterious.",
)

CANCEL_LINES = {
    "flee": (
        "You flee, leaving your unfinished chant behind for someone else to finish. Nobody will.",
        "You run for it. Your chant stays behind and bravely accomplishes nothing.",
        "You flee mid-chant. Discretion wins again, as it usually should.",
        "You abandon the chant and flee. Your legs have better ideas than your vocabulary.",
    ),
    "move": (
        "You walk off and drop your chant. Magic dislikes being carried around half finished.",
        "You move, and the chant unravels. Walking and chanting remain separate disciplines.",
        "Your chant is lost on the way. It will not be filing a complaint.",
        "You leave, taking your voice with you but not the spell. The chant is cancelled.",
    ),
    "down": (
        "You are knocked out, and your chant ends on a remarkably undignified note.",
        "You go down. The chant files for early retirement.",
        "Your chant collapses along with you. Neither of you is having a good round.",
        "You are knocked out mid-chant. The floor receives your final syllable.",
    ),
    "dead": (
        "Your target dies before the spell is ready. Very inconsiderate timing.",
        "Your target is already dead. You close your mouth and keep the spell to yourself.",
        "The target dies, leaving your chant without an audience. It sulks away.",
        "Your target dies mid-chant. At least somebody here finished on time.",
    ),
    "gone": (
        "Your target has wandered off. You stop chanting before you embarrass yourself further.",
        "Your target is gone, and your chant has the good sense to end there.",
        "You lose sight of your target and swallow the rest of the chant.",
        "Your target leaves. The chant takes the hint and disappears.",
    ),
}

ACTIVE = {}
RESOLVING = {}
IN_ROUND = set()


def is_instant(spec):
    return bool(spec and spec.get("instant", False))


def pending(char):
    if char is None:
        return None
    st = ACTIVE.get(getattr(char, "id", None))
    if st is not None and st["char"] == char:
        return st
    return None


def blocked(char):
    if pending(char) is not None:
        char.msg("You are already chanting.")
        return True
    return False


def quick_mastery(char):
    from world import guilds, prestige

    if not prestige.knows(char, "quick chant"):
        return 0
    return max(0, min(guilds.QUICK_CHANT_MAX, int(prestige.mastery(char, "quick chant") or 0)))


def quick_chance(char):
    """Probability of a quick cast: equals mastery, up to 100%."""
    return min(quick_mastery(char), 100) / 100.0


_ELVEN_INSTANT_RACES = frozenset({"elf", "drow", "halfelf", "half-elf"})


def instant_chance(char):
    """Mastery above 100% gives that many percent chance to cast instantly.
    Elves, Drow, and Halfelves also carry a 5% innate instant-cast chance."""
    base = max(0, quick_mastery(char) - 100) / 100.0
    race = str(getattr(getattr(char, "db", None), "race", "") or "").strip().lower()
    if race in _ELVEN_INSTANT_RACES:
        base = min(1.0, base + 0.05)
    return base


def _dead(obj):
    try:
        return obj is None or obj.pk is None or int(obj.db.hp or 0) <= 0
    except Exception:
        return True


def _down(char):
    if char.pk is None:
        return True
    hp = char.db.hp
    if hp is not None and int(hp) <= 0:
        return True
    return any(getattr(char.db, flag, False) or getattr(char.ndb, flag, False)
               for flag in ("knocked_out", "unconscious"))


def _problem(st):
    char = st["char"]
    if _down(char):
        return "down"
    if char.location != st["room"]:
        return "move"
    target = st.get("target")
    if target is not None:
        if _dead(target):
            return "dead"
        if target.location != st["room"]:
            return "gone"
    group = st.get("group") or []
    if group:
        if not any(not _dead(t) and t.location == st["room"] for t in group):
            return "dead" if any(_dead(t) for t in group) else "gone"
    return None


def _stop_timer(st):
    timer = st.get("timer")
    st["timer"] = None
    st["token"] = None
    if timer:
        try:
            if timer.active():
                timer.cancel()
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def _clear(st):
    char = st["char"]
    _stop_timer(st)
    if ACTIVE.get(st["id"]) is st:
        ACTIVE.pop(st["id"], None)
    st["done"] = True
    try:
        if char.pk is not None:
            char.ndb.spell_chant = None
    except Exception:
        pass


def cancel(char, reason="move"):
    st = pending(char)
    if st is None:
        return False
    _clear(st)
    if char.pk is not None:
        char.msg(random.choice(CANCEL_LINES.get(reason, CANCEL_LINES["move"])))
        room = st["room"]
        if room is not None and getattr(room, "pk", None) is not None:
            room.msg_contents("%s stops chanting." % char.key, exclude=[char])
    return True


def _has_combat_loop(char):
    from world import combat

    loop = combat._loops.get(char.id)
    return loop is not None and bool(loop.running)


def _schedule(st):
    from world import combat
    from evennia.utils import delay

    if st.get("done"):
        return
    char = st["char"]
    if char.id in IN_ROUND:
        return
    if _has_combat_loop(char):
        _stop_timer(st)
        st["mode"] = "combat"
        return
    if st.get("mode") == "timer" and st.get("timer"):
        return
    _stop_timer(st)
    token = object()
    st["mode"] = "timer"
    st["token"] = token
    st["timer"] = delay(combat.ROUND_SECONDS, _timer_tick, st, token)


def _timer_tick(st, token):
    if st.get("done") or st.get("token") is not token:
        return
    st["timer"] = None
    st["token"] = None
    try:
        _advance(st)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        if not st.get("done"):
            _clear(st)


def sync_clock(char):
    """Follow combat when it starts or stops, keeping the rounds already chanted."""
    st = pending(char)
    if st is not None:
        _schedule(st)


def start(char, key, spec, callback, target=None, group=None, pinned=False):
    if blocked(char):
        return False
    if _down(char):
        char.msg(random.choice(CANCEL_LINES["down"]))
        return False
    if int(getattr(char.ndb, "stunned_rounds", 0) or 0) > 0:
        char.msg("You are too stunned to chant.")
        return False
    mastery = quick_mastery(char)
    chance = min(mastery, 100) / 100.0
    instant = instant_chance(char)
    is_instant = instant > 0 and random.random() < instant
    if is_instant or mastery > 100:
        quick = True
    else:
        quick = chance > 0 and random.random() < chance
    base_rounds = 2
    try:
        base_rounds = max(1, int((spec or {}).get("cast_rounds") or 2))
    except Exception:
        base_rounds = 2
    if base_rounds == 2:
        try:
            from world import mage_guild

            base_rounds = int(mage_guild.tempo_rounds(key) or 2)
        except Exception:
            base_rounds = 2
    if char.ndb.holm_divine_instant:
        char.ndb.holm_divine_instant = False
        is_instant = True
    if is_instant:
        rounds = 0
    elif quick:
        rounds = max(1, base_rounds - 1) if base_rounds > 1 else 1
        if base_rounds == 1:
            rounds = 0
    else:
        rounds = base_rounds
    st = {
        "id": char.id, "char": char, "key": key, "spec": spec,
        "room": char.location, "target": target, "group": list(group or []),
        "pinned": target if pinned else None, "callback": callback,
        "remaining": rounds, "quick": quick,
        "instant": is_instant,
        "timer": None, "token": None, "mode": None, "done": False,
    }
    ACTIVE[char.id] = st
    char.ndb.spell_chant = key
    if is_instant:
        try:
            spells_module_chant(char, key, st)
            _advance(st)
        finally:
            if not st.get("done"):
                _clear(st)
        return True
    try:
        from world import spells

        spells_module_chant(char, key, st)
        _schedule(st)
    except Exception:
        _clear(st)
        raise
    return True


def spells_module_chant(char, key, st):
    from world import chant_data, spells
    st["announced"] = True
    line = chant_data.line(key)
    if line:
        char.msg(line)
        spells._room_tell(char, "%s chants: %s" % (char.key, chant_data.words(key)))


def _advance(st):
    if st.get("done"):
        return
    char = st["char"]
    problem = _problem(st)
    if problem:
        cancel(char, problem)
        return
    st["remaining"] -= 1
    if st["remaining"] > 0:
        _schedule(st)
        return
    _clear(st)
    RESOLVING[char.id] = st
    try:
        result = st["callback"]()
    finally:
        RESOLVING.pop(char.id, None)
    if result is not False:
        from world import prestige

        if prestige.knows(char, "quick chant"):
            prestige.practice(char, "quick chant")


def before_combat_round(char):
    st = pending(char)
    if st is not None:
        IN_ROUND.add(char.id)
    return st


def after_combat_round(char, st):
    IN_ROUND.discard(char.id)
    if st is None or st.get("done") or pending(char) is not st:
        # A chant may have started during this round; make sure it has a clock.
        sync_clock(char)
        return
    try:
        _stop_timer(st)
        st["mode"] = None
        _advance(st)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        if not st.get("done"):
            _clear(st)


def on_move(obj, source_location):
    if not ACTIVE or obj.location == source_location:
        return
    cancel(obj, "move")
    for st in list(ACTIVE.values()):
        if st.get("target") == obj or obj in st.get("group", []):
            problem = _problem(st)
            if problem:
                cancel(st["char"], problem)


def on_monster_death(target):
    if not ACTIVE:
        return
    for st in list(ACTIVE.values()):
        if st.get("target") == target:
            cancel(st["char"], "dead")
        elif target in st.get("group", []):
            others = [t for t in st["group"] if t != target]
            st["group"] = others
            if not any(not _dead(t) and t.location == st["room"] for t in others):
                cancel(st["char"], "dead")


def resolving(char):
    st = RESOLVING.get(getattr(char, "id", None))
    if st is not None and st["char"] == char:
        return st
    return None

