#!/usr/bin/env python3
"""
HOLM Always-On Live Playbot Daemon (Zero-LLM-Cost).

Runs 7 distinct playbot_* characters concurrently over local telnet (127.0.0.1:4000):
  - playbot_kora   (Dwarf Ironbound, Party 1 Leader: Gnosis Wardens)
  - playbot_bram   (Human Dawnweaver, Party 1 Position 2)
  - playbot_nyx    (Elf Arcane Evoker, Party 1 Position 3)
  - playbot_torin  (Troll Ashen Fist, Party 2 Leader: Goblin Busters)
  - playbot_vesp   (Drow Nightblade, Party 2 Position 2)
  - playbot_milo   (Hobbit Gilded Troupe, Solo City & Newbie Explorer)
  - playbot_sable  (Gnome Stormbinder, Solo Gnosis & Pinewoods Explorer)

SECURITY: Strictly operates on playbot_* accounts only. Never touches any
real player or builder account. Never prints or logs passwords.
"""

import asyncio
import collections
import datetime
import os
import random
import re
import secrets
import signal
import sys
import time

HOST = os.environ.get("HOLM_HOST", "127.0.0.1")
PORT = int(os.environ.get("HOLM_PORT", "4000"))
GAME_DIR = "/workspace/reddragon/game"
PASS_FILE = "/tmp/.playbot_pass"
AUDIT_LOG = "/workspace/reddragon/logs/live_bots_audit.log"
DAEMON_LOG = "/workspace/reddragon/logs/live_bots.log"

ALLOWED_BOT_PREFIX = "playbot_"
FORBIDDEN_NAMES = {
    "sebastian", "sebtroll", "oswin", "halvar", "talia", "rowan", "soren",
    "builder", "admin", "wizard",
}

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
# Bright yellow in Evennia ANSI (|Y -> \x1b[1m\x1b[33m or \x1b[1;33m or \x1b[93m)
YELLOW_MOB_RE = re.compile(
    r"(?:\x1b\[1m\x1b\[33m|\x1b\[1;33m|\x1b\[33;1m|\x1b\[93m)([^\x1b\r\n]+)"
)
INLINE_EXITS_RE = re.compile(r"\[exits:\s*([^\]]+)\]", re.IGNORECASE)
BRACKET_EXITS_RE = re.compile(r"Exits:\s*\[([^\]]+)\]", re.IGNORECASE)
HP_SP_RE = re.compile(
    r"HP\s*[:\s]\s*(\d+)\s*/\s*(\d+)(?:.*?SP\s*[:\s]\s*(\d+)\s*/\s*(\d+))?",
    re.IGNORECASE,
)

# 7 distinct playbot_* specs
# (username, race, guild, level, start_room_id, party_name, party_leader, party_pos, role)
BOT_SPECS = [
    ("playbot_kora",  "dwarf",  "Ironbound",     5, 4270, "Gnosis Wardens", None,           1, "party_leader"),
    ("playbot_bram",  "human",  "Dawnweaver",    4, 4270, "Gnosis Wardens", "playbot_kora", 2, "party_member"),
    ("playbot_nyx",   "elf",    "Arcane Evoker", 5, 4270, "Gnosis Wardens", "playbot_kora", 3, "party_member"),
    ("playbot_torin", "troll",  "Ashen Fist",    6, 2519, "Goblin Busters", None,           1, "party_leader"),
    ("playbot_vesp",  "drow",   "Nightblade",    5, 2519, "Goblin Busters", "playbot_torin", 2, "party_member"),
    ("playbot_milo",  "hobbit", "Gilded Troupe", 4,  225, None,             None,           0, "solo_city"),
    ("playbot_sable", "gnome",  "Stormbinder",   4,    3, None,             None,           0, "solo_woods"),
]

# Avoid dangerous or dead-end exits during automated newbie roaming
SKIP_EXITS = {
    "quit", "logout", "citadel", "hell", "abyss", "throne", "workshop",
    "silent", "plaque", "myth",
}

NUMBER_PREFIXES = (
    "two ", "three ", "four ", "five ", "six ", "seven ", "eight ", "nine ",
    "ten ", "eleven ", "twelve ", "thirteen ", "fourteen ", "fifteen ",
    "sixteen ", "seventeen ", "eighteen ", "nineteen ", "twenty ",
)

