"""
Dawnweaver deepening for HOLM (BBSB-308, 31 Dec 2026).

Two playstyles under the Dawnweaver base:
  Healer path (Islands of Myth Weaver tree): reactive. Ranged heals on allies,
    endurance refresh for fighters, cleanses, resurrection offers, and the
    Martyr style party healing branch.
  Abjurer path (Aegisweaver, Islands of Myth Abjurer tree): preventive. Scout a
    monster, raise matching damage type shields before the fight, reflect, and
    late vulnerability curses that bite hardest on big bosses.

Unlock order follows the Islands of Myth listed order in
/workspace/holm_research/iom_guilds/skill_order.md (Sebastian, 31 Dec 2026).

Timed shields, reflections, curses and regeneration use Evennia's buffs
contrib. Branch levels live in the existing db.sub_guild_levels dict, so no
stored guild key changes and existing characters keep working.

No em dashes or en dashes.
"""

import random
import time

from evennia.contrib.rpg.buffs import BaseBuff

# ------------------------------------------------------------------ branches
# key: (display name, path, tier, level cap, IoM source guild)
BRANCHES = {
    "sun_mender": ("Sun Mender", "healer", "gamma", 10, "Healer"),
    "vow_martyr": ("Vow Martyr", "healer", "gamma", 10, "Martyr"),
    "oath_confessor": ("Oath Confessor", "healer", "gamma", 9, "Confessor"),
    "living_avatar": ("Living Avatar", "healer", "bravo", 10, "Avatar"),
    "banisher": ("Banisher", "healer", "bravo", 10, "Exorcist"),
    "shield_of_dawn": ("Shield of Dawn", "healer", "bravo", 10, "Shields of Faith"),
    "sun_templar": ("Sun Templar", "healer", "bravo", 10, "Templar"),
    "high_prelate": ("High Prelate", "healer", "omicron", 12, "High Priest"),
    "irrifletta": ("Irrifletta", "abjurer", "gamma", 10, "Irrifletta"),
    "masters_of_energy": ("Masters of Energy", "abjurer", "gamma", 10, "Masters of Energy"),
    "protector_of_the_earth": ("Protector of the Earth", "abjurer", "gamma", 10, "Protector of the Earth"),
    "master_abjurer": ("Master Abjurer", "abjurer", "bravo", 8, "Master Abjurer"),
    "harbinger_of_anguish": ("Harbinger of Anguish", "abjurer", "bravo", 10, "Harbinger of Anguish"),
    "guardians": ("Guardians", "abjurer", "omicron", 5, "Guardians"),
    "master_of_disruption": ("Master of Disruption", "abjurer", "omicron", 13, "Master of Disruption"),
}

GAMMA_HEALER = ("sun_mender", "vow_martyr", "oath_confessor")
BRAVO_HEALER = ("living_avatar", "banisher", "shield_of_dawn", "sun_templar")
GAMMA_ABJURER = ("protector_of_the_earth", "masters_of_energy", "irrifletta")
BRAVO_ABJURER = ("master_abjurer", "harbinger_of_anguish")

# Branch opens at this base guild level (research: early branches around 10 to 20).
GAMMA_OPEN_GL = 20

# XP to advance one branch level, by tier. Tuned so the whole first tree,
# base plus branches plus training, lands near 1 billion XP.
BRANCH_STEP_XP = {
    "gamma": 1_500_000,
    "bravo": 4_000_000,
    "omicron": 15_000_000,
}
BRANCH_STEP_GROWTH = 1.15

# ------------------------------------------------------------------ IoM orders
# Each entry: (ability key, IoM guild level). Order is the listed order.
WEAVER_ORDER = (
    ("arcane light", 1), ("darkness", 1),
    ("know alignment", 2), ("hand of balance", 2),
    ("attack", 3),
    ("cure light wounds", 4), ("essence eye", 4),
    ("staff mastery", 5),
    ("minor cleric staff", 6), ("honor of the gods", 6),
    ("arrow of light", 7),
    ("ceremony", 8),
    ("magical economy", 9),
    ("armor of faith", 10),
    ("remove scar", 11), ("holy essence", 11),
    ("cure serious wounds", 13),
    ("minor refresh", 14),
    ("determine effectiveness", 15),
    ("create food", 16),
    ("infravision", 17),
    ("casting", 18),
    ("cure critical wounds", 19),
)

ABJURER_ORDER = (
    ("arcane light", 1), ("darkness", 1),
    ("magic dart", 2),
    ("ceremony", 3),
    ("mind sponge", 4),
    ("essence eye", 5),
    ("spectral push", 6),
    ("magical economy", 8),
    ("honor of the gods", 9),
    ("magic blast", 10),
    ("aura of force", 11),
    ("lesser magical shield", 12),
    ("lesser fire shield", 13),
    ("lesser poison shield", 14), ("casting", 14),
    ("lesser cold shield", 15), ("iron will", 15),
    ("lesser psionic shield", 16),
    ("lesser acid shield", 17),
    ("lesser asphyxiation shield", 18),
    ("lesser electric shield", 19), ("protection ritual", 19),
    ("lesser physical shield", 20),
)

BRANCH_ORDERS = {
    "oath_confessor": (
        ("prayer for healing", 1), ("pious words", 1),
        ("prayer for refreshment", 3),
        ("prayer for protection", 4),
        ("prayer for sanctuary", 6),
        ("prayer for mankind", 7),
        ("prayer for replenishment", 8),
        ("prayer for the crusader", 9), ("prayer for the enlightened", 9),
    ),
    "sun_mender": (
        ("heal", 1), ("mastery of healing", 1),
        ("remove poison", 2),
        ("resurrect", 3),
        ("body restoration", 4),
        ("cure disease", 5), ("enhance healing", 5),
        ("refresh", 6),
        ("renew", 7), ("restore", 7),
        ("estimate worth", 8),
        ("reincarnate", 9),
        ("cure memory", 10),
    ),
    "vow_martyr": (
        ("heal companions", 1), ("holy cause", 1),
        ("refresh companions", 3),
        ("sacrifice health", 4),
        ("martyric presence", 5),
        ("sacrifice energy", 6), ("life link", 6),
        ("restore companions", 7),
        ("share suffering", 8),
        ("invigorate companions", 9),
        ("sacrifice mana", 10),
    ),
    "living_avatar": (
        ("cleanse soul", 1), ("maintain healing energy", 1),
        ("redemption", 2),
        ("feed companions", 3),
        ("quick chant", 4),
        ("heal body", 5), ("major refresh", 5),
        ("encourage regeneration", 6), ("soul of the avatar", 6),
        ("resurrect companions", 7),
        ("aura of healing", 8),
        ("revive dead", 9),
        ("avatar regeneration", 10),
    ),
    "banisher": (
        ("white flame", 1), ("exorcism", 1),
        ("quick chant", 3),
        ("wrath of the righteous", 4),
        ("holy prayer", 5),
        ("turn undead", 6),
        ("banish demon", 8),
        ("hand of god", 9),
        ("high energy focus", 10),
    ),
    "shield_of_dawn": (
        ("benediction", 1),
        ("pilgrims protection", 2),
        ("prayer of the martyr", 4),
        ("firm belief", 5),
        ("holy shield", 6), ("dedication", 6),
        ("armor of life", 8),
        ("protection from evil", 9),
        ("sacrifice spirit", 10),
    ),
    "sun_templar": (
        ("tanking", 1), ("attack", 1), ("weapon skill blunt", 1),
        ("weapon skill slashing", 3),
        ("lay hands", 4),
        ("doublehit", 5),
        ("shield parry", 6), ("templar rituals", 6), ("consecrate weapon", 6),
        ("consecrate shield", 8),
        ("faith of the crusader", 10),
    ),
    "high_prelate": (
        ("sincerity of prayers", 1), ("maintain healing energy", 1),
        ("martyr strength", 2),
        ("return to sanctuary", 3), ("healing efficiency", 3),
        ("summon holy bottle", 4), ("benediction", 4),
        ("create holy water", 5), ("exorcism", 5),
        ("consecrate ground", 6), ("dedication", 6),
        ("death ritual", 7),
        ("high priest rites", 8),
        ("chant of the high priest", 9),
        ("spray holy water", 10), ("prayer for mankind", 10),
        ("revive companions", 12),
    ),
    "irrifletta": (
        ("hsieb", 1), ("berqa", 2), ("nohexeqekor", 3), ("xeraq", 4),
        ("velenu", 5), ("qares", 6), ("seher", 7), ("kiesah", 8),
        ("loghob", 9), ("orpo", 10), ("quccata", 10),
    ),
    "masters_of_energy": (
        ("greater magical shield", 2),
        ("magical drain", 4), ("greater poison shield", 4),
        ("feather weight", 5), ("quick chant", 5),
        ("greater psionic shield", 6),
        ("greater asphyxiation shield", 8),
        ("identify", 9),
        ("greater electric shield", 10),
    ),
    "protector_of_the_earth": (
        ("greater fire shield", 2),
        ("aura detection", 3), ("remove shields", 3),
        ("greater cold shield", 4),
        ("acid spray", 5), ("quick chant", 5),
        ("greater acid shield", 6),
        ("greater physical shield", 8),
        ("shelter", 10),
    ),
    "harbinger_of_anguish": (
        ("lungs of lead", 1), ("high energy focus", 1),
        ("brain warp", 2),
        ("collapsed synapses", 3),
        ("dulled senses", 4),
        ("poisoned heart", 5),
        ("epidermal peel", 6),
        ("soul of the sinner", 7), ("soul of the saint", 7),
        ("boiling blood", 8),
        ("veins of ice", 9),
        ("weakened body", 10), ("master of vulnerability", 10),
    ),
    "master_abjurer": (
        ("find weakness", 1),
        ("chameleon energy blast", 2), ("mastery of reflection", 2),
        ("determine effectiveness", 3),
        ("enhance abjuration", 4),
        ("lesser holy shield", 5),
        ("lesser unholy shield", 6), ("lengthen abjuration", 6),
        ("strengthen abjuration", 8),
    ),
    "guardians": (
        ("greater holy shield", 1),
        ("greater unholy shield", 2),
        ("wall of force", 3), ("party remove shields", 3), ("party shield", 3),
        ("party lesser shield", 4),
        ("party greater shield", 5), ("remove vulnerabilities", 5),
    ),
    "master_of_disruption": (
        ("constricted throat", 1), ("high energy focus", 1),
        ("crushed brains", 2),
        ("metallic skin", 4),
        ("magical weakness", 5),
        ("emaciated blood", 6), ("disruption lore", 6),
        ("weaken willpower", 7),
        ("corroded body", 8),
        ("unholy spirit", 9),
        ("holy mind", 10),
        ("burning skin", 11),
        ("freezing blood", 12),
        ("brittle limbs", 13),
    ),
}

OLD_BRANCH_CAPS = {k: v[3] for k, v in BRANCHES.items()}
for _bk, _bv in list(BRANCHES.items()):
    BRANCHES[_bk] = (_bv[0], _bv[1], _bv[2], min(10, max(6, int(_bv[3]))), _bv[4])
    if _bk in BRANCH_ORDERS:
        BRANCH_ORDERS[_bk] = tuple((ab, min(int(lv), BRANCHES[_bk][3])) for ab, lv in BRANCH_ORDERS[_bk])


# ------------------------------------------------------------------ damage types
# Broad ward groups keep phone play simple. Each group lists its types.
WARD_GROUPS = {
    "physical": ("physical",),
    "elemental": ("fire", "cold", "acid", "electric"),
    "mental": ("magical", "psionic", "poison", "asphyxiation"),
    "holy": ("holy",),
    "unholy": ("unholy",),
}

SHIELDS = {
    # key: (group or type, strength, category)
    "lesser physical shield": ("physical", 0.20, "minor"),
    "lesser fire shield": ("fire", 0.25, "minor"),
    "lesser cold shield": ("cold", 0.25, "minor"),
    "lesser acid shield": ("acid", 0.25, "minor"),
    "lesser electric shield": ("electric", 0.25, "minor"),
    "lesser poison shield": ("poison", 0.25, "minor"),
    "lesser asphyxiation shield": ("asphyxiation", 0.25, "minor"),
    "lesser magical shield": ("magical", 0.25, "minor"),
    "lesser psionic shield": ("psionic", 0.25, "minor"),
    "lesser holy shield": ("holy", 0.25, "minor"),
    "lesser unholy shield": ("unholy", 0.25, "minor"),
    "greater physical shield": ("physical", 0.35, "major"),
    "greater fire shield": ("fire", 0.40, "major"),
    "greater cold shield": ("cold", 0.40, "major"),
    "greater acid shield": ("acid", 0.40, "major"),
    "greater magical shield": ("magical", 0.40, "major"),
    "greater poison shield": ("poison", 0.40, "major"),
    "greater psionic shield": ("psionic", 0.40, "major"),
    "greater asphyxiation shield": ("asphyxiation", 0.40, "major"),
    "greater electric shield": ("electric", 0.40, "major"),
    "greater holy shield": ("holy", 0.40, "major"),
    "greater unholy shield": ("unholy", 0.40, "major"),
    "aura of force": ("all", 0.08, "general"),
    "holy shield": ("unholy", 0.30, "minor"),
    "pilgrims protection": ("all", 0.06, "general"),
    "armor of life": ("all", 0.10, "general"),
    "protection from evil": ("unholy", 0.30, "major"),
    "prayer for protection": ("all", 0.08, "general"),
}

# Broad aliases: pick the best shield the caster knows in that group.
GROUP_ALIASES = {
    "physical shield": ("greater physical shield", "lesser physical shield"),
    "elemental shield": ("greater fire shield", "greater cold shield", "greater acid shield",
                         "greater electric shield", "lesser fire shield", "lesser cold shield",
                         "lesser acid shield", "lesser electric shield"),
    "mental shield": ("greater magical shield", "greater psionic shield", "greater poison shield",
                      "lesser magical shield", "lesser psionic shield", "lesser poison shield"),
    "fire shield": ("greater fire shield", "lesser fire shield"),
    "cold shield": ("greater cold shield", "lesser cold shield"),
    "acid shield": ("greater acid shield", "lesser acid shield"),
    "electric shield": ("greater electric shield", "lesser electric shield"),
    "poison shield": ("greater poison shield", "lesser poison shield"),
    "magic shield": ("greater magical shield", "lesser magical shield"),
    "psionic shield": ("greater psionic shield", "lesser psionic shield"),
}

