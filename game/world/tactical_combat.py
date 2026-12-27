"""
Telegraphed Boss Combat Intents and Tunnel Party Positions for HOLM.

Pure Python (standard library only). No Evennia imports, so the module can be
unit tested on its own and wired into combat commands by a later pass.

1. Telegraphed Intents. Bosses and elites spend one round winding up a named
   attack (SWEEP, OVERHEAD_CRUSH, ACID_SPIT, CHARGE, SHOCKWAVE) and announce it
   with sensory prose. The player answers with brace, duck, shove or
   take_cover, and resolve_telegraphed_round works out the damage multiplier,
   status outcome and combat text.

2. Tunnel Positions. In a narrow passage or dungeon corridor (width at or
   below 1.5 m) a party marches in single file: front, middle, rear. The front
   takes melee hits and strikes first, the middle fights with polearms and
   medium spells, and the rear casts and heals safely unless something
   ambushes the party from behind.

All lengths are metric. No em dashes or en dashes appear anywhere in this file.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Telegraphed intents
# ---------------------------------------------------------------------------

INTENTS: Tuple[str, ...] = ("SWEEP", "OVERHEAD_CRUSH", "ACID_SPIT", "CHARGE", "SHOCKWAVE")

INTENT_ALIASES: Dict[str, str] = {
    "sweep": "SWEEP",
    "tail sweep": "SWEEP",
    "overhead crush": "OVERHEAD_CRUSH",
    "overhead": "OVERHEAD_CRUSH",
    "crush": "OVERHEAD_CRUSH",
    "acid spit": "ACID_SPIT",
    "spit": "ACID_SPIT",
    "acid": "ACID_SPIT",
    "charge": "CHARGE",
    "shockwave": "SHOCKWAVE",
    "shock wave": "SHOCKWAVE",
}

# What kind of threat each intent is, used by the counter rules.
INTENT_TRAITS: Dict[str, Dict[str, object]] = {
    "SWEEP": {"high": True, "impact": True, "ranged": False, "channelled": False, "base_damage": 30},
    "OVERHEAD_CRUSH": {"high": True, "impact": True, "ranged": False, "channelled": False, "base_damage": 40},
    "ACID_SPIT": {"high": True, "impact": False, "ranged": True, "channelled": True, "base_damage": 26},
    "CHARGE": {"high": False, "impact": True, "ranged": False, "channelled": False, "base_damage": 34},
    "SHOCKWAVE": {"high": False, "impact": True, "ranged": False, "channelled": True, "base_damage": 32},
}

TELEGRAPH_PROSE: Dict[str, str] = {
    "SWEEP": ("{boss} drops low and drags its weapon back in a long, scraping arc, "
              "shoulders coiling. It means to scythe everything standing at waist height and above."),
    "OVERHEAD_CRUSH": ("{boss} lifts its weapon high overhead with both hands, and grit sifts "
                       "down from the haft. The blow will fall straight down like a falling gate."),
    "ACID_SPIT": ("{boss} swells its throat, and a sour green glow gathers behind its teeth. "
                  "It is about to spit a hissing gob of acid across the room."),
    "CHARGE": ("{boss} paws the ground, lowers its head and bunches its hind legs. "
               "It is about to thunder straight at you."),
    "SHOCKWAVE": ("{boss} raises a heavy limb and holds it there, trembling, while the floor "
                  "begins to hum. It is about to slam down and send a shockwave rolling outward."),
}

COUNTER_ACTIONS: Tuple[str, ...] = ("brace", "duck", "shove", "take_cover", "none")

ACTION_ALIASES: Dict[str, str] = {
    "": "none",
    "none": "none",
    "attack": "none",
    "brace": "brace",
    "duck": "duck",
    "dodge": "duck",
    "shove": "shove",
    "push": "shove",
    "interrupt": "shove",
    "take cover": "take_cover",
    "take_cover": "take_cover",
    "cover": "take_cover",
    "hide": "take_cover",
}

# Brace cuts impact damage by 55 percent.
BRACE_DAMAGE_REDUCTION = 0.55
# Ducking under a high sweep or spit evades it completely.
DUCK_EVADE_MULTIPLIER = 0.0
# Ducking puts you low, right where a ground shockwave hits hardest.
DUCK_SHOCKWAVE_MULTIPLIER = 1.5
# A ducked overhead crush still clips you, but far less than a standing hit.
DUCK_OVERHEAD_MULTIPLIER = 0.5
# Ducking a charge leaves you crouched in its path.
DUCK_CHARGE_MULTIPLIER = 1.25
# A successful shove breaks the wind-up.
SHOVE_INTERRUPT_MULTIPLIER = 0.0
# Shoving an ally clear of a sweep or crush saves them from most of it.
SHOVE_ALLY_MULTIPLIER = 0.25
# Cover negates ranged spit when the room has pillars or alcoves.
COVER_NEGATE_MULTIPLIER = 0.0
# Without cover, diving for shelter wastes the round.
NO_COVER_MULTIPLIER = 1.0


def _norm(text: Optional[str]) -> str:
    if text is None:
        return ""
    return " ".join(str(text).replace("_", " ").replace("-", " ").strip().lower().split())


def normalize_intent(intent: str) -> str:
    key = _norm(intent)
    if key in INTENT_ALIASES:
        return INTENT_ALIASES[key]
    raise ValueError("unknown combat intent %r, expected one of %s" % (intent, ", ".join(INTENTS)))


def normalize_action(action: Optional[str]) -> str:
    key = _norm(action)
    if key in ACTION_ALIASES:
        return ACTION_ALIASES[key]
    raise ValueError("unknown counter action %r, expected one of brace, duck, shove, take_cover" % (action,))


def telegraph(intent: str, boss: str = "The boss") -> str:
    """Sensory wind-up prose a boss shows one round before the attack lands."""
    return TELEGRAPH_PROSE[normalize_intent(intent)].format(boss=boss)


def room_has_cover(room_geometry) -> bool:
    """True when the room offers pillars, alcoves, columns or similar cover.

    Accepts None, a dict, an object with attributes, a string, or a sequence
    of feature names.
    """
    if room_geometry is None:
        return False
    feats: List[str] = []
    if isinstance(room_geometry, str):
        feats = [room_geometry]
    elif isinstance(room_geometry, dict):
        if room_geometry.get("cover") is True:
            return True
        for key in ("features", "cover", "geometry"):
            val = room_geometry.get(key)
            if isinstance(val, str):
                feats.append(val)
            elif isinstance(val, (list, tuple, set)):
                feats.extend(str(v) for v in val)
    elif isinstance(room_geometry, (list, tuple, set)):
        feats = [str(v) for v in room_geometry]
    else:
        if getattr(room_geometry, "cover", False) is True:
            return True
        val = getattr(room_geometry, "features", None)
        if isinstance(val, str):
            feats = [val]
        elif isinstance(val, (list, tuple, set)):
            feats = [str(v) for v in val]
    words = ("pillar", "pillars", "alcove", "alcoves", "column", "columns", "statue", "boulder", "barricade")
    for f in feats:
        tokens = _norm(f).split()
        if any(w in tokens for w in words):
            return True
    return False


@dataclass
class IntentOutcome:
    """Result of one telegraphed round."""

    intent: str
    action: str
    damage_multiplier: float
    damage: int
    outcome: str
    interrupted: bool = False
    evaded: bool = False
    knockback: bool = False
    ally_saved: bool = False
    statuses: List[str] = field(default_factory=list)
    telegraph: str = ""
    text: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "intent": self.intent,
            "action": self.action,
            "damage_multiplier": self.damage_multiplier,
            "damage": self.damage,
            "outcome": self.outcome,
            "interrupted": self.interrupted,
            "evaded": self.evaded,
            "knockback": self.knockback,
            "ally_saved": self.ally_saved,
            "statuses": list(self.statuses),
            "telegraph": self.telegraph,
            "text": self.text,
        }


def resolve_telegraphed_round(
    intent: str,
    player_action: Optional[str],
    room_geometry=None,
    base_damage: Optional[float] = None,
    boss: str = "The boss",
    shove_target: str = "boss",
) -> IntentOutcome:
    """Resolve a telegraphed boss attack against the player's counter.

    shove_target is "boss" (interrupt a charge or channel) or "ally" (push a
    companion out of the danger).
    """
    it = normalize_intent(intent)
    act = normalize_action(player_action)
    traits = INTENT_TRAITS[it]
    base = float(traits["base_damage"] if base_damage is None else base_damage)
    high = bool(traits["high"])
    impact = bool(traits["impact"])
    ranged = bool(traits["ranged"])
    channelled = bool(traits["channelled"])
    name = it.replace("_", " ").lower()

    mult = 1.0
    outcome = "hit"
    interrupted = False
    evaded = False
    knockback = impact
    ally_saved = False
    statuses: List[str] = []
    text = ""

    if act == "none":
        if it == "ACID_SPIT":
            statuses.append("acid_burn")
            text = "The acid splashes across you and eats into your armour with a sharp hiss."
        elif it == "CHARGE":
            statuses.append("knocked_down")
            text = "%s slams into you at full gallop and sends you sprawling across the floor." % boss
        elif it == "SHOCKWAVE":
            statuses.append("staggered")
            text = "The shockwave rolls through your legs and rattles your teeth."
        elif it == "SWEEP":
            text = "The sweeping blow catches you across the body and hurls you sideways."
        else:
            text = "The overhead blow crashes down on you with bone-jarring force."

    elif act == "brace":
        if impact:
            mult = round(1.0 - BRACE_DAMAGE_REDUCTION, 4)
            knockback = False
            outcome = "braced"
            statuses.append("braced")
            text = ("You plant your feet and set your guard. The %s crashes against you, "
                    "but you absorb it and hold your ground.") % name
        else:
            outcome = "hit"
            statuses.append("acid_burn")
            text = "You brace behind your guard, but the acid splashes over it and burns all the same."

    elif act == "duck":
        if it in ("SWEEP", "ACID_SPIT"):
            mult = DUCK_EVADE_MULTIPLIER
            evaded = True
            knockback = False
            outcome = "evaded"
            if it == "SWEEP":
                text = "You duck low and the sweep whistles harmlessly over your head."
            else:
                text = "You drop into a crouch and the gob of acid sails over you, splattering the wall behind."
        elif it == "SHOCKWAVE":
            mult = DUCK_SHOCKWAVE_MULTIPLIER
            outcome = "vulnerable"
            statuses.append("knocked_down")
            text = ("You duck, but the shockwave races along the floor right into you "
                    "and throws you flat on your back.")
        elif it == "OVERHEAD_CRUSH":
            mult = DUCK_OVERHEAD_MULTIPLIER
            outcome = "glancing"
            text = "You duck as the blow falls, and it glances off your shoulder instead of your skull."
        else:
            mult = DUCK_CHARGE_MULTIPLIER
            outcome = "vulnerable"
            statuses.append("knocked_down")
            text = "You duck straight into the charge and are bowled head over heels."

    elif act == "shove":
        if _norm(shove_target) == "ally":
            mult = SHOVE_ALLY_MULTIPLIER
            knockback = False
            ally_saved = True
            outcome = "ally_saved"
            text = ("You slam your shoulder into your companion and shove them clear. "
                    "The %s tears through the spot where they stood.") % name
        elif it == "CHARGE" or channelled:
            mult = SHOVE_INTERRUPT_MULTIPLIER
            interrupted = True
            knockback = False
            outcome = "interrupted"
            statuses.append("boss_staggered")
            if it == "CHARGE":
                text = ("You step in and shove %s off balance just as it launches. "
                        "The charge veers aside and crashes into nothing.") % boss
            elif it == "ACID_SPIT":
                text = ("You shove %s hard in the throat. The acid sprays harmlessly "
                        "across the floor as it chokes on its own spit.") % boss
            else:
                text = ("You shove %s before the raised limb can fall. "
                        "It stumbles, and the shockwave fizzles into a dull thud.") % boss
        else:
            mult = 1.0
            outcome = "hit"
            text = ("You shove at %s, but the %s is already swinging and your push comes too late.") % (boss, name)

    elif act == "take_cover":
        has_cover = room_has_cover(room_geometry)
        if ranged:
            if has_cover:
                mult = COVER_NEGATE_MULTIPLIER
                evaded = True
                knockback = False
                outcome = "covered"
                text = ("You dive behind a stone pillar. The acid splashes across it, "
                        "smoking and bubbling, and not a drop reaches you.")
            else:
                outcome = "no_cover"
                statuses.append("acid_burn")
                text = "You look for cover, but there is nothing to hide behind, and the acid finds you."
        elif has_cover and it == "SHOCKWAVE":
            mult = 0.5
            knockback = False
            outcome = "partial_cover"
            text = "You press into an alcove, and the stone breaks half the force of the shockwave."
        else:
            outcome = "hit"
            text = "Cover cannot save you from the %s, which reaches you wherever you stand." % name

    damage = int(round(base * mult))
    if damage <= 0:
        knockback = False if (evaded or interrupted) else knockback
    return IntentOutcome(
        intent=it,
        action=act,
        damage_multiplier=float(mult),
        damage=damage,
        outcome=outcome,
        interrupted=interrupted,
        evaded=evaded,
        knockback=bool(knockback and damage > 0),
        ally_saved=ally_saved,
        statuses=statuses,
        telegraph=telegraph(it, boss),
        text=text,
    )


# ---------------------------------------------------------------------------
# Tunnel and party positions
# ---------------------------------------------------------------------------

POSITIONS: Tuple[str, ...] = ("front", "middle", "rear")
TUNNEL_FORMATION_MAX_WIDTH_M = 1.5

POSITION_ROLES: Dict[str, str] = {
    "front": "takes melee hits and strikes first",
    "middle": "fights with polearms and medium spells over the front rank",
    "rear": "casts and heals safely unless the party is ambushed from behind",
}


def is_tunnel_width(room_width_m: Optional[float]) -> bool:
    """True when the passage is narrow enough to force single file."""
    if room_width_m is None:
        return False
    return float(room_width_m) <= TUNNEL_FORMATION_MAX_WIDTH_M


def new_party(members: Sequence[str], torch_bearer: Optional[str] = None) -> Dict[str, object]:
    """Build a party in marching order. members are listed front to rear."""
    members = list(members)
    if len(set(members)) != len(members):
        raise ValueError("party members must be unique")
    if torch_bearer is not None and torch_bearer not in members:
        raise ValueError("torch bearer %r is not in the party" % (torch_bearer,))
    return {"order": members, "torch": torch_bearer, "light": "lit" if torch_bearer else "none"}


def marching_order(party: Dict[str, object]) -> List[str]:
    return list(party.get("order") or [])


def position_of(party: Dict[str, object], member: str) -> str:
    """front for the leader, rear for the last, middle for everyone between."""
    order = marching_order(party)
    if member not in order:
        raise ValueError("%r is not in the party" % (member,))
    idx = order.index(member)
    if idx == 0:
        return "front"
    if idx == len(order) - 1 and len(order) > 1:
        return "rear"
    return "middle"


def positions(party: Dict[str, object]) -> Dict[str, str]:
    return {m: position_of(party, m) for m in marching_order(party)}


def set_position(party: Dict[str, object], member: str, position: str) -> Dict[str, object]:
    """Move a member to front, middle or rear. Others close ranks around them."""
    pos = _norm(position)
    if pos not in POSITIONS:
        raise ValueError("unknown position %r, expected front, middle or rear" % (position,))
    order = marching_order(party)
    if member not in order:
        raise ValueError("%r is not in the party" % (member,))
    order.remove(member)
    if pos == "front":
        order.insert(0, member)
    elif pos == "rear":
        order.append(member)
    else:
        order.insert(max(1, len(order) // 2) if order else 0, member)
        if len(order) == 1:
            pass
    party["order"] = order
    return party


def swap_positions(party: Dict[str, object], a: str, b: str) -> Dict[str, object]:
    """Two party members trade places in the marching order."""
    order = marching_order(party)
    for m in (a, b):
        if m not in order:
            raise ValueError("%r is not in the party" % (m,))
    if a == b:
        return party
    ia, ib = order.index(a), order.index(b)
    order[ia], order[ib] = order[ib], order[ia]
    party["order"] = order
    return party


def pass_torch(party: Dict[str, object], receiver: str, giver: Optional[str] = None) -> Dict[str, object]:
    """Hand the light source to another member without dropping the party into darkness.

    The torch changes hands directly, so the light never goes out. Fails if the
    giver does not hold the torch or the receiver is not in the party.
    """
    order = marching_order(party)
    holder = party.get("torch")
    if holder is None:
        return {"passed": False, "torch": None, "light": party.get("light", "none"),
                "text": "Nobody in the party is carrying a lit torch."}
    if giver is not None and giver != holder:
        return {"passed": False, "torch": holder, "light": "lit",
                "text": "%s is not holding the torch. %s has it." % (giver, holder)}
    if receiver not in order:
        return {"passed": False, "torch": holder, "light": "lit",
                "text": "%s is not in the party, so the torch stays with %s." % (receiver, holder)}
    if receiver == holder:
        return {"passed": False, "torch": holder, "light": "lit",
                "text": "%s already holds the torch." % holder}
    party["torch"] = receiver
    party["light"] = "lit"
    hi, ri = order.index(holder), order.index(receiver)
    direction = "forward" if ri < hi else "back"
    return {"passed": True, "torch": receiver, "from": holder, "direction": direction, "light": "lit",
            "text": ("%s passes the torch %s to %s, hand to hand. The flame gutters for a heartbeat "
                     "and burns on, and the passage stays lit.") % (holder, direction, receiver)}


def validate_tunnel_formation(party: Dict[str, object], room_width_m: Optional[float]) -> Dict[str, object]:
    """Check a party formation against the passage width.

    In a narrow passage (width at or below 1.5 m) the party must march in
    single file with a clear front and, for three or more, a rear. In wider
    rooms formation is free.
    """
    order = marching_order(party)
    problems: List[str] = []
    enforced = is_tunnel_width(room_width_m)
    if len(set(order)) != len(order):
        problems.append("a member appears twice in the marching order")
    torch = party.get("torch")
    if torch is not None and torch not in order:
        problems.append("the torch bearer is not in the party")
    pos = {}
    if not problems:
        pos = positions(party)
    if enforced and order:
        if "front" not in pos.values():
            problems.append("nobody leads at the front")
        if len(order) >= 3 and "rear" not in pos.values():
            problems.append("nobody guards the rear")
    return {
        "valid": not problems,
        "formation_enforced": enforced,
        "order": order,
        "positions": pos,
        "roles": {m: POSITION_ROLES[p] for m, p in pos.items()} if enforced else {},
        "problems": problems,
        "text": (
            "The passage is narrow, and the party falls into single file: %s."
            % ", ".join("%s at the %s" % (m, pos[m]) for m in order)
            if enforced and not problems and order
            else ("There is room to spread out here, so marching order is free."
                  if not enforced and not problems
                  else "The formation is broken: %s." % "; ".join(problems))
        ),
    }


def tunnel_target(
    party: Dict[str, object],
    room_width_m: Optional[float],
    attack_from: str = "front",
) -> Optional[str]:
    """Who takes a melee hit in a narrow passage.

    Attacks from the front hit the front member. An ambush from behind hits
    the rear member, who is otherwise safe to cast and heal.
    """
    order = marching_order(party)
    if not order:
        return None
    if not is_tunnel_width(room_width_m):
        return None
    if _norm(attack_from) in ("behind", "rear", "back"):
        return order[-1]
    return order[0]


def strike_order(party: Dict[str, object], room_width_m: Optional[float]) -> List[str]:
    """Order in which party members act. In single file the front strikes first."""
    order = marching_order(party)
    return list(order)
