"""HOLM gold balance: level scaled coins, beast parts, training and services."""

ANCHORS = {
    # Tuition in gold for one percentage point of mastery.
    "tuition": ((1, 0), (4, 0), (5, 1), (7, 15), (10, 150), (20, 220), (30, 420),
                (40, 600), (50, 1100), (80, 1600), (100, 1900), (200, 4200),
                (300, 9000), (500, 18000)),
    # Service price for one full guild restoration.
    "service": ((1, 10), (4, 15), (5, 20), (7, 60), (10, 400), (20, 550), (30, 1000),
                (40, 1500), (50, 2600), (80, 3500), (100, 4200), (200, 9000),
                (300, 19000), (500, 38000)),
    "beast": ((1, 0.40), (2, 0.45), (5, 0.70), (10, 1.0), (20, 1.25), (30, 1.5),
              (50, 2.0), (100, 4.0), (200, 8.0), (300, 12.0), (500, 20.0)),
    "ordinary": ((1, 0), (5, 0), (10, 30), (20, 80), (30, 220), (40, 400), (50, 1000),
                 (80, 1800), (100, 2400), (200, 5500), (300, 12000), (500, 25000)),
    "endgame": ((1, 1.0), (35, 1.0), (50, 0.85), (100, 0.80), (200, 0.70),
                (300, 0.60), (500, 0.50)),
    # Full repair labour for the owner's level. Added to the item value cost.
    "repair": ((1, 0), (4, 0), (10, 400), (30, 1000), (50, 2500), (100, 4000),
               (200, 9000), (300, 18000), (500, 35000)),
}


def curve(name, level):
    pts = ANCHORS[name]
    try:
        lvl = max(1, int(level or 1))
    except (TypeError, ValueError):
        lvl = 1
    if lvl <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if lvl <= x1:
            return y0 + (y1 - y0) * (lvl - x0) / float(x1 - x0)
    return pts[-1][1]


def is_elf_forest(monster):
    db = monster.db
    return "elf_forest" in (getattr(db, "midhigh_area_id", None), getattr(db, "area_id", None))


def area_coin_factor(monster):
    """Elf Forest and areas up to level 35 keep their designed coins."""
    if is_elf_forest(monster):
        return 1.0
    return curve("endgame", monster.db.level or 1)


def service_price(char):
    return max(1, int(round(curve("service", char.db.level or 1))))


def level_block(char, required, label):
    required = int(required or 0)
    if required and int(char.db.level or 1) < required:
        return "%s requires level %d. You are level %d." % (label, required, int(char.db.level or 1))
    return None


def shop_row_level(merchant, row):
    from world import shop_economy as SE

    if not row.get("buyback"):
        spec = SE.CATALOG.get(row.get("name"), {})
        return int((spec.get("extra") or {}).get("shop_level", 0) or 0)
    try:
        entry = list(merchant.db.buyback_stock or [])[row["bb_index"]]
        return int((entry.get("attrs") or {}).get("shop_level", 0) or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return 0