REFLECTIONS = {
    # Irrifletta reflections: punish the attacker, do not protect the wearer.
    "hsieb": "physical", "berqa": "fire", "xeraq": "cold", "velenu": "acid",
    "qares": "electric", "seher": "poison", "kiesah": "magical", "loghob": "psionic",
}

CURSES = {
    # Harbinger of Anguish vulnerability curses.
    "lungs of lead": "asphyxiation", "brain warp": "psionic", "collapsed synapses": "electric",
    "dulled senses": "physical", "poisoned heart": "poison", "epidermal peel": "acid",
    "soul of the sinner": "holy", "soul of the saint": "unholy", "boiling blood": "fire",
    "veins of ice": "cold", "weakened body": "physical",
    # Master of Disruption damaging vulnerabilities.
    "constricted throat": "asphyxiation", "crushed brains": "psionic", "metallic skin": "electric",
    "magical weakness": "magical", "emaciated blood": "poison", "corroded body": "acid",
    "unholy spirit": "holy", "holy mind": "unholy", "burning skin": "fire",
    "freezing blood": "cold", "brittle limbs": "physical",
}
DISRUPTION_CURSES = frozenset((
    "constricted throat", "crushed brains", "metallic skin", "magical weakness",
    "emaciated blood", "corroded body", "unholy spirit", "holy mind", "burning skin",
    "freezing blood", "brittle limbs",
))

# ------------------------------------------------------------------ spells
# style decides how dawnweaver.handle_cast resolves the spell.
def _d(style, cost, desc, low=0, high=0):
    return {"style": style, "cost": cost, "desc": desc, "low": low, "high": high}


SPELL_DEFS = {
    # base Weaver
    "darkness": _d("utility", 4, "Snuff the light in the room for a while."),
    "know alignment": _d("scout", 3, "Read the moral lean of a creature or player."),
    "essence eye": _d("passive", 0, "Sense when your chants finish."),
    "minor cleric staff": _d("utility", 8, "Call a plain blessed staff into your hand."),
    "honor of the gods": _d("passive", 0, "Holy magic answers a little more readily."),
    "ceremony": _d("buff_self", 6, "A short rite that strengthens your next spell."),
    "magical economy": _d("passive", 0, "Lose less when a spell fails."),
    "remove scar": _d("cleanse", 12, "Ease the scars left by death."),
    "holy essence": _d("passive", 0, "Holy spells carry a little more weight."),
    "cure serious wounds": _d("heal", 9, "Close deep cuts on yourself or an ally.", 22, 32),
    "determine effectiveness": _d("scout", 3, "Judge how well your magic works on a foe."),
    "create food": _d("utility", 5, "Conjure a plain loaf of blessed bread."),
    "infravision": _d("buff_self", 5, "See warm shapes in the dark."),
    "casting": _d("passive", 0, "Fewer spells fizzle."),
    "cure critical wounds": _d("heal", 13, "Mend grievous wounds on yourself or an ally.", 34, 48),
    # Sun Mender (Healer)
    "heal": _d("heal", 16, "A strong heal on yourself or an ally at range.", 45, 65),
    "mastery of healing": _d("passive", 0, "Your heals restore more."),
    "remove poison": _d("cleanse", 12, "Draw poison out of yourself or an ally."),
    "resurrect": _d("resurrect", 30, "Offer a fallen player a return from Hell."),
    "body restoration": _d("restore_body", 20, "Refill health and endurance out of combat."),
    "cure disease": _d("cleanse", 12, "Purge disease from yourself or an ally."),
    "enhance healing": _d("passive", 0, "Your heals restore still more."),
    "refresh": _d("refresh", 8, "Restore a fighter's endurance."),
    "renew": _d("hot", 10, "A heal over time on yourself or an ally.", 6, 9),
    "restore": _d("eot", 10, "An endurance over time on yourself or an ally.", 5, 8),
    "estimate worth": _d("scout", 3, "Judge how much power a creature holds."),
    "reincarnate soul": _d("resurrect", 35, "Return a fallen player with a gentler hand."),
    "cure memory": _d("cleanse", 12, "Clear charms that cloud the memory."),
    # Vow Martyr
    "heal companions": _d("party_heal", 18, "Heal every companion in your party here.", 24, 34),
    "holy cause": _d("passive", 0, "Party healing carries more weight."),
    "refresh companions": _d("party_refresh", 16, "Restore endurance to your whole party."),
    "sacrifice health": _d("sacrifice_hp", 4, "Give some of your health to an ally."),
    "martyric presence": _d("presence", 20, "Your party recovers health, endurance and SP faster."),
    "sacrifice energy": _d("sacrifice_ep", 4, "Give some of your endurance to an ally."),
    "life link": _d("link", 14, "Lend your health to an ally who is hurt."),
    "restore companions": _d("party_heal", 24, "A stronger heal for the whole party.", 34, 46),
    "share suffering": _d("link", 16, "Share an ally's pain so they take less."),
    "invigorate companions": _d("party_refresh", 22, "A stronger endurance restore for the party."),
    "sacrifice mana": _d("sacrifice_sp", 0, "Give some of your spell points to an ally."),
    # Oath Confessor
    "prayer for healing": _d("remote_heal", 16, "Heal a player anywhere in the realm.", 30, 44),
    "pious words": _d("passive", 0, "Your prayers are answered more often."),
    "prayer for refreshment": _d("remote_refresh", 12, "Restore a distant player's endurance."),
    "prayer for protection": _d("shield", 12, "A light ward on a distant player."),
    "prayer for sanctuary": _d("utility", 24, "Open a way home for a distant player."),
    "prayer for replenishment": _d("remote_heal", 20, "Heal and refresh a distant player.", 30, 44),
    "prayer for the crusader": _d("remote_buff", 14, "Bless a distant fighter's arm."),
    "prayer for mankind": _d("prayer_mankind", 120, "Heal every living adventurer online across the realm.", 28, 48),
    "prayer for the enlightened": _d("remote_buff", 14, "Bless a distant caster's mind."),
    # Living Avatar
    "cleanse soul": _d("cleanse", 14, "Lift lingering death effects."),
    "maintain healing energy": _d("passive", 0, "Healing costs a little less."),
    "redemption": _d("cleanse", 14, "Repair a soul worn thin by others' sins."),
    "feed companions": _d("utility", 8, "Feed your whole party."),
    "heal body": _d("heal", 20, "A great heal on yourself or an ally.", 60, 85),
    "encourage regeneration": _d("regen", 16, "An ally regenerates faster for a while."),
    "soul of the avatar": _d("passive", 0, "Regeneration blessings last longer."),
    "resurrect companions": _d("resurrect_party", 45, "Offer every fallen companion a return."),
    "revive dead": _d("resurrect", 32, "A gentler resurrection."),
    "avatar regeneration": _d("regen", 18, "You regenerate faster for a long while."),
    # Banisher
    "white flame": _d("holy_attack", 12, "White fire, fiercest against undead and demons.", 22, 32),
    "exorcism": _d("passive", 0, "Holy attacks bite deeper into the unholy."),
    "wrath of the righteous": _d("holy_aoe", 20, "Holy wrath on every undead and demon here.", 18, 26),
    "holy prayer": _d("holy_attack", 10, "An unpredictable answer from above.", 10, 40),
    "turn undead": _d("holy_attack", 14, "Drive back the undead with searing light.", 26, 38),
    "banish demon": _d("holy_attack", 16, "Cast a demon back toward its pit.", 30, 42),
    "hand of god": _d("holy_attack", 22, "A crushing holy blow on evil.", 40, 56),
    "high energy focus": _d("passive", 0, "Offensive spells hit harder."),
    # Shield of Dawn
    "benediction": _d("passive", 0, "Your blessings hold longer."),
    "pilgrims protection": _d("shield", 10, "A light ward for a traveller."),
    "prayer of the martyr": _d("shield", 18, "A ward that returns SP when struck."),
    "firm belief": _d("passive", 0, "Your faith holds steady."),
    "holy shield": _d("shield", 12, "A shield against unholy harm."),
    "dedication": _d("passive", 0, "Shields hold longer."),
    "armor of life": _d("shield", 14, "A ward of living light."),
    "protection from evil": _d("shield", 14, "Protection against evil creatures."),
    "sacrifice spirit": _d("sacrifice_spirit", 20, "Take one mortal wound meant for a friend."),
    # Sun Templar
    "tanking": _d("passive", 0, "Hold the front rank."),
    "weapon skill blunt": _d("passive", 0, "Better with blunt weapons."),
    "weapon skill slashing": _d("passive", 0, "Better with blades."),
    "lay hands": _d("lay_hands", 0, "Out of combat, restore an ally's spell points."),
    "doublehit": _d("passive", 0, "Chance of a second strike."),
    "shield parry": _d("passive", 0, "Turn blows with a shield."),
    "templar rituals": _d("passive", 0, "Consecration rites."),
    "consecrate weapon": _d("utility", 10, "Bless a weapon against the unholy."),
    "consecrate shield": _d("utility", 10, "Bless a shield."),
    "faith of the crusader": _d("buff_self", 16, "A strong battle blessing."),
    # High Prelate
    "sincerity of prayers": _d("passive", 0, "Prayers are answered more often."),
    "martyr strength": _d("passive", 0, "Sacrifices give more."),
    "return to sanctuary": _d("utility", 20, "Return to the cathedral."),
    "healing efficiency": _d("passive", 0, "Heals cost less."),
    "summon holy bottle": _d("utility", 24, "Summon a bottle for holy water."),
    "create holy water": _d("utility", 16, "Fill a bottle with holy water."),
    "death ritual": _d("buff_self", 30, "A rite that may cheat death once."),
    "high priest rites": _d("passive", 0, "The rites of the High Prelate."),
    "spray holy water": _d("holy_aoe", 18, "Spray holy water on the undead.", 20, 30),
    "revive companions": _d("resurrect_party", 60, "Mass revival of fallen companions."),
    # Abjurer base
    "spectral push": _d("attack", 7, "A shove of force.", 12, 18),
    "mind sponge": _d("buff_self", 6, "Sharpen the mind."),
    "aura of force": _d("shield", 10, "A general aura, stacks up to three."),
    "lesser magical shield": _d("shield", 10, "Lesser shield against magic."),
    "lesser fire shield": _d("shield", 10, "Lesser shield against fire."),
    "lesser poison shield": _d("shield", 10, "Lesser shield against poison."),
    "lesser cold shield": _d("shield", 10, "Lesser shield against cold."),
    "iron will": _d("iron_will", 10, "Lower your chance to be stunned."),
    "lesser psionic shield": _d("shield", 10, "Lesser shield against psionics."),
    "lesser acid shield": _d("shield", 10, "Lesser shield against acid."),
    "lesser asphyxiation shield": _d("shield", 10, "Lesser shield against choking."),
    "lesser electric shield": _d("shield", 10, "Lesser shield against lightning."),
    "protection ritual": _d("passive", 0, "Shields hold longer."),
    "lesser physical shield": _d("shield", 10, "Lesser shield against blows, best on the tank."),
    "scout foe": _d("scout_abjurer", 4, "Read a monster's guild, damage types and weaknesses."),
    # Irrifletta
    "hsieb": _d("reflect", 8, "Reflect physical blows back at the attacker."),
    "berqa": _d("reflect", 8, "Reflect fire back at the attacker."),
    "nohexeqekor": _d("utility", 6, "Remove reflections from a player."),
    "xeraq": _d("reflect", 8, "Reflect cold back at the attacker."),
    "velenu": _d("reflect", 8, "Reflect acid back at the attacker."),
    "qares": _d("reflect", 8, "Reflect lightning back at the attacker."),
    "seher": _d("reflect", 8, "Reflect poison back at the attacker."),
    "kiesah": _d("reflect", 8, "Reflect magic back at the attacker."),
    "loghob": _d("reflect", 8, "Reflect psionics back at the attacker."),
    "orpo": _d("scout_abjurer", 5, "A bond that helps choose the right protection."),
    "quccata": _d("passive", 0, "Reflections return more damage."),
    # Masters of Energy and Protector of the Earth
    "greater magical shield": _d("shield", 16, "Greater shield against magic."),
    "magical drain": _d("attack", 12, "Drain a foe's magic.", 18, 26),
    "greater poison shield": _d("shield", 16, "Greater shield against poison."),
    "feather weight": _d("utility", 6, "Make carried gear lighter."),
    "greater psionic shield": _d("shield", 16, "Greater shield against psionics."),
    "greater asphyxiation shield": _d("shield", 16, "Greater shield against choking."),
    "identify": _d("scout", 4, "Identify an item."),
    "greater electric shield": _d("shield", 16, "Greater shield against lightning."),
    "greater fire shield": _d("shield", 16, "Greater shield against fire."),
    "aura detection": _d("scout_abjurer", 5, "See the auras and shields on a creature."),
    "remove shields": _d("utility", 8, "Strip shields, out of combat only."),
    "greater cold shield": _d("shield", 16, "Greater shield against cold."),
    "acid spray": _d("attack", 12, "Spray acid.", 18, 26),
    "greater acid shield": _d("shield", 16, "Greater shield against acid."),
    "greater physical shield": _d("shield", 16, "Greater shield against blows."),
    "shelter": _d("shelter", 22, "Seal the room and mend those inside."),
    # Harbinger and Master Abjurer
    "lungs of lead": _d("curse", 14, "Make a foe vulnerable to choking."),
    "brain warp": _d("curse", 14, "Make a foe vulnerable to psionics."),
    "collapsed synapses": _d("curse", 14, "Make a foe vulnerable to lightning."),
    "dulled senses": _d("curse", 14, "Make a foe vulnerable to blows."),
    "poisoned heart": _d("curse", 14, "Make a foe vulnerable to poison."),
    "epidermal peel": _d("curse", 14, "Make a foe vulnerable to acid."),
    "soul of the sinner": _d("curse", 14, "Make a foe vulnerable to holy magic."),
    "soul of the saint": _d("curse", 14, "Make a foe vulnerable to unholy magic."),
    "boiling blood": _d("curse", 14, "Make a foe vulnerable to fire."),
    "veins of ice": _d("curse", 14, "Make a foe vulnerable to cold."),
    "weakened body": _d("curse", 14, "Make a foe vulnerable to blows."),
    "master of vulnerability": _d("passive", 0, "Vulnerability curses last longer."),
    "find weakness": _d("scout_abjurer", 5, "Reveal a foe's weaknesses."),
    "chameleon energy blast": _d("attack", 14, "A blast that shifts to the best damage type.", 24, 34),
    "mastery of reflection": _d("passive", 0, "Reflections return more damage."),
    "enhance abjuration": _d("passive", 0, "Shields absorb more."),
    "lesser holy shield": _d("shield", 10, "Lesser shield against holy harm."),
    "lesser unholy shield": _d("shield", 10, "Lesser shield against unholy harm."),
    "lengthen abjuration": _d("passive", 0, "Shields last longer."),
    "strengthen abjuration": _d("passive", 0, "Shields resist dispelling."),
    # Guardians and Master of Disruption
    "greater holy shield": _d("shield", 16, "Greater shield against holy harm."),
    "greater unholy shield": _d("shield", 16, "Greater shield against unholy harm."),
    "wall of force": _d("utility", 20, "Block one exit."),
    "party remove shields": _d("utility", 10, "Clear the party's shields."),
    "party shield": _d("party_shield", 22, "Iron will or aura of force on the whole party."),
    "party lesser shield": _d("party_shield", 24, "A lesser shield of the tuned type on the party."),
    "party greater shield": _d("party_shield", 30, "A greater shield of the tuned type on the party."),
    "remove vulnerabilities": _d("utility", 10, "Clear vulnerability curses."),
    "constricted throat": _d("curse", 20, "Choking vulnerability, harsh on big bosses."),
    "crushed brains": _d("curse", 20, "Psionic vulnerability, harsh on big bosses."),
    "metallic skin": _d("curse", 20, "Lightning vulnerability, harsh on big bosses."),
    "magical weakness": _d("curse", 20, "Magic vulnerability, harsh on big bosses."),
    "emaciated blood": _d("curse", 20, "Poison vulnerability, harsh on big bosses."),
    "disruption lore": _d("passive", 0, "Disruption curses bite deeper."),
    "weaken willpower": _d("curse", 18, "Make a foe easier to stun, within a cap."),
    "corroded body": _d("curse", 20, "Acid vulnerability, harsh on big bosses."),
    "unholy spirit": _d("curse", 20, "Holy vulnerability, harsh on big bosses."),
    "holy mind": _d("curse", 20, "Unholy vulnerability, harsh on big bosses."),
    "burning skin": _d("curse", 20, "Fire vulnerability, harsh on big bosses."),
    "freezing blood": _d("curse", 20, "Cold vulnerability, harsh on big bosses."),
    "brittle limbs": _d("curse", 20, "Physical vulnerability, harsh on big bosses."),
}

