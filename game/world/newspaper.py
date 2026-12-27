"""
The Valenholm Chronicle: the in-world city newspaper and Rumour Engine.

Player commands (helpers for the later integration step):
    paper            show the latest issue
    news             same as paper
    read paper       same as paper
    paper submit <category> <text>    offer a rumour or tip to the editors

Each issue is a crisp broadsheet, 78 characters wide for telnet and phone:
    Front Page
    Wilderness and Pack Watch     (pulled from world_memory succession)
    Market and Moon-Silt Wire
    Lunar and Tide Forecast
    Tavern Rumours and Player Tips

Pure Python. Imports only world.world_memory. Does not import Evennia and
does not touch any existing shared file.
"""

import textwrap

try:
    from world import world_memory as wm
except ImportError:  # pragma: no cover
    import world_memory as wm

PAPER_NAME = "The Valenholm Chronicle"
PAGE_WIDTH = 78
CYCLE_DAYS = 7
LOWEST_TIDE_DAY = 4          # day of the cycle when the seabed lies bare
RUMOUR_REWARD_COPPER = 5
MAX_RUMOUR_CHARS = 220
MIN_RUMOUR_CHARS = 12

CATEGORIES = {
    "rumour": "Tavern Rumour",
    "tip": "Player Tip",
    "sighting": "Sighting",
    "trade": "Trade Notice",
}

COMMAND_ALIASES = ("paper", "news", "read paper")

# Words that mark machine-written filler. Submissions containing them are refused.
SLOP_MARKERS = (
    "delve", "tapestry", "testament to", "nestled", "in conclusion",
    "it's worth noting", "as an ai", "lorem ipsum",
)


# ---------------------------------------------------------------- text tools

def clean_text(text):
    """Normalise whitespace and replace long dashes with commas."""
    text = str(text or "")
    text = text.replace("\u2014", ", ").replace("\u2013", ", ")
    return " ".join(text.split())


def _wrap(text, indent="", subsequent=None):
    return textwrap.fill(
        clean_text(text),
        width=PAGE_WIDTH,
        initial_indent=indent,
        subsequent_indent=indent if subsequent is None else subsequent,
        break_long_words=True,
        break_on_hyphens=False,
    )


def _rule(char="-"):
    return char * PAGE_WIDTH


def _center(text):
    return clean_text(text).center(PAGE_WIDTH).rstrip()


def _section(title):
    label = " " + title.upper() + " "
    side = PAGE_WIDTH - len(label)
    left = side // 2
    return "-" * left + label + "-" * (side - left)


# ---------------------------------------------------------------- rumours

def new_paper_state():
    """State held by the newspaper: submissions and published issues."""
    return {"rumours": [], "issues": [], "next_rumour_id": 1}


def submit_rumour(paper_state, author, text, category="rumour", verified=False):
    """A player offers a rumour or tip to the editors.

    Returns a result dict. Accepted submissions wait for verification.
    Verified submissions earn a small reward in copper.
    """
    author = clean_text(author) or "Anonymous"
    body = clean_text(text)
    category = str(category or "rumour").strip().lower()
    if category not in CATEGORIES:
        return {"accepted": False, "reason": "Unknown category. Use: %s." % ", ".join(sorted(CATEGORIES))}
    if len(body) < MIN_RUMOUR_CHARS:
        return {"accepted": False, "reason": "That is too short for the Chronicle. Say a little more."}
    if len(body) > MAX_RUMOUR_CHARS:
        return {"accepted": False, "reason": "That is too long for the Chronicle. Keep it under %d characters." % MAX_RUMOUR_CHARS}
    lowered = body.lower()
    for marker in SLOP_MARKERS:
        if marker in lowered:
            return {"accepted": False, "reason": "The editors want plain, honest words. Rewrite it and try again."}
    rumours = paper_state.setdefault("rumours", [])
    for r in rumours:
        if r["text"].lower() == lowered:
            return {"accepted": False, "reason": "The Chronicle already has that one."}
    rid = paper_state.get("next_rumour_id", 1)
    paper_state["next_rumour_id"] = rid + 1
    entry = {
        "id": rid,
        "author": author,
        "text": body,
        "category": category,
        "verified": bool(verified),
        "reward_copper": RUMOUR_REWARD_COPPER if verified else 0,
        "printed_in": None,
    }
    rumours.append(entry)
    if verified:
        msg = "The editors verify your %s and pay you %d copper." % (CATEGORIES[category].lower(), RUMOUR_REWARD_COPPER)
    else:
        msg = "The editors take your %s. It will be printed once it is verified." % CATEGORIES[category].lower()
    return {"accepted": True, "rumour": dict(entry), "message": msg}


