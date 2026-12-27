"""
Snarky System AI achievements for HOLM ("NEW ACHIEVEMENT!").

Inspired by Dungeon Crawler Carl: a sadistic, sarcastic System AI that mocks
bad plays and grudgingly rewards absurd feats.

Three lifespans (approved by Sebastian):
  1. Reboot       keyed to the current reboot_id, expires when the reboot rotates.
  2. Incarnation  bound to the current race and guild, cleared on reincarnate.
  3. Legendary    permanent, survives reboots and reincarnations. At most two
                  Legendary Boons can be equipped at a time.

Every hook is wrapped so an achievement bug can never break combat, casting,
race rolling or prestige.
"""

import time

LEGENDARY_SLOTS = 2

BEAST_WORDS = (
    "rat", "hound", "dog", "beetle", "ferret", "magpie", "tom", "cat", "weasel", "crab",
    "pigeon", "piglet", "boar", "jackal", "mongrel", "wolf", "werewolf", "bear", "spider",
    "snake", "bat", "crow", "fox", "toad", "frog", "lizard", "vermin", "beast",
)

# lifespan: reboot | incarnation | legendary
ACHIEVEMENTS = {
    # ---------------------------------------------------------- reboot
    "certified_rat_chow": {
        "name": "Certified Rat Chow",
        "lifespan": "reboot",
        "how": "Die twice in a row to the same low-level monster.",
        "boon": "+15% damage against beasts and vermin",
        "lines": [
            "Twice. You died to {foe} TWICE. In a row.",
            "The System has watched toddlers with soup spoons show more tactical discipline.",
            "Fine. Have a grudge. It is the only weapon you seem able to hold onto.",
        ],
    },
    "first_blood_of_the_reboot": {
        "name": "First Blood of the Reboot",
        "lifespan": "reboot",
        "how": "Be the first to kill a monster in this reboot.",
        "boon": "bragging rights, broadcast to the whole realm",
        "lines": [
            "The world has barely finished putting itself back together, and you have already",
            "murdered something. Congratulations, {name}. Somewhere a very small creature",
            "had plans for today.",
        ],
    },
    "fistfight_with_destiny": {
        "name": "Fistfight With Destiny",
        "lifespan": "reboot",
        "how": "Kill a monster with no weapon wielded.",
        "boon": "+10% unarmed damage",
        "lines": [
            "You killed {foe} with your bare hands. No blade, no staff, no shame.",
            "The System is not impressed. The System is, however, taking notes.",
        ],
    },
    "cursed_by_the_dice": {
        "name": "Cursed by the Dice",
        "lifespan": "reboot",
        "how": "Roll stats averaging below -15% overall.",
        "boon": "+2% critical hit chance (pity, mostly)",
        "lines": [
            "Oh dear. The dice looked at you, looked at each other, and agreed.",
            "That roll was not unlucky. That roll was personal.",
            "Here, have a sliver of luck. You clearly cannot be trusted to find your own.",
        ],
    },
    "tactical_cowardice": {
        "name": "Tactical Cowardice",
        "lifespan": "reboot",
        "how": "Flee from a Level 1 monster.",
        "boon": "+5% dodge chance",
        "lines": [
            "You ran away from {foe}. A Level 1 monster. The System is adding this",
            "to your permanent record, well, your record until the next reboot.",
            "On the bright side, nobody dodges quite like someone who is already leaving.",
        ],
    },
    # ---------------------------------------------------------- incarnation
    "freak_of_nature": {
        "name": "Freak of Nature",
        "lifespan": "incarnation",
        "how": "Accept a race roll with one stat at least +35% above the race baseline.",
        "boon": "a title for this race and guild",
        "lines": [
            "One of your stats came out at {stat}. That is not a body, that is a clerical error.",
            "Enjoy it while this incarnation lasts. The System will be watching for abuse.",
        ],
    },
    "oathbound": {
        "name": "Oathbound",
        "lifespan": "incarnation",
        "how": "Join any guild in the Hall of Guild Masters.",
        "boon": "a title for this race and guild",
        "lines": [
            "You swore an oath to {guild}. The guild masters smiled politely.",
            "They have seen thousands swear the same oath. Most of them are compost now.",
        ],
    },
    "moon_touched": {
        "name": "Moon-Touched",
        "lifespan": "incarnation",
        "how": "Cast a Cosmologist or Druid spell while the three-moon sky boosts it.",
        "boon": "a title for this race and guild",
        "lines": [
            "The moons leaned down and lent you their light. Do not let it go to your head.",
            "They do this for everyone with the right guild badge. You are not special.",
            "You are, however, briefly luminous.",
        ],
    },
    # ---------------------------------------------------------- legendary
    "vermin_nemesis": {
        "name": "Vermin Nemesis",
        "lifespan": "legendary",
        "how": "Slay 10 or more monsters in one life without dying.",
        "boon": "+5% damage against beasts and vermin",
        "lines": [
            "Ten monsters dead and you still breathing. The rats of Illium now whisper",
            "your name in the sewers, and they do not whisper it kindly.",
        ],
    },
    "eclipse_walker": {
        "name": "Eclipse Walker",
        "lifespan": "legendary",
        "how": "Cast a spell or win a fight during a solar or lunar eclipse.",
        "boon": "+5% spell power",
        "lines": [
            "The sky went dark and you kept going. Most mortals use an eclipse as an excuse",
            "to hide under a table. The System respects the lack of survival instinct.",
        ],
    },
    "pied_piper": {
        "name": "Pied Piper",
        "lifespan": "reboot",
        "how": "Exterminate every living rat in the city of Illium.",
        "boon": "+10% damage against vermin and stray cats",
        "lines": [
            "Every last rat in Illium is dead. Congratulations, you have broken a",
            "centuries-old food chain before lunch. Listen closely: that yowling in the",
            "alleys is the sound of very hungry stray cats learning your scent.",
        ],
    },
    "hound_friend": {
        "name": "Hound-Friend",
        "lifespan": "reboot",
        "how": "Feed a street dog until it bonds with you as a loyal reboot companion.",
        "boon": "+5% dodge chance while your street dog trots beside you",
        "lines": [
            "You bought the undying devotion of a scruffy street dog with damp butcher",
            "scraps. Half of Illium sees it trotting at your heels now. Disgustingly wholesome.",
        ],
    },
    "master_pied_piper": {
        "name": "Master Pied Piper",
        "lifespan": "legendary",
        "how": "Complete the Pied Piper city rat wipeout across 3 separate reboots.",
        "boon": "+8% damage against beasts and vermin",
        "lines": [
            "Three reboots, three rat extinctions. The sewers of Illium speak your name",
            "as a cautionary tale. The System salutes your commitment to ecological ruin.",
        ],
    },
    "one_percent_club": {
        "name": "The One Percent Club",
        "lifespan": "reboot",
        "rarity": "rare",
        "how": "Flee a fight with less than 1% HP (or 1 HP) remaining.",
        "boon": "+12% dodge chance (rare brinkmanship reward)",
        "lines": [
            "You fled from {foe} with practically nothing left between your ribs and the floor.",
            "That was not bravery. That was a statistical miracle wearing muddy boots.",
        ],
    },
    "twenty_fold_martyr": {
        "name": "Twenty-Fold Martyr",
        "lifespan": "reboot",
        "rarity": "rare",
        "how": "Die 20 times in a single reboot.",
        "boon": "+15% damage against all foes out of sheer stubbornness (rare reward)",
        "lines": [
            "Twenty deaths in one reboot. The Adventurer Guild floor now has a dent shaped",
            "like your face. At this point the System is paying you just to stop filing resurrection forms.",
        ],
    },
    "form_44b_compliant": {
        "name": "Form 44-B Compliant",
        "lifespan": "reboot",
        "rarity": "rare",
        "how": "Slay a foe while The Bureaucrat holds the throne with a tidy pack (5 or fewer items).",
        "boon": "+15% coin drops (rare by-the-book reward)",
        "lines": [
            "Five items or fewer, cleanly stowed, no loose pocket lint. The Bureaucrat actually",
            "wiped away a tiny ink-stained tear. Your paperwork is immaculate.",
        ],
    },
    "regicide": {
        "name": "Regicide",
        "lifespan": "legendary",
        "rarity": "legendary",
        "how": "Slay the sitting Sovereign Monarch in the Sovereign Throne Room.",
        "boon": "+10% damage against all foes (permanent Legendary Boon)",
        "lines": [
            "You marched up the Citadel stairs and killed {foe} right on the Sovereign Throne.",
            "The Ascendancy Games were supposed to be OUR show, {name}, not yours.",
            "Enjoy the crown of ashes and the backlash you just dumped on Illium.",
        ],
    },
    "godslayer": {
        "name": "Godslayer",
        "lifespan": "legendary",
        "rarity": "legendary",
        "how": "Strip a manifesting God Avatar's immortality with God-Bane and slay it.",
        "boon": "+8% critical hit chance against bosses and immortals",
        "lines": [
            "You shattered the immortality of {foe} and left a deity bleeding on the flagstones.",
            "The Cathedral clergy are fainting in rows. The Dungeon Master is taking furious notes.",
        ],
    },
    "true_ascendant": {
        "name": "True Ascendant",
        "lifespan": "legendary",
        "how": "Complete a True Prestige.",
        "boon": "+3% experience from kills",
        "lines": [
            "You gave up everything and kept one thing. That is either enlightenment",
            "or a very expensive mistake. The System will wait and see which.",
        ],
    },
}