# Abilities that already exist in HOLM and are reused as is.
REUSED = frozenset((
    "arcane light", "hand of balance", "attack", "cure light wounds", "staff mastery",
    "arrow of light", "armor of faith", "minor refresh", "quick chant", "magic dart",
    "magic blast", "consecrate ground", "prayer for mankind", "chant of the high priest",
    "aura of healing", "major refresh", "greater physical shield",
))

# ------------------------------------------------------------------ prose pools
HEAL_LINES = (
    "Warm light settles into the wound and decides it has overstayed.",
    "The torn skin closes with the quiet competence of a good tailor.",
    "You speak the old words, and the flesh remembers how it used to be.",
    "A pale gold glow sinks in, unhurried and entirely sure of itself.",
    "The bleeding stops, as if embarrassed to have started.",
    "Light pools in the injury and leaves it looking almost respectable.",
    "You lay the blessing down gently, and the bruise reconsiders.",
    "The wound knits shut like a book closed by a careful librarian.",
    "Dawn coloured light runs along the cut and seals it behind itself.",
    "Something kind and bright moves through the hurt and tidies up.",
    "The pain loosens its grip, grumbling, and wanders off.",
    "You mend what the monster undid, without any fuss at all.",
    "Soft radiance fills the gash the way water fills a footprint.",
    "The flesh draws together with a faint sound like a sigh.",
    "A blessing lands, and the injury quietly resigns.",
    "You coax the body back toward whole, one patient glow at a time.",
    "Light finds the damage and files it under finished.",
    "The hurt fades like frost in a patch of morning sun.",
    "You close the wound as neatly as a clerk closes a ledger.",
    "Golden warmth spreads, and the body agrees to keep going.",
    "The injury gives up with the dignity of a tired old dog.",
    "A calm glow does the work that panic never could.",
)

REFRESH_LINES = (
    "The weariness lifts like fog off a warm field.",
    "Tired arms remember what they were for.",
    "Breath comes back, steady and a little smug.",
    "The ache in the legs packs its bags.",
    "Vigor returns, quietly, like a cat that was never gone.",
    "Heavy limbs lighten as the blessing settles in.",
    "The lungs fill properly for the first time in a while.",
    "Fatigue loosens and slides off the shoulders.",
    "Strength trickles back, then arrives all at once.",
    "The body stops complaining and gets on with it.",
    "A second wind shows up, right on time.",
    "Worn muscles unknot themselves without being asked.",
    "The weight of the fight drains away.",
    "Endurance returns like a friend who owes you money.",
    "The trembling steadies into readiness.",
    "You feel the long day step back a pace.",
    "Energy seeps back into arms that had given up asking.",
    "The knees stop negotiating and stand firm.",
    "A cool clarity runs through tired limbs.",
    "The fighter's breath evens out, ready for another round.",
    "Weariness is shown the door, politely but firmly.",
)

SHIELD_LINES = (
    "A thin shell of light settles, patient as a locked door.",
    "The ward hums once and goes still.",
    "Protection folds around you like a well worn cloak.",
    "A faint shimmer takes its post and waits.",
    "The shield sets with the calm of a drawn bolt.",
    "Light hardens into something that does not intend to move.",
    "A quiet barrier rises, unimpressed by the future.",
    "The ward clicks into place, neat as a latch.",
    "A pale shell forms and pretends it was always there.",
    "Protection gathers, layer by patient layer.",
    "The shield settles like dust after a long ride.",
    "A rim of light traces the body and stays.",
    "The ward takes hold with no drama whatsoever.",
    "A glassy calm wraps around the shoulders.",
    "The barrier stands ready, bored but attentive.",
    "Light thickens into a patient guard.",
    "The shield forms, plain and stubborn.",
    "A soft glow firms up into something dependable.",
    "The ward arrives early, as good wards do.",
    "Protection settles in and makes itself at home.",
    "A thin brightness stands between you and trouble.",
)

CURSE_LINES = (
    "The curse settles on the creature like damp on old stone.",
    "Something in the beast gives way, quietly.",
    "The monster's guard thins where the curse touches.",
    "A hairline crack opens in its resistance.",
    "The creature shivers as its defenses loosen.",
    "The curse takes root, patient and unkind.",
    "Its hide forgets how to say no.",
    "A weakness blooms where there was none.",
    "The beast's protection frays at the edges.",
    "The curse sinks in like water into dry sand.",
    "Something vital in the creature goes soft.",
    "Its armor of will develops a draft.",
    "The monster looks briefly, deeply uncomfortable.",
    "A gap opens in its defenses, just wide enough.",
    "The curse hums, pleased with its work.",
    "The creature's resistance slips like a loose knot.",
    "Weakness spreads under the skin.",
    "The beast stands a little less sure of itself.",
    "The curse marks its spot and waits for the blow.",
    "Its guard sags like an old fence.",
    "The creature is suddenly easier to hurt.",
)

HOLY_LINES = (
    "Dawn light falls like a verdict.",
    "The holy fire finds what it came for.",
    "Radiance strikes, clean and merciless.",
    "Light pours down and does not apologize.",
    "The blessing arrives as a blow.",
    "Holy fire catches like dry straw.",
    "The light burns brightest where the dark is thickest.",
    "A shaft of dawn pins the creature in place.",
    "Radiance tears through the unholy with quiet certainty.",
    "The heavens send a short, firm reply.",
    "Light strikes like a bell struck hard.",
    "Holy flame licks across the creature and stays.",
    "The dawn does not negotiate.",
    "A white glare sears the darkness out of it.",
    "Radiance lands with the weight of a cathedral door.",
    "The holy light is gentle to no one who deserves otherwise.",
    "Dawn fire writes its answer on the creature's hide.",
    "The light comes down like judgment, which it is.",
    "Holy radiance cracks across the foe.",
    "A bright, patient wrath finds its mark.",
    "The creature meets the morning, and loses.",
)


MANKIND_LINES = (
    "A warmth you did not earn settles on you. Someone named %(caster)s prayed for mankind.",
    "A quiet tide of mending washes over you. %(caster)s has prayed for mankind.",
    "Your bruises ease without asking permission. Somewhere, %(caster)s prayed for mankind.",
    "A sudden, suspiciously generous warmth finds you. %(caster)s prayed for mankind.",
    "The ache in your ribs fades a notch. %(caster)s apparently prayed for mankind.",
    "Someone named %(caster)s prayed for mankind, and you were included by mistake or mercy.",
    "A small miracle lands on your shoulders unannounced. %(caster)s prayed for mankind.",
    "Warm light drifts from nowhere in particular. %(caster)s prayed for mankind.",
    "Your cuts knit a little tighter. %(caster)s has been praying for mankind again.",
    "A polite wave of grace sweeps the realm. %(caster)s prayed for mankind.",
    "You feel better than you deserve to. %(caster)s prayed for mankind.",
    "Distant incense and clean linen cross your senses. %(caster)s prayed for mankind.",
    "A gentle pulse of warmth finds every living soul. %(caster)s prayed for mankind.",
    "Your battered hide gets a brief reprieve. %(caster)s prayed for mankind.",
    "No priest is in sight, yet your wounds close a fraction. %(caster)s prayed for mankind.",
    "A realm-wide kindness catches up to you. %(caster)s prayed for mankind.",
    "The gods answer a large request from %(caster)s, and a slice of it lands on you.",
    "You draw an easier breath. Far off, %(caster)s prayed for mankind.",
    "Warmth settles into your bones like a borrowed cloak. %(caster)s prayed for mankind.",
    "Against all local odds, something good happens to you. %(caster)s prayed for mankind.",
)

TITHE_GIVER_LINES = (
    "You send %(amount)d gold to %(healer)s. Gratitude is cheaper than a coffin.",
    "%(amount)d gold leaves your purse for %(healer)s. A fair rate for keeping your blood inside you.",
    "You tithe %(amount)d gold to %(healer)s. The gods note the gesture and move on.",
    "You pass %(amount)d gold along to %(healer)s, who earned it the hard way.",
    "%(amount)d gold departs toward %(healer)s. Cheaper than Hell, and much warmer.",
    "You send %(amount)d gold to %(healer)s with a nod of reluctant thanks.",
    "You tithe %(amount)d gold to %(healer)s. Good healers are worth keeping solvent.",
    "%(amount)d gold travels from your purse to %(healer)s. No receipt is issued.",
    "You send %(amount)d gold to %(healer)s. Your ribs approve of the expense.",
    "You tithe %(amount)d gold to %(healer)s, settling an unspoken debt.",
    "%(amount)d gold goes to %(healer)s. Consider it insurance against your next bad decision.",
    "You send %(amount)d gold to %(healer)s. Even cynics pay the person who patched them up.",
    "You tithe %(amount)d gold to %(healer)s. Coin well spent, for once.",
    "%(amount)d gold finds its way to %(healer)s. Your pulse thanks you both.",
    "You send %(amount)d gold to %(healer)s. A modest fee for staying upright.",
    "You tithe %(amount)d gold to %(healer)s, before your conscience loses its nerve.",
    "%(amount)d gold leaves your hand for %(healer)s. The realm feels slightly less ungrateful.",
    "You send %(amount)d gold to %(healer)s. Healers remember who tips and who forgets.",
    "You tithe %(amount)d gold to %(healer)s. Neither of you makes a fuss about it.",
    "You send %(amount)d gold to %(healer)s, with the quiet relief of someone still breathing.",
)

TITHE_HEALER_LINES = (
    "%(giver)s sends you a tithe of %(amount)d gold. Someone remembered who kept them upright.",
    "%(amount)d gold arrives from %(giver)s, with silent thanks for your healing.",
    "%(giver)s tithes %(amount)d gold to you. Gratitude does still exist, in small doses.",
    "Your purse grows heavier by %(amount)d gold, courtesy of %(giver)s.",
    "%(giver)s sends you %(amount)d gold in thanks. Miracles rarely pay this promptly.",
    "%(amount)d gold arrives from %(giver)s. Apparently your prayer landed well.",
    "%(giver)s tithes %(amount)d gold to you. Clean coin for clean work.",
    "A tithe of %(amount)d gold reaches you from %(giver)s.",
    "%(giver)s sends %(amount)d gold your way. Not everyone takes a healer for granted.",
    "%(amount)d gold clinks into your purse from %(giver)s, no sermon required.",
    "%(giver)s tithes %(amount)d gold to you. The altar will not complain, and neither will you.",
    "%(amount)d gold arrives from %(giver)s, settling the bill for staying alive.",
    "%(giver)s sends you %(amount)d gold. A rare case of an adventurer paying on time.",
    "You receive a %(amount)d gold tithe from %(giver)s.",
    "%(giver)s tithes %(amount)d gold to you. Your work did not go unnoticed.",
    "%(amount)d gold arrives from %(giver)s. Small mercies sometimes return in coin.",
    "%(giver)s sends you %(amount)d gold in thanks for the mending.",
    "A grateful %(giver)s sends %(amount)d gold into your purse.",
    "%(giver)s tithes %(amount)d gold to you. Virtue is its own reward, though gold helps.",
    "%(amount)d gold arrives from %(giver)s. Enough to buy fresh bandages, at least.",
)


def pick(pool, rng=None):
    return (rng or random).choice(pool)


# ------------------------------------------------------------------ registration
_REGISTERED = False


