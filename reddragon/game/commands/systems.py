"""
Player commands for the Evennia built-in systems unlocked in Valenholm.

  recipes [recipe]          list the starter recipes, or show one recipe
  craft <recipe> [...]      Evennia's own craft command, with auto gathered ingredients
  list                      see what the merchant here sells
  buy <item>                buy from the merchant here
  sell <item>               sell a carried item to the merchant here
  purse                     see your gold (also coins, gold)
  traits                    see your traits (also score)
  bless [npc]               ask a Watchman, a City Guard or the Cathedral priest for a blessing
  blessings                 see your active blessings (also buffs)
  inquire <npc> about <topic>  ask a city NPC about crafting, wares, blessings or mail
  mail ...                  Evennia's own character mail
  trade ...                 Evennia's own barter between players
"""

from evennia import Command
from evennia.contrib.game_systems.barter import barter
from evennia.contrib.game_systems.crafting.crafting import CmdCraft, craft
from evennia.contrib.game_systems.mail import CmdMailCharacter

from world import evennia_systems as sysmod
from world.crafting_recipes import RECIPE_INFO


def _ready():
    sysmod.setup_systems()


def _recipes_text(teacher=None):
    lines = []
    if teacher is not None:
        taught = list(teacher.db.teaches or [])
        lines.append("%s knows these recipes:" % teacher.key)
        infos = [r for r in RECIPE_INFO if r["name"] in taught]
    else:
        lines.append("The crafters of Valenholm teach these recipes:")
        infos = RECIPE_INFO
    for r in infos:
        lines.append("")
        lines.append("  %s" % r["name"])
        lines.append("    Needs: %s" % r["needs"])
        lines.append("    Tool: %s, at the %s" % (r["tool"], r["where"]))
        lines.append("    Makes: %s" % r["makes"])
        lines.append("    Craft it with: craft %s" % r["name"])
    lines.append("")
    lines.append("Ingredients are taken from your inventory. Tools can be in the room or carried.")
    lines.append("Shops sell the ingredients. Try list in the General Store, the Apothecary or the Blacksmith.")
    return "\n".join(lines)


class CmdRecipes(Command):
    """
    List the crafting recipes taught in Valenholm.

    Usage:
      recipes
      recipes <recipe>
    """

    key = "recipes"
    aliases = ["recipe"]
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        _ready()
        caller = self.caller
        arg = self.args.strip().lower()
        if arg:
            for r in RECIPE_INFO:
                if r["name"] == arg or r["name"].startswith(arg) or arg in r["name"]:
                    caller.msg(_recipes_text_one(r))
                    return
            caller.msg("No recipe is called '%s'. Type recipes to see them all." % arg)
            return
        from world import jeweler

        if jeweler.jeweler_here(caller) is not None:
            caller.msg(jeweler.recipes_text())
            return
        crafters = sysmod.folk_here(caller, "crafter")
        caller.msg(_recipes_text(crafters[0] if crafters else None))


def _recipes_text_one(r):
    return "\n".join([
        "Recipe: %s" % r["name"],
        "  Needs: %s" % r["needs"],
        "  Tool: %s, at the %s" % (r["tool"], r["where"]),
        "  Taught by: %s" % r["teacher"],
        "  Makes: %s" % r["makes"],
        "  Craft it with: craft %s" % r["name"],
    ])


def _recipe_class(name):
    from evennia.contrib.game_systems.crafting import crafting as cmod

    cmod._load_recipes()
    classes = cmod._RECIPE_CLASSES
    if name in classes:
        return classes[name]
    matches = [k for k in classes if k.startswith(name)] or [k for k in classes if name in k]
    if len(matches) == 1:
        return classes[matches[0]]
    return None