LIFESPAN_LABEL = {
    "reboot": "Reboot",
    "incarnation": "Incarnation",
    "legendary": "Legendary",
}


# ------------------------------------------------------------ helpers
def _log_error():
    try:
        from evennia.utils import logger
        logger.log_trace()
    except Exception:
        pass


def slugify(text):
    return "_".join((text or "").strip().lower().replace("-", " ").split())


def find_achievement(text):
    want = slugify(text)
    if not want:
        return None
    if want in ACHIEVEMENTS:
        return want
    for slug, spec in ACHIEVEMENTS.items():
        if slugify(spec["name"]) == want:
            return slug
    matches = [s for s, spec in ACHIEVEMENTS.items()
               if slugify(spec["name"]).startswith(want) or s.startswith(want)]
    return matches[0] if len(matches) == 1 else None


def current_reboot_id():
    try:
        from world import reboot_meta
        return reboot_meta.reboot_id()
    except Exception:
        return "reboot-0"


def _race(char):
    try:
        return char.db.race or "Ghost"
    except Exception:
        return "Ghost"


def _guild(char):
    try:
        return char.db.char_class or "Adventurer"
    except Exception:
        return "Adventurer"


def _store(char, attr):
    val = getattr(char.db, attr, None)
    if not hasattr(val, "keys"):
        val = {}
        setattr(char.db, attr, val)
    return dict(val)


