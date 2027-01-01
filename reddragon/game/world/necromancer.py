"""
HOLM Necromancer branch of Heathen (stored guild key Ossuary).

Sebastian, 31 Dec 2026: every corpse is a choice (raise, repair, upgrade or
explode), corpses decay so the choice matters, distinct minion types that wear
gear and recover after death with a clear limit, a tradeoff between active
minions and the necromancer's own spell power, and lichdom as the far capstone.

Skill unlock order follows the Islands of Myth listed order in
/workspace/holm_research/iom_guilds/skill_order.md, including levels that grant
two or three abilities at once.

Storage uses plain Evennia Attributes, so existing characters keep working:
  char.db.necro_minions        list of minion records (dicts)
  char.db.necro_lich           True once the lich transformation finished
  char.db.necro_lich_ritual_at time the lich ritual began (weakness phase)
  corpse.db.necro_preserved_until  Death rites: corpse kept until this time
  minion.db.necro_owner_id     owner character id
  minion.db.necro_minion_id    record id

Native Evennia: CooldownHandler (contrib.game_systems.cooldowns) for recovery
and ritual timers, Monster typeclass for minion bodies, party targeting rules
from world/party.py.

No em dashes or en dashes.
"""

import random
import time

from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

NECRO_GUILD = "Ossuary"
HEATHEN_GUILD = "Heathen"
NECRO_BRANCH_HEATHEN_GL = 5  # Ossuary branch opens at Heathen guild level 5

PRESERVE_SECONDS = 30 * 60
RECOVERY_COOLDOWN = 5 * 60
RECOVERY_LIMIT = 3  # recoveries per minion per reboot
RECOVERY_BASE_GOLD = 5
MAX_UPGRADES = 5
CONCENTRATION_PER_MINION = 0.04
CONCENTRATION_FLOOR = 0.75
LICH_CHAR_LEVEL = 100
LICH_WEAKNESS_SECONDS = 120
LICH_SPELL_BONUS = 1.15
LICH_WEAKNESS_MULT = 0.5

FRONT_PRIORITY = ("iron golem", "bone golem", "flesh golem", "blood golem", "abomination", "skeleton warrior", "ghoul", "mummy",
                  "zombie", "vampire", "skeleton", "bone archer", "wraith")

# kind -> spec. gear: which gear a minion type may wear (IoM Daran notes).
MINION_TYPES = {
    "skeleton": {
        "label": "skeleton", "article": "a", "role": "plain servant",
        "hp": 18, "dmg": (2, 5), "gear": ("weapon",), "tank": False,
        "unlock": "animate dead",
    },
    "skeleton warrior": {
        "label": "skeleton warrior", "article": "a", "role": "melee fighter",
        "hp": 30, "dmg": (4, 8), "gear": ("weapon",), "tank": False,
        "unlock": "animate skeletal warrior",
    },
    "bone archer": {
        "label": "bone archer", "article": "a", "role": "ranged attacker",
        "hp": 22, "dmg": (5, 9), "gear": ("weapon",), "tank": False,
        "unlock": "animate skeletal mage",
    },
    "ghoul": {
        "label": "ghoul", "article": "a", "role": "disease carrier",
        "hp": 34, "dmg": (4, 9), "gear": ("armor",), "tank": False,
        "unlock": "animate zombie",
    },
    "abomination": {
        "label": "abomination", "article": "an", "role": "fearless bodyguard",
        "hp": 70, "dmg": (5, 10), "gear": ("weapon",), "tank": True,
        "unlock": "animate abomination",
    },
    "mummy": {
        "label": "mummy", "article": "a", "role": "wrapped brawler",
        "hp": 48, "dmg": (6, 12), "gear": ("armor",), "tank": False,
        "unlock": "animate mummy",
    },
    "wraith": {
        "label": "wraith", "article": "a", "role": "cold caster",
        "hp": 36, "dmg": (8, 15), "gear": ("weapon", "armor"), "tank": False,
        "unlock": "animate wraith",
    },
    "vampire": {
        "label": "vampire", "article": "a", "role": "blood warrior",
        "hp": 60, "dmg": (9, 16), "gear": ("weapon", "armor"), "tank": False,
        "unlock": "animate vampire",
    },
}

MINION_TYPES["zombie"] = {
    "label": "zombie", "article": "a", "role": "decaying disease carrier",
    "hp": 38, "dmg": (4, 9), "gear": ("armor",), "tank": False,
    "unlock": "animate zombie",
}
for _g, _art, _gear in (
    ("bone golem", "a", ("armor",)),
    ("flesh golem", "a", ("armor",)),
    ("blood golem", "a", ("armor",)),
    ("iron golem", "an", ("weapon", "armor")),
):
    MINION_TYPES[_g] = {
        "label": _g, "article": _art, "role": "solo guardian",
        "hp": 160, "dmg": (3, 7), "gear": _gear, "tank": True,
        "unlock": "summon " + _g,
    }

TYPE_ALIASES = {
    "skeleton": "skeleton", "bones": "skeleton", "walking dead": "skeleton",
    "skeletal warrior": "skeleton warrior", "skeleton warrior": "skeleton warrior",
    "warrior": "skeleton warrior",
    "skeletal mage": "bone archer", "bone archer": "bone archer",
    "archer": "bone archer", "skeleton mage": "bone archer",
    "zombie": "zombie", "ghoul": "ghoul",
    "abomination": "abomination", "mummy": "mummy", "wraith": "wraith",
    "vampire": "vampire",
}

# (ability, IoM guild, IoM guild level, gate kind, gate value)
# gate kind "gl": Necromancer branch guild level. "cl": character level, and
# the branch must be at guild level 20 (alpha maxed), as IoM gamma needs it.
UNLOCK_ORDER = [
    ("light", "Necromancer", 1, "gl", 1),
    ("darkness", "Necromancer", 1, "gl", 1),
    ("animate dead", "Necromancer", 1, "gl", 1),
    ("magic dart", "Necromancer", 2, "gl", 2),
    ("ceremony", "Necromancer", 3, "gl", 3),
    ("mind sponge", "Necromancer", 4, "gl", 4),
    ("blister skin", "Necromancer", 4, "gl", 4),
    ("essence eye", "Necromancer", 5, "gl", 5),
    ("spectral push", "Necromancer", 6, "gl", 6),
    ("corpse explosion", "Necromancer", 6, "gl", 6),
    ("long leash", "Necromancer", 7, "gl", 7),
    ("magical economy", "Necromancer", 8, "gl", 8),
    ("honor of the gods", "Necromancer", 9, "gl", 9),
    ("magic blast", "Necromancer", 10, "gl", 10),
    ("release undead", "Necromancer", 10, "gl", 10),
    ("weapon skill blunt", "Necromancer", 11, "gl", 11),
    ("death rites", "Necromancer", 11, "gl", 11),
    ("summon bone golem", "Necromancer", 12, "gl", 12),
    ("determine effectiveness", "Necromancer", 14, "gl", 14),
    ("casting", "Necromancer", 18, "gl", 18),
    ("minion control", "Necromancer", 20, "gl", 20),
    # gamma
    ("circle of protection", "Bone Mage", 1, "cl", 30),
    ("osteology", "Bone Mage", 1, "cl", 30),
    ("animate skeletal warrior", "Bone Mage", 2, "cl", 30),
    ("animate skeletal mage", "Bone Mage", 4, "cl", 32),
    ("summon vultures", "Bone Mage", 6, "cl", 32),
    ("regeneration pile", "Bone Mage", 7, "cl", 34),
    ("disjoint bones", "Bone Mage", 8, "cl", 34),
    ("dead speak", "Necroscope", 1, "cl", 30),
    ("lethargy of shirija", "Necroscope", 5, "cl", 34),
    ("recall minion", "Necroscope", 5, "cl", 34),
    ("mind surge", "Voodooist", 1, "cl", 30),
    ("combine corpses", "Voodooist", 6, "cl", 36),
    ("animate zombie", "Voodooist", 9, "cl", 38),
    # bravo
    ("anatomy", "Dreadlord", 1, "cl", 50),
    ("animate abomination", "Dreadlord", 3, "cl", 50),
    ("summon flesh golem", "Dreadlord", 5, "cl", 52),
    ("mastery of mummification", "Embalmer", 1, "cl", 55),
    ("animate mummy", "Embalmer", 3, "cl", 55),
    ("repair undead", "Scourge", 1, "cl", 45),
    ("mould body", "Scourge", 2, "cl", 58),
    ("animate wraith", "Stygian Sorcerer", 5, "cl", 60),
    ("mind blast", "Stygian Sorcerer", 6, "cl", 60),
    # omicron
    ("summon iron golem", "Stygian Sorcerer", 8, "cl", 70),
    ("animate vampire", "Blood Brother", 1, "cl", 80),
    ("summon blood golem", "Blood Brother", 2, "cl", 82),
    ("bone fusion", "Lords of Undeath", 1, "cl", 90),
    ("lich transformation", "Lords of Undeath", 10, "cl", LICH_CHAR_LEVEL),
    ("lich status", "Lords of Undeath", 10, "cl", LICH_CHAR_LEVEL),
]

