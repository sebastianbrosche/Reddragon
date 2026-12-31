"""
HOLM Druid family skill and spell sweep (BBSB-335, 31 Dec 2026).

Completes all 20 Islands of Myth guilds in the Druid, Shapeshifter, and
Woodsman trees:
  * Druid tree: Druid, Animal Tamer, Herbalist, Weather Watcher,
    Adept of the Stones, Shaman of Soil, Chanter of Deep Earth.
  * Shapeshifter tree: Shapeshifter, Bestial Seccedaneum, Savager,
    Animal Healer, Animal Trainer, Beast Lord, Dragon Lord.
  * Woodsman tree: Woodsman, Sylvan Guard, Sylvan Ward,
    Sylvan Protector, Sylvan Scout, Sylvan Woodlord.

Reuses world/druid_arts.py, world/druid_clouds.py, world/druid_craft.py,
world/tracking.py, world/room_lock.py, world/combat_control.py, and
Evennia 6.1.0 contrib.rpg.buffs and contrib.game_systems.cooldowns.

No em dashes or en dashes.
"""

import random
import time

from evennia.contrib.rpg.buffs import BaseBuff
from evennia.utils.create import create_object
from evennia.utils.search import search_object

# ------------------------------------------------------------------ prose pools
GATHER_LINES = [
    "You kneel in the damp soil and coax loose what the forest can spare.",
    "Your fingers find roots and leaves that would rather have stayed put.",
    "A quick rummage yields something green, bitter, and probably useful.",
    "You harvest carefully. The trees watch with mild disapproval.",
    "Dirt under the fingernails. Nature calls this a fair trade.",
    "You tuck the find into your pouch before a squirrel claims it.",
    "The undergrowth surrenders a modest prize without a fight.",
    "You pick the freshest stems and leave the wilted ones for tourists.",
    "A small rustle, a clean snap, and your stores grow heavier.",
    "Not a royal bounty, just honest wild stock.",
    "You know which leaves sting and which ones mend. Mostly.",
    "The forest gives sparingly, as if it remembers last week.",
    "You gather what grows in the shade where merchants never look.",
    "It smells of wet bark and stubbornness. Just right.",
    "You shake off two beetles and keep the rest.",
    "A quiet harvest. Nobody saw you talking to the moss.",
    "You bind a neat bundle and rise with creaking knees.",
    "Wild stock, fresh enough to argue back.",
    "You take only what you need, and a tiny bit extra.",
    "The grove yields its tax in silence.",
]

MIX_LINES = [
    "You crush leaf and root until the scent makes your eyes water.",
    "A slow stir, a quiet mutter, and the brew stops looking dangerous.",
    "The mixture hisses once, then settles into a respectable colour.",
    "It smells terrible, which is usually a sign that it works.",
    "You stopper the vessel before the fumes can negotiate.",
    "A tidy decoction. An apothecary would charge triple for worse.",
    "The herbs dissolve with the reluctance of wet firewood.",
    "You measure by pinch, thumb, and stubborn habit.",
    "A faint green steam rises, then decides to behave.",
    "The draught turns clear. That is better than last Tuesday.",
    "You tap the rim twice to settle the sediment.",
    "Not sweet, not gentle, and entirely to the point.",
    "The pestle does its work while the wild supplies the bite.",
    "You blend sap and powder into something almost civilized.",
    "One sniff confirms it will wake the dead or at least the tired.",
    "The balm thickens nicely, smelling of pine and resin.",
    "You cork it tight. Good medicine rarely asks politely.",
    "Earth, leaf, and patience, reduced to a single dose.",
    "A crisp herbal tang lingers on your sleeves.",
    "Done. Nobody needs to know how much guesswork was involved.",
]

WILD_LINES = [
    "The wild answers, though it rarely hurries.",
    "A low shiver runs through the soil beneath your boots.",
    "Something old in the wood turns its ear your way.",
    "The air sharpens with resin, rain, and wet stone.",
    "Nature takes its cut in focus, then delivers in kind.",
    "Leaves stir without wind, as if keeping score.",
    "A steady pulse rises from the ground into your palms.",
    "The grove does not cheer. It simply complies.",
    "You hear the quiet creak of roots shifting far below.",
    "A dry breeze carries the scent of cedar and storm.",
    "Your breath steadies to an older rhythm.",
    "The earth holds its grudge and its memory equally well.",
    "Something furred and unseen approves from the treeline.",
    "You draw on green strength that asks no permission from cities.",
    "A faint hum vibrates up through your soles.",
    "The weather shifts a fraction, just enough to notice.",
    "Wild power settles like frost on iron.",
    "Not polite magic, just durable magic.",
    "The forest keeps its own ledger, and you are in good standing.",
    "A brief stillness falls, the kind right before teeth meet bone.",
]


def _pick(pool):
    return random.choice(pool)


# ------------------------------------------------------------------ Evennia buffs
class DruidTimedBuff(BaseBuff):
    """Generic timed buff for Druid family arts via Evennia contrib.rpg.buffs."""

    key = "druid_timed_buff"
    name = "Druid Art"
    flavor = "Wild strength steadies you."
    duration = 180
    maxstacks = 1


def _buffs(char):
    try:
        from world import evennia_systems as ES
        return ES.buffs_of(char)
    except Exception:
        return None


def _cooldowns(char):
    try:
        from world import evennia_systems as ES
        return ES.cooldowns_of(char)
    except Exception:
        return None


def _add_buff(char, key, name, duration, data=None):
    """Apply a timed buff on Evennia's BuffHandler plus lightweight ndb cache."""
    bh = _buffs(char)
    expires = time.time() + float(duration)
    payload = dict(data or {})
    payload["expires"] = expires
    payload["name"] = name
    if bh is not None:
        try:
            cls = type(
                "DruidBuff_" + key.replace(" ", "_"),
                (DruidTimedBuff,),
                {"key": key, "name": name, "duration": float(duration), "flavor": name},
            )
            bh.add(cls)
        except Exception:
            pass
    active = dict(getattr(char.db, "druid_buffs", None) or {})
    active[key] = payload
    char.db.druid_buffs = active
    return payload


def _get_buff(char, key):
    active = dict(getattr(char.db, "druid_buffs", None) or {})
    rec = active.get(key)
    if not rec:
        return None
    if float(rec.get("expires", 0)) <= time.time():
        active.pop(key, None)
        char.db.druid_buffs = active
        return None
    return rec


def _cd_left(char, key):
    cd = _cooldowns(char)
    if cd is not None:
        try:
            rem = float(cd.time_left(key, use_int=False) or 0.0)
            if rem > 0:
                return rem
        except Exception:
            pass
    cds = dict(getattr(char.db, "druid_cooldowns", None) or {})
    rem = float(cds.get(key, 0.0)) - time.time()
    return max(0.0, rem)


def _cd_set(char, key, seconds):
    cd = _cooldowns(char)
    if cd is not None:
        try:
            cd.add(key, float(seconds))
        except Exception:
            pass
    cds = dict(getattr(char.db, "druid_cooldowns", None) or {})
    cds[key] = time.time() + float(seconds)
    char.db.druid_cooldowns = cds


def _mastery(char, key):
    try:
        from world import prestige as P
        return float(P.mastery(char, key) or 0.0)
    except Exception:
        return 0.0


def _knows(char, key):
    try:
        from world import prestige as P
        return bool(P.knows(char, key))
    except Exception:
        return False


def _practice(char, key):
    try:
        from world import prestige as P
        P.practice(char, key)
    except Exception:
        pass


# ------------------------------------------------------------------ IoM ability specs
_SK = {"kind": "skill", "origin": "main", "style": "utility", "cost": 0, "desc": "Druid family art."}
_SP = {
    "kind": "spell", "origin": "main", "style": "utility", "cost": 8,
    "low": 0, "high": 0, "chant": "gaia audi", "flourish": "The grove listens.",
    "desc": "Druid family spell.",
}