def quiet(char):
    return bool(getattr(char.db, "snark_quiet", False))


def is_beast(monster):
    text = " ".join(str(x or "") for x in (
        getattr(monster.db, "monster_id", ""), getattr(monster.db, "short_name", ""), monster.key)).lower()
    text = text.replace("_", " ")
    return any(w in text.split() or w in text for w in BEAST_WORDS)


def species_of(monster):
    return str(getattr(monster.db, "monster_id", None) or getattr(monster.db, "short_name", None) or monster.key)


def wields_weapon(char):
    return any(getattr(obj.db, "wielded", False) for obj in char.contents)


# ------------------------------------------------------------ earned sets
def reboot_earned(char):
    rid = current_reboot_id()
    return {k: v for k, v in _store(char, "ach_reboot").items()
            if k in ACHIEVEMENTS and hasattr(v, "get") and v.get("reboot_id") == rid}


def incarnation_earned(char):
    race, guild = _race(char), _guild(char)
    out = {}
    for k, v in _store(char, "ach_incarnation").items():
        if k not in ACHIEVEMENTS or not hasattr(v, "get"):
            continue
        if v.get("race") == race and v.get("guild") == guild:
            out[k] = v
    return out


def legendary_earned(char):
    return {k: v for k, v in _store(char, "ach_legendary").items() if k in ACHIEVEMENTS}


