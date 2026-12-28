"""
Player commands for the Evennia built-in systems unlocked in Valenholm.

  recipes [recipe]          list the starter recipes, or show one recipe
  craft <recipe> [...]      Evennia's own craft command, with auto gathered ingredients
  list                      see what the merchant here sells
  buy <item>                buy from the merchant here
  sell <item>               sell a carried item to the merchant here
  purse                     see your silver (also coins, silver)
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

def _merchant_or_hint(caller, verb):
    merchants = sysmod.merchants_here(caller)
    if merchants:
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
    See what the merchant or barkeeper here sells (including loyalty discounts and secret menu items).

    Usage:
      list
      menu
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
        merchant = _merchant_or_hint(caller, "trade")
        if not merchant:
            return
        mood, greeting, stock = _merchant_stock(merchant, caller)
        lines = []
        if greeting:
            lines.append("|y%s|n" % greeting)
            lines.append("")
        tag_note = ""
        if mood == "happy":
            tag_note = " |g(20% Loyalty Discount + Secret Menu Unlocked!)|n"
        elif mood == "grumpy":
            tag_note = " |r(Grumpy +15% Rival-Reign Markup)|n"
        elif mood == "chaos":
            tag_note = " |R(ABSOLUTE CHAOS: Wild Price Swings!)|n"
        sanctuary_note = ""
        try:
            from world import npc_loyalty
            if mood == "chaos" and any(
                npc_loyalty.is_sanctuary_ration(merchant, n, sec, caller) for n, _p, sec in stock
            ):
                sanctuary_note = (
                    "|g[SANCTUARY RATIONING]|n Bread, water and basic ale stay at fair prices "
                    "for Level 1 to 5 newcomers, whatever the chaos outside."
                )
        except Exception:
            pass
        scar_note = ""
        try:
            from world import ecosystem
            if ecosystem.soul_scar_active(caller):
                scar_note = (
                    "|y%s eyes you sideways. 'Your soul keeps changing coats, friend. "
                    "Light one day, dark the next. We notice.'|n" % merchant.key
                )
        except Exception:
            pass
        if scar_note:
            lines.append(scar_note)
            lines.append("")
        lines.append("%s offers these goods for sale:%s" % (merchant.key, tag_note))
        if sanctuary_note:
            lines.append(sanctuary_note)
        lines.append("")
        for name, price, is_secret in stock:
            label = sysmod.GOODS[name]["key"]
            if is_secret:
                label += " |Y[SECRET MENU]|n"
            lines.append("  %-34s %s" % (label, sysmod.coin_text(price)))
        if not stock:
            lines.append("  Nothing today.")
        lines.append("")
        if merchant.db.buys:
            lines.append("%s also buys spare goods and gear. Type sell <item>." % merchant.key)
        lines.append("Buy with buy <item>. You carry %s." % sysmod.coin_text(sysmod.silver(caller)))
        caller.msg("\n".join(lines))


class CmdBuy(Command):
    """
    Buy an item from the merchant here.

    Usage:
      buy <item>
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
        text = self.args.strip()
        if not text:
            caller.msg("Buy what? Type list to see what %s sells." % merchant.key)
            return
        name, price = _match_stock(merchant, text, caller)
        if name is None:
            caller.msg("%s does not sell '%s'. Type list to see the goods for sale." % (merchant.key, text))
            return
        have = sysmod.silver(caller)
        if have < price:
            caller.msg("%s costs %s, but you carry only %s." % (sysmod.GOODS[name]["key"], sysmod.coin_text(price), sysmod.coin_text(have)))
            return
        obj = sysmod.spawn_good(name, caller)
        sysmod.add_silver(caller, -price)
        caller.msg("You buy %s from %s for %s. You now carry %s." % (
            obj.key, merchant.key, sysmod.coin_text(price), sysmod.coin_text(sysmod.silver(caller))))
        if caller.location:
            caller.location.msg_contents("%s buys %s from %s." % (caller.key, obj.key, merchant.key), exclude=[caller])


class CmdSell(Command):
    """
    Sell a carried item to the merchant here.

    Usage:
      sell <item>
    """

    key = "sell"
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        _ready()
        caller = self.caller
        merchant = _merchant_or_hint(caller, "trade")
        if not merchant:
            return
        if not merchant.db.buys:
            caller.msg("%s does not buy goods." % merchant.key)
            return
        text = self.args.strip()
        if not text:
            caller.msg("Sell what? Name an item you carry, for example: sell herbs")
            return
        item = caller.search(text, location=caller, quiet=True)
        if not item:
            caller.msg("You are not carrying '%s'." % text)
            return
        if len(item) > 1:
            # prefer an item that is not worn, wielded or kept
            free = [o for o in item if not (getattr(o, "is_equipped", False) or getattr(o, "is_kept", False))]
            item = free or list(item)
        item = item[0]
        if getattr(item, "is_equipped", False):
            caller.msg("Remove %s before you sell it." % item.key)
            return
        if getattr(item, "is_kept", False):
            caller.msg("%s is marked as kept. Type unkeep %s first if you really want to sell it." % (item.key, item.key))
            return
        if item.destination is not None or item.is_typeclass("typeclasses.cityfolk.CityNPC", exact=False):
            caller.msg("You cannot sell that.")
            return
        price = sysmod.sell_value(item)
        try:
            from world import stat_engine

            price = stat_engine.sell_price(caller, price)
        except Exception:
            pass
        name = item.key
        item.delete()
        sysmod.add_silver(caller, price)
        caller.msg("You sell %s to %s for %s. You now carry %s." % (
            name, merchant.key, sysmod.coin_text(price), sysmod.coin_text(sysmod.silver(caller))))


class CmdPurse(Command):
    """
    See how much silver you carry.

    Usage:
      purse
    """

    key = "purse"
    aliases = ["coins", "silver", "money"]
    locks = "cmd:all()"
    help_category = "Trade"

    def func(self):
        self.caller.msg("Your purse holds %s." % sysmod.coin_text(sysmod.silver(self.caller)))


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
        lines.append("  %-10s %s" % ("Silver", sysmod.silver(caller)))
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


class CmdBarterOnly(barter.CmdTrade):
    """Player barter, kept on 'barter' so 'trade' can speak on the Trade channel."""

    key = "barter"
    aliases = []


def system_commands():
    cmds = [
        CmdRecipes(), CmdList(), CmdBuy(), CmdSell(), CmdPurse(),
        CmdTraits(), CmdBless(), CmdBlessings(), CmdAsk(), CmdReddragonMail(),
        CmdBarterOnly(),
    ]
    return cmds
