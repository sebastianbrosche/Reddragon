"""
Regression test for slow account creation (31 Dec 2026).

Character.at_object_creation used to move every new character to the
Adventurers' Guild. When the account auto-created its character at
START_LOCATION, Evennia then re-applied START_LOCATION by saving
db_location directly, which logs "db_location direct save triggered
contents_cache.init() for all objects!" and rebuilds the contents cache
of every object in the world. On the live world that blocked the reactor
for about 5 to 8 seconds per new account.
"""

from unittest import mock

from evennia.objects.objects import DefaultRoom
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from typeclasses.accounts import Account
from typeclasses.characters import adventurer_guild_start

WARN = "db_location direct save triggered contents_cache.init()"


class CharacterCreationPerfTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.guild = create_object(DefaultRoom, key="Adventurer Guild Entrance")
        self.guild.tags.add("adv_guild_entrance", category="iom_id")
        self.assertEqual(adventurer_guild_start(), self.guild)

    def _warnings(self, fn):
        with mock.patch("evennia.objects.models.logger.log_warn") as warn:
            result = fn()
        hits = [c for c in warn.call_args_list if c.args and WARN in str(c.args[0])]
        return result, hits

    def test_account_creation_does_not_rebuild_contents_cache(self):
        (acc, errs), hits = self._warnings(
            lambda: Account.create(
                username="playbot_b275_reg", email="", password="playbot-b275-pass"
            )
        )
        self.assertTrue(acc, errs)
        self.assertEqual(hits, [], "account creation saved db_location directly")

    def test_character_created_without_location_still_starts_in_guild(self):
        char = create_object(
            "typeclasses.characters.Character", key="playbot_b275_noloc", location=None
        )
        self.assertEqual(char.location, self.guild)

    def test_npc_created_without_location_still_starts_in_guild(self):
        npc = create_object("typeclasses.cityfolk.CityNPC", key="b275 npc", location=None)
        self.assertEqual(npc.location, self.guild)