def equipped_legendaries(char):
    eq = list(getattr(char.db, "ach_legendary_equipped", None) or [])
    owned = legendary_earned(char)
    return [s for s in eq if s in owned][:LEGENDARY_SLOTS]


# ------------------------------------------------------------ Legendary Boon swap lock
# Players may swap their 2 equipped Legendary Boons only while out of combat and
# resting in a safe town or shrine room. This stops mid-fight macro hot-swapping.
BOON_SHRINE_ROOMS = {
    "adv_guild_entrance": "Adventurer Guild Entrance",
    "landmark_ff": "The Fiery Flagon",
    "landmark_ca": "Cathedral of Illium",
    "landmark_pv": "Pavilion of Gods",
}


def _room_ids(room):
    ids = set()
    if room is None:
        return ids
    for cat in ("illium_id", "iom_id"):
        try:
            ids.update(room.tags.get(category=cat, return_list=True) or [])
        except Exception:
            pass
    return ids


def in_boon_shrine(char):
    """Return the shrine name if char stands in a safe town or shrine room, else ''."""
    room = getattr(char, "location", None)
    ids = _room_ids(room)
    for rid, name in BOON_SHRINE_ROOMS.items():
        if rid in ids:
            return name
    if room is not None and getattr(room.db, "boon_shrine", False):
        return room.key
    return ""


def boon_swap_check(char):
    """Return (allowed, reason). Legendary Boons swap only out of combat, at a shrine."""
    try:
        from world import combat
        if combat.in_combat(char):
            return False, (
                "You cannot swap Legendary Boons in the middle of a fight. The System AI "
                "notes that destiny is not a wardrobe."
            )
    except Exception:
        pass
    if not in_boon_shrine(char):
        return False, (
            "Legendary Boons can only be swapped while resting in a safe town or shrine: "
            "the Adventurer Guild Entrance, The Fiery Flagon, the Cathedral of Illium, "
            "or the Pavilion of Gods."
        )
    return True, ""


def has(char, slug):
    life = ACHIEVEMENTS[slug]["lifespan"]
    if life == "reboot":
        return slug in reboot_earned(char)
    if life == "incarnation":
        return slug in incarnation_earned(char)
    return slug in legendary_earned(char)


# ------------------------------------------------------------ awarding
def _banner(char, slug, ctx):
    spec = ACHIEVEMENTS[slug]
    life = LIFESPAN_LABEL[spec["lifespan"]]
    if quiet(char):
        return "|YNEW ACHIEVEMENT!|n %s (%s). Boon: %s." % (spec["name"], life, spec["boon"])
    bar = "|Y" + "*" * 62 + "|n"
    dm_intro, dm_signoff = "", ""
    dm_name = "The Dungeon Master"
    try:
        from world import dm_persona
        dm_name = dm_persona.active_persona()["name"]
        dm_intro, dm_signoff = dm_persona.banner_flair(slug)
    except Exception:
        pass
    rarity = spec.get("rarity", "mythic" if spec["lifespan"] == "legendary" else "common").capitalize()
    lines = [bar, "|Y" + "NEW ACHIEVEMENT!".center(62) + "|n", bar,
             "|W%s|n  |w(%s | %s Achievement)|n" % (spec["name"], rarity, life)]
    if dm_intro:
        lines.append("|c[%s]|n %s" % (dm_name, dm_intro))
    lines.append("")
    for line in spec["lines"]:
        try:
            lines.append(line.format(**ctx))
        except Exception:
            lines.append(line)
    lines.append("")
    if dm_signoff:
        lines.append('|c"%s"|n  (%s)' % (dm_signoff, dm_name))
        lines.append("")
    lines.append("|gReward:|n %s" % spec["boon"])
    if spec["lifespan"] == "reboot":
        lines.append("|xThis lasts until the next reboot.|n")
    elif spec["lifespan"] == "incarnation":
        lines.append("|xThis lasts while you remain %s and %s.|n" % (_race(char), _guild(char)))
    else:
        lines.append("|xLegendary and permanent. Equip it with: achievements equip %s|n" % slug.replace("_", " "))
    lines.append(bar)
    return "\n".join(lines)