# 65+ curated natural MUD chat lines (strictly zero em or en dashes)
CHAT_GENERAL = [
    "Anyone else keep getting turned around in the Newbie Forest?",
    "Just found out the Fountain of Healing in Gnosis actually tops you off fast.",
    "Do the goblins in Goblin Mounds drop anything decent or just bent daggers?",
    "Still deciding whether to stick with Ironbound or reroll Ashen Fist later.",
    "My inventory is full of turnips and rusty swords, living the dream.",
    "Does anyone know where the entrance to Goblin Den is from the meadow?",
    "Pro tip: consider a mob before you swing, I learned that the hard way.",
    "I swear these pinewood wolves hit harder than they look.",
    "Quiet evening in Valenholm, nice time to grind out a couple levels.",
    "Anyone got tips for early SP regen on a lowbie caster?",
    "Resting after every two fights is the real newbie guild experience.",
    "Just wandered into Tidebell Square, this city is bigger than I thought.",
    "Are there any good starter quests around Gnosis Shrine?",
    "First time playing a Gnome Stormbinder, sparks everywhere.",
    "Trying to map the Whispering Pinewoods without getting jumped.",
    "Wait, you can check all active parties with 'all parties'? That is handy.",
    "Someone told me the turnip rows in the newbie garden are easy XP.",
    "Nothing humbles you faster than missing three swings on a level 2 rat.",
    "Anybody else hunting around the Newbie Valley brook right now?",
    "Feels good finally having a proper weapon instead of bare fists.",
    "If a goblin runs away, do not chase it straight into three more goblins.",
    "Checking out the Adventurer Guild entrance, lots of portals to explore later.",
    "How much gold do you even need before heading out to the outer islands?",
    "My Dwarf moves slow, hits steady, and complains about everything. Peak RP.",
    "Just saw a mob with a weird stance after reboot, definitely scouting first now.",
    "Remember to loot corpses, I left half my coin on the ground earlier.",
    "Gilded Troupe songs are honestly underrated for lowbie parties.",
    "Testing out the newbie valley trail, pretty chill XP so far.",
]

CHAT_PARTY = [
    "Gnosis Wardens are up and running, tank in pos 1 as nature intended.",
    "Goblin Busters rolling out toward the mounds, wish us luck.",
    "Running a small party through Gnosis newbie zones if anyone wants to tag along.",
    "Having a healer in position 2 makes these pulls way smoother.",
    "Tank holds the front, casters stay back, nobody dies. In theory.",
    "Party XP feels so much nicer than solo resting every minute.",
    "Who is pulling? Wait, I am the tank, guess it is me.",
    "Regrouping with the squad before we push deeper into the den.",
    "Always check pscore before pulling a fresh room, saves a corpse run.",
    "Two parties active right now, realm is starting to feel properly busy.",
    "If I drop below 30 percent HP I am calling a tactical retreat.",
    "Stick together in the woods, these paths loop around quick.",
]

CHAT_GOLDEN_RAIN = [
    "Wait, is it actually raining gold in the city right now?!",
    "Drop everything, Golden Rain in Tidebell Square! Grabbing coins!",
    "My pockets are clinking so loud I could wake the goblins.",
    "Best weather forecast in HOLM: heavy showers of gold coins.",
    "Sprinting back to the square before everyone scoops up the Golden Rain.",
    "Free gold falling from the sky, I am not asking questions.",
    "Even the puddles in Valenholm are shiny right now, love Golden Rain.",
    "Just scooped up a fistful of gold off the cobblestones.",
]

CHAT_STAT_SURGE = [
    "Whoa, 10x Stat Surge! I feel like I could arm-wrestle a dragon.",
    "Did my stats just explode? Time to hit every mob in sight!",
    "Stat Surge is live, suddenly my level 4 Hobbit hits like a truck.",
    "Enjoying this Stat Surge while it lasts, feeling invincible for ten minutes.",
    "My strength and int numbers look completely illegal right now.",
    "Party pull everything! We have Stat Surge up!",
    "This is the closest I will ever get to feeling like a level 500 raider.",
]

CHAT_ALL_SKILLS = [
    "All skills at 100 percent?! Suddenly I am a grandmaster of everything.",
    "Every single skill maxed out right now, time to test weird combos.",
    "Feels wild landing every hit with All Skills 100 active.",
    "If only my spells always cast this clean without training for a year.",
    "All Skills 100 is live, my newbie character is cosplaying a legend.",
    "Never seen my combat log look this smooth, savoring the 100 percent boost.",
    "Time to try every skill on my sheet while they are all at 100.",
]

CHAT_SKILL_REVERSAL = [
    "Hold on, Skill Reversal?! My main weapon skill just dropped to 5 percent!",
    "Haha Skill Reversal is chaos, all my untrained skills are at 100 percent now.",
    "Time to punch goblins with skills I have never touched in my life.",
    "My tank forgot how to swing a sword but somehow became a master bard.",
    "Skill Reversal really exposes how much I rely on two buttons.",
    "Everything I trained is 5 percent, everything I ignored is 100. Brilliant.",
    "Guess I am switching tactics until Skill Reversal wears off!",
]

