r"""
Evennia settings file for Reddragon.
"""

from evennia.settings_default import *

SERVERNAME = "Reddragon"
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

# Reddragon crafting recipes (Evennia crafting contrib).
CRAFT_RECIPE_MODULES = ["world.crafting_recipes"]