def award(char, slug, **ctx):
    """Grant an achievement if not already held for its lifespan. Returns True if new."""
    try:
        spec = ACHIEVEMENTS.get(slug)
        if not spec or char is None or has(char, slug):
            return False
        life = spec["lifespan"]
        now = time.time()
        if life == "reboot":
            data = _store(char, "ach_reboot")
            data = {k: v for k, v in data.items() if hasattr(v, "get") and v.get("reboot_id") == current_reboot_id()}
            data[slug] = {"reboot_id": current_reboot_id(), "at": now}
            char.db.ach_reboot = data
        elif life == "incarnation":
            data = incarnation_earned(char)
            data[slug] = {"race": _race(char), "guild": _guild(char), "at": now}
            char.db.ach_incarnation = data
        else:
            data = legendary_earned(char)
            data[slug] = {"at": now}
            char.db.ach_legendary = data
            eq = equipped_legendaries(char)
            if len(eq) < LEGENDARY_SLOTS:
                eq.append(slug)
                char.db.ach_legendary_equipped = eq
                ctx.setdefault("auto_equipped", True)
        full = {"name": char.key, "foe": "your foe", "guild": _guild(char), "stat": "absurd"}
        full.update({k: v for k, v in ctx.items() if v is not None})
        char.msg(_banner(char, slug, full))
        if life == "legendary" and ctx.get("auto_equipped"):
            char.msg("|gThe Legendary Boon is equipped (%d of %d slots used).|n" % (
                len(equipped_legendaries(char)), LEGENDARY_SLOTS))
        return True
    except Exception:
        _log_error()
        return False


def clear_incarnation(char):
    """Called on reincarnate: incarnation achievements and their binding vanish."""
    try:
        char.db.ach_incarnation = {}
        char.db.ach_life_kills = 0
    except Exception:
        _log_error()


def clear_all(char):
    for attr in ("ach_reboot", "ach_incarnation", "ach_legendary", "ach_legendary_equipped",
                 "ach_death_streak", "ach_life_kills", "ach_trail_species", "snark_quiet"):
        if char.attributes.has(attr):
            char.attributes.remove(attr)


# ------------------------------------------------------------ boons
def _active_boons(char):
    active = set(reboot_earned(char))
    active.update(equipped_legendaries(char))
    return active


def damage_mult(char, target=None, unarmed=None):
    """Multiplier for player melee damage from active achievement boons and mutators."""
    mult = 1.0
    try:
        boons = _active_boons(char)
        beast = target is not None and is_beast(target)
        if beast and "certified_rat_chow" in boons:
            mult *= 1.15
        if beast and "vermin_nemesis" in boons:
            mult *= 1.05
        if beast and "pied_piper" in boons:
            mult *= 1.10
        if beast and "master_pied_piper" in boons:
            mult *= 1.08
        if "twenty_fold_martyr" in boons:
            mult *= 1.15
        if unarmed is None:
            unarmed = not wields_weapon(char)
        if unarmed and "fistfight_with_destiny" in boons:
            mult *= 1.10
        from world import reboot_meta
        mult *= reboot_meta.melee_mult(char)
    except Exception:
        _log_error()
    return mult


def crit_bonus(char):
    try:
        bonus = 0.02 if "cursed_by_the_dice" in reboot_earned(char) else 0.0
        from world import reboot_meta
        return bonus + reboot_meta.crit_bonus()
    except Exception:
        return 0.0


