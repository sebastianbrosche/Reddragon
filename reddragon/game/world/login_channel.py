"""
Islands of Myth style {login} broadcasts for HOLM.

Every line starts with '{|glogin|n}:' (the word login in green):
  {|glogin|n}: Zlame has entered HOLM (Gnoll level 3).
  {|glogin|n}: Zlame has reconnected (Gnoll level 680).
  {|glogin|n}: Zlame has left HOLM.

Hooked from typeclasses/accounts.py (Account.at_post_login and
Account.at_disconnect) so typeclasses/characters.py stays untouched.
"""

LOGIN_TAG = "{|glogin|n}:"


def _race_name(char):
    try:
        from world import races as R

        name = str(R.current_race(char) or "").strip()
    except Exception:
        name = str(getattr(char.db, "race", "") or "").strip()
    if not name or name.lower() in ("unchosen", "none"):
        return "Adventurer"
    return name


def _level(char):
    try:
        return int(char.db.level or 1)
    except Exception:
        return 1


def entered_line(char):
    return "%s %s has entered HOLM (%s level %d)." % (
        LOGIN_TAG, char.key, _race_name(char), _level(char))


def reconnected_line(char):
    return "%s %s has reconnected (%s level %d)." % (
        LOGIN_TAG, char.key, _race_name(char), _level(char))


def left_line(char):
    return "%s %s has left HOLM." % (LOGIN_TAG, char.key)


def character_for_account(account, session=None):
    """Return the character this account plays, if any."""
    if account is None:
        return None
    char = None
    try:
        if session is not None:
            char = account.get_puppet(session)
    except Exception:
        char = None
    if char is None:
        try:
            puppets = [p for p in account.get_all_puppets() if p]
            char = puppets[0] if puppets else None
        except Exception:
            char = None
    if char is None:
        try:
            char = account.db._last_puppet
        except Exception:
            char = None
    return char


def broadcast(line, exclude=None):
    """Send a {login} line to every online player character."""
    from evennia.objects.models import ObjectDB

    sent = 0
    for obj in ObjectDB.objects.filter(db_account__isnull=False):
        try:
            if not obj.sessions.count():
                continue
            if exclude is not None and obj == exclude:
                continue
            obj.msg(line)
            sent += 1
        except Exception:
            continue
    return sent


def announce_login(account, session=None):
    """Broadcast entered (first time ever) or reconnected for this account."""
    char = character_for_account(account, session)
    if char is None:
        return None
    try:
        seen = bool(char.db.holm_login_seen)
    except Exception:
        seen = False
    line = reconnected_line(char) if seen else entered_line(char)
    try:
        char.db.holm_login_seen = True
    except Exception:
        pass
    broadcast(line)
    return line


def announce_logout(account, session=None):
    """Broadcast 'has left HOLM' unless another session of the account stays on."""
    char = character_for_account(account, session)
    if char is None:
        return None
    try:
        others = [s for s in account.sessions.all() if session is None or s is not session]
        if session is not None and others:
            return None
    except Exception:
        pass
    line = left_line(char)
    broadcast(line, exclude=char)
    return line