CHAT_LOTTERY = [
    "Just bought a lottery ticket, surely this is the draw.",
    "Fingers crossed for the XP Lottery, a free chunk of XP would be huge.",
    "Grabbed my ticket for the draw, never skip a realm lottery.",
    "Anyone win the lottery yet? I am ready to retire to a tavern.",
    "Spending a little gold on a lottery ticket, worst case it funds the jackpot.",
    "XP Lottery just rolled! Congrats to whoever snagged it.",
    "If I win the Ticket Lottery I am buying the whole party rounds in Valenholm.",
    "One ticket in the hat, let the dice decide.",
]


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text).replace("\r", "")


def now_stamp() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def append_log(path: str, line: str) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"[{now_stamp()}] {line}\n")
    except Exception:
        pass


def get_or_create_password() -> str:
    """Read or create a local-only password in /tmp/.playbot_pass. Never log it."""
    if os.path.exists(PASS_FILE):
        try:
            with open(PASS_FILE, "r", encoding="utf-8") as fh:
                pw = fh.read().strip()
            if len(pw) >= 12:
                return pw
        except Exception:
            pass
    pw = "Pb!" + secrets.token_urlsafe(18)
    fd = os.open(PASS_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(pw + "\n")
    return pw


def ensure_playbots() -> None:
    """Ensure all 7 playbot_* accounts and characters exist cleanly via Evennia ORM."""
    for spec in BOT_SPECS:
        uname = spec[0]
        if not uname.startswith(ALLOWED_BOT_PREFIX) or uname.lower() in FORBIDDEN_NAMES:
            raise RuntimeError(f"Refusing non-playbot username: {uname}")

    pw = get_or_create_password()
    sys.path.insert(0, GAME_DIR)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.conf.settings")
    import django
    django.setup()
    import evennia
    evennia._init()

    from evennia.accounts.models import AccountDB
    from evennia.objects.models import ObjectDB
    from evennia.utils.create import create_account, create_object
    from world import combat, prestige, channels as ch_mod

    ch_mod.ensure_default_channels()
    default_home = ObjectDB.objects.filter(id=3).first() or ObjectDB.objects.filter(id=2).first()

    for uname, race, guild, lvl, room_id, _pname, _pleader, _ppos, _role in BOT_SPECS:
        acc = AccountDB.objects.filter(username__iexact=uname).first()
        if acc is None:
            acc = create_account(uname, email=f"{uname}@localhost", password=pw)
        else:
            acc.set_password(pw)
            acc.save()
        acc.db.ephemeral = False

        start_room = ObjectDB.objects.filter(id=room_id).first() or default_home
        chars = list(acc.characters)
        if chars:
            ch = chars[0]
        else:
            ch = create_object(
                "typeclasses.characters.Character",
                key=uname,
                location=start_room,
                home=default_home,
            )
            acc.characters.add(ch)
            ch.locks.add(f"puppet:id({ch.id}) or pid({acc.id}) or perm(Developer)")
        acc.db._last_puppet = ch
        ch.db.ephemeral = False

        # Place at designated area if currently in Limbo (#2) or nowhere
        if ch.location is None or ch.location.id == 2:
            if start_room:
                ch.location = start_room

        combat.ensure_player_stats(ch)
        ch.db.race = race
        ch.db.guild = guild
        ch.db.char_class = guild
        if not ch.db.level or int(ch.db.level) < lvl:
            ch.db.level = lvl
        max_hp = max(int(ch.db.max_hp or 0), 70 + lvl * 14)
        max_sp = max(int(ch.db.max_sp or 0), 50 + lvl * 12)
        ch.db.max_hp = max_hp
        ch.db.hp = max_hp
        ch.db.max_sp = max_sp
        ch.db.sp = max_sp
        # Give enough gold/silver to buy lottery tickets and test shops
        if int(ch.db.gold or 0) < 300:
            ch.db.gold = 350
        if int(ch.db.silver or 0) < 200:
            ch.db.silver = 250
        prestige.ensure(ch)

        # Ensure a basic starter weapon so combat is clean
        has_weapon = any(
            getattr(o.db, "category", None) == "weapon" or getattr(o.db, "wielded", False)
            for o in ch.contents
        )
        if not has_weapon:
            w = create_object("typeclasses.items.GameItem", key="an iron practice blade", location=ch)
            w.db.category = "weapon"
            w.db.slot = "wield"
            w.db.wielded = True
            w.db.damage_bonus = 6 + lvl
            w.db.weapon_type = "slash"
            w.db.weight = 1.8

    append_log(DAEMON_LOG, f"Verified/provisioned {len(BOT_SPECS)} playbot_* accounts.")


def parse_exits(clean_text: str) -> list[str]:
    exits = []
    for regex in (INLINE_EXITS_RE, BRACKET_EXITS_RE):
        for match in regex.finditer(clean_text):
            raw = match.group(1)
            raw = re.sub(r"\band\b", ",", raw, flags=re.IGNORECASE)
            for part in raw.split(","):
                ex = part.strip().lower()
                if ex and ex not in ("none", "no exits") and ex not in exits:
                    exits.append(ex)
    return exits


def parse_yellow_mobs(raw_text: str) -> list[str]:
    """Extract aggro monster target keywords from bright-yellow |Y ANSI lines."""
    mobs = []
    for match in YELLOW_MOB_RE.finditer(raw_text):
        frag = strip_ansi(match.group(1)).strip().rstrip(".,!:")
        if not frag or len(frag) < 3:
            continue
        low = frag.lower()
        # Skip system/warning/channel banners
        if any(tok in low for tok in ("warning", "event", "lottery", "exits", "hp:", "sp:", "playbot_", "[", "]")):
            continue
        # Strip leading articles or plural counts ("Two sewer rats" -> "rat")
        for pref in NUMBER_PREFIXES:
            if low.startswith(pref):
                frag = frag[len(pref):].strip()
                low = frag.lower()
                break
        for art in ("an ", "a ", "the "):
            if low.startswith(art):
                frag = frag[len(art):].strip()
                low = frag.lower()
                break
        words = [w for w in re.split(r"[^a-zA-Z]+", low) if len(w) >= 3]
        if not words:
            continue
        # Use last noun word (singularized lightly) as target keyword
        noun = words[-1]
        if noun.endswith("ies") and len(noun) > 4:
            noun = noun[:-3] + "y"
        elif noun.endswith("ves") and len(noun) > 4:
            noun = noun[:-3] + "f"
        elif noun.endswith("s") and not noun.endswith("ss") and len(noun) > 3:
            noun = noun[:-1]
        if noun and noun not in mobs:
            mobs.append(noun)
    return mobs


class GlobalChatLimiter:
    """Shared chat pace limiter: 45 to 110s cooldown across ALL bots combined."""

    def __init__(self) -> None:
        self.next_allowed_ts = time.monotonic() + random.uniform(12.0, 22.0)
        self.recent_lines: collections.deque[str] = collections.deque(maxlen=25)
        self.pending_event_tag: str | None = None
        self.pending_event_ts: float = 0.0

    def trigger_event(self, tag: str) -> None:
        now = time.monotonic()
        # Avoid re-triggering the same event reaction within 45s
        if self.pending_event_tag == tag and (now - self.pending_event_ts) < 45.0:
            return
        self.pending_event_tag = tag
        self.pending_event_ts = now
        # Let one bot react soon (within 6 to 15s) without flooding
        if self.next_allowed_ts > now + 15.0:
            self.next_allowed_ts = now + random.uniform(6.0, 14.0)

    def try_claim_line(self, preferred_category: str | None = None) -> tuple[str, str] | None:
        now = time.monotonic()
        if now < self.next_allowed_ts:
            return None

        tag = None
        if self.pending_event_tag and (now - self.pending_event_ts) < 90.0:
            tag = self.pending_event_tag
            self.pending_event_tag = None

        if tag == "golden_rain":
            pool = CHAT_GOLDEN_RAIN
        elif tag == "stat_surge":
            pool = CHAT_STAT_SURGE
        elif tag == "all_skills":
            pool = CHAT_ALL_SKILLS
        elif tag == "skill_reversal":
            pool = CHAT_SKILL_REVERSAL
        elif tag == "lottery":
            pool = CHAT_LOTTERY
        elif preferred_category == "party" and random.random() < 0.45:
            pool = CHAT_PARTY
        else:
            pool = CHAT_GENERAL

        candidates = [line for line in pool if line not in self.recent_lines]
        if not candidates:
            candidates = list(pool)
        line = random.choice(candidates)
        self.recent_lines.append(line)
        self.next_allowed_ts = now + random.uniform(45.0, 110.0)
        chan = "newbie" if (tag is None and random.random() < 0.25) else "ooc"
        return (chan, line)


class PartyCoordinator:
    """Coordinates real in-game party formation and leader movement following."""

    def __init__(self) -> None:
        self.bots: dict[str, "LiveBot"] = {}
        self.party_formed: dict[str, bool] = {}

    def register(self, bot: "LiveBot") -> None:
        self.bots[bot.username] = bot

    def members_of_leader(self, leader_name: str) -> list["LiveBot"]:
        return [
            b for b in self.bots.values()
            if b.party_leader == leader_name and b.connected
        ]

    async def leader_moved(self, leader_name: str, exit_cmd: str) -> None:
        for member in self.members_of_leader(leader_name):
            member.queue_follow(exit_cmd)


class LiveBot:
    """One autonomous asyncio telnet player bot."""

    def __init__(
        self,
        spec: tuple,
        password: str,
        chat_limiter: GlobalChatLimiter,
        party_coord: PartyCoordinator,
        stop_event: asyncio.Event,
    ) -> None:
        (
            self.username,
            self.race,
            self.guild,
            self.level,
            self.start_room_id,
            self.party_name,
            self.party_leader,
            self.party_pos,
            self.role,
        ) = spec

        if not self.username.startswith(ALLOWED_BOT_PREFIX) or self.username.lower() in FORBIDDEN_NAMES:
            raise RuntimeError(f"Blocked forbidden bot name: {self.username}")

        self.password = password
        self.chat_limiter = chat_limiter
        self.party_coord = party_coord
        self.stop_event = stop_event

        self.reader: asyncio.StreamReader | None = None
        self.writer: asyncio.StreamWriter | None = None
        self.connected = False
        self.last_cmd = ""

        # Parsed live game state
        self.current_room = ""
        self.current_exits: list[str] = []
        self.current_mobs: list[str] = []
        self.gold_on_ground = False
        self.in_combat = False
        self.combat_started_ts = 0.0
        self.last_combat_ts = 0.0
        self.hp = 100
        self.max_hp = 100
        self.sp = 80
        self.max_sp = 80
        self.resting = False
        self.in_party = False
        self.pending_invite_from: str | None = None
        self.follow_queue: collections.deque[str] = collections.deque(maxlen=6)
        self.recent_exits: collections.deque[str] = collections.deque(maxlen=4)
        self.same_room_streak = 0
        self.last_room_seen = ""
        self.last_lottery_ts = 0.0
        self.last_party_check_ts = 0.0
        self.logged_missing_cmds: set[str] = set()
        self.golden_rain_until = 0.0

        self.party_coord.register(self)

    def _audit(self, kind: str, detail: str) -> None:
        append_log(AUDIT_LOG, f"[{self.username}] {kind} (last_cmd={self.last_cmd!r}): {detail}")

    def _clean_telnet(self, data: bytes) -> str:
        out = bytearray()
        i = 0
        n = len(data)
        while i < n:
            if data[i] == 255:
                if i + 2 < n and data[i + 1] in (251, 252, 253, 254):
                    i += 3
                elif i + 1 < n and data[i + 1] == 250:
                    # Skip IAC SB ... IAC SE
                    j = i + 2
                    while j + 1 < n and not (data[j] == 255 and data[j + 1] == 240):
                        j += 1
                    i = j + 2
                else:
                    i += 2
            else:
                out.append(data[i])
                i += 1
        return out.decode("utf-8", errors="ignore")

    async def send(self, cmd: str) -> None:
        if not self.writer or self.writer.is_closing():
            return
        self.last_cmd = cmd
        try:
            self.writer.write((cmd + "\n").encode("utf-8"))
            await self.writer.drain()
        except Exception:
            self.connected = False

    def queue_follow(self, exit_cmd: str) -> None:
        self.follow_queue.append(exit_cmd)

    def _process_chunk(self, raw_chunk: str) -> None:
        clean = strip_ansi(raw_chunk)
        if not clean.strip():
            return

        # 1. Bug / traceback auditor
        if "Traceback (most recent call last)" in clean:
            excerpt = clean.strip().replace("\n", " | ")[:320]
            self._audit("TRACEBACK", excerpt)
        elif "Command '" in clean and "is not available" in clean:
            m = re.search(r"Command '([^']+)' is not available", clean)
            cmd_name = m.group(1) if m else self.last_cmd
            # Do not spam audit log for lottery before global events engine reloads
            if cmd_name not in self.logged_missing_cmds:
                self.logged_missing_cmds.add(cmd_name)
                if not cmd_name.startswith("lottery"):
                    self._audit("MISSING_CMD", f"Command '{cmd_name}' not available")

        # 2. Parse exits & room header
        exits = parse_exits(clean)
        if exits:
            self.current_exits = exits
            # First non-empty line in chunk with exits is usually the room header
            for line in clean.splitlines():
                s = line.strip()
                if s and ("[exits:" in s.lower() or "exits:" in s.lower()):
                    title = re.sub(r"\[exits:[^\]]*\]", "", s, flags=re.IGNORECASE).strip()
                    if title:
                        if title == self.last_room_seen:
                            self.same_room_streak += 1
                        else:
                            self.last_room_seen = title
                            self.same_room_streak = 0
                        self.current_room = title
                        if self.same_room_streak == 14:
                            self._audit("STUCK_ROOM", f"Stuck in {title!r} for 14 looks, exits={exits}")
                    break

        # 3. Parse yellow aggro mobs
        ymobs = parse_yellow_mobs(raw_chunk)
        if ymobs:
            self.current_mobs = ymobs
        elif exits:
            # Fresh look with no yellow mobs clears stale targets
            self.current_mobs = []

        # 4. Ground gold / coins detection
        low = clean.lower()
        if any(tok in low for tok in ("gold coin", "pile of gold", "gold coins", "coins lie", "raining gold", "golden rain")):
            self.gold_on_ground = True

        # 5. HP / SP parsing
        m_hp = HP_SP_RE.search(clean)
        if m_hp:
            try:
                self.hp = int(m_hp.group(1))
                self.max_hp = max(1, int(m_hp.group(2)))
                if m_hp.group(3) and m_hp.group(4):
                    self.sp = int(m_hp.group(3))
                    self.max_sp = max(1, int(m_hp.group(4)))
            except ValueError:
                pass

        # 6. Combat state detection
        if any(tok in low for tok in (
            "you attack", "you swing", "strikes you", "hits you",
            "you slash", "you strike", "you hit", "you kick", "you punch",
            "misses you", "you miss", "dmg,", "dmg)", "bites you", "claws you",
        )):
            now_mono = time.monotonic()
            if not self.in_combat:
                self.combat_started_ts = now_mono
            self.in_combat = True
            self.last_combat_ts = now_mono
            self.resting = False
        if any(tok in low for tok in (
            "is dead!", "is dead.", "collapses, dead", "falls dead",
            "has been slain", "slain!", "dies!", "dies.", "corpse of",
            "you receive ", "experience points", "you flee",
            "you are no longer in combat", "you wake up", "you died",
            "you see no", "no such target", "cannot attack", "can't attack",
            "not here", "already dead", "peaceful", "safe room",
            "kill what", "attack whom", "nothing here",
        )):
            self.in_combat = False
            self.combat_started_ts = 0.0
            self.last_combat_ts = 0.0

        # 7. Party invite & status detection
        m_inv = re.search(r"(playbot_[a-z0-9_]+)\s+invites?\s+you\s+to\s+join", low)
        if m_inv:
            self.pending_invite_from = m_inv.group(1)
        if "you join " in low or "created party" in low or "party formed" in low:
            self.in_party = True
        if "disbanded" in low or "you leave the party" in low or "not in a party" in low:
            self.in_party = False

        # 8. Global Events detection
        if "golden rain" in low or "raining gold" in low:
            self.golden_rain_until = time.monotonic() + 120.0
            self.gold_on_ground = True
            self.chat_limiter.trigger_event("golden_rain")
        elif "stat surge" in low or "10x stats" in low or "stats surge" in low:
            self.chat_limiter.trigger_event("stat_surge")
        elif "all skills" in low and "100" in low:
            self.chat_limiter.trigger_event("all_skills")
        elif "skill reversal" in low or "skills reversed" in low:
            self.chat_limiter.trigger_event("skill_reversal")
        elif "xp lottery" in low or "ticket lottery" in low or "lottery draw" in low or "won the lottery" in low:
            self.chat_limiter.trigger_event("lottery")

    async def _reader_loop(self) -> None:
        assert self.reader is not None
        while self.connected and not self.stop_event.is_set():
            try:
                data = await asyncio.wait_for(self.reader.read(8192), timeout=30.0)
            except asyncio.TimeoutError:
                continue
            except Exception:
                break
            if not data:
                break
            text = self._clean_telnet(data)
            self._process_chunk(text)
        self.connected = False

    async def _login(self) -> bool:
        assert self.reader is not None and self.writer is not None
        await asyncio.sleep(0.6)
        try:
            banner = await asyncio.wait_for(self.reader.read(8192), timeout=2.0)
            self._clean_telnet(banner)
        except asyncio.TimeoutError:
            pass

        # HOLM login: type character name directly
        await self.send(self.username)
        await asyncio.sleep(1.2)
        buf = ""
        try:
            data = await asyncio.wait_for(self.reader.read(8192), timeout=2.0)
            buf = self._clean_telnet(data)
            self._process_chunk(buf)
        except asyncio.TimeoutError:
            pass

        clean_buf = strip_ansi(buf).lower()
        if "password" in clean_buf:
            await self.send(self.password)
            await asyncio.sleep(1.0)
        elif "ic " in clean_buf and "exits" not in clean_buf:
            await self.send(f"ic {self.username}")
            await asyncio.sleep(1.0)

        # Ensure channels are on and get fresh room look
        await self.send("ooc on")
        await asyncio.sleep(0.3)
        await self.send("newbie on")
        await asyncio.sleep(0.3)
        await self.send("look")
        await asyncio.sleep(0.6)
        return True

    async def _ensure_party_setup(self) -> None:
        now = time.monotonic()
        if now - self.last_party_check_ts < 40.0:
            return
        self.last_party_check_ts = now

        if self.role == "party_leader" and self.party_name:
            if not self.in_party:
                await self.send(f"party create {self.party_name}")
                await asyncio.sleep(0.6)
                self.in_party = True
            members = self.party_coord.members_of_leader(self.username)
            for m in members:
                if not m.in_party:
                    await self.send(f"party invite {m.username}")
                    await asyncio.sleep(0.5)
                else:
                    # Periodically ensure tank/healer/dps positions
                    if random.random() < 0.25:
                        await self.send(f"party position {m.username} {m.party_pos}")
                        await asyncio.sleep(0.3)
            if random.random() < 0.2:
                await self.send(f"party position {self.username} {self.party_pos}")
        elif self.role == "party_member" and self.party_leader:
            if self.pending_invite_from and not self.in_party:
                leader = self.pending_invite_from
                self.pending_invite_from = None
                await self.send(f"party join {leader}")
                await asyncio.sleep(0.5)
            elif not self.in_party:
                await self.send(f"party join {self.party_leader}")
                await asyncio.sleep(0.5)

    def _pick_exit(self) -> str | None:
        valid = [ex for ex in self.current_exits if ex not in SKIP_EXITS]
        if not valid:
            return None
        fresh = [ex for ex in valid if ex not in self.recent_exits]
        choice = random.choice(fresh) if fresh else random.choice(valid)
        self.recent_exits.append(choice)
        return choice

    async def _behavior_loop(self) -> None:
        # Stagger initial startup across bots
        await asyncio.sleep(random.uniform(1.5, 6.0))
        tick = 0
        while self.connected and not self.stop_event.is_set():
            tick += 1
            now = time.monotonic()

            # 1. Party setup & maintenance
            if self.role in ("party_leader", "party_member"):
                await self._ensure_party_setup()

            # 2. Party members follow leader promptly if queued
            if self.role == "party_member" and self.follow_queue and not self.in_combat:
                step = self.follow_queue.popleft()
                await self.send(step)
                await asyncio.sleep(random.uniform(1.2, 2.5))
                continue

            # 3. Pick up gold (especially during Golden Rain!)
            if self.gold_on_ground or now < self.golden_rain_until:
                self.gold_on_ground = False
                await self.send("get gold")
                await asyncio.sleep(0.8)

            # 4. Combat & recovery management
            hp_pct = self.hp / max(1, self.max_hp)
            sp_pct = self.sp / max(1, self.max_sp)
            if self.in_combat:
                idle_combat = now - max(self.last_combat_ts, self.combat_started_ts)
                if idle_combat > 30.0 or (self.combat_started_ts > 0 and (now - self.combat_started_ts) > 45.0 and idle_combat > 15.0):
                    self.in_combat = False
                    self.combat_started_ts = 0.0
                    self.last_combat_ts = 0.0
                    self._audit("COMBAT_WATCHDOG", f"Cleared stale in_combat after {idle_combat:.1f}s idle")
                    await self.send("look")
                    await asyncio.sleep(1.5)
                elif hp_pct < 0.25:
                    await self.send("flee")
                    self.in_combat = False
                    self.combat_started_ts = 0.0
                    self.last_combat_ts = 0.0
                    await asyncio.sleep(random.uniform(4.0, 7.0))
                    continue
                else:
                    # Wait for combat rounds to resolve, periodically check score
                    if tick % 3 == 0:
                        await self.send("score")
                    await asyncio.sleep(random.uniform(4.0, 7.0))
                    continue

            if self.resting:
                if hp_pct >= 0.85 and sp_pct >= 0.70:
                    await self.send("stand")
                    self.resting = False
                else:
                    await self.send("score")
                await asyncio.sleep(random.uniform(5.0, 8.0))
                continue

            if hp_pct < 0.45 or sp_pct < 0.30:
                await self.send("rest")
                self.resting = True
                await asyncio.sleep(random.uniform(6.0, 10.0))
                continue

            # 5. Periodic lottery participation (every 4 to 7 minutes)
            if (now - self.last_lottery_ts) > random.uniform(240.0, 420.0):
                self.last_lottery_ts = now
                await self.send("lottery buy 1")
                await asyncio.sleep(1.0)

            # 6. Natural paced chat (globally limited to 45 to 110s across ALL bots)
            pref = "party" if self.in_party else None
            claimed = self.chat_limiter.try_claim_line(preferred_category=pref)
            if claimed:
                chan, line = claimed
                await self.send(f"{chan} {line}")
                await asyncio.sleep(random.uniform(1.5, 3.0))

            # 7. Action: fight newbie mob, loot, inspect, or explore
            roll = random.random()
            if self.current_mobs and roll < 0.35 and self.role != "party_member":
                target = random.choice(self.current_mobs)
                await self.send(f"consider {target}")
                await asyncio.sleep(1.2)
                if random.random() < 0.75:
                    await self.send(f"kill {target}")
                    self.in_combat = True
                    self.combat_started_ts = time.monotonic()
                    self.last_combat_ts = self.combat_started_ts
            elif self.role == "party_member" and self.current_mobs and roll < 0.25:
                # Party member assists on mobs in room
                target = random.choice(self.current_mobs)
                await self.send(f"kill {target}")
                self.in_combat = True
                self.combat_started_ts = time.monotonic()
                self.last_combat_ts = self.combat_started_ts
            elif roll < 0.78 and self.role != "party_member":
                ex = self._pick_exit()
                if ex:
                    await self.send(ex)
                    if self.role == "party_leader":
                        await self.party_coord.leader_moved(self.username, ex)
                else:
                    await self.send("look")
            elif roll < 0.88:
                await self.send("loot")
            elif roll < 0.94:
                await self.send(random.choice(["look", "who", "events", "all parties", "pscore"]))
            else:
                await self.send("score")

            await asyncio.sleep(random.uniform(6.0, 13.0))

    async def run_forever(self) -> None:
        backoff = 5.0
        while not self.stop_event.is_set():
            try:
                self.reader, self.writer = await asyncio.wait_for(
                    asyncio.open_connection(HOST, PORT), timeout=10.0
                )
                self.connected = True
                self.in_party = False
                self.in_combat = False
                self.combat_started_ts = 0.0
                self.last_combat_ts = 0.0
                self.resting = False
                backoff = 5.0

                await self._login()
                append_log(DAEMON_LOG, f"{self.username} logged in ({self.race} {self.guild}).")

                reader_task = asyncio.create_task(self._reader_loop())
                behavior_task = asyncio.create_task(self._behavior_loop())
                done, pending = await asyncio.wait(
                    [reader_task, behavior_task],
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in pending:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
            except asyncio.CancelledError:
                break
            except Exception as exc:
                append_log(DAEMON_LOG, f"{self.username} connection error: {exc!r}")
            finally:
                self.connected = False
                if self.writer:
                    try:
                        self.writer.close()
                        await self.writer.wait_closed()
                    except Exception:
                        pass
                self.reader = None
                self.writer = None

            if self.stop_event.is_set():
                break
            wait_s = min(30.0, backoff) + random.uniform(0.0, 2.0)
            append_log(DAEMON_LOG, f"{self.username} reconnecting in {wait_s:.1f}s...")
            try:
                await asyncio.wait_for(self.stop_event.wait(), timeout=wait_s)
            except asyncio.TimeoutError:
                pass
            backoff = min(30.0, backoff * 2.0 if backoff < 15.0 else 30.0)


async def run_daemon() -> None:
    password = get_or_create_password()
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    chat_limiter = GlobalChatLimiter()
    party_coord = PartyCoordinator()
    bots = [
        LiveBot(spec, password, chat_limiter, party_coord, stop_event)
        for spec in BOT_SPECS
    ]

    append_log(DAEMON_LOG, f"Starting HOLM live playbot daemon with {len(bots)} bots...")
    tasks = []
    for idx, bot in enumerate(bots):
        async def _delayed_start(b: LiveBot, delay: float) -> None:
            await asyncio.sleep(delay)
            await b.run_forever()
        tasks.append(asyncio.create_task(_delayed_start(bot, idx * 1.1)))

    await asyncio.gather(*tasks, return_exceptions=True)
    append_log(DAEMON_LOG, "HOLM live playbot daemon stopped cleanly.")


def main() -> int:
    if "--skip-setup" not in sys.argv:
        try:
            ensure_playbots()
        except Exception as exc:
            append_log(DAEMON_LOG, f"Setup warning: {exc!r}")
            print(f"Setup warning: {exc}", file=sys.stderr)
    asyncio.run(run_daemon())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
