#!/usr/bin/env python3
"""
Reddragon 6-Archetype Smart Python Playtester Bot Swarm (Zero-LLM-Cost).

Connects 6 autonomous telnet bots to localhost:4000 exercising real Evennia
game loops across six distinct MMO player archetypes:
  1. The Explorer      (mapping, descriptions, signs, sky, chronicle, lore)
  2. The Rule-Follower (onboarding hints, help, races, guilds, starter combat)
  3. The Grinder       (stat rolling, NPC loyalty discounts/secret menu, tithing)
  4. The Killer/Raider (Level 1,000 Paladin: secret multi-god worship, Blood Bar,
                        Sovereign Throne Room Regicide, Divine Descent God-Bane)
  5. The Chaos Gremlin (food chain, Small God worship, Apostasy Wrath, edge cases)
  6. The Socializer    (who, say greetings, tavern drinks, street dogs, social)

Never logs in as 'sebastian' and never leaves 'builder' dirty.
"""

import concurrent.futures
import os
import re
import socket
import sys
import time

HOST = "127.0.0.1"
PORT = 4000
BOT_PASS = "ReddragonBotTest2026!"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def strip_ansi(text):
    return ANSI_RE.sub("", text).replace("\r", "")


class TelnetBot:
    """Minimal raw-TCP telnet client for Evennia localhost playtesting."""

    def __init__(self, username, password=BOT_PASS, host=HOST, port=PORT):
        self.username = username
        self.password = password
        self.host = host
        self.port = port
        self.sock = None
        self.log = []

    def connect(self):
        self.sock = socket.create_connection((self.host, self.port), timeout=5.0)
        self.sock.settimeout(0.35)
        time.sleep(0.4)
        self._drain(0.6)
        out = self.cmd(self.username, wait=1.2)
        if "You become" not in out and "exits:" not in out:
            out += self.cmd("ic %s" % self.username, wait=0.8)
        self._drain(0.3, idle=0.18)
        return out

    def _drain(self, duration=0.75, idle=0.25):
        end = time.time() + duration
        last_rx = None
        chunks = []
        self.sock.settimeout(0.15)
        while time.time() < end:
            try:
                data = self.sock.recv(8192)
                if not data:
                    break
                cleaned = bytearray()
                i = 0
                while i < len(data):
                    if data[i] == 255 and i + 2 < len(data):
                        i += 3
                    else:
                        cleaned.append(data[i])
                        i += 1
                chunks.append(cleaned.decode("utf-8", errors="ignore"))
                last_rx = time.time()
            except socket.timeout:
                if last_rx is not None and (time.time() - last_rx) >= idle:
                    break
            except Exception:
                break
        return strip_ansi("".join(chunks))

    def cmd(self, text, wait=1.8):
        self.sock.sendall((text + "\n").encode("utf-8"))
        out = self._drain(wait)
        self.log.append((text, out))
        return out

    def close(self):
        try:
            self.cmd("quit", wait=0.3)
        except Exception:
            pass
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass


