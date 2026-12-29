"""
City folk for HOLM: Watchmen of Valenholm and Valenholm City Guards.

They are characters that cannot be puppeted. Looking at one shows its
description, a framed equipment box of its guard gear, and its condition.
"""

from typeclasses.characters import Character


def gear_box(rows):
    inner = 70
    border = "   " + "o" * inner
    lines = [border]
    for row in rows:
        lines.append("   o" + row.center(inner - 2) + "o")
    lines.append(border)
    return "\n".join(lines)


class CityNPC(Character):
    """A stationary city NPC with a fixed equipment display."""

    def tier_name(self):
        return self.db.short_name or self.key

    def return_appearance(self, looker, **kwargs):
        lines = [self.db.desc or "You see nothing special."]
        if self.db.is_sisong:
            from world.sisong import SISONG_DESC
            lines = [SISONG_DESC]
        gear = self.db.gear or []
        if gear:
            lines.append("")
            lines.append(gear_box(list(gear)))
        lines.append(self.db.condition or "He is in excellent shape.")
        return "\n".join(lines)