SWEEP_ABILITIES = {
    # --- Tracking skills (delegating to world/tracking.py, no duplication)
    "cover tracks": dict(_SK, desc="Blur your scent trail behind you. Reuses world/tracking.py."),
    "hide tracks": dict(_SK, desc="Alias of cover tracks. Blur your scent trail behind you."),
    "false trail": dict(_SK, desc="Lay a decoy scent trail to mislead hunters."),
    "pass without trace": dict(_SK, desc="Leave almost no scent trail while moving."),

    # --- Animal Tamer (gamma)
    "call for falcon": dict(_SP, cost=8, chant="avis veni", desc="Summon a scout falcon companion."),
    "animal empathy": dict(_SK, desc="Calm a wild beast or read your companions' state."),
    "harmony with falcon spirits": dict(_SK, style="passive", desc="Strengthens falcon companions and avian forms."),
    "call for wolf": dict(_SP, cost=10, chant="lupus veni", desc="Summon a hunting wolf companion."),
    "recall animal": dict(_SK, desc="Call your active animal companions to your side."),
    "harmony with wolf spirits": dict(_SK, style="passive", desc="Strengthens wolf companions and canine forms."),
    "call for eagle": dict(_SP, cost=12, chant="aquila veni", desc="Summon a keen-eyed eagle companion."),
    "harmony with eagle spirits": dict(_SK, style="passive", desc="Strengthens eagle companions and avian forms."),
    "call for bear": dict(_SP, cost=14, chant="ursus veni", desc="Summon a heavy bear companion."),
    "harmony with bear spirits": dict(_SK, style="passive", desc="Strengthens bear companions and ursine forms."),

    # --- Herbalist (gamma)
    "find herbs": dict(_SK, desc="Search outdoor ground for usable wild herbs."),
    "herb lore": dict(_SK, style="passive", desc="Find richer herbs and brew stronger balms."),
    "mixing lore": dict(_SK, style="passive", desc="Improves herbal mixing potency and efficiency."),
    "mix healing balm": dict(_SP, cost=7, chant="herba sana", desc="Mix a healing balm that restores HP."),
    "mix antidote": dict(_SP, cost=7, chant="herba pura", desc="Mix an antidote that cleanses poison and acid."),
    "mix potion of the warrior": dict(_SP, cost=10, chant="herba fortis", desc="Mix a warrior draught boosting melee strength."),
    "mix waking salts": dict(_SP, cost=8, chant="salis vigila", desc="Mix waking salts that clear stun and restore stamina."),
    "mix potion of the priest": dict(_SP, cost=10, chant="herba sacra", desc="Mix a priest draught boosting wisdom and SP regen."),
    "mix potion of the rogue": dict(_SP, cost=10, chant="herba celer", desc="Mix a rogue draught boosting agility and dodge."),
    "mix potion of the mage": dict(_SP, cost=12, chant="herba arcana", desc="Mix a mage draught boosting spell power."),
    "mix balm of protection": dict(_SP, cost=12, chant="herba scutum", desc="Mix a protection balm reducing damage taken."),

    # --- Weather Watcher (gamma)
    "call clouds": dict(_SP, cost=10, chant="nubes veni", outdoors_only=True, desc="Gather storm clouds overhead."),
    "living lightningrod": dict(_SP, style="buff", cost=12, chant="fulgur intra", desc="Absorb lightning and shock melee attackers."),
    "purifying drizzle": dict(_SP, style="heal", cost=12, low=18, high=28, chant="pluvia pura", outdoors_only=True, desc="Gentle rain that heals and cleanses poison."),
    "clear clouds": dict(_SP, cost=8, chant="nubes cede", outdoors_only=True, desc="Disperse active clouds and clear the sky."),
    "sunbeam": dict(_SP, style="attack", cost=11, low=15, high=23, element="fire", chant="solis radius", outdoors_only=True, desc="Call down a focused shaft of sunlight."),
    "moonray": dict(_SP, style="attack", cost=11, low=15, high=23, element="cold", chant="lunae radius", outdoors_only=True, desc="Strike a foe with pale lunar chill."),
    "weather sense": dict(_SK, desc="Read sky, clouds, rain washout, and storm readiness."),
    "wind call": dict(_SP, style="aoe", cost=14, low=14, high=22, element="air", chant="ventus veni", outdoors_only=True, desc="Summon a battering gale across every foe here."),

    # --- Shaman of Soil (bravo)
    "root rise": dict(_SP, style="attack", cost=9, low=12, high=18, element="earth", chant="radix surge", desc="Erupting roots lash and snare a foe."),
    "lore of the soil shamans": dict(_SK, style="passive", desc="Deepens earth spell damage and soil wards."),
    "hurl rock": dict(_SP, style="attack", cost=7, low=10, high=15, element="earth", chant="lapis jacio", desc="Hurl a dense chunk of stone at a foe."),
    "soil staff bash": dict(_SK, style="strike", power=1.65, desc="Heavy staff bash with a chance to stun."),
    "root transit": dict(_SP, cost=10, chant="radix via", desc="Anchor a living root waypoint in outdoor soil."),
    "soil shield": dict(_SP, style="ward", cost=11, chant="terra scutum", desc="Coat yourself in compacted soil that blunts blows."),
    "regrowth": dict(_SP, style="heal", cost=13, low=22, high=32, chant="vita crescit", desc="Deep botanical healing with ongoing vitality."),
    "grow personal tree": dict(_SP, cost=14, chant="arbor mea", outdoors_only=True, desc="Grow your own sanctuary tree outdoors."),
    "homecoming": dict(_SP, cost=12, chant="domum veni", desc="Return to your personal tree."),
    "root travel": dict(_SP, cost=12, chant="radix ite", desc="Travel through deep roots to your anchored waypoint."),
    "soil storm": dict(_SP, style="aoe", cost=15, low=16, high=25, element="earth", chant="terra procella", desc="Tear up gravel and loam to batter every foe here."),

    # --- Chanter of Deep Earth (omicron)
    "crystal attunement": dict(_SP, style="buff", cost=12, chant="crystallum audi", desc="Attune your crystal to an element for ward and bite."),
    "fire attunement": dict(_SK, style="passive", desc="Improves fire attunement resistance and output."),
    "ritual of creation": dict(_SK, desc="Channel deep earth into your focus crystal."),
    "cold attunement": dict(_SK, style="passive", desc="Improves cold attunement resistance and output."),
    "asphyxiation attunement": dict(_SK, style="passive", desc="Improves asphyxiation attunement resistance and output."),
    "physical attunement": dict(_SK, style="passive", desc="Improves physical attunement resistance and output."),
    "magical attunement": dict(_SK, style="passive", desc="Improves magical attunement resistance and output."),
    "mastery of attunement": dict(_SK, style="passive", desc="Amplifies all crystal attunements."),
    "acid attunement": dict(_SK, style="passive", desc="Improves acid attunement resistance and output."),
    "poison attunement": dict(_SK, style="passive", desc="Improves poison attunement resistance and output."),
    "electric attunement": dict(_SK, style="passive", desc="Improves electric attunement resistance and output."),
    "womb of gaia": dict(_SP, style="heal", cost=20, low=42, high=62, chant="gaia mater", desc="Sanctuary of deep earth: heavy heal and sturdy ward."),

    # --- Shapeshifter (alpha)
    "form preference": dict(_SK, desc="Set your preferred quick-shift animal form."),
    "shapeshifting lore": dict(_SK, style="passive", desc="Increases power and resilience in all animal forms."),
    "avian lore": dict(_SK, style="passive", desc="Sharpens falcon and eagle forms."),
    "ursine lore": dict(_SK, style="passive", desc="Thickens bear form hide and maul strength."),
    "feline lore": dict(_SK, style="passive", desc="Sharpens cat and tiger form strikes."),
    "canine lore": dict(_SK, style="passive", desc="Sharpens wolf form pack synergy and bite."),
    "tooth and nail": dict(_SK, style="passive", desc="Harder natural weapon hits in animal form."),
    "natural coordination": dict(_SK, style="passive", desc="Higher follow-up strike rate in animal form."),

    # --- Bestial Seccedaneum (gamma)
    "call of nature": dict(_SK, desc="Rouse primal fury in yourself and your companions."),
    "reverse transformation": dict(_SP, cost=8, chant="forma cede", desc="Snap back to natural form and recover vigour."),
    "bite attack": dict(_SK, style="strike", power=1.7, desc="Savage jaw strike that tears and bleeds."),
    "fang and claw": dict(_SK, style="strike", power=1.85, desc="Rapid twin-strike of jaws and talons."),
    "hug attack": dict(_SK, style="strike", power=1.8, desc="Crushing ursine grapple with a chance to stun."),

    # --- Savager (gamma)
    "natural toughness": dict(_SK, style="passive", desc="Reduces damage taken in animal form."),
    "natural agility": dict(_SK, style="passive", desc="Boosts evasion and quickness in animal form."),
    "natural brutality": dict(_SK, style="passive", desc="Increases raw melee damage in animal form."),
    "contest of wills": dict(_SK, desc="Break a monster's nerve, lowering its damage."),
    "natural instincts": dict(_SK, style="passive", desc="Improves critical sense and combat reflexes."),
    "calm beasts": dict(_SK, desc="Quiet hostile beasts in the room."),
    "natural calm": dict(_SK, style="passive", desc="Steadies recovery and composure in animal form."),

    # --- Animal Healer (bravo)
    "animal anatomy": dict(_SK, style="passive", desc="Stronger beast healing and sharper hits on animals."),
    "unnatural agility": dict(_SK, style="passive", desc="Supernatural evasion in shifted forms."),
    "mend beast": dict(_SP, style="heal", cost=9, low=22, high=34, chant="bestia sana", desc="Mend your companions or your own beast form."),
    "unnatural instincts": dict(_SK, style="passive", desc="Heightened predator reflexes in shifted forms."),
    "unnatural calm": dict(_SK, style="passive", desc="Deep focus and steadier recovery while shifted."),
    "groom": dict(_SK, desc="Tend a companion or beast form, healing and raising loyalty."),
    "diagnose animal": dict(_SK, desc="Inspect a beast or companion's health and weaknesses."),
    "balsamic bestial bath": dict(_SP, style="heal", cost=16, low=30, high=46, chant="balneum ferae", desc="Soothing herbal bath that heals all friendly beasts and allies."),
    "animal magnetism": dict(_SK, style="passive", desc="Companions fight harder and stay loyal longer."),

    # --- Animal Trainer (bravo)
    "animal friendship": dict(_SK, style="passive", desc="Deepens bond and survivability of animal companions."),
    "animal training": dict(_SK, desc="Drill an active companion to boost its combat power."),
    "teach forestry": dict(_SK, desc="Teach your companion forestry to aid wood gathering."),
    "teach horticulture": dict(_SK, desc="Teach your companion horticulture to aid herb finds."),
    "teach hunting": dict(_SK, desc="Teach your companion hunting to boost its strikes."),
    "teach gleaning": dict(_SK, desc="Teach your companion gleaning to spot extra finds."),
    "teach herbology": dict(_SK, desc="Teach your companion herbology to preserve herbs."),
    "animal husbandry": dict(_SK, style="passive", desc="Companions gain more health and respond better to training."),
    "teach bravery": dict(_SK, desc="Teach your companion bravery to stand firmer in battle."),

    # --- Beast Lord (bravo)
    "unnatural toughness": dict(_SK, style="passive", desc="Heavy supernatural hide in shifted forms."),
    "batter attack": dict(_SK, style="strike", power=1.9, desc="Full-body battering ram strike with stun chance."),
    "unnatural coordination": dict(_SK, style="passive", desc="Relentless strike cadence in shifted forms."),
    "bestial speed": dict(_SK, desc="Surging primal haste boosting outgoing damage."),
    "call of the wild": dict(_SK, desc="Rally companions and ignite pack fury."),
    "unnatural brutality": dict(_SK, style="passive", desc="Devastating feral strikes in shifted forms."),

    # --- Dragon Lord (omicron)
    "dragon hide": dict(_SK, style="passive", desc="Scaled draconic armour that blunts heavy blows."),
    "draconian lore": dict(_SK, style="passive", desc="Deepens dragon breath damage and control."),
    "dragon weapons": dict(_SK, style="passive", desc="Sharpens claws, fangs, and tail strikes in dragon form."),
    "legendary prowess": dict(_SK, style="passive", desc="Amplifies overall damage against massive bosses."),
    "migrate": dict(_SK, desc="Take wing in dragon form to a memorized or sanctuary room."),
    "dragon breath": dict(_SK, desc="Unleash dragon breath across every foe in the room."),
    "niveous puff": dict(_SP, style="aoe", cost=15, low=20, high=32, element="cold", chant="gelu draconis", desc="Exhale a freezing cloud across all foes."),
    "incandescent issue": dict(_SP, style="aoe", cost=16, low=22, high=36, element="fire", chant="ignis draconis", desc="Unleash a searing dragonfire torrent across all foes."),
    "draconian halitosis": dict(_SP, style="aoe", cost=16, low=22, high=34, element="acid", chant="venenum draconis", desc="Breathe corrosive venom over every foe here."),
    "voltaic venting": dict(_SP, style="aoe", cost=18, low=24, high=38, element="lightning", chant="fulgur draconis", desc="Vent crackling storm lightning over every foe here."),
    "animal harmony": dict(_SK, style="passive", desc="Boosts your Dragon Lord pack and beast synergy."),

    # --- Woodsman & Sylvan branches (Guard, Ward, Protector, Scout, Woodlord)
    "spiritual power": dict(_SK, style="passive", desc="Strengthens infusions, wards, and nature spirit flow."),
    "weave twigshield": dict(_SK, desc="Weave a sturdy twig shield from roots and vines."),
    "survival reflexes": dict(_SK, style="passive", desc="Sharper defensive instincts in the wild."),
    "intuitive awareness": dict(_SK, style="passive", desc="Heightens scouting accuracy and ambush defence."),
    "spiritual transfer": dict(_SK, desc="Channel health into spell points to keep fighting."),
    "release spirits": dict(_SP, cost=4, chant="spiritus liber", desc="Release the spirits bound into your weapon."),
    "memorize location": dict(_SK, desc="Commit your current outdoor room to memory."),
    "pathfinding": dict(_SK, desc="Guide yourself back to a memorized location or read nearby trails."),
    "acid warding": dict(_SP, style="ward", cost=8, chant="acidum scutum", desc="Ward a root staff against acid."),
    "poison warding": dict(_SP, style="ward", cost=8, chant="venenum scutum", desc="Ward a root staff against poison."),
    "lightning warding": dict(_SP, style="ward", cost=8, chant="fulgur scutum", desc="Ward a root staff against lightning."),
    "nightvision": dict(_SP, style="buff", cost=6, chant="nox clara", desc="See clearly through darkness and night."),
    "survival lore": dict(_SK, style="passive", desc="Stronger campfires, poultices, and outdoor resilience."),
    "avenging fury": dict(_SK, desc="Channel righteous woodland wrath for higher melee damage."),
    "furious bashing": dict(_SK, style="strike", power=1.9, desc="Relentless woodland bash with a chance to stun."),
    "observe opponent": dict(_SK, desc="Study a foe closely to gain a tactical combat edge."),
    "fast mixing": dict(_SK, style="passive", desc="Reduces recovery time when mixing herbs and balms."),
    "prepare weapon": dict(_SK, desc="Treat your wielded weapon for sharper strikes."),
    "prepare shield": dict(_SK, desc="Reinforce your shield for better deflection."),
    "harmony with nature": dict(_SK, style="passive", desc="Steady outdoor synergy for melee and nature spells."),
    "neutralize weapon": dict(_SK, desc="Dull an opponent's weapon blows or clear weapon spirits."),
    "deadly preparations": dict(_SK, style="passive", desc="Amplifies prepared weapon and shield bonuses."),
    "vengeance of gaia": dict(_SP, style="aoe", cost=18, low=24, high=36, element="earth", chant="gaia vindicta", desc="Call Gaia's wrath upon every hostile foe here."),
}

