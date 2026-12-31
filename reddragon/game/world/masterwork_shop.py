"""Level gated masterwork equipment and consumables for HOLM shops."""

# Level gated masterwork goods. Appended after the basic stock so existing
# numbered shop entries keep their numbers.
MASTERWORK_TIERS = (
    # level, prefix, weapon price, potion price, elixir price, damage, armor, bonus
    (10, "Runed", 8000, 300, 1200, 4, 1, 3),
    (30, "Frostforged", 18000, 700, 3000, 8, 1, 4),
    (60, "Starforged", 50000, 2000, 8000, 12, 2, 5),
    (100, "Obsidian", 80000, 2800, 11000, 16, 2, 6),
    (200, "Voidbound", 180000, 6000, 24000, 26, 3, 8),
    (350, "Primordial", 400000, 12000, 48000, 38, 3, 10),
    (500, "Celestial", 800000, 22000, 85000, 50, 4, 12),
)


def _build_masterwork(SE):
    
    stock = {k: [] for k in ("sys_weaponsmith", "sys_armorer", "sys_magicshop", "sys_apothecary")}
    for lvl, pre, weapon, potion, elixir, dmg, armor, bonus in MASTERWORK_TIERS:
        tier = bonus // 2 + 1
        defs = []

        def add(shops, name, spec):
            spec["extra"]["shop_level"] = lvl
            spec["desc"] += " Requires level %d." % lvl
            SE.CATALOG[name] = spec
            for sh in shops:
                stock[sh].append(name)

        name = pre + " Blade"
        add(("sys_weaponsmith",), name.lower(), SE._w(
            name, weapon, "slash", "95 cm", 1.8,
            "A masterwork blade balanced for experienced fighters.", magic=True))
        SE.CATALOG[name.lower()]["extra"].update({"damage_bonus": dmg, "stats": {"hpr": tier}})

        name = pre + " Staff"
        add(("sys_magicshop",), name.lower(), SE._w(
            name, weapon, "blunt", "150 cm", 1.4,
            "A masterwork staff that helps its bearer recover spell power.", magic=True, material="carved wood"))
        SE.CATALOG[name.lower()]["extra"].update({
            "damage_bonus": max(1, dmg // 2), "stats": {"spr": tier * 2, "int": bonus // 2}})

        name = pre + " Plate"
        add(("sys_armorer",), name.lower(), SE._a(
            name, int(weapon * 0.9), "torso", 7.0,
            "Masterwork plate with fitted joints and a padded lining.", magic=True))
        SE.CATALOG[name.lower()]["extra"].update({"armor_bonus": armor, "stats": {"hpr": tier}})

        name = pre + " Cloak"
        add(("sys_armorer", "sys_magicshop"), name.lower(), SE._a(
            name, int(weapon * 0.65), "cloak", 1.0,
            "A lined travelling cloak woven with threads that restore the wearer.", magic=True, material="wool"))
        SE.CATALOG[name.lower()]["extra"].update({"armor_bonus": max(1, armor - 1), "stats": {"spr": tier, "wis": bonus // 2}})

        name = pre + " Leggings"
        add(("sys_armorer", "sys_magicshop"), name.lower(), SE._a(
            name, int(weapon * 0.55), "legs", 1.2,
            "Enchanted silk leggings made for long expeditions.", magic=True, material="silk"))
        SE.CATALOG[name.lower()]["extra"].update({"stats": {"spr": tier, "hpr": tier}})

        name = pre + " Life Potion"
        add(("sys_apothecary",), name.lower(), SE._p(
            name, potion, {"heal_hp": 100 + lvl * 5, "hp_percent": 50},
            "A strong red potion that restores at least 50% of your maximum HP."))

        name = pre + " Mana Potion"
        add(("sys_apothecary", "sys_magicshop"), name.lower(), SE._p(
            name, potion, {"heal_sp": 100 + lvl * 5, "sp_percent": 50},
            "A strong blue potion that restores at least 50% of your maximum SP."))

        name = pre + " Might Tonic"
        add(("sys_apothecary",), name.lower(), SE._p(
            name, elixir, {"buff_stats": ["STR", "DEX"], "buff_amount": bonus},
            "Raises STR and DEX by %d for 30 minutes." % bonus))
        SE.CATALOG[name.lower()]["extra"]["buff_duration"] = 1800

        name = pre + " Mind Elixir"
        add(("sys_apothecary", "sys_magicshop"), name.lower(), SE._p(
            name, elixir, {"buff_stats": ["INT", "WIS"], "buff_amount": bonus},
            "Raises INT and WIS by %d for 30 minutes." % bonus))
        SE.CATALOG[name.lower()]["extra"]["buff_duration"] = 1800
    return stock


def install_masterwork(SE):
    return _build_masterwork(SE)


def list_masterwork(caller, merchant, raw_arg):
    from world import shop_economy as SE

    rows = SE.stock_rows(merchant, caller)
    arg = raw_arg[len("masterwork"):].strip() if raw_arg.startswith("masterwork") and raw_arg != "masterworks" else ""
    if arg and not arg.isdigit():
        return "Usage: list masterwork [level]"
    tiers = sorted({int(SE.CATALOG[r["name"]]["extra"]["shop_level"]) for r in rows
                    if not r.get("buyback") and SE.is_masterwork(r["name"])})
    if not tiers:
        return "%s does not sell masterwork goods." % merchant.key
    level = int(caller.db.level or 1)
    if arg:
        show = {int(arg)}
    else:
        usable = [t for t in tiers if t <= level]
        show = set(usable[-1:]) if usable else set(tiers[:1])
    keep = {i for i, r in enumerate(rows, 1)
            if not r.get("buyback") and SE.is_masterwork(r["name"])
            and int(SE.CATALOG[r["name"]]["extra"]["shop_level"]) in show}
    formatted = SE.format_list(rows, masterwork=True)
    lines = ["%s sells masterwork goods:" % merchant.key,
             "Tiers by level: " + ", ".join(str(t) for t in tiers),
             formatted[0]]
    selected = [line for line in formatted[1:]
                if line.split() and line.split()[0].isdigit() and int(line.split()[0]) in keep]
    lines.extend(selected or [" Nothing for that level."])
    lines.append("Other tiers: list masterwork <level>")
    lines.append("Buy: buy <#> or buy <item>")
    lines.append("Stats: inspect <#>")
    lines.append("You carry %s." % SE.gold_text(SE.purse(caller)))
    return chr(10).join(lines)
