"""
Login handler for HOLM.

  <name>          Log in directly to an existing account (no password needed).
  N               Create a fresh Level 1 ephemeral character with a temporary
                  name (e.g. Kaelen) and enter the Adventurers' Guild
                  Entrance immediately. Does NOT auto-save on disconnect; type
                  'save <name>' in-game to claim a permanent name and keep it.
  login builder   Log in as the builder test account.
"""

import random
import secrets
from twisted.internet import reactor

WIZARD_ACCOUNT = "sebastian"
BUILDER_ACCOUNT = "builder"
AUTOLOGIN_DELAY = 3.0


def cancel_autologin(session):
    """Stop a pending auto login for this session."""
    call = getattr(session, "_reddragon_autologin_call", None)
    session._reddragon_autologin_call = None
    session._reddragon_autologin_pending = False
    if call is not None:
        try:
            if call.active():
                call.cancel()
        except Exception:
            pass


def schedule_autologin(session):
    """No silent auto-login (prevents test clients from bumping sebastian). Prompt for name."""
    if getattr(session, "logged_in", False):
        return
    session._reddragon_autologin_pending = False


def _session_alive(session):
    handler = getattr(session, "sessionhandler", None)
    if handler is None:
        return False
    return handler.get(session.sessid) is session


def login_named(session, account_name):
    """Log this session into the named account, if it still exists and is unlogged."""
    if getattr(session, "logged_in", False):
        return False
    if not _session_alive(session):
        return False
    from evennia.accounts.models import AccountDB

    account = AccountDB.objects.filter(username__iexact=account_name).first()
    if not account:
        session.msg("Login failed: account %s was not found." % account_name)
        return False
    session.sessionhandler.login(session, account)
    return True


NAMED_ADVENTURERS = (
    "Kaelen",
    "Bram",
    "Lyra",
    "Torin",
    "Vesper",
    "Doran",
    "Sera",
    "Mirek",
    "Orla",
    "Fenris",
)

FALLBACK_ADVENTURERS = (
    "Alden",
    "Corin",
    "Elowen",
    "Garrick",
    "Halvar",
    "Isolde",
    "Joren",
    "Kestrel",
    "Linden",
    "Nolan",
    "Oswin",
    "Perrin",
    "Rowan",
    "Soren",
    "Talia",
    "Ulric",
    "Varen",
    "Wren",
    "Yorick",
    "Zara",
)


def _name_is_free(cand):
    from evennia.accounts.models import AccountDB
    from evennia.objects.models import ObjectDB

    return (
        not AccountDB.objects.filter(username__iexact=cand).exists()
        and not ObjectDB.objects.filter(db_key__iexact=cand).exists()
    )


def _unique_temp_name():
    for cand in NAMED_ADVENTURERS:
        if _name_is_free(cand):
            return cand
    pool = list(FALLBACK_ADVENTURERS)
    random.shuffle(pool)
    for cand in pool:
        if _name_is_free(cand):
            return cand
    for suffix in range(2, 100):
        base = random.choice(NAMED_ADVENTURERS)
        cand = "%s%d" % (base, suffix)
        if _name_is_free(cand):
            return cand
    return "Adventurer%s" % secrets.token_hex(2)


def login_new_ephemeral(session):
    """Create a fresh Level 1 ephemeral character with a temporary name and log in."""
    if getattr(session, "logged_in", False):
        return False
    if not _session_alive(session):
        return False

    from evennia.utils import logger
    from typeclasses.accounts import Account
    from typeclasses.characters import adventurer_guild_start
    from world.combat import ensure_player_stats
    from world import prestige as P

    temp_name = _unique_temp_name()
    password = secrets.token_urlsafe(16)
    account, acc_errs = Account.create(username=temp_name, email="", password=password)
    if not account:
        logger.log_err("Ephemeral account creation failed: %s" % (acc_errs,))
        session.msg("Could not create a temporary character right now. Please try again.")
        return False

    account.db.ephemeral = True
    start_room = adventurer_guild_start()
    existing_chars = list(account.characters.all())
    char = existing_chars[0] if existing_chars else None
    char_errs = []
    if char is None:
        char, char_errs = account.create_character(
            key=temp_name,
            typeclass="typeclasses.characters.Character",
            location=start_room,
            home=start_room,
        )
    if not char:
        logger.log_err("Ephemeral character creation failed: %s" % (char_errs,))
        try:
            account.delete()
        except Exception:
            pass
        session.msg("Could not create a temporary character right now. Please try again.")
        return False

    if start_room:
        char.location = start_room
        char.home = start_room
    char.db.ephemeral = True
    char.db.level = 1
    char.db.xp = 0
    char.db.guild_level = 0
    from world import races as R
    ensure_player_stats(char)
    R.ensure_race(char)
    P.ensure(char)
    char.ndb._race_prompt_shown = True

    session.sessionhandler.login(session, account)
    session.msg(
        "Welcome, %s. You start at Level 1 with a temporary name.\n"
        "Take your time and look around. If you would like to keep this character, "
        "type |wsave <name>|n before you leave, replacing <name> with the name you want.\n\n%s"
        % (temp_name, R.format_race_creation_prompt())
    )
    return True