# Exact IoM guild order tables for all 18 additional Druid/Shapeshifter/Woodsman
# sub-trees (Druid base and Adept of the Stones live in druid_arts.py).
# Tuple: (guild_level_offset_base, iom_guild_level, ability_key)
DRUID_SUBTREE_ORDERS = {
    "Animal Tamer": [
        (1, "call for falcon"), (2, "animal empathy"), (2, "harmony with falcon spirits"),
        (3, "call for wolf"), (4, "recall animal"), (4, "harmony with wolf spirits"),
        (5, "call for eagle"), (6, "harmony with eagle spirits"),
        (7, "call for bear"), (8, "harmony with bear spirits"),
    ],
    "Herbalist": [
        (1, "mix healing balm"), (1, "find herbs"), (2, "mix antidote"),
        (3, "mix potion of the warrior"), (4, "mix waking salts"),
        (5, "mix potion of the priest"), (6, "mix potion of the rogue"), (6, "herb lore"),
        (8, "mix potion of the mage"), (8, "mixing lore"), (9, "mix balm of protection"),
    ],
    "Weather Watcher": [
        (1, "call clouds"), (2, "spirit wind"), (3, "quick chant"),
        (4, "living lightningrod"), (5, "purifying drizzle"), (6, "call lightning"),
        (7, "clear clouds"), (7, "sunbeam"), (8, "moonray"), (8, "weather sense"),
        (9, "wind call"),
    ],
    "Shaman of Soil": [
        (1, "root rise"), (1, "lore of the soil shamans"), (2, "high energy focus"),
        (3, "hurl rock"), (3, "soil staff bash"), (4, "drain soil energy"),
        (5, "root transit"), (6, "soil shield"), (7, "regrowth"),
        (8, "grow personal tree"), (8, "homecoming"), (9, "root travel"), (10, "soil storm"),
    ],
    "Chanter of Deep Earth": [
        (1, "crystal attunement"), (1, "fire attunement"), (1, "ritual of creation"),
        (2, "cold attunement"), (3, "asphyxiation attunement"), (4, "physical attunement"),
        (5, "motion control"), (6, "magical attunement"), (7, "mastery of attunement"),
        (8, "acid attunement"), (9, "inner walls"), (10, "poison attunement"),
        (12, "electric attunement"), (15, "womb of gaia"),
    ],
    "Shapeshifter": [
        (1, "tanking"), (1, "attack"), (3, "weapon skill blunt"),
        (4, "spirit wind"), (4, "honor of the gods"), (5, "scavenge wood"),
        (6, "magical growth"), (6, "fire building"), (8, "spirit blessing"),
        (9, "rock rain"), (9, "herb gathering"), (10, "herb preservation"),
        (10, "essence eye"), (11, "shape shift"), (11, "form preference"),
        (11, "shapeshifting lore"), (11, "avian lore"), (11, "ursine lore"),
        (12, "feline lore"), (12, "canine lore"), (13, "doublehit"),
        (13, "feral claw"), (14, "tooth and nail"), (15, "dodge"),
        (17, "natural coordination"),
    ],
    "Bestial Seccedaneum": [
        (1, "avian lore"), (1, "canine lore"), (1, "call of nature"),
        (2, "ursine lore"), (2, "feline lore"), (3, "reverse transformation"),
        (4, "bite attack"), (6, "fang and claw"), (8, "stun"), (10, "hug attack"),
    ],
    "Savager": [
        (1, "doublehit"), (2, "counter dodge"), (3, "natural toughness"),
        (4, "endowment of the gods"), (7, "natural agility"), (8, "natural brutality"),
        (9, "contest of wills"), (9, "natural instincts"), (10, "calm beasts"), (10, "natural calm"),
    ],
    "Animal Healer": [
        (1, "animal anatomy"), (2, "caustic cyclone"), (3, "unnatural agility"),
        (4, "mend beast"), (5, "unnatural instincts"), (6, "unnatural calm"),
        (7, "groom"), (8, "diagnose animal"), (9, "balsamic bestial bath"), (10, "animal magnetism"),
    ],
    "Animal Trainer": [
        (1, "animal friendship"), (2, "animal training"), (3, "teach forestry"),
        (4, "teach horticulture"), (5, "teach hunting"), (6, "teach gleaning"),
        (8, "teach herbology"), (8, "animal husbandry"), (9, "teach bravery"),
    ],
    "Beast Lord": [
        (1, "avian lore"), (1, "canine lore"), (2, "ursine lore"), (2, "feline lore"),
        (4, "unnatural toughness"), (5, "batter attack"), (6, "unnatural coordination"),
        (7, "bestial speed"), (8, "call of the wild"), (8, "unnatural brutality"),
    ],
    "Dragon Lord": [
        (1, "dragon hide"), (1, "draconian lore"), (2, "dragon weapons"),
        (2, "legendary prowess"), (3, "migrate"), (6, "dragon breath"),
        (7, "niveous puff"), (8, "incandescent issue"), (9, "draconian halitosis"),
        (11, "voltaic venting"), (12, "animal harmony"), (13, "endowment of the gods"),
    ],
    "Woodsman": [
        (1, "tanking"), (1, "attack"), (3, "weapon skill blunt"),
        (4, "spirit wind"), (4, "honor of the gods"), (5, "scavenge wood"),
        (6, "magical growth"), (6, "fire building"), (8, "spirit blessing"),
        (9, "rock rain"), (9, "herb gathering"), (10, "herb preservation"),
        (10, "essence eye"), (11, "weapon skill slashing"), (12, "hunting"),
        (13, "build campfire"), (13, "nourishing soup"), (14, "healing poultice"),
        (15, "camping"), (16, "carve leafblade"), (16, "whittle rootstaff"),
        (17, "willow roots"),
    ],
    "Sylvan Guard": [
        (1, "doublehit"), (2, "whirlwind attack"), (3, "dodge"), (4, "whirling branches"),
        (5, "natures rage"), (6, "spiritual power"), (6, "multiweapons"),
        (6, "natural weapon lore"), (7, "infuse fire power"), (8, "infuse strength"),
        (9, "wrath of mother earth"), (10, "infuse acid power"),
    ],
    "Sylvan Ward": [
        (1, "weapon skill shield"), (1, "weave twigshield"), (2, "shield deflection"),
        (3, "survival reflexes"), (4, "intuitive awareness"), (5, "fire warding"),
        (6, "power warding"), (7, "shield parry"), (8, "spiritual transfer"),
    ],
    "Sylvan Protector": [
        (1, "release spirits"), (1, "spiritual transfer"), (1, "memorize location"),
        (2, "pathfinding"), (2, "drumming limbs"), (3, "acid warding"),
        (4, "hide tracks"), (4, "cover tracks"), (5, "poison warding"),
        (5, "search tracks"), (5, "false trail"), (6, "track"),
        (7, "lightning warding"), (8, "pass without trace"), (9, "endowment of the gods"),
    ],
    "Sylvan Scout": [
        (1, "spiritual power"), (1, "slashing weapons mastery"), (1, "blunt weapons mastery"),
        (2, "nightvision"), (2, "gauge opponent"), (3, "false trail"), (4, "pass without trace"),
        (5, "infuse poison power"), (5, "track"), (5, "survival lore"),
        (6, "avenging fury"), (6, "stun"), (7, "infuse lightning power"),
        (7, "endowment of the gods"), (7, "weaponmaster"), (8, "furious bashing"),
    ],
    "Sylvan Woodlord": [
        (1, "animal friendship"), (1, "blunt weapons mastery"), (1, "slashing weapons mastery"),
        (2, "spiritual power"), (2, "spiritual transfer"), (3, "stun"),
        (3, "observe opponent"), (4, "fast mixing"), (4, "weaponmaster"),
        (4, "prepare weapon"), (4, "prepare shield"), (5, "shield deflection"),
        (5, "harmony with nature"), (5, "neutralize weapon"), (6, "shield parry"),
        (6, "deadly preparations"), (7, "vengeance of gaia"), (12, "womb of gaia"),
    ],
}


