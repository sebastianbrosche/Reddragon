"""
HOLM Heathen skill and spell sweep: Unraveller, Historical dark clerics,
and Coven of Mind (Mystics, Telekinetics, Oneiromancers, Watchers, Talisman Magic).

Extends world.heathen_witch_unraveler without building a parallel guild system.
Uses Evennia native BaseBuff (via TimedMark) and CooldownHandler.
"""

import random
import time

from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

WITCH_GUILD = "Coven of Mind"
UNRAVELER_GUILD = "Inquisitor of Dusk"

TALISMAN_CAP = 100

# ------------------------------------------------------------------ prose pools (20+ lines, no dashes, no color)
TORTURE_LINES = (
    "You work with the patience of a clerk.",
    "The pain arrives on schedule and signs the ledger.",
    "Nothing theatrical. Just steady, methodical harm.",
    "Your target discovers several nerves it had forgotten.",
    "The Inquisition calls this a clarifying question.",
    "A dull snap answers your quiet focus.",
    "You apply pressure until the posture changes.",
    "This would be faster if it cooperated. It never does.",
    "A neat, unhurried ruin settles into the flesh.",
    "You measure the flinch and adjust accordingly.",
    "Mercy is a different department, down the hall.",
    "The brand catches with a dry hiss.",
    "Your foe tries to look brave. The effort fails.",
    "Pain is an honest language, if a loud one.",
    "You leave a mark that will outlast the argument.",
    "A sharp intake of breath confirms the reading.",
    "The room grows quieter while you work.",
    "You file the scream under expected outcomes.",
    "Every joint in its body votes for retreat.",
    "A cold, professional cruelty does its job.",
)

PATRON_LINES = (
    "Something dark leans closer to check the offering.",
    "Your patron accepts the tribute without a thank you.",
    "Cold favor settles over your shoulders like damp wool.",
    "The altar is empty, yet the weight is unmistakable.",
    "An old appetite stirs and approves the work.",
    "Darkness answers, mostly because you paid in advance.",
    "The patron's mark warms, then goes sternly cold.",
    "A distant ledger balances itself in your favor.",
    "You feel watched by something with too many opinions.",
    "The offering vanishes faster than is polite.",
    "Power arrives with the faint smell of iron and ash.",
    "Your patron's blessing feels indistinguishable from a threat.",
    "The shadows lengthen by half a pace.",
    "A quiet nod from nowhere steadies your hands.",
    "You are granted just enough strength to stay useful.",
    "The air tastes of old coin and older oaths.",
    "Something beneath the flagstones shifts its weight.",
    "Favor is never free, only deferred.",
    "The dark gift clicks neatly into place.",
    "Your patron is satisfied, for the next ten seconds.",
)

PSYCHIC_LINES = (
    "The air bends a fraction of a finger around your thought.",
    "A quiet pressure folds the room inward.",
    "Your mind reaches out and rearranges the facts.",
    "Something invisible clicks into alignment.",
    "The thought lands before the sound can catch up.",
    "A pale ripple crosses the space between you.",
    "You edit the moment with a dry, clinical will.",
    "The room briefly forgets which way is down.",
    "A thin thread of focus ties the trick together.",
    "Your focus sharpens until the edges hum.",
    "The dream slips cleanly through the waking air.",
    "A soft chime sounds where no bell hangs.",
    "You nudge reality a centimeter to the left.",
    "The talisman answers with a cool, steady hum.",
    "Thought does the heavy lifting while your hands stay clean.",
    "An unseen hinge swings open and shuts again.",
    "Your gaze holds until the air gives way.",
    "The mind remembers what the eyes missed.",
    "A neat seam of force holds its shape.",
    "Silence gathers like frost on glass.",
)


def _pick(pool, rng=None):
    return (rng or random).choice(pool)


def _sk(desc, style="passive", aliases=None):
    return {
        "kind": "skill",
        "origin": "main",
        "style": style,
        "cost": 0,
        "desc": desc,
        "aliases": list(aliases or []),
    }


def _sp(desc, cost, style, low, high, chant, flourish, aliases=None, element="unholy"):
    return {
        "kind": "spell",
        "origin": "main",
        "style": style,
        "cost": cost,
        "low": low,
        "high": high,
        "chant": chant,
        "flourish": flourish,
        "element": element,
        "desc": desc,
        "aliases": list(aliases or []),
    }


def _cd(char):
    return CooldownHandler(char, db_attribute="heathen_sweep_cooldowns")


def _check_cd(char, key, seconds):
    cd = _cd(char)
    left = cd.time_left(key, use_int=True)
    if left and left > 0:
        return False, "You must wait %d more seconds before using %s." % (left, key)
    cd.add(key, seconds)
    return True, ""


