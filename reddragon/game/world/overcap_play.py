"""
Over-100% mastery in play: trainer deeds and Task Point cap raises (31 Dec 2026).

Sebastian's design: after maxing guild trees, players keep progressing by
raising a skill's maximum above 100% in +5% steps, unlocked by quests (deeds)
or Task Points, then dumping huge amounts of XP into the skill. Each +5%
above 100% gives an accelerating power boost, and the whole thing is a very
long grind.

This module wires the existing pieces into play:
  - world.guild_trees_200: skill_caps, overcap_tp_cost, raise_skill_cap_with_tp,
    grant_quest_skill_cap, overcap_train_xp_cost, mastery_overcap_multiplier.
  - world.guild_mastery.record_skill_deed: the deed ledger for rare skills.
  - world.quest_tp: the Task Point balance the tp command reads (tp_record).

Flow for one skill:
  1. The skill must be trained to its normal ceiling (racial cap, usually 95%
     or 100%).
  2. Unlock the next +5% ceiling step, either by finishing a trainer deed
     (overcap deed <skill>, then make the required kills) or by paying
     Task Points (overcap buy <skill>). Steps go 100, 105, 110, 115 and up.
     A ceiling below 100 is first lifted to 100.
  3. Train the skill into the unlocked room with train <skill>. Each +5%
     above 100% costs hundreds of millions of XP, rising 1.6x per step.
"""

import json
import random
from collections.abc import Mapping

from world import guild_trees_200 as G2

STEP = 5
TRAINER_TAG = "holm_mastery_trainer"
TRAINER_KEY = "Mastery Trainer Vael"
TRAINER_ROOM = "Adventurer Guild Entrance"

# Deed trial kills per step index (0 = the step that lifts the ceiling to 100).
DEED_KILLS_BASE = 250
DEED_KILLS_GROWTH = 1.5

# Anchor Boss tier loot marks a boss kill (world.content.loot_economy).
ANCHOR_MIN_LEVEL = 60


def _norm(name):
    return " ".join(str(name or "").lower().replace("_", " ").split())


def raw_mastery(char, key):
    """Stored mastery, not clamped at 100 (prestige.mastery clamps there)."""
    try:
        return int((char.db.mastery or {}).get(key, 0) or 0)
    except Exception:
        return 0


def normal_ceiling(char, key):
    from world import prestige as P

    try:
        return int(P.racial_mastery_cap(char, key))
    except Exception:
        return 95


def skill_cap(char, key):
    """Current trainable ceiling, including unlocked steps, wishes and elixirs."""
    base = normal_ceiling(char, key)
    caps = getattr(char.db, "skill_caps", None) or {}
    try:
        stored = int(caps.get(_norm(key), 0) or 0)
    except Exception:
        stored = 0
    ceiling = max(base, stored)
    is_spell = False
    try:
        from world import prestige as P
        is_spell = str((P.SKILLS.get(key) or {}).get("kind", "skill")).lower() == "spell"
    except Exception:
        pass
    bonus = wish_cap_bonus(char, is_spell=is_spell)
    if bonus:
        ceiling = max(ceiling, 100 + bonus) if base >= 100 or stored >= 100 else ceiling
        if base < 100 and stored < 100:
            ceiling = max(ceiling, base + bonus)
    from world.guild_master_training import elixir_bonus
    extra = elixir_bonus(char, key)
    if extra:
        ceiling = max(ceiling, base + extra)
    return ceiling


def next_step(char, key):
    """Ceiling after the next unlock. Below 100 the first unlock lifts it to 100."""
    cur = skill_cap(char, key)
    if cur < 100:
        return 100
    return cur + STEP