def register():
    """Add new Dawnweaver abilities to the shared guild registry and spell table."""
    global _REGISTERED
    if _REGISTERED:
        return
    from world import guilds as G

    for key, spec in SPELL_DEFS.items():
        if key in G.ALL_ABILITIES:
            continue
        passive = spec["style"] == "passive"
        entry = {
            "kind": "skill" if passive else "spell",
            "origin": "main",
            "style": "passive" if passive else spec["style"],
            "cost": spec["cost"],
            "low": spec["low"],
            "high": spec["high"],
            "chant": "lux aurorae",
            "flourish": "Dawn light gathers around your hands.",
            "element": "holy",
            "desc": spec["desc"],
            "aliases": [],
            "max_pct": 100,
        }
        G.ALL_ABILITIES[key] = entry
        if key not in G.ALL_ABILITY_ORDER:
            G.ALL_ABILITY_ORDER.append(key)
    try:
        from world import spells as S

        for key, spec in SPELL_DEFS.items():
            if spec["style"] == "passive" or key in S.SPELLS:
                continue
            S.SPELLS[key] = {
                "name": key, "aliases": [], "cost": spec["cost"], "kind": spec["style"],
                "low": spec["low"], "high": spec["high"], "chant": __import__("world.chant_data", fromlist=["words"]).words(key),
                "flourish": "Dawn light gathers around your hands.", "origin": "main",
                "element": "holy", "desc": spec["desc"], "instant": False, "outdoors_only": False,
            }
            S.SPELL_ORDER.append(key)
    except Exception:
        pass
    _REGISTERED = True


# ------------------------------------------------------------------ membership
def _cls(char):
    try:
        from world import prestige

        return prestige.char_class(char)
    except Exception:
        return getattr(char.db, "char_class", None)


def main_guilds(char):
    out = []
    for g in list(getattr(char.db, "main_guilds", None) or []):
        if g not in out:
            out.append(g)
    c = _cls(char)
    if c and c not in out:
        out.append(c)
    return out


def is_dawnweaver(char):
    return "Dawnweaver" in main_guilds(char)


def is_aegisweaver(char):
    return "Aegisweaver" in main_guilds(char)


def base_gl(char, guild):
    try:
        from world import guild_menu as GM

        return int(GM.guild_level_of(char, guild) or 0)
    except Exception:
        return int(getattr(char.db, "guild_level", 1) or 1)


def branch_levels(char):
    raw = getattr(char.db, "sub_guild_levels", None) or {}
    out = {}
    try:
        items = dict(raw).items()
    except Exception:
        items = []
    for k, v in items:
        key = str(k).lower().replace(" ", "_")
        if key in BRANCHES:
            out[key] = max(out.get(key, 0), int(v or 0))
    return out


def branch_level(char, key):
    return branch_levels(char).get(key, 0)


def _set_branch_level(char, key, level):
    raw = dict(getattr(char.db, "sub_guild_levels", None) or {})
    raw[key] = int(level)
    char.db.sub_guild_levels = raw


def _count_at(levels, keys, need):
    return sum(1 for k in keys if levels.get(k, 0) >= need)


def can_join_branch(char, key):
    if key not in BRANCHES:
        return False, "Unknown Dawnweaver path."
    name, path, tier, cap, source = BRANCHES[key]
    levels = branch_levels(char)
    if levels.get(key, 0) > 0:
        return False, "You already walk the path of the %s." % name
    if path == "healer":
        if not is_dawnweaver(char):
            return False, "Only a Dawnweaver walks the %s path." % name
        gl = base_gl(char, "Dawnweaver")
    else:
        if not is_aegisweaver(char):
            return False, "Only an Aegisweaver (Abjurer) walks the %s path." % name
        gl = base_gl(char, "Aegisweaver")
    if tier == "gamma":
        if gl < GAMMA_OPEN_GL:
            return False, "Reach Guild Level %d before joining the %s." % (GAMMA_OPEN_GL, name)
        return True, ""
    from world import guild_trees_200 as T
    source_key = str(source).lower().replace(" ", "_")
    spec = T.GUILDS_200.get(source_key) or {}
    reverse = {str(v[4]).lower().replace(" ", "_"): k for k, v in BRANCHES.items() if v[1] == path}

    def done(k):
        return levels.get(k, 0) >= BRANCHES[k][3]

    missing = []
    required = [reverse[r] for r in spec.get("requires_maxed") or [] if r in reverse]
    for r in required:
        if not done(r):
            missing.append("%s (%d/%d)" % (BRANCHES[r][0], levels.get(r, 0), BRANCHES[r][3]))
    for group in spec.get("requires_maxed_one_of") or []:
        options = [reverse[r] for r in group if r in reverse]
        if options and not any(done(r) for r in options):
            missing.append("one of " + ", ".join(BRANCHES[r][0] for r in options))
    # The higher tier still follows the tier directly below it on the guild page.
    if tier == "omicron":
        lower = [k for k, v in BRANCHES.items() if v[1] == path and v[2] == "bravo"]
        if not any(done(k) for k in lower):
            missing.append("one of " + ", ".join(BRANCHES[k][0] for k in lower))
    if missing:
        return False, "Max %s before joining %s." % (" and ".join(missing), name)
    return True, ""


def branch_step_cost(key, target_level, tree_slot=1):
    tier = BRANCHES[key][2]
    base = BRANCH_STEP_XP[tier]
    cost = base * (BRANCH_STEP_GROWTH ** max(0, target_level - 1))
    return int(round(cost)) * (10 if tree_slot >= 2 else 1)


def _tree_slot(char, path):
    try:
        from world import guild_trees_200 as T

        trees = T.active_main_trees(char)
        want = "weaver" if path == "healer" else "abjurer"
        for i, t in enumerate(trees):
            if want in str(t):
                return i + 1
        return 1 if len(trees) <= 1 else 2
    except Exception:
        return 1


def join_branch(char, key):
    ok, why = can_join_branch(char, key)
    if not ok:
        return why
    _set_branch_level(char, key, 1)
    name = BRANCHES[key][0]
    fresh = [ab for ab, lvl in BRANCH_ORDERS[key] if lvl <= 1]
    return "You join the %s. Learned: %s." % (name, ", ".join(fresh) or "nothing yet")


def advance_branch(char, key):
    if key not in BRANCHES:
        return "Unknown Dawnweaver path."
    name, path, tier, cap, _src = BRANCHES[key]
    lvl = branch_level(char, key)
    if lvl <= 0:
        return "You have not joined the %s. Use: dawnpath join %s" % (name, name.lower())
    if lvl >= cap:
        return "You are already level %d in the %s." % (lvl, name)
    nxt = lvl + 1
    need = branch_step_cost(key, nxt, _tree_slot(char, path))
    xp = int(getattr(char.db, "xp", 0) or 0)
    if xp < need:
        return "You need %d more experience to reach %s level %d." % (need - xp, name, nxt)
    char.db.xp = xp - need
    _set_branch_level(char, key, nxt)
    fresh = [ab for ab, lv in BRANCH_ORDERS[key] if lv == nxt]
    from world import openings as _openings
    if path == "abjurer" and nxt >= _openings.UNLOCK["Aegisweaver"]:
        from world import openings, guild_menu
        if not openings.learned(char):
            guild_menu.mark_learned(char, "Aegisweaver", [openings.SKILL])
            fresh = list(fresh) + [openings.SKILL]
    msg = "You advance to %s level %d (%d XP)." % (name, nxt, need)
    if fresh:
        msg += " Learned: %s." % ", ".join(fresh)
    return msg


def resolve_branch(text):
    t = (text or "").strip().lower().replace(" ", "_").replace("'", "")
    if not t:
        return None
    if t in BRANCHES:
        return t
    alias = {
        "healer": "sun_mender", "martyr": "vow_martyr", "confessor": "oath_confessor",
        "avatar": "living_avatar", "exorcist": "banisher", "shields_of_faith": "shield_of_dawn",
        "templar": "sun_templar", "high_priest": "high_prelate",
    }
    if t in alias:
        return alias[t]
    hits = [k for k, v in BRANCHES.items() if k.startswith(t) or v[0].lower().replace(" ", "_").startswith(t)]
    return hits[0] if len(hits) == 1 else None


# ------------------------------------------------------------------ known abilities
def _legacy_plan():
    try:
        from world import guild_kit_expansion as gke

        return gke.GUILD_LEVEL_PLANS
    except Exception:
        return {}


def base_unlocks(guild):
    """[(ability, guild level)] for Dawnweaver or Aegisweaver in IoM listed order.

    IoM guild levels map straight onto HOLM guild levels 1 to 20. HOLM
    abilities that are not on the IoM page keep their old unlock level.
    """
    order = WEAVER_ORDER if guild == "Dawnweaver" else ABJURER_ORDER
    out = []
    seen = set()
    for ab, lvl in order:
        if ab not in seen:
            out.append((ab, lvl))
            seen.add(ab)
    old = _legacy_plan().get(guild) or {}
    for ab, lvl in old.items():
        if ab not in seen:
            out.append((ab, int(lvl)))
            seen.add(ab)
    if "quick chant" not in seen:
        out.append(("quick chant", 12))
    return out


def known_abilities(char):
    """All Dawnweaver path abilities this character has unlocked."""
    register()
    known = []
    if is_dawnweaver(char):
        gl = base_gl(char, "Dawnweaver")
        old = _legacy_plan().get("Dawnweaver") or {}
        for ab, lvl in base_unlocks("Dawnweaver"):
            # Legacy: never take away an ability the old plan already gave.
            if lvl <= gl or (ab in old and int(old[ab]) <= gl):
                known.append(ab)
    if is_aegisweaver(char):
        gl = base_gl(char, "Aegisweaver")
        old = _legacy_plan().get("Aegisweaver") or {}
        for ab, lvl in base_unlocks("Aegisweaver"):
            if lvl <= gl or (ab in old and int(old[ab]) <= gl):
                known.append(ab)
        if gl >= 1:
            known.append("scout foe")
    for bkey, lvl in branch_levels(char).items():
        for ab, need in BRANCH_ORDERS.get(bkey, ()):
            if need <= lvl:
                known.append(ab)
    out = []
    for ab in known:
        if ab not in out:
            out.append(ab)
    return out


def knows(char, key):
    return key in known_abilities(char)


def install_known_hook():
    """Make prestige.available include Dawnweaver path abilities."""
    from world import prestige

    if getattr(prestige, "_dawnweaver_hooked", False):
        return
    orig = prestige.available

    def available(char):
        out = list(orig(char))
        try:
            for ab in known_abilities(char):
                if ab not in out:
                    out.append(ab)
        except Exception:
            pass
        return out

    prestige.available = available
    prestige._dawnweaver_hooked = True


# ------------------------------------------------------------------ buffs
class DawnBuff(BaseBuff):
    duration = 300
    refresh = True
    unique = False
    cache = {}


def _handler(obj):
    try:
        from evennia.contrib.rpg.buffs import BuffHandler

        h = getattr(obj, "buffs", None)
        if isinstance(h, BuffHandler):
            return h
        return BuffHandler(obj)
    except Exception:
        return None


def _add_buff(obj, key, data, seconds):
    h = _handler(obj)
    if h is None:
        return False
    try:
        h.add(DawnBuff, key=key, duration=seconds, to_cache=dict(data))
        return True
    except Exception:
        return False


def _get_buff(obj, key):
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


def _cache(b, key, default=None):
    try:
        return b.cache.get(key, default)
    except Exception:
        return default


SHIELD_SECONDS = 600
REFLECT_SECONDS = 300
CURSE_SECONDS = 180


def _mastery(char, key):
    try:
        from world import prestige

        return max(0, min(100, int(prestige.mastery(char, key) or 0)))
    except Exception:
        return 0


def shield_seconds(char, key):
    secs = SHIELD_SECONDS
    if knows(char, "lengthen abjuration") or knows(char, "protection ritual") or knows(char, "dedication"):
        secs = int(secs * 1.5)
    return secs


def add_shield(caster, target, shield_key):
    group, strength, category = SHIELDS[shield_key]
    if knows(caster, "enhance abjuration"):
        strength += 0.08
    strength += 0.10 * _mastery(caster, shield_key) / 100.0
    stacks = 1
    if shield_key == "aura of force":
        old = _get_buff(target, "dw_shield_aura of force")
        stacks = min(3, int(_cache(old, "stacks", 0) or 0) + 1) if old else 1
        strength = strength * stacks
    _add_buff(target, "dw_shield_" + shield_key, {
        "group": group, "strength": float(strength), "category": category,
        "stacks": stacks, "shield": shield_key,
    }, shield_seconds(caster, shield_key))


def _shield_keys(obj):
    h = _handler(obj)
    if h is None:
        return []
    try:
        return [k for k in h.all if str(k).startswith("dw_shield_")]
    except Exception:
        try:
            return [b.key for b in h.all() if str(b.key).startswith("dw_shield_")]
        except Exception:
            return []


def _type_group(dtype):
    for g, types in WARD_GROUPS.items():
        if dtype in types:
            return g
    return dtype


def _has_worn_shield(char):
    for item in list(getattr(char, "contents", []) or []):
        if getattr(getattr(item, "db", None), "worn", False) or getattr(getattr(item, "db", None), "equipped", False):
            name = (str(getattr(item, "key", "")) + " " + str(getattr(getattr(item, "db", None), "slot", "") or "")).lower()
            if "shield" in name or "buckler" in name or "aegis" in name:
                return True
    return False


def _wielded_weapon_text(char):
    for item in list(getattr(char, "contents", []) or []):
        if getattr(getattr(item, "db", None), "wielded", False):
            return (
                str(getattr(item, "key", "")) + " "
                + str(getattr(getattr(item, "db", None), "weapon_type", "") or "")
            ).lower()
    return ""


def melee_damage_mult(char, target=None):
    """Sun Templar melee skills and Dawnweaver martial buffs."""
    mult = 1.0
    wtxt = _wielded_weapon_text(char)
    if knows_passive(char, "weapon skill blunt"):
        if any(w in wtxt for w in ("mace", "hammer", "club", "staff", "flail", "maul", "blunt", "cudgel")):
            mult *= 1.15
    if knows_passive(char, "weapon skill slashing"):
        if any(w in wtxt for w in ("sword", "axe", "blade", "sabre", "scimitar", "cleaver", "slash")):
            mult *= 1.15
    if knows_passive(char, "templar rituals"):
        mult *= 1.20 if (target is not None and is_unholy_foe(target)) else 1.10
    if _get_buff(char, "dw_crusader_faith") is not None:
        mult *= 1.25 if (target is not None and is_unholy_foe(target)) else 1.18
    if _get_buff(char, "dw_consecrate_weapon") is not None:
        mult *= 1.30 if (target is not None and is_unholy_foe(target)) else 1.15
    if _get_buff(char, "dw_prayer_crusader") is not None:
        mult *= 1.12
    return mult


