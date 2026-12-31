"""
Evennia built-in systems unlocked for Valenholm.

This module wires rudimentary, playable versions of Evennia's own contribs
into the folk of Valenholm:

  crafting   evennia.contrib.game_systems.crafting   (recipes in world.crafting_recipes)
  shop       simple list / buy / sell with silver coins (the barter contrib is
             player to player only, so shops use fixed prices)
  barter     evennia.contrib.game_systems.barter     (trade between players)
  buffs      evennia.contrib.rpg.buffs               (Watchman's ward, Cathedral blessing)
  cooldowns  evennia.contrib.game_systems.cooldowns  (limits how often a blessing is given)
  traits     evennia.contrib.rpg.traits              (health, shown by traits)
  mail       evennia.contrib.game_systems.mail       (mail between characters)

The shop rooms of Valenholm already describe their keepers (the smith, the
pawnbroker, the shopkeeper, the proprietor). setup_systems() gives those
keepers a body as CityNPC objects inside their own shops. It is idempotent
and never deletes anything. It runs at server start and before any systems
command, so it does not depend on the Valenholm sync.
"""

from evennia.commands.cmdset import CmdSet
from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.contrib.rpg.buffs import BaseBuff, BuffHandler, Mod
from evennia.contrib.rpg.traits import TraitHandler
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

SYS_TAG = "systems_id"
STARTER_SILVER = 50

# ---------------------------------------------------------------------------
# Folk and fixtures placed in the existing Valenholm landmark rooms
# ---------------------------------------------------------------------------