class CmdReddragonCraft(CmdCraft):
    """
    Craft an item with one of the recipes of Valenholm.

    Usage:
      craft <recipe>
      craft <recipe> from <ingredient>, ... [using <tool>, ...]

    Examples:
      craft healing salve
      craft simple blade
      craft mana charm from silver chain, moonstone using lectern, formula

    If you do not name the ingredients, they are gathered from your
    inventory, and the tools from your inventory or the room. Type
    recipes to see what each recipe needs.
    """

    key = "craft"
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        _ready()
        caller = self.caller
        if not self.args.strip():
            caller.msg("Craft what? Type recipes to see the recipes of Valenholm, for example: craft healing salve")
            return
        named = [x for x in list(self.ingredients) + list(self.tools) if x]
        if named or " from " in self.args or " using " in self.args:
            before = len(caller.contents)
            super().func()
            if len(caller.contents) > before or any(o.attributes.get("crafted") for o in caller.contents):
                try:
                    from world.city_quests import on_craft

                    on_craft(caller)
                except Exception:
                    pass
            return

        # Evennia's CmdCraft leaves recipe empty when neither "from" nor
        # "using" is typed, so fall back to the whole argument.
        name = self.recipe or self.args.strip().lower()
        cls = _recipe_class(name)
        if cls is None:
            caller.msg("No recipe is called '%s'. Type recipes to see the recipes of Valenholm." % name)
            return

        carried = [o for o in caller.contents]
        room_objs = [o for o in caller.location.contents if o != caller] if caller.location else []
        chosen = []
        missing = []

        pool = [o for o in carried + room_objs if o.tags.get(category="crafting_tool", return_list=True)]
        for i, tag in enumerate(cls.tool_tags):
            hit = next((o for o in pool if o.tags.has(tag, category="crafting_tool")), None)
            if hit is None:
                names = getattr(cls, "tool_names", None) or []
                missing.append(names[i] if i < len(names) else tag)
            else:
                pool.remove(hit)
                chosen.append(hit)

        pool = [o for o in carried if o.tags.get(category="crafting_material", return_list=True)]
        for i, tag in enumerate(cls.consumable_tags):
            hit = next((o for o in pool if o.tags.has(tag, category="crafting_material")), None)
            if hit is None:
                names = getattr(cls, "consumable_names", None) or []
                missing.append(names[i] if i < len(names) else tag)
            else:
                pool.remove(hit)
                chosen.append(hit)

        if missing:
            caller.msg(
                "You cannot craft %s yet. You still need: %s.\nType recipes %s to see where to get them."
                % (cls.name, ", ".join(missing), cls.name)
            )
            return

        result = craft(caller, cls.name, *chosen)
        if result:
            for obj in result:
                obj.location = caller
        if result:
            try:
                from world.city_quests import on_craft

                on_craft(caller)
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Shops
# ---------------------------------------------------------------------------

def _reputation_refuses(caller, merchant):
    """Despised players and Outlaws get no trade from level 10 (world.town_reputation)."""
    try:
        from world import town_reputation

        refusal = town_reputation.service_refusal(caller, merchant)
    except Exception:
        return False
    if refusal:
        caller.msg(refusal)
        return True
    return False


def _merchant_or_hint(caller, verb):
    merchants = sysmod.merchants_here(caller)
    if merchants:
        try:
            from world import ruler_ascendancy as ASC

            closed, reason = ASC.is_shops_closed()
            if closed:
                caller.msg("%s shakes their head behind the barred shutter. %s" % (merchants[0].key, reason))
                return None
        except Exception:
            pass
        try:
            from world import barbarian_raids as RAID

            raid_closed = RAID.shop_closed(merchants[0])
            if raid_closed:
                caller.msg(raid_closed[1])
                return None
        except Exception:
            pass
        return merchants[0]
    caller.msg(
        "There is no merchant here to %s with. The shops of Valenholm are the General Store, "
        "the Apothecary, the Blacksmith, the Weaponsmith, the Pawnshop, the EQ Trader and the Mage Guild."
        % verb
    )
    return None


def _merchant_stock(merchant, buyer=None):
    try:
        from world import npc_loyalty
        return npc_loyalty.effective_stock(merchant, buyer)
    except Exception:
        return "neutral", "", [(n, p, False) for n, p in (merchant.db.sells or [])]


def _match_stock(merchant, text, buyer=None):
    text = text.lower().strip()
    _, _, stock = _merchant_stock(merchant, buyer)
    for n, p, _sec in stock:
        if n == text:
            return n, p
    hits = []
    for n, p, _sec in stock:
        aliases = [n] + list(sysmod.GOODS.get(n, {}).get("aliases", []))
        if any(a == text for a in aliases) or any(a.startswith(text) for a in aliases) or text in n:
            hits.append((n, p))
    if len(hits) == 1:
        return hits[0]
    return None, hits