def register_into(guilds_mod, kit_mod=None):
    """Register all sweep abilities and append subtree unlock plans to Druid guilds."""
    for key, spec in SWEEP_ABILITIES.items():
        guilds_mod.ALL_ABILITIES.setdefault(key, dict(spec))
        guilds_mod.ABILITIES.setdefault(key, dict(spec))
        for order_name in ("ABILITY_ORDER", "ALL_ABILITY_ORDER"):
            order = getattr(guilds_mod, order_name, None)
            if isinstance(order, list) and key not in order:
                order.append(key)

    # Extend Shapeshifter (Druid base), Grovekeeper (Thornblade), Sylvan Warden
    # without disturbing their base L1..L20 IoM unlock levels.
    druid_branches = [
        ("Animal Tamer", 6), ("Herbalist", 6), ("Weather Watcher", 8),
        ("Shapeshifter", 5), ("Bestial Seccedaneum", 10), ("Savager", 11),
        ("Animal Healer", 12), ("Animal Trainer", 12), ("Beast Lord", 14),
        ("Shaman of Soil", 12), ("Chanter of Deep Earth", 16), ("Dragon Lord", 18),
    ]
    thorn_branches = [
        ("Woodsman", 0), ("Sylvan Guard", 10), ("Sylvan Ward", 10),
        ("Sylvan Protector", 12), ("Sylvan Scout", 14), ("Sylvan Woodlord", 16),
        ("Animal Tamer", 8), ("Herbalist", 8), ("Weather Watcher", 10),
        ("Shaman of Soil", 12), ("Chanter of Deep Earth", 16),
    ]
    sylvan_branches = [
        ("Woodsman", 0), ("Sylvan Guard", 10), ("Sylvan Ward", 10),
        ("Sylvan Protector", 12), ("Sylvan Scout", 14), ("Sylvan Woodlord", 16),
    ]

    guild_map = {
        "Shapeshifter": druid_branches,
        "Grovekeeper": thorn_branches,
        "Sylvan Warden": sylvan_branches,
    }
    for gname, branches in guild_map.items():
        gdata = guilds_mod.GUILDS.get(gname)
        if gdata is None:
            continue
        skills = gdata.setdefault("skills", [])
        plan = dict(kit_mod.GUILD_LEVEL_PLANS.get(gname, {})) if kit_mod is not None else {}
        for branch_name, offset in branches:
            for lvl, ab in DRUID_SUBTREE_ORDERS.get(branch_name, []):
                if ab not in skills:
                    skills.append(ab)
                if ab not in plan:
                    plan[ab] = min(20, max(1, offset + lvl))
        # Ensure Adept of the Stones abilities are also trainable on Druid base
        if gname == "Shapeshifter":
            from world import druid_arts as DA
            for lvl, _iom, ab in DA.ADEPT_ORDER:
                if ab and ab not in skills:
                    skills.append(ab)
                if ab and ab not in plan:
                    plan[ab] = lvl
        if kit_mod is not None:
            kit_mod.GUILD_LEVEL_PLANS[gname] = plan