FOLK = [
    {
        "id": "sys_blacksmith", "room": "landmark_blk", "key": "The Blacksmith of Valenholm",
        "aliases": ["blacksmith", "smith", "the smith"],
        "desc": "The blacksmith of Valenholm is a broad shouldered figure in a scorched leather apron, forearms dark with soot and old burns. Every movement is measured and sure, the habit of someone who has shaped hot iron for many years. The smith glances up from the anvil with a short nod, ready to sell materials or share the craft of the forge.",
        "role": "crafter", "teaches": ["simple blade"],
        "sells": [("iron ingot", 6), ("leather strip", 3)],
        "buys": True,
    },
    {
        "id": "sys_weaponsmith", "room": "landmark_wea", "key": "The Weaponsmith of Valenholm",
        "aliases": ["weaponsmith", "smith", "weapon smith"],
        "desc": "The weaponsmith of Valenholm stands behind a counter of dark oak, a slim honing stone turning slowly in one hand. Keen eyes travel over every blade in the shop as if checking each edge from memory. The smith greets each customer with a nod, ready to match warrior and weapon.",
        "role": "merchant",
        "sells": [("simple iron blade", 15), ("leather strip", 3)],
        "buys": True,
    },
    {
        "id": "sys_apothecary", "room": "landmark_ap", "key": "The Apothecary of Valenholm",
        "aliases": ["apothecary", "herbalist"],
        "desc": "The apothecary of Valenholm is a slender figure in a green linen smock, fingers stained faintly with herb juice. Small glass vials chime softly in the pockets of the smock with every step. The apothecary smiles over a mortar of crushed leaves, happy to sell ingredients or explain a recipe.",
        "role": "crafter", "teaches": ["healing salve", "healing potion"],
        "sells": [("moonleaf herbs", 2), ("empty vial", 3), ("flask of spring water", 1)],
        "buys": True,
    },
    {
        "id": "sys_shopkeeper", "room": "landmark_gen", "key": "The General Store Shopkeeper",
        "aliases": ["shopkeeper", "keeper", "storekeeper"],
        "desc": "The shopkeeper of the Valenholm General Store is a brisk, cheerful person with a pencil tucked behind one ear and a ledger open on the counter. Every shelf in the crowded shop seems to be within easy reach. The shopkeeper knows every item by heart and buys spare goods from adventurers at a fair price.",
        "role": "merchant",
        "sells": [("moonleaf herbs", 3), ("empty vial", 4), ("flask of spring water", 2),
                  ("leather strip", 4), ("iron ingot", 8), ("silver chain", 12), ("moonstone", 15),
                  ("lodestone", 150)],
        "buys": True,
    },
    {
        "id": "sys_pawnbroker", "room": "landmark_p", "key": "The Pawnbroker of Valenholm",
        "aliases": ["pawnbroker", "broker"],
        "desc": "The pawnbroker of Valenholm sits behind a caged counter, a jeweller's lens hanging from a cord around the neck. Sharp eyes weigh every object that crosses the counter, and a locked coin box rests close at hand. The pawnbroker buys almost anything an adventurer no longer needs.",
        "role": "merchant",
        "sells": [("leather strip", 3), ("silver chain", 14)],
        "buys": True,
    },
    {
        "id": "sys_eqtrader", "room": "landmark_tr", "key": "The Valenholm Equipment Trader",
        "aliases": ["trader", "eq trader", "equipment trader", "merchant"],
        "desc": "The equipment trader of Valenholm leans on a table heaped with cloaks, boots and belts, a measuring tape draped around the neck. The trader sizes up each visitor's gear with a practised glance and names a price without hesitation. Buying, selling and barter are the whole business of this busy exchange.",
        "role": "merchant",
        "sells": [("leather strip", 3), ("simple iron blade", 14)],
        "buys": True,
    },
    {
        "id": "sys_enchanter", "room": "landmark_mag", "key": "The Enchanter of the Mage Guild",
        "aliases": ["enchanter", "mage", "guild enchanter"],
        "desc": "The enchanter of the Mage Guild wears deep blue robes stitched with silver thread, and a faint shimmer clings to the fingertips like dust from stars. Open formula sheets lie across the lectern beside a tray of polished moonstones. The enchanter is glad to teach the old enchantments to anyone who brings a formula.",
        "role": "crafter", "teaches": ["mana charm", "dexterity anklet"],
        "sells": [("silver chain", 10), ("moonstone", 12)],
        "buys": True,
    },
    {
        "id": "sys_priest", "room": "landmark_ca", "key": "A Priest of the Cathedral",
        "aliases": ["priest", "cathedral priest"],
        "desc": "A priest of the Cathedral of Valenholm stands beside a candlelit altar in plain white robes, hands folded in quiet patience. The calm of the great nave seems to gather around the priest like light through the stained glass. Pilgrims come here to ask for a blessing before they travel.",
        "role": "blesser", "blessing": "cathedral",
    },
    {
        "id": "venue_orla", "room": "landmark_ff", "key": "Innkeeper Orla",
        "aliases": ["orla", "innkeeper", "innkeeper orla", "barkeeper", "bartender"],
        "desc": (
            "Innkeeper Orla leans across the scarred oak bar of the Drowned Dragon with "
            "a pewter tankard in one hand and a neatly ruled excise ledger in the other. "
            "Brass lanterns glint off rows of amber bottles behind her, and she watches "
            "the Ascendancy Games with sharp opinions about whoever sits on the Throne. "
            "Type 'menu' or 'list' to inspect her drinks and hot tavern fare."
        ),
        "role": "merchant",
        "sells": [("valenholm ale", 3), ("spiced mead", 5), ("roasted boar pie", 6),
                  ("loaf of bread", 2), ("flask of spring water", 1)],
        "buys": True,
    },
    {
        "id": "venue_aldric", "room": "landmark_ca", "key": "Prelate Aldric",
        "aliases": ["aldric", "prelate", "prelate aldric"],
        "desc": (
            "Prelate Aldric stands beneath the stained-glass rose of the Cathedral of "
            "Valenholm in silver-trimmed vestments, tending six distinct altars that glow "
            "for the Major and Small Gods of the Pantheon. Pilgrims gather here to type "
            "'pantheon', swear 'worship <god>', 'pray', or 'tithe <silver>'."
        ),
        "role": "blesser", "blessing": "cathedral",
    },
    {
        "id": "sys_bank_clerk", "room": "landmark_bk", "key": "A Bank Clerk of Valenholm",
        "aliases": ["clerk", "bank clerk", "banker", "teller"],
        "desc": "A bank clerk of Valenholm sits behind a barred bronze counter, spectacles low on the nose and a ledger bound in oxhide open on the desk. Beside the ledger stands a small brass rack of pigeonholes holding sealed letters for the city's couriers. The clerk accepts letters for adventurers who are away and keeps them safe until they call.",
        "role": "mail",
    },
]

FIXTURES = [
    {
        "id": "sys_forge", "room": "landmark_blk", "key": "The blacksmith's forge",
        "aliases": ["forge", "blacksmith forge", "the forge"],
        "desc": "The forge is a stone hearth heaped with glowing coals, its bellows waiting at the side. Heat rolls from it in steady waves, ready for anyone who wants to work iron.",
        "tool": "forge",
    },
    {
        "id": "sys_mortar", "room": "landmark_ap", "key": "A stone mortar and pestle",
        "aliases": ["mortar", "pestle", "mortar and pestle", "stone mortar"],
        "desc": "A heavy stone mortar sits on the counter, its bowl stained green from years of crushed leaves. A smooth pestle rests inside it, free for customers to use.",
        "tool": "mortar",
    },
    {
        "id": "sys_lectern", "room": "landmark_mag", "key": "An enchanting lectern",
        "aliases": ["lectern", "enchanting lectern"],
        "desc": "This lectern of pale wood is inlaid with a circle of silver runes. A shallow hollow in its top holds a gemstone steady while an enchanter works.",
        "tool": "lectern",
    },
]