def verify_rumour(paper_state, rumour_id):
    """Editors verify a submission. Pays the small reward once."""
    for r in paper_state.get("rumours", []):
        if r["id"] == rumour_id:
            if r["verified"]:
                return {"verified": True, "reward_copper": 0, "already": True}
            r["verified"] = True
            r["reward_copper"] = RUMOUR_REWARD_COPPER
            return {"verified": True, "reward_copper": RUMOUR_REWARD_COPPER, "already": False}
    return {"verified": False, "reason": "No such submission."}


# ---------------------------------------------------------------- sections

def _short(full_name):
    return str(full_name).split(",")[0].strip()


def _title_case(name):
    return " ".join(w if w in ("of", "the") and i else w[:1].upper() + w[1:]
                    for i, w in enumerate(str(name).split()))


def _front_page(state, memory):
    if state.get("headline"):
        headline = clean_text(state["headline"])
        body = clean_text(state.get("headline_body", ""))
        return headline, body
    boss = state.get("anchor_boss_fallen")
    if boss:
        boss_name = clean_text(boss.get("name") if isinstance(boss, dict) else boss)
        if boss_name[:4].lower() == "the ":
            boss_name = boss_name[4:]
        slayer = clean_text(boss.get("slayer", "")) if isinstance(boss, dict) else ""
        headline = "%s Falls" % boss_name
        body = "The Anchor Boss %s is dead." % boss_name
        if slayer:
            body += " Witnesses name %s among those who brought it down." % slayer
        body += " The realm will feel the change before the waters rise again."
        return headline, body
    if memory:
        heads = wm.politics_headlines(memory)
        if heads:
            carried = wm.carry_over_politics(memory)
            top = sorted(carried.values(), key=lambda r: (-abs(r["reputation"]), r["actor"]))[0]
            return heads[0], top.get("memory", "")
    decree = state.get("monarch_decree")
    if decree:
        return "Crown Decree Read in the Square", clean_text(decree)
    if memory:
        fallen = [wm.resolve_next_reboot_leader(memory, pid)
                  for pid in sorted(memory.get(wm.LAYER_WEEKLY, {}).get("leader_kills", {}))
                  if pid in wm.PACKS]
        if fallen:
            first = fallen[0]
            pack = first["pack_name"]
            headline = "%s Falls in %s" % (_short(first["predecessor"]), first["territory"])
            body = "%s is dead. When the waters fall, %s will lead %s." % (
                (first["predecessor"] + "," if "," in first["predecessor"] else first["predecessor"]), (first["leader"] + "," if "," in first["leader"] else first["leader"]), pack)
            if len(fallen) > 1:
                body += " Other packs mourn their leaders too. See the Pack Watch."
            return headline, body
    return ("Quiet Week in Valenholm",
            "No crown has fallen and no throne has changed hands. "
            "The harbour bells keep their old hours, and the gulls keep the rest.")


def _pack_watch(memory):
    if not memory:
        return ["The woods are quiet, and no pack has changed its leader."]
    return wm.pack_watch_lines(memory, upcoming=True)


def _market(state):
    market = state.get("moon_silt", {}) or {}
    supply = str(market.get("supply", "steady")).lower()
    price = market.get("price_copper")
    trend = str(market.get("trend", "steady")).lower()
    lines = []
    supply_text = {
        "scarce": "Moon-Silt is scarce. Tide-pool gatherers came home with light baskets.",
        "steady": "Moon-Silt supply holds steady along the shallows.",
        "plentiful": "Moon-Silt is plentiful. The tide-pools glittered after the last ebb.",
    }.get(supply, "Moon-Silt supply is %s." % supply)
    lines.append(supply_text)
    trend_text = {
        "rising": "Prices are rising. Veterans are paying well for fresh silt.",
        "falling": "Prices are easing as more baskets reach the market.",
        "steady": "Prices hold steady at the silt stalls.",
    }.get(trend, "Prices are %s." % trend)
    if price is not None:
        lines.append("A measure of Moon-Silt trades at %d copper. %s" % (int(price), trend_text))
    else:
        lines.append(trend_text)
    lines.append("Only young adventurers can gather Moon Crystals, which they find in the newbie areas that close to veterans. "
                 "Veterans who need it for gear repair and moon rites should trade fairly with them.")
    for alert in market.get("alerts", []) or []:
        lines.append(clean_text(alert))
    return lines


