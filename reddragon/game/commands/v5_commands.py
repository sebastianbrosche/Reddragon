"""
Wave 5+6 HOLM live Evennia commands using classic Islands of Myth grammar.

Universal world verbs only:
  - cast <spell name> [at <target> | <args>]   (all Wildchild spells + canonical spells)
  - use <skill name> [at <target> | <args>]    (all Wildchild skills + shapeshift forms + chalk/trap/songs)
  - help [topic | skill | spell]               (HOLM help + Wildchild syntax + Evennia fallback)
  - achman / ask achman <topic>
  - pickrace / raceinfo
  - quaff / read / throw
  - craft / graft
  - ferry / sail
  - plaza / train / service / guildtree
  - party
  - audio / scales
"""

from __future__ import annotations

import re
import time
from evennia.commands.command import Command
from evennia.commands.default.help import CmdHelp as DefaultCmdHelp
from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

from world.achman_judge import ask_achman, greet_player, render_help
from world.alchemy_crafting import (
    CRAFT_RECIPES,
    craft_concoction,
    graft_concoction,
    throw_consumable,
)
from world.audio_cues import AudioPreferences, resolve_zone_track
from world.core_scales_and_artifacts import (
    ALIGNMENT_SCALE,
    ARMOR_CLASS_SCALE,
    DAMAGE_SCALE,
    DAMAGE_TYPES,
    EQUIPMENT_CONDITION_SCALE,
    HUNGER_SCALE,
    RINGS_OF_KNOWLEDGE,
    SPELLBOOKS,
    bind_choice_lodestone,
    decay_equipment,
    effective_spell_pct,
    make_lodestone,
    repair_equipment,
    use_lodestone,
)
from world.island_ferries import (
    CENTRAL_SQUARE_GUILD_MASTERS,
    FERRY_DOCKS,
    board_ferry,
    get_ferry_departures,
    list_central_square_masters,
    request_guild_master_service,
    resolve_guild_master,
    train_at_guild_master,
)
from world.newbie_onboarding import (
    choose_race,
    format_arrival_brief,
    format_race_menu,
    post_kill_feedback,
)
from world.potions_and_scrolls import (
    ALL_CONSUMABLES,
    ConsumableCooldownTracker,
    format_racial_caps_line,
    make_modifier,
    use_consumable,
)
from world.race_traits_full import (
    apply_racial_xp_rate,
    format_race_traits_lines,
    get_race_full_profile,
    get_racial_charisma_mod,
)
from world.wildchild_guild_tree import (
    CROSS_SKILL_SYNERGIES,
    GUILD_SERVICES,
    MASTERY_LINKS,
    REBOOT_BOUND_GEAR,
    SNOOP_NECROMANCER_SPEC,
    WILDCHILD_GUILDS,
    WILDCHILD_SKILLS,
    WILDCHILD_SPELLS,
    create_reboot_gear,
    evaluate_ability,
)

# Canonical Shapeshifter forms (invoked via: use 'shapeshift' <form>  or  cast 'dragon form')
SHAPESHIFT_FORMS = {
    "dragon": {
        "name": "Dragon Lord Form",
        "role": "Super-Tank + Insane DPS",
        "dps_mult": 3.4,
        "tank_mitigation_pct": 65,
        "effective_hp_mult": 2.8,
        "xp_rate_mult": 0.20,
        "can_join_party": False,
        "bard_song_synergy": True,
        "desc": (
            "Super-Tank + Insane DPS. Absorbs brutal boss damage and dishes out "
            "massive burst DPS, with a brutal 20% XP rate penalty. Dragons CANNOT "
            "join parties; multiple unpartied Dragons fight together in the boss "
            "room while a Bard's room-wide songs buff every unpartied Dragon."
        ),
    },
    "wolf": {
        "name": "Dire Wolf Form",
        "role": "Fast Skirmisher",
        "dps_mult": 1.4,
        "tank_mitigation_pct": 15,
        "effective_hp_mult": 1.2,
        "xp_rate_mult": 1.0,
        "can_join_party": True,
        "bard_song_synergy": True,
        "desc": "Swift lupine form for scouting and pack hunting.",
    },
    "bear": {
        "name": "Ironback Bear Form",
        "role": "Frontline Bruiser",
        "dps_mult": 1.3,
        "tank_mitigation_pct": 35,
        "effective_hp_mult": 1.8,
        "xp_rate_mult": 0.90,
        "can_join_party": True,
        "bard_song_synergy": True,
        "desc": "Heavy ursine form for soaking dungeon hits.",
    },
    "human": {
        "name": "Natural Form",
        "role": "Normal",
        "dps_mult": 1.0,
        "tank_mitigation_pct": 0,
        "effective_hp_mult": 1.0,
        "xp_rate_mult": 1.0,
        "can_join_party": True,
        "bard_song_synergy": True,
        "desc": "Your natural unshifted form.",
    },
}


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")


def _parse_ability_invocation(raw: str) -> tuple[str, str]:
    """
    Parse classic IoM invocation syntax:
      'mold lava' breastplate  -> ('mold lava', 'breastplate')
      'reincarnate' at playbot -> ('reincarnate', 'at playbot')
      'shapeshift' dragon      -> ('shapeshift', 'dragon')
      mold_lava                -> ('mold_lava', '')
      shapeshift dragon        -> ('shapeshift', 'dragon')
    """
    s = raw.strip()
    if not s:
        return "", ""
    m = re.match(r"""^['"]([^'"]+)['"]\s*(.*)$""", s)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    if " at " in s.lower():
        idx = s.lower().index(" at ")
        return s[:idx].strip(), s[idx + 1:].strip()
    parts = s.split()
    # Try longest prefix match against known skills/spells
    for n in range(min(4, len(parts)), 0, -1):
        cand = _slugify(" ".join(parts[:n]))
        if (
            cand in WILDCHILD_SPELLS
            or cand in WILDCHILD_SKILLS
            or cand in (
                "dragon_form",
                "create_navigation_stone",
                "create_lodestone",
                "chalk_mark",
                "trap_lodestone",
                "reincarnate",
                "shapeshift",
                "shape_shift",
                "repair",
                "allegory_of_athol",
                "raise_abomination",
                "mold_lava",
                "corpse_harvest",
                "use_lodestone",
                "bind_lodestone",
            )
        ):
            return " ".join(parts[:n]), " ".join(parts[n:])
    return parts[0], " ".join(parts[1:])