# ------------------------------------------------------------------ Unraveller + Historical + Coven sweep definitions
SWEEP_ABILITIES = {
    # ---- Unraveller base missing
    "minor cleric staff": _sp("Conjure a dark ritual staff.", 10, "utility", 0, 0, "baculum obscurum", "A dark staff hardens in your grip.", element="unholy"),
    "arrow of darkness": _sp("Loose a shaft of dark force at a foe.", 9, "attack", 13, 21, "sagitta noctis", "A black shaft leaps from your fingers.", element="unholy"),
    "create food": _sp("Conjure a grim dark ration.", 8, "utility", 0, 0, "panis umbrae", "A plain dark loaf drops into your palm.", element="unholy"),
    "diagnose": _sp("Read a target's wounds, marks and resistances.", 5, "utility", 0, 0, "nosco vulnus", "Every crack in its hide becomes plain.", element="unholy"),
    "unholy essence": _sk("Unholy essence. Deepens unholy spell power."),
    # ---- Harmer
    "inflict harm": _sk("Inflict harm. Extra bite on unholy harm spells."),
    "unholy prayer": _sp("A dark prayer that sharpens spell damage.", 12, "buff", 0, 0, "prex impia", "A cold hush steadies your malice.", element="unholy"),
    "protection from good": _sp("Ward yourself against righteous blows.", 12, "ward", 0, 0, "scutum contra bonum", "A film of spite coats your shoulders.", element="unholy"),
    "unholy shield": _sp("Raise an unholy shield that punishes attackers.", 14, "ward", 0, 0, "clipeus ater", "Dark plates lock around you.", element="unholy"),
    "harm good": _sp("Heavy unholy harm, cruelest against good foes.", 18, "attack", 24, 36, "laedo bonum", "Unholy light tears into the virtuous.", element="unholy"),
    # ---- Magical Torturer
    "magical brand": _sp("Burn a glowing brand into a foe so it takes more damage.", 11, "attack", 12, 18, "stigma ardeo", "A white hot sigil stamps itself on flesh.", element="unholy"),
    "thumb screws": _sk("Apply thumb screws to weaken a foe's attacks.", style="active"),
    "create magical rack": _sp("Conjure a magical rack in the room for torture work.", 14, "utility", 0, 0, "eculeus veni", "Dark timber and iron rise from the floor.", element="unholy"),
    "rack": _sk("Stretch a foe on the rack for heavy damage and stun chance.", style="active"),
    "peel flesh": _sp("Flay a foe with lingering unholy torment.", 16, "attack", 18, 28, "cutis scindo", "A dry tearing sound fills the air.", element="unholy"),
    "interrogation": _sk("Interrogate a foe to expose stats and rattle its nerve.", style="active", aliases=["interrogate"]),
    "images of torture": _sp("Flood every foe's mind with visions of torment.", 20, "aoe", 18, 28, "imagines doloris", "Cruel visions crowd the room.", element="psionic"),
    # ---- Servant of Lloth (Shadow Patron)
    "whisper of the web": _sp("Consult the Shadow Patron's oracle about nearby danger.", 6, "utility", 0, 0, "susurrus telae", "A thin voice answers from the rafters.", aliases=["talk to varya"], element="unholy"),
    "worship of the shadow": _sk("Devotion to the Shadow Patron. Stronger web and soul rites.", aliases=["worship of lloth"]),
    "summon spiders": _sp("Call a swarm of venom spiders across every foe.", 15, "aoe", 16, 24, "araneae venite", "Too many legs spill across the floor.", element="unholy"),
    "evil heart": _sp("Crush a foe's spirit, deadliest against good foes.", 16, "attack", 20, 30, "cor malum", "A black pulse hammers its chest.", element="unholy"),
    "spin web": _sp("Snare a foe in heavy web, slowing and sometimes paralyzing it.", 14, "attack", 9, 14, "texo telam", "Thick grey silk whips outward.", element="unholy"),
    "silken parachute": _sp("Weave a silken ward that softens blows and falls.", 10, "ward", 0, 0, "velum sericum", "Pale silk drapes your shoulders.", element="unholy"),
    "spider bite": _sp("Deliver a venomous shadow bite that leaves the foe vulnerable.", 15, "attack", 18, 28, "morsus araneae", "Dark fangs close on empty air and draw blood.", element="unholy"),
    "sacrifice to the shadow": _sp("Offer a corpse or soul to the Shadow Patron for power.", 8, "utility", 0, 0, "sacrificium umbrae", "The shadow drinks and pays back.", aliases=["sacrifice to lloth"], element="unholy"),
    "appoint shadow acolyte": _sp("Mark an ally or yourself as an acolyte of the Shadow.", 12, "buff", 0, 0, "acolythus umbrae", "A quiet web mark settles on the brow.", aliases=["appoint acolyte of lloth"], element="unholy"),
    "feel web": _sp("Sense movement along the web in adjacent rooms.", 8, "utility", 0, 0, "sentio telam", "Every nearby footstep tugs at your fingers.", element="unholy"),
    "avatar of the shadow": _sp("Take on the Shadow Patron's dread aspect.", 28, "buff", 0, 0, "forma umbrae", "Eight cold eyes open behind your own.", aliases=["avatar of lloth"], element="unholy"),
    # ---- Servant of Mordulak (Iron Patron)
    "worship of iron": _sk("Devotion to the Iron Patron. Stronger blood rites.", aliases=["worship of mordulak"]),
    "summon leech": _sp("Call a dark leech that drains life into your vessel.", 13, "drain", 14, 22, "hirudo veni", "A pale leech latches onto the target.", element="unholy"),
    "sacrifice to iron": _sp("Offer blood or a corpse to the Iron Patron.", 8, "utility", 0, 0, "sacrificium ferri", "Iron drinks blood and returns strength.", aliases=["sacrifice to mordulak"], element="unholy"),
    "blood fire": _sp("Ignite stored blood into a searing strike.", 16, "attack", 22, 34, "ignis sanguinis", "Red fire climbs your forearm.", element="unholy"),
    "massive scab": _sp("Harden a thick crust of iron blood over your skin.", 14, "ward", 0, 0, "crusta ferri", "Your skin sets like hammered crust.", element="unholy"),
    "cloud of blood": _sp("Fill the room with a stinging cloud of boiling blood.", 20, "aoe", 20, 30, "nubes sanguinis", "Crimson mist rolls across the room.", element="unholy"),
    "intimidation": _sk("Intimidate a foe so it strikes with less nerve.", style="active", aliases=["intimidate"]),
    "appoint iron acolyte": _sp("Mark an ally or yourself as an acolyte of Iron.", 12, "buff", 0, 0, "acolythus ferri", "An iron smear seals the oath.", aliases=["appoint acolyte of mordulak"], element="unholy"),
    "willing convert": _sp("Break a dark foe's will and siphon its strength.", 17, "drain", 18, 28, "conversus volens", "Its knees dip before it understands why.", element="unholy"),
    "avatar of iron": _sp("Take on the Iron Patron's bloody aspect.", 28, "buff", 0, 0, "forma ferri", "Your pulse slows to the beat of a hammer.", aliases=["avatar of mordulak"], element="unholy"),
    # ---- Servant of Shirija (Ash Patron)
    "worship of ash": _sk("Devotion to the Ash Patron. Stronger soul rites.", aliases=["worship of shirija"]),
    "summon undead": _sp("Call an ash shade to strike and chill a foe.", 16, "attack", 20, 30, "umbra mortua", "A grey shade lunges out of the dust.", element="unholy"),
    "sacrifice to ash": _sp("Offer a corpse or soul to the Ash Patron.", 8, "utility", 0, 0, "sacrificium cineris", "Ash rises where the offering stood.", aliases=["sacrifice to shirija"], element="unholy"),
    "stench of death": _sp("Choke every foe in the room with grave miasma.", 18, "aoe", 16, 26, "foetor mortis", "A cold grave wind rolls over the room.", element="unholy"),
    "exchange soul": _sp("Trade a stored soul for a surge of spell points.", 4, "utility", 0, 0, "muto animam", "A trapped wisp burns clean into focus.", element="unholy"),
    "appoint ash acolyte": _sp("Mark an ally or yourself as an acolyte of Ash.", 12, "buff", 0, 0, "acolythus cineris", "A grey thumbprint settles on the forehead.", aliases=["appoint acolyte of shirija"], element="unholy"),
    "corpse speech": _sp("Question a corpse in the room for insight.", 6, "utility", 0, 0, "vox cadaveris", "Dry lips part and whisper one last fact.", element="unholy"),
    "avatar of ash": _sp("Take on the Ash Patron's pale aspect.", 28, "buff", 0, 0, "forma cineris", "Frost and grey dust halo your cloak.", aliases=["avatar of shirija"], element="unholy"),
    # ---- Servant of Talakh (Ruin Patron)
    "worship of ruin": _sk("Devotion to the Ruin Patron. Stronger brutal rites.", aliases=["worship of talakh"]),
    "summon lizard": _sp("Call a scaled ruin beast to slam and stun a foe.", 15, "attack", 16, 26, "lacerta ruinae", "Heavy scales erupt from the shadow.", element="unholy"),
    "taunt": _sk("Taunt a foe to draw its fury and expose its guard.", style="active"),
    "sacrifice to ruin": _sk("Offer a fallen foe to the Ruin Patron for battle fury.", style="active", aliases=["sacrifice to talakh"]),
    "plague of stones": _sp("Pelt every foe in the room with jagged falling stones.", 22, "aoe", 22, 34, "plaga lapidum", "Sharp stones rain from nowhere.", element="unholy"),
    "fist of ruin": _sp("Crush a foe under an unseen iron fist with stun chance.", 20, "attack", 26, 38, "pugnus ruinae", "The air condenses into a brutal fist.", aliases=["fist of talakh"], element="unholy"),
    "appoint ruin acolyte": _sp("Mark an ally or yourself as an acolyte of Ruin.", 12, "buff", 0, 0, "acolythus ruinae", "A jagged brand marks the wrist.", aliases=["appoint acolyte of talakh"], element="unholy"),
    "avatar of ruin": _sp("Take on the Ruin Patron's shattering aspect.", 28, "buff", 0, 0, "forma ruinae", "The floor groans under your sudden weight.", aliases=["avatar of talakh"], element="unholy"),
    # ---- Omicron High Priests (shared rituals + 4 patron true beliefs)
    "true belief of iron": _sk("Unshakable iron dogma. Deepens high-priest rituals.", aliases=["true belief in mordulak"]),
    "true belief of ash": _sk("Unshakable ash dogma. Deepens high-priest rituals.", aliases=["true belief in shirija"]),
    "true belief of shadow": _sk("Unshakable shadow dogma. Deepens high-priest rituals.", aliases=["true belief in lloth"]),
    "true belief of ruin": _sk("Unshakable ruin dogma. Deepens high-priest rituals.", aliases=["true belief in talakh"]),
    "ritual circle lore": _sk("Ritual circle lore. Stronger and longer circles."),
    "philosophy": _sk("Dark philosophy. Steadier focus and lower ritual costs."),
    "draw ritual circle": _sk("Inscribe a ritual circle in the room to empower rituals.", style="active"),
    "ritual of protection": _sp("Shield yourself and allies with a high-priest ward.", 18, "ward", 0, 0, "ritus tutelae", "A pale ring of sigils lifts from the floor.", element="unholy"),
    "ritual of death": _sp("Unleash a room-wide wave of grave ruin.", 26, "aoe", 30, 44, "ritus mortis", "The air goes thin and bitterly cold.", element="unholy"),
    "ritual of torture": _sp("Subject a foe to prolonged ritual agony.", 22, "attack", 26, 38, "ritus tormenti", "Invisible hooks tighten around the target.", element="unholy"),
    "coming of age": _sp("Anoint yourself and allies with dark maturity and power.", 18, "buff", 0, 0, "ritus aetatis", "A solemn weight settles over the faithful.", element="unholy"),
    "ritual of draining": _sp("Drain life from every foe in the room.", 24, "aoe", 22, 32, "ritus haustus", "Red threads pull from every throat.", element="unholy"),
    "ritual of binding": _sp("Bind a foe in dark chains, paralyzing for 1 to 3 rounds.", 20, "attack", 14, 22, "ritus vinculi", "Black links snap shut around its limbs.", element="unholy"),
    "ritual of incarnation": _sp("Channel your patron directly into mortal flesh.", 32, "buff", 0, 0, "ritus incarnationis", "Your shadow stands a head taller than you.", element="unholy"),
    "will of the gods": _sp("Bring down your patron's full verdict on a foe.", 34, "attack", 36, 52, "voluntas deorum", "The ceiling seems to vanish into dark sky.", element="unholy"),
    # ---- Historical Dark Worshipper / Evil Priest
    "prayer of trickery": _sk("Old prayer of trickery. Sharpens dark cunning.", style="active", aliases=["prayer to loke"]),
    "prayer of rot": _sk("Old prayer of rot. Deepens blight and decay.", style="active", aliases=["prayer to grithmal"]),
    "prayer of slaughter": _sk("Old prayer of slaughter. Feeds battle cruelty.", style="active", aliases=["prayer to kali"]),
    "prayer of iron": _sk("Old prayer of iron. Hardens blood rites.", style="active", aliases=["prayer to mordulak"]),
    "prayer of the abyss": _sk("Old prayer of the abyss. Deepens capstone unholy power.", style="active", aliases=["prayer to morgoth"]),
    "blood spray": _sp("Spray boiling blood across every foe in the room.", 16, "aoe", 17, 27, "imber sanguinis", "A fan of hot crimson sweeps the room.", element="unholy"),
    "sacrifice corpse": _sk("Sacrifice a corpse for HP, SP and vessel blood.", style="active"),
    "blood restoration": _sp("Mend yourself and allies using stored blood.", 14, "heal", 0, 0, "restauro sanguine", "Warm crimson knits torn skin.", element="unholy"),
    "join hands": _sk("Join hands with allies in the room to amplify rituals.", style="active"),
    "life leech": _sp("Leech vitality from a foe to mend your wounds.", 16, "drain", 20, 30, "sugo vitam", "Its color drains straight into your palms.", element="unholy"),
    "blood storm": _sp("Summon a raging storm of blood over every foe.", 26, "aoe", 28, 42, "tempestas sanguinis", "The air turns red and violent.", element="unholy"),
    "blood magic": _sk("Blood magic. Deeper blood damage and lower vessel cost."),
    "unholy sacrifice": _sp("Spend your own vitality or blood for a devastating blast.", 20, "attack", 34, 48, "sacrificium impium", "You pay in red and collect with interest.", element="unholy"),
    # ---- Coven of Mind: Mystics
    "mastery of the realm": _sk("Mastery of the realm. Deeper mystic and astral power."),
    "astral walk": _sp("Step sideways through the astral back to safety.", 18, "utility", 0, 0, "ambulo astra", "The floor dissolves into pale starlight.", element="psionic"),
    "deflect": _sp("Raise a psychic ward that deflects incoming blows.", 14, "ward", 0, 0, "deflecto ictum", "A slanted plane of thought hums before you.", element="psionic"),
    "psychic manipulation": _sp("Twist a foe's mind so it takes heavier spell damage.", 16, "attack", 12, 18, "flecto mentem", "You rearrange its instincts against it.", element="psionic"),
    # ---- Coven of Mind: Telekinetics
    "psychic gaze": _sp("Strike a foe with a focused gaze and read its state.", 10, "attack", 13, 21, "intuitus mentis", "Your stare lands like a thrown stone.", element="psionic"),
    "assess person": _sp("Inspect a creature's health, alignment and active marks.", 5, "utility", 0, 0, "aestimo personam", "You weigh them in one quiet glance.", element="psionic"),
    "mental eye": _sp("Send your mind's eye into adjacent rooms to scout.", 8, "utility", 0, 0, "oculus mentis", "Your sight slips cleanly under the doorway.", element="psionic"),
    "levitate": _sp("Float a hand's breadth above the ground.", 10, "ward", 0, 0, "levito", "Your boots lose interest in the floor.", element="psionic"),
    "mastery of the mind": _sk("Mastery of the mind. Deeper telekinetic and psychic power."),
    # ---- Coven of Mind: Oneiromancers
    "dream of wellsprings": _sp("Share a dream of clear springs that restores spell points.", 8, "buff", 0, 0, "somnium fontis", "Cool water murmurs behind closed eyes.", element="psionic"),
    "sleep trance": _sk("Enter a deep restorative trance out of combat.", style="active"),
    "dreamweaving lore": _sk("Dreamweaving lore. Stronger dreams and nightmares."),
    "dream of faeries": _sp("Weave a bright dream that sharpens offense and dodge.", 14, "buff", 0, 0, "somnium fatae", "A nimble, mischievous rhythm lifts your step.", element="psionic"),
    # ---- Coven of Mind: Watchers of the Night
    "lore of the watchers": _sk("Lore of the watchers. Deeper nightmare damage and debuffs."),
    # ---- Coven of Mind: Talisman Magic
    "create etheral talisman": _sp("Shape an ethereal talisman to store psychic charge.", 10, "utility", 0, 0, "talisman veni", "A pale glass sigil settles on a cord.", aliases=["create ethereal talisman"], element="psionic"),
    "charge talisman": _sk("Bank spell points into your ethereal talisman out of combat.", style="active"),
    "synergy": _sp("Harmonize mind, talisman and coven for stronger spells.", 14, "buff", 0, 0, "synergia mentis", "Every focus you carry hums on one note.", element="psionic"),
    "astral projection": _sp("Project your senses outward while warding your body.", 14, "ward", 0, 0, "proiectio astralis", "A pale twin steps one pace ahead of you.", element="psionic"),
    "spontaneous combustion": _sp("Ignite a foe from within by sheer psychic focus.", 20, "attack", 24, 36, "combustio mentis", "Heat blooms inside its ribs.", element="psionic"),
    "etheral shield": _sp("Raise a shimmering ethereal shield around yourself.", 16, "ward", 0, 0, "scutum aethereum", "Translucent panes fold around your stance.", aliases=["ethereal shield"], element="psionic"),
    "talisman ceremonies": _sk("Talisman ceremonies. Bigger talisman bank and stronger casts."),
    "mind vortex": _sp("Tear open a psychic vortex across every foe in the room.", 26, "aoe", 26, 40, "vortex mentis", "Thoughts spiral inward and snap.", element="psionic"),
    "soul steal": _sp("Rip life and focus from a foe into yourself and your talisman.", 24, "drain", 28, 42, "rapio animam", "A bright thread tears loose and flows to you.", element="psionic"),
}