# Goods the shops sell. Each is spawned fresh when bought.
GOODS = {
    "moonleaf herbs": {
        "key": "Moonleaf herbs", "aliases": ["herbs", "moonleaf", "herb", "moonleaf herb"],
        "plural": "bundles of moonleaf herbs",
        "desc": "This small bundle of moonleaf herbs is tied with twine, the pale green leaves cool and fragrant. Healers prize moonleaf for salves that close small wounds.",
        "material": "dried herbs", "weight": 0.05, "tag": "herbs", "value": 2,
    },
    "empty vial": {
        "key": "Empty vial", "aliases": ["vial", "empty vial", "glass vial"],
        "plural": "empty vials",
        "desc": "This small glass vial is clean and empty, with a cork stopper tied to its neck by a thread. It is ready to hold a potion.",
        "material": "glass", "weight": 0.1, "tag": "vial", "value": 3,
    },
    "loaf of bread": {
        "key": "a loaf of bread",
        "aliases": ["bread", "loaf", "bread loaf"],
        "plural": "loaves of bread",
        "desc": (
            "A round loaf of dark rye bread, about 20 cm across, with a flour-dusted crust "
            "that crackles when pressed. Plain, honest food, and exactly what a hungry "
            "newcomer needs."
        ),
        "material": "baked rye", "weight": 0.5, "value": 2,
    },
    "flask of spring water": {
        "key": "Flask of spring water", "aliases": ["water", "spring water", "flask of water", "flask"],
        "plural": "flasks of spring water",
        "desc": "This clay flask holds clear spring water from the hills above Valenholm, cold and faintly sweet. Apothecaries use it to thin salves into potions.",
        "material": "clay", "weight": 0.6, "tag": "water", "value": 1,
    },
    "iron ingot": {
        "key": "Iron ingot", "aliases": ["ingot", "iron", "iron ingot"],
        "plural": "iron ingots",
        "desc": "This iron ingot is a heavy bar of dark grey metal, stamped with the mark of the Valenholm smiths. It is enough iron for one small blade.",
        "material": "iron", "weight": 2.0, "tag": "iron", "value": 6,
    },
    "leather strip": {
        "key": "Leather strip", "aliases": ["leather", "strip", "leather strip"],
        "plural": "leather strips",
        "desc": "This strip of tanned leather is supple and strong, about 60 cm long. Smiths wind such strips around grips, and enchanters stitch charms onto them.",
        "material": "leather", "weight": 0.1, "tag": "leather", "value": 3,
    },
    "silver chain": {
        "key": "Silver chain", "aliases": ["chain", "silver", "silver chain"],
        "plural": "silver chains",
        "desc": "This fine silver chain is light and bright, with a tiny clasp at one end. It is made to carry a small charm.",
        "material": "silver", "weight": 0.05, "tag": "silver", "value": 10,
    },
    "moonstone": {
        "key": "Moonstone", "aliases": ["moonstone", "stone", "gem"],
        "plural": "moonstones",
        "desc": "This polished moonstone is milky white with a soft blue sheen that moves as the stone turns. Enchanters set moonstones into charms and anklets.",
        "material": "moonstone", "weight": 0.05, "tag": "moonstone", "value": 12,
    },
    "valenholm ale": {
        "key": "a tankard of Valenholm Ale",
        "aliases": ["ale", "valenholm ale", "beer", "tankard", "drink"],
        "plural": "tankards of Valenholm Ale",
        "desc": "A frosty pewter tankard of dark malted Valenholm ale crowned with two centimetres of creamy foam.",
        "material": "brewed ale", "weight": 0.5, "value": 3,
    },
    "spiced mead": {
        "key": "a flagon of Spiced Mead",
        "aliases": ["mead", "spiced mead", "flagon"],
        "plural": "flagons of Spiced Mead",
        "desc": "Warm golden honey-mead steeped with clove, orange peel, and a sharp winter kick.",
        "material": "honey mead", "weight": 0.5, "value": 5,
    },
    "roasted boar pie": {
        "key": "a Roasted Boar Pie",
        "aliases": ["pie", "boar pie", "roasted boar pie", "food"],
        "plural": "Roasted Boar Pies",
        "desc": "A steaming flaky crust stuffed with peppered wild boar, shallots, and dark gravy, weighing 0.4 kg.",
        "material": "baked meat pie", "weight": 0.4, "value": 6,
    },
    "simple iron blade": {
        "key": "Simple iron blade", "aliases": ["blade", "iron blade", "simple blade", "knife"],
        "desc": "This simple iron blade is short and straight, with a plain edge and a grip wound with leather.",
        "material": "iron and leather", "weight": 0.8, "value": 12,
        "extra": {"category": "weapon", "slot": "weapon", "weapon_type": "slash",
                  "length": "35 cm", "valid_verbs": ["wield"], "craft": "It was well crafted."},
    },
}