def _ensure_player_dict(caller) -> dict:
    raw_skills = caller.db.v5_skills
    skills = dict(raw_skills) if raw_skills else {}
    level = int(getattr(caller.db, "level", None) or 1)
    copper = getattr(caller.db, "v5_copper", None)
    if copper is None:
        copper = max(5000, level * 500)
        caller.db.v5_copper = copper
    race = str(getattr(caller.db, "race", None) or "human").lower()
    hp = int(getattr(caller.db, "hp", None) or 100)
    max_hp = int(getattr(caller.db, "max_hp", None) or 100)
    sp = int(getattr(caller.db, "sp", None) or 100)
    max_sp = int(getattr(caller.db, "max_sp", None) or 100)
    ep = int(getattr(caller.db, "ep", None) or 100)
    max_ep = int(getattr(caller.db, "max_ep", None) or 100)
    raw_overcaps = caller.db.v5_overcaps
    overcaps = dict(raw_overcaps) if raw_overcaps else {}
    return {
        "name": caller.key,
        "level": level,
        "race": race,
        "copper": int(copper),
        "skills": skills,
        "hp": hp,
        "max_hp": max_hp,
        "sp": sp,
        "max_sp": max_sp,
        "ep": ep,
        "max_ep": max_ep,
        "overcaps": overcaps,
        "guild": str(getattr(caller.db, "guild", None) or "adventurer"),
        "location": getattr(caller.location, "key", "Valenholm Central Square") if caller.location else "Valenholm",
    }


def _sync_player_dict(caller, state: dict) -> None:
    caller.db.v5_skills = dict(state.get("skills", {}))
    if "copper" in state:
        caller.db.v5_copper = int(state["copper"])
    for attr in ("hp", "max_hp", "sp", "max_sp", "ep", "max_ep"):
        if attr in state:
            setattr(caller.db, attr, int(state[attr]))
    if "overcaps" in state:
        caller.db.v5_overcaps = dict(state["overcaps"])


def _get_cooldown_tracker(caller) -> ConsumableCooldownTracker:
    tracker = getattr(caller.ndb, "v5_cooldown_tracker", None)
    if not isinstance(tracker, ConsumableCooldownTracker):
        tracker = ConsumableCooldownTracker()
        caller.ndb.v5_cooldown_tracker = tracker
    return tracker


def _get_or_create_dock_room(dock_key: str):
    info = FERRY_DOCKS[dock_key]
    area_room_key = info["area_room_key"]
    matches = ObjectDB.objects.filter(db_tags__db_key__iexact=area_room_key)
    if matches.exists():
        return matches.first()
    room = create_object("typeclasses.rooms.Room", key=info["landing_name"])
    room.db.desc = info["desc"]
    room.db.ferry_dock = dock_key
    room.tags.add(area_room_key, category="ferry_dock")
    return room


def _detect_current_dock(caller) -> str:
    loc = getattr(caller, "location", None)
    if loc is not None:
        dock_attr = getattr(loc.db, "ferry_dock", None)
        if dock_attr in FERRY_DOCKS:
            return dock_attr
        loc_tags = {t.lower() for t in loc.tags.all()}
        for dk, info in FERRY_DOCKS.items():
            if info["area_room_key"].lower() in loc_tags:
                return dk
    return "valenholm_docks"


def _apply_shapeshift(caller, form_key: str) -> str:
    fk = form_key.strip().lower()
    if fk in ("dragon_lord", "dragonlord", "wyrm", "wyrmshifter"):
        fk = "dragon"
    elif fk in ("unshift", "none", "normal", "revert"):
        fk = "human"
    if fk not in SHAPESHIFT_FORMS:
        return f"Unknown form '{form_key}'. Available forms: {', '.join(sorted(SHAPESHIFT_FORMS.keys()))}."
    form = SHAPESHIFT_FORMS[fk]
    caller.db.v5_form = fk
    caller.db.can_join_party = form["can_join_party"]
    return (
        f"[SHAPESHIFT] You shift into {form['name']} ({form['role']}).\n"
        f"  DPS={form['dps_mult']}x | Tank Mitigation={form['tank_mitigation_pct']}% | "
        f"Effective HP={form['effective_hp_mult']}x | XP Rate={int(form['xp_rate_mult'] * 100)}%\n"
        f"  can_join_party={form['can_join_party']} | Room-Wide Bard Song Synergy={form['bard_song_synergy']}\n"
        f"  {form['desc']}"
    )


