"""Manual loot dice for HOLM parties. Rolls never move items."""

import re
import textwrap
import time

from evennia.contrib.game_systems.cooldowns.cooldowns import CooldownHandler
from evennia.contrib.rpg import dice

from world import party_system

COOLDOWN_SECONDS = 3
REROLL_SECONDS = 30
LOG_SIZE = 10

WINNER_QUIPS = (
    "{name} wins. The dice will not be accepting appeals.",
    "{name} looks terribly surprised. Nobody believes it.",
    "{name} has been chosen by pure chance. Try to stay humble.",
    "Luck smiles on {name}. It is a very brief smile.",
    "{name} wins fairly. The goblin would be proud. Probably.",
    "The dice favor {name}. Do not let it become a personality.",
    "{name} wins, proving nothing except that dice exist.",
    "A fine roll for {name}. Applause is optional.",
    "{name} wins. Someone should find a bigger backpack.",
    "Congratulations to {name}. The universe remains impartial.",
    "{name} wins. Write this down before the bard exaggerates.",
    "{name} takes the round. The dice are already bored.",
)

LOSER_QUIPS = (
    "The rest of you gain valuable friendship. It cannot be sold.",
    "Everyone else receives a firm nod. Gold not included.",
    "The others may now pretend they did not want it.",
    "No hard feelings. Soft feelings are also discouraged.",
    "The losers get character development. Free of charge.",
    "There will be more bosses. Unfortunately for everyone.",
    "The other adventurers study the ceiling with great interest.",
    "Losing a dice roll builds character. Keep collecting it.",
    "Everyone else has won the right to carry on walking.",
    "The losing dice have offered no explanation.",
    "Next time may be better. The dice make no promises.",
    "The rest of the party remains heroic, if slightly poorer.",
)


def clean(value):
    from commands.preferences import strip_ansi_markup

    text = strip_ansi_markup(str(value or "")) or ""
    text = text.replace("|", "")
    text = re.sub(r"\s*[\u2013\u2014]\s*", ", ", text)
    return " ".join(text.split())


def lines(text):
    out = []
    for part in str(text).split("\n"):
        if not part.strip():
            continue
        out.extend(textwrap.wrap(part, width=38, break_long_words=False,
                                 break_on_hyphens=False))
    return out


def render(parts):
    out = []
    for part in parts:
        out.extend(lines(part))
    return "\n".join(out)


def bare_name(item):
    return re.sub(r"^(a|an|the)\s+", "", clean(item.key), flags=re.I)


def find_item(caller, text):
    """Return (carried item, error). Only the roller's inventory is searched."""
    from commands.targeting import resolve

    pool = []
    for obj in caller.contents:
        if obj.destination is not None:
            continue
        if getattr(obj.db, "is_monster", False):
            continue
        if obj.is_typeclass("typeclasses.characters.Character", exact=False):
            continue
        pool.append(obj)
    low = " ".join(text.lower().split())
    exact = [o for o in pool if low in (clean(o.key).lower(), bare_name(o).lower())]
    if exact:
        return exact[0], None
    from commands.targeting import match_candidates, parse_query

    obj, err, q = resolve(caller, text, pool)
    if q is not None and q.all:
        return None, "Name one item for each roll."
    if obj is not None:
        query = parse_query(text)
        matches = match_candidates(pool, query.text)
        names = {bare_name(o).lower() for o in matches}
        if query.ordinal is None and len(names) > 1:
            return None, "You carry several items like that. Use the full item name."
    return obj, None


def resolve_rolls(members, roller=None):
    """Roll for every member, rerolling only ties for the highest result."""
    roller = roller or (lambda: int(dice.roll(1, 100)))
    rounds = []
    current = list(members)
    while True:
        rolls = [(m, int(roller())) for m in current]
        rounds.append(rolls)
        high = max(value for _, value in rolls)
        current = [m for m, value in rolls if value == high]
        if len(current) == 1:
            return rounds, current[0], high