def _tide(state):
    day = int(state.get("day_in_cycle", 1))
    day = max(1, min(CYCLE_DAYS, day))
    until_submersion = CYCLE_DAYS - day
    if day < LOWEST_TIDE_DAY:
        until_low = LOWEST_TIDE_DAY - day
    elif day == LOWEST_TIDE_DAY:
        until_low = 0
    else:
        until_low = CYCLE_DAYS - day + LOWEST_TIDE_DAY
    lines = []
    if until_low == 0:
        lines.append("Lowest tide is today. The seabed between the islands lies bare for walkers.")
    elif until_low == 1:
        lines.append("Lowest tide comes tomorrow. The seabed crossing will open between the islands.")
    else:
        lines.append("Lowest tide comes in %d days. Watch for the seabed crossing between the islands." % until_low)
    if until_submersion == 0:
        lines.append("The Three Moons align tonight. The Great Submersion ends this cycle.")
    elif until_submersion == 1:
        lines.append("1 day remains until the Great Submersion.")
    else:
        lines.append("%d days remain until the Great Submersion." % until_submersion)
    lines.append("Today is day %d of %d in the lunar cycle." % (day, CYCLE_DAYS))
    return lines


def _rumours(paper_state, issue_number):
    lines = []
    for r in paper_state.get("rumours", []):
        if not r.get("verified"):
            continue
        if r.get("printed_in") not in (None, issue_number):
            continue
        r["printed_in"] = issue_number
        lines.append("%s (%s, sent by %s)" % (r["text"], CATEGORIES[r["category"]], r["author"]))
    if not lines:
        lines.append("The taverns are quiet tonight, and no verified word has reached the editors.")
    return lines


# ---------------------------------------------------------------- publishing

def publish_issue(state):
    """Publish the next issue.

    state may hold:
        memory          world memory state (from world_memory.new_state)
        paper           newspaper state (from new_paper_state)
        day_in_cycle    1 to 7
        moon_silt       dict with supply, price_copper, trend, alerts
        headline        optional front-page override
        anchor_boss_fallen  optional boss name or dict with name and slayer
        monarch_decree  optional decree text
    The paper state is created inside state if missing.
    """
    paper_state = state.setdefault("paper", new_paper_state())
    memory = state.get("memory")
    issues = paper_state.setdefault("issues", [])
    issue_number = len(issues) + 1
    reboot_number = int((memory or {}).get("reboot_number", state.get("reboot_number", 1)))
    headline, body = _front_page(state, memory)
    issue = {
        "issue_number": issue_number,
        "reboot_number": reboot_number,
        "day_in_cycle": int(state.get("day_in_cycle", 1)),
        "paper_name": PAPER_NAME,
        "front_page": {"headline": headline, "body": body},
        "pack_watch": _pack_watch(memory),
        "market": _market(state),
        "tide": _tide(state),
        "rumours": _rumours(paper_state, issue_number),
    }
    issues.append(issue)
    return issue


def latest_issue(state):
    paper_state = state.get("paper") or {}
    issues = paper_state.get("issues") or []
    return issues[-1] if issues else None


def format_newspaper_issue(issue):
    """Render an issue as a broadsheet no wider than 78 characters."""
    out = []
    out.append(_rule("="))
    out.append(_center(issue.get("paper_name", PAPER_NAME)))
    out.append(_center("Issue %d, Reboot %d, Day %d of the Lunar Cycle" % (
        issue["issue_number"], issue["reboot_number"], issue["day_in_cycle"])))
    out.append(_rule("="))
    out.append("")
    out.append(_section("Front Page"))
    out.append(_wrap(issue["front_page"]["headline"].upper()))
    if issue["front_page"].get("body"):
        out.append(_wrap(issue["front_page"]["body"]))
    sections = [
        ("Wilderness and Pack Watch", issue["pack_watch"]),
        ("Market and Moon-Silt Wire", issue["market"]),
        ("Lunar and Tide Forecast", issue["tide"]),
        ("Tavern Rumours and Player Tips", issue["rumours"]),
    ]
    for title, lines in sections:
        out.append("")
        out.append(_section(title))
        for line in lines:
            out.append(_wrap(line, indent="* ", subsequent="  "))
    out.append("")
    out.append(_rule("="))
    out.append(_center("Printed in Valenholm. Tips earn %d copper once verified." % RUMOUR_REWARD_COPPER))
    text = "\n".join(out)
    return text


# ---------------------------------------------------------------- commands

def handle_paper_command(state, caller_name, args=""):
    """Helper for the paper, news and read paper commands.

    args:
        ""                  show the latest issue (publishes one if none exists)
        "submit <cat> <text>" or "submit <text>"
    """
    args = clean_text(args)
    paper_state = state.setdefault("paper", new_paper_state())
    if args.lower().startswith("submit"):
        rest = args[len("submit"):].strip()
        if not rest:
            return "Submit what? Use: paper submit <rumour or tip>."
        category = "rumour"
        first, _, tail = rest.partition(" ")
        if first.lower().rstrip(":") in CATEGORIES and tail:
            category = first.lower().rstrip(":")
            rest = tail
        result = submit_rumour(paper_state, caller_name, rest, category)
        return result.get("message") or result.get("reason")
    issue = latest_issue(state)
    if issue is None:
        issue = publish_issue(state)
    return format_newspaper_issue(issue)