class CmdCast(Command):
    """
    Cast any spell in the HOLM / Wildchild spell library.

    Usage:
      cast '<spell name>' [at <target> | <args>]
      cast <spell_name> [args]

    Examples:
      cast 'mold lava' breastplate
      cast 'reincarnate' at playbot_09 player
      cast 'raise abomination'
      cast 'create navigation stone' circle
      cast 'dragon form'
    """

    key = "cast"
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        raw = self.args.strip()
        if not raw:
            sample = ", ".join(sorted(WILDCHILD_SPELLS.keys())[:10])
            self.caller.msg(
                f"Usage: cast '<spell name>' [at <target> | <args>]\n"
                f"Library size: {len(WILDCHILD_SPELLS)} spells (e.g. {sample}).\n"
                "Type 'help <spell name>' for exact cast syntax."
            )
            return
        name, rest = _parse_ability_invocation(raw)
        slug = _slugify(name)
        state = _ensure_player_dict(self.caller)

        # Special canonical spell behaviors
        if slug == "dragon_form":
            self.caller.msg(_apply_shapeshift(self.caller, "dragon"))
            return

        if slug == "reincarnate":
            rest_lower = rest.lower()
            provider = "player" if "player" in rest_lower or "healer" in rest_lower else "npc"
            target = rest.replace("at ", "").replace("player", "").replace("npc", "").strip() or self.caller.key
            res = request_guild_master_service("reincarnate", provider=provider, player=state)
            if not res.get("ok"):
                self.caller.msg(f"[CAST REINCARNATE REFUSED] {res['message']} (reason={res.get('reason')})")
                return
            self.caller.msg(
                f"[CAST REINCARNATE OK] Living Healer casts 'reincarnate' at {target} "
                f"(fee={res['cost_copper']} copper, XP share awarded to Healer)."
            )
            return

        if slug in ("create_navigation_stone", "create_lodestone", "create_nav_stone"):
            glyph = rest.strip() or "circle"
            stone = make_lodestone("choice", "indigo", destination=f"{state['location']} [chalk:{glyph}]")
            bind_choice_lodestone(stone, f"{state['location']} [chalk:{glyph}]")
            self.caller.db.v5_lodestone = stone
            self.caller.msg(
                f"[CAST CREATE NAVIGATION STONE] You shape an {stone['color']} choice lodestone "
                f"bound to chalk sigil '{glyph}' in {state['location']} ({stone.get('charges', 0)} uses left)."
            )
            return

        if slug == "mold_lava":
            gear_slug = "lava_breastplate"
            if "sword" in rest.lower():
                gear_slug = "lava_greatsword"
            elif "helm" in rest.lower():
                gear_slug = "lava_helm"
            elif "shield" in rest.lower():
                gear_slug = "lava_shield"
            mastery_pct = float(state["skills"].get("mold_lava", 70.0))
            gear = create_reboot_gear(gear_slug, mastery_pct=mastery_pct)
            self.caller.msg(
                f"[CAST MOLD LAVA] Forged {gear['name']} (AC +{gear['ac_bonus']}, dmg +{gear['damage_bonus']}, "
                f"{gear['weight_kg']} kg, reboot_bound={gear['reboot_bound']}). {gear['crumbles_msg']}"
            )
            return

        if slug in ("raise_abomination", "raise_vampire", "raise_mummy", "raise_zombie", "raise_wraith"):
            fam_key = slug.replace("raise_", "")
            fams = SNOOP_NECROMANCER_SPEC["familiars"]
            fam = fams.get(fam_key) or fams.get("abomination")
            skills = dict(state["skills"])
            skills.setdefault(slug, 80.0)
            ev = evaluate_ability(slug, skills) if slug in WILDCHILD_SPELLS else None
            cap = fam["max_level"] if fam else 75
            role = fam.get("role", "undead familiar") if fam else "undead familiar"
            pwr = ev["effective_power"] if ev else 85.0
            self.caller.msg(
                f"[CAST {name.upper()}] Snoop Necromancer ritual raises {fam_key} ({role}, level cap {cap}, power={pwr}). "
                f"Flesh-molding rituals available: {', '.join(SNOOP_NECROMANCER_SPEC['flesh_molding_rituals'].keys())}."
            )
            return

        if slug in WILDCHILD_SPELLS:
            skills = dict(state["skills"])
            skills.setdefault(slug, 80.0)
            ev = evaluate_ability(slug, skills)
            target_txt = f" ({rest})" if rest else ""
            self.caller.msg(
                f"[CAST {ev['name'].upper()}]{target_txt} guild={ev['guild']} | dmg={ev['damage_type']} | "
                f"power={ev['effective_power']} | mana={ev['effective_mana_cost']} | "
                f"rounds={ev['effective_cast_rounds']} | crit={ev['crit_chance']:.2f} | misfire={ev['misfire_chance']:.2f}"
            )
            return

        # Fallback to legacy world.spells if present
        try:
            from world.spells import SPELLS
            if slug in SPELLS:
                sp = SPELLS[slug]
                self.caller.msg(f"[CAST {sp.get('name', name).upper()}] {sp.get('desc', 'Spell cast successfully.')}")
                return
        except Exception:
            pass

        matches = [k for k in WILDCHILD_SPELLS if slug in k][:6]
        self.caller.msg(
            f"Unknown spell '{name}'. Closest Wildchild spells: {', '.join(matches) or 'none'}. "
            "Use: cast '<spell name>' [at <target>]"
        )


