"""
Dungeon Crawler Carl inspired Blood Bar for HOLM.

Every kill charges a character's Blood Bar from 0% to 100%. Once charged to
100%, the player can type 'bloodburn' (or 'unleash') in combat to drain
the Blood Bar into a devastating critical strike.
"""

import random

BLOOD_PER_KILL = 20
BLOOD_BOSS_KILL = 40
MIN_BURN_PCT = 100

BLOOD_BAR_RACES = frozenset({
    "vampire", "troll", "minotaur", "giant", "cromagnon",
    "grorrark", "gargoyle", "ogier", "gnoll", "lizardman",
})

RACE_BLOOD_ATTACKS = {
    "vampire": ("CRIMSON DRAIN", "sink your fangs into {target} in a {atk} for |Y{dmg} DAMAGE|n, drinking back {heal} HP!", 0.25),
    "troll": ("RENDING MAUL", "erupt into a {atk}, tearing through {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "minotaur": ("GORE CHARGE", "lower your horns in a {atk}, slamming {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "giant": ("EARTHSHAKER SLAM", "bring down an {atk}, crushing {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "cromagnon": ("PRIMAL CLEAVE", "roar into a {atk}, smashing {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "grorrark": ("WARLORD RAMPAGE", "unleash a {atk}, battering {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "gargoyle": ("STONEFALL DIVE", "crash down in a {atk}, shattering {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "ogier": ("TITAN BREAKER", "swing a thunderous {atk}, wrecking {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "gnoll": ("FRENZY BITE", "snap into a {atk}, savaging {target} for |Y{dmg} DAMAGE|n!", 0.0),
    "lizardman": ("SCALE-RIPPER THRASH", "whip into a {atk}, mauling {target} for |Y{dmg} DAMAGE|n!", 0.0),
}


def has_blood_bar(char):
    """Only strong fighter bloodlines (Vampire, Troll, etc.) wield the Blood Bar."""
    if char is None or not hasattr(char, "db"):
        return False
    race = str(getattr(char.db, "race", "") or "").strip().lower()
    return race in BLOOD_BAR_RACES


def ensure_blood(char):
    if char.db.blood_bar is None:
        char.db.blood_bar = 0
    return int(char.db.blood_bar)


def blood_pct(char):
    return max(0, min(100, ensure_blood(char)))


def blood_label(char):
    if not has_blood_bar(char):
        return "None"
    pct = blood_pct(char)
    if pct >= 100:
        return "%d%% [READY]" % pct
    if pct >= MIN_BURN_PCT:
        return "%d%% [BURNABLE]" % pct
    return "%d%%" % pct


def even_kills_to_fill(player_level):
    """Even-level kills to fill the bar (Sebastian 29 Dec 20:37).

    About 5 kills from level 1 to 10, then half a kill more per level:
    10 at level 20, 15 at level 30, 25 at level 50.
    """
    lvl = max(1, int(player_level or 1))
    return 5.0 if lvl <= 10 else 5.0 + 0.5 * (lvl - 10)


def blood_gain(char, target=None):
    """Blood for one kill: bigger monsters fill more, small ones barely move it."""
    plvl = max(1, int(getattr(char.db, "level", 1) or 1))
    base = 100.0 / even_kills_to_fill(plvl)
    if target is None:
        return max(1, int(round(base)))
    mlvl = max(1, int(getattr(target.db, "level", 1) or 1))
    rel = max(0.15, min(3.0, float(mlvl) / plvl))
    gain = base * rel
    if getattr(target.db, "is_sovereign_boss", False) or getattr(target.db, "is_divine_avatar", False):
        gain *= 2
    return max(1, int(round(gain)))


def add_blood_on_kill(char, target=None):
    """Charge the character's Blood Bar on a kill (eligible fighter races only)."""
    if not has_blood_bar(char):
        return 0
    cur = blood_pct(char)
    gain = blood_gain(char, target)
    try:
        from world import throne
        if throne.active_backlash() == "blood_famine":
            gain = int(round(gain * 1.5))
    except Exception:
        pass
    try:
        from world import world_events
        if world_events.blood_moon_active():
            gain = int(round(gain * world_events.blood_mult()))
    except Exception:
        pass
    new_val = min(100, cur + gain)
    char.db.blood_bar = new_val
    if new_val >= 100 and cur < 100:
        char.msg("|R[BLOOD BAR 100%]|n Your Blood Bar boils over! Type |wboom|n to unleash your fury.")
    return new_val


def execute_bloodburn(char):
    """Drain the Blood Bar in combat to unleash a massive race-specific critical strike."""
    from world import combat

    if not has_blood_bar(char):
        return False, "Your race does not carry a Blood Bar. Only primal fighter bloodlines like Vampire and Troll wield it."
    pct = blood_pct(char)
    if pct < MIN_BURN_PCT:
        return False, "Your Blood Bar is only at %d%%. It must be full (100%%) to use." % pct

    target = char.ndb.combat_target
    if target is None or not combat.is_monster(target) or target.location != char.location:
        return False, "You must be locked in combat with a foe to burn your Blood Bar."
    if int(getattr(target.db, "hp", 0) or 0) <= 0:
        return False, "Your foe is already dead."

    # L80+ tuned Blood Burn skill takes precedence when configured.
    try:
        from world import combat_control

        tuned_res = combat_control.trigger_tuned_blood_burn(char, target, auto=False)
        if tuned_res.get("fired"):
            if tuned_res.get("lines"):
                char.msg("\n".join(tuned_res["lines"]))
            if char.location and tuned_res.get("room_lines"):
                char.location.msg_contents("\n".join(tuned_res["room_lines"]), exclude=[char])
            return True, ""
    except Exception:
        pass

    # Check divine avatar invulnerability before dealing damage!
    try:
        from world import pantheon
        if pantheon.is_invulnerable_avatar(target):
            char.db.blood_bar = 0
            return True, (
                "|RYou burn %d%% of your Blood Bar in a roaring crimson arc, yet %s is an "
                "IMMORTAL GOD! The blow parts harmlessly around divine flesh. You need a "
                "God-Bane Relic (godbane) to strip its immortality first!|n"
                % (pct, target.tier_name())
            )
    except Exception:
        pass

    low, high = combat.player_damage_range(char)
    base = random.randint(max(low, 2), max(high, 4))
    # 100% bar -> 5.5x devastating race finisher!
    mult = 1.0 + (pct / 100.0) * 4.5
    try:
        from world import dm_persona
        mult *= dm_persona.crit_damage_mult()
    except Exception:
        pass
    dmg = max(8, int(round(base * mult)))
    _lvl = max(1, int(getattr(char.db, "level", 1) or 1))
    dmg = min(dmg, max(12, 5 * _lvl))
    char.db.blood_bar = 0
    target.db.hp = int(target.db.hp) - dmg
    try:
        from world import player_stats

        player_stats.record_crit(char, target)
    except Exception:
        pass

    best = int(char.db.best_hit or 0)
    if dmg > best:
        char.db.best_hit = dmg

    race_key = str(getattr(char.db, "race", "") or "").strip().lower()
    atk_name, tmpl, leech = RACE_BLOOD_ATTACKS.get(
        race_key, ("BLOOD BURN", "ignite your Blood Bar and tear into {target} for |Y{dmg} DAMAGE|n!", 0.0)
    )
    heal_amt = 0
    if leech > 0:
        heal_amt = max(1, int(round(dmg * leech)))
        mx_hp = int(getattr(char.db, "max_hp", 60) or 60)
        char.db.hp = min(mx_hp, int(getattr(char.db, "hp", 0) or 0) + heal_amt)
    msg = (
        "|R*** %s (%d%%) ***|n\nYou %s"
        % (atk_name, pct, tmpl.format(target=target.tier_name(), atk=atk_name, dmg=dmg, heal=heal_amt))
    )
    from world import combat_prose
    roach = combat_prose.is_stompable_roach(target)
    if roach:
        msg = combat_prose.format_roach_stomp_hit(target, dmg, combat.settings(char))
    char.msg(msg)
    if char.location and roach:
        char.location.msg_contents("%s stomps on the cockroach." % char.key, exclude=[char])
    elif char.location:
        char.location.msg_contents(
            "%s unleashes a blazing Blood Bar against %s for %d damage!" % (char.key, target.tier_name(), dmg),
            exclude=[char],
        )

    if int(target.db.hp) <= 0:
        combat.monster_died(char, target)
    return True, ""
