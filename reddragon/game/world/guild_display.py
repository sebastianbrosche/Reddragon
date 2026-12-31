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

# Evennia colour codes like |C sit right before a word, so a plain word
# boundary misses them. Treat |X and || as boundaries too.
_B0 = r"(?:\b|(?<=\|[a-zA-Z]))"
_B1 = r"(?:\b|(?=\|))"
_WORD = re.compile(_B0 + r"(Shapeshifters?|Grovekeepers?|shapeshifters?|grovekeepers?|SHAPESHIFTERS?|GROVEKEEPERS?)" + _B1)
_PROTECT = re.compile(
    r"(\x1e|beast[- ]forms?(?: branch)?[:,]?\s+(?:the\s+)?|beast\s+)"
    r"((?:\|[a-zA-Z])?(?:Shapeshifters?|shapeshifters?|SHAPESHIFTERS?))"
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

    def protect(m):
        word = m.group(2)
        # Mark the first letter so the rename pass leaves this word alone.
        i = 2 if word.startswith("|") else 0
        return m.group(1).replace(BEAST_MARK, "") + word[:i + 1] + _KEEP + word[i + 1:]

    text = _PROTECT.sub(protect, text)
    text = text.replace(BEAST_MARK, "")
    text = _WORD.sub(lambda m: _swap(m.group(1)), text)
    # Restore protected beast-forms mentions.
    text = text.replace(_KEEP, "")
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