class CmdUse(Command):
    """
    Use any skill in the HOLM / Wildchild skill library.

    Usage:
      use '<skill name>' [at <target> | <args>]
      use <skill_name> [args]

    Examples:
      use 'shapeshift' dragon
      use 'allegory of athol'
      use 'chalk mark' circle
      use 'trap lodestone' at Boss Guard
      use 'corpse harvest'
      use 'repair' npc
    """

    key = "use"
    locks = "cmd:all()"
    help_category = "Skills"

    def func(self):
        raw = self.args.strip()
        if not raw:
            sample = ", ".join(sorted(WILDCHILD_SKILLS.keys())[:10])
            self.caller.msg(
                f"Usage: use '<skill name>' [at <target> | <args>]\n"
                f"Library size: {len(WILDCHILD_SKILLS)} skills (e.g. {sample}).\n"
                "Type 'help <skill name>' for exact use syntax."
            )
            return
        name, rest = _parse_ability_invocation(raw)
        slug = _slugify(name)
        state = _ensure_player_dict(self.caller)

        # Shapeshifter forms (including Dragon Lord!)
        if slug in ("shapeshift", "shape_shift"):
            form = rest.strip() or "dragon"
            self.caller.msg(_apply_shapeshift(self.caller, form))
            return

        # Chalk sigil floor anchoring (Navigation >= 60%)
        if slug in ("chalk_mark", "chalk"):
            parts = rest.strip().lower().split()
            loc = self.caller.location
            sigils = dict(getattr(loc.db, "v5_chalk_sigils", None) or {}) if loc else {}
            if parts and parts[0] == "scuff" and len(parts) > 1:
                glyph = parts[1]
                sigils.pop(glyph, None)
                if loc:
                    loc.db.v5_chalk_sigils = sigils
                self.caller.msg(f"[USE CHALK MARK] You scuff out the chalk '{glyph}' sigil.")
                return
            glyph = parts[0] if parts else "circle"
            nav_pct = float(state["skills"].get("navigation", 0.0))
            sigils[glyph] = {"author": self.caller.key, "nav_pct": nav_pct}
            if loc:
                loc.db.v5_chalk_sigils = sigils
            self.caller.db.v5_last_chalk = {"glyph": glyph, "room": state["location"]}
            note = (
                "Navigation >= 60%: you can now cast 'create navigation stone' to bind a lodestone to this chalk sigil for the reboot."
                if nav_pct >= 60.0
                else "Train Navigation to 60% at the Navigator Guild Master to anchor lodestones to chalk sigils."
            )
            self.caller.msg(f"[USE CHALK MARK] Drawn '{glyph}' sigil in {state['location']}. {note}")
            return

        # Lodestone activation
        if slug in ("use_lodestone", "lodestone"):
            stone = self.caller.db.v5_lodestone or make_lodestone("adventurer_guild", "green")
            res = use_lodestone(stone)
            self.caller.db.v5_lodestone = stone
            self.caller.msg(
                f"[USE LODESTONE] Destination: {res.get('destination')} | uses_left={res.get('charges_left', res.get('charges', 0))}"
            )
            return

        # Trap Assassin Corrupted Trap Lodestone
        if slug in ("trap_lodestone", "corrupt_lodestone", "trap_lore"):
            trap_pct = max((float(v) for k, v in state["skills"].items() if "trap" in k.lower()), default=0.0)
            target = rest.replace("at ", "").strip() or "Boss Guard"
            if trap_pct < 60.0:
                self.caller.msg(
                    f"[USE TRAP LODESTONE] Requires Trap Lore 60% (you have {trap_pct:.0f}%). "
                    "Train at the Trap Assassin Guild Master in Central Square."
                )
                return
            self.caller.msg(
                f"[USE TRAP LODESTONE] Corrupted lodestone hurled at {target}! "
                "3-second rising hum warning ('kick stone' reaction window) before banishing target to the bound room. "
                "PvE banishes boss adds cleanly; banishing a non-PK player into a lethal boss room flags Outlaw manslaughter."
            )
            return

        # Bard / Acrobat room-wide song (explicitly buffs unpartied Dragons in the room!)
        if slug in ("allegory_of_athol", "tale_of_achman", "battle_hymn"):
            skills = dict(state["skills"])
            skills.setdefault(slug, 95.0)
            ev = evaluate_ability(slug, skills) if slug in WILDCHILD_SKILLS else {"name": name, "effective_power": 45.0, "effective_duration_rounds": 8}
            self.caller.msg(
                f"[USE {ev['name'].upper()}] Room-wide Bard/Acrobat song resonates across {state['location']}! "
                f"power={ev['effective_power']} | duration={ev['effective_duration_rounds']} rounds | "
                "+5% over-cap song bonus | Room-wide aura buffs ALL unpartied Dragon Lords in the room (+28% DPS, +12% AC, no party or healer required)."
            )
            return

        # Blacksmith repair (NPC fallback vs player undercut)
        if slug == "repair":
            provider = "player" if "player" in rest.lower() else "npc"
            res = request_guild_master_service("repair", provider=provider, player=state)
            self.caller.msg(
                f"[USE REPAIR] {res.get('message')} (provider={provider}, cost={res.get('cost_copper')} copper)"
            )
            return

        # Necromancer corpse harvest / flesh molding
        if slug == "corpse_harvest":
            rituals = ", ".join(SNOOP_NECROMANCER_SPEC["flesh_molding_rituals"].keys())
            self.caller.msg(
                f"[USE CORPSE HARVEST] Preserved corpse molded into a flesh lump for your undead familiar. "
                f"Available Snoop Necromancer rituals: {rituals}."
            )
            return

        # General Wildchild skill evaluation
        if slug in WILDCHILD_SKILLS:
            skills = dict(state["skills"])
            skills.setdefault(slug, 80.0)
            ev = evaluate_ability(slug, skills)
            target_txt = f" ({rest})" if rest else ""
            self.caller.msg(
                f"[USE {ev['name'].upper()}]{target_txt} guild={ev['guild']} | dmg={ev['damage_type']} | "
                f"power={ev['effective_power']} | ep={ev['effective_ep_cost']} | "
                f"rounds={ev['effective_cast_rounds']} | crit={ev['crit_chance']:.2f}"
            )
            return

        matches = [k for k in WILDCHILD_SKILLS if slug in k][:6]
        self.caller.msg(
            f"Unknown skill '{name}'. Closest Wildchild skills: {', '.join(matches) or 'none'}. "
            "Use: use '<skill name>' [at <target>]"
        )


class CmdParty(Command):
    """
    Create or join an adventuring party (enforces Dragon Lord can_join_party=False).

    Usage:
      party status
      party join <player>
    """

    key = "party"
    locks = "cmd:all()"
    help_category = "Social"

    def func(self):
        form_key = str(getattr(self.caller.db, "v5_form", None) or "human")
        form = SHAPESHIFT_FORMS.get(form_key, SHAPESHIFT_FORMS["human"])
        arg = self.args.strip()
        if not form["can_join_party"]:
            self.caller.msg(
                f"[PARTY BLOCKED] You are in {form['name']} (can_join_party=False). "
                "Dragons cannot join parties. Fight unpartied in the same boss room with other Dragons "
                "and let a room-wide Bard song buff everyone."
            )
            return
        self.caller.msg(
            f"[PARTY] Current form: {form['name']} (can_join_party=True). Command: {arg or 'status'}."
        )


class CmdAchman(Command):
    """
    Ask Achman the Judge for solo guidance or newbie direction.

    Usage:
      achman
      achman <topic>
      ask achman <topic>
    """

    key = "achman"
    aliases = ["ask achman"]
    locks = "cmd:all()"
    help_category = "HOLM Guide"

    def func(self):
        state = _ensure_player_dict(self.caller)
        query = self.args.strip()
        if not query:
            self.caller.msg(greet_player(state))
            return
        self.caller.msg(ask_achman(query, state))