try:
    from world.npc_loyalty import SECRET_GOODS as _SECRET_GOODS
    GOODS.update(_SECRET_GOODS)
except Exception:
    pass

# What shops pay for goods players sell, by crafting tag or item key.
BUY_PRICES = {
    "herbs": 1, "vial": 1, "water": 1, "iron": 3, "leather": 1, "silver": 5,
    "moonstone": 6, "salve": 4,
}


def _find(iid):
    found = search_object_by_tag(key=iid, category=SYS_TAG)
    return found[0] if found else None


def _room(rid):
    found = search_object_by_tag(key=rid, category="illium_id")
    return found[0] if found else None


def setup_systems():
    """Place the shop and craft folk and their tools. Safe to run repeatedly."""
    created = 0
    for spec in FOLK:
        room = _room(spec["room"])
        if room is None:
            continue
        obj = _find(spec["id"])
        if obj is None:
            obj = create_object("typeclasses.cityfolk.CityNPC", key=spec["key"], location=room)
            obj.tags.add(spec["id"], category=SYS_TAG)
            created += 1
        obj.key = spec["key"]
        if obj.location != room:
            obj.location = room
        obj.db.desc = spec["desc"]
        obj.aliases.clear()
        for a in spec["aliases"]:
            obj.aliases.add(a)
        obj.db.gear = []
        obj.db.condition = "It looks calm and attentive."
        obj.db.illium_npc = True
        obj.db.system_role = spec["role"]
        obj.db.system_id = spec["id"]
        obj.db.teaches = list(spec.get("teaches") or [])
        obj.db.sells = [list(x) for x in spec.get("sells") or []]
        obj.db.buys = bool(spec.get("buys"))
        obj.db.blessing = spec.get("blessing")
        obj.locks.add("get:false()")
        obj.locks.add("puppet:false()")

    for spec in FIXTURES:
        room = _room(spec["room"])
        if room is None:
            continue
        obj = _find(spec["id"])
        if obj is None:
            obj = create_object("typeclasses.objects.Object", key=spec["key"], location=room)
            obj.tags.add(spec["id"], category=SYS_TAG)
            created += 1
        obj.key = spec["key"]
        if obj.location != room:
            obj.location = room
        obj.db.desc = spec["desc"]
        obj.aliases.clear()
        for a in spec["aliases"]:
            obj.aliases.add(a)
        obj.tags.add(spec["tool"], category="crafting_tool")
        obj.locks.add("get:false()")

    try:
        from world import shop_economy

        shop_economy.setup_shops()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    tag_formulae()
    install_cmdsets()
    # Give the shop keepers their names and voices, and build the Sunken Cisterns.
    try:
        from world.city_quests import apply_venue_identity

        apply_venue_identity()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.undercroft import sync_undercroft

        sync_undercroft()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    return created


def tag_formulae():
    """Mark the existing enchanting formulae as crafting tools (kept when used)."""
    pairs = [("formula_chest_lesser_mana", "formula_mana"),
             ("formula_feet_lesser_dexterity", "formula_dex")]
    for item_id, tool in pairs:
        for obj in search_object_by_tag(key=item_id, category="starter_eq"):
            obj.tags.add(tool, category="crafting_tool")


def install_cmdsets():
    """Give every player character the systems commands (persistent)."""
    from evennia.objects.models import ObjectDB

    for char in ObjectDB.objects.filter(db_typeclass_path="typeclasses.characters.Character"):
        if not char.cmdset.has("ReddragonSystems"):
            char.cmdset.add("world.evennia_systems.SystemsCmdSet", persistent=True)


# ---------------------------------------------------------------------------
# Money
# ---------------------------------------------------------------------------

