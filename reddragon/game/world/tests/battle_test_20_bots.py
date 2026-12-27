"""
Live 20-Bot Battle Test for HOLM (Wave 5+6).

Army 1 (mapbot_01..mapbot_10):
  - 4 Flagship Mega-Dungeon exhaustive room & hidden-room walkers (416 rooms total)
  - 6 Live Telnet Island Ferry + Live Evennia DB Region BFS/DFS walkers across all 9 docks

Army 2 (playbot_01..playbot_10):
  - 10 Live Telnet Gameplay Battle-Test Bots exercising classic IoM cast/use grammar,
    27 race traits, Achman, universal help, Alchemy/Undead Bombs, Chalk+Lodestones,
    Corrupted Trap Lodestones, Snoop Necromancer, Lava Mage reboot gear, Acrobat/Bard
    room songs, live-Healer-only Reincarnate, Hell-Kissed Elixir, and Shapeshifter
    Dragon Lord (Super-Tank + Insane DPS, 20% XP penalty, can_join_party=False).

NEVER logs in as sebastian. Uses only mapbot_01..mapbot_10 and playbot_01..playbot_10.
"""

from __future__ import annotations

import os
import re
import socket
import sys
import time
from collections import deque

GAME_DIR = "/workspace/reddragon/game"
if GAME_DIR not in sys.path:
    sys.path.insert(0, GAME_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.conf.settings")

import django
django.setup()
import evennia
evennia._init()

from evennia.objects.models import ObjectDB
from world.content.dungeons_flagship import FLAGSHIP_DUNGEONS, validate_dungeon_connectivity
from world.island_ferries import FERRY_DOCKS, verify_ferry_connectivity
from world.newbie_onboarding import post_kill_feedback

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
IAC_RE = re.compile(rb"\xff[\xfb-\xfe].|\xff\xfa.*?\xff\xf0", re.S)


def clean_text(raw: bytes) -> str:
    raw = IAC_RE.sub(b"", raw)
    txt = raw.decode("utf-8", errors="ignore")
    return ANSI_RE.sub("", txt).replace("\r", "")


class LiveTelnetBot:
    def __init__(self, username: str, password: str = "TestPass123!"):
        self.username = username
        self.password = password
        self.sock = None

    def connect(self):
        assert self.username.lower() != "sebastian", "HARD LOCK: never log in as sebastian!"
        self.sock = socket.create_connection(("127.0.0.1", 4000), timeout=5.0)
        self.sock.settimeout(0.4)
        time.sleep(0.3)
        self._drain()
        out = self.send(f"connect {self.username} {self.password}", wait=0.5)
        if "you become" not in out.lower():
            out += "\n" + self.send(f"ic {self.username}", wait=0.5)
        time.sleep(0.25)
        self._drain()
        return out

    def _drain(self) -> str:
        chunks = []
        while True:
            try:
                data = self.sock.recv(8192)
                if not data:
                    break
                chunks.append(data)
            except (socket.timeout, BlockingIOError):
                break
        return clean_text(b"".join(chunks))

    def send(self, cmd: str, wait: float = 0.45) -> str:
        self.sock.sendall((cmd + "\r\n").encode("utf-8"))
        deadline = time.time() + max(wait, 1.2)
        out = ""
        time.sleep(0.25)
        while time.time() < deadline:
            chunk = self._drain()
            if chunk:
                out += chunk
                time.sleep(0.15)
                out += self._drain()
                break
            time.sleep(0.1)
        return out

    def close(self):
        if self.sock:
            try:
                self.send("quit", wait=0.15)
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None


def bfs_dungeon(dungeon_id: str) -> dict:
    d = FLAGSHIP_DUNGEONS[dungeon_id]
    rooms = d["rooms"]
    entry = d.get("entry_room") or next(iter(rooms.keys()))
    visited = set()
    hidden_found = set()
    broken_exits = []
    q = deque([entry])
    visited.add(entry)
    while q:
        cur = q.popleft()
        r = rooms[cur]
        if r.get("is_hidden_tp") or r.get("hidden"):
            hidden_found.add(cur)
        for ex_dir, dest in (r.get("exits") or {}).items():
            if dest not in rooms:
                broken_exits.append((cur, ex_dir, dest))
                continue
            if dest not in visited:
                visited.add(dest)
                q.append(dest)
        for secret in (r.get("secret_exits") or r.get("hidden_exits") or {}).values():
            if secret in rooms and secret not in visited:
                visited.add(secret)
                q.append(secret)
    val = validate_dungeon_connectivity(dungeon_id)
    total = len(rooms)
    return {
        "dungeon_id": dungeon_id,
        "name": d["name"],
        "visited": len(visited),
        "total": total,
        "hidden_found": len(hidden_found),
        "broken_exits": broken_exits,
        "validator_ok": val["ok"],
        "ok": len(visited) == total and len(broken_exits) == 0 and val["ok"],
    }


def bfs_live_db_region(start_room) -> dict:
    visited = set()
    broken_exits = []
    q = deque([start_room])
    visited.add(start_room.id)
    while q:
        cur = q.popleft()
        for ex in cur.exits:
            dest = ex.destination
            if dest is None:
                broken_exits.append((cur.id, cur.key, ex.key))
                continue
            if dest.id not in visited:
                visited.add(dest.id)
                q.append(dest)
    return {
        "start_room": start_room.key,
        "visited": len(visited),
        "broken_exits": broken_exits,
        "ok": len(broken_exits) == 0 and len(visited) >= 1,
    }


def run_army_1_map_walkers() -> list[dict]:
    results = []
    # Bots 1 to 4: Exhaustive Flagship Mega-Dungeon walkers (104 rooms each = 416 rooms)
    dungeon_ids = [
        "sunken_ossuary",
        "weeping_spider_halls",
        "cloud_spire_aethelgard",
        "crucible_first_tide",
    ]
    for idx, did in enumerate(dungeon_ids, start=1):
        bot_name = f"mapbot_{idx:02d}"
        res = bfs_dungeon(did)
        res["bot"] = bot_name
        results.append(res)

    # Bots 5 to 10: Live Telnet Ferry Sailers + Live Evennia DB Region BFS Walkers
    # Every bot starts at Valenholm Harbor Quays (cl_quays) and sails real dock-to-dock routes.
    dock_assignments = [
        ("mapbot_05", ["verdant_holm_dock", "valenholm_docks"]),
        ("mapbot_06", ["ravenmoor_dock", "valenholm_docks", "sunward_cape_dock"]),
        ("mapbot_07", ["north_twin_holm_dock", "south_twin_holm_dock"]),
        ("mapbot_08", ["frostmere_dock"]),
        ("mapbot_09", ["gloomhollow_isle_dock"]),
        ("mapbot_10", ["highmarch_dock"]),
    ]
    ferry_conn = verify_ferry_connectivity()
    for bot_name, docks in dock_assignments:
        bot = LiveTelnetBot(bot_name)
        sailed = []
        region_visits = []
        broken = []
        ok = True
        try:
            bot.connect()
            for dk in docks:
                out = bot.send(f"sail {dk}", wait=0.45)
                low = out.lower()
                if "step ashore" not in low and "already standing on the quay" not in low:
                    ok = False
                    broken.append((f"SAIL:{dk}", out.strip()[:120]))
                sailed.append(dk)
                area_rk = FERRY_DOCKS[dk]["area_room_key"]
                rm = ObjectDB.objects.filter(db_tags__db_key__iexact=area_rk).first()
                if rm is not None:
                    reg = bfs_live_db_region(rm)
                    region_visits.append((dk, reg["visited"]))
                    broken.extend(reg["broken_exits"])
                    if not reg["ok"]:
                        ok = False
                else:
                    ok = False
                    broken.append((f"MISSING_DOCK:{dk}", area_rk))
        except Exception as err:
            ok = False
            broken.append(("EXCEPTION", str(err)))
        finally:
            bot.close()
        results.append({
            "bot": bot_name,
            "docks_sailed": sailed,
            "region_visits": region_visits,
            "broken_exits": broken,
            "ferry_graph_ok": ferry_conn["ok"],
            "ok": ok and ferry_conn["ok"],
        })
    return results


def run_army_2_gameplay_bots() -> list[dict]:
    scenarios = [
        (
            "playbot_01",
            "Lv 1 Kobold Newbie",
            [
                ("pickrace kobold", ["kobold", "119"]),
                ("raceinfo kobold", ["-15", "119"]),
                ("achman where", ["valenholm"]),
                ("help", ["holm"]),
                ("help shapeshift", ["use 'shapeshift' dragon"]),
                ("sail frostmere_dock", ["no ferry landing here"]),
            ],
        ),
        (
            "playbot_02",
            "Lv 8 Mind Flayer Evoker",
            [
                ("raceinfo mindflayer", ["110"]),
                ("train abjurer warding 15", ["now stands at", "15%"]),
                ("cast 'channel void'", ["void"]),
                ("use volatile", ["volatile"]),
                ("cs", ["cast"]),
                ("audio status", ["audio is", "music at"]),
            ],
        ),
        (
            "playbot_03",
            "Lv 15 Dwarf Warrior",
            [
                ("plaza", ["25 orders"]),
                ("train warrior parry 15", ["now stands at", "15%"]),
                ("service repair npc", ["12 silver"]),
                ("service repair player", ["4 silver, 50 copper"]),
                ("use 'repair' player", ["4 silver, 50 copper"]),
                ("scales repair", ["permanent wear"]),
            ],
        ),
        (
            "playbot_04",
            "Lv 25 Snoop Necromancer",
            [
                ("guildtree necromancer", ["abomination", "cap 75"]),
                ("train necromancer necromancy 15", ["now stands at", "15%"]),
                ("use 'corpse harvest'", ["molded flesh"]),
                ("cast 'raise abomination'", ["abomination", "cap 75"]),
            ],
        ),
        (
            "playbot_05",
            "Lv 30 Alchemist / Poisoncrafter",
            [
                ("craft healing_potion", ["tuck it into your pack"]),
                ("graft healing_potion sanctified_salt", ["undead bomb", "into your pack"]),
                ("craft healing_potion", ["tuck it into your pack"]),
                ("throw healing_potion Skeleton undead", ["hurl", "holy"]),
                ("throw undead_bomb Ghoul undead", ["hurl", "undead"]),
                ("craft healing_potion", ["tuck it into your pack"]),
                ("quaff healing_potion", ["uncork the vial"]),
                ("read scroll_of_mending", ["unroll", "ash"]),
            ],
        ),
        (
            "playbot_06",
            "Lv 35 Navigator + Trap Assassin",
            [
                ("train navigator navigation 60", ["now stands at", "60%"]),
                ("use 'chalk mark' circle", ["trace a chalk 'circle' sigil"]),
                ("cast 'create navigation stone' circle", ["choice lodestone", "circle"]),
                ("use lodestone", ["lodestone hums"]),
                ("train trap_assassin trap_making 60", ["now stands at", "60%"]),
                ("use 'trap lodestone' at Boss Guard", ["corrupted trap lodestone", "3-second"]),
            ],
        ),
        (
            "playbot_07",
            "Lv 40 Lava Mage + Bartender",
            [
                ("guildtree lava_mage", ["lava_breastplate"]),
                ("train lava_mage mold_lava 70", ["now stands at", "70%"]),
                ("cast 'mold lava' breastplate", ["molten stone", "pack"]),
                ("craft spiced_valenholm_ale", ["tuck it into your pack"]),
            ],
        ),
        (
            "playbot_08",
            "Lv 50 Bard / Acrobat",
            [
                ("guildtree acrobat", ["acrobat"]),
                ("use 'allegory of athol'", ["unpartied dragon"]),
                ("scales spellbook", ["75%"]),
            ],
        ),
        (
            "playbot_09",
            "Lv 60 Guild-Max & Reincarnate Runner",
            [
                ("train warrior parry 50", ["now stands at", "50%"]),
                ("cast 'reincarnate' at playbot_09 npc", ["refuses to answer", "living player healer"]),
                ("cast 'reincarnate' at playbot_09 player", ["living healer weaves"]),
                ("quaff hell_kissed_elixir sword_mastery", ["uncork the vial"]),
            ],
        ),
        (
            "playbot_10",
            "Lv 80 Dragon Lord + Bard Boss Hunter",
            [
                ("use 'shapeshift' dragon", ["dragon lord form", "cannot join a party", "20%"]),
                ("party join playbot_08", ["cannot join parties"]),
                ("use 'allegory of athol'", ["unpartied dragon"]),
            ],
        ),
    ]

    results = []
    for bot_name, role, steps in scenarios:
        bot = LiveTelnetBot(bot_name)
        checks = []
        ok = True
        try:
            bot.connect()
            for cmd, expected_tokens in steps:
                out = bot.send(cmd, wait=0.45)
                low = out.lower()
                missing = [t for t in expected_tokens if t.lower() not in low]
                passed = len(missing) == 0
                if not passed:
                    ok = False
                checks.append({
                    "cmd": cmd,
                    "passed": passed,
                    "missing": missing,
                    "excerpt": out.strip().replace("\n", " | ")[:160],
                })
        except Exception as err:
            ok = False
            checks.append({"cmd": "CONNECT", "passed": False, "missing": [str(err)], "excerpt": ""})
        finally:
            bot.close()

        # Also verify non-repeating post-kill hint on playbot_01
        if bot_name == "playbot_01":
            seen = set()
            h1 = post_kill_feedback("Sewer Rat", {"level": 1, "hp": 20, "max_hp": 100}, event_context={"first_kill": True}, seen_hint_ids=seen)
            h2 = post_kill_feedback("Sewer Rat", {"level": 1, "hp": 20, "max_hp": 100}, event_context={"first_kill": True}, seen_hint_ids=seen)
            h3 = post_kill_feedback("Sewer Rat", {"level": 1, "hp": 20, "max_hp": 100}, event_context={"first_kill": True}, seen_hint_ids=seen)
            non_rep = ("[Hint]" in h1) and ("[Hint]" in h2) and (h1 != h2) and ("[Hint]" not in h3)
            checks.append({"cmd": "post_kill_feedback(non-repeating)", "passed": non_rep, "missing": [] if non_rep else ["repeated"], "excerpt": f"len(seen)={len(seen)}"})
            if not non_rep:
                ok = False

        results.append({"bot": bot_name, "role": role, "ok": ok, "checks": checks})
    return results


def reset_test_bots():
    from evennia.accounts.models import AccountDB
    from evennia.utils.create import create_object
    cs = ObjectDB.objects.filter(db_tags__db_key__iexact="i_15_26").first()
    quays = ObjectDB.objects.filter(db_tags__db_key__iexact="cl_quays").first()

    for name in [f"mapbot_{i:02d}" for i in range(5, 11)]:
        assert name.lower() != "sebastian"
        acct = AccountDB.objects.filter(username__iexact=name).first()
        if acct and acct.characters:
            ch = list(acct.characters)[0]
            acct.db._last_puppet = ch
            if quays:
                ch.db.prelogout_location = quays
                ch.move_to(quays, quiet=True)
            ch.db.v5_copper = 50000
            ch.db.v5_skills = {}
            ch.db.mastery = {}
            ch.db.v5_overcaps = {}
            ch.db.v5_form = "human"
            ch.db.can_join_party = True

    for name in [f"playbot_{i:02d}" for i in range(1, 11)]:
        assert name.lower() != "sebastian"
        acct = AccountDB.objects.filter(username__iexact=name).first()
        if acct and acct.characters:
            ch = list(acct.characters)[0]
            acct.db._last_puppet = ch
            if cs:
                ch.db.prelogout_location = cs
                ch.move_to(cs, quiet=True)
            # Clear old test items from pack
            for item in list(ch.contents):
                if getattr(item.db, "item_slug", None) or getattr(item.db, "consumable_id", None):
                    item.delete()
            ch.db.v5_copper = 50000
            ch.db.v5_skills = {}
            ch.db.mastery = {}
            ch.db.v5_overcaps = {}
            ch.db.v5_form = "human"
            ch.db.can_join_party = True

            # Authentic trained prerequisites and carried consumables for high-level bots
            if name == "playbot_05":
                sc = create_object("typeclasses.items.GameItem", key="Scroll of Mending", location=ch)
                sc.db.consumable_id = "scroll_of_mending"
                sc.db.item_slug = "scroll_of_mending"
                sc.aliases.add("scroll_of_mending")
            elif name == "playbot_08":
                ch.db.v5_skills = {"allegory_of_athol": 95.0, "music": 95.0}
                ch.db.mastery = {"allegory_of_athol": 95.0, "music": 95.0}
            elif name == "playbot_09":
                elx = create_object("typeclasses.items.GameItem", key="Hell-Kissed Elixir", location=ch)
                elx.db.consumable_id = "hell_kissed_elixir"
                elx.db.item_slug = "hell_kissed_elixir"
                elx.aliases.add("hell_kissed_elixir")
            elif name == "playbot_10":
                ch.db.v5_skills = {"shapeshift": 95.0, "dragon_form": 95.0, "allegory_of_athol": 95.0}
                ch.db.mastery = {"shapeshift": 95.0, "dragon_form": 95.0, "allegory_of_athol": 95.0}


def main():
    reset_test_bots()
    import subprocess
    subprocess.run(["/workspace/reddragon/venv/bin/evennia", "reload"], cwd="/workspace/reddragon/game", check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(7.5)
    log_path = "/workspace/reddragon/game/server/logs/server.log"
    pre_size = os.path.getsize(log_path) if os.path.exists(log_path) else 0

    print("=== ARMY 1: 10 MAP-WALKER BOTS ===")
    army1 = run_army_1_map_walkers()
    for r in army1:
        if "dungeon_id" in r:
            print(f"  {r['bot']} [{r['dungeon_id']}]: visited={r['visited']}/{r['total']} hidden={r['hidden_found']} broken={len(r['broken_exits'])} ok={r['ok']}")
        else:
            print(f"  {r['bot']} [ferries={r['docks_sailed']}]: regions={r['region_visits']} broken={len(r['broken_exits'])} ok={r['ok']}")

    print("\n=== ARMY 2: 10 GAMEPLAY BATTLE-TEST BOTS ===")
    army2 = run_army_2_gameplay_bots()
    for r in army2:
        passed_cnt = sum(1 for c in r["checks"] if c["passed"])
        print(f"  {r['bot']} ({r['role']}): {passed_cnt}/{len(r['checks'])} checks ok={r['ok']}")
        for c in r["checks"]:
            if not c["passed"]:
                print(f"    FAIL cmd={c['cmd']!r} missing={c['missing']} excerpt={c['excerpt']!r}")

    new_log = ""
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8", errors="ignore") as fh:
            fh.seek(pre_size)
            new_log = fh.read()
    tracebacks = new_log.count("Traceback (most recent call last):")
    a1_pass = sum(1 for r in army1 if r["ok"])
    a2_pass = sum(1 for r in army2 if r["ok"])
    print(f"\n=== SUMMARY: Army1={a1_pass}/10 | Army2={a2_pass}/10 | Total={a1_pass + a2_pass}/20 | ServerTracebacks={tracebacks} ===")
    if tracebacks > 0:
        print("TRACEBACK EXCERPT:\n" + new_log[-1500:])
    sys.exit(0 if (a1_pass == 10 and a2_pass == 10 and tracebacks == 0) else 1)


if __name__ == "__main__":
    main()
