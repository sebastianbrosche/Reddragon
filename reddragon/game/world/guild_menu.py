[... earlier output omitted: 502 lines, 16382 characters dropped from the start ...]
    title = "Welcome to the %s guild Hall." % guild
    rows = [
        ("a)", "Guild description", "b)", "Guild information"),
        ("c)", "List skills", "d)", "List spells"),
        ("e)", "Join the guild", "f)", "Advance a level"),
        ("g)", "Train a skill", "h)", "Study a spell"),
        ("i)", "Train skill as far as you can", "j)", "Study spell as far as you can"),
        ("k)", "Estimate a skill", "l)", "Estimate a spell"),
        ("m)", "Get help on a skill", "n)", "Get help on a spell"),
        ("o)", "Get new skill", "p)", "Get new spell"),
        ("id)", "Id guild item (costs 50 gold)", "q)", "Quit"),
    ]
    lines = [RULE, title, RULE]
    for k1, t1, k2, t2 in rows:
        lines.append("%4s  %-32s%4s  %s" % (k1, t1, k2, t2))
    from world.guild_lineup import guild_race_lines
    lines.append(RULE)
    lines.extend(guild_race_lines(guild))
    lines.append(RULE)
    lines.append("")
    lines.append("[%s]" % MENU_CHOICES)
    return "\n".join(lines)


def description_text(guild):
    G = _G()
    data = G.GUILDS.get(guild) or {}
    lines = []
    desc = data.get("desc") or "This order trains dedicated adventurers."
    lines.extend(textwrap.wrap(desc, 74))
    role = data.get("role")
    if role and role != desc:
        lines.append("")
        lines.extend(textwrap.wrap(role, 74))
    order = data.get("order")
    if order:
        lines.append("")
        lines.append("Order: %s" % order)
    try:
        from world import guild_mastery as GM
        spec = GM.BOUND_GUILD_ITEMS.get(guild)
    except Exception:
        spec = None
    if spec:
        lines.append("")
        lines.extend(textwrap.wrap(
            "Guild symbol: %s. %s" % (spec.get("name", "guild emblem"), spec.get("desc", "")), 74))
    tree = data.get("tree") or []
    branches = [n.get("name") for n in tree if int(n.get("tier", 1) or 1) > 1 and n.get("name")]
    if branches:
        lines.append("")
        lines.extend(textwrap.wrap("Paths of advancement: %s." % "; ".join(branches), 74))
    if guild == "Shapeshifter":
        lines.append("")
        lines.append("Branches: Thornblade, Adept of the Stones.")
        lines.append("Beast forms: Shapeshifter.")
    from world.guild_lineup import guild_race_lines
    lines.append("")
    lines.extend(guild_race_lines(guild))
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def _box(lines, width=72):
    inner = width - 4
    out = ["   " + "-" * width + "   "]
    for ln in lines:
        if ln is None:
            out.append("   |" + " " * (width - 2) + "|   ")
            continue
        out.append("   | " + ln.center(inner) + " |   ")
    out.append("   " + "-" * width + "   ")
    return out


