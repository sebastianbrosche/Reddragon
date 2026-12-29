"""
Regression tests for live phone playtest fixes, batch BBSB-146 (28 Dec 2026):
  - plain targets pick the first match; ordinals still pick a specific one
  - give / feed auto-pick the first item and the first target
  - get all sums coin piles into one line
  - combat verbs never name a body part and never double a preposition
  - bloodburn needs a full 100% Blood Bar, no Astronomer comment, ruler titles
  - autoloot / autodig toggles
  - unattended corpses rise as small aggro undead that leave no corpse
  - reload freeze / resume system messages
"""

import time
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest, EvenniaTest

from commands import corpse as corpse_cmds
from commands import equipment
from commands.look import find_target
from commands.targeting import match_candidates, parse_query, resolve
from world import blood_bar, combat, combat_prose, corpse_ecosystem, dm_persona, monsters


def _item(key, location, **attrs):
    obj = create_object("typeclasses.items.GameItem", key=key, location=location)
    for k, v in attrs.items():
        setattr(obj.db, k, v)
    return obj


def _dog(key, room):
    dog = create_object("typeclasses.monsters.Monster", key=key, location=room)
    dog.db.eco_species = "dog"
    dog.db.hp = 20
    dog.db.max_hp = 20
    dog.aliases.add("dog")
    return dog


def _pile(room, bronze=0, silver=0, gold=0):
    pile = create_object("typeclasses.objects.Object", key="pile of coins (%d bronze)" % bronze, location=room)
    pile.aliases.add("coins")
    pile.db.is_coin_pile = True
    pile.db.bronze = bronze
    pile.db.silver = silver
    pile.db.gold = gold
    return pile


def _run(caller, cmdcls, args, cmdstring=None):
    cmd = cmdcls()
    cmd.caller = caller
    cmd.args = " " + args if args else ""
    cmd.cmdstring = cmdstring or cmdcls.key
    cmd.session = None
    cmd.account = None
    out = []
    old = caller.msg

    def fake(text=None, **kwargs):
        if isinstance(text, tuple):
            text = text[0]
        out.append(str(text))

    caller.msg = fake
    try:
        cmd.func()
    finally:
        caller.msg = old
    return "\n".join(out)