class CmdList(Command):
    """
    See what the merchant or barkeeper here sells.

    Usage:
      list
      menu

    The list is laid out for phones: every row is 38 characters or less.
    Magic items are shown in cyan.
    """

    key = "list"
    aliases = ["wares", "shop", "menu"]
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        _ready()
        caller = self.caller
        raw_arg = (self.args or "").strip().lower()
        if raw_arg in ("skills", "skill", "spells", "spell"):
            from world import guild_menu as GM

            loc = caller.location
            guild = getattr(loc.db, "guild_hall_for", None) if loc else None
            if not guild and loc:
                for obj in loc.contents:
                    g = GM.guild_master_guild(obj)
                    if g:
                        guild = g
                        break
            if not guild:
                caller.msg("Visit a Guild Master to use\n'list %s'." % raw_arg)
                return
            kind = "skill" if raw_arg.startswith("skill") else "spell"
            caller.msg(GM.list_mobile_text(caller, guild, kind))
            return
        if caller.location and getattr(caller.location.db, "is_contraption_workshop", False):
            from world import hexing
            text = self.args.strip()
            if not text:
                caller.msg(hexing.render_workshop_catalog())
                return
            _, msg, _ = hexing.buy_workshop_item(caller, text)
            caller.msg(msg)
            return
        from world import sisong

        if sisong.sisong_here(caller) is not None and (not raw_arg or raw_arg in ("parts", "sisong", "all", "prices")):
            caller.msg(sisong.list_text(caller))
            return
        merchant = _merchant_or_hint(caller, "trade")
        if not merchant:
            return
        if _reputation_refuses(caller, merchant):
            return
        from world import shop_economy as SE

        if raw_arg in ("masterwork", "masterworks", "premium") or raw_arg.startswith("masterwork "):
            from world.masterwork_shop import list_masterwork
            caller.msg(list_masterwork(caller, merchant, raw_arg))
            return

        if raw_arg:
            from world import island_shops

            filtered = island_shops.filtered_category(merchant, caller, raw_arg)
            if filtered is not None:
                caller.msg(filtered)
                return
            from world import jeweler

            text = jeweler.filter_text_for_shop(caller, merchant, raw_arg)
            if text is None:
                caller.msg("No shop filter is called '%s'. Try list tank, list caster, list strength, list charms, list rings or list amulets." % raw_arg)
                return
            caller.msg(text)
            return

        mood, greeting, _stock = _merchant_stock(merchant, caller)
        lines = []
        if greeting:
            lines.append("|250%s|n" % greeting)
        if mood == "happy":
            lines.append("|g(20% Loyalty Discount)|n")
        elif mood == "grumpy":
            lines.append("|r(Grumpy +15% markup)|n")
        elif mood == "chaos":
            lines.append("|R(Chaos: wild price swings!)|n")
        rows = SE.stock_rows(merchant, caller)
        lines.append("%s sells:" % merchant.key)
        has_masterwork = any(not r.get("buyback") and SE.is_masterwork(r["name"]) for r in rows)
        lines.extend(SE.format_list(rows, masterwork=False) if has_masterwork else SE.format_list(rows))
        if has_masterwork:
            lines.append("Higher level goods: list masterwork")
        lines.append("|cCyan|n = magic item.")
        lines.append("Buy: buy <#> or buy <item>")
        lines.append("Stats: inspect <#>")
        if merchant.attributes.get("shop_kinds") and len(merchant.db.shop_kinds) > 1:
            lines.append("Filter: list weapons, list armour,")
            lines.append("list potions, list jewellery")
        if merchant.db.buys:
            lines.append("Sell: sell <item> or sell all")
        lines.append("You carry %s." % SE.gold_text(SE.purse(caller)))
        caller.msg("\n".join(lines))


