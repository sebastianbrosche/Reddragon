"""
Player-facing guild names (Sebastian, 31 Dec 2026, 12:14).

The nature base guild (stored as Shapeshifter) is shown as Druid.
The druid fighter branch (stored as Grovekeeper) is shown as Thornblade.
The Shapeshifter beast-forms branch keeps the name Shapeshifter.

Stored keys never change, so every saved character keeps its guild.
Character.msg runs outgoing text through rename_text, so every guild list,
race screen, help entry and message shows the new names.

The beast-forms branch is written with the marker BEAST_MARK before the
word Shapeshifter. The marker protects that word and is then removed.

No em dashes or en dashes.
"""

import re

BEAST_MARK = "\x1e"

_WORD = re.compile(r"\b(Shapeshifters?|Grovekeepers?|shapeshifters?|grovekeepers?|SHAPESHIFTERS?|GROVEKEEPERS?)\b")
_PROTECT = re.compile(
    r"(\x1e|beast[- ]forms?(?: branch)?[:,]?\s+(?:the\s+)?|beast\s+)"
    r"(Shapeshifters?|shapeshifters?|SHAPESHIFTERS?)"
)
_KEEP = "\x1f"


def _swap(word):
    low = word.lower()
    plural = low.endswith("s")
    if low.startswith("shapeshifter"):
        new = "Druids" if plural else "Druid"
    else:
        new = "Thornblades" if plural else "Thornblade"
    if word.isupper():
        return new.upper()
    if word[0].islower():
        return new.lower()
    return new


def rename_text(text):
    if not isinstance(text, str) or not text:
        return text
    if "hapeshifter" not in text and "rovekeeper" not in text and "HAPESHIFTER" not in text and "ROVEKEEPER" not in text:
        return text.replace(BEAST_MARK, "")
    text = _PROTECT.sub(lambda m: m.group(1).replace(BEAST_MARK, "") + _KEEP + m.group(2)[1:], text)
    text = text.replace(BEAST_MARK, "")
    text = _WORD.sub(lambda m: _swap(m.group(1)), text)
    # Restore protected beast-forms mentions.
    text = re.sub(_KEEP + r"(hapeshifters?|HAPESHIFTERS?)", lambda m: ("S" if m.group(1)[0] == "h" else "S") + m.group(1), text)
    return text


def rename_outgoing(text):
    try:
        if isinstance(text, str):
            return rename_text(text)
        if isinstance(text, tuple) and text and isinstance(text[0], str):
            return (rename_text(text[0]),) + tuple(text[1:])
        if isinstance(text, dict) and isinstance(text.get("text"), str):
            out = dict(text)
            out["text"] = rename_text(text["text"])
            return out
    except Exception:
        pass
    return text