# Unlock additions in IoM listed order for Coven of Mind (gl 1..20)
COVEN_SWEEP_PLAN = [
    ("psychic gaze", 2),
    ("mastery of the realm", 5),
    ("assess person", 6),
    ("mental eye", 7),
    ("astral walk", 8),
    ("dream of wellsprings", 9),
    ("sleep trance", 9),
    ("dreamweaving lore", 10),
    ("levitate", 10),
    ("deflect", 11),
    ("mastery of the mind", 11),
    ("psychic manipulation", 12),
    ("dream of faeries", 13),
    ("lore of the watchers", 14),
    ("create etheral talisman", 15),
    ("charge talisman", 15),
    ("synergy", 16),
    ("astral projection", 16),
    ("spontaneous combustion", 17),
    ("etheral shield", 18),
    ("talisman ceremonies", 18),
    ("mind vortex", 19),
    ("soul steal", 20),
]

# Unlock additions in IoM listed order for Inquisitor of Dusk (Unraveller + Historical, gl 1..20)
UNRAVELER_SWEEP_PLAN = [
    ("minor cleric staff", 6),
    ("arrow of darkness", 7),
    ("inflict harm", 8),
    ("unholy prayer", 8),
    ("protection from good", 9),
    ("unholy shield", 10),
    ("harm good", 11),
    ("create food", 11),
    ("diagnose", 11),
    ("magical brand", 12),
    ("thumb screws", 12),
    ("create magical rack", 12),
    ("rack", 13),
    ("peel flesh", 13),
    ("interrogation", 13),
    ("images of torture", 14),
    ("unholy essence", 14),
    # Historical Dark Worshipper / Evil Priest
    ("prayer of trickery", 14),
    ("blood spray", 14),
    ("prayer of rot", 15),
    ("sacrifice corpse", 15),
    ("prayer of slaughter", 15),
    ("blood restoration", 15),
    ("join hands", 15),
    ("life leech", 16),
    ("prayer of iron", 16),
    ("blood storm", 16),
    ("blood magic", 16),
    ("unholy sacrifice", 17),
    ("prayer of the abyss", 17),
    # Four Servants (Lloth/Shadow, Mordulak/Iron, Shirija/Ash, Talakh/Ruin)
    ("whisper of the web", 15),
    ("worship of the shadow", 15),
    ("worship of iron", 15),
    ("worship of ash", 15),
    ("worship of ruin", 15),
    ("summon spiders", 15),
    ("summon leech", 15),
    ("summon undead", 15),
    ("summon lizard", 15),
    ("evil heart", 16),
    ("sacrifice to iron", 16),
    ("taunt", 16),
    ("spin web", 16),
    ("blood fire", 16),
    ("silken parachute", 16),
    ("massive scab", 17),
    ("sacrifice to ash", 17),
    ("spider bite", 17),
    ("cloud of blood", 17),
    ("stench of death", 17),
    ("sacrifice to ruin", 17),
    ("sacrifice to the shadow", 17),
    ("intimidation", 17),
    ("exchange soul", 18),
    ("plague of stones", 18),
    ("appoint shadow acolyte", 18),
    ("appoint iron acolyte", 18),
    ("appoint ash acolyte", 18),
    ("fist of ruin", 18),
    ("feel web", 18),
    ("willing convert", 18),
    ("corpse speech", 18),
    ("appoint ruin acolyte", 18),
    ("avatar of the shadow", 19),
    ("avatar of iron", 19),
    ("avatar of ash", 19),
    ("avatar of ruin", 19),
    # Omicron High Priests (shared rituals + true belief)
    ("true belief of iron", 19),
    ("true belief of ash", 19),
    ("true belief of shadow", 19),
    ("true belief of ruin", 19),
    ("ritual circle lore", 19),
    ("ritual of protection", 19),
    ("ritual of death", 19),
    ("philosophy", 19),
    ("ritual of torture", 19),
    ("draw ritual circle", 19),
    ("coming of age", 20),
    ("ritual of draining", 20),
    ("ritual of binding", 20),
    ("ritual of incarnation", 20),
    ("will of the gods", 20),
]


