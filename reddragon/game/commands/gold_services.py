"""Paid guild services and the Valenholm bank. Gold is the only currency."""

import math

from evennia import Command
from evennia.contrib.rpg.buffs import BaseBuff
from evennia.utils.search import search_object_by_tag

from world import economy_balance as EB
from world import shop_economy as SE

RITE_SECONDS = 60 * 60
VAULT_TAG = "holm_bank_vault"
VAULT_LIMIT = 40
WITHDRAW_FEE = 0.01


class GuildRiteMartial(BaseBuff):
    key = "guild_rite_martial"
    name = "Guild Rite of the Vanguard"
    flavor = "Your guild's rite lends you strength and endurance."
    duration = RITE_SECONDS


class GuildRiteArcane(BaseBuff):
    key = "guild_rite_arcane"
    name = "Guild Rite of the Arcanum"
    flavor = "Your guild's rite sharpens your mind and focus."
    duration = RITE_SECONDS


RITES = {
    "martial": (GuildRiteMartial, ["STR", "DEX", "CON"]),
    "arcane": (GuildRiteArcane, ["INT", "WIS", "STA"]),
}


def rite_amount(char):
    level = max(1, int(char.db.level or 1))
    if level < 10:
        return 2
    if level < 30:
        return 3
    if level < 100:
        return 4
    if level < 300:
        return 6
    return 8


def benefit_prices(char):
    base = EB.service_price(char)
    return {"restore": base, "martial": base * 5, "arcane": base * 5}


def guild_provider(char):
    loc = char.location
    if loc is None:
        return None
    from world import guild_menu as GM

    hall = getattr(loc.db, "guild_hall_for", None)
    for obj in loc.contents:
        if obj == char:
            continue
        g = GM.guild_master_guild(obj)
        if g:
            return obj.key
    if hall:
        return str(hall)
    name = (loc.key or "").lower()
    if "hall of guild masters" in name:
        return loc.key
    return None


def buy_benefit(char, service):
    """Purchase a guild service. Returns (ok, message)."""
    from world import combat, spells
    from world import evennia_systems as sysmod
    from world import prestige

    prices = benefit_prices(char)
    if service not in prices:
        return False, "Usage: benefits [restore|martial|arcane]"
    provider = guild_provider(char)
    if not provider:
        return False, "Visit a Guild Master or a guild hall to use guild benefits."
    from world import guild_menu as GM
    guilds = [g for g in GM.main_guilds_of(char) if g and g != "Adventurer"]
    free = dict(getattr(char.db, "freestanding_levels", None) or {})
    if not guilds and not free and not prestige.freestanding_guild(char):
        return False, "Join a guild first to use its benefits."
    if combat.in_combat(char):
        return False, "You cannot use guild services during combat."
    price = prices[service]
    combat.ensure_player_stats(char)
    spells.ensure_sp(char)
    if service == "restore":
        max_ep = int(char.db.max_ep or 100)
        ep = int(char.db.ep if char.db.ep is not None else max_ep)
        if (int(char.db.hp or 0) >= int(char.db.max_hp or 1)
                and int(char.db.sp or 0) >= int(char.db.max_sp or 0)
                and ep >= max_ep):
            return False, "You are already fully restored."
    else:
        cls_buff, _stats = RITES[service]
        current = sysmod.buffs_of(char).get(cls_buff.key)
        if current and current.timeleft > 0:
            return False, "%s is still active for %d more minutes." % (cls_buff.name, max(1, int(math.ceil(current.timeleft / 60.0))))
    if SE.purse(char) < price:
        return False, "That service costs %s, but you carry %s." % (SE.gold_text(price), SE.gold_text(SE.purse(char)))
    SE.add_purse(char, -price)
    if service == "restore":
        char.db.hp = int(char.db.max_hp or 1)
        char.db.sp = int(char.db.max_sp or 0)
        char.db.ep = int(char.db.max_ep or 100)
        return True, "%s fully restores your HP, SP and EP for %s." % (provider, SE.gold_text(price))
    cls_buff, stats = RITES[service]
    amount = rite_amount(char)
    sysmod.buffs_of(char).add(cls_buff, duration=RITE_SECONDS, to_cache={"rite_stats": stats, "rite_amount": amount})
    return True, "You receive %s for 60 minutes: +%d %s. Paid %s." % (
        cls_buff.name, amount, ", ".join(stats), SE.gold_text(price))