# ------------------------------------------------------------------ item & herbalist helpers
HERB_POOL = [
    ("silverleaf sprig", "healing"),
    ("bitterroot stem", "antidote"),
    ("ironbark moss", "protection"),
    ("wild mint bundle", "waking"),
    ("sunpetal leaf", "priest"),
    ("shadowfern frond", "rogue"),
    ("emberthorn bud", "warrior"),
    ("starbloom petal", "mage"),
]

POTION_SPECS = {
    "mix healing balm": {
        "key": "a jar of healing balm",
        "kind": "heal",
        "hp": 35,
        "desc": "Thick green herbal balm that closes cuts and settles aches.",
    },
    "mix antidote": {
        "key": "a vial of herbal antidote",
        "kind": "antidote",
        "hp": 12,
        "buff": ("druid_antidote", "Herbal Antidote", 240, {"taken_mult": 0.92}),
        "desc": "Sharp bitter draught that neutralizes poison and acid.",
    },
    "mix potion of the warrior": {
        "key": "a potion of the warrior",
        "kind": "buff",
        "buff": ("druid_pot_warrior", "Warrior Draught", 240, {"dmg_mult": 1.18}),
        "desc": "Warm emberthorn tonic that puts iron behind your swings.",
    },
    "mix waking salts": {
        "key": "a pouch of waking salts",
        "kind": "waking",
        "hp": 18,
        "sp": 12,
        "desc": "Eye-watering wild salts that snap you clear of stun and fog.",
    },
    "mix potion of the priest": {
        "key": "a potion of the priest",
        "kind": "buff",
        "buff": ("druid_pot_priest", "Priest Draught", 240, {"sp_regen": 4}),
        "desc": "Calm sunpetal infusion that steadies spell point recovery.",
    },
    "mix potion of the rogue": {
        "key": "a potion of the rogue",
        "kind": "buff",
        "buff": ("druid_pot_rogue", "Rogue Draught", 240, {"taken_mult": 0.88}),
        "desc": "Crisp shadowfern tonic that sharpens footwork and dodge.",
    },
    "mix potion of the mage": {
        "key": "a potion of the mage",
        "kind": "buff",
        "buff": ("druid_pot_mage", "Mage Draught", 240, {"spell_mult": 1.18}),
        "desc": "Luminous starbloom draught that amplifies spellcasting.",
    },
    "mix balm of protection": {
        "key": "a jar of balm of protection",
        "kind": "buff",
        "buff": ("druid_pot_protect", "Protection Balm", 240, {"taken_mult": 0.84}),
        "desc": "Resinous ironbark salve that turns glancing blows aside.",
    },
}


def _carried_herbs(char):
    return [o for o in char.contents if getattr(o.db, "druid_herb", False)]


def _do_gather_herbs(char, key="find herbs"):
    from world import druid_arts as DA
    if not DA.is_outdoors(char.location):
        return "You find only floorboards and dust. Step outdoors to gather herbs."
    rem = _cd_left(char, "druid_herbs")
    if rem > 0:
        return "This patch is picked bare for another %d seconds." % max(1, int(round(rem)))
    herb_name, herb_tag = random.choice(HERB_POOL)
    pres = _mastery(char, "herb preservation")
    lore = _mastery(char, "herb lore")
    fresh_secs = 900 + int(pres * 12 + lore * 6)
    obj = create_object("typeclasses.items.GameItem", key=herb_name, location=char)
    obj.db.category = "herb"
    obj.db.druid_herb = True
    obj.db.herb_kind = herb_tag
    obj.db.fresh_until = time.time() + fresh_secs
    obj.db.desc = "Fresh wild %s gathered by %s." % (herb_name, char.key)
    obj.db.value = 8
    _cd_set(char, "druid_herbs", max(6.0, 14.0 - lore * 0.06))
    _practice(char, key)
    return "%s\nYou gather %s." % (_pick(GATHER_LINES), herb_name)


def _do_scavenge_wood(char):
    from world import druid_arts as DA
    if not DA.is_outdoors(char.location):
        return "No fallen branches indoors. Try outside."
    rem = _cd_left(char, "druid_wood")
    if rem > 0:
        return "Give the ground %d seconds before scavenging again." % max(1, int(round(rem)))
    obj = create_object("typeclasses.items.GameItem", key="a bundle of dry wood", location=char)
    obj.db.category = "material"
    obj.db.druid_wood = True
    obj.db.desc = "Dry branches and bark, ready for a campfire or a twig shield."
    obj.db.value = 2
    _cd_set(char, "druid_wood", 12.0)
    _practice(char, "scavenge wood")
    return "%s\nYou gather a bundle of dry wood." % _pick(GATHER_LINES)


def _do_mix_spell(char, key):
    from world import combat
    spec = POTION_SPECS[key]
    herbs = _carried_herbs(char)
    used_herb = None
    if herbs:
        used_herb = herbs[0]
        used_herb.delete()
    potency = 1.0 + 0.004 * (_mastery(char, key) + _mastery(char, "herb lore") + _mastery(char, "mixing lore"))
    obj = create_object("typeclasses.items.GameItem", key=spec["key"], location=char)
    obj.db.category = "consumable"
    obj.db.potion_effect = spec["kind"]
    obj.db.heal_amount = int(round(spec.get("hp", 20) * potency))
    obj.db.desc = spec["desc"]
    obj.db.value = 18
    # Also apply immediate gentle effect if buff/heal so casting in combat feels responsive
    extra = ""
    if "buff" in spec:
        bkey, bname, bdur, bdata = spec["buff"]
        _add_buff(char, bkey, bname, int(bdur * potency), bdata)
        extra = " Its vapours already settle over you (%s)." % bname
    elif spec["kind"] == "heal":
        combat.ensure_player_stats(char)
        before = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 1)
        gain = int(round(spec["hp"] * potency * 0.5))
        char.db.hp = min(mx, before + gain)
        extra = " A dab on your own scrapes restores %d HP." % (int(char.db.hp) - before)
    elif spec["kind"] == "waking":
        char.db.sp = min(int(char.db.max_sp or 10), int(char.db.sp or 0) + int(spec.get("sp", 12)))
        extra = " The sharp fumes clear your head (+%d SP)." % int(spec.get("sp", 12))
    note = " (used %s)" % used_herb.key if used_herb else " (drawn from wild essence)"
    return "%s\nYou mix %s%s.%s" % (_pick(MIX_LINES), spec["key"], note, extra)