class CmdBuy(Command):
    """
    Buy an item from the merchant here.

    Usage:
      buy <item>
      buy <#>
    """

    key = "buy"
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        _ready()
        caller = self.caller
        merchant = _merchant_or_hint(caller, "trade")
        if not merchant:
            return
        if _reputation_refuses(caller, merchant):
            return
        from world import shop_economy as SE

        text = self.args.strip()
        if not text:
            caller.msg("Buy what? Type list to see what %s sells." % merchant.key)
            return
        rows = SE.stock_rows(merchant, caller)
        row = SE.find_row(rows, text)
        if row is None:
            caller.msg("%s does not sell '%s'. Type list to see the goods." % (merchant.key, text))
            return
        if int(row["qty"]) <= 0:
            caller.msg("%s is sold out of %s right now." % (merchant.key, row["label"]))
            return
        from world.economy_balance import level_block, shop_row_level
        blocked = level_block(caller, shop_row_level(merchant, row), row["label"])
        if blocked:
            caller.msg(blocked)
            return
        price = int(row["price"])
        have = SE.purse(caller)
        if have < price:
            caller.msg("%s costs %s, but you carry only %s." % (
                row["label"], SE.gold_text(price), SE.gold_text(have)))
            return
        obj = SE.spawn_row(merchant, row, caller)
        SE.add_purse(caller, -price)
        caller.msg("You buy %s from %s for %s. You now carry %s." % (
            obj.key, merchant.key, SE.gold_text(price), SE.gold_text(SE.purse(caller))))
        if caller.location:
            caller.location.msg_contents("%s buys %s from %s." % (caller.key, obj.key, merchant.key), exclude=[caller])
        SE.maybe_passive_haggle(caller)
        try:
            from world import onboarding_quests

            onboarding_quests.on_buy(caller, obj)
        except Exception:
            pass


def _sell_one(caller, merchant, item, return_offer=False):
    """Sell one item with dynamic merchant stock saturation. Returns gold paid (or offer dict)."""
    from world import shop_economy as SE

    base_buyback = SE.sell_price(caller, SE.base_value(item))
    offer = SE.appraise_sell_offer(merchant, item, char=caller, base_buyback=base_buyback)
    price = offer["price"]
    try:
        item._holm_paid_gold = int(price)
    except Exception:
        pass
    SE.add_buyback(merchant, item)
    item.delete()
    SE.add_purse(caller, price)
    if return_offer:
        return offer
    return price


class CmdSell(Command):
    """
    Sell a carried item to the merchant here.

    Usage:
      sell <item>
      sell all

    sell all sells every carried item that is not kept, worn or wielded.
    Anything you sell stays in the shop's stock so you can buy it back.
    """

    key = "sell"
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        _ready()
        caller = self.caller
        from world import sisong

        buyer = sisong.sisong_here(caller)
        merchant = buyer or _merchant_or_hint(caller, "trade")
        if not merchant:
            return
        if _reputation_refuses(caller, merchant):
            return
        from world import shop_economy as SE

        if not merchant.db.buys:
            caller.msg("%s does not buy goods." % merchant.key)
            return
        text = self.args.strip()
        if not text:
            caller.msg("Sell what? Name an item you carry, or type sell all.")
            return
        import re as _re
        text = _re.sub(r"\s+to\s+.+$", "", text, flags=_re.IGNORECASE).strip()
        if text.lower() in ("all", "everything"):
            sold = []
            kept = equipped = 0
            total = 0
            saturated_count = 0
            last_part = None
            for item in list(caller.contents):
                if buyer is not None and not sisong.is_beast_part(item):
                    continue
                reason = SE.sellable_reason(item)
                if reason == "kept":
                    kept += 1
                    continue
                if reason == "equipped":
                    equipped += 1
                    continue
                if reason:
                    continue
                name = item.key
                offer = _sell_one(caller, merchant, item, return_offer=True)
                total += offer["price"]
                if offer["multiplier"] < 0.999:
                    saturated_count += 1
                sold.append(name)
                last_part = name
                if buyer is not None:
                    caller.db.sold_to_sisong = True
            if not sold:
                if buyer is not None:
                    caller.msg("You have no beast parts to sell. Kept parts stay with you. Sisong only buys beast parts.")
                else:
                    caller.msg("You have nothing to sell. Kept, worn and wielded items stay with you.")
                return
            counts = []
            for name in sold:
                for c in counts:
                    if c[0] == name:
                        c[1] += 1
                        break
                else:
                    counts.append([name, 1])
            lines = ["You sell to %s:" % merchant.key]
            lines += ["  * %s" % (n if k == 1 else "%s x%d" % (n, k)) for n, k in counts]
            lines.append("You earn |y%s|n gold and now carry %s." % (format(int(total), ","), SE.gold_text(SE.purse(caller))))
            if saturated_count:
                lines.append('%s says, "I already hold plenty of some of those, so I paid less for the extras."' % merchant.key)
            notes = []
            if kept:
                notes.append("%d kept" % kept)
            if equipped:
                notes.append("%d worn or wielded" % equipped)
            if notes:
                lines.append("You held on to %s item%s." % (" and ".join(notes), "" if (kept + equipped) == 1 else "s"))
            caller.msg("\n".join(lines))
            if buyer is not None and last_part:
                caller.msg(sisong.buy_remark(last_part, total))
            SE.maybe_passive_haggle(caller)
            return
        item = caller.search(text, location=caller, quiet=True)
        if not item:
            caller.msg("You are not carrying '%s'." % text)
            return
        if len(item) > 1:
            free = [o for o in item if not (getattr(o, "is_equipped", False) or getattr(o, "is_kept", False))]
            item = free or list(item)
        item = item[0]
        if getattr(item, "db_typeclass_path", "") == "typeclasses.gifts.BoundGiftTicket":
            from world.gifts import warn
            warn(caller, "This ticket is bound to you. It cannot be traded or sold.")
            return
        if getattr(item, "is_equipped", False):
            caller.msg("Remove %s before you sell it." % item.key)
            return
        if getattr(item, "is_kept", False):
            caller.msg("%s is marked as kept. Type unkeep %s first if you really want to sell it." % (item.key, item.key))
            return
        if SE.sellable_reason(item) is not None:
            caller.msg("You cannot sell that.")
            return
        if buyer is not None and not sisong.is_beast_part(item):
            caller.msg('Sisong glances at %s. "I only buy beast parts. The General Store buys everything else."' % item.key)
            return
        name = item.key
        offer = _sell_one(caller, merchant, item, return_offer=True)
        price = offer["price"]
        caller.msg("You sell %s to %s for |y%s|n gold. You now carry %s." % (
            name, merchant.key, format(int(price), ","), SE.gold_text(SE.purse(caller))))
        if offer["remark"] and buyer is None:
            caller.msg(offer["remark"])
        if buyer is not None:
            caller.db.sold_to_sisong = True
            caller.msg(sisong.buy_remark(name, price))
        SE.maybe_passive_haggle(caller)