def information_text(char, guild):
    G = _G()
    data = G.GUILDS.get(guild) or {}
    kind_word = "freestanding" if is_freestanding(guild) else "alpha level"
    head = "Guild info on %s. A %s guild of %s." % (
        guild.lower(), kind_word, data.get("order", "HOLM"))
    body = [head, "-" * 45]
    by_level = {}
    for kind in ("skill", "spell"):
        for ab, lvl in guild_abilities(guild, kind):
            by_level.setdefault(lvl, {"skill": [], "spell": []})[kind].append(ab)
    for lvl in sorted(by_level):
        for kind, label in (("skill", "New Skills"), ("spell", "New Spells")):
            names = by_level[lvl][kind]
            if not names:
                continue
            body.append("[Level %02d]" % lvl)
            text = _join_names(names)
            for piece in textwrap.wrap("%s: %s" % (label, text), 66):
                body.append(piece)
    gl = guild_level_of(char, guild)
    from world.guild_lineup import guild_race_lines
    body.append(None)
    body.extend(guild_race_lines(guild))
    body.append(None)
    if gl:
        body.append("You stand at Guild Level %d." % gl)
    else:
        body.append("You are not yet a member of this guild.")
    body.append("-" * 45)
    lines = _box(body)
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def _join_names(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def list_text(char, guild, kind):
    label = "Skills" if kind == "skill" else "Spells"
    width = 70
    top = "." + "-" * width + "."
    sep = "+" + "-" * width + "+"
    head = "| %-32s | %-3s | %-3s | %-3s | %-6s | %-6s |" % (label, "Lvl", "%", "Max", "Exp:", "$")
    lines = [top, head, sep]
    rows = guild_abilities(guild, kind)
    cap_default = None
    for ab, lvl in rows:
        cap = racial_cap(char, ab)
        cap_default = cap
        if is_trainable(char, guild, ab):
            cur = raw_mastery(char, ab)
            if cur >= cap:
                pct, xp, coins = str(cur), "max", "max"
            else:
                pct, xp, coins = str(cur), _short(step_xp(cur, char, ability=ab)), _short(int(round(guild_training_cost(char, cur, min(cap, cur + 1), ab) / 100.0)))
        else:
            pct, xp, coins = "-", "unaval", "unaval"
        lines.append("| %-32s | %-3d | %3s | %-3d | %-6s | %-6s |" % (
            ab[:32], lvl, pct, cap, xp, coins))
    lines.append(sep)
    lines.append("| %-68s |" % ("Total: %d" % len(rows)))
    lines.append("'" + "-" * 17 + "'")
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def help_card(char, guild, ability):
    spec = _G().ALL_ABILITIES.get(ability) or {}
    kind = ability_kind(ability)
    style = str(spec.get("style", "passive"))
    lvl = unlock_level(guild, ability)
    rule = "-" * 70
    lines = [rule, "%s  (%s)" % (ability, guild), rule]
    lines.append("Guild Level      : %s" % (lvl if lvl is not None else "?"))
    lines.append("Type             : %s, %s" % (kind, style))
    lines.append("Damage type      : %s" % STYLE_DAMAGE.get(style, style))
    if kind == "spell":
        cost_shown = int(round(int(spec.get("cost", 0) or 0) * _P().offensive_cost_mult(ability, char)))
        lines.append("SP Cost          : %s" % cost_shown)
        if spec.get("instant"):
            lines.append("Casting time     : instant")
        else:
            lines.append("Casting time     : two combat rounds (quick chant may make it one)")
        if spec.get("chant"):
            lines.append("Chant            : %s" % spec.get("chant"))
    else:
        lines.append("SP Cost          : none")
        lines.append("Use time         : one combat round" if style != "passive" else "Use time         : passive, always active")
    lines.append("Affecting skills : %s mastery, your level" % ability)
    cur = raw_mastery(char, ability)
    lines.append("Base XP cost     : %d experience and %s for the next step" % (
        step_xp(cur, char), coins_text(guild_training_cost(char, cur, min(racial_cap(char, ability), cur + _P().TRAIN_STEP) if cur < racial_cap(char, ability) else cur + 1, ability))))
    lines.append("Racial maximum   : %d%%" % racial_cap(char, ability))
    lines.append(rule)
    lines.extend(textwrap.wrap(spec.get("desc") or "No description is recorded.", 70))
    lines.append(rule)
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


# ------------------------------------------------------------------ actions
def _master_name(master, guild):
    if master is not None:
        try:
            from world.playground import GUILD_MASTER_NAMES
            return GUILD_MASTER_NAMES.get(guild, master.key)
        except Exception:
            return master.key
    return "The Guild Master"


MOBILE_RULE = "-" * 36


def format_join_guild(guild, order="", desc="", unlocked=None, legacies_txt=None):
    """Mobile-first <= 36-col announcement for joining a guild."""
    article = "an" if guild and guild[0].upper() in "AEIOU" else "a"
    lines = [
        MOBILE_RULE,
        "|wYou are now %s %s.|n" % (article, guild),
    ]
    if order:
        lines.append("|c%s|n" % str(order)[:36])
    if desc:
        lines.append("")
        first_sent = str(desc).strip().split(".")[0].strip() + "."
        wrapped = textwrap.wrap(first_sent, 36)
        lines.extend(wrapped[:2])
    if unlocked:
        lines.append("")
        u_lines = textwrap.wrap("Unlocked: " + ", ".join(unlocked), 36)
        for i, ul in enumerate(u_lines):
            if i == 0 and ul.startswith("Unlocked: "):
                lines.append("|gUnlocked:|n " + ul[len("Unlocked: "):])
            else:
                lines.append(ul)
    if legacies_txt:
        lines.append("")
        lines.extend(textwrap.wrap("Legacies: " + str(legacies_txt), 36))
    try:
        from world import guild_lineup as _GL
        _rl = _GL.guild_race_lines(guild)
        if _rl:
            lines.append("")
            for _line in _rl:
                lines.extend(textwrap.wrap(_line, 36))
    except Exception:
        pass
    if guild in ("Shapeshifter", "Grovekeeper"):
        lines.append("")
        lines.extend(textwrap.wrap(
            "Druid woodsman craft: gather roots, leaves and binding in forests and groves. "
            "Craft root staff (2 roots) or leaf blade (2 leaves, 1 binding).", 36))
    cand = "guild " + guild.lower().split()[0]
    g_cmd = cand if len(cand) <= 13 else "guild <name>"
    lines.extend([
        "",
        "|yCommands:|n",
        "  |w%-13s|n %s" % ("skills", "View your skills"),
        "  |w%-13s|n %s" % ("spells", "View your spells"),
        "  |w%-13s|n %s" % ("list skills", "Trainable skills"),
        "  |w%-13s|n %s" % (g_cmd, "Inspect guild"),
        "  |w%-13s|n %s" % ("advance guild", "Next guild rank"),
        MOBILE_RULE,
    ])
    return "\n".join(lines)


def format_advance_level(new_level, spent, remaining, max_hp, hp_gain, max_sp=None, stat_gains=None):
    """Mobile-first <= 36-col announcement for Character Level advancement."""
    lines = [
        MOBILE_RULE,
        "|wYou are now Level %d!|n" % int(new_level),
        "",
        "Spent: %d XP (Left: %d)" % (int(spent), int(remaining)),
    ]
    if max_sp is not None:
        lines.append("HP: %d (+%d)  SP: %d" % (int(max_hp), int(hp_gain), int(max_sp)))
    else:
        lines.append("HP: %d (+%d)" % (int(max_hp), int(hp_gain)))
    if stat_gains:
        try:
            from world.races import STAT_NAMES, STATS
        except Exception:
            STAT_NAMES, STATS = {}, list(stat_gains)
        lines.append("")
        for key in sorted(stat_gains, key=lambda k: (-int(stat_gains[k]), STATS.index(k) if k in STATS else 99)):
            name = STAT_NAMES.get(key, key)
            lines.append("|g+%d to %s|n" % (int(stat_gains[key]), name.lower()))
    lines.append("Vitals fully restored.")
    lines.append(MOBILE_RULE)
    return "\n".join(lines)


def format_advance_guild(guild, new_gl, spent, remaining, unlocked=None):
    """Mobile-first <= 36-col announcement for Guild Level advancement."""
    title = "%s Guild Level %d!" % (guild, int(new_gl))
    lines = [
        MOBILE_RULE,
        "|w%s|n" % title[:36],
        "",
        "Spent: %d XP (Left: %d)" % (int(spent), int(remaining)),
        "Bonus: +5 max HP, +8 max SP",
    ]
    if unlocked:
        lines.append("")
        for ab in unlocked:
            lines.append("|cYou learned a new %s: %s!|n" % (ability_kind(ab), ab))
    lines.append(MOBILE_RULE)
    return "\n".join(lines)


def list_mobile_text(char, guild, kind):
    """Mobile-first <= 36-col list skills / list spells at a Guild Master."""
    P = _P()
    P.ensure(char)
    label = "Skills" if kind == "skill" else "Spells"
    rows = guild_abilities(guild, kind)
    is_mem = member_of(char, guild)
    gl = guild_level_of(char, guild) if is_mem else 0
    hdr = "|w%s %s|n" % (guild[:24], label)
    if is_mem:
        hdr = "|w%s %s|n (GL %d)" % (guild[:18], label, gl)
    lines = [
        hdr,
        MOBILE_RULE,
        "%-17s %4s %6s %6s" % (label[:-1], "Now", "Next5%", "XP"),
        MOBILE_RULE,
    ]
    unlocked_rows = []
    locked_rows = []
    for ab, lvl in rows:
        if is_mem and lvl <= gl:
            unlocked_rows.append((ab, lvl))
        else:
            locked_rows.append((ab, lvl))

    if unlocked_rows:
        for ab, lvl in unlocked_rows:
            cur = raw_mastery(char, ab)
            cap = racial_cap(char, ab)
            if cur >= cap:
                nxt_s, xp_s = "MAX", "-"
            else:
                nxt = min(cap, cur + P.TRAIN_STEP)
                nxt_s = "%d%%" % nxt
                xp_s = _short(P.cost_between(cur, nxt, ability=ab, char=char))
            lines.append("%-17s %3d%% %6s %6s" % (ab[:17], cur, nxt_s, xp_s))
    else:
        if is_mem:
            lines.append("None unlocked at GL %d." % gl)
        else:
            lines.append("Join %s to train." % guild[:20])

    if locked_rows:
        lines.append(MOBILE_RULE)
        lines.append("|yLocked (by Guild Level):|n")
        for ab, lvl in locked_rows:
            lines.append("GL%-2d %s" % (lvl, ab[:31]))

    lines.append(MOBILE_RULE)
    xp = int(getattr(char.db, "xp", 0) or 0)
    lines.append("XP: %d  Use: train <%s>" % (xp, label[:-1].lower()))
    return "\n".join(lines)


def join_guild(char, guild, master=None):
    P = _P()
    P.ensure(char)
    try:
        from world import guild_reveal
        refusal = guild_reveal.join_refusal(char, guild)
        if refusal:
            return refusal
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    name = _master_name(master, guild)
    if member_of(char, guild):
        return "You are already in %s (GL %d)." % (guild, guild_level_of(char, guild))
    if is_freestanding(guild):
        from world import freestanding_guilds as FG
        current = P.char_class(char)
        ok, reason = FG.can_join(
            guild,
            None if current == "Adventurer" else current,
            alpha_level=int(char.db.level or 1),
            current_freestanding=P.freestanding_guild(char),
        )
        if not ok:
            return "%s\n%s shakes their head at you." % (reason, name)
        char.db.freestanding_guild = guild
        levels = dict(char.db.freestanding_levels or {})
        levels.setdefault(guild, 1)
        char.db.freestanding_levels = levels
        starters = [ab for ab, lvl in guild_abilities(guild) if lvl <= 1]
        mark_learned(char, guild, starters)
        spec = _G().GUILDS.get(guild) or {}
        if guild == "Travelers' Guild":
            from world import traveler_guild
            return traveler_guild.welcome_text(char)
        return format_join_guild(guild, spec.get("order", "Freestanding"), spec.get("desc", ""), unlocked=starters)
    level = int(char.db.level or 1)
    if level < GUILD_LEVEL_GATE:
        return ("Reach Level %d before joining %s." % (GUILD_LEVEL_GATE, guild))
    trees = main_guilds_of(char)
    if len(trees) >= MAX_MAIN_GUILD_TREES:
        return (
            "Two-Tree Mastery allows at most %d main guild trees (%s).\n"
            "Standalone guilds (Traveler, Navigator, Blacksmith, Enchanter) remain freely joinable.\n"
            "Use: reincarnate %s"
            % (MAX_MAIN_GUILD_TREES, ", ".join(trees), guild.lower())
        )
    if len(trees) == 1:
        first_tree = trees[0]
        if not has_maxed_tree(char, first_tree):
            return (
                "You must max out your first guild tree (%s, Guild Level %d / %d) "
                "before joining a second main guild tree.\n"
                "Standalone guilds remain freely joinable."
                % (first_tree, guild_level_of(char, first_tree), MAX_GUILD_LEVEL)
            )
        trees.append(guild)
        char.db.main_guilds = trees
        mlevels = dict(getattr(char.db, "main_guild_levels", None) or {})
        mlevels.setdefault(first_tree, guild_level_of(char, first_tree))
        mlevels[guild] = 1
        char.db.main_guild_levels = mlevels
        char.db.char_class = guild
        char.db.guild_level = 1
    else:
        char.db.main_guilds = [guild]
        char.db.main_guild_levels = {guild: 1}
        char.db.char_class = guild
        char.db.guild_level = 1
    try:
        from world import achievements
        achievements.on_join_guild(char, guild)
    except Exception:
        pass
    starters = [ab for ab, lvl in guild_abilities(guild) if lvl <= 1]
    mark_learned(char, guild, starters)
    spec = _G().GUILDS.get(guild) or {}
    leg = P.legacy_summary(char) if P.legacies(char) else None
    return format_join_guild(guild, spec.get("order", ""), spec.get("desc", ""), unlocked=starters, legacies_txt=leg)


def advance_guild(char, guild, master=None):
    if guild == "Travelers' Guild":
        from world import traveler_guild
        return traveler_guild.wrap(traveler_guild.advance_travelers(char))
    name = _master_name(master, guild)
    if not member_of(char, guild):
        return ("You are not a member of %s.\nJoin the guild first." % guild)
    gl = guild_level_of(char, guild)
    if gl >= max_level_for(guild):
        return "You are already Guild Level %d in %s." % (gl, guild)
    next_gl = gl + 1
    char_level = int(char.db.level or 1)
    if char_level < next_gl:
        return ("Reach Character Level %d before\nadvancing to Guild Level %d." % (next_gl, next_gl))
    need = guild_xp_to_next(gl)
    if guild == "Wayfarer":
        # Wayfarer levels past 20 stay cheap: the level 20 price, scaled down.
        from world.guild_lineup import WAYFARER_XP_MULT
        need = max(1, int(round(guild_xp_to_next(min(gl, 19)) * WAYFARER_XP_MULT)))
    xp = int(char.db.xp or 0)
    if xp < need:
        return ("You still need %d more experience\nto advance to Guild Level %d." % (need - xp, next_gl))
    char.db.xp = xp - need
    set_guild_level(char, guild, next_gl)
    try:
        from world import plaques
        plaques.on_advance(char)
    except Exception:
        pass
    char.db.max_hp = int(char.db.max_hp or 0) + 5
    char.db.hp = int(char.db.max_hp)
    if char.db.max_sp is not None:
        char.db.max_sp = int(char.db.max_sp) + 8
        char.db.sp = int(char.db.max_sp)
    fresh = [ab for ab, lvl in guild_abilities(guild) if lvl == next_gl]
    if fresh:
        mark_learned(char, guild, fresh)
    return format_advance_guild(guild, next_gl, need, int(char.db.xp), unlocked=fresh)


def resolve_ability(guild, text, kind):
    text = " ".join((text or "").strip().lower().replace("_", " ").split())
    if not text:
        return None
    options = [ab for ab, lvl in guild_abilities(guild, kind)]
    if text in options:
        return text
    norm = _P().normalize(text)
    if norm in options:
        return norm
    hits = [ab for ab in options if ab.startswith(text)]
    if len(hits) == 1:
        return hits[0]
    hits = [ab for ab in options if text in ab]
    if len(hits) == 1:
        return hits[0]
    return None


def _train_guard(char, guild, ability, kind):
    word = "skill" if kind == "skill" else "spell"
    if not member_of(char, guild):
        return "You are not a member of %s, so you cannot train its %ss here." % (guild, word)
    if not is_trainable(char, guild, ability):
        return "%s opens at Guild Level %d. You are Guild Level %d." % (
            ability, unlock_level(guild, ability), guild_level_of(char, guild))
    return None


def train_once(char, guild, ability, kind):
    """Train one 5% step (clamped to racial cap). Returns (ok, message, xp_spent, coins_spent, gained)."""
    P = _P()
    guard = _train_guard(char, guild, ability, kind)
    if guard:
        return False, guard, 0, 0, 0
    cur = raw_mastery(char, ability)
    cap = racial_cap(char, ability)
    if cur >= cap:
        return False, "Your %s is at your racial cap (%d%%)." % (ability, cap), 0, 0, 0
    nxt = min(cap, cur + P.TRAIN_STEP)
    gained = nxt - cur
    xp_cost = P.cost_between(cur, nxt, ability=ability, char=char)
    coin_cost = guild_training_cost(char, cur, nxt, ability)
    xp = int(char.db.xp or 0)
    verb = "train" if kind == "skill" else "study"
    if xp < xp_cost:
        shortfall = max(1, xp_cost - xp)
        return False, ("You need %d more experience to %s %s. (%d%%->%d%% costs %d XP, you have %d XP.)"
                       % (shortfall, verb, ability, cur, nxt, xp_cost, xp)), 0, 0, 0
    if purse_bronze(char) < coin_cost:
        coin_short = max(1, coin_cost - purse_bronze(char))
        return False, ("You need %s more to %s %s. (%d%%->%d%% costs %s, you carry %s.)"
                       % (coins_text(coin_short), verb, ability, cur, nxt, coins_text(coin_cost), coins_text(purse_bronze(char)))), 0, 0, 0
    char.db.xp = xp - xp_cost
    spend_bronze(char, coin_cost)
    set_mastery(char, ability, nxt)
    s = dict(char.db.mastery_spent or {})
    s[ability] = int(s.get(ability, 0) or 0) + xp_cost
    char.db.mastery_spent = s
    mark_learned(char, guild, [ability])
    verb = "train" if kind == "skill" else "study"
    return True, ("You %s %s: %d%% -> %d%%\nSpent %d XP and %s."
                  % (verb, ability, cur, nxt, xp_cost, coins_text(coin_cost))), xp_cost, coin_cost, gained


def train_far(char, guild, ability, kind):
    guard = _train_guard(char, guild, ability, kind)
    if guard:
        return guard
    start = raw_mastery(char, ability)
    cap = racial_cap(char, ability)
    if start >= cap:
        return "Your %s is already at your racial maximum of %d%%." % (ability, cap)
    total_xp = 0
    total_coins = 0
    steps = 0
    stop = ""
    while True:
        ok, msg, xp, coins, gained = train_once(char, guild, ability, kind)
        if not ok:
            stop = msg
            break
        total_xp += xp
        total_coins += coins
        steps += 1
    end = raw_mastery(char, ability)
    lines = []
    if steps:
        lines.append("Trained %s: %d%% -> %d%% (%d steps)" % (ability, start, end, steps))
        lines.append("Spent: %d XP, %s" % (total_xp, coins_text(total_coins)))
    if end >= cap:
        lines.append("Reached your racial maximum (%d%%)." % cap)
    elif stop:
        lines.append(stop)
    lines.append("Left: %d XP, %s." % (int(char.db.xp or 0), coins_text(purse_bronze(char))))
    return "\n".join(lines)


def estimate(char, guild, ability, kind):
    P = _P()
    cur = raw_mastery(char, ability)
    cap = racial_cap(char, ability)
    lvl = unlock_level(guild, ability)
    if cur >= cap:
        return "%s is already at your racial maximum of %d%%." % (ability, cap)
    nxt = min(cap, cur + P.TRAIN_STEP)
    xp = P.cost_between(cur, cap, ability=ability, char=char)
    coins = guild_training_cost(char, cur, cap, ability)
    nxt_xp = P.cost_between(cur, nxt, ability=ability, char=char)
    nxt_coins = guild_training_cost(char, cur, nxt, ability)
    lines = [
        "%s (%s, Guild Level %s)" % (ability, kind, lvl),
        "  Current mastery : %d%%" % cur,
        "  Racial maximum  : %d%%" % cap,
        "  Next %d%% step   : %d XP, %s" % (nxt - cur, nxt_xp, coins_text(nxt_coins)),
        "  To reach %d%%    : %d XP, %s" % (cap, xp, coins_text(coins)),
        "  You hold        : %d XP, %s" % (int(char.db.xp or 0), coins_text(purse_bronze(char))),
    ]
    if not is_trainable(char, guild, ability):
        lines.append("  Not available yet at your guild level.")
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def get_new(char, guild, kind, master=None):
    word = "skill" if kind == "skill" else "spell"
    name = _master_name(master, guild)
    if not member_of(char, guild):
        return "You are not a member of %s.\n%s shakes their head at you." % (guild, name)
    fresh = unclaimed(char, guild, kind)
    if not fresh:
        avail = available_now(char, guild, kind)
        later = [(ab, lvl) for ab, lvl in guild_abilities(guild, kind) if lvl > guild_level_of(char, guild)]
        msg = "%s says: 'You already know every %s open to you at Guild Level %d.'" % (
            name, word, guild_level_of(char, guild))
        if later:
            msg += "\nNext %s: %s at Guild Level %d." % (word, later[0][0], later[0][1])
        elif not avail:
            msg += ""
        return msg
    mark_learned(char, guild, [ab for ab, lvl in fresh])
    for ab, lvl in fresh:
        if raw_mastery(char, ab) <= 0:
            set_mastery(char, ab, 1)
    return "|g%s teaches you %s: %s.|n" % (
        name, "a new skill" if kind == "skill" and len(fresh) == 1 else
        ("new skills" if kind == "skill" else ("a new spell" if len(fresh) == 1 else "new spells")),
        ", ".join(ab for ab, lvl in fresh))


def identify_guild_item(char, guild, master=None):
    name = _master_name(master, guild)
    try:
        from world import guild_mastery as GM
        spec = GM.BOUND_GUILD_ITEMS.get(guild)
    except Exception:
        spec = None
    if not member_of(char, guild):
        return "You carry no guild item of %s.\n%s shakes their head at you." % (guild, name)
    if purse_bronze(char) < ID_FEE_BRONZE:
        return ("%s asks %s to identify your guild item, and you carry %s." % (
            name, coins_text(ID_FEE_BRONZE), coins_text(purse_bronze(char))))
    spend_bronze(char, ID_FEE_BRONZE)
    if not spec:
        return "%s studies your guild item and finds it genuine. (%s paid.)" % (name, coins_text(ID_FEE_BRONZE))
    lines = [
        "%s turns your guild item over in the light. (%s paid.)" % (name, coins_text(ID_FEE_BRONZE)),
        "  Item       : %s" % spec.get("name"),
        "  Guild      : %s" % guild,
        "  Slot       : %s" % str(spec.get("slot", "guild emblem")).replace("_", " "),
        "  Bound      : yes, it cannot be dropped, sold or unequipped",
    ]
    if spec.get("desc"):
        lines.extend(textwrap.wrap("  Lore       : " + spec["desc"], 74))
    if spec.get("perk"):
        lines.extend(textwrap.wrap("  Perk       : " + spec["perk"], 74))
    lines.append("  Guild Level: %d" % guild_level_of(char, guild))
    return "\n".join(lines)


# ------------------------------------------------------------------ EvMenu
PROMPTS = {
    "g": ("skill", "train"),
    "h": ("spell", "study"),
    "i": ("skill", "trainfar"),
    "j": ("spell", "studyfar"),
    "k": ("skill", "estimate"),
    "l": ("spell", "estimate"),
    "m": ("skill", "help"),
    "n": ("spell", "help"),
}


def _state(caller):
    st = caller.ndb.guild_menu
    if not isinstance(st, dict):
        st = {"mode": "menu", "guild": None, "master": None, "page": ""}
        caller.ndb.guild_menu = st
    return st


def _node(caller, raw_string, **kwargs):
    st = _state(caller)
    if st.get("mode") == "page":
        text = st.get("page", "") + "\n\n" + menu_text(st["guild"])
    elif st.get("mode") == "prompt":
        kind, action = st["prompt"]
        text = menu_text(st["guild"]) + "\nWhich %s? (press enter to go back)" % kind
    else:
        text = menu_text(st["guild"])
        if st.get("notice"):
            text = st["notice"] + "\n" + text
    st["notice"] = ""
    options = ({"key": "_default", "goto": _handle},)
    return text, options


def _handle(caller, raw_string, **kwargs):
    st = _state(caller)
    guild = st["guild"]
    master = st.get("master")
    cmd = (raw_string or "").strip()
    low = cmd.lower()

    if st.get("mode") == "page":
        st["mode"] = "menu"
        if low in ("q", "quit"):
            return _quit(caller)
        return "main"

    if st.get("mode") == "prompt":
        kind, action = st["prompt"]
        st["mode"] = "menu"
        if not cmd:
            return "main"
        ability = resolve_ability(guild, cmd, kind)
        if ability is None:
            st["notice"] = "The %s guild teaches no %s called '%s'." % (guild, kind, cmd)
            return "main"
        if action in ("train", "study"):
            ok, msg, xp, coins, gained = train_once(caller, guild, ability, kind)
            st["notice"] = msg
            return "main"
        if action in ("trainfar", "studyfar"):
            st["notice"] = train_far(caller, guild, ability, kind)
            return "main"
        if action == "estimate":
            st["mode"] = "page"
            st["page"] = estimate(caller, guild, ability, kind)
            return "main"
        if action == "help":
            st["mode"] = "page"
            st["page"] = help_card(caller, guild, ability)
            return "main"
        return "main"

    if low in ("q", "quit", "exit") and st.get("mode") != "prompt":
        return _quit(caller)
    if low == "a":
        st["mode"] = "page"
        st["page"] = description_text(guild)
    elif low == "b":
        st["mode"] = "page"
        st["page"] = information_text(caller, guild)
    elif low == "c":
        st["mode"] = "page"
        st["page"] = list_text(caller, guild, "skill")
    elif low == "d":
        st["mode"] = "page"
        st["page"] = list_text(caller, guild, "spell")
    elif low == "e":
        was_member = member_of(caller, guild)
        st["notice"] = join_guild(caller, guild, master)
        if not was_member and master is not None and member_of(caller, guild):
            # Let the join notice appear before the master offers a spare.
            from evennia.utils.utils import delay
            from world import guild_weapons

            delay(0.2, guild_weapons.after_join, caller, master, persistent=False)
    elif low == "f":
        st["notice"] = advance_guild(caller, guild, master)
    elif low in PROMPTS:
        st["mode"] = "prompt"
        st["prompt"] = PROMPTS[low]
    elif low == "o":
        st["notice"] = get_new(caller, guild, "skill", master)
    elif low == "p":
        st["notice"] = get_new(caller, guild, "spell", master)
    elif low == "id":
        st["notice"] = identify_guild_item(caller, guild, master)
    elif low == "":
        pass
    else:
        st["notice"] = "'%s' is not a menu choice. Pick a letter from the list, or q to quit." % cmd
    return "main"


def _quit(caller):
    from evennia.utils.evmenu import EvMenuGotoAbortMessage
    menu = caller.ndb._evmenu
    master = (caller.ndb.guild_menu or {}).get("master")
    caller.ndb.guild_menu = None
    if menu:
        menu.close_menu()
    name = master.key if master is not None else "The Guild Master"
    raise EvMenuGotoAbortMessage("You thank %s and step away from the guild menu." % name)


def _plain_menu_class():
    from evennia.utils.evmenu import EvMenu

    class PlainGuildMenu(EvMenu):
        """EvMenu without the underscore border lines around each node."""

        def nodetext_formatter(self, nodetext):
            return nodetext.strip(chr(10))

        def node_formatter(self, nodetext, optionstext):
            return nodetext + ((chr(10) + optionstext) if optionstext else "")

    return PlainGuildMenu


def open_guild_menu(caller, master):
    """Open the classic guild menu for the guild this master teaches."""
    EvMenu = _plain_menu_class()

    guild = guild_master_guild(master)
    if not guild:
        return False
    caller.ndb.guild_menu = {"mode": "menu", "guild": guild, "master": master, "page": "", "notice": ""}
    EvMenu(
        caller,
        {"main": _node},
        startnode="main",
        auto_quit=False,
        auto_look=False,
        auto_help=False,
        cmd_on_exit=None,
        persistent=False,
    )
    return True


def try_guild_master_talk(caller, target, topic=""):
    """Hook for the talk command. Returns True when the guild menu was opened."""
    if target is not None:
        try:
            from world import subguilds
            reply = subguilds.talk_sub_master(caller, target, topic)
            if reply is not None:
                caller.msg(reply)
                return True
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    if target is None or guild_master_guild(target) is None:
        return False
    try:
        return open_guild_menu(caller, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return False


# ------------------------------------------------------------------ Portal Room and guild halls
def _portal_room():
    from world import playground as PG
    return PG.guild_masters_room()


def _hall_key(guild):
    if guild in ("Shapeshifter", "Grovekeeper"):
        guild = {"Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}[guild]
    return guild if guild.endswith("Guild") else "%s Guild Hall" % guild


def _find_hall(guild):
    from evennia.objects.models import ObjectDB
    for obj in ObjectDB.objects.filter(db_tags__db_category=HALL_TAG_CATEGORY).order_by("id"):
        if _G().guild_display_name(obj.db.guild_hall_for) == _G().guild_display_name(guild):
            return obj
    return ObjectDB.objects.filter(db_key__iexact=_hall_key(guild), db_location__isnull=True).first()


def _ensure_exit(location, key, destination, aliases=()):
    from evennia.utils.create import create_object
    for ex in location.exits:
        if ex.key.lower() == key.lower():
            if ex.destination != destination:
                ex.destination = destination
            for al in aliases:
                ex.aliases.add(al)
            if ex.is_typeclass("typeclasses.exits.BoundaryExit", exact=True):
                # Old placeholder exits in the Portal Room refused to move players.
                ex.swap_typeclass("typeclasses.exits.Exit", clean_attributes=False)
                ex.attributes.remove("boundary_dest")
            return ex
    ex = create_object("typeclasses.exits.Exit", key=key, location=location, destination=destination)
    for al in aliases:
        ex.aliases.add(al)
    return ex


def ensure_portal_room():
    """Turn the room southwest of the Adventurer Guild Entrance into the Portal Room
    and give every guild its own Guild Hall with its Guild Master."""
    from evennia.utils.create import create_object
    from world import playground as PG

    portal = _portal_room()
    if not portal:
        return {"portal": None, "halls": 0}
    portal.key = "Portal Room"
    portal.aliases.add("Hall of Guild Masters")
    portal.aliases.add("guild masters")
    portal.aliases.add("portal room")
    portal.tags.add(PORTAL_TAG, category=HALL_TAG_CATEGORY)
    portal.db.desc = (
        "A round chamber of pale stone lies beneath a domed ceiling painted with the seven "
        "base guilds. Arched doorways ring the walls, each carved with the name of a guild "
        "and shimmering faintly with the colour of its banner. Some doorways are dark; "
        "others exist, and they are not taking walk-ins. Step through an open doorway "
        "to enter that guild's hall and speak with its Guild Master "
        "(|wtalk <guildmaster>|n). Type |wguilds|n to see the guilds open to you. "
        "Northeast returns to the Adventurer Guild Entrance."
    )
    portal.db.short_desc = (
        "A round chamber of pale stone under a dome painted with the seven base guilds. "
        "Others exist. They are not taking walk-ins."
    )
    ge = PG.guild_entrance()
    if ge:
        _ensure_exit(ge, "southwest", portal, aliases=("sw",))
        _ensure_exit(portal, "northeast", ge, aliases=("ne",))

    catalog = PG._guild_catalog()
    halls = 0
    moved = 0
    for exit_key, guild in PORTAL_EXITS:
        hall = _find_hall(guild)
        if hall is None:
            hall = create_object("typeclasses.rooms.Room", key=_hall_key(guild))
        hall.key = _hall_key(guild)
        hall.tags.add(guild, category=HALL_TAG_CATEGORY)
        hall.db.guild_hall_for = guild
        hall.aliases.add(guild.lower() + " guild hall")
        if guild in ("Shapeshifter", "Grovekeeper"):
            hall.aliases.add(_hall_key(guild).lower())
        gdata = catalog.get(guild) or _G().GUILDS.get(guild) or {}
        shown_guild = {"Travelers' Guild": "Traveler Guild",
                       "Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}.get(guild, guild)
        hall.db.desc = (
            "The hall of %s (%s). %s Tall banners hang between carved pillars, and a "
            "stone plaque by the door lists the guild's lessons. The Guild Master waits "
            "here to teach. Speak with them (|wtalk <guildmaster>|n) to open the guild "
            "menu. The doorway marked portal leads back to the Portal Room."
            % (shown_guild,
               gdata.get("order", "HOLM"), gdata.get("desc", ""))
        )
        aliases = [guild.lower(), guild.lower().replace(" ", "_")]
        for al in gdata.get("aliases") or []:
            if al.lower() not in aliases:
                aliases.append(al.lower())
        if guild == "Travelers' Guild":
            # Rename the existing exit in place so its commands and destination survive.
            for old in portal.exits:
                if old.destination == hall and old.key.lower() in ("travelers", "travellers", "traveller"):
                    old.key = "traveler"
                    old.save()
            aliases += ["travelers", "travellers", "traveller", "traveler guild"]
            for ex in portal.exits:
                if ex.key.lower() == "traveler" and "traveler" in ex.aliases.all():
                    ex.aliases.remove("traveler")
        pex = _ensure_exit(portal, exit_key, hall, aliases=[a for a in aliases if a != exit_key])
        try:
            pex.db.guild_reveal_for = guild
            for acc in ("view", "traverse"):
                if not pex.locks.get(acc) or "guild_revealed" not in pex.locks.get(acc):
                    pex.locks.add("%s:guild_revealed()" % acc)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        _ensure_exit(hall, "portal", portal, aliases=("out", "leave"))
        halls += 1

        # Move this guild's master from the Portal Room into its hall.
        master = None
        for obj in list(hall.contents):
            if _G().guild_display_name(obj.db.guild_master_for) == guild:
                master = obj
                break
        if master is None:
            for obj in list(portal.contents):
                if obj.destination is None and _G().guild_display_name(obj.db.guild_master_for) == guild:
                    obj.location = hall
                    master = obj
                    moved += 1
                    break
        clean_key = PG.guild_master_title(guild)
        if master is None:
            master = create_object("typeclasses.cityfolk.CityNPC",
                                   key=clean_key, location=hall)
        elif "Guild Master of " in (master.key or "") or (master.key or "").startswith("Master of "):
            master.key = clean_key
        master.tags.add(PG.GUILD_MASTER_TAG, category="playground_npc")
        master.db.guild_master_for = guild
        # Delete any duplicate masters of this guild in the portal or hall.
        for obj in list(portal.contents) + list(hall.contents):
            if obj is not master and obj.destination is None and _G().guild_display_name(obj.db.guild_master_for) == guild:
                obj.delete()
    try:
        from world import subguilds
        subguilds.ensure_ether()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import plaques
        plaques.ensure_plaques()
        plaques.check_rank_changes(announce=False)
        plaques.ensure_plaque_script()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    return {"portal": portal.key, "halls": halls, "masters_moved": moved}