def register_into(guilds_mod):
    for key, spec in SWEEP_ABILITIES.items():
        if key not in guilds_mod.ALL_ABILITIES:
            guilds_mod.ALL_ABILITIES[key] = dict(spec)
        if key not in guilds_mod.ALL_ABILITY_ORDER:
            guilds_mod.ALL_ABILITY_ORDER.append(key)
        for al in spec.get("aliases", []):
            guilds_mod.ABILITY_ALIASES.setdefault(al.lower(), key)
    for guild, plan in ((WITCH_GUILD, COVEN_SWEEP_PLAN), (UNRAVELER_GUILD, UNRAVELER_SWEEP_PLAN)):
        gdata = guilds_mod.GUILDS.get(guild)
        if not gdata:
            continue
        skills = gdata.setdefault("skills", [])
        for ab, _lvl in plan:
            if ab not in skills:
                skills.append(ab)


# ------------------------------------------------------------------ Talisman helpers
def talisman_charge(char):
    return max(0, int(getattr(char.db, "coven_talisman_charge", 0) or 0))


def talisman_cap(char):
    from world import heathen_witch_unraveler as HWU

    cap = TALISMAN_CAP
    if HWU.knows(char, "talisman ceremonies"):
        cap += int(25 * (0.5 + 0.5 * HWU.mastery(char, "talisman ceremonies") / 100.0))
    return cap