def show_log(caller):
    party = party_system.party_of(caller)
    if not party:
        caller.msg("You are not in a party.")
        return
    log = list(party.get("dice_log") or [])
    if not log:
        caller.msg("No party dice rolls yet.")
        return
    out = ["Last party dice rolls:"]
    for entry in log[-LOG_SIZE:]:
        item = clean(entry.get("item") or "")
        result = "%s wins" % clean(entry.get("winner"))
        if item:
            result += " the %s" % item
        else:
            result += " the roll"
        out.append("%d. %s (%d)" % (int(entry.get("round", 0)), result, int(entry.get("roll", 0))))
    caller.msg(render(out))


def roll_party_dice(caller, text=""):
    import random

    text = (text or "").strip()
    if text.lower() == "log":
        show_log(caller)
        return False
    party = party_system.party_of(caller)
    if not party:
        caller.msg("You are not in a party.")
        return False
    # The whole party rolls, including members elsewhere or in Hell.
    # The looter cannot leave teammates out by changing rooms.
    members = sorted(party_system.members_of(party),
                     key=lambda m: party_system.position_of(party, m) or 99)
    if len(members) < 2:
        caller.msg("You need someone else in your party to roll.")
        return False

    item = None
    if text:
        item, err = find_item(caller, text)
        if err:
            caller.msg(render([err]))
            return False

    personal = CooldownHandler(caller, db_attribute="party_dice_cooldowns")
    registry = party_system._registry()
    shared = CooldownHandler(registry, db_attribute="party_dice_cooldowns")
    item_key = "item_%d" % item.id if item is not None else None
    checks = [personal.time_left("roll", use_int=True)]
    if item_key:
        checks.extend([
            personal.time_left(item_key, use_int=True),
            shared.time_left("%s_%s" % (party["id"], item_key), use_int=True),
        ])
    wait = max(checks)
    if wait > 0:
        caller.msg(render(["The dice need %d more seconds. Party dice log shows earlier results." % wait]))
        return False

    rounds, winner, high = resolve_rolls(members)
    item_name = bare_name(item) if item is not None else ""
    party = party_system.party_of(caller) or party
    previous = None
    history = dict(party.get("dice_items") or {})
    if item is not None:
        previous = history.get(str(item.id))

    body = []
    if previous:
        body.append("New roll for the %s." % item_name)
        body.append("Earlier winner: %s." % clean(previous))
    if item is not None:
        body.append("%s rolls for the %s." % (clean(caller.key), item_name))
    else:
        body.append("%s rolls the party dice." % clean(caller.key))
    for index, rolls in enumerate(rounds):
        if index:
            body.append("Tie at the top. Tied players roll again.")
        for member, value in rolls:
            body.append("%s: %d" % (clean(member.key), value))
    winner_name = clean(winner.key)
    if item is not None:
        result = "%s wins the %s." % (winner_name, item_name)
    else:
        result = "%s wins the roll." % winner_name
    body.append(result)
    body.append(random.choice(WINNER_QUIPS).format(name=winner_name))
    body.append(random.choice(LOSER_QUIPS))
    if item is not None and winner != caller:
        body.append("%s, hand it over with:" % clean(caller.key))

    output = render(body)
    if item is not None and winner != caller:
        # Keep the command intact so it can be retyped.
        output += "\ngive %s to %s" % (item_name, winner_name)

    count = int(party.get("dice_count", 0) or 0) + 1
    log = list(party.get("dice_log") or [])
    log.append({
        "round": count,
        "roller": clean(caller.key),
        "winner": winner_name,
        "roll": high,
        "item": item_name,
        "time": time.time(),
    })
    party["dice_count"] = count
    party["dice_log"] = log[-LOG_SIZE:]
    if item is not None:
        history[str(item.id)] = winner_name
        # Keep a bounded history of decided items.
        party["dice_items"] = dict(list(history.items())[-100:])

    personal.add("roll", COOLDOWN_SECONDS)
    if item_key:
        personal.add(item_key, REROLL_SECONDS)
        shared.add("%s_%s" % (party["id"], item_key), REROLL_SECONDS)
    party_system._store(party)

    from world.channels import CHANNEL_COLORS

    color = CHANNEL_COLORS.get("party", "|m")
    for member in members:
        try:
            member.msg("[%sparty|n]\n%s" % (color, output))
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
    if text and item is None:
        caller.msg(render(["You aren't carrying %s, so this was a general roll." % clean(text)[:60]]))
    from world import party_hints

    party_hints.safe(party_hints.learn, caller, ["party_dice"])
    return True