def silver(char):
    if char.attributes.get("silver") is None:
        char.db.silver = 0
    # One small starter purse per character, so the shops can be tried at once.
    if not char.attributes.get("starter_purse_given"):
        char.db.starter_purse_given = True
        char.db.silver = int(char.db.silver) + STARTER_SILVER
    return int(char.db.silver)


def add_silver(char, amount):
    char.db.silver = silver(char) + int(amount)
    return char.db.silver


def coin_text(amount):
    return "%d silver" % amount if amount != 1 else "1 silver"


# ---------------------------------------------------------------------------
# Shops
# ---------------------------------------------------------------------------

def folk_here(caller, role=None):
    room = caller.location
    if not room:
        return []
    out = []
    for obj in room.contents:
        if obj.attributes.get("system_role") and (role is None or obj.db.system_role == role):
            out.append(obj)
    return out


def merchants_here(caller):
    return [o for o in folk_here(caller) if o.db.sells or o.db.buys]


def spawn_good(name, location):
    spec = GOODS[name]
    obj = create_object("typeclasses.items.GameItem", key=spec["key"], location=location)
    obj.db.desc = spec["desc"]
    for a in spec.get("aliases", []):
        obj.aliases.add(a)
    obj.db.material = spec.get("material")
    obj.db.weight = spec.get("weight", 0.1)
    obj.db.category = "general"
    obj.db.value = spec.get("value", 1)
    if spec.get("plural"):
        obj.db.plural = spec["plural"]
    for k, v in (spec.get("extra") or {}).items():
        obj.attributes.add(k, v)
    if spec.get("tag"):
        obj.tags.add(spec["tag"], category="crafting_material")
    obj.db.shop_good = name
    return obj


def sell_value(item):
    """Silver a shop pays for an item."""
    for tag in item.tags.get(category="crafting_material", return_list=True) or []:
        if tag in BUY_PRICES:
            return BUY_PRICES[tag]
    if item.attributes.get("value"):
        return max(1, int(item.db.value) // 2)
    cat = item.db.category
    if cat == "weapon":
        return 6
    if cat == "armor":
        return 5
    if item.db.consumable_type in ("potion", "balm"):
        return 3
    return 2


# ---------------------------------------------------------------------------
# Buffs, cooldowns and traits
# ---------------------------------------------------------------------------

class WatchmanWard(BaseBuff):
    key = "watchman_ward"
    name = "Watchman's Vigilance Ward"
    flavor = "The cold starlight of the Watchmen steadies your guard. You feel harder to harm."
    duration = 30 * 60
    mods = [Mod("defense", "add", 2)]


class CathedralBlessing(BaseBuff):
    key = "cathedral_blessing"
    name = "Cathedral Blessing of Vigor"
    flavor = "A warm light from the Cathedral altar lingers in you. You feel stronger and more alive."
    duration = 30 * 60
    mods = [Mod("vigor", "add", 2)]


BLESSINGS = {
    "watchman": {"buff": WatchmanWard, "cooldown": 10 * 60, "giver": "watchman"},
    "cathedral": {"buff": CathedralBlessing, "cooldown": 10 * 60, "giver": "priest"},
}


def buffs_of(char):
    return BuffHandler(char)


def cooldowns_of(char):
    return CooldownHandler(char)


def traits_of(char):
    handler = TraitHandler(char)
    if "hp" not in handler.trait_data:
        handler.add("hp", "Health", trait_type="gauge", base=100, min=0)
    return handler


def blessers_here(caller):
    """Watchmen and City Guards give the ward; the Cathedral priest gives the blessing."""
    room = caller.location
    found = []
    if not room:
        return found
    for obj in room.contents:
        if obj == caller:
            continue
        kind = obj.attributes.get("illium_kind")
        if obj.tags.has(category="illium_id") and obj.is_typeclass("typeclasses.cityfolk.CityNPC", exact=False):
            if kind in ("watchman", "guard") or (kind is None and ("Watchman" in obj.key or "Guard" in obj.key)):
                found.append((obj, "watchman"))
                continue
        if obj.attributes.get("blessing"):
            found.append((obj, obj.db.blessing))
    return found


def minutes_text(seconds):
    seconds = int(max(0, seconds))
    if seconds < 60:
        return "%d seconds" % seconds
    mins = (seconds + 59) // 60
    return "1 minute" if mins == 1 else "%d minutes" % mins


class SystemsCmdSet(CmdSet):
    key = "ReddragonSystems"

    def at_cmdset_creation(self):
        from commands import systems

        for cmd in systems.system_commands():
            self.add(cmd)