def _step_index(target):
    return max(0, (int(target) - 100) // STEP)


def tp_cost(target):
    return int(G2.overcap_tp_cost(max(105, int(target))))


def deed_kills_needed(target):
    return int(round(DEED_KILLS_BASE * (DEED_KILLS_GROWTH ** _step_index(target))))


def deed_needs_anchor(target):
    """From 110% upward a deed also needs an Anchor Boss slain during the trial."""
    return int(target) >= 110


def wish_cap_bonus(char, is_spell=False):
    """Return total global cap bonus (+5% lesser, +10% greater, max +15%)."""
    if char is None or not hasattr(char, "db"):
        return 0
    raw = getattr(char.db, "tp_record", None)
    try:
        if isinstance(raw, str) and raw:
            data = json.loads(raw)
            raw = data
        wishes = raw.get("wishes", []) if isinstance(raw, Mapping) else []
        if isinstance(wishes, Mapping):
            wishes = {k for k, v in wishes.items() if v}
        else:
            wishes = set(wishes or [])
    except (TypeError, ValueError):
        wishes = set()
    kind = "spell" if is_spell else "skill"
    return (5 if "lesser_%s_max" % kind in wishes else 0) + (10 if "greater_%s_max" % kind in wishes else 0)


def raise_chosen_skill_cap(char, skill_key, bonus=5, source="gift"):
    """Raise one chosen skill or spell cap past 100 (from gear, quests, events, or gifts)."""
    if char is None or not hasattr(char, "db") or not skill_key:
        return 0
    k = _norm(skill_key)
    caps = dict(getattr(char.db, "skill_caps", None) or {})
    cur = int(caps.get(k, 100) or 100)
    nxt = cur + max(1, int(bonus))
    caps[k] = nxt
    char.db.skill_caps = caps
    log = list(getattr(char.db, "cap_raise_sources", None) or [])
    log.append({"skill": k, "bonus": int(bonus), "source": str(source)})
    char.db.cap_raise_sources = log[-40:]
    return nxt


def overcap_step_multiplier(step_target):
    """Per-step multiplier above 100%: starts ~6.5% dearer at 105, ramps to ~14% by 150, steep from 130 to 140+."""
    t = max(105, int(step_target))
    idx = max(1, (t - 100) // 5)  # 105->1, 110->2, ..., 130->6, 140->8, 150->10
    # Base per-step growth: 6.5% at idx=1 ramping linearly to 14.0% at idx=10 (150%)
    rate = 0.065 + min(9, idx - 1) * (0.075 / 9.0)
    mult = 1.0
    for i in range(1, idx + 1):
        r_i = 0.065 + min(9, i - 1) * (0.075 / 9.0)
        # Steep high-level tax from 130 to 140+ (idx >= 6)
        if i >= 8:
            r_i *= 1.85
        elif i >= 6:
            r_i *= 1.40
        mult *= (1.0 + r_i)
    return mult


def xp_cost_step(char, key, frm, to):
    """XP to train from frm to to, using Sebastian's smooth overcap curve above 100%."""
    frm = int(frm)
    to = int(to)
    if to <= frm:
        return 0
    from world import prestige as P

    total = 0
    if frm < 100:
        total += P.cost_between(frm, min(to, 100), ability=key, char=char)
    if to > 100:
        base_95_100 = max(1, P.cost_between(95, 100, ability=key, char=char))
        cur = max(frm, 100)
        while cur < to:
            nxt = min(to, ((cur // 5) + 1) * 5)
            frac = (nxt - cur) / 5.0
            step_xp = int(round(base_95_100 * overcap_step_multiplier(nxt) * frac))
            total += max(1, step_xp)
            cur = nxt
    return total


def tree_gate(char, key=None):
    """Overcap opens after maxing a complete playable guild tree."""
    try:
        for tk in G2.active_main_trees(char):
            if G2.is_tree_maxed(char, tk):
                return True, ""
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    from world import guild_master_training as MT
    from world import guild_menu as GM
    from world import prestige as P
    candidates = list(MT.members(char))
    try:
        for g in MT.mapping(getattr(char.db, "freestanding_levels", None)):
            if g not in candidates:
                candidates.append(g)
    except Exception:
        pass
    for guild in candidates:
        if not guild or guild == "Adventurer":
            continue
        if key is not None and not MT.teaches(char, guild, key):
            continue
        if completed_tree(char, guild):
            return True, ""
    return False, "Overcap mastery opens only after you max a complete guild tree."


def completed_tree(char, guild):
    """Whether the player has maxed the end of this combined, playable tree."""
    from world import guild_master_training as MT
    from world import guild_menu as GM
    if guild in MT.ELEMENTAL:
        guild = "Stormbinder"
    if not MT.member(char, guild):
        return False
    if GM.guild_level_of(char, guild) < GM.max_level_for(guild):
        return False

    def sub(key):
        return MT.branch_level(char, "sub", key)

    if guild == "Ironbound":
        from world import way_of_steel as S
        return S.branch_level(char, "crown_sovereign") >= S.BRANCHES["crown_sovereign"]["max"]
    if guild == "Paladin":
        from world import way_of_steel as S
        return (S.branch_level(char, "crown_sovereign") >= S.BRANCHES["crown_sovereign"]["max"]
                or S.branch_level(char, "paladin") >= S.BRANCHES["paladin"]["max"])
    if guild in ("Arcane Evoker", "Stormbinder"):
        from world import mage_guild as M
        cap = "arch_evoker" if guild == "Arcane Evoker" else "nether_mage"
        return sub(cap) >= M.BRANCHES[cap][3]
    if guild in ("Ashen Fist", "Nightblade"):
        from world import ashen_nightblade_skills as A
        cap = "dragon_master" if guild == "Ashen Fist" else "silent_hand"
        return sub(cap) >= A.BRANCHES[cap][3]
    if guild in ("Dawnweaver", "Aegisweaver"):
        from world import dawnweaver as D
        caps = ("high_prelate",) if guild == "Dawnweaver" else ("guardians", "master_of_disruption")
        return any(sub(k) >= D.BRANCHES[k][3] for k in caps)
    from world.guild_lineup import BRANCH_ROOTS
    if any(spec[0] == guild and MT.member(char, child) and completed_tree(char, child)
           for child, spec in BRANCH_ROOTS.items()):
        return True
    if guild in ("Heathen",):
        # Heathen is the root of the dark guilds. Its master teaches members
        # who have also completed one of those guilds.
        return any(completed_tree(char, g) for g in ("Ossuary", "Coven of Mind", "Inquisitor of Dusk"))
    # The remaining HOLM guilds combine their later guilds into one guild.
    return True


def tp_balance(char):
    from world import quest_tp

    try:
        return int(quest_tp._load(char).get("tp", 0) or 0)
    except Exception:
        return 0


def _spend_tp(char, amount):
    from world import quest_tp

    rec = quest_tp._load(char)
    rec["tp"] = int(rec.get("tp", 0) or 0) - int(amount)
    quest_tp._save(char, rec)


def _set_cap(char, key, value):
    caps = dict(getattr(char.db, "skill_caps", None) or {})
    caps[_norm(key)] = int(value)
    char.db.skill_caps = caps


def _trials(char):
    data = getattr(char.db, "overcap_trials", None)
    return dict(data) if isinstance(data, dict) or hasattr(data, "items") else {}


def _record_deed(char, key, deed, advanced):
    """Log the deed in the guild mastery deed ledger (rare skills advance there)."""
    try:
        from world import guild_mastery as GM

        state = char.db.guild_mastery_state
        if not isinstance(state, dict):
            return
        skill = _norm(key)
        if GM.is_rare_skill(state, skill):
            GM.record_skill_deed(state, skill, deed, note="mastery trainer")
        else:
            state.setdefault("skill_deeds", {}).setdefault(skill, []).append(
                {"deed": deed, "note": "mastery trainer", "advanced": bool(advanced)})
        char.db.guild_mastery_state = state
    except Exception:
        pass


def _check_ready(char, key):
    ok, why = tree_gate(char, key)
    if not ok:
        return False, why
    from world.guild_master_training import location_check
    ok, why = location_check(char, key)
    if not ok:
        return False, why
    cur = raw_mastery(char, key)
    ceiling = skill_cap(char, key)
    if cur < ceiling:
        return False, "Train %s to its ceiling of %d%% before unlocking more." % (key, ceiling)
    return True, ""


def buy_step(char, key):
    ok, why = _check_ready(char, key)
    if not ok:
        return False, why
    target = next_step(char, key)
    cost = tp_cost(target)
    have = tp_balance(char)
    if have < cost:
        return False, "Raising the %s ceiling to %d%% costs %d Task Points. You have %d." % (
            key, target, cost, have)
    _spend_tp(char, cost)
    _set_cap(char, key, target)
    _record_deed(char, key, "task_point_unlock", True)
    trials = _trials(char)
    trials.pop(_norm(key), None)
    char.db.overcap_trials = trials
    return True, "The %s ceiling rises to %d%% for %d Task Points. Train it with train %s." % (
        key, target, cost, key)


def start_deed(char, key):
    ok, why = _check_ready(char, key)
    if not ok:
        return False, why
    target = next_step(char, key)
    trials = _trials(char)
    nk = _norm(key)
    if nk in trials and int(trials[nk].get("target", 0)) == target:
        return False, deed_progress(char, key)
    trials[nk] = {
        "target": target,
        "kills_at_start": int(char.db.kills or 0),
        "anchor": False,
    }
    char.db.overcap_trials = trials
    need = deed_kills_needed(target)
    extra = " Also slay an Anchor Boss while the trial is open." if deed_needs_anchor(target) else ""
    return True, "Your Guild Master sets your %s trial: defeat %d foes.%s Then return and type overcap finish %s." % (
        key, need, extra, key)


def _trial_kills(char, trial):
    return max(0, int(char.db.kills or 0) - int(trial.get("kills_at_start", 0) or 0))


def deed_progress(char, key):
    trial = _trials(char).get(_norm(key))
    if not trial:
        return "No %s trial is open. Type overcap deed %s." % (key, key)
    target = int(trial["target"])
    need = deed_kills_needed(target)
    done = _trial_kills(char, trial)
    text = "%s trial for %d%%: %d/%d foes defeated." % (key, target, min(done, need), need)
    if deed_needs_anchor(target):
        text += " Anchor Boss: %s." % ("slain" if trial.get("anchor") else "not yet")
    return text


def finish_deed(char, key):
    from world.guild_master_training import location_check
    ok, why = location_check(char, key)
    if not ok:
        return False, why
    trials = _trials(char)
    nk = _norm(key)
    trial = trials.get(nk)
    if not trial:
        return False, "No %s trial is open. Type overcap deed %s." % (key, key)
    target = int(trial["target"])
    if skill_cap(char, key) >= target:
        trials.pop(nk, None)
        char.db.overcap_trials = trials
        return False, "The %s ceiling is already %d%%." % (key, skill_cap(char, key))
    need = deed_kills_needed(target)
    done = _trial_kills(char, trial)
    if done < need:
        _record_deed(char, key, "notable_kill", False)
        return False, deed_progress(char, key)
    if deed_needs_anchor(target) and not trial.get("anchor"):
        _record_deed(char, key, "notable_kill", False)
        return False, deed_progress(char, key)
    _set_cap(char, key, target)
    trials.pop(nk, None)
    char.db.overcap_trials = trials
    _record_deed(char, key, "anchor_boss" if deed_needs_anchor(target) else "mastery_trial", True)
    return True, "Your Guild Master marks your deed. The %s ceiling rises to %d%%. Train it with train %s." % (
        key, target, key)


def note_kill(killer, target):
    """Called on monster death. Marks Anchor Boss kills for open trials."""
    if killer is None or target is None:
        return
    trials = _trials(killer)
    if not trials:
        return
    if not _is_anchor_boss(target):
        return
    changed = False
    for trial in trials.values():
        if not trial.get("anchor"):
            trial["anchor"] = True
            changed = True
    if changed:
        killer.db.overcap_trials = trials
        killer.msg("Your mastery trial records the Anchor Boss kill.")


def _is_anchor_boss(mon):
    db = mon.db
    if getattr(db, "anchor_boss", False) or getattr(db, "is_anchor_boss", False):
        return True
    tier = str(getattr(db, "loot_tier", "") or getattr(db, "tier", "") or "").lower()
    if "anchor" in tier:
        return True
    try:
        return bool(getattr(db, "is_boss", False)) and int(getattr(db, "level", 0) or 0) >= ANCHOR_MIN_LEVEL
    except Exception:
        return False


def power_pct(pct):
    """Effective mastery percent for power: accelerating above 100."""
    pct = int(pct or 0)
    if pct <= 100:
        return pct
    return int(round(100.0 * G2.mastery_overcap_multiplier(pct)))


def damage_mult(char, keys=None):
    """Damage multiplier from the best overcap mastery among keys (or all skills)."""
    try:
        m = char.db.mastery or {}
        vals = [int(m.get(k, 0) or 0) for k in keys] if keys else [int(v or 0) for v in m.values()]
    except Exception:
        return 1.0
    best = max(vals) if vals else 0
    if best <= 100:
        return 1.0
    return G2.mastery_overcap_multiplier(best) / (best / 100.0)


def status_lines(char, key=None):
    lines = []
    ok, why = tree_gate(char)
    lines.append("Overcap mastery" + ("" if ok else ": locked"))
    if not ok:
        lines.append(why)
    lines.append("Task Points: %d" % tp_balance(char))
    caps = dict(getattr(char.db, "skill_caps", None) or {})
    if caps:
        lines.append("Raised ceilings: " + ", ".join(
            "%s %d%%" % (k, int(v)) for k, v in sorted(caps.items())))
    if key:
        ceiling = skill_cap(char, key)
        target = next_step(char, key)
        lines.append("%s: %d%%, ceiling %d%%" % (key, raw_mastery(char, key), ceiling))
        lines.append("Next ceiling %d%%: %d TP, or a deed of %d kills%s" % (
            target, tp_cost(target), deed_kills_needed(target),
            " and an Anchor Boss" if deed_needs_anchor(target) else ""))
        if ceiling > raw_mastery(char, key) and raw_mastery(char, key) >= 100:
            lines.append("Train %d%% to %d%%: %s XP" % (
                raw_mastery(char, key), min(ceiling, raw_mastery(char, key) + STEP),
                "{:,}".format(xp_cost_step(char, key, raw_mastery(char, key),
                                           min(ceiling, raw_mastery(char, key) + STEP)))))
        prog = _trials(char).get(_norm(key))
        if prog:
            lines.append(deed_progress(char, key))
    else:
        lines.append("Commands: overcap <skill>")
        lines.append("At your Guild Master: overcap deed <skill>")
        lines.append("Or: overcap buy <skill>")
    return lines


# ---------------------------------------------------------------------- trainer

TRAINER_LINES = [
    "Vael turns a page he has clearly read before. 'Ceilings are a suggestion for people who finished their tree.'",
    "Vael looks you over. 'Everyone wants past a hundred. Almost nobody has finished a guild tree. Funny how that works.'",
    "Vael taps the ledger. 'Mastery past the old limit is paid in deeds, Task Points, and a frankly rude amount of experience.'",
    "Vael sighs. 'No, I cannot just sign it. The ledger bites.'",
    "Vael says, 'A hundred percent means you learned the lesson. Past that, you start teaching it to the lesson.'",
    "Vael polishes a brass compass. 'Bring me proof. Preferably proof that fought back.'",
    "Vael says, 'Each five percent past a hundred costs more than the last. That is not a bug. That is the point.'",
    "Vael says, 'Task Points buy the right to try. Experience does the trying.'",
    "Vael says, 'I have seen one student pass a hundred and ten. He now speaks only in percentages.'",
    "Vael says, 'Do not ask for shortcuts. I sold the last one to a dragon, and the dragon returned it.'",
    "Vael says, 'Finish your guild tree first. The ceiling does not negotiate with apprentices.'",
    "Vael says, 'Your skill is not weak. It is just obedient. We can fix that.'",
    "Vael says, 'The Anchor Bosses keep the higher lessons. They are poor sharers.'",
    "Vael says, 'Train slowly. The numbers get large, and so do the monsters.'",
    "Vael says, 'Some call it overcap. I call it the long road with better scenery.'",
    "Vael says, 'You want power that grows faster than the number? Earn the number.'",
    "Vael closes the ledger. 'Come back when your tree is done. I will still be here, unfortunately.'",
    "Vael says, 'Two hundred and fifty Task Points for the first step. Consider it a polite warning.'",
    "Vael says, 'Deeds, not speeches. The ledger cannot read speeches.'",
    "Vael says, 'Past a hundred, every fight is a lesson and every lesson is expensive.'",
    "Vael says, 'I do not raise ceilings for gold. Gold is for people who repair armor.'",
    "Vael says, 'If it were easy, the guild masters would have done it and then bragged.'",
]


def trainer_greeting(npc=None):
    line = random.choice(TRAINER_LINES)
    if npc is not None:
        line = line.replace("Vael", str(npc.key).split(",")[0])
    return line


def ensure_trainer():
    """Retire the central mastery trainer and keep every guild master in its hall."""
    from evennia.objects.models import ObjectDB
    from evennia.utils.create import create_object
    from evennia.utils.search import search_object_by_tag
    from world import playground as PG
    from world import guild_menu as GM
    from world import subguilds as SG
    from world.guild_master_training import TRAINING_LINE

    old = list(search_object_by_tag(key=TRAINER_TAG, category="systems_id"))
    for obj in ObjectDB.objects.filter(db_key=TRAINER_KEY, db_typeclass_path="typeclasses.objects.Object"):
        if obj not in old:
            old.append(obj)
    for obj in old:
        # Move anything inside the retired object to safety before deleting it.
        for item in list(obj.contents):
            destination = obj.location or PG.guild_entrance()
            if destination:
                item.location = destination
        if not obj.contents:
            obj.delete()

    portal = GM._portal_room()
    if portal:
        from django.db.models import Q
        found = list(ObjectDB.objects.filter(
            Q(db_attributes__db_key="guild_master_for")
            | Q(db_tags__db_category="playground_npc", db_tags__db_key="guild_master")
        ).distinct().order_by("id"))
        for exit_key, guild in GM.PORTAL_EXITS:
            hall = GM._find_hall(guild)
            if hall is None:
                hall = create_object("typeclasses.rooms.Room", key=GM._hall_key(guild))
                hall.tags.add(guild, category=GM.HALL_TAG_CATEGORY)
                hall.db.guild_hall_for = guild
            masters = [o for o in found if GM.guild_master_guild(o) == guild]
            master = next((o for o in masters if o.location == hall), masters[0] if masters else None)
            if master is None:
                master = create_object("typeclasses.cityfolk.CityNPC",
                                       key=PG.guild_master_title(guild), location=hall)
                master.tags.add(PG.GUILD_MASTER_TAG, category="playground_npc")
                master.db.guild_master_for = guild
            if master.location != hall:
                master.location = hall
                master.home = hall
            master.aliases.add("guildmaster")
            master.aliases.add("guild master")
            desc = master.db.desc or ""
            if TRAINING_LINE not in desc:
                master.db.desc = (desc + " " if desc else "") + TRAINING_LINE
            door = next((e for e in portal.exits if e.destination == hall), None)
            if door is None:
                door = GM._ensure_exit(portal, exit_key, hall)
                door.db.guild_reveal_for = guild
                door.locks.add("view:guild_revealed();traverse:guild_revealed()")
            if not any(e.destination == portal for e in hall.exits):
                GM._ensure_exit(hall, "portal", portal, aliases=("out", "leave"))

    found_sub = list(ObjectDB.objects.filter(
        db_attributes__db_key="sub_guild_master").distinct().order_by("id"))
    if found_sub:
        for spec in SG.SUB_GUILDS:
            hall = SG._find_tagged(spec["guild"], SG.SUB_TAG_CATEGORY)
            if hall is None:
                continue
            masters = [o for o in found_sub if o.db.sub_guild_master == spec["guild"]]
            if not masters:
                continue
            master = next((o for o in masters if o.location == hall), masters[0])
            if master.location != hall:
                master.location = hall
            master.aliases.add("guildmaster")
            master.aliases.add("guild master")
            desc = master.db.desc or ""
            if TRAINING_LINE not in desc:
                master.db.desc = (desc + " " if desc else "") + TRAINING_LINE

    # Keep Maren: she gives the introductory hearth quest and explains guilds.
    for maren in ObjectDB.objects.filter(db_key__startswith="Maren Vale"):
        desc = maren.db.desc or ""
        hint = "Ask Maren about guilds (talk maren guilds) to learn how to join and advance."
        if hint not in desc:
            maren.db.desc = (desc + " " if desc else "") + hint
    migrate_branch_levels()
    return None


def migrate_branch_levels():
    """Keep previously maxed short branches maxed under the new 6 to 10 range."""
    from collections.abc import Mapping
    from evennia.objects.models import ObjectDB
    from world import mage_guild, ashen_nightblade_skills, dawnweaver

    changes = {}
    for mod in (mage_guild, ashen_nightblade_skills, dawnweaver):
        for key, old in mod.OLD_BRANCH_CAPS.items():
            cap = mod.BRANCHES[key][3]
            if old < cap:
                changes[key] = (old, cap)
    for char in ObjectDB.objects.filter(db_attributes__db_key="sub_guild_levels").distinct():
        if char.db.guild_branch_range_v1:
            continue
        raw = char.db.sub_guild_levels
        if not isinstance(raw, Mapping):
            continue
        levels = dict(raw)
        changed = False
        for key, value in levels.items():
            lookup = str(key).lower().replace(" ", "_")
            if lookup in changes:
                old, cap = changes[lookup]
                if int(value or 0) >= old and int(value or 0) < cap:
                    levels[key] = cap
                    changed = True
        if changed:
            char.db.sub_guild_levels = levels
        char.db.guild_branch_range_v1 = True


def is_trainer(obj):
    from world.guild_master_training import master_guild, in_own_hall
    guild = master_guild(obj)
    return bool(guild and in_own_hall(obj, guild))


def _resolve_skill(char, name):
    from world import prestige as P

    key = P.normalize(name)
    if key is None:
        return None, "No skill or spell called '%s'." % str(name)[:24]
    if not P.knows(char, key):
        return None, "You do not know %s." % key
    return key, ""


def do_action(caller, verb, key):
    from world.guild_master_training import location_check
    ok, why = location_check(caller, key)
    if verb in ("progress", "status"):
        return deed_progress(caller, key)
    if not ok:
        return why
    if verb in ("deed", "trial"):
        return start_deed(caller, key)[1]
    if verb in ("finish", "claim"):
        return finish_deed(caller, key)[1]
    if verb == "buy":
        return buy_step(caller, key)[1]
    return "\n".join(status_lines(caller, key))


def try_talk(caller, target, topic=""):
    from world import guild_master_training as MT
    words = str(topic or "").strip().split()
    if target is not None and str(getattr(target, "key", "") or "").startswith("Maren Vale"):
        if words and words[0].lower() in ("guild", "guilds", "join", "advance", "advancement"):
            from world import guild_reveal
            caller.msg(MT.speech(target, "Go southwest to the Portal Room and enter a guild hall. "
                                 "Talk to its Guild Master to join or advance."))
            caller.msg("|250Max each guild before joining the next one in its tree. "
                       "Type advance at your Guild Master to rise a guild level.|n")
            caller.msg(guild_reveal.roster_text(caller))
            return True
        return False
    if not is_trainer(target):
        return False
    if not words:
        return False
    verb = words[0].lower()
    if verb not in ("overcap", "mastery", "training", "train", "study"):
        return False
    if target.location != caller.location:
        return False
    words = words[1:]
    if not words:
        caller.msg(trainer_greeting(target))
        return MT.show_training(caller, target)
    verb = words[0].lower()
    rest = " ".join(words[1:])
    if verb in ("deed", "trial", "finish", "claim", "buy", "progress", "status") and rest:
        key, err = _resolve_skill(caller, rest)
        caller.msg(do_action(caller, verb, key) if key else err)
        return True
    name = " ".join(words)
    key, err = _resolve_skill(caller, name)
    if not key:
        caller.msg(err)
        return True
    guild = MT.master_guild(target)
    if not MT.teaches(caller, guild, key):
        caller.msg(MT.speech(target, "That is not yours to learn here. See the Guild Master of the guild that teaches it."))
        return True
    caller.msg("\n".join(status_lines(caller, key)))
    return True
