"""
Talk handlers for the Travelers' Guild master and the scar healer
in the Newbie Guild Entrance (29 Dec 2026).
"""


def is_travel_master(obj):
    if bool(getattr(obj.db, "travelers_master_newbie", False)):
        return True
    return getattr(obj.db, "guild_master_for", None) == "Travelers' Guild"


def is_healer(obj):
    return bool(getattr(obj.db, "scar_healer", False))


def travel_master_text(char):
    from world import traveler_guild

    return traveler_guild.master_text(char)


def healer_text(char):
    from world import onboarding

    n = onboarding.scar_count(char)
    lines = ['Sister Aldith says: "Every death leaves a scar.',
             'I can take one away, for a price."']
    if n:
        lines.append("You have %d scar%s." % (n, "" if n == 1 else "s"))
        lines.append("Remove one (%d gold): heal scar" % onboarding.scar_price(char))
    else:
        lines.append("You have no scars. Good.")
    lines.append("List them with: scars")
    return "\n".join(lines)


def try_talk(char, target, topic=""):
    if is_travel_master(target):
        char.msg(travel_master_text(char))
        return True
    if is_healer(target):
        low = (topic or "").lower()
        if "scar" in low and any(w in low for w in ("heal", "remove", "mend")):
            from world import onboarding

            onboarding.heal_scar(char)
            return True
        char.msg(healer_text(char))
        return True
    return False
