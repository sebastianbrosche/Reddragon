"""
Dungeon Crawler Carl inspired Blood Bar for HOLM.

Every kill charges a character's Blood Bar from 0% to 100%. Once charged to at
least 50%, the player can type 'bloodburn' (or 'unleash') in combat to drain
the Blood Bar into a devastating critical strike accompanied by snarky Dungeon
Master commentary.
"""

import random

BLOOD_PER_KILL = 20
BLOOD_BOSS_KILL = 40
MIN_BURN_PCT = 50


def ensure_blood(char):
    if char.db.blood_bar is None:
        char.db.blood_bar = 0
    return int(char.db.blood_bar)


def blood_pct(char):
    return max(0, min(100, ensure_blood(char)))


def blood_label(char):
    pct = blood_pct(char)
    if pct >= 100:
        return "%d%% [READY]" % pct
    if pct >= MIN_BURN_PCT:
        return "%d%% [BURNABLE]" % pct
    return "%d%%" % pct


def add_blood_on_kill(char, target=None):
    """Charge the character's Blood Bar on a kill."""
    cur = blood_pct(char)
    gain = BLOOD_PER_KILL
    if target is not None:
        lvl = int(getattr(target.db, "level", 1) or 1)
        if lvl >= 10 or getattr(target.db, "is_sovereign_boss", False) or getattr(target.db, "is_divine_avatar", False):
            gain = BLOOD_BOSS_KILL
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
        char.msg("|R[BLOOD BAR 100%%]|n Your Blood Bar boils over! Type |wbloodburn|n in combat to unleash a massive critical strike!")
    elif new_val >= MIN_BURN_PCT and cur < MIN_BURN_PCT:
        char.msg("|r[BLOOD BAR %d%%]|n Enough crimson hums in your veins to trigger |wbloodburn|n." % new_val)
    return new_val


def _dm_bloodburn_quip(char, target_name, dmg):
    try:
        from world import dm_persona
        slug = dm_persona.active_slug()
    except Exception:
        slug = "butcher"
    quips = {
        "butcher": "The Butcher applauds with wet palms: 'Now THAT is how you spend %d points of crimson!'" % dmg,
        "starseed": "The Starseed winces over her tea: 'Your Blood Bar just ruined the feng shui of the whole street.'",
        "bureaucrat": "The Bureaucrat sighs and stamps a red slip: 'Excessive Force Voucher redeemed for %d damage.'" % dmg,
        "jester": "The Jester hoots wildly: 'Kaboom! Look at %s fold like a cheap camp-stool!'" % target_name,
        "astronomer": "The Astronomer notes calmly: 'A brief crimson flare beneath indifferent stars.'",
        "warlord": "The Warlord nods once: 'Proper violence. Do it again.'",
        "gossip": "The Gossip gasps with delight: 'Oh, wait until the Fiery Flagon hears what you just did to %s!'" % target_name,
    }
    return quips.get(slug, quips["butcher"])


def execute_bloodburn(char):
    """Drain the Blood Bar in combat to unleash a massive critical strike."""
    from world import combat

    pct = blood_pct(char)
    if pct < MIN_BURN_PCT:
        return False, "Your Blood Bar is only at %d%%. Slay more foes to reach at least %d%% before unleashing bloodburn." % (
            pct, MIN_BURN_PCT)

    target = char.ndb.combat_target
    if target is None or not combat.is_monster(target) or target.location != char.location:
        return False, "You must be locked in combat with a foe to burn your Blood Bar."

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
    # 50% bar -> 2.5x, 100% bar -> 4.0x massive crit!
    mult = 1.0 + (pct / 100.0) * 3.0
    try:
        from world import dm_persona
        mult *= dm_persona.crit_damage_mult()
    except Exception:
        pass
    dmg = max(5, int(round(base * mult)))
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

    quip = _dm_bloodburn_quip(char, target.tier_name(), dmg)
    msg = (
        "|R*** BLOOD BURN (%d%%) ***|n\n"
        "You ignite your Blood Bar and tear into %s for |Y%d CRITICAL DAMAGE|n!\n"
        "|y%s|n" % (pct, target.tier_name(), dmg, quip)
    )
    char.msg(msg)
    if char.location:
        char.location.msg_contents(
            "%s unleashes a blazing Blood Burn against %s for %d damage!" % (char.key, target.tier_name(), dmg),
            exclude=[char],
        )

    if int(target.db.hp) <= 0:
        combat.monster_died(char, target)
    return True, ""
