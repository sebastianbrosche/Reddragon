"""
HOLM Overnight Live Multi-Character Telnet Playtest (127.0.0.1:4000).
Uses ONLY the persistent named adventurers (Kaelen, Bram, Lyra, Torin) and one
ephemeral N-login character. Never logs in as sebastian or touches external hosts.
"""

import re
import socket
import select
import time

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")


def strip_ansi(text):
    return ANSI_RE.sub("", text)


class MudClient:
    def __init__(self, label, host="127.0.0.1", port=4000):
        self.label = label
        self.sock = socket.create_connection((host, port), timeout=5.0)
        self.sock.setblocking(False)

    def recv_raw(self, wait=0.7, max_wait=3.0):
        out = []
        deadline = time.time() + max_wait
        idle_deadline = time.time() + wait
        while time.time() < deadline:
            now = time.time()
            rem = min(idle_deadline - now, deadline - now)
            if rem <= 0:
                break
            r, _, _ = select.select([self.sock], [], [], rem)
            if not r:
                break
            try:
                chunk = self.sock.recv(65536)
            except BlockingIOError:
                break
            if not chunk:
                break
            cleaned = bytearray()
            i = 0
            n = len(chunk)
            while i < n:
                if chunk[i] == 255 and i + 1 < n:
                    cmd = chunk[i + 1]
                    if cmd in (251, 252, 253, 254) and i + 2 < n:
                        i += 3
                        continue
                    elif cmd == 250:
                        j = i + 2
                        while j + 1 < n and not (chunk[j] == 255 and chunk[j + 1] == 240):
                            j += 1
                        i = j + 2
                        continue
                    i += 2
                    continue
                cleaned.append(chunk[i])
                i += 1
            out.append(cleaned.decode("utf-8", errors="replace"))
            idle_deadline = time.time() + 0.35
        return "".join(out)

    def send(self, cmd, wait=0.7, max_wait=3.0):
        self.sock.sendall((cmd + "\r\n").encode("utf-8"))
        return self.recv_raw(wait=wait, max_wait=max_wait)

    def drain(self, wait=0.3):
        return self.recv_raw(wait=wait, max_wait=wait + 0.3)

    def close(self):
        try:
            self.sock.sendall(b"quit\r\n")
            time.sleep(0.15)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


results = []


def record(section, name, passed, detail=""):
    status = "PASS" if passed else "FAIL"
    results.append((section, name, passed, detail))
    print(f"[{status}] ({section}) {name}: {detail}", flush=True)


def wait_for_combat_end(client, timeout=22.0, spectator=None):
    chunks = []
    spec_chunks = []
    start = time.time()
    while time.time() - start < timeout:
        c = client.recv_raw(wait=0.6, max_wait=1.0)
        if c:
            chunks.append(c)
        if spectator is not None:
            sc = spectator.recv_raw(wait=0.25, max_wait=0.35)
            if sc:
                spec_chunks.append(sc)
        joined = strip_ansi("".join(chunks)).lower()
        if any(
            k in joined
            for k in (
                "is dead!",
                "collapses",
                "you gain",
                "falls dead",
                "has been slain",
                "slain!",
                "you have died",
                "experience",
                "you killed",
                "corpse of",
                "you see no",
                "cannot attack",
            )
        ):
            c2 = client.recv_raw(wait=0.4, max_wait=0.6)
            if c2:
                chunks.append(c2)
            if spectator is not None:
                sc2 = spectator.recv_raw(wait=0.35, max_wait=0.5)
                if sc2:
                    spec_chunks.append(sc2)
            break
    return "".join(chunks), "".join(spec_chunks)