class CmdBenefits(Command):
    """
    Buy optional services from your guild.

    Usage:
      benefits
      benefits restore
      benefits martial
      benefits arcane

    Stand with a Guild Master. restore fully recovers HP, SP and EP.
    martial raises STR, DEX and CON for an hour. arcane raises INT, WIS
    and STA for an hour. Prices depend on your level.
    """
    key = "benefits"
    aliases = ["guildbenefits"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip().lower()
        if not arg:
            p = benefit_prices(caller)
            n = rite_amount(caller)
            caller.msg(
                "Guild benefits (at a Guild Master or guild hall):" + chr(10) +
                "benefits restore : full HP, SP and EP, %s" % SE.gold_text(p["restore"]) + chr(10) +
                "benefits martial : +%d STR, DEX, CON for 60 minutes, %s" % (n, SE.gold_text(p["martial"])) + chr(10) +
                "benefits arcane  : +%d INT, WIS, STA for 60 minutes, %s" % (n, SE.gold_text(p["arcane"]))
            )
            return
        _ok, msg = buy_benefit(caller, arg)
        caller.msg(msg)


def bank_here(char):
    loc = char.location
    if loc is None:
        return False
    for obj in loc.contents:
        if obj == char:
            continue
        if getattr(obj.db, "system_id", None) == "sys_bank_clerk":
            return True
        try:
            if obj.tags.has("sys_bank_clerk", category="systems_id"):
                return True
        except Exception:
            pass
    return False


def vault_items(char):
    return sorted(search_object_by_tag(str(char.pk), category=VAULT_TAG), key=lambda o: o.pk)


def withdrawal_fee(amount):
    return max(1, int(math.ceil(int(amount) * WITHDRAW_FEE)))


def _amount(text, available):
    if text == "all":
        return int(available)
    text = text.replace(",", "")
    if not text.isdigit():
        return 0
    return int(text)


def bank_action(char, args):
    raw = (args or "").strip()
    action, _, rest = raw.partition(" ")
    action = action.lower()
    rest = rest.strip()
    if not bank_here(char):
        return "Visit the Bank Clerk in the Valenholm City Bank."
    balance = int(char.db.bank_gold or 0)
    if not action or action == "balance":
        return (
            "The bank holds %s for you. You carry %s. Stored items: %d of %d.%s"
            "Deposits are free. Withdrawals cost 1%% (minimum 1 gold), taken from the amount withdrawn.%s"
            "bank deposit <amount|all>, bank withdraw <amount|all>, bank items, bank store <item>, bank take <item|number>"
        ) % (SE.gold_text(balance), SE.gold_text(SE.purse(char)), len(vault_items(char)), VAULT_LIMIT, chr(10), chr(10))
    if action == "deposit":
        have = SE.purse(char)
        amount = _amount(rest.lower(), have)
        if amount <= 0:
            return "Deposit how much gold? Usage: bank deposit <amount|all>"
        if amount > have:
            return "You carry only %s." % SE.gold_text(have)
        SE.add_purse(char, -amount)
        char.db.bank_gold = balance + amount
        return "You deposit %s. The bank now holds %s for you." % (SE.gold_text(amount), SE.gold_text(balance + amount))
    if action == "withdraw":
        amount = _amount(rest.lower(), balance)
        if amount <= 0:
            return "Withdraw how much gold? Usage: bank withdraw <amount|all>"
        if amount > balance:
            return "The bank holds only %s for you." % SE.gold_text(balance)
        fee = withdrawal_fee(amount)
        received = amount - fee
        if received <= 0:
            return "Withdraw at least 2 gold to cover the fee."
        char.db.bank_gold = balance - amount
        SE.add_purse(char, received)
        return "You receive %s after a withdrawal fee of %s. The bank still holds %s for you." % (
            SE.gold_text(received), SE.gold_text(fee), SE.gold_text(balance - amount))
    if action == "items":
        items = vault_items(char)
        if not items:
            return "You have no items stored in the bank."
        return "Stored items:" + chr(10) + chr(10).join("%d. %s" % (i, o.key) for i, o in enumerate(items, 1))
    if action == "store":
        if not rest:
            return "Store what? Usage: bank store <item>"
        from typeclasses.items import is_game_item

        item = char.search(rest, location=char, quiet=True)
        if not item:
            return "You are not carrying that."
        if len(item) > 1:
            exact = [o for o in item if o.key.lower() == rest.lower()]
            if len(exact) != 1:
                return "You carry several matching items. Store one by its exact name."
            item = exact
        item = item[0]
        if item.location != char or not is_game_item(item):
            return "The bank only stores items you carry."
        if item.db.worn_slot or item.db.wielded:
            return "Remove or unwield %s before storing it." % item.key
        if item.contents:
            return "Empty %s before storing it." % item.key
        if len(vault_items(char)) >= VAULT_LIMIT:
            return "Your bank storage is full (%d items)." % VAULT_LIMIT
        if not item.move_to(None, quiet=True, to_none=True):
            return "The bank could not store %s." % item.key
        item.tags.add(str(char.pk), category=VAULT_TAG)
        return "You store %s in the bank." % item.key
    if action == "take":
        if not rest:
            return "Take what? Usage: bank take <item|number>"
        items = vault_items(char)
        item = None
        if rest.isdigit():
            idx = int(rest)
            if 1 <= idx <= len(items):
                item = items[idx - 1]
        else:
            matches = [o for o in items if o.key.lower() == rest.lower()]
            if not matches:
                matches = [o for o in items if rest.lower() in o.key.lower()]
            if len(matches) > 1:
                return "Several stored items match. Use bank items and take one by number."
            if matches:
                item = matches[0]
        if item is None:
            return "You have no such item in the bank."
        if not item.move_to(char, quiet=True):
            return "The bank could not return %s." % item.key
        item.tags.remove(str(char.pk), category=VAULT_TAG)
        return "You take %s from the bank." % item.key
    return "Usage: bank [deposit|withdraw|items|store|take]"


class CmdBank(Command):
    """
    Store gold and items at the Valenholm City Bank.

    Usage:
      bank
      bank deposit <amount|all>
      bank withdraw <amount|all>
      bank items
      bank store <item>
      bank take <item|number>

    Deposits are free. Withdrawing gold costs 1%, minimum 1 gold.
    The bank stores up to 40 items for free.
    """
    key = "bank"
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        self.caller.msg(bank_action(self.caller, self.args))