class CmdPurse(Command):
    """
    See how much gold you carry.

    Usage:
      purse
    """

    key = "purse"
    aliases = ["coins", "silver", "money", "gold"]
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        from world import shop_economy as SE

        self.caller.msg("Your purse holds %s." % SE.gold_text(SE.purse(self.caller)))


# ---------------------------------------------------------------------------
# Traits and blessings
# ---------------------------------------------------------------------------

class CmdTraits(Command):
    """
    See your traits.

    Usage:
      traits
    """

    key = "traits"
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        handler = sysmod.traits_of(caller)
        lines = ["Traits of %s:" % caller.key]
        for key in sorted(handler.trait_data.keys()):
            trait = handler.get(key)
            try:
                lines.append("  %-10s %s / %s" % (trait.name, int(trait.current), int(trait.max)))
            except Exception:
                lines.append("  %-10s %s" % (trait.name, trait.value))
        from world import shop_economy as SE

        lines.append("  %-10s %s" % ("Gold", SE.purse(caller)))
        caller.msg("\n".join(lines))


def _blessings_text(caller):
    handler = sysmod.buffs_of(caller)
    try:
        view = handler.view(handler.visible)
    except Exception:
        view = {}
    from world import spells

    lit = spells.light_active(caller)
    if not view and not lit:
        return "No blessing rests on you right now."
    if not view and lit:
        mins = spells.light_minutes_left(caller)
        return ("Blessings on you:\n  Arcane Light (%d minute%s left)\n"
                "    A floating mote of pale lantern-light drifts beside you." % (mins, "" if mins == 1 else "s"))
    lines = ["Blessings on you:"]
    for key, (name, flavor) in view.items():
        buff = handler.get(key)
        left = buff.timeleft if buff else 0
        lines.append("  %s (%s left)" % (name, sysmod.minutes_text(left)))
        lines.append("    %s" % flavor)
    if lit:
        mins = spells.light_minutes_left(caller)
        lines.append("  Arcane Light (%d minute%s left)" % (mins, "" if mins == 1 else "s"))
        lines.append("    A floating mote of pale lantern-light drifts beside you.")
    return "\n".join(lines)