def setup_bots_in_evennia():
    """
    Create or reset the 6 ephemeral playbot_* accounts & characters via Evennia ORM,
    configure playbot_raider as a Level 1,000 Paladin raid hero, and ensure the
    Sovereign Throne Room is ready with The Bureaucrat seated so we test both
    Orla's happy 20% loyalty discount AND Bureaucrat's Absolute Chaos Regicide Backlash!
    """
    sys.path.insert(0, "/workspace/reddragon/game")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.conf.settings")
    import django
    django.setup()
    import evennia
    evennia._init()

    from evennia.accounts.models import AccountDB
    from evennia.utils.create import create_account, create_object
    from evennia.utils.search import search_object_by_tag
    from world import dm_persona, throne, prestige, combat, evennia_systems as sysmod

    # Set Bureaucrat for deterministic loyalty + Absolute Chaos backlash verification.
    dm_persona.set_override("bureaucrat")
    throne.ensure_throne_room(force_respawn=True)
    sysmod.setup_systems()

    ge = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    start_room = ge[0] if ge else None
    sq = search_object_by_tag(key="I_15_26", category="illium_id")
    square_room = sq[0] if sq else start_room
    tav = search_object_by_tag(key="landmark_ff", category="illium_id")
    tavern_room = tav[0] if tav else start_room
    cat = search_object_by_tag(key="landmark_ca", category="illium_id")
    cathedral_room = cat[0] if cat else start_room

    specs = [
        ("playbot_explorer", start_room, 5, "Adventurer", 80, False),
        ("playbot_newbie", start_room, 1, "Adventurer", 50, False),
        ("playbot_grinder", tavern_room, 12, "Fighter", 200, False),
        ("playbot_raider", square_room, 1000, "Paladin", 5000, True),
        ("playbot_gremlin", start_room, 8, "Nightblade", 120, False),
        ("playbot_social", tavern_room, 6, "Gilded Troupe", 100, False),
    ]

    for uname, loc, lvl, cls, silver_amt, is_raider in specs:
        acc = AccountDB.objects.filter(username__iexact=uname).first()
        if acc is None:
            acc = create_account(uname, email="%s@localhost" % uname, password=BOT_PASS)
        else:
            acc.set_password(BOT_PASS)
            acc.save()
        if is_raider:
            acc.permissions.add("Builder")

        chars = list(acc.characters)
        if chars:
            ch = chars[0]
        else:
            ch = create_object("typeclasses.characters.Character", key=uname, location=loc, home=start_room)
            acc.characters.add(ch)
            ch.locks.add("puppet:id(%s) or pid(%s) or perm(Developer)" % (ch.id, acc.id))
        acc.db._last_puppet = ch

        if loc:
            ch.location = loc
        combat.ensure_player_stats(ch)
        ch.db.level = lvl
        ch.db.max_hp = 60 + lvl * 10
        ch.db.hp = ch.db.max_hp
        ch.db.silver = silver_amt
        ch.db.blood_bar = 100 if is_raider else 0
        ch.db.pantheon_god = None
        ch.db.pantheon_secret_gods = []
        ch.db.pantheon_devotion = {}
        ch.db.pantheon_apostasy = None
        prestige.ensure(ch)
        ch.db.char_class = cls
        if is_raider:
            # Give the Level 1,000 Paladin a legendary raid greatsword so combat finishes fast!
            existing = [o for o in ch.contents if o.key == "a Sunforged Regicide Greatsword"]
            if not existing:
                w = create_object("typeclasses.items.GameItem", key="a Sunforged Regicide Greatsword", location=ch)
                w.db.category = "weapon"
                w.db.slot = "wield"
                w.db.wielded = True
                w.db.damage_bonus = 4500
                w.db.weapon_type = "slash"
                w.db.weight = 3.2
                w.db.length = "140 cm"
            else:
                existing[0].db.wielded = True
                existing[0].db.damage_bonus = 4500
        elif uname == "playbot_grinder":
            ch.location = tavern_room
        elif uname == "playbot_social":
            ch.location = tavern_room

    print("[setup] 6 playbot_* accounts initialized; Bureaucrat seated on Sovereign Throne.")
    import subprocess
    subprocess.run(["/workspace/reddragon/venv/bin/evennia", "reload"], cwd="/workspace/reddragon/game", check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3.0)


# ---------------------------------------------------------------------------
# Six MMO Archetype Behavioral Loops
# ---------------------------------------------------------------------------

def run_explorer():
    bot = TelnetBot("playbot_explorer")
    checks = {}
    try:
        bot.connect()
        checks["look_start"] = "Adventurer" in bot.cmd("look")
        checks["sky"] = "moon" in bot.cmd("sky").lower() or "sky" in bot.log[-1][1].lower()
        checks["chronicle"] = "REBOOT CHRONICLE" in bot.cmd("chronicle")
        checks["throne_lore"] = "The Bureaucrat" in bot.cmd("throne")
        checks["pantheon_lore"] = "Solarius" in bot.cmd("pantheon") and "Vexis" in bot.log[-1][1]
        checks["north_cloud"] = "Cloud Road" in bot.cmd("north")
        # Walk to Central Square? Check map and exits
        checks["map_cmd"] = len(bot.cmd("map")) > 20
        checks["pantheon_detail"] = "Starving" in bot.cmd("pantheon vexis") or "Small God" in bot.log[-1][1]
    finally:
        bot.close()
    return "1. The Explorer", checks, bot.log


