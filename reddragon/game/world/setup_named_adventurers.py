"""
Create/verify the 10 canonical persistent named adventurers and remove stale
Wanderer-* / playbot_* / mapbot_* test accounts from the live database.
Never touches sebastian, builder, or NPCs.
"""

import os
import secrets
import sys
import django
import evennia

if os.getcwd() not in sys.path:
    sys.path.insert(0, os.getcwd())

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.conf.settings")
django.setup()
evennia._init()

from evennia.accounts.models import AccountDB
from typeclasses.accounts import Account
from evennia.objects.models import ObjectDB
from server.conf.autologin import NAMED_ADVENTURERS
from typeclasses.characters import adventurer_guild_start
from world.combat import ensure_player_stats
from world import races as R, prestige as P

STALE_PREFIXES = ("wanderer-", "playbot_", "mapbot_")


def run():
    start_room = adventurer_guild_start()
    print("Start room:", start_room, start_room.id if start_room else None)

    # 1. Remove stale accounts and their characters
    removed_accounts = []
    for acc in list(AccountDB.objects.all()):
        uname = (acc.username or "").lower()
        if uname in ("sebastian", "builder"):
            continue
        if uname.startswith(STALE_PREFIXES):
            for ch in list(acc.characters.all()):
                try:
                    ch.delete()
                except Exception as exc:
                    print("Warn deleting char", ch, exc)
            AccountDB.objects.filter(id=acc.id).delete()
            removed_accounts.append(uname)

    # Also remove any orphaned stale Character objects
    removed_chars = []
    for ch in list(ObjectDB.objects.filter(db_typeclass_path__contains="Character")):
        key_l = (ch.key or "").lower()
        if key_l in ("sebastian", "builder", "achman the judge"):
            continue
        if key_l.startswith(STALE_PREFIXES):
            ch.delete()
            removed_chars.append(ch.key)

    print("Removed stale accounts:", len(removed_accounts), removed_accounts[:10])
    print("Removed orphan stale chars:", len(removed_chars), removed_chars[:10])

    # 2. Clean duplicate non-unique starter weapons cluttering Adventurer Guild Entrance
    if start_room:
        seen_keys = set()
        removed_items = 0
        for obj in list(start_room.contents):
            tc = obj.typeclass_path.rsplit(".", 1)[-1]
            if tc in ("GameItem", "Object"):
                k = obj.key.lower()
                if k in seen_keys:
                    obj.delete()
                    removed_items += 1
                else:
                    seen_keys.add(k)
        print("Deduplicated starter room floor items:", removed_items)

    # 3. Create or verify the 10 canonical persistent named adventurers
    created = []
    verified = []
    for name in NAMED_ADVENTURERS:
        acc = AccountDB.objects.filter(username__iexact=name).first()
        if not acc:
            acc, errs = Account.create(
                username=name,
                email="",
                password=secrets.token_urlsafe(16),
            )
            if not acc:
                raise RuntimeError("Failed to create account %s: %s" % (name, errs))
            created.append(name)
        else:
            verified.append(name)
        acc.db.ephemeral = False

        chars = list(acc.characters.all())
        char = chars[0] if chars else None
        if char is None:
            char, cerrs = acc.create_character(
                key=name,
                typeclass="typeclasses.characters.Character",
                location=None,
                home=start_room,
            )
            if not char:
                raise RuntimeError("Failed to create char %s: %s" % (name, cerrs))
        char.db.ephemeral = False
        char.home = start_room
        char.db.prelogout_location = start_room
        if char.location is not None and not char.sessions.all():
            char.location = None
        if char.db.level is None:
            char.db.level = 1
        if char.db.xp is None:
            char.db.xp = 0
        if char.db.guild_level is None:
            char.db.guild_level = 0
        ensure_player_stats(char)
        R.ensure_race(char)
        P.ensure(char)

    print("Created named adventurers:", created)
    print("Verified existing named adventurers:", verified)
    print("Current accounts:", [a.username for a in AccountDB.objects.all().order_by("id")])


if __name__ == "__main__":
    run()
