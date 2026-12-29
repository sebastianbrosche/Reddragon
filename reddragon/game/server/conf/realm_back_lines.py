"""Realm comeback lines shown after a reload (Sebastian 29 Dec 2026)."""
import random

REALM_BACK_LINES = (
    "We're back in action.",
    "We are back. Sorry for the inconvenience.",
    "We are back. Sorry, not sorry for the inconvenience.",
    "We're back. Nothing to see here.",
    "We're back. You may resume swinging.",
    "We're back. The monsters were told to wait.",
    "Back in action. Try to look busy.",
    "We're back. Everything is where you left it.",
    "Back online. The gods apologize, sort of.",
    "We're back. Please continue your poor decisions.",
    "And we're back. Nobody died. Probably.",
    "We're back. The monsters noticed you froze.",
    "Back in action. That was a planned miracle.",
    "We're back. Gnosis says that was on purpose.",
    "We're back. Consider it a free nap.",
    "Back in action. Mind your step.",
    "We're back. The realm kept your place warm.",
    "We're back. Small hiccup, big world.",
    "Back in action. Apologies are in the mail.",
    "We're back. Sorry, not sorry. Carry on.",
    "We're back. The world remembers everything.",
    "Back in action. Please hold your applause.",
    "Oof. All good now. That's better.",
    "Oof, that hurt. We good now.",
    "Cramp gone. Realm walking it off.",
    "Ahh, that's better. Back in action.",
    "Oof. Stretched it out. All good.",
    "We good, fam. Realm back on its feet.",
    "Phew. That hurt. Carry on.",
    "Oof. Realm limps back. All good.",
    "Cramp's out. Swing away.",
    "That hurt. Realm is fine. Probably.",
    "Oof, okay. Realm back, no cap.",
    "All good now. Realm drank its water.",
    "Ankle taped. Realm is back.",
    "Oof. Walked off the sprain. All good.",
    "Hamstring's fine. Back in action.",
    "Lego removed from foot. We good.",
    "Oof. Who leaves Lego there? Back now.",
    "Okay, we good.",
    "Okay, we're back.",
    "We're back. Continue idling.",
    "We're back in action. Continue idling.",
    "Back. Did you miss us? Do not answer that.",
    "We're back. Your sword arm may resume.",
)



# Freeze and comeback lines come in pairs (Sebastian 29 Dec 20:38):
# the comeback answers the freeze line. Both are yellow.
REALM_PAIRS = (
    ('The world freezes for a moment. Hold on...', 'And we are back. Thanks for holding on.'),
    ('The world freezes. Cue elevator music.', 'Elevator music over. We are back.'),
    ('Hold on. The elevator music is loading.', 'Elevator arrived. We are back.'),
    ('The world freezes for a moment. Do not panic.', 'We are back. You did not panic. Good.'),
    ('Time stops. Hold that swing.', 'Time restarts. Finish that swing.'),
    ('The world holds its breath. Back shortly.', 'The world exhales. We are back.'),
    ('Everything freezes. Even the monsters are confused.', 'We are back. The monsters are still confused.'),
    ('A brief pause while the gods fix something.', 'The gods fixed something. Probably.'),
    ('The realm blinks. Hold on...', 'The realm opens its eyes. We are back.'),
    ('The world freezes. Stay where you are.', 'We are back. You may move again.'),
    ('Hold on. The gods are rearranging the furniture.', 'Furniture moved. The couch is by the window now.'),
    ('The sky stops moving. Back in a moment.', 'The sky moves again. We are back.'),
    ('The world freezes. Your enemy waits politely.', 'We are back. Your enemy thanks you for waiting.'),
    ('A pause in the weave. Hold tight.', 'The weave holds. We are back.'),
    ('The world stalls. Do not wander off.', 'Engine running. We are back.'),
    ('Everything stops. Even Gnosis shuts up.', 'We are back. Gnosis is talking again. Sorry.'),
    ('The world freezes for a moment. Breathe.', 'Breathe out. We are back.'),
    ('Hold on. Someone tripped over the realm.', 'Realm back on its feet. Nobody saw that.'),
    ('The world freezes. This is fine.', 'We are back. It was fine.'),
    ('A short freeze. The gods swear it is routine.', 'We are back. Totally routine. Definitely.'),
    ('Time hiccups. Hold on...', 'Hiccups gone. We are back.'),
    ('The world freezes. Back before your ale warms.', 'We are back. Your ale is still cold.'),
    ('HODL on. Some shit just happened.', 'Shit handled. We good.'),
    ('HODL on. The realm has a calf cramp.', 'Cramp gone. Realm walking it off.'),
    ('Time freezes. HODL on.', 'Time unfrozen. We good.'),
    ('Calf cramp!! HODL on.', 'Oof. Stretched it out. We good.'),
    ('Ouch! Calf cramp. Nobody move.', 'Cramp gone. You may move.'),
    ('HODL on, fam. Realm pulled sumtn.', 'Realm iced it. We good, fam.'),
    ('Yo, HODL on. Realm tweakin rn.', 'Realm done tweakin. We back.'),
    ('Ouch! Realm stubbed its toe. HODL.', 'Toe still attached. We good.'),
    ('Realm got a cramp. Stretch it out.', 'Stretched. Cramp gone. We good.'),
    ('HODL on. Sumtn went crunch.', 'Crunch fixed. Mostly. We good.'),
    ('Realm frozen. HODL on.', 'Realm thawed. We good.'),
    ('Ouch!! Calf cramp. Gimme a sec.', 'Sec over. Calf feels great.'),
    ('Time freezes. The realm sprained an ankle.', 'Ankle taped. Realm limping back in.'),
    ('Ouch! Realm stepped on a Lego. HODL on.', 'Lego removed from foot. We good.'),
    ('AAAH. Lego. Barefoot. HODL on.', 'Lego thrown out the window. We good.'),
    ('Realm stepped on a Lego. Give it a sec.', 'Lego found and punished. We good.'),
    ('Time freezes. Realm pulled a hamstring.', 'Hamstring stretched. Back in action.'),
    ('Realm twisted its knee. Ice incoming.', 'Knee iced. We are back.'),
    ('Time stops. Realm stepped on a Lego.', 'Time restarts. The Lego has been dealt with.'),
)

PAIR_FILE = "/workspace/reddragon/game/server/.realm_pair"


def pick_freeze():
    """Pick a pair, remember it for the comeback, return the freeze line."""
    i = random.randrange(len(REALM_PAIRS))
    try:
        with open(PAIR_FILE, "w") as fh:
            fh.write(str(i))
    except OSError:
        pass
    return "|Y[Realm]|n " + REALM_PAIRS[i][0]


def pick():
    """The comeback that answers the last freeze line."""
    try:
        with open(PAIR_FILE) as fh:
            i = int(fh.read().strip())
        return "|Y[Realm]|n " + REALM_PAIRS[i][1]
    except (OSError, ValueError, IndexError):
        return "|Y[Realm]|n " + random.choice(REALM_BACK_LINES)