def run_newbie():
    bot = TelnetBot("playbot_newbie")
    checks = {}
    try:
        bot.connect()
        checks["help"] = len(bot.cmd("help")) > 40
        checks["races"] = "human" in bot.cmd("races").lower()
        checks["pick_race"] = len(bot.cmd("race human")) > 10
        checks["roll_stats"] = len(bot.cmd("roll")) > 10
        checks["guilds"] = "Paladin" in bot.cmd("guilds")
        checks["score_blood_patron"] = "Blood Bar" in bot.cmd("score") and "Patron Deity" in bot.log[-1][1]
        checks["ss_blood"] = "Blood:" in bot.cmd("ss")
        checks["north_walk"] = "Cloud Road" in bot.cmd("north")
        checks["achievements"] = len(bot.cmd("achievements")) > 10
    finally:
        bot.close()
    return "2. The Rule-Follower (Newbie)", checks, bot.log


def run_grinder():
    bot = TelnetBot("playbot_grinder")
    checks = {}
    try:
        bot.connect()
        menu_out = bot.cmd("menu")
        checks["orla_happy_discount"] = "20% Loyalty Discount" in menu_out or "SECRET MENU" in menu_out
        checks["buy_secret_brandy"] = "Stamped Reserve Brandy" in bot.cmd("buy brandy")
        checks["buy_ale"] = "Illium Ale" in bot.cmd("buy ale")
        checks["worship_major"] = "Solarius" in bot.cmd("worship solarius")
        checks["pray_major"] = "Devotion rises" in bot.cmd("pray")
        checks["tithe_major"] = "Belief count is now" in bot.cmd("tithe 15")
    finally:
        bot.close()
    return "3. The Grinder", checks, bot.log


def run_gremlin():
    bot = TelnetBot("playbot_gremlin")
    checks = {}
    try:
        bot.connect()
        checks["ecosystem"] = len(bot.cmd("ecosystem")) > 20
        checks["worship_small_god"] = "Pippin" in bot.cmd("worship pippin")
        checks["pray_small_god"] = "starving eagerness" in bot.cmd("pray").lower() or "Devotion rises" in bot.log[-1][1]
        forsake_out = bot.cmd("forsake")
        checks["apostasy_wrath"] = "APOSTASY WRATH" in forsake_out
        checks["pantheon_shows_brand"] = "Apostasy Brand" in bot.cmd("pantheon")
        checks["atone_clears_brand"] = "fades from your brow" in bot.cmd("atone")
        # Edge-case poking (must not crash!)
        checks["edge_bad_god"] = "No deity" in bot.cmd("worship nonexistentgod")
        checks["edge_bad_tithe"] = "how many" in bot.cmd("tithe -5").lower() or "positive" in bot.log[-1][1].lower()
        checks["edge_empty_bloodburn"] = "only at" in bot.cmd("bloodburn").lower()
    finally:
        bot.close()
    return "5. The Chaos Gremlin", checks, bot.log


def run_socializer():
    bot = TelnetBot("playbot_social")
    checks = {}
    try:
        bot.connect()
        checks["who_list"] = "playbot_social" in bot.cmd("who")
        checks["say_greeting"] = "say" in bot.cmd("say Cheers everyone! Orla has the good brandy out today!").lower() or "Cheers" in bot.log[-1][1]
        checks["tavern_menu"] = "Illium Ale" in bot.cmd("menu")
        checks["buy_mead"] = "Spiced Mead" in bot.cmd("buy mead")
        checks["throne_gossip"] = "Bureaucrat" in bot.cmd("throne")
    finally:
        bot.close()
    return "6. The Socializer", checks, bot.log