ABILITY_COMMAND = {
    "long leash": "leash / recall minions",
    "summon bone golem": "golem bone",
    "summon flesh golem": "golem flesh",
    "summon iron golem": "golem iron",
    "summon blood golem": "golem blood",
    "animate dead": "animate [corpse]",
    "corpse explosion": "explode corpse",
    "release undead": "release <minion>",
    "death rites": "preserve corpse",
    "minion control": "minions",
    "animate skeletal warrior": "animate skeleton warrior",
    "animate skeletal mage": "animate bone archer",
    "animate zombie": "animate ghoul",
    "animate abomination": "animate abomination",
    "animate mummy": "animate mummy",
    "animate wraith": "animate wraith",
    "animate vampire": "animate vampire",
    "repair undead": "repair undead <minion>",
    "mould body": "upgrade undead <minion>",
    "recall minion": "store minion / recall minion",
    "lethargy of shirija": "store minion",
    "lich transformation": "lichdom",
    "lich status": "lichdom",
}


# ------------------------------------------------------------------ prose
RAISE_LINES = (
    "{C} sits up. It seems surprised to be asked.",
    "The bones of {c} knit together and stand, waiting.",
    "{C} rises, dripping grave dirt and old grudges.",
    "You speak the old words. {C} takes them literally.",
    "{C} climbs out of {c} and looks to you for orders.",
    "Something in {c} remembers how to stand. It stands.",
    "{C} unfolds from the remains with a dry clatter.",
    "The dead of {c} answer. They always do, eventually.",
    "{C} rises and bows, badly, in your direction.",
    "You call. {C} comes, because it has nowhere else to be.",
    "{C} pulls itself together. Most of it, anyway.",
    "A cold draft passes. {C} is standing in it.",
    "{C} gets up like a servant who heard the bell.",
    "The remains of {c} shudder, then obey.",
    "{C} rises. It does not ask what year it is.",
    "You point at {c}. {C} takes the hint.",
    "{C} stands at attention, or as close as bones allow.",
    "Death loosens its grip on {c}. You take hold instead.",
    "{C} rises, patient as a stone and twice as quiet.",
    "The grave gives up {c}. {C} reports for duty.",
    "{C} rises and waits. It is very good at waiting.",
)

REPAIR_LINES = (
    "You press {c} into the cracks. {M} holds together again.",
    "{M} drinks the last warmth from {c} and stands straighter.",
    "Bits of {c} crawl into place on {m}. Tidier already.",
    "{M} accepts the donation from {c} without comment.",
    "You stitch {m} with what {c} no longer needs.",
    "{M} creaks, settles, and is whole enough.",
    "The remains of {c} become repairs. {M} approves silently.",
    "{M} takes {c} apart for spare parts. Efficient.",
    "You patch {m}. {C} would not have minded. Probably.",
    "{M} looks less broken. {C} looks like nothing at all.",
    "Old bone replaces older bone. {M} flexes, satisfied.",
    "{M} is mended with {c}. Waste not, want not.",
    "You graft {c} onto {m}. It fits, more or less.",
    "{M} sighs, if the dead sigh, and is repaired.",
    "The damage on {m} closes over borrowed flesh.",
    "{M} stands firmer. {C} has been useful one last time.",
    "You bind {m} with sinew from {c}. It holds.",
    "{M} is repaired. It does not thank you. It never does.",
    "A little of {c} goes a long way on {m}.",
    "{M} is whole again, in the way the dead are whole.",
    "You mend {m}. The grave keeps the receipt.",
)

UPGRADE_LINES = (
    "You mould {c} onto {m}. {M} looks sturdier, and worse.",
    "{M} grows a little. {C} shrinks to nothing.",
    "New bone plates settle on {m}. They suit it.",
    "{M} takes the best of {c} and keeps it.",
    "You shape {c} into something {m} can use.",
    "{M} thickens, hardens, and says nothing about it.",
    "The flesh of {c} becomes armour of a sort on {m}.",
    "{M} is upgraded. It stands a little taller.",
    "You press {c} into {m} until the seams vanish.",
    "{M} absorbs {c}. Improvement is rarely pretty.",
    "{M} gains weight and menace in equal measure.",
    "Old material, new purpose. {M} approves by standing still.",
    "{M} is rebuilt with {c}. The result is an improvement.",
    "You work {c} into {m} like clay. Cold clay.",
    "{M} flexes its new strength. Something pops. It stays on.",
    "{C} gives {m} what it had left. {M} takes it.",
    "{M} is stronger now. It does not smile. It cannot.",
    "The graft takes. {M} looks pleased, in a dead way.",
    "{M} wears {c} now, and wears it well.",
    "You finish the moulding. {M} is more than it was.",
    "{M} settles into its new shape. It will do.",
)

EXPLODE_LINES = (
    "{C} bursts. Bone shards sing through the air.",
    "{C} comes apart all at once, and loudly.",
    "You speak, and {c} obliges by exploding.",
    "{C} detonates in a spray of splinters and old dust.",
    "The remains of {c} object to existence. Violently.",
    "{C} pops like a wet log, if logs had ribs.",
    "A crack, a flash, and {c} is everywhere.",
    "{C} goes off. The room smells of old pennies.",
    "You rupture {c}. It makes its feelings known.",
    "{C} bursts outward, and the shards do not care who they hit.",
    "The corpse of {c} ends its career as shrapnel.",
    "{C} flies apart with a sound like a dropped cupboard.",
    "You unmake {c} in one sharp syllable.",
    "{C} explodes. Nothing nearby is pleased.",
    "Bone becomes weather. {C} is the storm.",
    "{C} ruptures, scattering teeth like thrown dice.",
    "A dull boom. {C} is no longer a single thing.",
    "{C} bursts, and the blast rolls over the room.",
    "You let {c} finish dying all at once.",
    "{C} comes apart. The pieces travel with intent.",
    "{C} explodes, politely leaving the loot behind.",
)