def dodge_bonus(char):
    try:
        bonus = 0.05 if "tactical_cowardice" in reboot_earned(char) else 0.0
        if "hound_friend" in reboot_earned(char):
            bonus += 0.05
        if "one_percent_club" in reboot_earned(char):
            bonus += 0.12
        try:
            from world import dm_persona
            bonus += dm_persona.dodge_bonus()
        except Exception:
            pass
        return bonus
    except Exception:
        return 0.0


def spell_mult(char):
    try:
        return 1.05 if "eclipse_walker" in equipped_legendaries(char) else 1.0
    except Exception:
        return 1.0


def xp_mult(char):
    try:
        return 1.03 if "true_ascendant" in equipped_legendaries(char) else 1.0
    except Exception:
        return 1.0


# ------------------------------------------------------------ event hooks
def _monster_label(monster):
    try:
        return monster.tier_name()
    except Exception:
        return getattr(monster.db, "short_name", None) or monster.key


def _eclipse_now():
    try:
        from world import celestial
        return bool(celestial.sky_state().get("eclipses"))
    except Exception:
        return False


def on_kill(char, monster, unarmed=None):
    try:
        if unarmed is None:
            unarmed = not wields_weapon(char)
        char.db.ach_death_streak = {}
        # First Blood of the Reboot (realm wide)
        from world import reboot_meta
        try:
            from world import chronicle
            chronicle.record_kill()
        except Exception:
            pass
        if reboot_meta.claim_first_blood(char):
            award(char, "first_blood_of_the_reboot")
            try:
                from world import chronicle
                chronicle.record_first_blood(char.key, _monster_label(monster))
            except Exception:
                pass
            try:
                from evennia.server.sessionhandler import SESSIONS
                for sess in SESSIONS.get_sessions():
                    puppet = sess.get_puppet()
                    if puppet is not None and puppet != char:
                        puppet.msg("|YThe System announces:|n %s drew the first blood of this reboot." % char.key)
            except Exception:
                pass
        if unarmed:
            award(char, "fistfight_with_destiny", foe=_monster_label(monster))
        life = int(char.db.ach_life_kills or 0) + 1
        char.db.ach_life_kills = life
        if life >= 10:
            award(char, "vermin_nemesis")
        if _eclipse_now():
            award(char, "eclipse_walker")
        try:
            from world import dm_persona
            if dm_persona.active_slug() == "bureaucrat" and len(list(char.contents)) <= 5:
                award(char, "form_44b_compliant", foe=_monster_label(monster))
        except Exception:
            pass
    except Exception:
        _log_error()


def on_player_death(char, monster):
    try:
        char.db.ach_life_kills = 0
        if monster is None:
            char.db.ach_death_streak = {}
            return
        species = species_of(monster)
        streak = dict(char.db.ach_death_streak or {})
        count = int(streak.get("count", 0)) + 1 if streak.get("species") == species else 1
        char.db.ach_death_streak = {"species": species, "count": count}
        level = int(getattr(monster.db, "level", 1) or 1)
        try:
            from world import chronicle
            chronicle.record_notable_death(char.key, _monster_label(monster))
        except Exception:
            pass
        if count >= 2 and level <= 3:
            award(char, "certified_rat_chow", foe=_monster_label(monster))
        rid = current_reboot_id()
        drec = char.db.ach_reboot_deaths
        if not hasattr(drec, "get") or drec.get("reboot_id") != rid:
            drec = {"reboot_id": rid, "count": 0}
        dcount = int(drec.get("count", 0)) + 1
        char.db.ach_reboot_deaths = {"reboot_id": rid, "count": dcount}
        if dcount >= 20:
            award(char, "twenty_fold_martyr", foe=_monster_label(monster))
    except Exception:
        _log_error()