def run_raider():
    """
    Level 1,000 Paladin Raider:
    1. Secret multi-god worship (Solarius + rival Vexis + Nyxara) & pray
    2. Ascend Sovereign Citadel from Central Square -> Throne Room
    3. Challenge sitting Sovereign Monarch (The Bureaucrat), unleash Blood Burn, slay Monarch
    4. Verify Thematic Regicide Backlash (Absolute Chaos) + Chronicle Regicide verse
    5. Trigger Divine Descent (Avatar of Vexis), verify invulnerability, use God-Bane, slay God!
    """
    bot = TelnetBot("playbot_raider")
    checks = {}
    chronicle_after = ""
    try:
        bot.connect()
        # 1. Secret multi-god worship as Level 1,000 Paladin
        checks["worship_primary"] = "Solarius" in bot.cmd("worship solarius")
        sec_out = bot.cmd("worship vexis secret")
        checks["secret_rival_god"] = "secret oath" in sec_out.lower() and "RIVALS" in sec_out
        checks["secret_second_god"] = "secret oath" in bot.cmd("worship nyxara secret").lower()
        checks["pantheon_secret_list"] = "Secret Oaths" in bot.cmd("pantheon")
        bot.cmd("pray")  # May trigger Jealous Discovery!

        # 2. Ascend Sovereign Citadel from Central Square
        checks["signpost_read"] = "Sovereign Citadel" in bot.cmd("look sign")
        checks["enter_antechamber"] = "Sovereign Antechamber" in bot.cmd("citadel")
        checks["enter_throne_room"] = "Sovereign Throne Room" in bot.cmd("north")

        # 3. Challenge & Slay sitting Sovereign Monarch with Blood Burn!
        bot.cmd("challenge", wait=0.8)
        bb_out = bot.cmd("bloodburn", wait=1.2)
        checks["bloodburn_fired"] = "BLOOD BURN" in bb_out
        # Wait up to 15 s for combat rounds to finish the 18,000 HP Monarch
        regicide_seen = "REGICIDE IN ILLIUM" in bb_out
        for _ in range(10):
            if regicide_seen:
                break
            chunk = bot._drain(1.8)
            if "REGICIDE IN ILLIUM" in chunk or "falls to the ground DEAD" in chunk:
                regicide_seen = True
                break
        checks["monarch_slain_regicide"] = regicide_seen

        # 4. Verify Backlash & Chronicle verse
        throne_after = bot.cmd("throne")
        checks["backlash_absolute_chaos"] = "Absolute Chaos" in throne_after
        chronicle_after = bot.cmd("chronicle")
        checks["chronicle_has_regicide"] = "playbot_raider" in chronicle_after and "Absolute Chaos" in chronicle_after

        # 5. Divine Descent + God-Bane Deicide!
        desc_out = bot.cmd("descent vexis", wait=0.8)
        checks["divine_descent_spawned"] = "Avatar of Vexis" in desc_out
        k_out = bot.cmd("kill vexis", wait=1.0)
        invuln_chunk = k_out + bot._drain(4.0, idle=3.6)
        checks["avatar_invulnerable_first"] = "immortal" in invuln_chunk.lower() or "god-bane" in invuln_chunk.lower()
        gb_out = bot.cmd("godbane", wait=0.8)
        checks["godbane_stripped_immortality"] = "MORTAL AND KILLABLE" in gb_out
        deicide_seen = False
        for _ in range(10):
            chunk = bot._drain(1.8)
            if "DEICIDE IN ILLIUM" in chunk or "falls to the ground DEAD" in chunk:
                deicide_seen = True
                break
        checks["deicide_completed"] = deicide_seen
        chronicle_after = bot.cmd("chronicle")
        checks["chronicle_has_deicide"] = "Avatar of Vexis" in chronicle_after
    finally:
        bot.close()
    return "4. The Killer / Level 1,000 Raider", checks, bot.log, chronicle_after


def main():
    setup_bots_in_evennia()
    # Run Explorer, Newbie, Grinder, Gremlin, Socializer concurrently first (while Bureaucrat is alive so Orla gives 20% discount!)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futs = []
        for fn in (run_explorer, run_newbie, run_grinder, run_gremlin, run_socializer):
            futs.append(pool.submit(fn))
            time.sleep(0.6)
        for f in futs:
            results.append(f.result())

    # Now run the Level 1,000 Raider to storm the Throne Room, slay The Bureaucrat,
    # trigger Absolute Chaos Backlash, and execute Divine Descent + God-Bane Deicide!
    raider_name, raider_checks, raider_log, chronicle_excerpt = run_raider()
    results.insert(3, (raider_name, raider_checks, raider_log))

    print("\n" + "=" * 72)
    print(" REDDRAGON 6-ARCHETYPE BOT SWARM BATTLE-TEST REPORT")
    print("=" * 72)
    total_pass = 0
    total_checks = 0
    for name, checks, _log in results:
        passed = sum(1 for v in checks.values() if v)
        total = len(checks)
        total_pass += passed
        total_checks += total
        status = "PASS" if passed == total else "PARTIAL"
        print("\n[%s] %s (%d/%d)" % (status, name, passed, total))
        for k, v in checks.items():
            print("  [%s] %s" % ("OK" if v else "FAIL", k))

    print("\nTOTAL CHECKS: %d / %d passed" % (total_pass, total_checks))
    print("\n=== LIVE RHYMING CHRONICLE AFTER REGICIDE & DEICIDE ===")
    print(chronicle_excerpt)
    sys.exit(0 if total_pass == total_checks else 1)


if __name__ == "__main__":
    main()