MINION_HIT_LINES = (
    "{M} claws {t}.",
    "{M} strikes {t} with a bony fist.",
    "{M} rakes {t} and steps back.",
    "{M} slams into {t}.",
    "{M} bites {t}. It has no opinion about the taste.",
    "{M} swings at {t} and connects.",
    "{M} batters {t} without hurry.",
    "{M} hits {t}. The sound is dry and final.",
    "{M} lunges at {t}.",
    "{M} hammers {t} with both hands.",
    "{M} tears at {t}.",
    "{M} drives a fist into {t}.",
    "{M} catches {t} off guard.",
    "{M} pounds {t} steadily.",
    "{M} lashes out at {t}.",
    "{M} clubs {t} with whatever it has.",
    "{M} attacks {t} with cold patience.",
    "{M} lands a heavy blow on {t}.",
    "{M} goes for {t} and does not miss.",
    "{M} hits {t} like a falling gravestone.",
    "{M} strikes {t}. Dust shakes loose.",
)

ARCHER_HIT_LINES = (
    "{M} looses a bone shard at {t}.",
    "{M} sends a splinter of rib into {t}.",
    "{M} throws a sharpened bone at {t}.",
    "A bone dart from {m} finds {t}.",
    "{M} flicks a finger bone at {t}. It sticks.",
    "{M} hurls a shard that cracks against {t}.",
    "{M} aims, in its way, and hits {t}.",
    "Something sharp leaves {m} and arrives at {t}.",
    "{M} pelts {t} with grave debris.",
    "{M} snaps off a bone and throws it at {t}.",
    "{M} draws back and lets fly at {t}.",
    "A rib shard from {m} rattles off {t}.",
    "{M} picks its shot and puts it in {t}.",
    "{M} flings a knucklebone that clips {t}.",
    "Bone whistles past and bites into {t}.",
    "{M} throws without looking. It still hits {t}.",
    "{M} sends another splinter toward {t}.",
    "A shard from {m} thuds into {t}.",
    "{M} keeps up a slow rain of bone on {t}.",
    "{M} takes a bone from its own ribs and throws it at {t}.",
)

WRAITH_HIT_LINES = (
    "{M} breathes cold over {t}.",
    "{M} reaches into {t} with a hand of mist.",
    "{M} chills {t} to the bone.",
    "Frost crawls from {m} onto {t}.",
    "{M} whispers, and {t} shivers.",
    "{M} passes a grey hand through {t}.",
    "{M} drains a little warmth from {t}.",
    "The cold of {m} bites {t}.",
    "{M} touches {t}. The touch lingers.",
    "{M} exhales winter at {t}.",
    "{M} drifts through {t} and leaves frost behind.",
    "Cold spills from {m} over {t}.",
    "{M} sighs, and {t} feels the grave.",
    "{M} wraps a grey arm around {t}.",
    "The air around {t} goes dead and cold.",
    "{M} brushes {t}, and the warmth leaves.",
    "{M} stares at {t}. Frost forms where it looks.",
    "{M} slides a cold hand across {t}.",
    "{M} chills {t} with a soundless breath.",
    "Winter follows {m} straight into {t}.",
)

TANK_LINES = (
    "{M} steps in front of you and takes the blow.",
    "{M} catches the attack meant for you.",
    "{M} blocks for you. Bones can be replaced.",
    "{M} takes the hit without complaint.",
    "The blow lands on {m} instead of you.",
    "{M} moves between you and the attack.",
    "{M} absorbs the strike. It has absorbed worse.",
    "{M} shields you, silently.",
    "{M} takes it. That is what it is for.",
    "{M} stands in the way and stays standing.",
    "Your servant {m} takes the blow for you.",
    "{M} intercepts the attack, unbothered.",
    "{M} takes the hit and does not step back.",
    "{M} is struck in your place.",
    "{M} meets the attack head on.",
    "{M} takes the blow like a door takes a knock.",
    "{M} guards you. It expects nothing for it.",
    "{M} takes the strike meant for you.",
    "{M} is hit instead of you. It barely notices.",
    "{M} holds the front.",
    "{M} takes the blow and keeps its place.",
)

MINION_FALL_LINES = (
    "{M} falls apart. You can recover it, for a price.",
    "{M} collapses into a heap. It is not gone for good.",
    "{M} drops. The pieces remember their shape.",
    "{M} is broken. It can be put back together.",
    "{M} falls, and lies still among its own bones.",
    "{M} comes undone. Give it time, and gold.",
    "{M} goes down. It will wait for you.",
    "{M} crumples. Death is a habit for it.",
    "{M} falls apart with a tired clatter.",
    "{M} is destroyed for now. Not forever.",
    "{M} drops in pieces. The pieces can be gathered.",
    "{M} sinks down, finished for the moment.",
    "{M} breaks apart. You note where the pieces fell.",
    "{M} goes still. It has been still before.",
    "{M} falls, quietly, as the dead do.",
    "{M} comes apart at the joints.",
    "{M} is down. Gold and patience will raise it.",
    "{M} folds to the ground and stops moving.",
    "{M} falls. It does not complain.",
    "{M} scatters. Nothing is lost but time.",
    "{M} drops. You can recover it later.",
)

NOT_NECRO_LINES = (
    "The dead do not answer you. That art belongs to Necromancers.",
    "You lack the grave arts. Necromancers learn those.",
    "Nothing stirs. You are not a Necromancer.",
    "The corpse ignores you. It is waiting for someone else.",
    "Only a Necromancer can command the dead like that.",
    "The grave arts are not yours to use.",
    "You gesture at the dead. The dead are unimpressed.",
    "That rite belongs to the Necromancer branch of Heathen.",
    "You do not know the words that make bones stand.",
    "Nothing happens. The dead keep their own counsel.",
    "Your hands know no grave rites.",
    "The corpse stays a corpse. It is not your servant.",
    "You have not learned to call the dead.",
    "Necromancers raise the dead. You do not.",
    "The bones stay where they lie.",
    "You speak to the corpse. It declines.",
    "This is Necromancer work, and you are not one.",
    "The dead owe you nothing.",
    "No grave magic answers you.",
    "You lack the training to wake the dead.",
)


# ------------------------------------------------------------------ helpers
def _int(val, default=0):
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _guilds_of(char):
    out = set()
    db = getattr(char, "db", None)
    if db is None:
        return out
    cur = getattr(db, "char_class", None)
    if cur:
        out.add(str(cur))
    for attr in ("main_guilds", "sub_guilds"):
        try:
            for g in list(getattr(db, attr, None) or []):
                if g:
                    out.add(str(g))
        except Exception:
            pass
    return out


def _level_in(char, guild):
    try:
        from world import guild_menu
        return _int(guild_menu.guild_level_of(char, guild), 0)
    except Exception:
        db = char.db
        levels = getattr(db, "main_guild_levels", None) or {}
        try:
            if guild in levels:
                return _int(levels.get(guild), 1)
        except Exception:
            pass
        if getattr(db, "char_class", None) == guild:
            return _int(getattr(db, "guild_level", 1), 1)
        return 0


def is_necromancer(char):
    """Ossuary members, and Heathens whose Necromancer branch has opened."""
    if char is None or not hasattr(char, "db"):
        return False
    guilds = _guilds_of(char)
    low = {g.lower() for g in guilds}
    if NECRO_GUILD.lower() in low or "necromancer" in low:
        return True
    if HEATHEN_GUILD.lower() in low:
        if _level_in(char, HEATHEN_GUILD) < NECRO_BRANCH_HEATHEN_GL:
            return False
        # A Heathen who walked into the Witch or Unraveler branch is not a Necromancer.
        if low & {"coven of mind", "inquisitor of dusk"}:
            return False
        return True
    return False