def extra_swing_chance(char):
    """Sun Templar doublehit extra swing chance."""
    if knows_passive(char, "doublehit"):
        return 0.25 + 0.15 * (_mastery(char, "doublehit") / 100.0)
    return 0.0


def spell_power_mult(char):
    """Dawnweaver passive & buff spell power multiplier."""
    mult = 1.0
    if _get_buff(char, "dw_prayer_enlightened") is not None:
        mult *= 1.12
    if _get_buff(char, "dw_ceremony") is not None:
        mult *= 1.15
    if knows_passive(char, "casting"):
        mult *= 1.08
    if knows_passive(char, "holy essence"):
        mult *= 1.08
    if knows_passive(char, "soul of the avatar"):
        mult *= 1.10
    if knows_passive(char, "honor of the gods"):
        mult *= 1.08
    return mult


def shield_reduction(obj, dtype):
    """Total reduction for dtype. One shield per category counts (no stacking abuse)."""
    best = {}
    general = 0.0
    for k in _shield_keys(obj):
        b = _get_buff(obj, k)
        if b is None:
            continue
        group = _cache(b, "group", "")
        cat = _cache(b, "category", "minor")
        strength = float(_cache(b, "strength", 0.0) or 0.0)
        if group == "all":
            general = max(general, strength)
            continue
        if group == dtype or group == _type_group(dtype) or dtype in WARD_GROUPS.get(group, ()):
            best[cat] = max(best.get(cat, 0.0), strength)
    total = general + sum(best.values())
    if knows_passive(obj, "strengthen abjuration") and total > 0:
        total *= 1.15
    if dtype == "physical":
        if knows_passive(obj, "tanking"):
            total += 0.10
        if knows_passive(obj, "shield parry") and (_has_worn_shield(obj) or _get_buff(obj, "dw_consecrate_shield") is not None):
            total += 0.10
        if _get_buff(obj, "dw_consecrate_shield") is not None:
            total += 0.12
    if dtype in ("unholy", "psionic", "mental") and knows_passive(obj, "firm belief"):
        total += 0.12
    loc = getattr(obj, "location", None)
    if loc is not None and float(getattr(getattr(loc, "db", None), "dawn_wall_of_force_until", 0) or 0) > time.time():
        total += 0.15
    return max(0.0, min(0.75, total))


def reflect_fraction(obj, dtype):
    b = _get_buff(obj, "dw_reflect")
    if b is None:
        return 0.0
    group = _cache(b, "group", "")
    if group != dtype and group != _type_group(dtype):
        return 0.0
    return float(_cache(b, "fraction", 0.0) or 0.0)


# ------------------------------------------------------------------ damage typing
def incoming_damage_type(mob, physical=True):
    if mob is None:
        return "physical" if physical else "magical"
    explicit = getattr(mob.db, "attack_damage_type", None)
    if explicit:
        return str(explicit).lower()
    text = (str(mob.key) + " " + str(getattr(mob.db, "short_name", "") or "")).lower()
    for word, dtype in (
        ("fire", "fire"), ("flam", "fire"), ("ember", "fire"), ("burn", "fire"),
        ("frost", "cold"), ("ice", "cold"), ("cold", "cold"), ("winter", "cold"),
        ("storm", "electric"), ("lightning", "electric"), ("shock", "electric"),
        ("acid", "acid"), ("slime", "acid"),
        ("poison", "poison"), ("venom", "poison"), ("spider", "poison"),
        ("mind", "psionic"), ("psychic", "psionic"),
        ("mage", "magical"), ("wizard", "magical"), ("caster", "magical"),
        ("demon", "unholy"), ("devil", "unholy"), ("wraith", "unholy"), ("lich", "unholy"),
    ):
        if word in text:
            return dtype
    try:
        from world import mob_reboot_kits

        prof = mob_reboot_kits.get_mob_reboot_profile(mob)
        kit = str(prof.get("guild", "")).lower()
        for word, dtype in (("fire", "fire"), ("ice", "cold"), ("storm", "electric"),
                            ("necro", "unholy"), ("mind", "psionic"), ("mage", "magical"),
                            ("evoker", "magical"), ("elemental", "fire")):
            if word in kit:
                return dtype
    except Exception:
        pass
    return "physical"


def _room_players(room):
    from world import party_system

    if room is None:
        return []
    return [o for o in list(room.contents) if party_system.is_player(o)]


def snapshot(room):
    snap = {}
    for p in _room_players(room):
        snap[p] = int(getattr(p.db, "hp", 0) or 0)
    return snap