def on_flee(char, monster):
    try:
        if monster is None:
            return
        if int(getattr(monster.db, "level", 1) or 1) <= 1:
            award(char, "tactical_cowardice", foe=_monster_label(monster))
        hp = int(getattr(char.db, "hp", 1) or 1)
        mx = max(1, int(getattr(char.db, "max_hp", 1) or 1))
        if hp <= 1 or (hp / float(mx)) < 0.01:
            award(char, "one_percent_club", foe=_monster_label(monster))
    except Exception:
        _log_error()


def on_roll(char, rolled, pcts, race):
    try:
        vals = [int(pcts[s]) for s in pcts] if pcts else []
        if vals and sum(vals) / float(len(vals)) < -15.0:
            award(char, "cursed_by_the_dice")
    except Exception:
        _log_error()


def on_accept_race(char, rolled, pcts, race):
    try:
        best = None
        for s, p in dict(pcts or {}).items():
            if best is None or int(p) > best[1]:
                best = (s, int(p))
        if best and best[1] >= 35:
            award(char, "freak_of_nature", stat="%s %+d%%" % (best[0], best[1]))
    except Exception:
        _log_error()


def on_join_guild(char, guild):
    award(char, "oathbound", guild=guild)


def on_cast(char, key, celestial_bonus):
    try:
        if celestial_bonus and celestial_bonus > 0:
            award(char, "moon_touched")
        if _eclipse_now():
            award(char, "eclipse_walker")
    except Exception:
        _log_error()


def on_true_prestige(char):
    award(char, "true_ascendant")


# ------------------------------------------------------------ display
def achievements_text(char):
    lines = []
    bar = "=" * 64
    lines.append(bar)
    lines.append(" Achievements of %s   (System AI registry)" % char.key)
    lines.append(bar)
    rid = current_reboot_id()
    reb = reboot_earned(char)
    lines.append("|YReboot Achievements|n  (reboot %s, gone at the next reboot)" % rid)
    for slug, spec in ACHIEVEMENTS.items():
        if spec["lifespan"] != "reboot":
            continue
        mark = "|g[x]|n" if slug in reb else "[ ]"
        lines.append("  %s %-26s %s" % (mark, spec["name"], spec["boon"] if slug in reb else spec["how"]))
    inc = incarnation_earned(char)
    lines.append("")
    lines.append("|YIncarnation Achievements|n  (%s, %s; cleared on reincarnate)" % (_race(char), _guild(char)))
    for slug, spec in ACHIEVEMENTS.items():
        if spec["lifespan"] != "incarnation":
            continue
        mark = "|g[x]|n" if slug in inc else "[ ]"
        lines.append("  %s %-26s %s" % (mark, spec["name"], spec["boon"] if slug in inc else spec["how"]))
    leg = legendary_earned(char)
    eq = equipped_legendaries(char)
    lines.append("")
    lines.append("|YLegendary Achievements|n  (permanent)")
    for slug, spec in ACHIEVEMENTS.items():
        if spec["lifespan"] != "legendary":
            continue
        mark = "|g[x]|n" if slug in leg else "[ ]"
        tag = " |c(equipped)|n" if slug in eq else ""
        lines.append("  %s %-26s %s%s" % (mark, spec["name"], spec["boon"] if slug in leg else spec["how"], tag))
    lines.append("")
    slots = [ACHIEVEMENTS[s]["name"] for s in eq]
    while len(slots) < LEGENDARY_SLOTS:
        slots.append("(empty)")
    lines.append("Legendary Boon slots: " + " | ".join("[%s]" % s for s in slots))
    boons = []
    for slug in sorted(_active_boons(char)):
        boons.append("%s: %s" % (ACHIEVEMENTS[slug]["name"], ACHIEVEMENTS[slug]["boon"]))
    lines.append("Active boons: " + ("; ".join(boons) if boons else "none"))
    lines.append("System AI voice: %s (snark quiet / snark on)" % ("quiet" if quiet(char) else "full snark"))
    lines.append("Equip with: achievements equip <name>   Unequip with: achievements unequip <name>")
    lines.append(bar)
    return "\n".join(lines)
