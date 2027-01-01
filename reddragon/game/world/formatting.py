"""
Mobile-first 38-column portrait layout helpers and plain default prose for HOLM.

Portrait mode on a Samsung Galaxy in Fado fits 36 to 38 characters per line.
Default screen_width is 38, configurable per character via 'width <N>' (32 to 120).
"""

import re
import textwrap

from evennia.utils import ansi

DEFAULT_WIDTH = 38
MIN_WIDTH = 32
MAX_WIDTH = 120

_ANSI_CODE_RE = re.compile(r"\|[A-Za-z0-9\[]")


def screen_width(char=None):
    """Return the character's configured screen width (default 38, clamped 32..120)."""
    if char is None:
        return DEFAULT_WIDTH
    try:
        raw = getattr(char.db, "screen_width", None)
        if raw is None:
            return DEFAULT_WIDTH
        val = int(raw)
        return max(MIN_WIDTH, min(MAX_WIDTH, val))
    except Exception:
        return DEFAULT_WIDTH


def divider(char=None, ch="-", width=None):
    """Return a clean divider line fitting the character's screen width (max 38 when compact)."""
    w = screen_width(char) if width is None else max(MIN_WIDTH, min(MAX_WIDTH, int(width)))
    return ch * min(w, 36)


def full_divider(char=None, ch="-", width=None):
    """Return a divider spanning the full configured screen width."""
    w = screen_width(char) if width is None else max(MIN_WIDTH, min(MAX_WIDTH, int(width)))
    return ch * w


def visible_len(text):
    """Return printable length of text after stripping Evennia |x and ANSI escape codes."""
    if not text:
        return 0
    cleaned = ansi.parse_ansi(str(text), strip_ansi=True)
    return len(ansi.strip_ansi(cleaned))


def wrap_plain(text, width=DEFAULT_WIDTH):
    """Wrap plain text into lines of at most width characters."""
    if not text:
        return []
    w = max(MIN_WIDTH, int(width or DEFAULT_WIDTH))
    out = []
    for para in str(text).splitlines():
        if not para.strip():
            out.append("")
            continue
        # Sebastian 29 Dec: never hard-wrap prose. The phone client wraps itself,
        # and our breaks landed mid-sentence on narrower screens.
        out.append(re.sub(r"\s+", " ", para).strip())
    return out


def _apply_mud_green(text):
    """
    Wrap default body prose in plain grey white (|w) without overriding explicit color codes.

    Every |n reset inside the text resumes |w for subsequent default prose, and the
    message closes cleanly with |n.
    """
    if not text or not isinstance(text, str):
        return text
    # Avoid double-wrapping if already wrapped cleanly at the exact outer boundary.
    inner = text.replace("|n", "|n|w")
    if inner.endswith("|n|w"):
        inner = inner[:-2]
    if not inner.startswith("|w"):
        inner = "|w" + inner
    if not inner.endswith("|n"):
        inner = inner + "|n"
    return inner


_REPORT_RESOURCE_RE = re.compile(r"^HP: \d+\|\|\d+ SP: \d+\|\|\d+ EP: \d+\|\|\d+$")
_REPORT_CONDITION_RE = re.compile(
    r"^\[[^\[\]\n]+\]: (?:\|[bgrym](?:is in |is somewhat hurt|is not in good shape|has some minor cuts(?: and bruises)?)[a-z ]*|is \|[bgrym][a-z ]+)\.\|n$"
)


def apply_mud_green(text):
    """Default prose is plain grey white; combat reporter names and resources stay plain."""
    result = _apply_mud_green(text)
    if not text or not isinstance(text, str):
        return result
    source = text.split("\n")
    marked = [
        bool(_REPORT_RESOURCE_RE.match(line) or _REPORT_CONDITION_RE.match(line))
        for line in source
    ]
    if not any(marked):
        return result
    rendered = result.split("\n")
    if len(rendered) != len(source):
        return result
    for i, yes in enumerate(marked):
        if yes:
            line = "\x1b[0m" + source[i].replace("|n", "\x1b[0m")
            if i + 1 < len(source) and not marked[i + 1]:
                line += "|w"
            rendered[i] = line
    return "\n".join(rendered)
