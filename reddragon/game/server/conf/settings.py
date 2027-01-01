r"""
Evennia settings file for HOLM.
"""

from evennia.settings_default import *

SERVERNAME = "HOLM"
COMMAND_PARSER = "server.conf.cmdparser.cmdparser"

TELNET_PORTS = [4000]
WEBSERVER_PORTS = [(4001, 4005)]
WEBSOCKET_CLIENT_PORT = 4002

# Let Sebastian hop in from an Android MUD client with no account setup.
GUEST_ENABLED = True

# Several connections (phone reconnect, second client) share the sebastian character
# instead of kicking the earlier session.
MULTISESSION_MODE = 1
AUTO_PUPPET_ON_LOGIN = True

SERVER_SESSION_CLASS = "server.conf.serversession.ServerSession"

# No password restrictions, so a short wizard password is allowed.
AUTH_PASSWORD_VALIDATORS = []

IDLE_TIMEOUT = 3600

# Start room is resolved at character creation from the iom_id tag, so the
# dbref does not need to be hard coded. See typeclasses/characters.py.
DEFAULT_HOME = "#2"
START_LOCATION = "#2"

try:
    from server.conf.secret_settings import *
except ImportError:
    print("secret_settings.py file not found or failed to import.")

# HOLM crafting recipes (Evennia crafting contrib).
CRAFT_RECIPE_MODULES = ["world.crafting_recipes", "world.jeweler_recipes", "world.druid_recipes"]

# Native Evennia DefaultChannel configuration for HOLM.
DEFAULT_CHANNELS = [
    {
        "key": "Public",
        "aliases": ("pub",),
        "desc": "Public realm discussion across Valenholm.",
        "locks": "control:perm(Admin);listen:all();send:all()",
    },
    {
        "key": "Newbie",
        "aliases": ("new", "newb"),
        "desc": "Newbie help, questions, and rotating tips from Gnosis.",
        "locks": "control:perm(Admin);listen:all();send:all()",
    },
    {
        "key": "Trade",
        "aliases": ("tr",),
        "desc": "Buying, selling, and bartering gear with other adventurers.",
        "locks": "control:perm(Admin);listen:all();send:all()",
    },
    {
        "key": "OOC",
        "aliases": ("chat", "gchat"),
        "desc": "Out-of-character global chat.",
        "locks": "control:perm(Admin);listen:all();send:all()",
    },
    {
        "key": "Plaque",
        "aliases": ("plq",),
        "desc": "Realm plaque milestones and top adventurer announcements.",
        "locks": "control:perm(Admin);listen:all();send:all()",
    },
]

# Sebastian 29 Dec 20:28: a snarky [Realm] comeback instead of 'Server restarted'.
# The server process re-imports settings on every reload, so each reload rolls a new line.
from server.conf.realm_back_lines import pick as _realm_back_pick
SERVER_RESTART_MSG = _realm_back_pick()

# Sebastian 29 Dec 2026: wait for the SQLite write lock instead of erroring
# mid-combat when a background world build writes at the same time.
DATABASES["default"].setdefault("OPTIONS", {})["timeout"] = 30

# Maximum number of Gnosis newbie areas open at the same time (1 to 8).
# Wizards can override this persistently with: newbierotate cap <number>
HOLM_NEWBIE_AREA_CAP = 8


# Annual gifts. Wizards can override these in game with giftadmin.
# Dates are inclusive month-day values in the server's local time.
HOLM_CHRISTMAS_WINDOW = ("12-25", "12-25")
HOLM_LIFE_TICKET_MINUTES = 10

# Short replies for missing or ambiguous targets.
SEARCH_AT_RESULT = "server.conf.at_search.at_search_result"