class CmdHolmHelp(DefaultCmdHelp):
    """
    Universal HOLM help covering world topics, all Wildchild spells/skills (with
    exact cast/use syntax), and standard Evennia commands.

    Usage:
      help
      help <topic | skill | spell>
    """

    key = "help"
    aliases = ["helpv5", "holmhelp", "?"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        topic = self.args.strip()
        cmdname = (self.cmdstring or "help").lower()
        if not topic:
            self.caller.msg(render_help(None))
            return
        slug = _slugify(topic)
        # Check Wildchild spells and skills for exact cast/use syntax
        if slug in WILDCHILD_SPELLS:
            sp = WILDCHILD_SPELLS[slug]
            pretty = sp.get("name", topic).lower()
            self.caller.msg(
                f"[HELP SPELL: {sp.get('name', topic)}]\n"
                f"  Syntax: cast '{pretty}' [at <target>]\n"
                f"  Guild: {sp.get('guild')} | Damage: {sp.get('damage_type')} | Base Mana: {sp.get('mana_cost')}\n"
                f"  {sp.get('desc', 'Wildchild spell.')}"
            )
            return
        if slug in WILDCHILD_SKILLS:
            sk = WILDCHILD_SKILLS[slug]
            pretty = sk.get("name", topic).lower()
            self.caller.msg(
                f"[HELP SKILL: {sk.get('name', topic)}]\n"
                f"  Syntax: use '{pretty}' [at <target> | <args>]\n"
                f"  Guild: {sk.get('guild')} | Base EP: {sk.get('ep_cost')}\n"
                f"  {sk.get('desc', 'Wildchild skill.')}"
            )
            return
        if slug in ("shapeshift", "dragon_lord", "dragon_form"):
            self.caller.msg(
                "[HELP SHAPESHIFT / DRAGON LORD]\n"
                "  Syntax: use 'shapeshift' dragon  (or: cast 'dragon form')\n"
                "  Role: Super-Tank + Insane DPS, brutal 20% XP rate penalty, can_join_party=False.\n"
                "  Multiple unpartied Dragons fight together in boss rooms; a Bard's room-wide songs buff them all."
            )
            return
        rendered = render_help(topic)
        if cmdname in ("helpv5", "holmhelp") or (
            "Unknown help topic" not in rendered and "No specific topic" not in rendered
        ):
            self.caller.msg(rendered)
            return
        super().func()


class CmdPickRace(Command):
    """
    Pick one of the 27 playable HOLM starter races.

    Usage:
      pickrace [all | <race>]
    """

    key = "pickrace"
    aliases = ["chooserace"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        arg = self.args.strip().lower()
        if not arg:
            self.caller.msg(format_race_menu(show_all=False))
            return
        if arg == "all":
            self.caller.msg(format_race_menu(show_all=True))
            return
        try:
            picked = choose_race(arg)
        except Exception as err:
            self.caller.msg(f"Could not pick race '{arg}': {err}")
            return
        race_key = picked["race_key"]
        self.caller.db.race = race_key
        brief = format_arrival_brief(self.caller.key, race_key)
        traits = "\n".join(format_race_traits_lines(race_key))
        caps = format_racial_caps_line(race_key)
        self.caller.msg(f"{brief}\n{caps}\n{traits}")


class CmdRaceInfo(Command):
    """
    Inspect full Wildchild race traits, XP rate, Charisma, caps, and vulnerabilities.

    Usage:
      raceinfo [race]
    """

    key = "raceinfo"
    aliases = ["racetraits"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        arg = self.args.strip().lower() or str(getattr(self.caller.db, "race", None) or "human")
        try:
            profile = get_race_full_profile(arg)
        except Exception as err:
            self.caller.msg(f"Unknown race '{arg}': {err}")
            return
        lines = format_race_traits_lines(profile["key"])
        caps = format_racial_caps_line(profile["key"])
        cha_mod = get_racial_charisma_mod(profile["key"])
        sample_xp = apply_racial_xp_rate(profile["key"], 1000)
        lines.append(f"Charisma modifier: {cha_mod:+d} | 1000 base XP -> {sample_xp} XP")
        lines.append(caps)
        self.caller.msg("\n".join(lines))


class CmdQuaff(Command):
    """
    Drink a potion or Legendary Elixir (respecting separate cooldown lanes).

    Usage:
      quaff <potion> [target_skill]
    """

    key = "quaff"
    aliases = ["drink"]
    locks = "cmd:all()"
    help_category = "Consumables"

    def func(self):
        raw = self.args.strip()
        if not raw:
            names = ", ".join(sorted(k for k, v in ALL_CONSUMABLES.items() if v.get("lane") != "scroll"))
            self.caller.msg(f"Usage: quaff <potion> [target_skill]\nAvailable: {names}")
            return
        parts = raw.split()
        item_key = parts[0].lower()
        target_skill = parts[1].lower() if len(parts) > 1 else None
        if target_skill is None and "hell" in item_key:
            target_skill = "sword_mastery"
        state = _ensure_player_dict(self.caller)
        tracker = _get_cooldown_tracker(self.caller)
        res = use_consumable(item_key, tracker, state, now=time.time(), target_skill=target_skill)
        _sync_player_dict(self.caller, state)
        if res.get("ok"):
            self.caller.msg(
                f"[QUAFF OK] {res['message']} (lane={res['lane']}, cooldown={res['cooldown_s']:.1f}s)"
            )
        else:
            self.caller.msg(
                f"[QUAFF BLOCKED] {res['message']} (reason={res.get('reason')}, ready_in={res.get('ready_in_s', 0.0):.1f}s)"
            )



class CmdReadScroll(Command):
    """
    Read a magical scroll (separate scroll cooldown lane with dynamic modifiers).

    Usage:
      read <scroll> [modifier]
      readscroll <scroll> [modifier]
    """

    key = "read"
    aliases = ["readscroll", "recite"]
    locks = "cmd:all()"
    help_category = "Consumables"

    def func(self):
        raw = self.args.strip()
        if not raw:
            scrolls = ", ".join(sorted(k for k, v in ALL_CONSUMABLES.items() if v.get("lane") == "scroll"))
            self.caller.msg("Usage: read <scroll> [modifier]\nScrolls: " + scrolls)
            return
        parts = raw.split()
        scroll_key = parts[0].lower()
        mod_key = parts[1].lower() if len(parts) > 1 else None
        state = _ensure_player_dict(self.caller)
        tracker = _get_cooldown_tracker(self.caller)
        now = time.time()
        if mod_key:
            try:
                tracker.add_modifier(make_modifier(mod_key, now=now))
            except Exception:
                pass
        res = use_consumable(scroll_key, tracker, state, now=now)
        _sync_player_dict(self.caller, state)
        if res.get("ok"):
            self.caller.msg(
                f"[SCROLL OK] {res['message']} (lane={res['lane']}, cooldown={res['cooldown_s']:.1f}s)"
            )
        else:
            self.caller.msg(
                f"[SCROLL BLOCKED] {res['message']} (reason={res.get('reason')}, ready_in={res.get('ready_in_s', 0.0):.1f}s)"
            )


class CmdThrow(Command):
    """
    Throw a weaponized consumable (Healing Potion vs Undead, Undead Bomb AoE).

    Usage:
      throw <item> [target_name] [undead|living]
    """

    key = "throw"
    aliases = ["hurl"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        parts = self.args.strip().split()
        if not parts:
            self.caller.msg("Usage: throw <item_key> [target_name] [undead|living]")
            return
        item_key = parts[0].lower()
        target_name = parts[1] if len(parts) > 1 else "Restless Skeleton"
        kind_flag = parts[2].lower() if len(parts) > 2 else "undead"
        is_undead = kind_flag != "living"
        target_profile = {"name": target_name, "is_undead": is_undead, "hp": 250}
        room_targets = [
            target_profile,
            {"name": "Risen Ghoul", "is_undead": True, "hp": 200},
            {"name": "Valenholm Scout", "is_undead": False, "hp": 120},
        ]
        state = _ensure_player_dict(self.caller)
        skill_pct = float(state["skills"].get("alchemy", 60.0))
        res = throw_consumable(item_key, target_profile, room_targets=room_targets, skill_pct=skill_pct)
        if res.get("ok"):
            self.caller.msg(
                f"[THROW OK] {res['message']} | total_damage={res['total_damage']} | "
                f"undead_hits={res['undead_hit_count']} | living_misted={res['living_misted_count']}"
            )
        else:
            self.caller.msg(f"[THROW FAILED] {res.get('message')}")


class CmdCraft(Command):
    priority = 1
    """
    Craft an Alchemy, Poisoncraft, or Bartender concoction.

    Usage:
      craft [recipe_key]
    """

    key = "craft"
    aliases = ["brew", "concoct"]
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        arg = self.args.strip().lower()
        if not arg:
            sample = ", ".join(sorted(CRAFT_RECIPES.keys())[:12])
            self.caller.msg(
                f"Alchemy, Poisoncraft & Bartender crafting ({len(CRAFT_RECIPES)} recipes). "
                f"Sample: {sample}. Usage: craft <recipe_key>"
            )
            return
        if arg not in CRAFT_RECIPES:
            self.caller.msg("Unknown recipe '" + arg + "'. Try: " + ", ".join(sorted(CRAFT_RECIPES.keys())[:10]))
            return
        recipe = CRAFT_RECIPES[arg]
        inv = {k: max(3, int(v)) for k, v in recipe["reagents"].items()}
        state = _ensure_player_dict(self.caller)
        skill_pct = float(state["skills"].get(recipe["guild"], 65.0))
        res = craft_concoction(arg, inv, skill_pct=skill_pct, mastery_pct=40, rng_roll=0.5)
        if res.get("ok"):
            self.caller.msg(
                f"[CRAFT OK] {res['message']} (guild={res['guild']}, quality={res['item']['quality']}, potency={res['item']['potency']})"
            )
        else:
            self.caller.msg(f"[CRAFT FAILED] {res.get('message')}")


class CmdGraft(Command):
    """
    Graft a catalyst onto a crafted concoction (e.g. healing_potion + sanctified_salt -> undead_bomb).

    Usage:
      graft <base_item> <catalyst>
    """

    key = "graft"
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        parts = self.args.strip().lower().split()
        if len(parts) < 2:
            self.caller.msg("Usage: graft <base_item> <catalyst> (e.g. graft healing_potion sanctified_salt)")
            return
        state = _ensure_player_dict(self.caller)
        skill_pct = float(state["skills"].get("alchemy", 65.0))
        res = graft_concoction(parts[0], parts[1], skill_pct=skill_pct, mastery_pct=40, rng_roll=0.5)
        if res.get("ok"):
            self.caller.msg(
                f"[GRAFT OK] {res['message']} (output={res['output_key']}, quality={res['quality']})"
            )
        else:
            self.caller.msg(f"[GRAFT FAILED] {res.get('message')}")


class CmdFerry(Command):
    priority = 105
    """
    List island ferry departures or sail across all 9 archipelago docks.

    Usage:
      ferry [destination]
      sail <destination>
    """

    key = "sail"
    aliases = ["boardferry"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        dest = self.args.strip()
        state = _ensure_player_dict(self.caller)
        origin_dock = _detect_current_dock(self.caller)
        if not dest:
            deps = get_ferry_departures(origin_dock, level=state["level"])
            lines = [f"Island Ferries from {FERRY_DOCKS[origin_dock]['name']} (free for Lv 1 to 5):"]
            for d in deps:
                lines.append(
                    f"  - {d['destination_name']} ({d['destination_dock']}): "
                    f"{d['fare_copper']} copper, {d['crossing_seconds']}s via {d['vessel_name']}"
                )
            lines.append("All 9 docks: " + ", ".join(sorted(FERRY_DOCKS.keys())))
            self.caller.msg("\n".join(lines))
            return
        from world.island_ferries import resolve_dock
        resolved_dest = resolve_dock(dest)
        if resolved_dest and resolved_dest == origin_dock:
            dest_room = _get_or_create_dock_room(resolved_dest)
            if dest_room and self.caller.location != dest_room:
                self.caller.move_to(dest_room, quiet=True)
            self.caller.msg(f"[FERRY] You step onto the pier at {FERRY_DOCKS[resolved_dest]['name']} (dock={resolved_dest}, room={dest_room.key}).")
            return
        res = board_ferry(state, dest, origin=origin_dock)
        if not res.get("ok"):
            res = board_ferry(state, dest, origin="valenholm_docks")
        if not res.get("ok"):
            self.caller.msg(f"[FERRY] {res.get('message', 'No ferry route found.')}")
            return
        _sync_player_dict(self.caller, state)
        dest_dock_key = res["destination_dock"]
        dest_room = _get_or_create_dock_room(dest_dock_key)
        if dest_room and self.caller.location != dest_room:
            self.caller.move_to(dest_room, quiet=True)
        self.caller.msg(
            f"[FERRY] {res['message']} (fare={res['fare_paid_copper']} copper, dock={dest_dock_key}, room={dest_room.key})"
        )


class CmdPlaza(Command):
    """
    Inspect the 25 Guild Masters stationed at Valenholm Central Square (I_15_26).

    Usage:
      plaza [guild]
    """

    key = "plaza"
    aliases = ["guildmasters"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        query = self.args.strip().lower()
        masters = list_central_square_masters()
        if query:
            slug = resolve_guild_master(query)
            if slug and slug in CENTRAL_SQUARE_GUILD_MASTERS:
                m = CENTRAL_SQUARE_GUILD_MASTERS[slug]
                self.caller.msg(
                    f"[PLAZA] {m['master_name']} ({m['guild_name']}, slug={slug}) at Valenholm Central Square (I_15_26). "
                    f"Skills: {', '.join(m.get('trains', []))} | Services: {', '.join(m.get('services', []))}"
                )
                return
        lines = [f"Valenholm Central Square Guild Plaza ({len(masters)} Guild Masters stationed at I_15_26):"]
        for m in masters:
            lines.append(f"  - {m['guild']:18s} : {m['master_name']} ({m['guild_name']})")
        lines.append("Train any skill with: train <guild> <skill> [points]")
        self.caller.msg("\n".join(lines))


class CmdTrain(Command):
    """
    Train a guild skill at Central Square Guild Masters Plaza (with threshold unlocks).

    Usage:
      train <guild> <skill> [points]
    """

    key = "train"
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        parts = self.args.strip().lower().split()
        if len(parts) < 2:
            self.caller.msg(
                "Usage: train <guild> <skill> [points] "
                "(e.g. train warrior parry 15 | train navigator navigation 60 | train trap_assassin trap_lore 60)"
            )
            return
        guild, skill = parts[0], parts[1]
        points = 10.0
        if len(parts) >= 3:
            try:
                points = float(parts[2])
            except ValueError:
                points = 10.0
        state = _ensure_player_dict(self.caller)
        res = train_at_guild_master(state, guild, skill, points=points)
        if not res.get("ok") and "_" in skill:
            res = train_at_guild_master(state, guild, skill.replace("_", " "), points=points)
        _sync_player_dict(self.caller, state)
        if res.get("ok"):
            unlocks = [a.get("message", str(a)) if isinstance(a, dict) else str(a) for a in (res.get("announcements") or res.get("unlocks") or [])]
            unlock_txt = " [UNLOCK] " + " | ".join(str(u) for u in unlocks) if unlocks else ""
            self.caller.msg(
                f"[TRAIN OK] {res['message']} (skill={skill} now {res.get('after', 0.0):.0f}%, cost={res['cost_copper']} copper){unlock_txt}"
            )
        else:
            self.caller.msg(f"[TRAIN FAILED] {res.get('message')} (reason={res.get('reason')})")


class CmdService(Command):
    """
    Request a guild service (NPC Guild Master fallback vs cheaper/free player).

    Usage:
      service <service_name> [npc|player] [friend]
    """

    key = "service"
    aliases = ["guildservice"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        parts = self.args.strip().lower().split()
        if not parts:
            self.caller.msg(
                "Usage: service <service> [npc|player] [friend] | Services: "
                + ", ".join(sorted(GUILD_SERVICES.keys()))
            )
            return
        svc = parts[0]
        provider = parts[1] if len(parts) > 1 and parts[1] in ("npc", "player") else "npc"
        friend = "friend" in parts
        state = _ensure_player_dict(self.caller)
        res = request_guild_master_service(svc, provider=provider, player=state, friend=friend)
        _sync_player_dict(self.caller, state)
        tag = "SERVICE OK" if res.get("ok") else "SERVICE REFUSED"
        self.caller.msg(
            f"[{tag}] {res.get('message')} (provider={provider}, cost={res.get('cost_copper')})"
        )


class CmdGuildTree(Command):
    """
    Inspect the 145-guild Wildchild & HOLM mastery tree.

    Usage:
      guildtree [guild_slug]
    """

    key = "guildtree"
    aliases = ["gtree"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        query = self.args.strip().lower()
        if not query:
            self.caller.msg(
                f"[GUILD TREE] {len(WILDCHILD_GUILDS)} guilds, {len(WILDCHILD_SKILLS)} skills, "
                f"{len(WILDCHILD_SPELLS)} spells, {len(MASTERY_LINKS)} masteries, "
                f"{len(CROSS_SKILL_SYNERGIES)} synergies, {len(REBOOT_BOUND_GEAR)} reboot-bound items. "
                "Usage: guildtree <guild_slug>"
            )
            return
        g = WILDCHILD_GUILDS.get(query)
        if not g:
            matches = [k for k in WILDCHILD_GUILDS if query in k][:8]
            self.caller.msg(f"Guild '{query}' not found. Closest: {', '.join(matches) or 'none'}")
            return
        lines = [
            f"[GUILD] {g['name']} (HOLM: {g.get('holm_name', g['name'])}, root={g.get('alpha_root')}, tier={g.get('tier')}, max_lv={g.get('max_level')})",
            f"  Skills: {', '.join(g.get('skills', [])) or 'none'}",
            f"  Spells: {', '.join(g.get('spells', [])) or 'none'}",
            f"  Masteries: {', '.join(g.get('masteries', [])) or 'none'}",
        ]
        if query in ("necromancer", "necroscope", "high_lich"):
            fams = ", ".join(f"{k}(cap {v['max_level']})" for k, v in SNOOP_NECROMANCER_SPEC["familiars"].items())
            lines.append(f"  Snoop Necromancer Familiars: {fams}")
        if query == "lava_mage":
            lava_items = [k for k, v in REBOOT_BOUND_GEAR.items() if v.get("guild") == "lava_mage"]
            lines.append(f"  Reboot-Bound Lava Gear: {', '.join(lava_items)} (use: cast 'mold lava')")
        if query == "dragon_lord":
            lines.append("  Invoke via: use 'shapeshift' dragon (Super-Tank + Insane DPS, 20% XP, can_join_party=False)")
        self.caller.msg("\n".join(lines))


class CmdAudio(Command):
    """
    Configure HOLM Webclient audio cues (music/SFX volumes, mute, status).

    Usage:
      audio [status|mute|on|music <0-100>|sfx <0-100>]
    """

    key = "audio"
    aliases = ["sound", "music"]
    locks = "cmd:all()"
    help_category = "System"

    def func(self):
        prefs = getattr(self.caller.ndb, "v5_audio_prefs", None)
        if not isinstance(prefs, AudioPreferences):
            prefs = AudioPreferences()
            self.caller.ndb.v5_audio_prefs = prefs
        parts = self.args.strip().lower().split()
        if parts:
            cmd = parts[0]
            if cmd == "mute":
                prefs.muted = True
            elif cmd == "on":
                prefs.muted = False
                prefs.enabled = True
            elif cmd == "music" and len(parts) > 1:
                try:
                    prefs.music_volume = max(0.0, min(1.0, float(parts[1]) / 100.0))
                except ValueError:
                    pass
            elif cmd == "sfx" and len(parts) > 1:
                try:
                    prefs.sfx_volume = max(0.0, min(1.0, float(parts[1]) / 100.0))
                except ValueError:
                    pass
        zone = resolve_zone_track(getattr(self.caller.location, "key", "valenholm"))
        payload = {
            "event": "audio_prefs",
            "enabled": prefs.enabled,
            "muted": prefs.muted,
            "music_volume": round(prefs.music_volume, 2),
            "sfx_volume": round(prefs.sfx_volume, 2),
            "zone_track": zone,
        }
        self.caller.msg(
            text=(
                f"[AUDIO] enabled={prefs.enabled}, muted={prefs.muted}, "
                f"music={int(prefs.music_volume * 100)}%, sfx={int(prefs.sfx_volume * 100)}%, "
                f"zone_track={zone}"
            ),
            audio_cue=payload,
        )


class CmdScales(Command):
    """
    Display canonical HOLM scales (Equipment decay, Hunger, Alignment, AC, Damage, Spellbooks, Rings).

    Usage:
      scales [repair|spellbook]
    """

    key = "scales"
    aliases = ["artifacts"]
    locks = "cmd:all()"
    help_category = "System"

    def func(self):
        arg = self.args.strip().lower()
        if arg == "repair":
            item = {"name": "Valenholm Steel Longsword", "condition": "Mint", "max_condition": "Brand new"}
            item = decay_equipment(item, steps=4)
            after_decay = (item["condition"], item["max_condition"])
            item = repair_equipment(item, steps=3, method="repair")
            after_rep = (item["condition"], item["max_condition"])
            self.caller.msg(
                f"[SCALES REPAIR] After decay: current={after_decay[0]}, max={after_decay[1]} | "
                f"After repair: current={after_rep[0]}, max={after_rep[1]}"
            )
            return
        if arg == "spellbook":
            equipped = [
                {"kind": "spellbook", "spell": "identify", "weight_kg": 0.45},
                {"kind": "ring_of_knowledge", "spell": "flame_blade", "weight_kg": 0.45},
            ]
            pct_id = effective_spell_pct(20, equipped, "identify")
            pct_fb = effective_spell_pct(0, equipped, "flame_blade")
            self.caller.msg(
                f"[ARTIFACTS] Spellbooks={len(SPELLBOOKS)}, Rings of Knowledge={len(RINGS_OF_KNOWLEDGE)} (0.45 kg each). "
                f"Effective cast proficiency: identify={pct_id}%, flame_blade={pct_fb}%."
            )
            return
        self.caller.msg(
            f"[SCALES] Condition={len(EQUIPMENT_CONDITION_SCALE)} tiers | Hunger={len(HUNGER_SCALE)} tiers | "
            f"Alignment={len(ALIGNMENT_SCALE)} tiers | AC={len(ARMOR_CLASS_SCALE)} tiers | "
            f"Damage={len(DAMAGE_SCALE)} tiers x {len(DAMAGE_TYPES)} types | "
            f"Spellbooks={len(SPELLBOOKS)} | Rings={len(RINGS_OF_KNOWLEDGE)} | "
            f"Try: scales repair  or  scales spellbook"
        )


class CmdFerryAlias(CmdFerry):
    key = "ferry"
    aliases = []


def v5_commands():
    return [
        CmdFerryAlias(),
        CmdCast(),
        CmdUse(),
        CmdParty(),
        CmdAchman(),
        CmdHolmHelp(),
        CmdPickRace(),
        CmdRaceInfo(),
        CmdQuaff(),
        CmdReadScroll(),
        CmdThrow(),
        CmdCraft(),
        CmdGraft(),
        CmdFerry(),
        CmdPlaza(),
        CmdTrain(),
        CmdService(),
        CmdGuildTree(),
        CmdAudio(),
        CmdScales(),
    ]