def reconcile(snap, mob, physical=True):
    """After a monster turn, apply shields and reflections to the HP lost."""
    if not snap:
        return
    dtype = incoming_damage_type(mob, physical=physical)
    for p, before in snap.items():
        try:
            after = int(getattr(p.db, "hp", 0) or 0)
        except Exception:
            continue
        lost = before - after
        if lost <= 0:
            continue
        red = shield_reduction(p, dtype)
        if red > 0:
            back = int(round(lost * red))
            if back > 0:
                p.db.hp = after + back
                p.msg("Your shield absorbs %d %s damage." % (back, dtype))
        frac = reflect_fraction(p, dtype)
        if frac > 0 and mob is not None and int(getattr(mob.db, "hp", 0) or 0) > 0:
            refl = max(1, int(round(lost * frac)))
            mob.db.hp = int(mob.db.hp) - refl
            p.msg("Your reflection throws %d damage back at %s." % (refl, mob.db.short_name or mob.key))
        # Prayer of the martyr returns a little SP when struck.
        if _get_buff(p, "dw_shield_prayer of the martyr") is not None:
            try:
                p.db.sp = min(int(p.db.max_sp or 0), int(p.db.sp or 0) + max(1, lost // 10))
            except Exception:
                pass
        # Mind sponge absorbs incoming magical/psionic damage as SP.
        if dtype != "physical" and _get_buff(p, "dw_mind_sponge") is not None:
            try:
                sp_gain = max(1, int(round(lost * 0.15)))
                p.db.sp = min(int(p.db.max_sp or 0), int(p.db.sp or 0) + sp_gain)
                p.msg("Your mind sponge drinks %d SP from the spell." % sp_gain)
            except Exception:
                pass


# ------------------------------------------------------------------ vulnerability
def curse_bonus(mob, dtype):
    b = _get_buff(mob, "dw_curse")
    if b is None:
        return 0.0
    group = _cache(b, "group", "")
    if group != dtype and group != _type_group(dtype):
        return 0.0
    bonus = float(_cache(b, "bonus", 0.0) or 0.0)
    try:
        mx = int(getattr(mob.db, "max_hp", 0) or 0)
        boss = bool(getattr(mob.db, "boss", False) or getattr(mob.db, "is_boss", False))
        if boss or mx >= 5000:
            bonus *= 1.5
        elif mx >= 1500:
            bonus *= 1.25
    except Exception:
        pass
    return bonus


def _spell_dtype(spell):
    try:
        from world import spells

        dt = spells.spell_damage_type(spell)
    except Exception:
        dt = "magical"
    return {"arcane": "magical", "lunar": "magical", "lightning": "electric", "blood": "unholy"}.get(dt, dt)


def install_combat_hooks():
    from world import combat, spells

    if getattr(combat, "_dawnweaver_hooked", False):
        return
    orig_monster = combat._monster_attacks

    def _monster_attacks(char, target, s, room_out=None, all_engaged=None, ff_killed=None):
        room = getattr(char, "location", None)
        try:
            snap = snapshot(room)
        except Exception:
            snap = {}
        result = orig_monster(char, target, s, room_out=room_out, all_engaged=all_engaged, ff_killed=ff_killed)
        try:
            reconcile(snap, target)
        except Exception:
            pass
        return result

    combat._monster_attacks = _monster_attacks

    orig_player = combat._player_attacks

    def _player_attacks(char, target, s, room_out=None):
        before = int(getattr(target.db, "hp", 0) or 0) if target is not None else 0
        result = orig_player(char, target, s, room_out=room_out)
        try:
            _apply_curse_extra(char, target, before, "physical")
        except Exception:
            pass
        return result

    combat._player_attacks = _player_attacks

    orig_hit = spells._hit

    def _hit(char, target, amount, spell):
        try:
            bonus = curse_bonus(target, _spell_dtype(spell))
            if bonus > 0:
                amount = max(1, int(round(amount * (1.0 + bonus))))
        except Exception:
            pass
        before = int(getattr(target.db, "hp", 0) or 0)
        died = orig_hit(char, target, amount, spell)
        return died

    spells._hit = _hit

    try:
        from world import party_buffs as pb

        orig_aoe = pb.apply_aoe_damage

        def apply_aoe_damage(victim, amount, source=None):
            dtype = incoming_damage_type(source, physical=False) if source is not None else "magical"
            red = shield_reduction(victim, dtype)
            if red > 0:
                amount = max(1, int(round(amount * (1.0 - red))))
            return orig_aoe(victim, amount, source=source)

        pb.apply_aoe_damage = apply_aoe_damage
    except Exception:
        pass
    combat._dawnweaver_hooked = True


def _apply_curse_extra(char, target, before, dtype):
    if target is None:
        return
    after = int(getattr(target.db, "hp", 0) or 0)
    dealt = before - after
    if dealt <= 0 or after <= 0:
        return
    bonus = curse_bonus(target, dtype)
    if bonus <= 0:
        return
    extra = max(1, int(round(dealt * bonus)))
    target.db.hp = after - extra
    char.msg("The vulnerability opens and %d more damage gets through." % extra)
    if int(target.db.hp) <= 0:
        from world import combat

        combat.monster_died(char, target)


# ------------------------------------------------------------------ helpers
def _is_player(obj):
    try:
        from world import party_system

        return party_system.is_player(obj)
    except Exception:
        return False


def _find_player_here(char, text):
    text = (text or "").strip().lower()
    if not text or text in ("me", "self"):
        return char
    partial = None
    for obj in list(getattr(char.location, "contents", []) or []):
        if not _is_player(obj):
            continue
        name = str(obj.key).lower()
        if name == text:
            return obj
        if partial is None and name.startswith(text):
            partial = obj
    return partial


def _find_player_anywhere(char, text):
    text = (text or "").strip().lower()
    if not text:
        return None
    try:
        from evennia.objects.models import ObjectDB

        for obj in ObjectDB.objects.filter(db_key__istartswith=text):
            if _is_player(obj):
                return obj
    except Exception:
        pass
    return None


def _find_monster(char, text):
    from world import combat

    mons = [o for o in list(getattr(char.location, "contents", []) or []) if combat.is_monster(o)]
    text = (text or "").strip().lower()
    if text:
        for m in mons:
            names = (str(m.key).lower(), str(getattr(m.db, "short_name", "") or "").lower())
            if any(text in n for n in names if n):
                return m
        return None
    cur = getattr(char.ndb, "combat_target", None)
    if cur in mons:
        return cur
    return mons[0] if len(mons) == 1 else None


def _party_here(char):
    from world import party_buffs

    return party_buffs._listeners(char)


HEAL_COOLDOWN_SECONDS = 3.0
PRAYER_MANKIND_COOLDOWN_SECONDS = 1800.0
RECENT_HEALER_WINDOW_SECONDS = 600.0
PRAYER_MANKIND_XP_CAP = 25000

TEMPLE_ALTARS = {
    "solarius": ("cathedral", "altar of solarius", "sun temple", "landmark_ca", "landmark_pv"),
    "vaelora": ("altar of vaelora", "hearth shrine", "landmark_ca", "landmark_pv"),
    "kaelith": ("altar of kaelith", "moon shrine", "landmark_ca", "landmark_pv"),
    "mordrak": ("altar of mordrak", "forge altar", "landmark_ca", "landmark_pv"),
    "nyxara": ("altar of nyxara", "shadow altar", "landmark_ca", "landmark_pv"),
    "pippin": ("altar of pippin", "crate altar", "landmark_ca", "landmark_pv"),
    "vexis": ("altar of vexis", "nail shrine", "landmark_ca", "landmark_pv"),
}


def _cooldowns(char):
    from evennia.contrib.game_systems.cooldowns import CooldownHandler
    return CooldownHandler(char, db_attribute="cooldowns")


def _check_cooldown(char, cd_key, label="that"):
    try:
        cd = _cooldowns(char)
        if not cd.ready(cd_key):
            left = cd.time_left(cd_key, use_int=True)
            if left >= 60:
                mins = max(1, (left + 59) // 60)
                char.msg("You must wait about %d minute%s before casting %s again." % (
                    mins, "" if mins == 1 else "s", label))
            else:
                char.msg("Wait %d second%s before casting %s again." % (
                    max(1, left), "" if max(1, left) == 1 else "s", label))
            return False
    except Exception:
        pass
    return True


def _set_cooldown(char, cd_key, seconds):
    try:
        _cooldowns(char).add(cd_key, float(seconds))
    except Exception:
        pass


def caster_deity(char):
    """Read a character's god via db.deity, db.pantheon_god, or pantheon.primary_god."""
    db = getattr(char, "db", None)
    if db is None:
        return None
    for attr in ("deity", "god", "pantheon_god"):
        val = getattr(db, attr, None)
        if val:
            return str(val).strip().lower()
    try:
        from world import pantheon
        pg = pantheon.primary_god(char)
        if pg:
            return str(pg).strip().lower()
    except Exception:
        pass
    return None


def at_own_temple_altar(char):
    """True if char stands at an altar matching their deity (or any temple altar if no deity is set)."""
    loc = getattr(char, "location", None)
    if loc is None:
        return False
    db = getattr(loc, "db", None)
    iid = str(getattr(db, "illium_id", "") or "").lower()
    key = str(getattr(loc, "key", "") or "").lower()
    room_deity = str(getattr(db, "altar_deity", None) or getattr(db, "deity", None) or "").strip().lower()
    is_generic_altar = (
        bool(getattr(db, "is_altar", False))
        or iid in ("landmark_ca", "landmark_pv")
        or any(w in key for w in ("altar", "cathedral", "pavilion of gods", "temple", "sanctuary", "shrine"))
    )
    deity = caster_deity(char)
    if not deity:
        return is_generic_altar or bool(room_deity)
    if room_deity:
        return room_deity == deity
    markers = TEMPLE_ALTARS.get(deity, ())
    if any(m in key or m == iid for m in markers):
        return True
    if deity in key and is_generic_altar:
        return True
    return iid in ("landmark_ca", "landmark_pv")


def record_recent_healer(target, healer, window=RECENT_HEALER_WINDOW_SECONDS):
    if target is None or healer is None or target is healer:
        return
    now = time.time()
    rec = dict(getattr(target.db, "recent_healers", None) or {})
    rec = {k: float(v) for k, v in rec.items() if float(v or 0) > now}
    rec[str(healer.key).lower()] = now + float(window)
    target.db.recent_healers = rec


def _online_living_players():
    from evennia.objects.models import ObjectDB
    found = []
    for obj in ObjectDB.objects.filter(db_account__isnull=False):
        try:
            if not obj.sessions.count():
                continue
            if getattr(getattr(obj, "db", None), "is_monster", False):
                continue
            if int(getattr(obj.db, "hp", 0) or 0) <= 0:
                continue
            try:
                from world import hell_overhaul
                if hell_overhaul.is_dead_soul(obj):
                    continue
            except Exception:
                pass
            found.append(obj)
        except Exception:
            continue
    return found


def _spend(char, key):
    from world import prestige, spells

    spells.ensure_sp(char)
    cost = int(SPELL_DEFS.get(key, {}).get("cost", 6))
    try:
        cost = int(prestige.spell_cost(char, key, cost))
    except Exception:
        pass
    style = SPELL_DEFS.get(key, {}).get("style", "")
    if knows_passive(char, "healing efficiency") and style in HEAL_STYLES:
        cost = max(1, int(round(cost * 0.85)))
    if knows_passive(char, "maintain healing energy") and style in HEAL_STYLES:
        cost = max(1, int(round(cost * 0.90)))
    if knows_passive(char, "magical economy"):
        cost = max(1, int(round(cost * 0.92)))
    if _get_buff(char, "dw_prayer_enlightened") is not None:
        cost = max(1, int(round(cost * 0.85)))
    if int(char.db.sp or 0) < cost:
        char.msg("You need %d SP to cast %s. You have %d." % (cost, key, int(char.db.sp or 0)))
        return False
    char.db.sp = int(char.db.sp or 0) - cost
    try:
        prestige.practice(char, key)
    except Exception:
        pass
    return True


def knows_passive(char, key):
    return key in known_abilities(char)


HEAL_STYLES = frozenset(("heal", "party_heal", "remote_heal", "hot", "prayer_mankind"))


def _in_combat(char):
    return bool(getattr(char.ndb, "combat_target", None)) or bool(getattr(char.db, "in_combat", False))


def _heal_amount(char, key, target):
    spec = SPELL_DEFS[key]
    amount = random.randint(int(spec["low"]), int(spec["high"]))
    lvl = int(getattr(char.db, "level", 1) or 1)
    amount += lvl
    amount = int(round(amount * (1.0 + 0.5 * _mastery(char, key) / 100.0)))
    for passive, mult in (
        ("mastery of healing", 1.10),
        ("enhance healing", 1.10),
        ("holy cause", 1.08),
        ("benediction", 1.08),
        ("high priest rites", 1.12),
    ):
        if knows_passive(char, passive):
            amount = int(round(amount * mult))
    if _get_buff(target, "dw_aura_healing") is not None:
        amount = int(round(amount * 1.20))
    return max(1, amount)


def _apply_heal(char, target, amount):
    hp, mx = int(target.db.hp or 0), int(target.db.max_hp or 1)
    target.db.hp = min(mx, hp + amount)
    gained = int(target.db.hp) - hp
    excess = amount - gained
    if excess >= 4 and _get_buff(target, "dw_hot") is None:
        tick_div = 3 if knows_passive(char, "maintain healing energy") else 4
        _add_buff(target, "dw_hot", {"tick": max(1, excess // tick_div), "left": 4}, 16)
    if target is not char and (gained > 0 or amount > 0):
        record_recent_healer(target, char)
    return gained


def _ep(obj):
    try:
        from world import combat

        combat.ensure_ep(obj)
    except Exception:
        pass
    return int(getattr(obj.db, "ep", 0) or 0), int(getattr(obj.db, "max_ep", 60) or 60)


def _apply_refresh(target, amount):
    ep, mx = _ep(target)
    target.db.ep = min(mx, ep + amount)
    return int(target.db.ep) - ep


def _refresh_amount(char, key):
    base = {"minor refresh": 10, "refresh": 20, "major refresh": 35, "refresh companions": 18,
            "invigorate companions": 26, "prayer for refreshment": 18, "restore": 6}.get(key, 15)
    return int(round(base * (1.0 + 0.5 * _mastery(char, key) / 100.0))) + int(getattr(char.db, "level", 1) or 1) // 2


def is_unholy_foe(mob):
    try:
        from world import corpse_ecosystem

        if corpse_ecosystem.is_undead_monster(mob):
            return True
    except Exception:
        pass
    text = (str(mob.key) + " " + str(getattr(mob.db, "short_name", "") or "")).lower()
    return any(w in text for w in ("demon", "devil", "fiend", "imp", "undead", "skeleton", "zombie", "ghost", "wraith", "lich"))


# ------------------------------------------------------------------ resurrection
RES_OFFER_SECONDS = 180


def offer_resurrection(healer, target, gentle=False):
    from world import hell_overhaul

    if target is None or not _is_player(target):
        return "Offer resurrection to which fallen player?"
    if target is healer:
        return "You cannot resurrect yourself."
    if not hell_overhaul.is_dead_soul(target):
        return "%s is not dead." % target.key
    if _in_combat(healer):
        return "You cannot perform a resurrection in the middle of a fight."
    target.db.dawn_res_offer = {"from": healer.id, "name": healer.key, "at": time.time(), "gentle": gentle}
    healer.msg("You offer %s a way back from Hell. They may type accept resurrection." % target.key)
    target.msg("%s offers to bring you back from Hell. Type accept resurrection to return, or decline resurrection." % healer.key)
    return None


def accept_resurrection(char):
    from world import hell_overhaul

    offer = getattr(char.db, "dawn_res_offer", None)
    if not offer:
        return "Nobody has offered you a resurrection."
    if time.time() - float(offer.get("at", 0)) > RES_OFFER_SECONDS:
        char.db.dawn_res_offer = None
        return "That offer has faded."
    if not hell_overhaul.is_dead_soul(char):
        char.db.dawn_res_offer = None
        return "You are not dead."
    from evennia.objects.models import ObjectDB

    healer = ObjectDB.objects.filter(id=offer.get("from")).first()
    dest = getattr(healer, "location", None) if healer is not None else None
    if dest is None:
        dest = getattr(char.db, "death_site", None)
    char.db.dawn_res_offer = None
    hell_overhaul.finish_return(char)
    if dest is not None:
        char.move_to(dest, quiet=True)
    # No harsh XP loss: HOLM keeps resurrection gentle.
    char.msg("Light takes hold of you, and you wake beside %s." % (offer.get("name") or "your healer"))
    if healer is not None and dest is not None:
        dest.msg_contents("%s returns from Hell in a breath of dawn light." % char.key, exclude=[char])
        healer.msg("%s accepted your resurrection." % char.key)
    try:
        char.execute_cmd("look")
    except Exception:
        pass
    return None


# ------------------------------------------------------------------ cast handling
def _resolve_key(words):
    for n in range(min(6, len(words)), 0, -1):
        cand = " ".join(words[:n]).lower().replace("_", " ")
        if cand in SPELL_DEFS or cand in GROUP_ALIASES or cand in ("tune shield", "guild shield"):
            return cand, words[n:]
    return None, words


def handle_cast(char, args):
    """Return True if this cast was a Dawnweaver path spell and was handled."""
    register()
    args = (args or "").strip()
    if not args:
        return False
    key = None
    target_text = ""
    try:
        from world import spells as _sp
        src, parsed_key, parsed_target = _sp.parse_cast_invocation(args)
        if src == "dawnweaver" and parsed_key is not None:
            key = parsed_key
            target_text = parsed_target
    except Exception:
        pass
    if key is None:
        words = args.split()
        if words and words[0].lower() in ("spell",) and len(words) > 1:
            words = words[1:]
        key, rest = _resolve_key(words)
        if key is None:
            return False
        target_text = " ".join(rest).strip()
        if target_text.lower().startswith(("at ", "on ", "with ")):
            target_text = target_text.split(None, 1)[1] if len(target_text.split(None, 1)) > 1 else ""

    if key in ("tune shield", "guild shield"):
        if not knows(char, "party shield") and not knows(char, "party lesser shield"):
            char.msg("Only a Guardian tunes the guild shield.")
            return True
        t = target_text.lower().replace("with ", "").strip()
        if t not in ("physical", "elemental", "mental", "fire", "cold", "acid", "electric", "poison", "magical", "psionic", "holy", "unholy"):
            char.msg("Tune the guild shield to which type? Try: cast tune shield elemental")
            return True
        char.db.dawn_tuned_shield = t
        char.msg("You tune your guild shield to %s." % t)
        return True

    if key in GROUP_ALIASES:
        chosen = next((s for s in GROUP_ALIASES[key] if knows(char, s)), None)
        if chosen is None:
            char.msg("You do not know a %s yet." % key)
            return True
        key = chosen

    if not knows(char, key):
        # Existing HOLM spells keep their normal handling.
        if key in REUSED:
            return False
        try:
            from world import spells

            if key in spells.SPELLS and key not in SPELL_DEFS:
                return False
        except Exception:
            pass
        char.msg("You have not learned %s yet." % key)
        return True

    spec = SPELL_DEFS.get(key)
    if spec is None:
        return False
    style = spec["style"]
    if style == "passive":
        char.msg("%s is a passive art. It works on its own." % key.capitalize())
        return True

    try:
        from world import spell_chant

        if spell_chant.blocked(char):
            return True
    except Exception:
        pass

    try:
        from world import underwater_magic

        fizzle = underwater_magic.underwater_block(char, key, spec)
    except Exception:
        fizzle = None
    if fizzle:
        char.msg(fizzle)
        return True

    if style in ("heal", "party_heal", "hot", "remote_heal", "restore_body"):
        if not _check_cooldown(char, "dw_heal", label=key):
            return True

    if style == "prayer_mankind":
        if not _check_cooldown(char, "prayer_for_mankind", label="prayer for mankind"):
            return True
        if not _spend(char, key):
            return True
        _set_cooldown(char, "prayer_for_mankind", PRAYER_MANKIND_COOLDOWN_SECONDS)
        at_altar = at_own_temple_altar(char)
        altar_mult = 1.5 if at_altar else 1.0
        players = _online_living_players()
        if char not in players and int(getattr(char.db, "hp", 0) or 0) > 0:
            players.append(char)
        healed_count = 0
        for p in players:
            amt = int(round(_heal_amount(char, key, p) * altar_mult))
            gained = _apply_heal(char, p, amt)
            healed_count += 1
            if p is not char:
                record_recent_healer(p, char, window=RECENT_HEALER_WINDOW_SECONDS)
                line = pick(MANKIND_LINES) % {"caster": char.key}
                if gained > 0:
                    p.msg("%s (+%d HP, %d/%d)" % (line, gained, int(p.db.hp), int(p.db.max_hp)))
                else:
                    p.msg(line)
        lvl = max(1, int(getattr(char.db, "level", 1) or 1))
        xp_per = max(25, 25 * lvl)
        xp_gain = min(PRAYER_MANKIND_XP_CAP, min(healed_count, 20) * xp_per)
        if xp_gain > 0:
            char.db.xp = int(getattr(char.db, "xp", 0) or 0) + xp_gain
        altar_note = " Standing at your temple altar strengthens the prayer by half." if at_altar else ""
        char.msg(
            "You lift a prayer for mankind across the realm.%s %d living soul%s feel its warmth (+%d XP)."
            % (altar_note, healed_count, "" if healed_count == 1 else "s", xp_gain)
        )
        return True

    if style == "heal":
        target = _find_player_here(char, target_text)
        if target is None:
            char.msg("You see no %s here to heal." % target_text)
            return True
        if int(target.db.hp or 0) >= int(target.db.max_hp or 1):
            char.msg("%s is already at full health." % ("You" if target is char else target.key))
            return True
        if not _spend(char, key):
            return True
        _set_cooldown(char, "dw_heal", HEAL_COOLDOWN_SECONDS)
        amount = _heal_amount(char, key, target)
        gained = _apply_heal(char, target, amount)
        line = pick(HEAL_LINES)
        if target is char:
            char.msg("%s You restore %d HP (%d/%d)." % (line, gained, int(char.db.hp), int(char.db.max_hp)))
        else:
            char.msg("%s You heal %s for %d HP." % (line, target.key, gained))
            target.msg("%s %s heals you for %d HP (%d/%d)." % (line, char.key, gained, int(target.db.hp), int(target.db.max_hp)))
        return True

    if style in ("refresh", "eot"):
        target = _find_player_here(char, target_text)
        if target is None:
            char.msg("You see no %s here." % target_text)
            return True
        if not _spend(char, key):
            return True
        if style == "eot":
            _add_buff(target, "dw_eot", {"tick": _refresh_amount(char, key)}, 20)
            char.msg("You lay %s on %s. Endurance returns bit by bit." % (key, "yourself" if target is char else target.key))
            return True
        gained = _apply_refresh(target, _refresh_amount(char, key))
        line = pick(REFRESH_LINES)
        char.msg("%s %s recovers %d endurance." % (line, "You" if target is char else target.key, gained))
        if target is not char:
            target.msg("%s %s restores %d of your endurance." % (line, char.key, gained))
        return True

    if style == "hot":
        target = _find_player_here(char, target_text)
        if target is None:
            char.msg("You see no %s here." % target_text)
            return True
        if not _spend(char, key):
            return True
        _set_cooldown(char, "dw_heal", HEAL_COOLDOWN_SECONDS)
        _add_buff(target, "dw_hot", {"tick": random.randint(spec["low"], spec["high"]) + 2, "left": 5}, 20)
        if target is not char:
            record_recent_healer(target, char)
        char.msg("You lay %s on %s. The mending continues for a while." % (key, "yourself" if target is char else target.key))
        return True

    if style == "restore_body":
        if _in_combat(char):
            char.msg("Body restoration only works out of combat.")
            return True
        if not _spend(char, key):
            return True
        char.db.hp = int(char.db.max_hp or 1)
        _ep(char)
        char.db.ep = int(char.db.max_ep or 60)
        char.msg("Body and breath are restored in full.")
        return True

    if style == "cleanse":
        target = _find_player_here(char, target_text)
        if target is None:
            char.msg("You see no %s here." % target_text)
            return True
        if not _spend(char, key):
            return True
        cleared = []
        for attr in ("poisoned", "poison", "diseased", "disease", "scarred", "scars"):
            if getattr(target.db, attr, None):
                setattr(target.db, attr, None if attr in ("poison", "disease", "scars") else False)
                cleared.append(attr)
        char.msg("You cast %s on %s.%s" % (key, "yourself" if target is char else target.key,
                                           " It lifts: %s." % ", ".join(cleared) if cleared else " Nothing clung to them."))
        return True

    if style == "resurrect":
        target = _find_player_anywhere(char, target_text)
        if not _spend_check(char, key):
            return True
        msg = offer_resurrection(char, target, gentle=(key == "revive dead"))
        if msg:
            char.msg(msg)
            return True
        _spend(char, key)
        return True

    if style == "resurrect_party":
        from world import hell_overhaul

        if not _spend_check(char, key):
            return True
        offered = 0
        for m in _party_here(char):
            if m is not char and hell_overhaul.is_dead_soul(m):
                offer_resurrection(char, m, gentle=True)
                offered += 1
        # Fallen companions may be in Hell, so look across the party.
        try:
            from world import party_system

            party = party_system.party_of(char)
            for m in (party_system.members_of(party) if party else []):
                if m is not char and m.location != char.location and hell_overhaul.is_dead_soul(m):
                    offer_resurrection(char, m, gentle=True)
                    offered += 1
        except Exception:
            pass
        if offered:
            _spend(char, key)
        else:
            char.msg("No fallen companion needs reviving.")
        return True

    if style in ("party_heal", "party_refresh"):
        if not _spend(char, key):
            return True
        if style == "party_heal":
            _set_cooldown(char, "dw_heal", HEAL_COOLDOWN_SECONDS)
        members = _party_here(char)
        line = pick(HEAL_LINES if style == "party_heal" else REFRESH_LINES)
        parts = []
        for m in members:
            if style == "party_heal":
                gained = _apply_heal(char, m, _heal_amount(char, key, m))
            else:
                gained = _apply_refresh(m, _refresh_amount(char, key))
            parts.append("%s +%d" % (m.key, gained))
        char.msg("%s %s: %s." % (line, key.capitalize(), ", ".join(parts)))
        for m in members:
            if m is not char:
                m.msg("%s %s casts %s over the party." % (line, char.key, key))
        return True

    if style in ("sacrifice_hp", "sacrifice_ep", "sacrifice_sp"):
        target = _find_player_here(char, target_text)
        if target is None or target is char:
            char.msg("Sacrifice to which ally here?")
            return True
        mult = 1.25 if knows_passive(char, "martyr strength") else 1.0
        if style == "sacrifice_hp":
            give = max(1, int(int(char.db.hp or 0) * 0.25))
            if int(char.db.hp or 0) - give < 1:
                char.msg("You are too hurt to give health away.")
                return True
            char.db.hp = int(char.db.hp) - give
            got = _apply_heal(char, target, int(give * mult))
        elif style == "sacrifice_ep":
            ep, _mx = _ep(char)
            give = max(1, int(ep * 0.30))
            char.db.ep = ep - give
            got = _apply_refresh(target, int(give * mult))
        else:
            sp = int(char.db.sp or 0)
            give = max(1, int(sp * 0.30))
            char.db.sp = sp - give
            target.db.sp = min(int(target.db.max_sp or 0), int(target.db.sp or 0) + int(give * mult))
            got = int(give * mult)
        char.msg("You give %d of your own strength to %s, who gains %d." % (give, target.key, got))
        target.msg("%s gives you %d from their own strength." % (char.key, got))
        return True

    if style == "link":
        target = _find_player_here(char, target_text)
        if target is None or target is char:
            char.msg("Link with which ally here?")
            return True
        if not _spend(char, key):
            return True
        _add_buff(target, "dw_link", {"with": char.id, "share": 0.30 if key == "share suffering" else 0.20}, 300)
        char.msg("You bind yourself to %s with %s." % (target.key, key))
        target.msg("%s binds to you with %s." % (char.key, key))
        return True

    if style == "presence":
        if not _spend(char, key):
            return True
        for m in _party_here(char):
            _add_buff(m, "dw_presence", {"regen": 0.25}, 600)
        char.msg("Your martyric presence settles over the party. Recovery quickens.")
        return True

    if style in ("remote_heal", "remote_refresh", "remote_buff"):
        target = _find_player_anywhere(char, target_text)
        if target is None:
            char.msg("Pray for whom?")
            return True
        if not _spend(char, key):
            return True
        chance = 0.75 + (0.15 if knows_passive(char, "pious words") or knows_passive(char, "sincerity of prayers") else 0)
        if getattr(getattr(char.location, "db", None), "consecrated", False):
            chance += 0.10
        if random.random() > min(0.98, chance):
            char.msg("You pray, but your prayer goes unanswered this time.")
            return True
        if style == "remote_heal":
            gained = _apply_heal(char, target, _heal_amount(char, key, target))
            if key == "prayer for replenishment":
                _apply_refresh(target, _refresh_amount(char, "refresh"))
            char.msg("Your prayer reaches %s and restores %d HP." % (target.key, gained))
            target.msg("You receive a heal from the Gods as %s prays for you." % char.key)
        elif style == "remote_refresh":
            gained = _apply_refresh(target, _refresh_amount(char, key))
            char.msg("Your prayer refreshes %s by %d endurance." % (target.key, gained))
            target.msg("%s prays for your refreshment (+%d endurance)." % (char.key, gained))
        else:
            if key == "prayer for the crusader":
                _add_buff(target, "dw_prayer_crusader", {"melee_mult": 1.12}, 600)
                char.msg("Your prayer for the crusader sharpens %s's strikes from afar." % target.key)
                target.msg("%s prays for the crusader. Your weapon feels steadier (+12%% melee)." % char.key)
            elif key == "prayer for the enlightened":
                _add_buff(target, "dw_prayer_enlightened", {"spell_mult": 1.12, "sp_mult": 0.85}, 600)
                char.msg("Your prayer for the enlightened steadies %s's mind from afar." % target.key)
                target.msg("%s prays for the enlightened. Your spells hit harder and cost less." % char.key)
            else:
                _add_buff(target, "dw_bless_" + key, {"power": 0.10}, 600)
                char.msg("Your %s reaches %s." % (key, target.key))
                target.msg("%s blesses you with %s." % (char.key, key))
        return True

    if style == "shield":
        target = _find_player_here(char, target_text)
        if target is None and key == "prayer for protection":
            target = _find_player_anywhere(char, target_text)
        if target is None:
            char.msg("You see no %s here." % target_text)
            return True
        if not _spend(char, key):
            return True
        add_shield(char, target, key)
        line = pick(SHIELD_LINES)
        group = SHIELDS[key][0]
        who = "yourself" if target is char else target.key
        char.msg("%s You raise %s on %s (%s)." % (line, key, who, group))
        if target is not char:
            target.msg("%s %s raises %s on you." % (line, char.key, key))
        return True

    if style == "party_shield":
        if not _spend(char, key):
            return True
        tuned = getattr(char.db, "dawn_tuned_shield", None) or "elemental"
        if key == "party shield":
            shield = "aura of force"
        else:
            prefix = "greater" if key == "party greater shield" else "lesser"
            cand = "%s %s shield" % (prefix, tuned)
            shield = cand if cand in SHIELDS else "%s fire shield" % prefix
            if shield not in SHIELDS:
                shield = "lesser fire shield"
        members = _party_here(char)
        for m in members:
            add_shield(char, m, shield)
        char.msg("%s You raise %s over the party (%s)." % (pick(SHIELD_LINES), shield, tuned))
        return True

    if style == "iron_will":
        target = _find_player_here(char, target_text)
        if target is None:
            char.msg("You see no %s here." % target_text)
            return True
        if not _spend(char, key):
            return True
        _add_buff(target, "dw_iron_will", {"stun_down": 0.25}, SHIELD_SECONDS)
        char.msg("Iron will settles on %s. Stuns are less likely to land." % ("you" if target is char else target.key))
        return True

    if style == "reflect":
        target = _find_player_here(char, target_text)
        if target is None:
            char.msg("You see no %s here." % target_text)
            return True
        if not _spend(char, key):
            return True
        frac = 0.20 + 0.10 * _mastery(char, key) / 100.0
        if knows_passive(char, "mastery of reflection") or knows_passive(char, "quccata"):
            frac += 0.08
        _add_buff(target, "dw_reflect", {"group": REFLECTIONS[key], "fraction": frac}, REFLECT_SECONDS)
        char.msg("You set %s on %s. It reflects %s damage but does not protect." % (
            key, "yourself" if target is char else target.key, REFLECTIONS[key]))
        return True

    if style == "curse":
        mob = _find_monster(char, target_text)
        if mob is None:
            char.msg("Curse which monster here?")
            return True
        if not _spend(char, key):
            return True
        secs = CURSE_SECONDS * (1.5 if knows_passive(char, "master of vulnerability") else 1.0)
        if key == "weaken willpower":
            _add_buff(mob, "dw_weaken_will", {"stun_up": 0.15}, secs)
            char.msg("%s %s is easier to stun for a while." % (pick(CURSE_LINES), (mob.db.short_name or mob.key).capitalize()))
            return True
        bonus = 0.25 if key in DISRUPTION_CURSES else 0.15
        if knows_passive(char, "disruption lore"):
            bonus += 0.05
        _add_buff(mob, "dw_curse", {"group": CURSES[key], "bonus": bonus, "curse": key}, int(secs))
        if key in DISRUPTION_CURSES:
            chip = max(1, int(int(mob.db.max_hp or 10) * 0.01))
            mob.db.hp = max(1, int(mob.db.hp or 1) - chip)
        char.msg("%s %s becomes vulnerable to %s." % (
            pick(CURSE_LINES), (mob.db.short_name or mob.key).capitalize(), CURSES[key]))
        return True

    if style in ("scout", "scout_abjurer"):
        return _scout(char, key, target_text, style)

    if style in ("holy_attack", "attack"):
        return _holy_attack(char, key, target_text, aoe=False)

    if style == "holy_aoe":
        return _holy_attack(char, key, target_text, aoe=True)

    if style == "lay_hands":
        if _in_combat(char):
            char.msg("Lay hands only works out of combat.")
            return True
        target = _find_player_here(char, target_text)
        if target is None:
            char.msg("Lay hands on whom?")
            return True
        ep, _mx = _ep(char)
        cost = max(5, ep // 5)
        if ep < cost:
            char.msg("You are too tired to lay hands.")
            return True
        char.db.ep = ep - cost
        gain = 10 + int(getattr(char.db, "level", 1) or 1)
        target.db.sp = min(int(target.db.max_sp or 0), int(target.db.sp or 0) + gain)
        char.msg("You lay hands on %s and restore %d SP." % ("yourself" if target is char else target.key, gain))
        return True

    if style == "regen":
        target = char if style == "regen" and key == "avatar regeneration" else _find_player_here(char, target_text)
        if target is None:
            char.msg("You see no %s here." % target_text)
            return True
        if not _spend(char, key):
            return True
        _add_buff(target, "dw_regen", {"mult": 1.5}, 600)
        char.msg("Regeneration quickens in %s." % ("you" if target is char else target.key))
        return True

    if style == "sacrifice_spirit":
        target = _find_player_here(char, target_text)
        if target is None or target is char:
            char.msg("Take the mortal wound for which ally?")
            return True
        if not _spend(char, key):
            return True
        _add_buff(target, "dw_spirit_guard", {"by": char.id}, 300)
        char.msg("You vow to take one mortal wound meant for %s." % target.key)
        return True

    if style == "shelter":
        if not _spend(char, key):
            return True
        room = char.location
        room.db.dawn_shelter_until = time.time() + 120
        for p in _room_players(room):
            _apply_heal(char, p, 5 + int(getattr(char.db, "level", 1) or 1))
        char.msg("A shelter seals the room. Those inside mend a little.")
        return True

    if style == "buff_self":
        if not _spend(char, key):
            return True
        if key == "death ritual":
            _add_buff(char, "dw_death_ritual", {"room": getattr(char.location, "id", None)}, 1800)
            char.msg("You bind a death ritual here. If you fall, it may bring you back once.")
            return True
        if key == "ceremony":
            _add_buff(char, "dw_ceremony", {"spell_mult": 1.15}, 300)
            char.msg("You hold a quiet ceremony. Your spells land harder for the next five minutes.")
            return True
        if key == "infravision":
            _add_buff(char, "dw_infravision", {"infravision": True}, 600)
            char.db.infravision_until = time.time() + 600
            char.msg("Warmth shifts into sight. Living shapes glow faintly in the dark.")
            return True
        if key == "faith of the crusader":
            _add_buff(char, "dw_crusader_faith", {"melee_mult": 1.18, "unholy_mult": 1.25}, 600)
            char.msg("Faith of the crusader settles into your sword arm. Your strikes bite harder.")
            return True
        if key == "mind sponge":
            _add_buff(char, "dw_mind_sponge", {"absorb": 0.15}, 600)
            char.msg("Your mind turns absorbent. Incoming magic will feed your spell points.")
            return True
        _add_buff(char, "dw_self_" + key, {"power": 0.10}, 300)
        char.msg("You steady yourself with %s." % key)
        return True

    if style == "utility":
        return _utility(char, key, target_text)

    return False


def _spend_check(char, key):
    from world import spells

    spells.ensure_sp(char)
    cost = int(SPELL_DEFS.get(key, {}).get("cost", 6))
    if int(char.db.sp or 0) < cost:
        char.msg("You need %d SP to cast %s. You have %d." % (cost, key, int(char.db.sp or 0)))
        return False
    return True


def _scout(char, key, target_text, style):
    if key == "identify":
        char.msg("Identify works on items you hold. Try look <item>.")
        return True
    mob = _find_monster(char, target_text)
    if key in ("know alignment", "estimate worth") and mob is None:
        p = _find_player_here(char, target_text)
        if p is not None and target_text:
            if not _spend(char, key):
                return True
            char.msg("%s is level %d." % (p.key, int(getattr(p.db, "level", 1) or 1)))
            return True
    if mob is None:
        char.msg("Study which monster here?")
        return True
    if not _spend(char, key):
        return True
    name = str(mob.db.short_name or mob.key)
    lines = ["You study %s." % name]
    if key == "know alignment":
        lines.append("Nature: %s." % ("unholy" if is_unholy_foe(mob) else "worldly"))
    if key == "estimate worth":
        lines.append("Power: level %d, %d HP." % (int(mob.db.level or 1), int(mob.db.max_hp or 0)))
    if style == "scout_abjurer" or key == "determine effectiveness":
        dtype = incoming_damage_type(mob)
        lines.append("Its attacks look like %s damage." % dtype)
        lines.append("Matching ward: %s shield." % dtype)
        try:
            from world import party_buffs

            weak, resist, traits = party_buffs.vulnerabilities_of(mob)
            lines.append("Weak to: " + (", ".join(sorted(weak)) if weak else "nothing you can sense"))
            lines.append("Resists: " + (", ".join(sorted(resist)) if resist else "nothing in particular"))
        except Exception:
            pass
        try:
            from world import mob_reboot_kits

            lines.extend(mob_reboot_kits.format_mob_scout_lines(mob, detailed=True))
        except Exception:
            pass
    if knows_passive(char, "essence eye"):
        lines.append("Essence eye: %d/%d HP." % (int(mob.db.hp or 0), int(mob.db.max_hp or 0)))
    char.msg("\n".join(lines))
    return True


def _holy_attack(char, key, target_text, aoe=False):
    from world import combat, spells

    spec = SPELL_DEFS[key]
    pool = [o for o in list(char.location.contents) if combat.is_monster(o) and int(o.db.hp or 0) > 0]
    if aoe:
        targets = pool
        if not targets:
            char.msg("There is no monster here.")
            return True
    else:
        mob = _find_monster(char, target_text)
        if mob is None:
            char.msg("Cast %s at which monster?" % key)
            return True
        targets = [mob]
    if not _spend(char, key):
        return True
    for mob in targets:
        amount = random.randint(int(spec["low"]), int(spec["high"])) + int(getattr(char.db, "level", 1) or 1) * 2
        amount = int(round(amount * (1.0 + 0.6 * _mastery(char, key) / 100.0)))
        if knows_passive(char, "high energy focus"):
            amount = int(round(amount * 1.15))
        amount = int(round(amount * spell_power_mult(char)))
        holy = style_holy(key)
        if holy and is_unholy_foe(mob):
            amount = int(round(amount * (1.8 if knows_passive(char, "exorcism") else 1.6)))
        bonus = curse_bonus(mob, "holy" if holy else "magical")
        if bonus > 0:
            amount = int(round(amount * (1.0 + bonus)))
        mob.db.hp = int(mob.db.hp) - amount
        line = pick(HOLY_LINES) if holy else "Force strikes home."
        char.msg("%s Your %s hits %s for %d." % (line, key, mob.db.short_name or mob.key, amount))
        if int(mob.db.hp) <= 0:
            combat.monster_died(char, mob, via_spell=True)
        else:
            try:
                combat.engage_foes(char, [mob], announce=False)
            except Exception:
                pass
    return True


def style_holy(key):
    return SPELL_DEFS.get(key, {}).get("style") in ("holy_attack", "holy_aoe")


def _conjure_dawn_item(char, key, desc, item_kind="misc", extra=None):
    from evennia.utils.create import create_object
    obj = create_object("typeclasses.items.GameItem", key=key, location=char)
    obj.db.desc = desc
    obj.db.item_kind = item_kind
    obj.db.conjured = True
    obj.db.reboot_bound = True
    for k, v in (extra or {}).items():
        setattr(obj.db, k, v)
    return obj


def _utility(char, key, target_text):
    if key == "remove shields" and _in_combat(char):
        char.msg("Remove shields only works out of combat.")
        return True
    if key == "return to sanctuary" and _in_combat(char):
        char.msg("You cannot return to sanctuary while locked in combat.")
        return True
    if not _spend(char, key):
        return True
    if key == "remove shields":
        target = _find_player_here(char, target_text) or char
        h = _handler(target)
        for k in _shield_keys(target):
            try:
                h.remove(k)
            except Exception:
                pass
        char.msg("The shields on %s fade." % ("you" if target is char else target.key))
    elif key == "party remove shields":
        for m in _party_here(char):
            h = _handler(m)
            for k in _shield_keys(m):
                try:
                    h.remove(k)
                except Exception:
                    pass
        char.msg("The party's shields fade.")
    elif key == "nohexeqekor":
        target = _find_player_here(char, target_text) or char
        try:
            _handler(target).remove("dw_reflect")
        except Exception:
            pass
        char.msg("The reflection on %s fades." % ("you" if target is char else target.key))
    elif key == "remove vulnerabilities":
        targets = _party_here(char) if not target_text else [_find_player_here(char, target_text) or char]
        cleared = 0
        for t in targets:
            h = _handler(t)
            for bkey in ("dw_curse", "dw_weaken_will"):
                if _get_buff(t, bkey) is not None:
                    try:
                        h.remove(bkey)
                        cleared += 1
                    except Exception:
                        pass
        char.msg("Vulnerability curses fade (%d lifted)." % cleared)
    elif key == "create food":
        _conjure_dawn_item(
            char,
            key="blessed loaf",
            desc="A plain loaf of blessed bread conjured by a Dawnweaver. Filling and unassuming.",
            item_kind="food",
            extra={"consumable_type": "food", "fullness_gain": 35, "weight_kg": 0.4},
        )
        char.msg("A plain loaf of blessed bread settles into your pack.")
    elif key == "minor cleric staff":
        lvl = max(1, int(getattr(char.db, "level", 1) or 1))
        bonus = min(12, 2 + lvl // 6)
        _conjure_dawn_item(
            char,
            key="blessed cleric staff",
            desc="A plain ash staff humming with quiet Dawnweaver light (+%d damage)." % bonus,
            item_kind="weapon",
            extra={"weapon_type": "staff", "damage_bonus": bonus, "weight_kg": 1.5},
        )
        char.msg("A plain blessed staff (+%d damage) settles into your pack." % bonus)
    elif key == "darkness":
        if char.location is not None:
            char.location.db.darkness_until = time.time() + 300
            char.location.msg_contents("The light in the room dims to a stubborn gloom.", exclude=[char])
        char.msg("You snuff the light in the room for five minutes.")
    elif key == "prayer for sanctuary":
        loc = char.location
        if loc is not None:
            char.db.dawn_sanctuary_room = loc.id
            char.db.dawn_sanctuary_name = loc.key
            loc.db.consecrated = True
            loc.db.consecrated_until = time.time() + 900
            char.msg("You consecrate %s and bind your sanctuary here." % loc.key)
        else:
            char.msg("You have nowhere solid to bind a sanctuary.")
    elif key == "return to sanctuary":
        from evennia.objects.models import ObjectDB
        try:
            from world import room_lock
            ok, msg = room_lock.can_recall_out(char, char.location)
            if not ok:
                char.msg(msg)
                return True
        except Exception:
            pass
        dest = None
        rid = getattr(char.db, "dawn_sanctuary_room", None)
        if rid:
            dest = ObjectDB.objects.filter(id=rid).first()
        if dest is None:
            dest = getattr(char, "home", None)
        if dest is None or dest is char.location:
            char.msg("You have no bound sanctuary elsewhere. Cast prayer for sanctuary first.")
            return True
        char.move_to(dest, quiet=False)
        char.msg("The prayer folds the road beneath you. You arrive at %s." % dest.key)
    elif key == "feed companions":
        from world import combat
        fed = []
        for m in _party_here(char):
            combat.ensure_player_stats(m)
            cur = int(getattr(m.db, "fullness", 50) or 0)
            m.db.fullness = min(100, cur + 30)
            fed.append(m.key)
            if m is not char:
                m.msg("%s shares a plain blessing of bread and warmth with you." % char.key)
        char.msg("You feed the party (%s)." % ", ".join(fed))
    elif key == "consecrate weapon":
        _add_buff(char, "dw_consecrate_weapon", {"melee_mult": 1.15, "unholy_mult": 1.30}, 600)
        char.msg("A pale edge of dawn settles along your weapon (+15%% melee, +30%% vs unholy).")
    elif key == "consecrate shield":
        _add_buff(char, "dw_consecrate_shield", {"phys_red": 0.12}, 600)
        char.msg("A quiet blessing hardens your shield (+12%% physical mitigation).")
    elif key == "summon holy bottle":
        _conjure_dawn_item(
            char,
            key="holy bottle",
            desc="A clear glass bottle meant to hold blessed water.",
            item_kind="container",
            extra={"holy_bottle": True, "filled": False, "weight_kg": 0.3},
        )
        char.msg("A clean glass holy bottle settles into your pack.")
    elif key == "create holy water":
        filled = None
        for item in list(getattr(char, "contents", []) or []):
            if getattr(getattr(item, "db", None), "holy_bottle", False) and not getattr(item.db, "filled", False):
                item.db.filled = True
                item.db.holy_water = True
                item.key = "flask of holy water"
                item.db.desc = "A glass bottle filled with bright holy water. Unholy creatures hate it."
                filled = item
                break
        if filled is None:
            _conjure_dawn_item(
                char,
                key="flask of holy water",
                desc="A glass flask filled with bright holy water. Unholy creatures hate it.",
                item_kind="consumable",
                extra={"holy_bottle": True, "filled": True, "holy_water": True, "weight_kg": 0.4},
            )
            char.msg("You conjure a flask of holy water into your pack.")
        else:
            char.msg("Your holy bottle brims with clear holy water.")
    elif key == "feather weight":
        target = _find_player_here(char, target_text) or char
        _add_buff(target, "dw_feather_weight", {"weight_mult": 0.60}, 900)
        char.msg("Feather weight settles on %s. Their pack feels much lighter." % (
            "you" if target is char else target.key))
        if target is not char:
            target.msg("%s lightens your pack with feather weight." % char.key)
    elif key == "wall of force":
        loc = char.location
        if loc is not None:
            loc.db.dawn_wall_of_force_until = time.time() + 120
            loc.msg_contents("A transparent wall of force rises across the chamber.", exclude=[char])
        char.msg("You raise a wall of force across the room (-15%% incoming damage for 2 minutes).")
    else:
        char.msg("You weave %s." % key)
    return True


def tithe_healer(giver, text):
    """Send gold from anywhere to a healer who recently healed you or prayed for mankind."""
    from world import shop_economy

    parts = (text or "").split()
    if len(parts) < 2:
        return "Usage: tithe <player> <amount>"
    if parts[-1].isdigit() and int(parts[-1]) > 0:
        amount = int(parts[-1])
        name = " ".join(parts[:-1])
    elif parts[0].isdigit() and int(parts[0]) > 0:
        amount = int(parts[0])
        name = " ".join(parts[1:])
    else:
        return "Usage: tithe <player> <amount>"

    now = time.time()
    rec = dict(getattr(giver.db, "recent_healers", None) or {})
    rec = {k: float(v) for k, v in rec.items() if float(v or 0) > now}
    giver.db.recent_healers = rec

    target = _find_player_anywhere(giver, name)
    if target is None:
        return "No adventurer named %s could be found." % name
    if target is giver:
        return "Tithing yourself is just moving coins between pockets."
    if str(target.key).lower() not in rec:
        return "%s has not healed you recently. You can tithe within 10 minutes of a heal or Prayer for Mankind." % target.key
    if shop_economy.purse(giver) < amount:
        return "You carry only %d gold." % shop_economy.purse(giver)
    shop_economy.add_purse(giver, -amount)
    shop_economy.add_purse(target, amount)
    target.msg(pick(TITHE_HEALER_LINES) % {"giver": giver.key, "amount": amount})
    return pick(TITHE_GIVER_LINES) % {"amount": amount, "healer": target.key}


# ------------------------------------------------------------------ tips
def tip(giver, text):
    from world import shop_economy

    parts = (text or "").split()
    if len(parts) < 2:
        return "Usage: tip <player> <gold>"
    amount_text = parts[-1]
    name = " ".join(parts[:-1])
    if not amount_text.isdigit() or int(amount_text) <= 0:
        if parts[0].isdigit():
            amount_text = parts[0]
            name = " ".join(parts[1:])
        else:
            return "Usage: tip <player> <gold>"
    amount = int(amount_text)
    target = _find_player_here(giver, name)
    if target is None or target is giver:
        return "Tip whom here?"
    if shop_economy.purse(giver) < amount:
        return "You carry only %d gold." % shop_economy.purse(giver)
    shop_economy.add_purse(giver, -amount)
    shop_economy.add_purse(target, amount)
    target.msg("%s tips you %d gold." % (giver.key, amount))
    return "You tip %s %d gold." % (target.key, amount)


# ------------------------------------------------------------------ status
def dawnpath_text(char):
    lines = ["Dawnweaver paths"]
    levels = branch_levels(char)
    for key, (name, path, tier, cap, src) in BRANCHES.items():
        lvl = levels.get(key, 0)
        if lvl > 0:
            lines.append("%s: level %d/%d" % (name, lvl, cap))
        else:
            ok, _why = can_join_branch(char, key)
            if ok:
                lines.append("%s: open (dawnpath join %s)" % (name, name.lower()))
    if len(lines) == 1:
        lines.append("No paths open yet. Reach Guild Level %d." % GAMMA_OPEN_GL)
    lines.append("Order: dawnpath join <path>, dawnpath advance <path>")
    return "\n".join(lines)


def install():
    register()
    install_known_hook()
    install_combat_hooks()