def branch_level(char):
    guilds = {g.lower() for g in _guilds_of(char)}
    if NECRO_GUILD.lower() in guilds or "necromancer" in guilds:
        return max(_level_in(char, NECRO_GUILD), 1)
    if HEATHEN_GUILD.lower() in guilds:
        return max(0, _level_in(char, HEATHEN_GUILD) - (NECRO_BRANCH_HEATHEN_GL - 1))
    return 0


def char_level(char):
    return max(1, _int(getattr(char.db, "level", 1), 1))


def access_refusal(char):
    """None if char may use Necromancer arts, else a plain refusal."""
    if is_necromancer(char):
        return None
    try:
        from world import guild_lineup
        guilds = {g.lower() for g in _guilds_of(char)}
        if HEATHEN_GUILD.lower() in guilds:
            return "Your Necromancer branch opens at Heathen guild level %d." % NECRO_BRANCH_HEATHEN_GL
        barred = guild_lineup.race_bar(char, NECRO_GUILD)
        if barred:
            return barred
    except Exception:
        pass
    return random.choice(NOT_NECRO_LINES)


def unlocked(char, ability):
    if not is_necromancer(char):
        return False
    for name, _g, _l, kind, val in UNLOCK_ORDER:
        if name == ability:
            if kind == "gl":
                return branch_level(char) >= val
            return branch_level(char) >= 20 and char_level(char) >= val
    return False


def unlock_text(char):
    bl = branch_level(char)
    cl = char_level(char)
    lines = ["Necromancer arts, in Islands of Myth order:"]
    last = None
    for name, guild, lvl, kind, val in UNLOCK_ORDER:
        head = "%s level %d" % (guild, lvl)
        if head != last:
            lines.append(head + ":")
            last = head
        have = unlocked(char, name)
        if kind == "gl":
            need = "branch GL %d" % val
        else:
            need = "branch GL 20, level %d" % val
        cmd = ABILITY_COMMAND.get(name)
        extra = (" (%s)" % cmd) if cmd else ""
        lines.append("  %s %s%s [%s]" % ("+" if have else "-", name, extra, need))
    lines.append("Branch guild level %d, character level %d." % (bl, cl))
    return "\n".join(lines)


def is_lich(char):
    return bool(getattr(char.db, "necro_lich", False))


def ritual_active(char, now=None):
    started = getattr(char.db, "necro_lich_ritual_at", None)
    if not started or is_lich(char):
        return False
    return True


# ------------------------------------------------------------------ records
def records(char):
    raw = getattr(char.db, "necro_minions", None) or []
    out = []
    for rec in list(raw):
        try:
            out.append(dict(rec))
        except Exception:
            pass
    return out


def save_records(char, recs):
    char.db.necro_minions = [dict(r) for r in recs]


def _reboot_id():
    try:
        from world import reboot_meta
        return str(reboot_meta.reboot_id())
    except Exception:
        return "unknown"


def _find_obj(obj_id):
    if not obj_id:
        return None
    try:
        obj = ObjectDB.objects.filter(id=int(obj_id)).first()
    except Exception:
        return None
    if obj is None or obj.pk is None:
        return None
    return obj


def is_minion(obj):
    try:
        return bool(obj is not None and getattr(obj.db, "necro_owner_id", None))
    except Exception:
        return False


def active_minions(char):
    """Live minion objects of char that stand in the same room."""
    out = []
    if char is None or char.location is None:
        return out
    for rec in records(char):
        if rec.get("state") != "active":
            continue
        obj = _find_obj(rec.get("obj_id"))
        if obj is not None and obj.location == char.location and _int(obj.db.hp) > 0:
            out.append(obj)
    return out


def owned_active(char):
    """All active minion objects of char, wherever they stand."""
    out = []
    for rec in records(char):
        if rec.get("state") != "active":
            continue
        obj = _find_obj(rec.get("obj_id"))
        if obj is not None and _int(obj.db.hp) > 0:
            out.append(obj)
    return out


def minion_name(obj_or_rec):
    if isinstance(obj_or_rec, dict):
        return obj_or_rec.get("name") or obj_or_rec.get("kind") or "minion"
    return str(getattr(obj_or_rec.db, "short_name", None) or obj_or_rec.key)


def _cap(text):
    text = str(text)
    return text[:1].upper() + text[1:]


def find_record(char, text, states=None):
    recs = records(char)
    if states:
        recs = [r for r in recs if r.get("state") in states]
    raw = (text or "").strip().lower()
    if not raw:
        return recs[0] if len(recs) == 1 else None
    if raw.isdigit():
        idx = int(raw) - 1
        allrecs = records(char)
        if 0 <= idx < len(allrecs) and allrecs[idx] in recs:
            return allrecs[idx]
    for r in recs:
        if raw == str(r.get("name", "")).lower() or raw == str(r.get("kind", "")).lower():
            return r
    for r in recs:
        if raw in str(r.get("name", "")).lower() or raw in str(r.get("kind", "")).lower():
            return r
    alias = TYPE_ALIASES.get(raw)
    if alias:
        for r in recs:
            if r.get("kind") == alias:
                return r
    return None


# ------------------------------------------------------------------ corpses
def room_corpses(char):
    room = getattr(char, "location", None)
    if room is None:
        return []
    return [o for o in room.contents if getattr(o.db, "is_corpse", False) and not getattr(o.db, "eaten", False)]


def find_corpse(char, text):
    from commands.corpse import _find_corpse
    pool = room_corpses(char)
    if not pool:
        return None
    raw = (text or "").strip()
    if not raw or raw.lower() in ("corpse", "body", "remains"):
        # Prefer a preserved corpse if one lies here, else the first.
        for c in pool:
            if is_preserved(c):
                return c
        return pool[0]
    hit = _find_corpse(char, raw)
    return hit if hit in pool else None


def is_preserved(corpse, now=None):
    until = getattr(corpse.db, "necro_preserved_until", None)
    if not until:
        return False
    now = time.time() if now is None else now
    if float(until) > now:
        return True
    # Preservation ran out: let the corpse decay again from now.
    corpse.db.necro_preserved_until = None
    corpse.db.risen_checked = False
    corpse.db.created_at = now
    corpse.db.rise_at = now + 120.0
    return False


def corpse_freshness(corpse, now=None):
    """1.0 fresh down to 0.25 near decay. Preserved corpses count as fresh."""
    now = time.time() if now is None else now
    if is_preserved(corpse, now):
        return 1.0
    rise_at = getattr(corpse.db, "rise_at", None)
    created = getattr(corpse.db, "created_at", None)
    try:
        rise_at = float(rise_at) if rise_at else None
    except (TypeError, ValueError):
        rise_at = None
    if rise_at is None:
        return 1.0
    try:
        created = float(created) if created else rise_at - 120.0
    except (TypeError, ValueError):
        created = rise_at - 120.0
    span = max(1.0, rise_at - created)
    frac = max(0.0, min(1.0, (rise_at - now) / span))
    return 0.25 + 0.75 * frac


def freshness_word(f):
    if f >= 0.9:
        return "fresh"
    if f >= 0.65:
        return "cooling"
    if f >= 0.45:
        return "stale"
    return "nearly gone"


def corpse_level(corpse):
    return max(1, _int(getattr(corpse.db, "mob_level", 1), 1))


def corpse_short(corpse):
    return str(getattr(corpse.db, "short_name", None) or corpse.key).replace("corpse of ", "")