def run_playtest():
    # =========================================================================
    # SECTION A: Character creation, race selection, Unchosen Level 1 combat TTK
    # =========================================================================
    print("\n--- SECTION A: Creation, Race Picker, Unchosen Combat ---", flush=True)
    # Test bots log in as playbot_* only. Typing N here used to create
    # ephemeral accounts with fantasy names (Elowen, Perrin, Linden...).
    ephem = MudClient("playbot_pt_iron")
    ephem.recv_raw(wait=0.8)
    out_n = strip_ansi(ephem.send("playbot_pt_iron", wait=2.2, max_wait=4.5))
    m_name = re.search(r"You become ([A-Za-z0-9_-]+)", out_n)
    temp_name = m_name.group(1) if m_name else "UNKNOWN"
    record(
        "A",
        "Test login uses a playbot_* account",
        temp_name.lower().startswith("playbot_"),
        f"got name={temp_name!r}",
    )
    record(
        "A",
        "Race creation prompt appears on creation (Unchosen, not Ghost)",
        ("choose your race" in out_n.lower() or "starter races" in out_n.lower()) and ("ghost" not in out_n.lower()),
        f"prompt_len={len(out_n)}",
    )

    score_unchosen = strip_ansi(ephem.send("score", wait=0.7))
    record(
        "A",
        "Unchosen race shown in score (not Ghost)",
        ("unchosen" in score_unchosen.lower()) and ("ghost" not in score_unchosen.lower()),
        f"score_race={[l.strip() for l in score_unchosen.splitlines() if 'race' in l.lower() or 'unchosen' in l.lower()][:2]}",
    )

    # Walk north to Cloud Road and fight a starter mob while Unchosen & unarmed
    ephem.send("n", wait=0.8)
    look_cr = strip_ansi(ephem.send("look", wait=0.7))
    target_a = next((c for c in ("rat", "slime", "cat", "dog") if c in look_cr.lower()), "rat")
    k_init = ephem.send(f"kill {target_a}", wait=0.9)
    k_rest, _ = wait_for_combat_end(ephem, timeout=30.0)
    combat_a = strip_ansi(k_init + k_rest)
    hit_lines = [
        l.strip()
        for l in combat_a.splitlines()
        if re.search(r"(you |your ).*(hit|strike|graze|scratch|bruise|nick|punch|swing|miss|whiff|smack|bash|claw|kick|slap)", l, re.I)
    ]
    record(
        "A",
        "Unchosen Lv1 unarmed combat takes multiple rounds (1 swing/round, small hits)",
        len(hit_lines) >= 4,
        f"target={target_a}, player_action_lines={len(hit_lines)}, sample={hit_lines[:3]}",
    )

    r_pick = strip_ansi(ephem.send("race human", wait=0.8))
    r_acc = strip_ansi(ephem.send("accept", wait=0.8))
    record(
        "A",
        "race human + accept succeeds",
        ("human" in (r_pick + r_acc).lower()),
        f"acc_out={r_acc.strip()[:120]!r}",
    )
    ephem.close()

    # =========================================================================
    # SECTION B & F: Named Adventurers, ANSI, Help, Chat, Spectator, Multi-Target, Corpses
    # =========================================================================
    print("\n--- SECTION B, E, F: Kaelen & Bram Live Session ---", flush=True)
    kaelen = MudClient("Kaelen")
    kaelen.recv_raw(wait=0.7)
    kaelen.send("Kaelen", wait=1.2)
    kaelen.send("race human", wait=0.6)
    kaelen.send("accept", wait=0.6)
    kaelen.send("warp", wait=0.7)

    bram = MudClient("Bram")
    bram.recv_raw(wait=0.7)
    bram.send("Bram", wait=1.2)
    bram.send("race troll", wait=0.6)
    bram.send("accept", wait=0.6)
    bram.send("warp", wait=0.7)

    # F1: ANSI colors
    look_ansi_on = kaelen.send("look", wait=0.7)
    has_ansi_default = "\x1b[" in look_ansi_on
    kaelen.send("color off", wait=0.6)
    look_ansi_off = kaelen.send("look", wait=0.7)
    has_ansi_off = "\x1b[" in look_ansi_off
    kaelen.send("color on", wait=0.6)
    look_ansi_restored = kaelen.send("look", wait=0.7)
    has_ansi_restored = "\x1b[" in look_ansi_restored
    record(
        "F",
        "ANSI colors default ON, color off strips, color on restores",
        has_ansi_default and (not has_ansi_off) and has_ansi_restored,
        f"default={has_ansi_default}, off={has_ansi_off}, restored={has_ansi_restored}",
    )

    # F2: ambient off / on
    amb_off = strip_ansi(kaelen.send("ambient off", wait=0.6))
    amb_on = strip_ansi(kaelen.send("ambient on", wait=0.6))
    record(
        "F",
        "ambient off / ambient on toggles cleanly",
        ("disabled" in amb_off.lower() or "off" in amb_off.lower())
        and ("enabled" in amb_on.lower() or "on" in amb_on.lower()),
        f"off={amb_off.strip()!r}, on={amb_on.strip()!r}",
    )

    # F3: smart help
    h_race = strip_ansi(kaelen.send("help how do I pick a race", wait=0.7))
    h_warp = strip_ansi(kaelen.send("help how do I teleport back to the start", wait=0.7))
    record(
        "F",
        "Smart help answers race and teleport questions",
        ("race" in h_race.lower()) and ("warp" in h_warp.lower()),
        f"race_help={h_race.strip()[:70]!r} | warp_help={h_warp.strip()[:70]!r}",
    )

    # F4: chat broadcasts
    bram.drain()
    kaelen.send("chat Testing live multi-adventurer broadcast!", wait=0.7)
    bram_chat = strip_ansi(bram.recv_raw(wait=0.8))
    record(
        "F",
        "chat broadcasts across logged-in players",
        "testing live multi-adventurer broadcast!" in bram_chat.lower(),
        f"bram_saw={bram_chat.strip()[:100]!r}",
    )

    # F5: wield a weapon & no broken plurals
    look_age = strip_ansi(kaelen.send("look", wait=0.7))
    bad_plural = bool(re.search(r"\b(two|three|four|five|six|seven|eight|nine|ten)\s+(a|an)\s+", look_age, re.I))
    kaelen.send("unwield", wait=0.5)
    kaelen.send("get dagger", wait=0.6)
    wield_out = strip_ansi(kaelen.send("wield a weapon", wait=0.7))
    record(
        "F",
        "wield a weapon works and no 'Two a ...' plural artifact",
        ("wield" in wield_out.lower()) and (not bad_plural),
        f"wield={wield_out.strip()[:100]!r}, bad_plural={bad_plural}",
    )

    # Move both north to Cloud Road
    kaelen.send("n", wait=0.8)
    bram.send("n", wait=0.8)
    cr_look = strip_ansi(kaelen.send("look", wait=0.7))
    bad_plural_cr = bool(re.search(r"\b(two|three|four|five|six|seven|eight|nine|ten)\s+(a|an)\s+", cr_look, re.I))
    record("F", "Cloud Road has no broken article plurals", not bad_plural_cr, f"mobs_seen={[l.strip() for l in cr_look.splitlines() if any(w in l.lower() for w in ('rat','slime','cat','dog'))][:4]}")

    # B1: Spectator combat - Kaelen kills a mob while Bram watches
    spec_target = next((c for c in ("rat", "slime", "cat", "dog") if c in cr_look.lower()), "rat")
    bram.drain()
    k_kill = kaelen.send(f"kill {spec_target}", wait=0.8)
    k_comb, b_spec = wait_for_combat_end(kaelen, timeout=22.0, spectator=bram)
    b_spec_clean = strip_ansi(b_spec)
    record(
        "B",
        "Spectator Bram sees Kaelen's live third-person combat rounds",
        ("kaelen" in b_spec_clean.lower()) and (len(b_spec_clean.splitlines()) >= 2),
        f"target={spec_target}, spec_lines={len(b_spec_clean.splitlines())}, sample={b_spec_clean.strip()[:180]!r}",
    )

    # E1: Corpse ecosystem - Human Kaelen refused, Troll Bram succeeds!
    k_eat = strip_ansi(kaelen.send("eat corpse", wait=0.7))
    record(
        "E",
        "Human Kaelen is cleanly refused eat corpse",
        ("no corpse" not in k_eat.lower()) and any(w in k_eat.lower() for w in ("cannot", "can't", "stomach", "refuse", "not", "troll", "orc", "gnoll", "human", "only", "turn")),
        f"k_eat={k_eat.strip()[:120]!r}",
    )
    b_eat = strip_ansi(bram.send("eat corpse", wait=0.8))
    record(
        "E",
        "Troll Bram succeeds eat corpse (restores vitals / spills loot)",
        ("no corpse" not in b_eat.lower()) and any(w in b_eat.lower() for w in ("devour", "eat", "feast", "chew", "tear", "hp", "restore", "spills", "gnaw", "crunch")),
        f"b_eat={b_eat.strip()[:140]!r}",
    )

    # E2: Socials nudge and kick
    bram.drain()
    k_nudge = strip_ansi(kaelen.send("nudge bram", wait=0.7))
    b_saw_nudge = strip_ansi(bram.recv_raw(wait=0.6))
    k_kick = strip_ansi(kaelen.send("kick bram", wait=0.7))
    b_saw_kick = strip_ansi(bram.recv_raw(wait=0.6))
    record(
        "E",
        "nudge and kick socials work cleanly",
        ("nudge" in k_nudge.lower() and "nudge" in b_saw_nudge.lower())
        and ("kick" in k_kick.lower() and "kick" in b_saw_kick.lower()),
        f"nudge={k_nudge.strip()[:60]!r} | kick={k_kick.strip()[:60]!r}",
    )

    # B2: Multi-target kill on two mobs actually present in room
    cr_look2 = strip_ansi(kaelen.send("look", wait=0.7))
    present_mobs = [c for c in ("slime", "rat", "cat", "dog") if c in cr_look2.lower()]
    if len(present_mobs) >= 2:
        t1, t2 = present_mobs[0], present_mobs[1]
    else:
        t1, t2 = "slime", "rat"
    k_m1 = kaelen.send(f"kill {t1} and {t2}", wait=0.8)
    k_m2, _ = wait_for_combat_end(kaelen, timeout=20.0)
    k_m3, _ = wait_for_combat_end(kaelen, timeout=20.0)
    multi_text = strip_ansi(k_m1 + k_m2 + k_m3)
    record(
        "B",
        f"Multi-target kill ('kill {t1} and {t2}') engages and chains cleanly",
        ("you see no" not in multi_text.lower()) and (t1 in multi_text.lower()) and (t2 in multi_text.lower() or "queue" in multi_text.lower()),
        f"present={present_mobs}, snippet={multi_text.strip()[:160]!r}",
    )

    # E3: dig grave / bury corpse on the fresh corpse just dropped
    dig_out = strip_ansi(kaelen.send("dig grave", wait=0.7))
    bury_out = ""
    if "no corpse" in dig_out.lower() or "unknown" in dig_out.lower():
        bury_out = strip_ansi(kaelen.send("bury corpse", wait=0.7))
    comb_grave = (dig_out + " " + bury_out).strip()
    record(
        "E",
        "dig grave / bury corpse buries a real corpse cleanly",
        ("no corpse" not in comb_grave.lower()) and any(w in comb_grave.lower() for w in ("grave", "bury", "buried", "earth", "rest", "peace", "mound")),
        f"out={comb_grave[:140]!r}",
    )

    # B3: bloodburn (bb)
    bb_out = strip_ansi(kaelen.send("bb", wait=0.7))
    record(
        "B",
        "bloodburn (bb) responds cleanly (activates or reports Blood Bar %)",
        any(w in bb_out.lower() for w in ("blood", "burn", "bar", "ignite", "surge", "fury", "bloodburn")),
        f"bb={bb_out.strip()[:120]!r}",
    )

    # F6: warp, xpwho, summary
    kaelen.send("e", wait=0.6)
    warp_out = strip_ansi(kaelen.send("warp", wait=0.8))
    xpwho_out = strip_ansi(kaelen.send("xpwho", wait=0.7))
    summary_out = strip_ansi(kaelen.send("summary", wait=0.7))
    record(
        "F",
        "warp teleports back to Adventurer Guild Entrance",
        "adventurer guild entrance" in warp_out.lower(),
        f"warp={warp_out.strip()[:90]!r}",
    )
    record(
        "F",
        "xpwho and summary return live data",
        ("kaelen" in xpwho_out.lower() or "level" in xpwho_out.lower()) and (len(summary_out.strip()) > 15),
        f"xpwho_len={len(xpwho_out.strip())}, summary_len={len(summary_out.strip())}",
    )

    # =========================================================================
    # SECTION C & E (Paladin): Lyra levels to Lv 3 via combat + advance, joins Paladin, purifies corpse
    # =========================================================================
    print("\n--- SECTION C & E (Paladin): Lyra Leveling, Join Guild, Purify Corpse ---", flush=True)
    lyra = MudClient("Lyra")
    lyra.recv_raw(wait=0.7)
    lyra.send("Lyra", wait=1.2)
    lyra.send("race human", wait=0.6)
    lyra.send("accept", wait=0.6)
    lyra.send("warp", wait=0.7)
    lyra.send("get sword", wait=0.5)
    lyra.send("wield a weapon", wait=0.5)

    def get_lyra_level():
        sc = strip_ansi(lyra.send("score", wait=0.6))
        m = re.search(r"Level[:\s]+(\d+)", sc, re.I)
        return int(m.group(1)) if m else 1

    lyra_lvl = get_lyra_level()
    # Fight mobs on Cloud Road and west (#193) until Lyra can advance to Level 3
    lyra.send("n", wait=0.7)  # Cloud Road
    kills_l = 0
    for attempt in range(12):
        if lyra_lvl >= 3:
            break
        look_l = strip_ansi(lyra.send("look", wait=0.5))
        mob_t = next((c for c in ("rat", "slime", "cat", "dog", "goblin", "brigand", "urchin") if c in look_l.lower()), None)
        if not mob_t:
            # Step west to Intersection of Gossamer and Cloud for evolved Lv 2+ mobs!
            lyra.send("w", wait=0.6)
            look_l = strip_ansi(lyra.send("look", wait=0.5))
            mob_t = next((c for c in ("rat", "goblin", "brigand", "dog", "cat", "slime") if c in look_l.lower()), None)
        if not mob_t:
            lyra.send("warp", wait=0.6)
            lyra.send("n", wait=0.6)
            time.sleep(2.0)
            continue
        lyra.send(f"kill {mob_t}", wait=0.6)
        oc, _ = wait_for_combat_end(lyra, timeout=20.0)
        if any(w in strip_ansi(oc).lower() for w in ("experience", "slain", "dead", "killed", "you gain", "corpse")):
            kills_l += 1
        # Check if we can advance every 3 kills
        if kills_l > 0 and kills_l % 3 == 0:
            lyra.send("warp", wait=0.6)
            lyra.send("e", wait=0.6)
            lyra.send("advance", wait=0.7)
            lyra.send("advance", wait=0.7)
            lyra_lvl = get_lyra_level()
            if lyra_lvl < 3:
                lyra.send("w", wait=0.5)
                lyra.send("n", wait=0.6)

    if lyra_lvl < 3:
        lyra.send("warp", wait=0.6)
        lyra.send("e", wait=0.6)
        lyra.send("advance", wait=0.7)
        lyra.send("advance", wait=0.7)
        lyra_lvl = get_lyra_level()

    record(
        "C",
        "Lyra levels up to Level 3+ through real combat + advance with Achman",
        lyra_lvl >= 3,
        f"kills={kills_l}, lyra_lvl={lyra_lvl}",
    )

    # Enter Paladin Guild Hall
    lyra.send("warp", wait=0.6)
    lyra.send("sw", wait=0.7)
    pal_enter = strip_ansi(lyra.send("paladin", wait=0.8))
    pal_title_count = pal_enter.lower().count("paladin guild hall")
    record(
        "E",
        "Entering Paladin Guild Hall has NO double room print and shows Ser Aldric Vance",
        pal_title_count == 1 and "ser aldric vance" in pal_enter.lower(),
        f"title_count={pal_title_count}, has_aldric={'ser aldric vance' in pal_enter.lower()}",
    )

    la_aldric = strip_ansi(lyra.send("la aldric", wait=0.7))
    record(
        "E",
        "la aldric shows custom description",
        len(la_aldric.strip()) > 30 and "aldric" in la_aldric.lower(),
        f"la_aldric={la_aldric.strip()[:100]!r}",
    )

    join_out = strip_ansi(lyra.send("join guild", wait=0.8))
    has_forbidden_ach = any(bad in join_out for bad in ("*****", "President Halden", "Form 44-B", "Illium"))
    record(
        "E",
        "join guild in Paladin Hall grants compact Sovereign notice (no *****, no Bureaucrat/Form 44-B/Illium)",
        ("paladin" in join_out.lower()) and ("achievement" in join_out.lower() or "sovereign" in join_out.lower() or "decree" in join_out.lower()) and (not has_forbidden_ach),
        f"join_out={join_out.strip()[:200]!r}",
    )

    ach_read = strip_ansi(lyra.send("achievements read 1", wait=0.7))
    record(
        "E",
        "achievements read 1 displays Sovereign decree",
        len(ach_read.strip()) > 40 and ("royal decree" in ach_read.lower() or "sovereign" in ach_read.lower()),
        f"ach_read={ach_read.strip()[:120]!r}",
    )

    # Return to Cloud Road, kill a mob, and purify/burn corpse
    lyra.send("portal", wait=0.6)
    lyra.send("ne", wait=0.6)
    lyra.send("n", wait=0.7)
    look_cr_l = strip_ansi(lyra.send("look", wait=0.6))
    if "corpse" not in look_cr_l.lower():
        mob_t = next((c for c in ("rat", "slime", "cat", "dog") if c in look_cr_l.lower()), "rat")
        lyra.send(f"kill {mob_t}", wait=0.6)
        wait_for_combat_end(lyra, timeout=20.0)
    purify_out = strip_ansi(lyra.send("use purify corpse", wait=0.8))
    if "fervor" not in purify_out.lower() and "pyre" not in purify_out.lower():
        purify_out += " | " + strip_ansi(lyra.send("burn corpse", wait=0.8))
    record(
        "E",
        "Paladin use purify corpse / burn corpse grants Righteous Fervor",
        ("no corpse" not in purify_out.lower()) and any(w in purify_out.lower() for w in ("fervor", "pyre", "righteous", "cleanse", "silver flame", "blessed")),
        f"purify={purify_out.strip()[:160]!r}",
    )

    for cl in (kaelen, bram, lyra):
        cl.close()

    # =========================================================================
    # SECTION C2 & D: Verify Darwinism Lv 2->3->4+ XP/Gold Scaling & Wandering Lines
    # =========================================================================
    print("\n--- SECTION C2 & D: Darwinism Scaling & Wandering Verification ---", flush=True)
    import os, sys, django, evennia
    if os.getcwd() not in sys.path:
        sys.path.insert(0, os.getcwd())
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.conf.settings")
    django.setup()
    evennia._init()
    from evennia.objects.models import ObjectDB
    from world import monsters as M

    cr = ObjectDB.objects.get(id=308)
    cr_mobs = [o for o in cr.contents if getattr(o.db, "is_monster", False)]
    has_fresh_lv1 = any(int(o.db.level or 1) == 1 for o in cr_mobs)
    record(
        "C",
        "Cloud Road stays stocked with fresh Level 1 starter mobs",
        has_fresh_lv1,
        f"cloud_road_mobs={[(o.key, o.db.level) for o in cr_mobs]}",
    )

    roster = {s["id"]: s for s in M.load_roster()["monsters"]}
    rat_spec = roster["sewer_rat"]
    s1 = M.scaled_stats(rat_spec, 0)
    s2 = M.scaled_stats(rat_spec, 1)
    s3 = M.scaled_stats(rat_spec, 2)
    s4 = M.scaled_stats(rat_spec, 3)
    c1 = M.coin_drops_for_level(1)
    c3 = M.coin_drops_for_level(3)
    c5 = M.coin_drops_for_level(5)
    # Check live evolved slots & adjacent monsters
    scr, slots = M.get_slots()
    adj_evolved = [
        (m.key, int(m.db.level or 1), m.tier_name(), m.location.key)
        for m in M.living_monsters()
        if m.location and m.location.id != 308 and int(m.db.level or 1) >= 2
        and m.location.db.illium_id in ("I_12_30", "I_12_36", "S_11_30", "S_13_36", "S_12_31")
    ]
    xp_scales = s1["xp"] < s2["xp"] < s3["xp"] < s4["xp"]
    val = lambda t: t[0] + t[1] * 10 + t[2] * 100
    gold_scales = val(c1) < val(c3) < val(c5)
    max_adj_lvl = max((x[1] for x in adj_evolved), default=1)
    record(
        "C",
        "Darwinism rebirths scale Lv 1->2->3->4+ with higher XP & gold in nearby rooms",
        xp_scales and gold_scales and max_adj_lvl >= 3,
        f"xp={[s1['xp'], s2['xp'], s3['xp'], s4['xp']]}, coins_b/s/g={[c1, c3, c5]}, max_nearby_lvl={max_adj_lvl}, nearby={adj_evolved[:4]}",
    )

    # Section D: Stationary vs wandering & short movement lines
    from types import SimpleNamespace
    def _mk(mid, short):
        return SimpleNamespace(key=short, db=SimpleNamespace(is_monster=True, monster_id=mid, short_name=short, city_guard=False, stationary=False, wanders=False))
    stat_ok = (not M.is_wandering_monster(_mk("sewer_rat", "sewer rat"))) and (not M.is_wandering_monster(_mk("guild_yard_slime", "pale gutter slime")))
    wand_ok = all(M.is_wandering_monster(_mk(m, s)) for m, s in (("alley_tom", "lean alley cat"), ("stray_mongrel", "stray mongrel"), ("street_dog", "scruffy street dog"), ("cobble_goblin", "cobble goblin")))
    # Check movement line format directly in source
    import inspect
    wsrc = inspect.getsource(M.wander_monster)
    lines_ok = ("leaves %s." in wsrc) and ("arrives from the %s." in wsrc)
    record(
        "D",
        "Rats/slimes stay stationary while cats/dogs/mongrels/goblins wander with short movement lines",
        stat_ok and wand_ok and lines_ok,
        f"stationary_ok={stat_ok}, wandering_ok={wand_ok}, short_lines_ok={lines_ok}",
    )

    passed = sum(1 for _, _, p, _ in results if p)
    failed = sum(1 for _, _, p, _ in results if not p)
    print(f"\n=== LIVE PLAYTEST SUMMARY: {passed} PASSED, {failed} FAILED ===", flush=True)
    for sec, name, p, detail in results:
        if not p:
            print(f"  FAIL [{sec}] {name}: {detail}", flush=True)


if __name__ == "__main__":
    run_playtest()