def charge_talisman(char, amount=None):
    from world import combat, heathen_witch_unraveler as HWU

    if not HWU.knows(char, "charge talisman") and not HWU.knows(char, "create etheral talisman"):
        return False, "You have not learned how to charge a talisman."
    if not getattr(char.db, "coven_talisman", False):
        return False, "You carry no ethereal talisman. Cast create etheral talisman first."
    if combat.in_combat(char):
        return False, "You cannot charge a talisman while fighting."
    sp = HWU._sp(char)
    if sp < 5:
        return False, "You need at least 5 spell points to charge the talisman."
    cap = talisman_cap(char)
    cur = talisman_charge(char)
    room = cap - cur
    if room <= 0:
        return False, "Your ethereal talisman is already full (%d/%d)." % (cur, cap)
    want = int(amount) if amount is not None else min(sp // 2 or sp, room)
    want = max(1, min(want, sp, room))
    HWU._spend_sp(char, want)
    char.db.coven_talisman_charge = cur + want
    return True, "%s Talisman charge: %d/%d." % (_pick(PSYCHIC_LINES), cur + want, cap)


def _take_talisman(char, amount):
    cur = talisman_charge(char)
    if cur < amount:
        return False
    char.db.coven_talisman_charge = cur - amount
    return True


# ------------------------------------------------------------------ Ritual circle & passive multipliers
def in_ritual_circle(char):
    loc = getattr(char, "location", None)
    if loc is None:
        return False
    until = float(getattr(loc.db, "ritual_circle_until", 0) or 0)
    return until > time.time()


def _party_members_here(char):
    loc = getattr(char, "location", None)
    out = [char]
    if loc is None:
        return out
    try:
        from world import party_system
        p = party_system.get_party(char)
        if p:
            for m in p.get("members", []):
                if m is not char and getattr(m, "location", None) == loc:
                    out.append(m)
    except Exception:
        pass
    return out


def sweep_power_mult(char, key):
    """Extra passive + buff multiplier from sweep skills and marks."""
    from world import heathen_witch_unraveler as HWU

    mult = 1.0
    spec = SWEEP_ABILITIES.get(key) or HWU.NEW_ABILITIES.get(key) or {}
    elem = spec.get("element", "")
    if elem == "unholy":
        if HWU.knows(char, "unholy essence"):
            mult += 0.12 * HWU.mastery(char, "unholy essence") / 100.0
        if HWU.knows(char, "inflict harm") and ("harm" in key or "wound" in key or "scar" in key):
            mult += 0.10 * HWU.mastery(char, "inflict harm") / 100.0
        if HWU.knows(char, "blood magic") and "blood" in key:
            mult += 0.12 * HWU.mastery(char, "blood magic") / 100.0
    if elem == "psionic":
        if HWU.knows(char, "mastery of the realm"):
            mult += 0.10 * HWU.mastery(char, "mastery of the realm") / 100.0
        if HWU.knows(char, "mastery of the mind"):
            mult += 0.12 * HWU.mastery(char, "mastery of the mind") / 100.0
        if "nightmare" in key and HWU.knows(char, "lore of the watchers"):
            mult += 0.15 * HWU.mastery(char, "lore of the watchers") / 100.0
        if ("dream" in key or "nightmare" in key) and HWU.knows(char, "dreamweaving lore"):
            mult += 0.12 * HWU.mastery(char, "dreamweaving lore") / 100.0
    # Active self buffs
    for mkey, bonus in (
        ("unholy_prayer", 0.12),
        ("patron_favor_buff", 0.12),
        ("patron_avatar", 0.28),
        ("ritual_incarnation", 0.32),
        ("coming_of_age", 0.15),
        ("synergy", 0.18),
        ("dream_faeries", 0.12),
        ("acolyte", 0.10),
        ("joined_hands", 0.12),
        ("darkness_shroud", 0.08),
        ("prayer_aspect", 0.10),
    ):
        if HWU.get_mark(char, mkey):
            mult += bonus
    if key.startswith("ritual of ") and in_ritual_circle(char):
        mult += 0.25
    return mult


def damage_taken_mult(char):
    """Damage taken multiplier from Heathen wards/shields (lower is better)."""
    from world import heathen_witch_unraveler as HWU

    mult = 1.0
    for mkey, default_dr in (
        ("armor_of_scorn", 0.14),
        ("prot_good", 0.15),
        ("unholy_shield", 0.14),
        ("silken_parachute", 0.12),
        ("massive_scab", 0.18),
        ("patron_avatar", 0.18),
        ("ritual_protection", 0.18),
        ("ritual_incarnation", 0.22),
        ("blood_brotherhood", 0.12),
        ("deflect", 0.16),
        ("levitate", 0.10),
        ("dream_faeries", 0.12),
        ("astral_projection", 0.12),
        ("ethereal_shield", 0.18),
    ):
        m = HWU.get_mark(char, mkey)
        if m:
            mult *= 1.0 - float(m.get("dr", default_dr))
    return max(0.45, mult)


# ------------------------------------------------------------------ Stub fixes for original HWU utilities
def _find_carried_item(char, text):
    want = (text or "").strip().lower()
    items = [o for o in (char.contents or []) if not getattr(o.db, "is_monster", False)]
    if not items:
        return None, "You are not carrying any items."
    if not want:
        return items[0], None
    for obj in items:
        if obj.key.lower() == want or want in obj.key.lower():
            return obj, None
    return None, "You are not carrying '%s'." % text


def _find_online_player(name):
    want = (name or "").strip().lower()
    if not want:
        return None
    for obj in ObjectDB.objects.filter(db_typeclass_path__icontains="characters"):
        if obj.key.lower() == want or want in obj.key.lower():
            return obj
    return None


def _handle_stub_fixes(char, key, spec, target_text):
    """Real implementations replacing earlier flourish-only stubs in HWU."""
    from world import heathen_witch_unraveler as HWU

    if key == "darkness":
        if not HWU._pay(char, key, spec):
            return True
        HWU.set_mark(char, "darkness_shroud", 180)
        if char.location is not None:
            char.location.db.darkness_until = time.time() + 180
        for foe in HWU._monsters(char):
            HWU.set_mark(foe, "darkness_blind", 60, weaken=0.10)
        char.msg("The light thins and gives up. Shadows sharpen your focus and dull nearby foes.")
        return True

    if key == "identify":
        obj, err = _find_carried_item(char, target_text)
        if obj is None:
            char.msg(err)
            return True
        if not HWU._pay(char, key, spec):
            return True
        slot = getattr(obj.db, "slot", None) or getattr(obj.db, "item_type", "misc")
        val = int(getattr(obj.db, "value", 0) or getattr(obj.db, "gold_value", 0) or 0)
        wt = getattr(obj.db, "weight", 1)
        dmg = getattr(obj.db, "damage", None) or getattr(obj.db, "weapon_damage", None)
        arm = getattr(obj.db, "armor", None) or getattr(obj.db, "ac", None)
        parts = ["%s (%s, %s kg, %d gold)" % (obj.key, slot, wt, val)]
        if dmg:
            parts.append("damage %s" % dmg)
        if arm:
            parts.append("armor %s" % arm)
        char.msg("Identify: " + ", ".join(parts) + ".")
        return True

    if key == "floating disc":
        if not HWU._pay(char, key, spec):
            return True
        HWU.set_mark(char, "floating_disc", 300, carry_bonus=50)
        char.db.floating_disc_until = time.time() + 300
        char.msg("A pale disc of force forms at knee height, taking 50 kg off your shoulders.")
        return True

    if key == "psychic container":
        if not HWU._pay(char, key, spec):
            return True
        existing = [o for o in (char.contents or []) if getattr(o.db, "psychic_container", False)]
        if existing:
            char.msg("Your psychic container is already shaped and waiting in your pack.")
            return True
        box = create_object("evennia.objects.objects.DefaultObject", key="psychic container", location=char)
        box.db.psychic_container = True
        box.db.is_container = True
        box.db.weight = 0
        box.db.desc = "A faint, weightless box folded out of stubborn thought."
        char.msg("A faint outline hardens into a weightless psychic container in your pack.")
        return True

    if key in ("transfer object", "psychic transfer"):
        parts = (target_text or "").strip().split()
        if len(parts) < 2:
            char.msg("Usage: cast %s <item> <player>" % key)
            return True
        item_name, dest_name = " ".join(parts[:-1]), parts[-1]
        obj, err = _find_carried_item(char, item_name)
        if obj is None:
            char.msg(err)
            return True
        if key == "transfer object":
            dest = None
            if char.location:
                for cand in char.location.contents:
                    if cand is not char and (cand.key.lower() == dest_name.lower() or dest_name.lower() in cand.key.lower()):
                        dest = cand
                        break
            if dest is None:
                char.msg("No one named '%s' is here." % dest_name)
                return True
        else:
            dest = _find_online_player(dest_name)
            if dest is None or dest is char:
                char.msg("Your mind cannot locate '%s'." % dest_name)
                return True
        if not HWU._pay(char, key, spec):
            return True
        obj.move_to(dest, quiet=True)
        char.msg("You send %s cleanly to %s." % (obj.key, dest.key))
        dest.msg("%s arrives in your hands via %s from %s." % (obj.key, key, char.key))
        return True

    if key == "distant sell":
        obj, err = _find_carried_item(char, target_text)
        if obj is None:
            char.msg(err)
            return True
        if getattr(obj.db, "equipped", False):
            char.msg("Unequip %s before selling it." % obj.key)
            return True
        if not HWU._pay(char, key, spec):
            return True
        base_val = int(getattr(obj.db, "value", 0) or getattr(obj.db, "gold_value", 0) or 10)
        rate = 0.70 + 0.15 * (HWU.mastery(char, key) / 100.0)
        payout = max(1, int(round(base_val * rate)))
        char.db.gold = int(getattr(char.db, "gold", 0) or 0) + payout
        name = obj.key
        obj.delete()
        char.msg("A distant merchant takes %s and counts %d gold into your purse." % (name, payout))
        return True

    if key == "blood brotherhood":
        if not HWU._pay(char, key, spec):
            return True
        allies = _party_members_here(char)
        for member in allies:
            HWU.set_mark(member, "blood_brotherhood", 180, dr=0.12)
        if len(allies) > 1:
            names = ", ".join(m.key for m in allies if m is not char)
            char.msg("A crimson cord binds you in blood brotherhood with %s (-12%% damage taken)." % names)
        else:
            char.msg("You seal a solitary blood brotherhood pact (-12%% damage taken for 3 min).")
        return True

    if key == "armor of scorn":
        if not HWU._pay(char, key, spec):
            return True
        dr = 0.12 + 0.08 * (HWU.mastery(char, key) / 100.0)
        HWU.set_mark(char, "armor_of_scorn", 240, dr=dr)
        char.attributes.add("sanctify_until", time.time() + 240)
        char.msg("Cold scorn hardens around you like armor (-%d%% incoming damage)." % int(round(dr * 100)))
        return True

    return False


# ------------------------------------------------------------------ Active skill commands
def use_active_skill(char, skill_key, target_text=""):
    """Execute an active Heathen skill (torture, taunt, intimidate, ritual circle, etc.)."""
    from world import combat, combat_control, heathen_witch_unraveler as HWU

    if not HWU.knows(char, skill_key):
        return False, "You have not learned %s." % skill_key

    if skill_key == "thumb screws":
        target, err = HWU.find_monster(char, target_text)
        if target is None:
            return False, err
        ok, msg = _check_cd(char, "thumb screws", 12)
        if not ok:
            return False, msg
        dmg = int(HWU.caster_power(char, skill_key, 12) * sweep_power_mult(char, skill_key))
        HWU.deal(char, target, dmg, skill_key)
        HWU.set_mark(target, "thumb_screws", 30, weaken=0.12)
        return True, "%s %s winces and strikes weaker." % (_pick(TORTURE_LINES), HWU._name(target))

    if skill_key == "rack":
        target, err = HWU.find_monster(char, target_text)
        if target is None:
            return False, err
        ok, msg = _check_cd(char, "rack", 18)
        if not ok:
            return False, msg
        has_rack = bool(char.location and any(getattr(o.db, "magical_rack", False) for o in char.location.contents))
        base = 24 if has_rack else 15
        dmg = int(HWU.caster_power(char, skill_key, base) * sweep_power_mult(char, skill_key))
        HWU.deal(char, target, dmg, skill_key)
        HWU.set_mark(target, "racked", 45, vuln=0.15)
        stun_note = ""
        if int(target.db.hp or 0) > 0 and random.random() < (0.35 if has_rack else 0.18):
            combat_control.apply_stun(target, rounds=1, attacker=char)
            stun_note = " It locks up in shock."
        return True, "%s%s" % (_pick(TORTURE_LINES), stun_note)

    if skill_key == "interrogation":
        target, err = HWU.find_monster(char, target_text)
        if target is None:
            return False, err
        ok, msg = _check_cd(char, "interrogation", 10)
        if not ok:
            return False, msg
        HWU.set_mark(target, "shaken", 30, weaken=0.10)
        lvl = int(getattr(target.db, "level", 1) or 1)
        hp = int(getattr(target.db, "hp", 0) or 0)
        mhp = int(getattr(target.db, "max_hp", hp) or hp)
        al = getattr(target.db, "alignment", "unknown")
        return True, "Interrogation of %s: L%d, HP %d/%d, alignment %s. Its nerve slips." % (HWU._name(target), lvl, hp, mhp, al)

    if skill_key == "intimidation":
        target, err = HWU.find_monster(char, target_text)
        if target is None:
            return False, err
        ok, msg = _check_cd(char, "intimidation", 12)
        if not ok:
            return False, msg
        HWU.set_mark(target, "intimidated", 45, weaken=0.15)
        return True, "%s pulls back a half step under your cold stare (-15%% damage)." % HWU._name(target)

    if skill_key == "taunt":
        target, err = HWU.find_monster(char, target_text)
        if target is None:
            return False, err
        ok, msg = _check_cd(char, "taunt", 8)
        if not ok:
            return False, msg
        HWU._engage(char, target)
        target.db.combat_target = char
        HWU.set_mark(target, "taunted", 30, vuln=0.10)
        return True, "You bait %s cleanly. Its guard drops (+10%% damage taken)." % HWU._name(target)

    if skill_key == "sacrifice to ruin":
        ok, msg = _check_cd(char, "sacrifice to ruin", 20)
        if not ok:
            return False, msg
        corpse = HWU._find_corpse(char, target_text)
        if corpse is not None:
            corpse.delete()
        elif HWU.blood(char) >= 10:
            char.db.unraveler_blood = HWU.blood(char) - 10
        else:
            return False, "You need a corpse here or 10 vessel blood to sacrifice to Ruin."
        char.db.unraveler_favor = int(getattr(char.db, "unraveler_favor", 0) or 0) + 12
        HWU.set_mark(char, "patron_favor_buff", 60)
        return True, "%s Ruin fury answers (+12%% damage for 60s)." % _pick(PATRON_LINES)

    if skill_key == "draw ritual circle":
        if char.location is None:
            return False, "There is nowhere to draw a circle."
        ok, msg = _check_cd(char, "draw ritual circle", 30)
        if not ok:
            return False, msg
        dur = 300
        if HWU.knows(char, "ritual circle lore"):
            dur += int(120 * HWU.mastery(char, "ritual circle lore") / 100.0)
        char.location.db.ritual_circle_until = time.time() + dur
        return True, "You scratch a dark ritual circle across the floor (+25%% ritual power for %ds)." % dur

    if skill_key == "sacrifice corpse":
        corpse = HWU._find_corpse(char, target_text)
        if corpse is None:
            return False, "There is no corpse here to sacrifice."
        ok, msg = _check_cd(char, "sacrifice corpse", 8)
        if not ok:
            return False, msg
        corpse.delete()
        mhp = int(getattr(char.db, "max_hp", 100) or 100)
        msp = int(getattr(char.db, "max_sp", 60) or 60)
        char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(10, mhp // 6))
        char.db.sp = min(msp, int(getattr(char.db, "sp", msp) or msp) + max(8, msp // 5))
        char.db.unraveler_blood = min(HWU.VESSEL_CAP, HWU.blood(char) + 10)
        return True, "You sacrifice the corpse. Vitality, focus and blood return to you."

    if skill_key == "join hands":
        ok, msg = _check_cd(char, "join hands", 30)
        if not ok:
            return False, msg
        allies = _party_members_here(char)
        for m in allies:
            HWU.set_mark(m, "joined_hands", 180)
        return True, "Hands lock in a dark ring (%d linked). Ritual power rises." % len(allies)

    if skill_key.startswith("prayer of "):
        ok, msg = _check_cd(char, "dark prayer", 45)
        if not ok:
            return False, msg
        HWU.set_mark(char, "prayer_aspect", 180, aspect=skill_key)
        return True, "%s You recite the %s (+10%% dark power for 3 min)." % (_pick(PATRON_LINES), skill_key)

    if skill_key == "charge talisman":
        amt = int(target_text) if (target_text or "").strip().isdigit() else None
        return charge_talisman(char, amt)

    if skill_key == "sleep trance":
        if combat.in_combat(char):
            return False, "You cannot enter a sleep trance while fighting."
        ok, msg = _check_cd(char, "sleep trance", 15)
        if not ok:
            return False, msg
        char.db.resting = True
        char.db.position = "meditating"
        msp = int(getattr(char.db, "max_sp", 60) or 60)
        mhp = int(getattr(char.db, "max_hp", 100) or 100)
        char.db.sp = min(msp, int(getattr(char.db, "sp", msp) or msp) + max(10, msp // 4))
        char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(10, mhp // 5))
        return True, "You sink into a quiet sleep trance. Health and spell points flood back."

    return False, "Nothing happens."


# ------------------------------------------------------------------ Spell dispatch for all sweep spells
def _scout_adjacent(char):
    loc = getattr(char, "location", None)
    if loc is None:
        return "You sense nothing beyond this place."
    lines = []
    for ex in getattr(loc, "exits", []) or []:
        dest = getattr(ex, "destination", None)
        if dest is None:
            continue
        mobs = [o.key for o in (dest.contents or []) if getattr(o.db, "is_monster", False) and int(o.db.hp or 0) > 0]
        if mobs:
            lines.append("%s -> %s: %s" % (ex.key, dest.key, ", ".join(mobs[:5])))
        else:
            lines.append("%s -> %s: quiet" % (ex.key, dest.key))
    return "\n".join(lines) if lines else "No adjacent passages answer your senses."


def _is_good(target):
    al = str(getattr(target.db, "alignment", "") or "").lower()
    return al in ("good", "holy", "lawful", "righteous")


def _is_evil(target):
    al = str(getattr(target.db, "alignment", "") or "").lower()
    return al in ("evil", "unholy", "dark", "demonic")


def handle_spell(char, key, spec, target_text):
    """Handle all Heathen sweep spells and HWU stub fixes. Returns True if handled."""
    from world import combat, combat_control, heathen_witch_unraveler as HWU

    if _handle_stub_fixes(char, key, spec, target_text):
        return True
    if key not in SWEEP_ABILITIES:
        return False

    # ---- Utility / conjuration / scouting / recall
    if key == "minor cleric staff":
        if not HWU._pay(char, key, spec):
            return True
        staff = create_object("evennia.objects.objects.DefaultObject", key="dark ritual staff", location=char)
        staff.db.slot = "weapon"
        staff.db.item_type = "weapon"
        staff.db.weapon_type = "blunt"
        staff.db.damage = 12 + HWU._level(char) // 3
        staff.db.weight = 3
        staff.db.value = 0
        char.msg("A dark ritual staff hardens in your grip.")
        return True

    if key == "create food":
        if not HWU._pay(char, key, spec):
            return True
        loaf = create_object("evennia.objects.objects.DefaultObject", key="dark ration", location=char)
        loaf.db.item_type = "food"
        loaf.db.edible = True
        loaf.db.heal_hp = 25
        loaf.db.heal_sp = 15
        loaf.db.weight = 1
        char.msg("A plain dark ration drops into your palm. It tastes of ash and keeps you upright.")
        return True

    if key in ("diagnose", "assess person"):
        target, err = HWU.find_monster(char, target_text)
        if target is None:
            target = char
        if not HWU._pay(char, key, spec):
            return True
        hp = int(getattr(target.db, "hp", 0) or 0)
        mhp = int(getattr(target.db, "max_hp", hp) or hp)
        lvl = int(getattr(target.db, "level", 1) or 1)
        al = getattr(target.db, "alignment", "unreadable")
        marks = sorted(HWU._marks(target).keys())
        mtxt = ", ".join(marks) if marks else "none"
        char.msg("%s: L%d, HP %d/%d, alignment %s, marks: %s." % (HWU._name(target), lvl, hp, mhp, al, mtxt))
        return True

    if key == "create magical rack":
        if char.location is None:
            return True
        if not HWU._pay(char, key, spec):
            return True
        rack = create_object("evennia.objects.objects.DefaultObject", key="magical rack", location=char.location)
        rack.db.magical_rack = True
        rack.db.expires_at = time.time() + 180
        char.msg("Dark timber and iron rise from the floor. Your rack command now hits harder here.")
        return True

    if key in ("whisper of the web", "feel web", "mental eye"):
        if not HWU._pay(char, key, spec):
            return True
        char.msg("%s\n%s" % (_pick(PSYCHIC_LINES), _scout_adjacent(char)))
        return True

    if key == "corpse speech":
        corpse = HWU._find_corpse(char, target_text)
        if corpse is None:
            char.msg("There is no corpse here to question.")
            return True
        if not HWU._pay(char, key, spec):
            return True
        clvl = int(getattr(corpse.db, "level", 1) or 1)
        HWU.set_mark(char, "patron_favor_buff", 45)
        char.msg("The %s whispers of its end (L%d). Its last secret sharpens your next spells." % (corpse.key, clvl))
        return True

    if key == "exchange soul":
        souls = HWU.souls(char)
        if souls >= 1:
            if not HWU._pay(char, key, spec):
                return True
            char.db.unraveler_souls = souls - 1
        else:
            hp = int(getattr(char.db, "hp", 1) or 1)
            if hp <= 16:
                char.msg("You have no stored souls and too little blood to spare.")
                return True
            if not HWU._pay(char, key, spec):
                return True
            char.db.hp = hp - 15
        msp = int(getattr(char.db, "max_sp", 60) or 60)
        gain = max(15, int(msp * 0.35))
        char.db.sp = min(msp, int(getattr(char.db, "sp", 0) or 0) + gain)
        char.msg("A trapped soul burns clean into focus (+%d SP)." % gain)
        return True

    if key in ("sacrifice to the shadow", "sacrifice to iron", "sacrifice to ash"):
        corpse = HWU._find_corpse(char, target_text)
        if corpse is None and HWU.souls(char) < 1 and HWU.blood(char) < 8:
            char.msg("You need a corpse, a soul, or 8 vessel blood to offer.")
            return True
        if not HWU._pay(char, key, spec):
            return True
        if corpse is not None:
            corpse.delete()
        elif HWU.souls(char) >= 1 and key != "sacrifice to iron":
            char.db.unraveler_souls = HWU.souls(char) - 1
        else:
            char.db.unraveler_blood = max(0, HWU.blood(char) - 8)
        char.db.unraveler_favor = int(getattr(char.db, "unraveler_favor", 0) or 0) + 12
        msp = int(getattr(char.db, "max_sp", 60) or 60)
        char.db.sp = min(msp, int(getattr(char.db, "sp", 0) or 0) + 18)
        HWU.set_mark(char, "patron_favor_buff", 60)
        char.msg("%s Favor rises and 18 SP return to you." % _pick(PATRON_LINES))
        return True

    if key == "create etheral talisman":
        if not HWU._pay(char, key, spec):
            return True
        char.db.coven_talisman = True
        char.msg("A pale ethereal talisman settles on a cord around your neck (%d/%d charge)." % (talisman_charge(char), talisman_cap(char)))
        return True

    if key == "astral walk":
        try:
            from world import room_lock
            ok, msg = room_lock.can_recall_out(char, char.location)
            if not ok:
                char.msg(msg)
                return True
        except Exception:
            pass
        if combat.in_combat(char):
            char.msg("You cannot astral walk while fighting.")
            return True
        ok, msg = _check_cd(char, "astral walk", 30)
        if not ok:
            char.msg(msg)
            return True
        if not HWU._pay(char, key, spec):
            return True
        hall = (
            ObjectDB.objects.filter(db_key="Coven of Mind Guild Hall").first()
            or ObjectDB.objects.filter(db_key__icontains="Square").first()
        )
        if hall is None:
            char.msg("The astral road shimmers, though no safe hall answers.")
            return True
        char.move_to(hall, quiet=True)
        char.msg("You step sideways through pale starlight into %s." % hall.key)
        return True

    # ---- Heals & SP restore buffs
    if key == "blood restoration":
        if not HWU._pay(char, key, spec):
            return True
        bonus = 1.25 if HWU.blood(char) >= 10 else 1.0
        if HWU.blood(char) >= 10:
            char.db.unraveler_blood = HWU.blood(char) - 10
        allies = _party_members_here(char)
        for m in allies:
            mhp = int(getattr(m.db, "max_hp", 100) or 100)
            heal = max(12, int(mhp * 0.25 * bonus))
            m.db.hp = min(mhp, int(getattr(m.db, "hp", mhp) or mhp) + heal)
        char.msg("Warm crimson knits torn skin across %d ally(s)." % len(allies))
        return True

    if key == "dream of wellsprings":
        if not HWU._pay(char, key, spec):
            return True
        allies = _party_members_here(char)
        for m in allies:
            msp = int(getattr(m.db, "max_sp", 60) or 60)
            m.db.sp = min(msp, int(getattr(m.db, "sp", 0) or 0) + max(10, int(msp * 0.18)))
            HWU.set_mark(m, "dream_wellsprings", 240)
        char.msg("Cool springs murmur behind closed eyes. Spell points rise across the party.")
        return True

    # ---- Wards & Buffs
    ward_map = {
        "protection from good": ("prot_good", 240, 0.15, "A film of spite coats your shoulders (-15% damage taken)."),
        "unholy shield": ("unholy_shield", 240, 0.14, "Dark plates lock around you (-14% damage taken)."),
        "silken parachute": ("silken_parachute", 300, 0.12, "Pale silk drapes your shoulders (-12% damage taken)."),
        "massive scab": ("massive_scab", 180, 0.18, "Your skin hardens into an iron crust (-18% damage taken)."),
        "deflect": ("deflect", 180, 0.16, "A slanted plane of thought hums before you (-16% damage taken)."),
        "levitate": ("levitate", 300, 0.10, "Your boots lift clear of the floor (-10% damage taken)."),
        "astral projection": ("astral_projection", 120, 0.12, "A pale twin steps ahead of you (-12% damage taken)."),
        "etheral shield": ("ethereal_shield", 240, 0.18, "Translucent panes fold around your stance (-18% damage taken)."),
    }
    if key in ward_map:
        mkey, dur, dr, text = ward_map[key]
        if not HWU._pay(char, key, spec):
            return True
        if key == "etheral shield" and _take_talisman(char, 8):
            dr = 0.24
            text = "Charged talisman light reinforces your ethereal shield (-24% damage taken)."
        HWU.set_mark(char, mkey, dur, dr=dr)
        if key == "astral projection":
            text = text + "\n" + _scout_adjacent(char)
        char.msg(text)
        return True

    if key == "ritual of protection":
        if not HWU._pay(char, key, spec):
            return True
        dr = 0.24 if in_ritual_circle(char) else 0.18
        for m in _party_members_here(char):
            HWU.set_mark(m, "ritual_protection", 240, dr=dr)
        char.msg("A pale ring of sigils shields the faithful (-%d%% damage taken)." % int(round(dr * 100)))
        return True

    if key in ("unholy prayer", "coming of age", "dream of faeries", "synergy",
               "appoint shadow acolyte", "appoint iron acolyte", "appoint ash acolyte", "appoint ruin acolyte"):
        if not HWU._pay(char, key, spec):
            return True
        mkey = {
            "unholy prayer": "unholy_prayer",
            "coming of age": "coming_of_age",
            "dream of faeries": "dream_faeries",
            "synergy": "synergy",
        }.get(key, "acolyte")
        dur = 240 if mkey in ("dream_faeries", "coming_of_age") else 180
        if key == "synergy" and _take_talisman(char, 8):
            dur = 260
        for m in _party_members_here(char):
            HWU.set_mark(m, mkey, dur)
        char.msg("%s (%ds)." % (SWEEP_ABILITIES[key]["flourish"], dur))
        return True

    if key in ("avatar of the shadow", "avatar of iron", "avatar of ash", "avatar of ruin", "ritual of incarnation"):
        ok, msg = _check_cd(char, key, 120)
        if not ok:
            char.msg(msg)
            return True
        if not HWU._pay(char, key, spec):
            return True
        mkey = "ritual_incarnation" if key == "ritual of incarnation" else "patron_avatar"
        dur = 90 if mkey == "ritual_incarnation" else 60
        HWU.set_mark(char, mkey, dur, dr=0.22 if mkey == "ritual_incarnation" else 0.18)
        char.msg("%s %s" % (_pick(PATRON_LINES), SWEEP_ABILITIES[key]["flourish"]))
        return True

    # ---- AoE attacks
    aoe_bases = {
        "images of torture": (20, "torture_images", 0.10, 0.0, True),
        "summon spiders": (18, "spider_swarm", 0.10, 0.0, False),
        "cloud of blood": (22, None, 0.0, 0.0, False),
        "stench of death": (18, "stench_of_death", 0.10, 0.12, False),
        "plague of stones": (24, None, 0.0, 0.0, False),
        "ritual of death": (32, None, 0.0, 0.0, False),
        "ritual of draining": (24, None, 0.0, 0.0, False),
        "blood spray": (19, None, 0.0, 0.0, False),
        "blood storm": (30, None, 0.0, 0.0, False),
        "mind vortex": (28, None, 0.0, 0.0, False),
    }
    if key in aoe_bases:
        foes = HWU._monsters(char)
        if not foes:
            char.msg("There is no monster here.")
            return True
        if not HWU._pay(char, key, spec):
            return True
        base, mark_key, weaken, vuln, stun_roll = aoe_bases[key]
        mult = sweep_power_mult(char, key)
        if key in ("cloud of blood", "blood spray", "blood storm") and HWU.blood(char) >= 8:
            char.db.unraveler_blood = HWU.blood(char) - 8
            mult *= 1.22
        if key == "mind vortex" and _take_talisman(char, 12):
            mult *= 1.25
        total_dealt = 0
        for foe in list(foes):
            dmg = int(HWU.caster_power(char, key, base) * 0.78 * mult)
            total_dealt += HWU.deal(char, foe, dmg, key)
            if mark_key and int(foe.db.hp or 0) > 0:
                HWU.set_mark(foe, mark_key, 45, weaken=weaken, vuln=vuln)
            if stun_roll and int(foe.db.hp or 0) > 0 and random.random() < 0.20:
                combat_control.apply_stun(foe, rounds=1, attacker=char)
        if key == "ritual of draining" and total_dealt > 0:
            mhp = int(getattr(char.db, "max_hp", 100) or 100)
            char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(8, total_dealt // 4))
            char.db.unraveler_blood = min(HWU.VESSEL_CAP, HWU.blood(char) + 8)
        return True

    # ---- Single-target attacks, debuffs, drains, and capstone smites
    target, err = HWU.find_monster(char, target_text)
    if target is None:
        char.msg(err)
        return True
    if key in ("will of the gods", "unholy sacrifice"):
        ok, msg = _check_cd(char, key, 45)
        if not ok:
            char.msg(msg)
            return True
    if not HWU._pay(char, key, spec):
        return True

    single_bases = {
        "arrow of darkness": 15,
        "harm good": 26,
        "magical brand": 14,
        "peel flesh": 20,
        "evil heart": 22,
        "spin web": 10,
        "spider bite": 20,
        "summon leech": 16,
        "blood fire": 24,
        "willing convert": 20,
        "summon undead": 22,
        "summon lizard": 18,
        "fist of ruin": 28,
        "ritual of torture": 28,
        "ritual of binding": 16,
        "will of the gods": 38,
        "life leech": 22,
        "unholy sacrifice": 36,
        "psychic manipulation": 14,
        "psychic gaze": 15,
        "spontaneous combustion": 26,
        "soul steal": 30,
    }
    base = single_bases.get(key, 18)
    mult = sweep_power_mult(char, key)
    if key in ("arrow of darkness", "harm good", "evil heart") and _is_good(target):
        mult *= 1.32
    if key == "willing convert" and _is_evil(target):
        mult *= 1.30
    if key == "blood fire" and HWU.blood(char) >= 8:
        char.db.unraveler_blood = HWU.blood(char) - 8
        mult *= 1.28
    if key == "spontaneous combustion" and _take_talisman(char, 10):
        mult *= 1.28
    if key == "unholy sacrifice":
        if HWU.blood(char) >= 15:
            char.db.unraveler_blood = HWU.blood(char) - 15
        else:
            cur_hp = int(getattr(char.db, "hp", 10) or 10)
            char.db.hp = max(1, cur_hp - max(5, cur_hp // 7))

    dmg = int(HWU.caster_power(char, key, base) * mult)
    dealt = HWU.deal(char, target, dmg, key)

    # Secondary effects by spell
    if int(target.db.hp or 0) > 0:
        if key == "magical brand":
            HWU.set_mark(target, "branded", 60, vuln=0.12)
        elif key == "peel flesh":
            HWU.set_mark(target, "peel_flesh", 45, vuln=0.14)
        elif key == "spider bite":
            HWU.set_mark(target, "spider_venom", 45, vuln=0.12)
        elif key == "summon undead":
            HWU.set_mark(target, "ash_chill", 30, weaken=0.10)
        elif key == "psychic manipulation":
            HWU.set_mark(target, "psychic_manipulation", 60, vuln=0.16)
        elif key == "ritual of torture":
            HWU.set_mark(target, "ritual_torture", 60, vuln=0.18, weaken=0.12)
        elif key in ("spin web", "ritual of binding"):
            HWU.set_mark(target, "bound", 40, weaken=0.18)
            immune = int(getattr(target.ndb, "paralyze_immune_rounds", 0) or 0)
            if immune <= 0 and int(getattr(target.ndb, "paralyzed_rounds", 0) or 0) <= 0:
                rounds = random.randint(1, 3)
                target.ndb.paralyzed_rounds = rounds
                target.ndb.paralyze_immune_rounds = rounds + 3
                char.msg("%s is held fast (%d rounds)." % (HWU._name(target), rounds))
        elif key in ("summon lizard", "fist of ruin"):
            if random.random() < 0.25:
                combat_control.apply_stun(target, rounds=1, attacker=char)
        elif key == "psychic gaze":
            char.msg("Gaze insight: %s has %d/%d HP." % (HWU._name(target), int(target.db.hp or 0), int(target.db.max_hp or 1)))

    # Drain / heal effects
    if key in ("summon leech", "willing convert", "life leech", "soul steal"):
        mhp = int(getattr(char.db, "max_hp", 100) or 100)
        char.db.hp = min(mhp, int(getattr(char.db, "hp", mhp) or mhp) + max(6, dealt // 3))
        if key == "summon leech":
            char.db.unraveler_blood = min(HWU.VESSEL_CAP, HWU.blood(char) + 6)
        if key == "soul steal":
            msp = int(getattr(char.db, "max_sp", 60) or 60)
            char.db.sp = min(msp, int(getattr(char.db, "sp", 0) or 0) + max(10, msp // 5))
            if getattr(char.db, "coven_talisman", False):
                char.db.coven_talisman_charge = min(talisman_cap(char), talisman_charge(char) + 10)
    return True