def _cleanup_ephemeral_account(account_id):
    """Delete an unsaved ephemeral account and its character after disconnect."""
    from evennia.accounts.models import AccountDB
    from evennia.utils import logger
    from typeclasses.characters import adventurer_guild_start

    try:
        account = AccountDB.objects.filter(id=account_id).first()
        if not account:
            return
        if not account.db.ephemeral:
            return
        if account.sessions.all():
            return
        start_room = adventurer_guild_start()
        chars = list(account.characters.all())
        for char in chars:
            try:
                from world.combat import stop_combat
                stop_combat(char)
            except Exception:
                pass
            # Return any playground floor weapons back to the guild entrance before deletion.
            for item in list(char.contents):
                if item.db.playground_weapon_id and start_room:
                    item.db.wielded = False
                    item.db.worn_slot = None
                    item.move_to(start_room, quiet=True)
            try:
                char.delete()
            except Exception:
                logger.log_trace()
        try:
            account.delete()
        except Exception:
            logger.log_trace()
    except Exception:
        logger.log_trace()


def schedule_ephemeral_cleanup(account):
    """Schedule deletion of an unsaved ephemeral account once disconnect finishes."""
    if not account or not getattr(account.db, "ephemeral", False):
        return
    reactor.callLater(0.5, _cleanup_ephemeral_account, account.id)


def autologin(session, account_name=WIZARD_ACCOUNT):
    session._reddragon_autologin_call = None
    session._reddragon_autologin_pending = False
    if getattr(session, "_reddragon_autologin_cancelled", False):
        return
    if getattr(session, "logged_in", False):
        return
    if not _session_alive(session):
        return
    login_named(session, account_name)


def _parse_login_request(text):
    """
    Return (account_name, password_or_none) for a recognized login line.
    Return ("", None) for an empty line (Enter).
    Return ("__NEW__", None) for N (new temporary Level 1 character).
    Return None if the line is not a login request.
    """
    stripped = (text or "").strip()
    if stripped == "":
        return "", None
    parts = stripped.split()
    verb = parts[0].lower()
    if len(parts) == 1 and verb == "n":
        return "__NEW__", None
    if verb in ("login", "connect", "conn", "con", "co") and len(parts) >= 2:
        name = parts[1].lower()
        password = parts[2] if len(parts) >= 3 else None
        if name in (BUILDER_ACCOUNT, WIZARD_ACCOUNT):
            return name, password
        from evennia.accounts.models import AccountDB
        if AccountDB.objects.filter(username__iexact=name).exists():
            return name, password
        return None
    if len(parts) == 1:
        if verb in (BUILDER_ACCOUNT, WIZARD_ACCOUNT):
            return verb, None
        from evennia.accounts.models import AccountDB
        if AccountDB.objects.filter(username__iexact=verb).exists():
            return verb, None
    return None


def handle_prelogin_text(session, text):
    """
    Handle one line typed before login.

    Returns True if the line was consumed and must not reach the command parser.
    """
    if getattr(session, "logged_in", False):
        return False
    session._reddragon_autologin_cancelled = True
    cancel_autologin(session)

    parsed = _parse_login_request(text)
    if parsed is None:
        return False
    name, password = parsed
    if name == "":
        session.msg("Welcome to HOLM. If you are new, type N to start. If you have played before, type your character name.")
        return True
    if name == "__NEW__":
        login_new_ephemeral(session)
        return True
    if name == BUILDER_ACCOUNT and password is not None:
        from evennia.accounts.models import AccountDB

        account = AccountDB.objects.filter(username__iexact=BUILDER_ACCOUNT).first()
        if not account or not account.check_password(password):
            session.msg("Login failed: wrong password for builder.")
            return True
    login_named(session, name)
    return True