def consume_corpse(corpse):
    """Remove a used corpse but spill its loot on the floor first."""
    from world import corpse_ecosystem
    try:
        corpse_ecosystem.spill_corpse_loot(corpse, corpse.location)
    except Exception:
        pass
    if corpse.pk is not None:
        corpse.delete()


def corpses_text(char):
    pool = room_corpses(char)
    if not pool:
        return "No corpses lie here."
    now = time.time()
    lines = ["Corpses here (each one is a choice):"]
    for c in pool:
        f = corpse_freshness(c, now)
        tag = "preserved" if is_preserved(c, now) else freshness_word(f)
        lines.append("  %s, level %d, %s" % (c.key, corpse_level(c), tag))
    lines.append("Use: animate, repair undead, upgrade undead, explode corpse, preserve corpse.")
    return "\n".join(lines)


def preserve(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    if not unlocked(char, "death rites"):
        return "You learn Death rites at Necromancer branch guild level 11."
    corpse = find_corpse(char, text)
    if corpse is None:
        return "There is no corpse here to preserve."
    corpse.db.necro_preserved_until = time.time() + PRESERVE_SECONDS
    corpse.db.risen_checked = True
    return ("You trace preserving runes over %s. It will keep for 30 minutes, "
            "and counts as fresh until then." % corpse.key)


# ------------------------------------------------------------------ limits
def control_limit(char):
    limit = 1
    if unlocked(char, "minion control"):
        limit += 1
    if branch_level(char) >= 20 and char_level(char) >= 30:
        limit += 1
    if branch_level(char) >= 20 and char_level(char) >= 50:
        limit += 1
    if is_lich(char):
        limit += 1
    return limit


def active_count(char):
    """Active undead using control slots. The single golem has its own slot."""
    return sum(1 for r in records(char) if r.get("state") == "active"
               and not str(r.get("kind", "")).endswith(" golem"))


def spell_power_mult(char):
    """Concentration tradeoff: each active minion lowers personal spell power."""
    try:
        if char is None or not hasattr(char, "db"):
            return 1.0
        n = active_count(char) if is_necromancer(char) else 0
        mult = 1.0
        if n > 0:
            per = CONCENTRATION_PER_MINION * (0.5 if is_lich(char) else 1.0)
            mult = max(CONCENTRATION_FLOOR, 1.0 - per * n)
        if is_lich(char):
            mult *= LICH_SPELL_BONUS
        elif ritual_active(char):
            mult *= LICH_WEAKNESS_MULT
        return mult
    except Exception:
        return 1.0


# ------------------------------------------------------------------ gear
def _gear_kind(item):
    from world import gear_wear
    if not gear_wear.is_gear(item):
        return None
    cat = str(getattr(item.db, "category", "") or "").lower()
    if cat == "weapon" or getattr(item.db, "weapon_type", None):
        return "weapon"
    return "armor"


def gear_bonus(obj):
    weapons = armor = 0
    if obj is None:
        return 0, 0
    for item in list(obj.contents):
        kind = _gear_kind(item)
        if kind == "weapon":
            weapons += 1
        elif kind == "armor":
            armor += 1
    return weapons, armor


def _refresh_gear_display(obj):
    worn = {}
    wielded = None
    for item in list(obj.contents):
        kind = _gear_kind(item)
        if kind == "weapon" and wielded is None:
            wielded = item
        elif kind:
            worn["worn %d" % (len(worn) + 1)] = item
    obj.db.worn = worn
    obj.db.wielded = wielded
    weapons, armor = gear_bonus(obj)
    base = _int(obj.db.necro_base_max_hp, _int(obj.db.max_hp, 1))
    new_max = base + 8 * armor
    old_max = _int(obj.db.max_hp, base)
    obj.db.max_hp = new_max
    obj.db.hp = max(1, min(new_max, _int(obj.db.hp, new_max) + (new_max - old_max)))


def equip(char, minion_text, item_text):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    rec = find_record(char, minion_text, states=("active",))
    if rec is None:
        return "Which active minion? Try: minion equip <minion> = <item>."
    obj = _find_obj(rec.get("obj_id"))
    if obj is None:
        return "That minion is not here."
    item = None
    low = (item_text or "").strip().lower()
    for o in char.contents:
        if low and (low == o.key.lower() or low in o.key.lower() or low in [a.lower() for a in o.aliases.all()]):
            item = o
            break
    if item is None:
        return "You are not carrying that."
    kind = _gear_kind(item)
    if kind is None:
        return "%s is not gear a minion can wear." % _cap(item.key)
    allowed = MINION_TYPES[rec["kind"]]["gear"]
    if kind not in allowed:
        what = "weapons" if allowed == ("weapon",) else "armour"
        return "Your %s can only wear %s." % (rec["kind"], what)
    limit = 1 if len(allowed) == 1 else 2
    if len([o for o in obj.contents if _gear_kind(o)]) >= limit:
        return "Your %s already carries all the gear it can. Use minion unequip first." % rec["kind"]
    item.move_to(obj, quiet=True)
    item.db.wielded = False
    item.db.worn_slot = None
    _refresh_gear_display(obj)
    return "You give %s to %s. It wears it without pride." % (item.key, rec["name"])


def unequip(char, minion_text):
    rec = find_record(char, minion_text)
    if rec is None:
        return "Which minion?"
    obj = _find_obj(rec.get("obj_id"))
    if obj is None:
        return "That minion has no body right now."
    items = [o for o in obj.contents if _gear_kind(o)]
    if not items:
        return "%s carries no gear." % _cap(rec["name"])
    for item in items:
        item.move_to(char, quiet=True)
    _refresh_gear_display(obj)
    return "You take back %s from %s." % (", ".join(i.key for i in items), rec["name"])


def _return_gear(char, obj):
    if obj is None:
        return []
    moved = []
    for item in list(obj.contents):
        item.move_to(char, quiet=True)
        moved.append(item.key)
    return moved


# ------------------------------------------------------------------ raising
def _new_record(char, kind, corpse):
    spec = MINION_TYPES[kind]
    recs = records(char)
    n = 1 + sum(1 for r in recs if r.get("kind") == kind)
    clvl = corpse_level(corpse)
    fresh = corpse_freshness(corpse)
    level = max(1, min(clvl, char_level(char) + 5))
    max_hp = int(round((spec["hp"] + 3 * level) * (0.6 + 0.4 * fresh)))
    rid = 1 + max([_int(r.get("id")) for r in recs] or [0])
    return {
        "id": rid,
        "kind": kind,
        "name": "%s %s %d" % (spec["article"], spec["label"], n) if n > 1 else "%s %s" % (spec["article"], spec["label"]),
        "level": level,
        "max_hp": max_hp,
        "hp": max_hp,
        "upgrades": 0,
        "recoveries": 0,
        "reboot": _reboot_id(),
        "state": "active",
        "obj_id": None,
    }


def spawn_body(char, rec):
    spec = MINION_TYPES[rec["kind"]]
    obj = create_object("typeclasses.monsters.Monster", key=rec["name"], location=char.location)
    obj.db.short_name = rec["name"]
    obj.db.desc = "%s, raised by %s. It waits for orders it already knows." % (_cap(rec["name"]), char.key)
    obj.db.level = rec["level"]
    obj.db.companion_growth = True  # keeps starter HP grading off this body
    obj.db.is_pet = True
    obj.db.is_peaceful = True
    obj.db.no_attack = True
    obj.db.summoned = True
    obj.db.necro_minion = True
    obj.db.necro_owner_id = char.id
    obj.db.necro_minion_id = rec["id"]
    obj.db.necro_kind = rec["kind"]
    obj.db.xp_reward = 0
    obj.db.dmg_min, obj.db.dmg_max = spec["dmg"]
    obj.db.max_hp = rec["max_hp"]
    obj.db.hp = max(1, min(rec["max_hp"], _int(rec.get("hp"), rec["max_hp"])))
    obj.db.necro_base_max_hp = rec["max_hp"]
    rec["obj_id"] = obj.id
    return obj


def raise_minion(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    raw = (text or "").strip().lower()
    kind = "skeleton"
    corpse_text = ""
    if raw:
        # Longest alias first.
        for alias in sorted(TYPE_ALIASES, key=len, reverse=True):
            if raw == alias or raw.startswith(alias + " "):
                kind = TYPE_ALIASES[alias]
                corpse_text = raw[len(alias):].strip()
                break
        else:
            corpse_text = raw
    spec = MINION_TYPES[kind]
    if not unlocked(char, spec["unlock"]):
        for name, guild, lvl, gkind, val in UNLOCK_ORDER:
            if name == spec["unlock"]:
                if gkind == "gl":
                    return "You learn %s at Necromancer branch guild level %d." % (name, val)
                return "You learn %s as a %s, at branch guild level 20 and character level %d." % (name, guild, val)
    corpse = find_corpse(char, corpse_text)
    if corpse is None:
        return "There is no corpse here to raise. Kill something first."
    if active_count(char) >= control_limit(char):
        return ("Your control is full: %d of %d minions active. "
                "Release or store one first." % (active_count(char), control_limit(char)))
    cname = corpse_short(corpse)
    rec = _new_record(char, kind, corpse)
    consume_corpse(corpse)
    from world import necro_upkeep as U
    U.advance_upkeep(char, force=True)
    rec["condition"] = 100.0
    spawn_body(char, rec)
    recs = records(char)
    recs.append(rec)
    save_records(char, recs)
    U.ensure_ticker(char)
    line = random.choice(RAISE_LINES).format(c=cname, C=_cap(cname))
    note = " %s rises as %s." % (_cap(cname), rec["name"])
    conc = int(round((1.0 - spell_power_mult(char)) * 100)) if not is_lich(char) else 0
    tail = ""
    if active_count(char) > 0 and conc > 0:
        tail = " Holding %d minion%s costs you %d%% spell power." % (
            active_count(char), "" if active_count(char) == 1 else "s", conc)
    if char.location:
        char.location.msg_contents("%s raises %s from a corpse." % (char.key, rec["name"]), exclude=[char])
    return line + note + tail


# ------------------------------------------------------------------ repair, upgrade, explode
def _split_minion_corpse(char, text, states=("active",)):
    raw = (text or "").strip()
    corpse_text = ""
    minion_text = raw
    low = raw.lower()
    for sep in (" with ", " using ", "="):
        if sep in low:
            i = low.index(sep)
            minion_text = raw[:i].strip()
            corpse_text = raw[i + len(sep):].strip()
            break
    rec = find_record(char, minion_text, states=states)
    return rec, corpse_text


def repair(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    if not unlocked(char, "repair undead"):
        return "You learn Repair undead as a Scourge, at branch guild level 20 and character level 45."
    rec, corpse_text = _split_minion_corpse(char, text)
    if rec is None:
        return "Which minion? Try: repair undead <minion> [with <corpse>]."
    obj = _find_obj(rec.get("obj_id"))
    if obj is None or obj.location != char.location:
        return "That minion is not here."
    if _int(obj.db.hp) >= _int(obj.db.max_hp):
        return "%s is already whole." % _cap(rec["name"])
    corpse = find_corpse(char, corpse_text)
    if corpse is None:
        return "There is no corpse here to repair it with."
    from world import necro_upkeep as U
    if U.find_leash(char, rec["id"]):
        return "%s is out of reach. You cannot repair it while it fights away from you." % _cap(rec["name"])
    fresh = corpse_freshness(corpse)
    heal = int(round((10 + 4 * corpse_level(corpse)) * fresh))
    if is_lich(char):
        heal = int(round(heal * 1.5))
    cname = corpse_short(corpse)
    consume_corpse(corpse)
    before = _int(obj.db.hp)
    obj.db.hp = min(_int(obj.db.max_hp), before + heal)
    _update_record(char, rec["id"], hp=_int(obj.db.hp))
    U.after_repair(char, rec, fresh)
    line = random.choice(REPAIR_LINES).format(c=cname, C=_cap(cname), m=rec["name"], M=_cap(rec["name"]))
    return "%s It recovers %d (%d/%d)." % (line, _int(obj.db.hp) - before, _int(obj.db.hp), _int(obj.db.max_hp))


def upgrade(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    if not unlocked(char, "mould body"):
        return "You learn Mould body as a Scourge, at branch guild level 20 and character level 58."
    rec, corpse_text = _split_minion_corpse(char, text)
    if rec is None:
        return "Which minion? Try: upgrade undead <minion> [with <corpse>]."
    if _int(rec.get("upgrades")) >= MAX_UPGRADES:
        return "%s is moulded as far as it can go (%d upgrades)." % (_cap(rec["name"]), MAX_UPGRADES)
    obj = _find_obj(rec.get("obj_id"))
    if obj is None or obj.location != char.location:
        return "That minion is not here."
    corpse = find_corpse(char, corpse_text)
    if corpse is None:
        return "There is no corpse here to mould into it."
    fresh = corpse_freshness(corpse)
    if fresh < 0.45:
        return "That corpse is too far gone to mould. Use a fresher one, or preserve it sooner."
    cname = corpse_short(corpse)
    gain = max(2, int(round((4 + corpse_level(corpse)) * fresh)))
    consume_corpse(corpse)
    recs = records(char)
    for r in recs:
        if r.get("id") == rec["id"]:
            r["upgrades"] = _int(r.get("upgrades")) + 1
            r["max_hp"] = _int(r.get("max_hp")) + gain
            rec = r
    save_records(char, recs)
    obj.db.necro_base_max_hp = rec["max_hp"]
    obj.db.necro_upgrades = rec["upgrades"]
    _refresh_gear_display(obj)
    line = random.choice(UPGRADE_LINES).format(c=cname, C=_cap(cname), m=rec["name"], M=_cap(rec["name"]))
    return "%s Upgrade %d of %d." % (line, rec["upgrades"], MAX_UPGRADES)


def _hostiles(char):
    from world import combat
    room = char.location
    if room is None:
        return []
    out = []
    for o in room.contents:
        if o == char or is_minion(o):
            continue
        try:
            if combat.is_attackable_mob(o) and _int(o.db.hp) > 0:
                out.append(o)
        except Exception:
            pass
    return out


def explode(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    if not unlocked(char, "corpse explosion"):
        return "You learn Corpse explosion at Necromancer branch guild level 6."
    corpse = find_corpse(char, text)
    if corpse is None:
        return "There is no corpse here to explode."
    cost = 8 + branch_level(char)
    if _int(char.db.sp) < cost:
        return "You need %d spell points to explode a corpse." % cost
    foes = _hostiles(char)
    if not foes:
        return "No enemies are here. The corpse would burst for nothing."
    fresh = corpse_freshness(corpse)
    clvl = corpse_level(corpse)
    cname = corpse_short(corpse)
    char.db.sp = _int(char.db.sp) - cost
    consume_corpse(corpse)
    base = (12 + 3 * clvl + 2 * char_level(char)) * fresh * spell_power_mult(char)
    lines = [random.choice(EXPLODE_LINES).format(c=cname, C=_cap(cname))]
    from world import combat
    for foe in foes:
        dmg = max(1, int(round(base * random.uniform(0.85, 1.15))))
        dmg = min(dmg, _int(foe.db.hp))
        foe.db.hp = _int(foe.db.hp) - dmg
        lines.append("Shards strike %s for %d." % (foe.tier_name() if hasattr(foe, "tier_name") else foe.key, dmg))
        if _int(foe.db.hp) <= 0:
            combat.monster_died(char, foe, keep_engaged=True, via_spell=True)
    if char.location:
        char.location.msg_contents("%s bursts a corpse. Shards fly everywhere." % char.key, exclude=[char])
    return "\n".join(lines)


def _update_record(char, rid, **fields):
    recs = records(char)
    for r in recs:
        if r.get("id") == rid:
            r.update(fields)
    save_records(char, recs)


# ------------------------------------------------------------------ release, store, recall
def release(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    rec = find_record(char, text)
    if rec is None:
        return "Which minion? Try: release <minion>, or minions to list them."
    obj = _find_obj(rec.get("obj_id"))
    back = _return_gear(char, obj)
    if obj is not None:
        room = obj.location
        obj.delete()
        if room is not None:
            room.msg_contents("%s falls apart and is still." % _cap(rec["name"]), exclude=[char])
    recs = [r for r in records(char) if r.get("id") != rec["id"]]
    save_records(char, recs)
    msg = "You release %s. It lies down and does not get up." % rec["name"]
    if back:
        msg += " You take back %s." % ", ".join(back)
    return msg


def store(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    if not unlocked(char, "recall minion"):
        return "You learn to store minions with Recall minion, at branch guild level 20 and character level 34."
    rec = find_record(char, text, states=("active",))
    if rec is None:
        return "Which active minion? Try: store minion <minion>."
    from world import necro_upkeep as U
    blocked = U.storage_block(char, rec)
    if blocked:
        return blocked
    U.advance_upkeep(char, force=True)
    obj = _find_obj(rec.get("obj_id"))
    if obj is not None:
        _update_record(char, rec["id"], state="stored", hp=_int(obj.db.hp))
        obj.move_to(None, quiet=True)
    else:
        _update_record(char, rec["id"], state="stored")
    return "You fold %s into lethargy. It waits, stored, and costs you no concentration." % rec["name"]


def recall(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    from world import necro_upkeep as U
    if getattr(char.db, "necro_leashes", None):
        raw = (text or "").strip().lower()
        away = U.find_leash(char, (find_record(char, raw, states=("active",)) or {}).get("id", -1)) if raw and raw != "all" else True
        if away:
            res = U.recall_leashed(char, raw)
            if res:
                return res
    if not unlocked(char, "recall minion"):
        return "You learn Recall minion at branch guild level 20 and character level 34."
    rec = find_record(char, text, states=("stored",))
    if rec is None:
        return "No stored minion by that name. Try: minions."
    if not str(rec.get("kind", "")).endswith(" golem") and active_count(char) >= control_limit(char):
        return "Your control is full: %d of %d minions active." % (active_count(char), control_limit(char))
    U.advance_upkeep(char, force=True)
    obj = _find_obj(rec.get("obj_id"))
    if obj is None:
        rec["state"] = "active"
        obj = spawn_body(char, rec)
    else:
        obj.move_to(char.location, quiet=True)
    _update_record(char, rec["id"], state="active", obj_id=obj.id)
    return "You call %s back. It unfolds beside you." % rec["name"]


# ------------------------------------------------------------------ death and recovery
def minion_fell(obj):
    """A minion reached 0 HP: keep its record and gear, mark it fallen."""
    owner = _find_obj(getattr(obj.db, "necro_owner_id", None))
    room = obj.location
    name = minion_name(obj)
    if room is not None:
        room.msg_contents(random.choice(MINION_FALL_LINES).format(m=name, M=_cap(name)))
    obj.db.hp = 0
    obj.move_to(None, quiet=True)
    if owner is not None:
        _update_record(owner, _int(obj.db.necro_minion_id), state="fallen", hp=0,
                       fallen_at=time.time(), obj_id=obj.id)


def _recoveries_used(rec):
    if rec.get("reboot") != _reboot_id():
        return 0
    return _int(rec.get("recoveries"))


def recover(char, text=""):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    rec = find_record(char, text, states=("fallen",))
    if rec is None:
        return "No fallen minion by that name. Try: minions."
    used = _recoveries_used(rec)
    limit = RECOVERY_LIMIT + (1 if is_lich(char) else 0)
    if used >= limit:
        return ("%s has been recovered %d times this reboot. It stays down until the next reboot."
                % (_cap(rec["name"]), used))
    cds = CooldownHandler(char, db_attribute="necro_cooldowns")
    key = "recover %d" % rec["id"]
    if not cds.ready(key):
        return "%s is still knitting. Wait %d seconds." % (_cap(rec["name"]), int(cds.time_left(key, use_int=True)))
    from world import shop_economy
    cost = RECOVERY_BASE_GOLD + 2 * _int(rec.get("level"), 1)
    if is_lich(char):
        cost = max(1, cost // 2)
    if shop_economy.purse(char) < cost:
        return "Recovering %s costs %d gold. You do not have it." % (rec["name"], cost)
    shop_economy.add_purse(char, -cost)
    cds.add(key, RECOVERY_COOLDOWN if not is_lich(char) else RECOVERY_COOLDOWN // 2)
    obj = _find_obj(rec.get("obj_id"))
    rec["hp"] = max(1, _int(rec.get("max_hp")) // 2)
    if obj is None:
        obj = spawn_body(char, rec)
    else:
        obj.move_to(char.location, quiet=True)
        obj.db.hp = rec["hp"]
    recs = records(char)
    for r in recs:
        if r.get("id") == rec["id"]:
            r.update(state="fallen", recoveries=used + 1, reboot=_reboot_id(), obj_id=obj.id, hp=rec["hp"],
                     condition=100.0, upkeep_warned=False)
    save_records(char, recs)
    golem = str(rec.get("kind", "")).endswith(" golem")
    if not golem and active_count(char) >= control_limit(char):
        obj.move_to(None, quiet=True)
        _update_record(char, rec["id"], state="stored")
        return ("%s knits back together for %d gold, but your control is full, so it waits in storage."
                % (_cap(rec["name"]), cost))
    _update_record(char, rec["id"], state="active")
    return ("%s knits back together for %d gold, at half strength. Recoveries this reboot: %d of %d."
            % (_cap(rec["name"]), cost, used + 1, limit))


# ------------------------------------------------------------------ listing
def minions_text(char):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    from world import necro_upkeep as U
    if U.online(char):
        U.advance_upkeep(char, force=True)
    recs = records(char)
    lines = ["Your undead (control %d of %d):" % (active_count(char), control_limit(char))]
    if not recs:
        lines.append("  None. Raise one from a corpse with: animate")
    limit = RECOVERY_LIMIT + (1 if is_lich(char) else 0)
    for i, r in enumerate(recs, 1):
        obj = _find_obj(r.get("obj_id"))
        hp = _int(obj.db.hp) if obj is not None and r.get("state") == "active" else _int(r.get("hp"))
        gear = [o.key for o in obj.contents if _gear_kind(o)] if obj is not None else []
        extra = ""
        if r.get("state") == "fallen":
            extra = ", recovered %d of %d" % (_recoveries_used(r), limit)
        lines.append("  %d. %s, %s, %s, %d/%d%s%s" % (
            i, r.get("name"), r.get("kind"), r.get("state"), hp, _int(r.get("max_hp")),
            (", upgrades %d" % _int(r.get("upgrades"))) if _int(r.get("upgrades")) else "",
            extra))
        lines.append("     " + U.status_line(char, r))
        leash = U.find_leash(char, r["id"]) if r.get("state") == "active" else None
        if leash:
            room = _find_obj(leash.get("room"))
            if leash.get("waiting") and room is not None and U.locked(room):
                lines.append("     locked in %s" % room.key)
            else:
                lines.append("     fighting in %s, leash %d s" % (
                    room.key if room else "somewhere", max(0, int(leash.get("remaining", 0)))))
        if gear:
            lines.append("     gear: %s" % ", ".join(gear))
    lines.append("Undead supplies: %d/%d. Use: tend <minion>, salvage corpse." % (U.supplies(char), U.SUPPLY_CAP))
    n = active_count(char)
    pct = int(round((1.0 - max(CONCENTRATION_FLOOR, 1.0 - CONCENTRATION_PER_MINION * (0.5 if is_lich(char) else 1.0) * n)) * 100))
    lines.append("Active minions lower your spell power by %d%%." % pct)
    witch = U.witch_status(char)
    if witch:
        lines.append(witch)
    if is_lich(char):
        lines.append("You are a lich.")
    return "\n".join(lines)


# ------------------------------------------------------------------ lichdom
def lichdom(char):
    refusal = access_refusal(char)
    if refusal:
        return refusal
    if is_lich(char):
        return "You are a lich. Your minions cost you less concentration, and your spells strike harder."
    if not unlocked(char, "lich transformation"):
        return ("Lich transformation is the end of the Necromancer tree. "
                "It needs branch guild level 20 and character level %d." % LICH_CHAR_LEVEL)
    now = time.time()
    started = getattr(char.db, "necro_lich_ritual_at", None)
    if not started:
        corpse = None
        for c in room_corpses(char):
            if is_preserved(c, now):
                corpse = c
                break
        if corpse is None:
            return "The ritual needs a preserved corpse here. Use preserve corpse first."
        consume_corpse(corpse)
        char.db.necro_lich_ritual_at = now
        return ("You begin the lich transformation and eat of the preserved dead. "
                "For %d seconds your spells are halved. Stay alive, then type lichdom again."
                % LICH_WEAKNESS_SECONDS)
    left = LICH_WEAKNESS_SECONDS - (now - float(started))
    if left > 0:
        return "The ritual is not finished. %d seconds of weakness remain." % int(left + 0.999)
    char.db.necro_lich = True
    char.db.necro_lich_ritual_at = None
    if char.location:
        char.location.msg_contents("%s goes still, and rises again as something else." % char.key, exclude=[char])
    return ("The weakness passes. You are a lich. Your spells strike harder, "
            "your minions cost less concentration, and you may control one more.")


# ------------------------------------------------------------------ combat
def _front_minion(char):
    mins = active_minions(char)
    if not mins:
        return None
    def rank(o):
        kind = str(getattr(o.db, "necro_kind", "") or "")
        return FRONT_PRIORITY.index(kind) if kind in FRONT_PRIORITY else 99
    mins.sort(key=rank)
    return mins[0]


def absorb_physical(char, mob):
    """Solo Necromancer: the front minion takes physical hits. In a party, Position 1 does."""
    try:
        from world import party
        if party.in_party(char):
            return False
        front = _front_minion(char)
        if front is None:
            return False
        from world import necro_upkeep as U
        dmg = U.hit_minion(mob, front)
        name = minion_name(front)
        foe = mob.tier_name() if hasattr(mob, "tier_name") else mob.key
        line = random.choice(TANK_LINES).format(m=name, M=_cap(name))
        char.msg("%s %s hits it for %d." % (line, _cap(foe), dmg))
        if front.location:
            front.location.msg_contents("%s hits %s." % (_cap(foe), name), exclude=[char])
        if _int(front.db.hp) <= 0:
            minion_fell(front)
        return True
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return False


def after_mob_turn(char, mob, result):
    """Area spells hit everyone in the room, minions included."""
    try:
        if not result:
            return
        fired = " ".join(str(e) for e in (result.get("effects_fired") or []))
        aoe = result.get("target_kind") == "aoe_spell" or any(
            w in fired for w in ("nova", "aoe", "aura", "trail", "breath", "storm"))
        if not aoe:
            return
        dmg = _int(result.get("total_damage"), 0)
        targets = max(1, len(result.get("targets") or []))
        each = max(1, dmg // targets) if dmg > 0 else max(1, _int(mob.db.dmg_min, 1))
        room = char.location
        owners = [char]
        try:
            from world import party_system
            p = party_system.party_of(char)
            if p:
                owners = list(party_system.members_of(p)) or [char]
        except Exception:
            pass
        for owner in owners:
            for m in owned_active(owner):
                if m.location != room:
                    continue
                m.db.hp = _int(m.db.hp) - each
                name = minion_name(m)
                owner.msg("The area spell washes over %s for %d." % (name, each))
                if _int(m.db.hp) <= 0:
                    minion_fell(m)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


def combat_assist(char):
    """Each active minion strikes the owner's target once per round."""
    try:
        from world import combat
        if char is None or char.location is None or _int(char.db.hp) <= 0:
            return
        target = getattr(char.ndb, "combat_target", None)
        if target is None or not combat._alive_foe(char, target) or is_minion(target):
            return
        for m in active_minions(char):
            if not combat._alive_foe(char, target):
                break
            strike(char, m, target, silent=False)
            if _int(target.db.hp) <= 0:
                combat.monster_died(char, target)
                break
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


def strike(char, m, target, silent=False):
    """One minion blow. Remote blows stay silent; the leash reports once at the end."""
    from world import necro_upkeep as U
    rec = None
    recs = records(char)
    for r in recs:
        if r.get("obj_id") == m.id:
            rec = r
    kind = str(m.db.necro_kind or "skeleton")
    dmg = U.minion_damage(char, m, rec=rec, count=max(1, U._rate_count(recs)), target=target)
    dmg = max(1, min(dmg, _int(target.db.hp)))
    target.db.hp = _int(target.db.hp) - dmg
    extra = ""
    if kind in ("ghoul", "zombie") and random.random() < 0.25:
        extra = " The wound festers."
        target.db.hp = max(0, _int(target.db.hp) - max(1, dmg // 4))
    if kind == "vampire":
        m.db.hp = min(_int(m.db.max_hp), _int(m.db.hp) + max(1, dmg // 4))
    if silent:
        return dmg
    pool = MINION_HIT_LINES
    if kind == "bone archer":
        pool = ARCHER_HIT_LINES
    elif kind == "wraith":
        pool = WRAITH_HIT_LINES
    name = minion_name(m)
    t = target.tier_name() if hasattr(target, "tier_name") else target.key
    line = random.choice(pool).format(m=name, M=_cap(name), t=t) + extra
    char.msg("%s (%d)" % (line, dmg))
    char.location.msg_contents(line, exclude=[char])
    return dmg


def follow(char, source_location):
    """Active minions walk with their owner, like loyal dogs."""
    try:
        dest = char.location
        if dest is None or dest == source_location:
            return
        from world import necro_upkeep as U
        staying = U.before_follow(char, source_location)
        recs = records(char)
        changed = False
        for r in recs:
            if r.get("state") != "active":
                continue
            obj = _find_obj(r.get("obj_id"))
            if obj is None:
                r["state"] = "fallen"
                changed = True
                continue
            if int(r.get("id", 0)) in staying:
                continue
            if obj.location != dest and obj.location is not None and _int(obj.db.hp) > 0:
                from world import delayed_followers
                delayed_followers.schedule(obj, char, kind="necro")
        if changed:
            save_records(char, recs)
    except Exception:
        pass