class CmdBless(Command):
    """
    Ask a Watchman, a City Guard or the Cathedral priest for a blessing.

    Usage:
      bless
      bless <npc>

    A Watchman of Valenholm or a Valenholm City Guard can lay the Watchman's
    Vigilance Ward on you. A Priest of the Cathedral can give the
    Cathedral Blessing of Vigor. Each blessing lasts 30 minutes, and the
    same giver will bless you again after 10 minutes.
    """

    key = "bless"
    aliases = ["blessing", "ask blessing"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        _ready()
        caller = self.caller
        givers = sysmod.blessers_here(caller)
        if not givers:
            caller.msg(
                "No one here can give a blessing. Ask a Watchman of Valenholm or a Valenholm City Guard "
                "in the streets, or a Priest of the Cathedral in the Cathedral of Valenholm."
            )
            return
        giver, kind = givers[0]
        text = self.args.strip().lower()
        if text:
            for obj, k in givers:
                names = [obj.key.lower()] + [a.lower() for a in obj.aliases.all()]
                if any(text in n for n in names):
                    giver, kind = obj, k
                    break
        spec = sysmod.BLESSINGS[kind]
        cds = sysmod.cooldowns_of(caller)
        cd_key = "blessing_" + kind
        if not cds.ready(cd_key):
            caller.msg("%s inclines its head. You already carry this blessing, or received it recently. Ask again in %s." % (
                giver.key, sysmod.minutes_text(cds.time_left(cd_key))))
            return
        buff = spec["buff"]
        sysmod.buffs_of(caller).add(buff, duration=buff.duration, source=giver)
        cds.add(cd_key, spec["cooldown"])
        if kind == "watchman":
            caller.msg(
                "%s raises one shrouded hand, and a glimmer of cold starlight settles over you like a cloak. "
                "You receive the %s for %s." % (giver.key, buff.name, sysmod.minutes_text(buff.duration))
            )
        else:
            caller.msg(
                "%s touches your brow and murmurs a short prayer, and a warm light spreads through your limbs. "
                "You receive the %s for %s." % (giver.key, buff.name, sysmod.minutes_text(buff.duration))
            )
        if caller.location:
            caller.location.msg_contents("%s receives a blessing from %s." % (caller.key, giver.key), exclude=[caller])


class CmdBlessings(Command):
    """
    See the blessings that rest on you.

    Usage:
      blessings
    """

    key = "blessings"
    aliases = ["buffs"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        self.caller.msg(_blessings_text(self.caller))


# ---------------------------------------------------------------------------
# Ask
# ---------------------------------------------------------------------------

class CmdAsk(Command):
    """
    Ask a city NPC about what they offer.

    Usage:
      ask <npc> about <topic>
      ask <npc> <topic>

    Topics: craft, recipes, wares, trade, blessing, mail.
    """

    key = "inquire"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        _ready()
        caller = self.caller
        text = self.args.strip()
        if not text:
            caller.msg("Ask whom about what? For example: inquire apothecary about recipes")
            return
        low = text.lower()
        if " about " in low:
            idx = low.index(" about ")
            who, topic = text[:idx].strip(), low[idx + 7:].strip()
        else:
            parts = text.split(None, 1)
            who = parts[0]
            topic = parts[1].lower().strip() if len(parts) > 1 else ""
        room = caller.location
        npc = None
        if room:
            npc = caller.search(who, location=room, quiet=True)
            if npc:
                npc = npc[0]
        if not npc:
            caller.msg("You do not see '%s' here." % who)
            return

        from world import island_shops

        if topic in ("rumor", "rumors", "rumour", "rumours", "news", "gossip", "secrets"):
            reply = island_shops.talk_reply(npc, topic)
            if reply:
                caller.msg(reply)
                return

        role = npc.attributes.get("system_role")
        kind = npc.attributes.get("illium_kind")
        is_guard = npc.tags.has(category="illium_id") and npc.is_typeclass("typeclasses.cityfolk.CityNPC", exact=False) and (
            kind in ("watchman", "guard") or "Watchman" in npc.key or "City Guard" in npc.key)

        if topic in ("craft", "crafting", "recipes", "recipe") and role == "crafter":
            caller.msg(_recipes_text(npc))
            return
        if topic in ("wares", "shop", "goods", "trade", "buy", "sell", "prices") and (npc.db.sells or npc.db.buys):
            caller.msg("%s gestures toward the shelves. Type list to see the goods, buy <item> to buy and sell <item> to sell." % npc.key)
            return
        if topic in ("blessing", "bless", "blessings", "ward") and (is_guard or role == "blesser"):
            caller.msg("%s regards you quietly. Type bless to receive a blessing." % npc.key)
            return
        if topic in ("mail", "letter", "letters", "post") and role == "mail":
            caller.msg(
                "%s taps the brass rack of letters. Type mail to read your letters, and "
                "mail <character>=<subject>/<message> to send one." % npc.key
            )
            return
        if role == "crafter":
            caller.msg("%s says, \"Ask me about recipes, and I will show you what I can teach.\"" % npc.key)
        elif role == "merchant" or npc.db.sells:
            caller.msg("%s says, \"Ask me about wares, or just type list.\"" % npc.key)
        elif role == "mail":
            caller.msg("%s says, \"Ask me about mail if you wish to send a letter.\"" % npc.key)
        elif role == "blesser" or is_guard:
            caller.msg("%s waits in silence. Ask about a blessing, or type bless." % npc.key)
        else:
            caller.msg("%s does not answer." % npc.key)



def shop_inspect_text(caller, text):
    """Inspect text for a numbered or named shop item, or None if not in a shop."""
    from world import evennia_systems as sysmod
    from world import jeweler
    from world import shop_economy as SE

    merchants = sysmod.merchants_here(caller)
    if not merchants:
        return None
    merchant = merchants[0]
    rows = SE.stock_rows(merchant, caller)
    row = SE.find_row(rows, text)
    if row is None:
        return "%s does not sell '%s'. Type list to see the goods." % (merchant.key, text)
    number = rows.index(row) + 1
    return jeweler.inspect_text(merchant, row, number)


def try_shop_number_inspect(caller, args):
    """True if args is a shop list number and the inspect text was shown."""
    text = (args or "").strip().lower()
    if text.startswith("at "):
        text = text[3:].strip()
    if not text.isdigit():
        return False
    out = shop_inspect_text(caller, text)
    if out is None:
        return False
    caller.msg(out)
    return True


class CmdInspect(Command):
    """
    Inspect a shop item before you buy it.

    Usage:
      inspect <#>
      inspect <item>

    Shows the item type, wear slot (or Passive Inventory Charm), stat
    bonuses, magic effects, weight in kg and the price you would pay.
    In a shop, look <#> and la <#> show the same details.
    """

    key = "inspect"
    aliases = ["appraise"]
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        _ready()
        caller = self.caller
        text = self.args.strip()
        if not text:
            caller.msg("Inspect what? Type inspect <#> with a number from list.")
            return
        out = shop_inspect_text(caller, text)
        if out is None:
            item = caller.search(text, quiet=True)
            if item:
                item = item[0]
                try:
                    caller.msg(caller.at_look(item))
                except Exception:
                    caller.msg(item.return_appearance(caller))
                return
            caller.msg("There is no merchant here. Stand in a shop and type inspect <#>.")
            return
        caller.msg(out)


class CmdForge(Command):
    """
    Have the Jeweler forge a gem into jewelry for gold.

    Usage:
      forge <gem> <ring|necklace|amulet|charm>
      forge <ring|necklace|amulet|charm> <gem>

    Examples:
      forge amethyst ring
      forge ruby amulet
      forge sapphire necklace
      forge emerald charm

    Uses Evennia's crafting recipes. The gem is taken from your inventory
    and Daphne charges gold for the work. Type recipes at the Jeweler to
    see every gem, fee and bonus.
    """

    key = "forge"
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        _ready()
        from evennia.contrib.game_systems.crafting.crafting import craft
        from world import jeweler

        caller = self.caller
        name = jeweler.parse_forge(self.args)
        if not name:
            caller.msg("Forge what? For example: forge amethyst ring. Type recipes at the Jeweler to see the gems.")
            return
        if jeweler.jeweler_here(caller) is None:
            caller.msg("Only the Jeweler can forge gems. Go to Daphne in the Valenholm Jeweler.")
            return
        cls = _recipe_class(name)
        if cls is None:
            caller.msg("Daphne does not know how to forge '%s'." % name)
            return
        carried = list(caller.contents)
        room_objs = [o for o in caller.location.contents if o != caller]
        chosen = []
        bench = next((o for o in room_objs + carried if o.tags.has("jeweler_bench", category="crafting_tool")), None)
        if bench is None:
            caller.msg("The jeweler's bench is not here.")
            return
        chosen.append(bench)
        gem = next((o for o in carried if o.tags.has(cls.gem, category="crafting_material")), None)
        if gem is None:
            caller.msg("You need %s %s to forge %s." % ("an" if cls.gem[0] in "aeiou" else "a", cls.gem, name))
            return
        chosen.append(gem)
        craft(caller, cls.name, *chosen)


class CmdCharms(Command):
    """
    See the passive charms you carry and which ones are active.

    Usage:
      charms

    Charms give their bonuses while they sit in your inventory. At most 5
    charms are active at once. Kept charms count first, then the highest
    tier (relic, grand, small).
    """

    key = "charms"
    aliases = ["charm"]
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        from world import jeweler

        caller = self.caller
        jeweler.sync_charm_pools(caller)
        caller.msg(jeweler.charms_text(caller))

class CmdReddragonMail(CmdMailCharacter):
    """
    Send and read letters between characters.

    Usage:
      mail                                   - list your letters
      mail <#>                               - read letter number #
      mail <character>=<subject>/<message>   - send a letter
      mail/reply <#>=<message>               - reply to a letter
      mail/delete <#>                        - delete a letter

    The Bank Clerk of Valenholm in the Valenholm City Bank keeps the letter rack,
    but letters can be read and sent from anywhere.
    """

    help_category = "General"

    def func(self):
        from world import gifts

        caller = self.caller
        arg = " ".join((self.args or "").lower().split())
        if not self.switches and arg in ("collect", "presents", "present", "birthday"):
            gifts.collect(caller)
            return
        listing = not self.switches and not arg
        if listing and getattr(caller, "db_typeclass_path", "") == "typeclasses.characters.Character":
            gifts.check_birthday(caller)
            parcels = gifts.pending(caller)
            if parcels:
                if gifts.at_npc(caller, "postmaster"):
                    gifts.collect(caller)
                else:
                    gifts.tell(caller, gifts.login_notice(caller))
        result = super().func()
        if result is not None:
            yield from result


class CmdBarterOnly(barter.CmdTrade):
    """Player barter, kept on 'barter' so 'trade' can speak on the Trade channel."""

    key = "barter"
    aliases = []


class CmdValue(Command):
    """
    Ask Sisong what she would pay for a beast part you carry.

    Usage:
      value <part>

    Sisong, Gnosis's sister in the Newbie Guild Entrance, buys beast
    parts such as rat tails, pelts, fangs and whiskers.
    """

    key = "value"
    aliases = ["appraise part"]
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        from world import sisong
        from world import shop_economy as SE

        caller = self.caller
        if sisong.sisong_here(caller) is not None:
            caller.msg(sisong.value_text(caller, self.args))
            return
        merchants = sysmod.merchants_here(caller)
        merchant = merchants[0] if merchants else None
        if merchant is None or not merchant.db.buys:
            caller.msg("Nobody here values items. Visit a merchant, or bring beast parts to Sisong in the Newbie Guild Entrance.")
            return
        text = self.args.strip()
        if not text:
            caller.msg("Value what? Usage: value <item>")
            return
        found = caller.search(text, location=caller, quiet=True)
        if not found:
            caller.msg("You are not carrying '%s'." % text)
            return
        item = found[0]
        if SE.sellable_reason(item) not in (None, "kept", "equipped"):
            caller.msg("%s is not interested in buying %s." % (merchant.key, item.key))
            return
        offer = SE.appraise_sell_offer(merchant, item, char=caller)
        if offer["remark"]:
            caller.msg(offer["remark"])
        else:
            caller.msg('%s says, "I can pay %s gold for %s."' % (
                merchant.key, format(int(offer["price"]), ","), item.key))


def system_commands():
    cmds = [
        CmdRecipes(), CmdList(), CmdBuy(), CmdSell(), CmdPurse(), CmdValue(),
        CmdInspect(), CmdForge(), CmdCharms(),
        CmdTraits(), CmdBless(), CmdBlessings(), CmdAsk(), CmdReddragonMail(),
        CmdBarterOnly(),
    ]
    from commands.gold_services import CmdBank, CmdBenefits
    cmds.extend([CmdBank(), CmdBenefits()])
    return cmds