class TestFirstMatchTargeting(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        self.dog1 = _dog("scruffy street dog", self.room1)
        self.dog2 = _dog("stray mongrel", self.room1)

    def test_plain_dog_picks_first(self):
        obj, err, q = resolve(self.char1, "dog", [self.dog1, self.dog2])
        self.assertEqual(obj, self.dog1)
        self.assertIsNone(err)

    def test_ordinals_pick_specific(self):
        pool = [self.dog1, self.dog2]
        for text in ("dog 2", "2.dog", "dog-2", "second dog"):
            obj, err, q = resolve(self.char1, text, pool)
            self.assertEqual(obj, self.dog2, text)
        obj, _, _ = resolve(self.char1, "stray mongrel", pool)
        self.assertEqual(obj, self.dog2)
        self.assertEqual(parse_query("2.dog").ordinal, 2)

    def test_look_does_not_show_disambiguation(self):
        target, error = find_target(self.char1, "dog")
        self.assertIsNone(error)
        self.assertIn(target, (self.dog1, self.dog2))
        out = _run(self.char1, equipment.CmdGet, "nothing")
        self.assertNotIn("narrow target", out)

    def test_category_words(self):
        scraps = _item("butcher scraps", self.char1, is_food_scrap=True)
        sword = _item("rusty sword", self.char1, category="weapon")
        axe = _item("hand axe", self.room1, category="weapon")
        pool = [scraps, sword, axe]
        self.assertEqual(match_candidates(pool, "food"), [scraps])
        self.assertEqual(match_candidates(pool, "weapon"), [sword, axe])
        self.assertEqual(match_candidates(pool, "axe"), [axe])

    def test_give_scrap_to_dog_feeds_first_dog(self):
        _item("butcher scraps", self.char1, is_food_scrap=True)
        out = _run(self.char1, equipment.CmdGive, "scrap to dog")
        self.assertNotIn("narrow target", out)
        self.assertNotIn("More than one", out)
        self.assertFalse(any(getattr(o.db, "is_food_scrap", False) for o in self.char1.contents))

    def test_give_item_to_first_dog(self):
        gem = _item("blue gem", self.char1)
        out = _run(self.char1, equipment.CmdGive, "gem to dog")
        self.assertNotIn("narrow target", out)
        self.assertEqual(gem.location, self.dog1)

    def test_feed_dog_uses_first_food(self):
        _item("butcher scraps", self.char1, is_food_scrap=True)
        out = _run(self.char1, equipment.CmdFeed, "dog")
        self.assertIn("scraps", out.lower())
        self.assertFalse(any(getattr(o.db, "is_food_scrap", False) for o in self.char1.contents))

    def test_feed_without_food(self):
        out = _run(self.char1, equipment.CmdFeed, "dog")
        self.assertIn("no food", out)

    def test_get_all_coin_summary(self):
        combat.ensure_player_stats(self.char1)
        self.char1.db.bronze = 0
        from world import shop_economy
        self._purse_before = shop_economy.purse(self.char1)
        for n in (10, 20, 61):
            _pile(self.room1, bronze=n)
        _item("rusty sword", self.room1, category="weapon")
        out = _run(self.char1, equipment.CmdGet, "all")
        self.assertIn("You pick up 91 gold.", out)
        self.assertNotIn("pile of coins", out)
        self.assertIn("You pick up rusty sword.", out)
        from world import shop_economy
        self.assertEqual(shop_economy.purse(self.char1) - self._purse_before, 91)


class TestCombatVerbAudit(EvenniaTest):
    def _all_verbs(self):
        for cat, tiers in combat_prose.PLAYER_VERBS.items():
            for tier, verbs in tiers.items():
                for v in verbs:
                    yield cat, tier, v

    def test_no_body_part_locked_verbs(self):
        locked = set(combat_prose.BODY_PART_LOCKED_VERBS)
        for cat, tier, v in self._all_verbs():
            words = set(v.lower().replace("-", " ").split())
            self.assertFalse(words & locked, "%s tier %s verb %r" % (cat, tier, v))
            self.assertNotIn("hamstring", v)

    def test_no_double_preposition(self):
        for cat, tier, v in self._all_verbs():
            for part in combat.BODY_PARTS:
                line = combat_prose.format_hit_phrase("You", v, "goblin", part)
                self.assertNotRegex(line, r"\b(into|through|at|onto) \w+ in the\b", line)
                self.assertNotIn(" in goblin in ", line)
        line = combat_prose.format_hit_phrase("You", "carve a deep cut into", "goblin", "head")
        self.assertEqual(line, "You carve a deep cut into goblin's head.")
        self.assertEqual(combat_prose.format_hit_phrase("You", "stab", "goblin", "head"),
                         "You stab goblin in the head.")
        self.assertEqual(combat_prose.format_hit_phrase("You", "slash", "goblin", "head"),
                         "You slash goblin's head.")

    def test_hit_line_uses_formatter(self):
        s = {"points": True, "percent": True}
        line = combat._hit_line("You", "goblin", "thrust into", "head", 8, 20, s, False)
        self.assertIn("thrust into goblin's head.", line)
        self.assertNotIn("goblin in the", line)


class TestBloodburnAndRulers(EvenniaTest):
    def test_bloodburn_requires_full_bar(self):
        self.assertEqual(blood_bar.MIN_BURN_PCT, 100)
        rat = create_object("typeclasses.monsters.Monster", key="rat", location=self.room1)
        rat.db.is_monster = True
        rat.db.hp = 50
        rat.db.max_hp = 50
        self.char1.ndb.combat_target = rat
        self.char1.db.blood_bar = 60
        ok, msg = blood_bar.execute_bloodburn(self.char1)
        self.assertFalse(ok)
        self.assertIn("100%", msg)
        self.assertEqual(int(rat.db.hp), 50)

    def test_ready_prompt_only_at_100(self):
        self.char1.db.blood_bar = 40
        with mock.patch.object(self.char1, "msg") as m:
            blood_bar.add_blood_on_kill(self.char1)
            text = " ".join(str(c) for c in m.call_args_list)
        self.assertNotIn("BLOOD BAR", text)
        self.assertNotIn("BURNABLE", blood_bar.blood_label(self.char1))
        self.char1.db.blood_bar = 80
        with mock.patch.object(self.char1, "msg") as m:
            blood_bar.add_blood_on_kill(self.char1)
            text = " ".join(str(c) for c in m.call_args_list)
        self.assertIn("BLOOD BAR 100%", text)

    def test_no_astronomer_comment(self):
        import inspect
        src = inspect.getsource(blood_bar)
        self.assertNotIn("Astronomer", src)
        self.assertNotIn("crimson flare", src)

    def test_ruler_titles(self):
        titles = ("King", "Queen", "Count", "Countess", "Lord", "Emperor", "Dictator", "President")
        for slug in dm_persona.PERSONA_ORDER:
            name = dm_persona.PERSONAS[slug]["name"]
            self.assertTrue(name.split()[0] in titles, name)
            self.assertEqual(len(name.split()), 2, name)
        names = " ".join(p["name"] for p in dm_persona.PERSONAS.values())
        self.assertNotIn("Astronomer", names)


def _corpse(room, short="rat", bronze=7):
    c = create_object("typeclasses.monsters.Corpse", key="corpse of %s" % short, location=room)
    c.db.is_corpse = True
    c.db.short_name = short
    c.db.bronze = bronze
    c.db.silver = 0
    c.db.gold = 0
    c.db.looted = False
    c.db.mob_level = 1
    c.db.decay_at = time.time() + 240
    return c


class TestAutoLootDig(EvenniaCommandTest):
    def test_toggle_status(self):
        out = _run(self.char1, corpse_cmds.CmdAutoToggle, "")
        self.assertIn("Autoloot is off.", out)
        out = _run(self.char1, corpse_cmds.CmdAutoToggle, "on")
        self.assertIn("Autoloot is on.", out)
        self.assertTrue(self.char1.db.autoloot)
        out = _run(self.char1, corpse_cmds.CmdAutoToggle, "off", "autodig")
        self.assertIn("Autodig is off.", out)
        out = _run(self.char1, corpse_cmds.CmdAutoToggle, "on", "autobury")
        self.assertIn("Autodig is on.", out)
        self.assertTrue(self.char1.db.autodig)

    def test_autoloot_takes_coins(self):
        combat.ensure_player_stats(self.char1)
        self.char1.db.bronze = 0
        c = _corpse(self.room1, bronze=7)
        self.char1.db.autoloot = True
        with mock.patch.object(self.char1, "msg") as m:
            corpse_ecosystem.after_kill(self.char1, c)
            text = " ".join(str(x) for x in m.call_args_list)
        self.assertIn("You loot 7 gold.", text)
        from world import shop_economy
        self.assertGreaterEqual(shop_economy.purse(self.char1), 7)
        self.assertTrue(c.db.looted)

    def test_autodig_buries(self):
        c = _corpse(self.room1)
        self.char1.db.autodig = True
        corpse_ecosystem.after_kill(self.char1, c)
        self.assertIsNone(c.pk)
        self.assertTrue(any(getattr(o.db, "is_grave_mound", False) for o in self.room1.contents))

    def test_default_off(self):
        c = _corpse(self.room1)
        corpse_ecosystem.after_kill(self.char1, c)
        self.assertIsNotNone(c.pk)
        self.assertFalse(c.db.looted)


class TestCorpseReanimation(EvenniaTest):
    def test_unattended_corpse_rises(self):
        c = _corpse(self.room1)
        corpse_ecosystem.schedule_rise(c)
        self.assertTrue(90 <= c.db.rise_at - time.time() <= 151)
        self.assertEqual(corpse_ecosystem.reanimation_tick(now=time.time()), 0)
        risen = corpse_ecosystem.reanimation_tick(now=c.db.rise_at + 1)
        self.assertEqual(risen, 1)
        self.assertIsNone(c.pk)
        mobs = [o for o in self.room1.contents if getattr(o.db, "is_reanimated", False)]
        self.assertEqual(len(mobs), 1)
        mob = mobs[0]
        self.assertTrue(mob.key.endswith(" rat"))
        self.assertIn(mob.key.split()[0], corpse_ecosystem.UNDEAD_REANIMATE_PREFIXES)
        self.assertTrue(mob.db.aggro)
        self.assertLess(int(mob.db.xp_reward), 100)
        self.assertTrue(mob.db.no_corpse)

    def test_buried_corpse_does_not_rise(self):
        c = _corpse(self.room1)
        corpse_ecosystem.schedule_rise(c)
        corpse_ecosystem.bury_corpse(self.char1, c)
        self.assertEqual(corpse_ecosystem.reanimation_tick(now=time.time() + 1000), 0)

    def test_risen_undead_leaves_no_corpse(self):
        c = _corpse(self.room1)
        mob = corpse_ecosystem.reanimate_corpse(c)
        mob.db.hp = 0
        before = len([o for o in self.room1.contents if getattr(o.db, "is_corpse", False)])
        combat.monster_died(self.char1, mob)
        after = [o for o in self.room1.contents if getattr(o.db, "is_corpse", False)]
        self.assertEqual(len(after), before)

    def test_xp_cap(self):
        c = _corpse(self.room1, short="goblin")
        c.db.mob_level = 80
        mob = corpse_ecosystem.reanimate_corpse(c)
        self.assertLess(int(mob.db.xp_reward), 100)
        self.assertTrue(mob.key.endswith(" goblin"))
        self.assertIn(mob.key.split()[0], corpse_ecosystem.UNDEAD_REANIMATE_PREFIXES)


class TestReloadMessages(EvenniaTest):
    def test_hooks_broadcast(self):
        from server.conf import at_server_startstop as hooks

        session = mock.Mock()
        handler = mock.Mock()
        handler.get_sessions.return_value = [session]
        with mock.patch("evennia.server.sessionhandler.SESSION_HANDLER", handler):
            hooks.at_server_reload_stop()
            hooks.at_server_reload_start()
        sent = [c.kwargs.get("text") for c in session.msg.call_args_list]
        self.assertTrue(sent[0].startswith("|Y[Realm]|n "))
        self.assertIn(sent[0][len("|Y[Realm]|n "):], hooks.REALM_FREEZE_LINES)
        self.assertTrue(sent[1].startswith("|G[Realm]|n "))
        self.assertIn(sent[1][len("|G[Realm]|n "):], hooks.REALM_BACK_LINES)
        self.assertGreaterEqual(len(hooks.REALM_BACK_LINES), 20)