# ------------------------------------------------------------------ spell dispatch
def handle_spell(char, key, spec, target_text=""):
    """Handle Druid family spells dispatched from world/spells.py._dispatch.

    Returns True if handled, False to let world/spells.py handle standard styles.
    """
    from world import combat, druid_arts as DA, spells as SP

    # Herbalist mixes
    if key in POTION_SPECS:
        SP._spend(char, spec, key)
        SP._chant(char, spec["chant"], SP.release_line(key, spec), key)
        SP._practise(char, key)
        char.msg("%s %s" % (_do_mix_spell(char, key), SP._sp_note(char)))
        return True

    # Animal Tamer companion calls
    tamer_calls = {
        "call for falcon": "falcon",
        "call for wolf": "wolf",
        "call for eagle": "eagle",
        "call for bear": "bear",
    }
    if key in tamer_calls:
        SP._spend(char, spec, key)
        SP._chant(char, spec["chant"], SP.release_line(key, spec), key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.call_companion(char, tamer_calls[key]), SP._sp_note(char)))
        return True

    # Adept of the Stones spells
    if key == "create power crystal":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.create_power_crystal(char), SP._sp_note(char)))
        return True
    if key == "merge power crystals":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.merge_crystals(char), SP._sp_note(char)))
        return True
    if key == "drain power crystal":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.drain_crystal(char), SP._sp_note(char)))
        return True
    if key == "gem blast":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.gem_spell(char, target_text, area=False), SP._sp_note(char)))
        return True
    if key == "gem flash":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.gem_spell(char, target_text, area=True), SP._sp_note(char)))
        return True

    # Shapeshifter spells
    if key == "shape shift":
        form_arg = target_text.strip() or getattr(char.db, "druid_preferred_form", "") or ""
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.shift(char, form_arg), SP._sp_note(char)))
        return True
    if key == "reverse transformation":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        msg = DA.revert(char)
        combat.ensure_player_stats(char)
        before = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 1)
        char.db.hp = min(mx, before + max(10, int(mx * 0.12)))
        char.msg("%s\nReversing the shape steadies you (+%d HP). %s" % (msg, int(char.db.hp) - before, SP._sp_note(char)))
        return True

    # Thornblade infusions & wards & release spirits
    infuse_map = {
        "infuse fire power": "fire",
        "infuse strength": "strength",
        "infuse acid power": "acid",
        "infuse poison power": "poison",
        "infuse lightning power": "lightning",
    }
    if key in infuse_map:
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.infuse(char, infuse_map[key]), SP._sp_note(char)))
        return True
    ward_map = {
        "fire warding": "fire",
        "power warding": "power",
        "acid warding": "acid",
        "poison warding": "poison",
        "lightning warding": "lightning",
    }
    if key in ward_map:
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.ward(char, ward_map[key]), SP._sp_note(char)))
        return True
    if key == "release spirits":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.msg("%s %s" % (DA.release_spirits(char), SP._sp_note(char)))
        return True

    # Weather Watcher specials
    if key == "call clouds":
        from world import druid_clouds
        SP._spend(char, spec, key)
        SP._practise(char, key)
        _, msg = druid_clouds.summon_cloud(char, "thunderhead")
        if char.location:
            char.location.db.weather = "storm"
        char.msg("%s %s" % (msg, SP._sp_note(char)))
        return True
    if key == "clear clouds":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        loc = char.location
        if loc is not None:
            loc.db.druid_cloud = None
            loc.db.weather = "clear"
        char.msg("You sweep a palm across the sky. The clouds thin and break apart. %s" % SP._sp_note(char))
        return True
    if key == "living lightningrod":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        _add_buff(char, "druid_lightningrod", "Living Lightningrod", 180, {"reflect_lightning": 8, "taken_mult": 0.90})
        char.msg("Static crackles across your knuckles. Incoming strikes will bite back with lightning. %s" % SP._sp_note(char))
        return True

    # Shaman of Soil specials
    if key == "root transit":
        if not DA.is_outdoors(char.location):
            char.msg("You need open soil underfoot for root transit.")
            return True
        SP._spend(char, spec, key)
        SP._practise(char, key)
        char.db.druid_root_anchor = (char.location.id, char.location.key)
        char.msg("You press your palm into the loam. A root waypoint anchors at %s. %s" % (char.location.key, SP._sp_note(char)))
        return True
    if key == "grow personal tree":
        if not DA.is_outdoors(char.location):
            char.msg("A personal tree refuses to take root indoors.")
            return True
        SP._spend(char, spec, key)
        SP._practise(char, key)
        loc = char.location
        tree_key = "%s's sanctuary oak" % char.key
        existing = [o for o in loc.contents if getattr(o.db, "druid_tree_owner", None) == char.id]
        if not existing:
            tree = create_object("typeclasses.objects.Object", key=tree_key, location=loc)
            tree.db.druid_tree_owner = char.id
            tree.db.desc = "A young, stubborn oak grown by %s. Its shade feels unusually steady." % char.key
        char.db.druid_personal_tree = (loc.id, loc.key)
        char.msg("Bark splits soil and rises into %s. You may now cast homecoming to return here. %s" % (tree_key, SP._sp_note(char)))
        return True
    if key in ("homecoming", "root travel"):
        from world import room_lock
        ok, lock_msg = room_lock.can_recall_out(char, char.location)
        if not ok:
            char.msg(lock_msg)
            return True
        if combat.in_combat(char):
            char.msg("The roots will not pull you clear while you are locked in combat.")
            return True
        anchor = char.db.druid_personal_tree if key == "homecoming" else (char.db.druid_root_anchor or char.db.druid_personal_tree)
        if not anchor:
            need = "grow personal tree" if key == "homecoming" else "root transit"
            char.msg("You have no anchor set yet. Cast %s outdoors first." % need)
            return True
        SP._spend(char, spec, key)
        SP._practise(char, key)
        dest_id, dest_name = anchor
        found = search_object("#%d" % int(dest_id))
        if found:
            char.move_to(found[0], quiet=True)
            char.msg("Roots fold around your boots and release you at %s. %s" % (found[0].key, SP._sp_note(char)))
        else:
            char.msg("Your anchor at %s has withered; plant a new one outdoors. %s" % (dest_name, SP._sp_note(char)))
        return True
    if key == "soil shield":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        lore = _mastery(char, "lore of the soil shamans")
        mult = max(0.72, 0.86 - lore * 0.001)
        _add_buff(char, "druid_soil_shield", "Soil Shield", 240, {"taken_mult": mult})
        char.msg("Compacted loam hardens over your shoulders, reducing blows by %d%%. %s" % (
            int(round((1.0 - mult) * 100)), SP._sp_note(char)))
        return True

    # Chanter of Deep Earth: crystal attunement
    if key == "crystal attunement":
        elems = ("fire", "cold", "asphyxiation", "physical", "magical", "acid", "poison", "electric")
        elem = target_text.strip().lower() if target_text else "physical"
        if elem not in elems:
            elem = "physical"
        SP._spend(char, spec, key)
        SP._practise(char, key)
        em = _mastery(char, "%s attunement" % elem)
        mm = _mastery(char, "mastery of attunement")
        bonus = 1.08 + (em + mm) * 0.001
        taken = max(0.75, 0.92 - (em + mm) * 0.0008)
        _add_buff(char, "druid_attunement", "Crystal Attunement (%s)" % elem, 300,
                  {"element": elem, "dmg_mult": bonus, "taken_mult": taken})
        char.msg("Your crystal hums with %s resonance (+%d%% output, -%d%% damage taken). %s" % (
            elem, int(round((bonus - 1.0) * 100)), int(round((1.0 - taken) * 100)), SP._sp_note(char)))
        return True

    # Animal Healer: mend beast & balsamic bestial bath
    if key in ("mend beast", "balsamic bestial bath"):
        SP._spend(char, spec, key)
        SP._practise(char, key)
        anat = _mastery(char, "animal anatomy")
        heal = int(round(random.randint(spec["low"], spec["high"]) * (1.0 + anat * 0.005)))
        healed_names = []
        for comp in DA.companions(char):
            before = int(comp.db.hp or 0)
            mx = int(comp.db.max_hp or before or 40)
            comp.db.hp = min(mx, before + heal)
            healed_names.append("%s (+%d)" % (comp.key, int(comp.db.hp) - before))
        if DA.current_form(char) or key == "balsamic bestial bath" or not healed_names:
            combat.ensure_player_stats(char)
            before = int(char.db.hp or 0)
            mx = int(char.db.max_hp or 1)
            char.db.hp = min(mx, before + heal)
            healed_names.append("yourself (+%d)" % (int(char.db.hp) - before))
        char.msg("Soothing wild vitality washes over %s. %s" % (", ".join(healed_names), SP._sp_note(char)))
        return True

    # Woodsman: nightvision
    if key == "nightvision":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        secs = 360 + int(_mastery(char, key) * 3)
        _add_buff(char, "druid_nightvision", "Nightvision", secs, {"nightvision": True})
        char.attributes.add("arcane_light_until", max(float(char.attributes.get("arcane_light_until") or 0), time.time() + secs))
        char.msg("Your pupils widen. Shadows sharpen into clean, readable shapes for %d minutes. %s" % (
            max(1, secs // 60), SP._sp_note(char)))
        return True

    # Harmony of nature: real buff
    if key == "harmony of nature":
        SP._spend(char, spec, key)
        SP._practise(char, key)
        _add_buff(char, "druid_harmony", "Harmony of Nature", 240, {"taken_mult": 0.90, "dmg_mult": 1.06})
        char.msg("Your pulse falls in step with the grove. Blows land softer and recovery steadies. %s" % SP._sp_note(char))
        return True

    return False


# ------------------------------------------------------------------ skill dispatch
def handle_use(char, key, target_text=""):
    """Handle Druid family active/utility skills dispatched from commands/prestige.py.

    Returns True if handled, False otherwise.
    """
    from world import combat, druid_arts as DA, tracking

    # Tracking reuse (world/tracking.py)
    if key in ("cover tracks", "hide tracks"):
        char.msg(tracking.use_skill(char, "cover tracks"))
        return True
    if key == "false trail":
        char.msg(tracking.use_skill(char, "false trail"))
        return True
    if key == "pass without trace":
        char.msg(tracking.use_skill(char, "pass without trace"))
        return True
    if key in ("hunting", "search tracks", "track"):
        _practice(char, key)
        lines = [DA.scent(char, target_text)]
        trails = tracking.scent_lines(char)
        if trails:
            lines.extend(trails)
        char.msg("\n".join(lines))
        return True

    # Gathering & campfire & crafting
    if key == "scavenge wood":
        char.msg(_do_scavenge_wood(char))
        return True
    if key in ("find herbs", "herb gathering"):
        char.msg(_do_gather_herbs(char, key))
        return True
    if key in ("fire building", "build campfire", "camping"):
        _practice(char, key)
        char.msg(DA.camp(char))
        return True
    if key == "nourishing soup":
        combat.ensure_player_stats(char)
        before_hp = int(char.db.hp or 0)
        mx_hp = int(char.db.max_hp or 1)
        gain = max(12, int(mx_hp * 0.18))
        char.db.hp = min(mx_hp, before_hp + gain)
        char.db.sp = min(int(char.db.max_sp or 10), int(char.db.sp or 0) + 10)
        _add_buff(char, "druid_soup", "Nourishing Soup", 300, {"taken_mult": 0.96})
        _practice(char, key)
        char.msg("You ladle hot wild soup from a tin cup (+%d HP, +10 SP)." % (int(char.db.hp) - before_hp))
        return True
    if key == "healing poultice":
        combat.ensure_player_stats(char)
        before_hp = int(char.db.hp or 0)
        mx_hp = int(char.db.max_hp or 1)
        bonus = 1.0 + 0.004 * (_mastery(char, key) + _mastery(char, "survival lore"))
        gain = int(round(max(16, mx_hp * 0.22) * bonus))
        char.db.hp = min(mx_hp, before_hp + gain)
        _practice(char, key)
        char.msg("You bind a cool crushed-leaf poultice over your wounds (+%d HP)." % (int(char.db.hp) - before_hp))
        return True
    if key == "carve leafblade":
        _practice(char, key)
        obj = create_object("typeclasses.items.GameItem", key="a carved leaf blade", location=char)
        obj.db.category = "weapon"
        obj.db.weapon_type = "leaf blade"
        obj.db.druid_weapon = "leaf"
        obj.db.damage = 9 + int(_mastery(char, "natural weapon lore") * 0.08)
        obj.db.desc = "A razor-edged leaf blade bound in green sinew by %s." % char.key
        char.msg("%s\nYou carve a leaf blade." % _pick(WILD_LINES))
        return True
    if key == "whittle rootstaff":
        _practice(char, key)
        obj = create_object("typeclasses.items.GameItem", key="a whittled root staff", location=char)
        obj.db.category = "weapon"
        obj.db.weapon_type = "root staff"
        obj.db.druid_weapon = "root"
        obj.db.damage = 7 + int(_mastery(char, "natural weapon lore") * 0.07)
        obj.db.desc = "A gnarled root staff shaped for infusions and wards by %s." % char.key
        char.msg("%s\nYou whittle a root staff." % _pick(WILD_LINES))
        return True
    if key == "weave twigshield":
        _practice(char, key)
        obj = create_object("typeclasses.items.GameItem", key="a woven twig shield", location=char)
        obj.db.category = "armor"
        obj.db.slot = "shield"
        obj.db.armor = 5 + int(_mastery(char, key) * 0.06)
        obj.db.desc = "Tightly plaited green boughs that shrug off splinters and blades."
        char.msg("%s\nYou weave a woven twig shield." % _pick(WILD_LINES))
        return True

    # Scouting & observation
    if key in ("essence eye", "determine effectiveness", "gauge opponent", "observe opponent"):
        _practice(char, key)
        msg = DA.scout(char, target_text)
        if key == "observe opponent":
            _add_buff(char, "druid_observe", "Observed Foe", 90, {"dmg_mult": 1.10})
            msg += "\nYou note its habits (+10% damage for 90s)."
        char.msg(msg)
        return True

    # Weather sense
    if key == "weather sense":
        loc = char.location
        outdoors = DA.is_outdoors(loc)
        weather = getattr(loc.db, "weather", "clear") if loc else "clear"
        cloud = getattr(loc.db, "druid_cloud", None) if loc else None
        wet = tracking.is_wet(loc)
        _practice(char, key)
        char.msg("Weather sense: %s, sky %s, active cloud %s, scent washout %s." % (
            "outdoors" if outdoors else "indoors",
            weather,
            cloud.get("type") if isinstance(cloud, dict) else "none",
            "fast (wet)" if wet else "normal",
        ))
        return True

    # Ritual of creation (Chanter of Deep Earth)
    if key == "ritual of creation":
        rem = _cd_left(char, "druid_ritual_creation")
        if rem > 0:
            char.msg("Deep earth needs %d seconds before another ritual of creation." % max(1, int(round(rem))))
            return True
        st = DA._adept_state(char)
        st["charge"] = min(st.get("cap", 100), int(st.get("charge", 0)) + 25)
        DA._save_crystal(char, st)
        _cd_set(char, "druid_ritual_creation", 45.0)
        _practice(char, key)
        char.msg("%s\nDeep earth floods your focus crystal (+25 charge, now %d)." % (_pick(WILD_LINES), st["charge"]))
        return True

    # Shapeshifter & Beast skills
    if key == "form preference":
        t = target_text.strip().lower()
        if not t:
            cur = getattr(char.db, "druid_preferred_form", None) or "none"
            char.msg("Preferred form: %s. Usage: use form preference <wolf|cat|falcon|bear|tiger|eagle|dragon>" % cur)
            return True
        form = DA.normalize_form(t)
        if not form:
            char.msg("Unknown form '%s'." % t)
            return True
        char.db.druid_preferred_form = form
        _practice(char, key)
        char.msg("Preferred quick-shift form set to %s." % DA.FORMS[form]["name"])
        return True
    if key == "dragon breath":
        _practice(char, key)
        char.msg(DA.dragon_breath(char, target_text))
        return True
    if key == "migrate":
        from world import room_lock
        ok, lock_msg = room_lock.can_recall_out(char, char.location)
        if not ok:
            char.msg(lock_msg)
            return True
        if combat.in_combat(char):
            char.msg("You cannot take wing mid-fight.")
            return True
        anchor = char.db.druid_memorized_room or char.db.druid_personal_tree or char.db.druid_root_anchor
        if not anchor:
            char.msg("No migration destination set. Use 'use memorize location' or 'cast grow personal tree' first.")
            return True
        found = search_object("#%d" % int(anchor[0]))
        if found:
            char.move_to(found[0], quiet=True)
            _practice(char, key)
            char.msg("Wide wings beat once. You descend onto %s." % found[0].key)
        else:
            char.msg("Your migration roost is gone.")
        return True

    # Companion & Animal Tamer / Healer / Trainer skills
    if key == "recall animal":
        comps = DA.companions(char)
        if not comps:
            char.msg("You have no active companions to recall.")
            return True
        for c in comps:
            if char.location and c.location != char.location:
                c.move_to(char.location, quiet=True)
        _practice(char, key)
        char.msg("You whistle low. %s trot to your side." % ", ".join(c.key for c in comps))
        return True
    if key in ("animal empathy", "calm beasts", "contest of wills"):
        mob = DA.find_monster(char, target_text)
        _practice(char, key)
        if mob is None:
            comps = DA.companions(char)
            if comps:
                char.msg("Your companions seem steady: %s." % ", ".join("%s (%s HP)" % (c.key, c.db.hp) for c in comps))
            else:
                char.msg("There is no creature here to test your %s on." % key)
            return True
        mob.db.druid_weakened_until = time.time() + 45
        _add_buff(char, "druid_calm_edge", key.title(), 45, {"taken_mult": 0.85})
        char.msg("You lock eyes with %s. Its posture drops, taking the bite out of its next blows." % DA._monster_name(mob))
        return True
    if key == "diagnose animal":
        mob = DA.find_monster(char, target_text)
        comps = DA.companions(char)
        _practice(char, key)
        target = mob or (comps[0] if comps else None)
        if target is None:
            char.msg("Diagnose which beast or companion?")
            return True
        hp = int(getattr(target.db, "hp", 0) or 0)
        mx = int(getattr(target.db, "max_hp", hp or 1) or 1)
        traits = list(getattr(target.db, "trained_traits", None) or [])
        char.msg("Diagnosis for %s: %d/%d HP, level %s, traits: %s." % (
            DA._monster_name(target), hp, mx, getattr(target.db, "level", 1),
            ", ".join(traits) if traits else "none"))
        return True
    if key == "groom":
        comps = DA.companions(char)
        _practice(char, key)
        if comps:
            c = comps[0]
            mx = int(c.db.max_hp or 50)
            c.db.hp = min(mx, int(c.db.hp or 0) + 25)
            c.db.loyalty = min(100, int(getattr(c.db, "loyalty", 60) or 60) + 10)
            char.msg("You comb burrs from %s's coat (+25 HP, loyalty %d)." % (c.key, c.db.loyalty))
        else:
            combat.ensure_player_stats(char)
            mx = int(char.db.max_hp or 1)
            char.db.hp = min(mx, int(char.db.hp or 0) + 15)
            char.msg("You tend your own scrapes and dust yourself off (+15 HP).")
        return True
    if key == "animal training":
        comps = DA.companions(char)
        if not comps:
            char.msg("Call a companion first before training it.")
            return True
        c = comps[0]
        c.db.trained_bonus = min(0.50, float(getattr(c.db, "trained_bonus", 0.0) or 0.0) + 0.08)
        _practice(char, key)
        char.msg("You drill %s through sharp feints (combat bonus now +%d%%)." % (
            c.key, int(round(c.db.trained_bonus * 100))))
        return True
    if key.startswith("teach "):
        trait = key[6:].strip()
        comps = DA.companions(char)
        if not comps:
            char.msg("Call a companion first to teach it %s." % trait)
            return True
        c = comps[0]
        traits = list(getattr(c.db, "trained_traits", None) or [])
        if trait not in traits:
            traits.append(trait)
        c.db.trained_traits = traits
        _practice(char, key)
        char.msg("You drill %s in %s. Known specialties: %s." % (c.key, trait, ", ".join(traits)))
        return True

    # Combat fury / haste / weapon-shield prep / spiritual transfer / navigation
    if key in ("call of nature", "bestial speed", "call of the wild", "avenging fury"):
        _practice(char, key)
        bonus = 1.15 + _mastery(char, key) * 0.0015
        _add_buff(char, "druid_" + key.replace(" ", "_"), key.title(), 120, {"dmg_mult": bonus})
        char.msg("%s\n%s surges through you (+%d%% damage for 2 minutes)." % (
            _pick(WILD_LINES), key.capitalize(), int(round((bonus - 1.0) * 100))))
        return True
    if key == "spiritual transfer":
        combat.ensure_player_stats(char)
        hp = int(char.db.hp or 1)
        if hp <= 15:
            char.msg("You have too little health left for spiritual transfer.")
            return True
        shift_amt = min(20, max(8, int(hp * 0.15)))
        char.db.hp = hp - shift_amt
        char.db.sp = min(int(char.db.max_sp or 10), int(char.db.sp or 0) + shift_amt)
        _practice(char, key)
        char.msg("You trade %d HP for %d SP. The grove calls it an even swap." % (shift_amt, shift_amt))
        return True
    if key == "memorize location":
        if char.location is None:
            char.msg("There is nowhere here to memorize.")
            return True
        char.db.druid_memorized_room = (char.location.id, char.location.key)
        _practice(char, key)
        char.msg("You fix the landmarks of %s firmly in memory." % char.location.key)
        return True
    if key == "pathfinding":
        _practice(char, key)
        mem = char.db.druid_memorized_room
        exits = [e.key for e in (char.location.exits if char.location else [])]
        if mem:
            char.msg("Pathfinding notes exits (%s) and keeps your bearing toward %s." % (
                ", ".join(exits) or "none", mem[1]))
        else:
            char.msg("Pathfinding reads open trails: %s." % (", ".join(exits) or "none"))
        return True
    if key == "prepare weapon":
        _practice(char, key)
        dp = _mastery(char, "deadly preparations")
        mult = 1.10 + dp * 0.0012
        _add_buff(char, "druid_prep_weapon", "Prepared Weapon", 300, {"dmg_mult": mult})
        char.msg("You dress the edge with resin and grit (+%d%% weapon damage for 5 minutes)." % (
            int(round((mult - 1.0) * 100))))
        return True
    if key == "prepare shield":
        _practice(char, key)
        dp = _mastery(char, "deadly preparations")
        mult = max(0.80, 0.90 - dp * 0.001)
        _add_buff(char, "druid_prep_shield", "Prepared Shield", 300, {"taken_mult": mult})
        char.msg("You tighten bindings and oil the face of your shield (-%d%% damage taken for 5 minutes)." % (
            int(round((1.0 - mult) * 100))))
        return True
    if key == "neutralize weapon":
        _practice(char, key)
        mob = DA.find_monster(char, target_text)
        if mob is not None:
            _add_buff(char, "druid_neutralized", "Neutralized Foe", 60, {"taken_mult": 0.86})
            char.msg("You knock %s's weapon out of line, dulling its next minute of attacks." % DA._monster_name(mob))
        else:
            char.msg(DA.release_spirits(char))
        return True

    return False


# ------------------------------------------------------------------ passive combat hooks
def passive_outgoing_mult(char, target=None):
    """Aggregate Druid family passives and timed buffs for outgoing damage."""
    from world import druid_arts as DA
    mult = 1.0
    form = DA.current_form(char)
    if form:
        fam = DA.FORMS[form]["family"]
        for sk, scale in (
            ("shapeshifting lore", 0.0008),
            ("tooth and nail", 0.0008),
            ("natural coordination", 0.0007),
            ("natural brutality", 0.0010),
            ("natural instincts", 0.0006),
            ("unnatural brutality", 0.0012),
            ("unnatural coordination", 0.0010),
            ("unnatural instincts", 0.0008),
            ("%s lore" % fam, 0.0010),
        ):
            m = _mastery(char, sk)
            if m > 0:
                mult += m * scale
        if form == "dragon":
            for sk, scale in (("draconian lore", 0.0012), ("dragon weapons", 0.0012), ("legendary prowess", 0.0015)):
                m = _mastery(char, sk)
                if m > 0:
                    mult += m * scale

    # Outdoor / woodland passives
    if DA.is_outdoors(getattr(char, "location", None)):
        for sk, scale in (("commune with nature", 0.0006), ("harmony with nature", 0.0008), ("spiritual power", 0.0007)):
            m = _mastery(char, sk)
            if m > 0:
                mult += m * scale

    # Active timed buffs
    active = dict(getattr(char.db, "druid_buffs", None) or {})
    now = time.time()
    for _bkey, rec in active.items():
        if float(rec.get("expires", 0)) > now:
            mult *= float(rec.get("dmg_mult", 1.0))

    return min(2.25, mult)


def passive_incoming_mult(char):
    """Aggregate Druid family passives and timed buffs for incoming damage."""
    from world import druid_arts as DA
    mult = 1.0
    form = DA.current_form(char)
    if form:
        for sk, scale in (
            ("natural toughness", 0.0008),
            ("natural agility", 0.0006),
            ("unnatural toughness", 0.0010),
            ("unnatural agility", 0.0008),
            ("dragon hide", 0.0012 if form == "dragon" else 0.0),
        ):
            if scale > 0:
                m = _mastery(char, sk)
                if m > 0:
                    mult -= m * scale

    for sk, scale in (("survival reflexes", 0.0006), ("intuitive awareness", 0.0005), ("survival lore", 0.0005)):
        m = _mastery(char, sk)
        if m > 0:
            mult -= m * scale

    active = dict(getattr(char.db, "druid_buffs", None) or {})
    now = time.time()
    for _bkey, rec in active.items():
        if float(rec.get("expires", 0)) > now:
            mult *= float(rec.get("taken_mult", 1.0))

    return max(0.45, mult)


def passive_after_hurt(char):
    """Reflect lightning when Living Lightningrod is active."""
    rec = _get_buff(char, "druid_lightningrod")
    if not rec:
        return
    target = getattr(char.ndb, "combat_target", None)
    if target is not None and int(getattr(target.db, "hp", 0) or 0) > 0:
        shock = int(rec.get("reflect_lightning", 8))
        target.db.hp = max(1, int(target.db.hp) - shock)
        char.msg("Your living lightningrod snaps back at %s for %d shock damage." % (target.key, shock))
