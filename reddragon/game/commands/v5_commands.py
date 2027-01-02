"""
Wave 5+7 HOLM unified live Evennia commands using classic Islands of Myth grammar.

Universal world verbs:
  - cast <spell name> [at <target> | <args>]   (live spells first, then learned Wildchild spells)
  - use <item | skill> [at <target> | <args>]  (carried items first, then combat/Wildchild skills)
  - train <skill> | train <guild> <skill> [pts]
  - quaff / drink / read / throw               (operates on real carried inventory objects)
  - craft / graft                              (creates real carried items; falls through to Valenholm recipes)
  - ferry / sail                               (Hell Cinder Ferry in Hell; real dock-to-dock sailing outside Hell)
  - help [topic | skill | spell]
  - achman / pickrace / raceinfo / plaza / service / guildtree / party / audio / scales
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
    resolve_dock,
    resolve_guild_master,
    train_at_guild_master,
)
from world.newbie_onboarding import (
    choose_race,
    format_arrival_brief,
    format_race_menu,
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

# Canonical Shapeshifter forms (invoked via: use 'shapeshift' <form> or cast 'dragon form')
SHAPESHIFT_FORMS = {
    "dragon": {
        "name": "Dragon Lord Form",
        "role": "Super-Tank and Heavy Burst",
        "dps_mult": 3.4,
        "tank_mitigation_pct": 65,
        "effective_hp_mult": 2.8,
        "xp_rate_mult": 0.20,
        "can_join_party": False,
        "bard_song_synergy": True,
        "desc": (
            "Great iron-scaled wings unfurl at your back. You absorb punishing boss blows "
            "and deal devastating burst damage, at the price of a 20% experience rate. "
            "Dragons cannot join parties; fight unpartied alongside other Dragons in the "
            "boss room while a Bard's room-wide songs strengthen every wyrm present."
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
        "desc": "Your frame drops to four paws in a swift lupine form built for scouting and pack hunting.",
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
        "desc": "Thick muscle and heavy hide settle over your shoulders to soak dungeon blows.",
    },
    "human": {
        "name": "Natural Form",
        "role": "Unshifted",
        "dps_mult": 1.0,
        "tank_mitigation_pct": 0,
        "effective_hp_mult": 1.0,
        "xp_rate_mult": 1.0,
        "can_join_party": True,
        "bard_song_synergy": True,
        "desc": "Your natural unshifted form returns.",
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
    for n in range(min(4, len(parts)), 0, -1):
        cand = _slugify(" ".join(parts[:n]))
        if (
            cand in WILDCHILD_SPELLS
            or cand in WILDCHILD_SKILLS
            or cand in (
                "dragon_form",
                "create_navigation_stone",
                "create_lodestone",
                "create_nav_stone",
                "chalk_mark",
                "trap_lodestone",
                "corrupt_lodestone",
                "reincarnate",
                "reborn",
                "shapeshift",
                "shape_shift",
                "repair",
                "allegory_of_athol",
                "tale_of_achman",
                "battle_hymn",
                "raise_abomination",
                "raise_vampire",
                "raise_mummy",
                "raise_zombie",
                "raise_wraith",
                "mold_lava",
                "corpse_harvest",
                "use_lodestone",
                "bind_lodestone",
                "blood_burn",
                "bloodburn",
                "volatile_stance",
                "volatile",
                "channel_void",
                "stabilize_crystal",
                "appraise",
                "shard_of_unbelief",
                "godbane",
                "cleave",
                "backstab",
            )
        ):
            return " ".join(parts[:n]), " ".join(parts[n:])
    return parts[0], " ".join(parts[1:])


def _ensure_player_dict(caller) -> dict:
    """Build a unified character state dict from real Evennia attributes.

    Never auto-grants skills or mints free starter copper. Bridges real
    silver/bronze purse with v5_copper when present, and merges canonical
    db.mastery with db.v5_skills.
    """
    skills: dict[str, float] = {}
    raw_mastery = getattr(caller.db, "mastery", None)
    if hasattr(raw_mastery, "items"):
        for k, v in raw_mastery.items():
            try:
                skills[_slugify(str(k))] = float(v)
            except (TypeError, ValueError):
                pass
    raw_v5 = getattr(caller.db, "v5_skills", None)
    if hasattr(raw_v5, "items"):
        for k, v in raw_v5.items():
            try:
                sk = _slugify(str(k))
                skills[sk] = max(skills.get(sk, 0.0), float(v))
            except (TypeError, ValueError):
                pass

    level = int(getattr(caller.db, "level", None) or 1)
    silver = int(getattr(caller.db, "silver", None) or 0)
    bronze = int(getattr(caller.db, "bronze", None) or 0)
    # The real purse is db.silver/db.bronze (plus legacy db.gold). A cached
    # db.v5_copper went stale after shop trades and could refund spent gold or
    # wipe earned gold when a guild service synced it back.
    legacy_gold = int(getattr(caller.db, "gold", None) or 0)
    copper = max(0, (silver + legacy_gold) * 100 + bronze)

    race = str(getattr(caller.db, "race", None) or "human").lower()
    hp = int(getattr(caller.db, "hp", None) or 100)
    max_hp = int(getattr(caller.db, "max_hp", None) or 100)
    sp = int(getattr(caller.db, "sp", None) or 100)
    max_sp = int(getattr(caller.db, "max_sp", None) or 100)
    ep = int(getattr(caller.db, "ep", None) or 100)
    max_ep = int(getattr(caller.db, "max_ep", None) or 100)
    raw_overcaps = getattr(caller.db, "v5_overcaps", None)
    overcaps = dict(raw_overcaps) if hasattr(raw_overcaps, "items") else {}
    return {
        "name": caller.key,
        "level": level,
        "race": race,
        "copper": copper,
        "skills": skills,
        "hp": hp,
        "max_hp": max_hp,
        "sp": sp,
        "max_sp": max_sp,
        "ep": ep,
        "max_ep": max_ep,
        "overcaps": overcaps,
        "guild": str(getattr(caller.db, "char_class", None) or getattr(caller.db, "guild", None) or "adventurer"),
        "location": getattr(caller.location, "key", "Tidebell Square") if caller.location else "Valenholm",
    }


def _sync_player_dict(caller, state: dict) -> None:
    new_skills = dict(state.get("skills", {}))
    caller.db.v5_skills = new_skills
    mastery = dict(getattr(caller.db, "mastery", None) or {})
    for k, v in new_skills.items():
        mastery[k] = max(float(mastery.get(k, 0.0)), float(v))
    caller.db.mastery = mastery

    if "copper" in state:
        c = max(0, int(state["copper"]))
        if getattr(caller.db, "v5_copper", None) is not None:
            caller.db.v5_copper = c
        caller.db.silver = c // 100
        caller.db.bronze = c % 100
        # Legacy gold was merged into this total, so clear it to avoid counting it twice.
        if int(getattr(caller.db, "gold", None) or 0):
            caller.db.gold = 0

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


def _find_carried_item(caller, query: str):
    """Find a real Evennia object in caller's inventory matching query."""
    q = query.strip().lower()
    q_slug = _slugify(q)
    if not q:
        return None
    for obj in caller.contents:
        cid = _slugify(str(getattr(obj.db, "consumable_id", "") or ""))
        slug = _slugify(str(getattr(obj.db, "item_slug", "") or ""))
        okey = obj.key.lower()
        okey_slug = _slugify(okey)
        aliases = [a.lower() for a in obj.aliases.all()]
        if (
            q == okey
            or q_slug == cid
            or q_slug == slug
            or q_slug == okey_slug
            or q in aliases
            or q_slug in aliases
        ):
            return obj
    for obj in caller.contents:
        if q in obj.key.lower() or q_slug in _slugify(obj.key):
            return obj
    return None


def _spawn_carried_item(
    caller,
    key: str,
    slug: str,
    desc: str,
    consumable_id: str | None = None,
    item_kind: str = "misc",
    extra_attrs: dict | None = None,
):
    """Create a real GameItem inside caller's inventory."""
    obj = create_object("typeclasses.items.GameItem", key=key, location=caller)
    obj.db.desc = desc
    obj.db.item_slug = slug
    obj.db.item_kind = item_kind
    if consumable_id:
        obj.db.consumable_id = consumable_id
    obj.aliases.add(slug)
    if slug.replace("_", " ") != slug:
        obj.aliases.add(slug.replace("_", " "))
    if extra_attrs:
        for k, v in extra_attrs.items():
            setattr(obj.db, k, v)
    return obj


def _is_in_hell(caller) -> bool:
    if getattr(caller.db, "in_hell", False):
        return True
    loc = getattr(caller, "location", None)
    if loc is None:
        return False
    if loc.tags.has(category="hell_id"):
        return True
    return any(t.lower().startswith("hell_") for t in loc.tags.all())


def _find_dock_room(dock_key: str):
    """Locate the real linked dock room in the live DB. Never spawns unlinked stubs."""
    info = FERRY_DOCKS.get(dock_key)
    if not info:
        return None
    area_room_key = info["area_room_key"]
    matches = ObjectDB.objects.filter(db_tags__db_key__iexact=area_room_key)
    if matches.exists():
        return matches.first()
    by_name = ObjectDB.objects.filter(
        db_typeclass_path__icontains="Room",
        db_key__iexact=info["landing_name"],
    )
    if by_name.exists():
        return by_name.first()
    return None


def _detect_current_dock(caller) -> str | None:
    """Return the ferry dock key if caller is standing at a real dock, else None."""
    loc = getattr(caller, "location", None)
    if loc is None:
        return None
    dock_attr = getattr(loc.db, "ferry_dock", None)
    if dock_attr in FERRY_DOCKS:
        return dock_attr
    loc_tags = {t.lower() for t in loc.tags.all()}
    for dk, info in FERRY_DOCKS.items():
        if info["area_room_key"].lower() in loc_tags:
            return dk
    loc_key = (loc.key or "").strip().lower()
    for dk, info in FERRY_DOCKS.items():
        if loc_key in (info["landing_name"].lower(), info["name"].lower()):
            return dk
    return None


def _has_guild_master_here(caller) -> bool:
    loc = getattr(caller, "location", None)
    if loc is None:
        return False
    if loc.tags.has("I_15_26", category="illium_id") or loc.tags.has("i_15_26", category="illium_id"):
        return True
    if "hall of guild masters" in (loc.key or "").lower() or any(name in (loc.key or "").lower() for name in ("tidebell square", "central square")):
        return True
    for obj in loc.contents:
        if "guild master" in (obj.key or "").lower() or getattr(obj.db, "guild_master", None):
            return True
    return False


def _apply_shapeshift(caller, form_key: str) -> str:
    fk = form_key.strip().lower()
    if fk in ("dragon_lord", "dragonlord", "wyrm", "wyrmshifter"):
        fk = "dragon"
    elif fk in ("unshift", "none", "normal", "revert"):
        fk = "human"
    if fk not in SHAPESHIFT_FORMS:
        return f"You know no form called '{form_key}'. Known forms: {', '.join(sorted(SHAPESHIFT_FORMS.keys()))}."
    form = SHAPESHIFT_FORMS[fk]
    caller.db.v5_form = fk
    caller.db.can_join_party = form["can_join_party"]
    party_line = (
        "You cannot join a party in this form, though room-wide Bard songs still reach you."
        if not form["can_join_party"]
        else "You may still travel in a party in this form."
    )
    return (
        f"Your body twists and reforms into {form['name']} ({form['role']}).\n"
        f"Damage climbs to {form['dps_mult']}x, armor mitigation reaches {form['tank_mitigation_pct']}%, "
        f"effective health scales to {form['effective_hp_mult']}x, and experience gain runs at {int(form['xp_rate_mult'] * 100)}%.\n"
        f"{party_line}\n"
        f"{form['desc']}"
    )


def _format_copper(copper: int) -> str:
    c = max(0, int(copper))
    if c == 0:
        return "free"
    if c >= 100:
        s, rem = divmod(c, 100)
        return f"{s} silver" if rem == 0 else f"{s} silver, {rem} copper"
    return f"{c} copper"


class CmdCast(Command):
    """
    Cast a spell you have learned.

    Usage:
      cast '<spell name>' [at <target> | <args>]
      cast <spell_name> [args]
    """

    key = "cast"
    locks = "cmd:all()"
    help_category = "Magic"
    priority = 1

    def func(self):
        raw = self.args.strip()
        if not raw:
            self.caller.msg(
                "Cast what? Use: cast '<spell name>' [at <target>]. "
                "Type 'spells' to see your known spells, or 'help <spell name>' for syntax."
            )
            return

        from world import spell_chant

        if spell_chant.blocked(self.caller):
            return
        name, rest = _parse_ability_invocation(raw)
        slug = _slugify(name)

        # Folded depth spells
        if slug == "channel_void":
            from commands.v4_commands import CmdChannelVoid
            cmd = CmdChannelVoid()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        if slug == "stabilize_crystal":
            from commands.v4_commands import CmdStabilizeCrystal
            cmd = CmdStabilizeCrystal()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        # Druid 3-Cloud Toolkit (Wave E)
        try:
            from world import druid_clouds
            cloud_key = druid_clouds.normalize_cloud_type(raw) or druid_clouds.normalize_cloud_type(name)
            if cloud_key is not None:
                from world import spells as cloud_spells
                cloud_spells.cloud_cast(self.caller, cloud_key)
                return
        except Exception:
            pass

        # Delegate live combat/utility spells in world.spells first
        try:
            from world import spells as live_spells
            live_key, _ = live_spells.find_spell(name.split())
            if live_key is not None or slug in live_spells.SPELLS:
                from commands.spells import CmdCast as LiveCmdCast
                cmd = LiveCmdCast()
                cmd.caller = self.caller
                cmd.args = self.args
                cmd.func()
                return
        except Exception:
            pass

        state = _ensure_player_dict(self.caller)
        skills = state["skills"]

        # Dragon Lord form spell
        if slug == "dragon_form":
            if max(skills.get("dragon_form", 0.0), skills.get("shapeshift", 0.0)) <= 0.0:
                self.caller.msg(
                    "You have not learned Dragon Form. Train shapeshifting with the Shapeshifter Guild Master in Tidebell Square."
                )
                return
            self.caller.msg(_apply_shapeshift(self.caller, "dragon"))
            return

        # Strictly live-Healer Reincarnate / Reborn
        if slug in ("reincarnate", "reborn"):
            rest_lower = rest.lower()
            provider = "player" if ("player" in rest_lower or "healer" in rest_lower) else "npc"
            target = rest.replace("at ", "").replace("player", "").replace("npc", "").strip() or self.caller.key
            res = request_guild_master_service(slug, provider=provider, player=state)
            if not res.get("ok"):
                self.caller.msg(
                    f"The rite refuses to answer. {res['message']} "
                    "Only a living player Healer can weave that magic."
                )
                return
            _sync_player_dict(self.caller, state)
            self.caller.msg(
                f"A living Healer weaves the golden threads of {slug} around {target}, drawing the soul back into warm flesh "
                f"(offering: {_format_copper(res['cost_copper'])}, with a share of experience bound to the Healer)."
            )
            return

        # Create Navigation Stone (creates a real carried lodestone item)
        if slug in ("create_navigation_stone", "create_lodestone", "create_nav_stone"):
            nav_pct = max(skills.get("navigation", 0.0), skills.get("create_navigation_stone", 0.0))
            if nav_pct <= 0.0:
                self.caller.msg(
                    "You have not learned how to shape a navigation stone. Train Navigation at the Navigator Guild Master in Tidebell Square."
                )
                return
            glyph = rest.strip() or "circle"
            dest = f"{state['location']} (chalk sigil '{glyph}')"
            stone = make_lodestone("choice", "indigo", destination=dest)
            bind_choice_lodestone(stone, dest)
            self.caller.db.v5_lodestone = stone
            _spawn_carried_item(
                self.caller,
                key=f"an {stone['color']} choice lodestone",
                slug="lodestone",
                desc=(
                    f"A smooth {stone['color']} lodestone humming softly with waypoint resonance, "
                    f"bound to {dest} ({stone.get('charges', 0)} uses remaining)."
                ),
                item_kind="lodestone",
                extra_attrs={"lodestone_data": stone},
            )
            self.caller.msg(
                f"You press your palms together and condense an {stone['color']} choice lodestone, "
                f"anchored to chalk sigil '{glyph}' in {state['location']} ({stone.get('charges', 0)} uses left). "
                "It settles warmly into your pack."
            )
            return

        # Mold Lava (creates real reboot-bound carried gear)
        if slug == "mold_lava":
            mastery_pct = float(skills.get("mold_lava", 0.0))
            if mastery_pct <= 0.0:
                self.caller.msg(
                    "You have not learned Mold Lava. Seek the Lava Mage Guild Master in Tidebell Square."
                )
                return
            gear_slug = "lava_breastplate"
            if "sword" in rest.lower():
                gear_slug = "lava_greatsword"
            elif "helm" in rest.lower():
                gear_slug = "lava_helm"
            elif "shield" in rest.lower():
                gear_slug = "lava_shield"
            gear = create_reboot_gear(gear_slug, mastery_pct=mastery_pct)
            _spawn_carried_item(
                self.caller,
                key=gear["name"],
                slug=gear_slug,
                desc=(
                    f"Volcanic glass and cooling magma shaped into {gear['name']} "
                    f"(+{gear['ac_bonus']} AC, +{gear['damage_bonus']} damage, {gear['weight_kg']} kg). "
                    f"{gear['crumbles_msg']}"
                ),
                item_kind="armor" if gear["ac_bonus"] else "weapon",
                extra_attrs={
                    "reboot_bound": bool(gear["reboot_bound"]),
                    "ac_bonus": gear["ac_bonus"],
                    "damage_bonus": gear["damage_bonus"],
                    "weight_kg": gear["weight_kg"],
                },
            )
            self.caller.msg(
                f"Molten stone hardens between your hands into {gear['name']} "
                f"(+{gear['ac_bonus']} AC, +{gear['damage_bonus']} damage, {gear['weight_kg']} kg). "
                f"{gear['crumbles_msg']} You stow it in your pack."
            )
            return

        # Snoop Necromancer familiar summoning
        if slug in ("raise_abomination", "raise_vampire", "raise_mummy", "raise_zombie", "raise_wraith"):
            learned_pct = max(
                skills.get(slug, 0.0),
                skills.get("necromancy", 0.0),
                skills.get("snoop_necromancy", 0.0),
                skills.get("corpse_harvest", 0.0),
            )
            if learned_pct <= 0.0:
                self.caller.msg(
                    f"You have not mastered {name}. Seek the Necromancer Guild Master in Tidebell Square."
                )
                return
            fam_key = slug.replace("raise_", "")
            fams = SNOOP_NECROMANCER_SPEC["familiars"]
            fam = fams.get(fam_key) or fams.get("abomination")
            eval_skills = dict(skills)
            eval_skills[slug] = max(eval_skills.get(slug, 0.0), learned_pct)
            ev = evaluate_ability(slug, eval_skills) if slug in WILDCHILD_SPELLS else None
            cap = fam["max_level"] if fam else 75
            role = fam.get("role", "undead familiar") if fam else "undead familiar"
            pwr = ev["effective_power"] if ev else round(learned_pct, 1)
            rituals = ", ".join(SNOOP_NECROMANCER_SPEC["flesh_molding_rituals"].keys())
            self.caller.msg(
                f"Cold marrow knits at your command as you raise a {fam_key} ({role}, level cap {cap}, ritual strength {pwr}). "
                f"Your Snoop Necromancer flesh-molding rites stand ready: {rituals}."
            )
            return

        # General learned Wildchild spells
        if slug in WILDCHILD_SPELLS:
            if skills.get(slug, 0.0) <= 0.0:
                sp_name = WILDCHILD_SPELLS[slug].get("name", name)
                self.caller.msg(
                    f"You have not learned '{sp_name}' yet. Train it with a Guild Master in Tidebell Square."
                )
                return
            ev = evaluate_ability(slug, skills)
            target_txt = f" toward {rest.replace('at ', '').strip()}" if rest else ""
            self.caller.msg(
                f"You weave {ev['name']}{target_txt}, drawing {ev['effective_mana_cost']} mana over "
                f"{ev['effective_cast_rounds']} round(s) to unleash {ev['effective_power']} {ev['damage_type']} power."
            )
            return

        matches = [k for k in WILDCHILD_SPELLS if slug in k][:5]
        hint = f" Closest known rites: {', '.join(matches)}." if matches else ""
        self.caller.msg(f"You know no spell called '{name}'.{hint}")


class CmdUse(Command):
    """
    Use a carried item or a learned skill.

    Usage:
      use <carried item>
      use '<skill name>' [at <target> | <args>]
      use <skill_name> [args]
    """

    key = "use"
    locks = "cmd:all()"
    help_category = "Skills"
    priority = 1

    def func(self):
        raw = self.args.strip()
        from world.gifts import try_use
        if try_use(self.caller, raw):
            return
        if not raw:
            self.caller.msg(
                "Use what? Pass a carried item (e.g. 'use lodestone') or a learned skill (e.g. 'use cleave goblin')."
            )
            return

        from world import newbie_quests
        if newbie_quests.try_newbie_quest_action(self.caller, "use", raw):
            return

        # 0. Charged wands: use <wand> [target]
        try:
            from world import wands as _wands

            _wand, _rest = _wands.find_wand(self.caller, raw)
            if _wand is not None:
                _wands.zap(self.caller, raw)
                return
        except Exception:
            pass

        # 1. Check real carried inventory items first
        carried = _find_carried_item(self.caller, raw)
        if carried is not None:
            lodestone_data = getattr(carried.db, "lodestone_data", None)
            if hasattr(lodestone_data, "items"):
                lodestone_data = dict(lodestone_data)
                res = use_lodestone(lodestone_data)
                carried.db.lodestone_data = lodestone_data
                self.caller.db.v5_lodestone = lodestone_data
                left = res.get("charges_left", res.get("charges", 0))
                dest = res.get("destination", "Valenholm")
                if left <= 0:
                    carried.delete()
                    self.caller.msg(
                        f"Your lodestone flares bright and pulls you toward {dest}, then crumbles to grey dust in your palm."
                    )
                else:
                    self.caller.msg(
                        f"The lodestone hums in your palm, locking onto {dest} ({left} uses remaining)."
                    )
                return

            if "unbelief" in carried.key.lower() or getattr(carried.db, "item_slug", "") == "godbane":
                from world import pantheon
                _, msg = pantheon.use_godbane(self.caller)
                self.caller.msg(msg)
                return

            # Delegate carried consumables / equipment items to equipment.py
            try:
                from commands.equipment import CmdDrink
                cmd = CmdDrink()
                cmd.caller = self.caller
                cmd.args = raw
                cmd.cmdstring = "use"
                cmd.func()
                return
            except Exception:
                pass

        name, rest = _parse_ability_invocation(raw)
        slug = _slugify(name)

        # 2. Folded bespoke ability commands
        if slug in ("purify_corpse", "burn_corpse") or (slug in ("purify", "burn") and (not rest or "corpse" in rest.lower() or "body" in rest.lower())):
            from commands.corpse import CmdPurifyCorpse
            cmd = CmdPurifyCorpse()
            cmd.caller = self.caller
            cmd.args = rest if slug in ("purify", "burn") else (rest or "corpse")
            cmd.func()
            return

        if slug in ("blood_burn", "bloodburn"):
            from world import blood_bar
            _, msg = blood_bar.execute_bloodburn(self.caller)
            if msg:
                self.caller.msg(msg)
            return

        if slug in ("volatile", "volatile_stance"):
            from commands.v4_commands import CmdVolatile
            cmd = CmdVolatile()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        if slug == "channel_void":
            from commands.v4_commands import CmdChannelVoid
            cmd = CmdChannelVoid()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        if slug == "stabilize_crystal":
            from commands.v4_commands import CmdStabilizeCrystal
            cmd = CmdStabilizeCrystal()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        if slug == "appraise":
            from commands.v4_commands import CmdAppraise
            cmd = CmdAppraise()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        if slug in ("godbane", "shard_of_unbelief"):
            from world import pantheon
            _, msg = pantheon.use_godbane(self.caller)
            self.caller.msg(msg)
            return

        if slug == "cleave":
            from commands.prestige import CmdCleave
            cmd = CmdCleave()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        if slug in ("backstab", "bs"):
            from commands.prestige import CmdBackstab
            cmd = CmdBackstab()
            cmd.caller = self.caller
            cmd.args = rest
            cmd.func()
            return

        # Delegate live prestige combat skills (including multi-word skills)
        try:
            from world import prestige as P
            from commands.prestige import _match_skill_and_target, CmdUse as PrestigeCmdUse
            _pkey, _ = _match_skill_and_target(self.args)
            if (_pkey is not None or P.find_skill(name) is not None) and slug not in WILDCHILD_SKILLS:
                cmd = PrestigeCmdUse()
                cmd.caller = self.caller
                cmd.args = self.args
                cmd.func()
                return
        except Exception:
            pass

        state = _ensure_player_dict(self.caller)
        skills = state["skills"]

        # 3. Shapeshifter forms (including Dragon Lord)
        if slug in ("shapeshift", "shape_shift"):
            if max(skills.get("shapeshift", 0.0), skills.get("dragon_form", 0.0), skills.get("wild_shape", 0.0)) <= 0.0:
                self.caller.msg(
                    "You have not learned how to shapeshift. Train with the Shapeshifter Guild Master in Tidebell Square."
                )
                return
            form = rest.strip() or "dragon"
            self.caller.msg(_apply_shapeshift(self.caller, form))
            return

        # 4. Chalk sigil floor anchoring (creates a real visible room object!)
        if slug in ("chalk_mark", "chalk"):
            parts = rest.strip().lower().split()
            loc = self.caller.location
            sigils = dict(getattr(loc.db, "v5_chalk_sigils", None) or {}) if loc else {}
            if parts and parts[0] == "scuff" and len(parts) > 1:
                glyph = parts[1]
                sigils.pop(glyph, None)
                if loc:
                    loc.db.v5_chalk_sigils = sigils
                    for obj in list(loc.contents):
                        if obj.tags.has("chalk_sigil", category="world_mark") and getattr(obj.db, "glyph", "") == glyph:
                            obj.delete()
                self.caller.msg(f"You drag your boot across the stone and scuff out the chalk '{glyph}' sigil.")
                return
            glyph = parts[0] if parts else "circle"
            nav_pct = float(skills.get("navigation", 0.0))
            sigils[glyph] = {"author": self.caller.key, "nav_pct": nav_pct}
            if loc:
                loc.db.v5_chalk_sigils = sigils
                existing = [
                    o for o in loc.contents
                    if o.tags.has("chalk_sigil", category="world_mark") and getattr(o.db, "glyph", "") == glyph
                ]
                if not existing:
                    mark = create_object(
                        "typeclasses.objects.Object",
                        key=f"a chalk {glyph} sigil",
                        location=loc,
                    )
                    mark.db.desc = f"A crisp white chalk '{glyph}' sigil traced onto the ground by {self.caller.key}."
                    mark.db.glyph = glyph
                    mark.tags.add("chalk_sigil", category="world_mark")
            self.caller.db.v5_last_chalk = {"glyph": glyph, "room": state["location"]}
            note = (
                "With Navigation at 60% or higher, you can now cast 'create navigation stone' to anchor a lodestone here for this reboot."
                if nav_pct >= 60.0
                else "Train Navigation to 60% with the Navigator Guild Master to anchor lodestones to chalk sigils."
            )
            self.caller.msg(
                f"You kneel and trace a chalk '{glyph}' sigil across the ground of {state['location']}. {note}"
            )
            return

        # 5. Lodestone activation by skill syntax (checks carried lodestone first)
        if slug in ("use_lodestone", "lodestone"):
            stone_obj = _find_carried_item(self.caller, "lodestone")
            if stone_obj is None:
                self.caller.msg(
                    "You are not carrying a lodestone. Cast 'create navigation stone' or acquire one before using it."
                )
                return
            stone = getattr(stone_obj.db, "lodestone_data", None) or self.caller.db.v5_lodestone
            if not hasattr(stone, "items"):
                self.caller.msg("That stone holds no navigation charge.")
                return
            stone = dict(stone)
            res = use_lodestone(stone)
            stone_obj.db.lodestone_data = stone
            self.caller.db.v5_lodestone = stone
            left = res.get("charges_left", res.get("charges", 0))
            dest = res.get("destination", "Valenholm")
            if left <= 0:
                stone_obj.delete()
            self.caller.msg(
                f"Your lodestone flares with indigo light, pulling toward {dest} ({left} uses remaining)."
            )
            return

        # 6. Trap Assassin Corrupted Trap Lodestone
        if slug in ("trap_lodestone", "corrupt_lodestone", "trap_lore"):
            trap_pct = max((float(v) for k, v in skills.items() if "trap" in k.lower()), default=0.0)
            target = rest.replace("at ", "").strip() or "Boss Guard"
            if trap_pct < 60.0:
                self.caller.msg(
                    f"Corrupting a trap lodestone demands 60% Trap Lore (yours stands at {trap_pct:.0f}%). "
                    "Train with the Trap Assassin Guild Master in Tidebell Square."
                )
                return
            if self.caller.location:
                trap_obj = create_object(
                    "typeclasses.objects.Object",
                    key="a humming trap lodestone",
                    location=self.caller.location,
                )
                trap_obj.db.desc = f"A cracked lodestone pulsing with unstable amber light, hurled toward {target}."
                trap_obj.tags.add("trap_lodestone", category="world_mark")
            self.caller.msg(
                f"You hurl a corrupted trap lodestone at {target}! "
                "A rising 3-second hum warns everyone nearby ('kick stone' reaction window) before it banishes its quarry to the bound room. "
                "Against dungeon guards it clears the field cleanly; banishing a non-PK adventurer into a lethal boss room marks you with Outlaw manslaughter."
            )
            return

        # 7. Bard / Acrobat room-wide song (buffs unpartied Dragons in the room)
        if slug in ("allegory_of_athol", "tale_of_achman", "battle_hymn"):
            song_pct = max(skills.get(slug, 0.0), skills.get("music", 0.0), skills.get("bardic_lore", 0.0))
            if song_pct <= 0.0:
                self.caller.msg(
                    f"You have not learned '{name}'. Train with the Bard Guild Master in Tidebell Square."
                )
                return
            eval_skills = dict(skills)
            eval_skills[slug] = max(eval_skills.get(slug, 0.0), song_pct)
            ev = (
                evaluate_ability(slug, eval_skills)
                if slug in WILDCHILD_SKILLS
                else {"name": name, "effective_power": round(song_pct * 0.5, 1), "effective_duration_rounds": 8}
            )
            self.caller.msg(
                f"Your voice lifts into {ev['name']}, echoing across {state['location']} for {ev['effective_duration_rounds']} rounds "
                f"(resonance {ev['effective_power']}, +5% over-cap song bonus). "
                "The room-wide cadence strengthens every unpartied Dragon Lord present (+28% damage, +12% armor, no party or healer required)."
            )
            return

        # 8. Blacksmith repair
        if slug == "repair":
            provider = "player" if "player" in rest.lower() else "npc"
            res = request_guild_master_service("repair", provider=provider, player=state)
            _sync_player_dict(self.caller, state)
            self.caller.msg(
                f"{res.get('message')} (settled for {_format_copper(res.get('cost_copper', 0))})."
            )
            return

        # 9. Necromancer corpse harvest / flesh molding
        if slug == "corpse_harvest":
            if max(skills.get("corpse_harvest", 0.0), skills.get("necromancy", 0.0)) <= 0.0:
                self.caller.msg(
                    "You have not learned Corpse Harvest. Train with the Necromancer Guild Master in Tidebell Square."
                )
                return
            rituals = ", ".join(SNOOP_NECROMANCER_SPEC["flesh_molding_rituals"].keys())
            self.caller.msg(
                "You strip and pack a preserved corpse into dense molded flesh for your undead familiar. "
                f"Available Snoop Necromancer rituals: {rituals}."
            )
            return

        # 10. General learned Wildchild skills
        if slug in WILDCHILD_SKILLS:
            if skills.get(slug, 0.0) <= 0.0:
                sk_name = WILDCHILD_SKILLS[slug].get("name", name)
                self.caller.msg(
                    f"You have not trained '{sk_name}' yet. Seek a Guild Master in Tidebell Square."
                )
                return
            ev = evaluate_ability(slug, skills)
            target_txt = f" against {rest.replace('at ', '').strip()}" if rest else ""
            self.caller.msg(
                f"You execute {ev['name']}{target_txt}, spending {ev['effective_ep_cost']} endurance for "
                f"{ev['effective_power']} {ev['damage_type']} power."
            )
            return

        matches = [k for k in WILDCHILD_SKILLS if slug in k][:5]
        if "collar" in str(name).lower():
            from world.dog_collar import use_collar
            use_collar(self.caller)
            return
        hint = f" Closest known skills: {', '.join(matches)}." if matches else ""
        self.caller.msg(f"You have no carried item or trained skill called '{name}'.{hint}")


class CmdParty(Command):
    """
    Create or join an adventuring party (enforces Dragon Lord solo-wyrm rules).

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
                f"In {form['name']}, your draconic pride refuses every party bond. "
                "Dragons cannot join parties. Fight unpartied alongside other Dragons in the same boss room "
                "and let a Bard's room-wide songs bolster everyone."
            )
            return
        if not arg or arg.lower() == "status":
            self.caller.msg(f"You stand in {form['name']} and are free to join a party.")
            return
        self.caller.msg(f"Standing in {form['name']}, you signal your party ({arg}).")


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


def _show_chant_help(caller, topic):
    from world.help_entries import HELP_ENTRY_DICTS

    q = " ".join((topic or "").strip().lower().split())
    for entry in HELP_ENTRY_DICTS:
        if entry.get("key") in ("casting time", "quick chant"):
            if q == entry["key"] or q in entry.get("aliases", []):
                caller.msg(entry["text"])
                return True
    return False


class CmdHolmHelp(DefaultCmdHelp):
    """
    Universal HOLM help covering world topics, Wildchild spells/skills,
    and standard Evennia commands.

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
        if _show_chant_help(self.caller, topic):
            return
        slug = _slugify(topic)
        if slug in WILDCHILD_SPELLS:
            sp = WILDCHILD_SPELLS[slug]
            pretty = sp.get("name", topic).lower()
            self.caller.msg(
                f"Spell: {sp.get('name', topic)}\n"
                f"  Usage: cast '{pretty}' [at <target>]\n"
                f"  Order: {sp.get('guild')} | Element: {sp.get('damage_type')} | Base Mana: {sp.get('mana_cost')}\n"
                f"  {sp.get('desc', 'A spell of the realm.')}"
            )
            return
        if slug in WILDCHILD_SKILLS:
            sk = WILDCHILD_SKILLS[slug]
            pretty = sk.get("name", topic).lower()
            self.caller.msg(
                f"Skill: {sk.get('name', topic)}\n"
                f"  Usage: use '{pretty}' [at <target> | <args>]\n"
                f"  Order: {sk.get('guild')} | Base Endurance: {sk.get('ep_cost')}\n"
                f"  {sk.get('desc', 'A practiced skill of the realm.')}"
            )
            return
        if slug in ("shapeshift", "dragon_lord", "dragon_form"):
            self.caller.msg(
                "Shapeshift: Dragon Lord Form\n"
                "  Usage: use 'shapeshift' dragon  (or: cast 'dragon form')\n"
                "  Super-tank and heavy burst form with a 20% experience rate. Dragons cannot join parties; "
                "multiple unpartied Dragons fight together in boss rooms while a Bard's room-wide songs buff them all."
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
            self.caller.msg(f"Could not choose race '{arg}': {err}")
            return
        race_key = picked["race_key"]
        self.caller.db.race = race_key
        brief = format_arrival_brief(self.caller.key, race_key)
        traits = "\n".join(format_race_traits_lines(race_key))
        caps = format_racial_caps_line(race_key)
        from world.guild_lineup import race_lines
        eligibility = "\n".join(race_lines(picked["race_name"]))
        self.caller.msg(f"{brief}\n{caps}\n{traits}\n{eligibility}")


class CmdRaceInfo(Command):
    """
    Inspect full race traits, experience rate, Charisma, caps, and vulnerabilities.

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
            self.caller.msg(f"No race known as '{arg}': {err}")
            return
        lines = format_race_traits_lines(profile["key"])
        caps = format_racial_caps_line(profile["key"])
        cha_mod = get_racial_charisma_mod(profile["key"])
        sample_xp = apply_racial_xp_rate(profile["key"], 1000)
        lines.append(f"Charisma modifier: {cha_mod:+d} (1000 base XP yields {sample_xp} XP)")
        lines.append(caps)
        from world.guild_lineup import race_lines
        lines.extend(race_lines(profile["key"]))
        self.caller.msg("\n".join(lines))


class CmdQuaff(Command):
    """
    Drink a carried potion, brew, or Legendary Elixir.

    Usage:
      quaff <potion> [target_skill]
      drink <beverage or potion>
    """

    key = "quaff"
    aliases = ["drink"]
    locks = "cmd:all()"
    help_category = "Consumables"
    priority = 1

    def func(self):
        raw = self.args.strip()
        loc = self.caller.location
        # Bare 'drink' (or 'drink fountain') defaults to the room's fountain first.
        if not raw or raw.lower() in ("fountain", "from fountain", "from the fountain", "water", "spring"):
            try:
                from world import onboarding as _onb
                if loc is not None and (getattr(loc.db, "healing_fountain", False) or _onb.is_fountain_room(loc)):
                    _onb.drink_fountain(self.caller)
                    return
            except Exception:
                pass
            if not raw:
                # Otherwise drink the first drinkable item in inventory order.
                for _cand in list(self.caller.contents):
                    _cid = _slugify(str(getattr(_cand.db, "consumable_id", "") or ""))
                    _ctype = str(getattr(_cand.db, "consumable_type", "") or "").lower()
                    if _cid in ALL_CONSUMABLES or _ctype in ("drink", "potion", "beverage"):
                        raw = _cand.key
                        self.caller.msg("You reach for %s." % _cand.key)
                        break
                if not raw:
                    self.caller.msg("You have nothing to drink here.")
                    return
        from world import combat_support
        chosen, ambiguous, rest = combat_support.potion_choice(self.caller, raw)
        if ambiguous:
            return
        parts = raw.split()
        query = parts[0].lower()
        target_skill = parts[1].lower() if len(parts) > 1 else None

        if chosen is not None:
            item = chosen
            parts = [chosen.key] + (rest.split() if rest else [])
            target_skill = rest.split()[0].lower() if rest else None
        else:
            item = _find_carried_item(self.caller, query)
            if item is None and len(parts) > 1:
                item = _find_carried_item(self.caller, raw)
                if item is not None:
                    target_skill = None

        if item is None:
            self.caller.msg(f"You are not carrying any '{query}' to drink.")
            return

        cid = _slugify(str(getattr(item.db, "consumable_id", "") or ""))
        if cid in ALL_CONSUMABLES:
            _effects = ALL_CONSUMABLES[cid].get("effects") or {}
            if _effects.get("overcap_pct"):
                from world import guild_master_training as MT
                from world import prestige as P
                wanted = " ".join(parts[1:]) if len(parts) > 1 else ""
                over_key = P.normalize(wanted) if wanted else None
                if not over_key or not P.knows(self.caller, over_key):
                    self.caller.msg("Name a skill or spell you know: quaff %s <skill or spell>." % query)
                    return
                forced = _effects.get("overcap_kind")
                actual = MT_kind = "spell" if str((P.SKILLS.get(over_key) or {}).get("kind", "skill")).lower() == "spell" else "skill"
                if forced in ("skill", "spell") and forced != actual:
                    self.caller.msg("This elixir can only raise a %s." % forced)
                    return
                ok, why = MT.location_check(self.caller, over_key)
                if not ok:
                    self.caller.msg(why)
                    return
                target_skill = over_key
            if target_skill is None and "hell" in cid:
                target_skill = "sword_mastery"
            state = _ensure_player_dict(self.caller)
            tracker = _get_cooldown_tracker(self.caller)
            res = use_consumable(cid, tracker, state, now=time.time(), target_skill=target_skill)
            _sync_player_dict(self.caller, state)
            if res.get("ok"):
                applied_overcap = (res.get("applied") or {}).get("overcap")
                if applied_overcap:
                    from world import guild_master_training as MT
                    MT.apply_elixir(self.caller, applied_overcap)
                combat_support_item_note = (item.key, item.db.consumable_id)
                item.delete()
                self.caller.msg(
                    f"You uncork the vial and drink it down. {res['message']} "
                    f"(Recovery window: {res['cooldown_s']:.0f} s.)"
                )
                combat_support.mana_potion_text(self.caller, *combat_support_item_note)
            else:
                self.caller.msg(
                    f"Your stomach rejects another draught so soon. {res['message']} "
                    f"(Wait {res.get('ready_in_s', 0.0):.0f} s.)"
                )
            return

        # Delegate ordinary carried drinks/food to equipment.py
        try:
            from commands.equipment import CmdConsumeVerb
            cmd = CmdConsumeVerb()
            cmd.caller = self.caller
            cmd.args = self.args
            cmd.cmdstring = self.cmdstring
            cmd.selected_item = chosen
            cmd.potion_checked = True
            cmd.func()
            return
        except Exception:
            self.caller.msg(f"You cannot drink {item.key}.")


class CmdReadScroll(Command):
    """
    Read a carried magical scroll or spellbook.

    Usage:
      read <scroll> [modifier]
    """

    key = "read"
    aliases = ["readscroll", "recite"]
    locks = "cmd:all()"
    help_category = "Consumables"

    def func(self):
        raw = self.args.strip()
        from world import reincarnation_portal
        if reincarnation_portal.here(self.caller) and raw.lower() in ("sign", "the sign"):
            self.caller.msg(reincarnation_portal.SIGN_TEXT)
            return
        if not raw:
            self.caller.msg("Read what? Specify a scroll or tome you are carrying.")
            return
        parts = raw.split()
        query = parts[0].lower()
        mod_key = parts[1].lower() if len(parts) > 1 else None

        item = _find_carried_item(self.caller, query)
        if item is None:
            self.caller.msg(f"You do not have a scroll or tome called '{query}' in your pack.")
            return

        cid = _slugify(str(getattr(item.db, "consumable_id", "") or ""))
        if cid not in ALL_CONSUMABLES:
            desc = getattr(item.db, "desc", "") or "The parchment is blank."
            self.caller.msg(f"You study {item.key}: {desc}")
            return

        state = _ensure_player_dict(self.caller)
        tracker = _get_cooldown_tracker(self.caller)
        now = time.time()
        if mod_key:
            try:
                tracker.add_modifier(make_modifier(mod_key, now=now))
            except Exception:
                pass
        res = use_consumable(cid, tracker, state, now=now)
        _sync_player_dict(self.caller, state)
        if res.get("ok"):
            item.delete()
            self.caller.msg(
                f"You unroll {item.key} and speak its syllables aloud as the parchment turns to ash. "
                f"{res['message']} (Scroll cadence: {res['cooldown_s']:.0f} s.)"
            )
        else:
            self.caller.msg(
                f"The ink refuses to kindle yet. {res['message']} (Wait {res.get('ready_in_s', 0.0):.0f} s.)"
            )


class CmdThrow(Command):
    """
    Throw a carried weaponized consumable (Healing Potion vs Undead, Undead Bomb).

    Usage:
      throw <item> [target_name] [undead|living]
    """

    key = "throw"
    aliases = ["hurl"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        raw = self.args.strip()
        if "fire" in raw.lower():
            from world import campfire as CF
            from commands.campfire import try_stoke_from_args
            if CF.has_campfire(self.caller.location):
                try_stoke_from_args(self.caller, raw)
                return
        parts = raw.split()
        if not parts:
            self.caller.msg("Throw what? Usage: throw <carried item> [target] [undead|living]")
            return
        query = parts[0].lower()
        item = _find_carried_item(self.caller, query)
        if item is None:
            self.caller.msg(f"You are not carrying any '{query}' to throw.")
            return

        item_key = _slugify(str(getattr(item.db, "consumable_id", "") or getattr(item.db, "item_slug", "") or query))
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
        skill_pct = float(state["skills"].get("alchemy", 50.0))
        res = throw_consumable(item_key, target_profile, room_targets=room_targets, skill_pct=skill_pct)
        if res.get("ok"):
            item.delete()
            self.caller.msg(
                f"You hurl {item.key} cleanly! {res['message']} "
                f"({res['total_damage']} total damage across {res['undead_hit_count']} undead, "
                f"{res['living_misted_count']} living lightly misted.)"
            )
        else:
            self.caller.msg(f"You cannot throw {item.key} like that: {res.get('message')}")


class CmdCraft(Command):
    """
    Craft an Alchemy, Poisoncraft, Bartender, or Valenholm recipe.

    Usage:
      craft [recipe_key]
    """

    key = "craft"
    aliases = ["brew", "concoct"]
    locks = "cmd:all()"
    help_category = "Crafting"
    priority = 1

    def func(self):
        arg = self.args.strip().lower()
        if not arg:
            sample = ", ".join(sorted(CRAFT_RECIPES.keys())[:10])
            self.caller.msg(
                f"Craft what? Type 'recipes' for the craftwork of Valenholm, or brew an alchemy/poison/tavern "
                f"concoction ({len(CRAFT_RECIPES)} formulas, such as: {sample})."
            )
            return

        if arg in CRAFT_RECIPES:
            recipe = CRAFT_RECIPES[arg]
            inv = {k: max(3, int(v)) for k, v in recipe["reagents"].items()}
            state = _ensure_player_dict(self.caller)
            skill_pct = float(state["skills"].get(recipe["guild"], 50.0))
            res = craft_concoction(arg, inv, skill_pct=skill_pct, mastery_pct=40, rng_roll=0.5)
            if res.get("ok"):
                crafted = res["item"]
                out_key = crafted.get("name", arg.replace("_", " ").title())
                cid = arg if arg in ALL_CONSUMABLES else None
                _spawn_carried_item(
                    self.caller,
                    key=out_key,
                    slug=arg,
                    desc=f"A freshly crafted {out_key} ({crafted['quality']} quality, potency {crafted['potency']}).",
                    consumable_id=cid,
                    item_kind="consumable",
                )
                self.caller.msg(
                    f"You measure the reagents and finish {out_key} ({crafted['quality']} quality, potency {crafted['potency']}). "
                    f"{res['message']} You tuck it into your pack."
                )
            else:
                self.caller.msg(f"The batch spoils: {res.get('message')}")
            return

        # Fall through to Evennia's Valenholm crafting recipes
        try:
            from commands.systems import CmdReddragonCraft as SystemsCmdCraft
            cmd = SystemsCmdCraft()
            cmd.caller = self.caller
            cmd.args = self.args
            cmd.cmdstring = getattr(self, "cmdstring", "craft")
            cmd.raw_string = getattr(self, "raw_string", "craft" + self.args)
            # CmdCraft reads ingredients/tools in parse(); without it every
            # Valenholm recipe fell through to 'No formula'.
            cmd.parse()
            cmd.func()
            return
        except Exception:
            self.caller.msg(
                f"No formula is called '{arg}'. Type 'recipes' for Valenholm recipes or 'craft' for alchemy formulas."
            )


class CmdGraft(Command):
    """
    Graft a catalyst onto a carried concoction (e.g. healing_potion + sanctified_salt -> undead_bomb).

    Usage:
      graft <base_item> <catalyst>
    """

    key = "graft"
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        parts = self.args.strip().lower().split()
        if len(parts) < 2:
            self.caller.msg("Usage: graft <carried base_item> <catalyst> (e.g. graft healing_potion sanctified_salt)")
            return
        base_item = _find_carried_item(self.caller, parts[0])
        if base_item is None:
            self.caller.msg(
                f"You are not carrying any '{parts[0]}' to graft onto. Brew or acquire it first."
            )
            return
        base_slug = _slugify(str(getattr(base_item.db, "item_slug", "") or parts[0]))
        state = _ensure_player_dict(self.caller)
        skill_pct = float(state["skills"].get("alchemy", 50.0))
        res = graft_concoction(base_slug, parts[1], skill_pct=skill_pct, mastery_pct=40, rng_roll=0.5)
        if res.get("ok"):
            base_item.delete()
            out_slug = res["output_key"]
            out_name = out_slug.replace("_", " ").title()
            _spawn_carried_item(
                self.caller,
                key=out_name,
                slug=out_slug,
                desc=f"A volatile grafted {out_name} ({res['quality']} quality), ready to hurl.",
                consumable_id=out_slug if out_slug in ALL_CONSUMABLES else None,
                item_kind="consumable",
            )
            self.caller.msg(
                f"You fold {parts[1].replace('_', ' ')} into {base_item.key}, sealing a {res['quality']}-grade {out_name} "
                f"into your pack. {res['message']}"
            )
        else:
            self.caller.msg(f"The graft fails to bind: {res.get('message')}")


class CmdFerry(Command):
    """
    Board Hell's Cinder Ferry when in Hell, or sail between the 9 archipelago docks
    when standing at a real ferry landing.

    Usage:
      ferry [destination]
      sail <destination>
    """

    key = "sail"
    aliases = ["boardferry"]
    locks = "cmd:all()"
    help_category = "Travel"
    priority = 105

    def func(self):
        # Dead souls cannot board mortal island ferries, even at a dock.
        def _is_dead_soul(caller):
            from world import hell_overhaul
            return bool(hell_overhaul.is_dead_soul(caller) or getattr(caller.db, "is_dead", False))

        # In Hell, ferry ALWAYS delegates to Hell's Cinder Ferry!
        if _is_in_hell(self.caller):
            from commands.wave3_commands import CmdFerry as HellCmdFerry
            cmd = HellCmdFerry()
            cmd.caller = self.caller
            cmd.args = self.args
            cmd.func()
            return

        if _is_dead_soul(self.caller):
            self.caller.msg("Dead souls cannot board mortal island ferries. Seek Charon at the Cinder Ferry.")
            return

        # Scheduled island ferries (world.ferry_service): at a ferry dock
        # or on a deck, ferry and sail show or use the timetable.
        try:
            from world import ferry_service

            here = self.caller.location
            fs_dock = ferry_service.dock_of_room(here)
            if fs_dock is not None or ferry_service.is_deck(here):
                dest_arg = self.args.strip().lower()
                if not dest_arg or ferry_service.is_deck(here):
                    self.caller.msg("\n".join(ferry_service.schedule_lines(here)))
                    return
                routes = ferry_service.routes_at(fs_dock)
                chosen = None
                for rid in routes:
                    other = ferry_service.other_end(rid, fs_dock)
                    names = {
                        ferry_service.short_name(other).lower(),
                        ferry_service.dock_name(other).lower(),
                        other.lower(),
                        other.split(":")[-1].lower(),
                    }
                    if any(dest_arg == n or dest_arg in n for n in names):
                        chosen = rid
                        break
                if chosen is None:
                    self.caller.msg("No ferry sails to %s from here." % self.args.strip())
                    self.caller.msg("\n".join(ferry_service.schedule_lines(here)))
                    return
                ferry_service.board(self.caller, fs_dock, chosen)
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()

        dest = self.args.strip()
        origin_dock = _detect_current_dock(self.caller)
        if origin_dock is None:
            self.caller.msg(
                "There is no ferry landing here. Make your way to Valenholm Harbor Quays or an island dock to take passage."
            )
            return

        state = _ensure_player_dict(self.caller)
        if not dest:
            deps = get_ferry_departures(origin_dock, level=state["level"])
            lines = [f"Ferries departing {FERRY_DOCKS[origin_dock]['name']} (free passage for levels 1 to 5):"]
            for d in deps:
                lines.append(
                    f"  {d['destination_name']} ({d['destination_dock']}): "
                    f"{_format_copper(d['fare_copper'])}, {d['crossing_seconds']} s aboard {d['vessel_name']}"
                )
            self.caller.msg("\n".join(lines))
            return

        resolved_dest = resolve_dock(dest)
        if resolved_dest and resolved_dest == origin_dock:
            self.caller.msg(f"You are already standing on the quay at {FERRY_DOCKS[resolved_dest]['name']}.")
            return

        from world import travel_eligibility

        if not travel_eligibility.travel_allowed(self.caller):
            return
        res = board_ferry(state, dest, origin=origin_dock)
        if not res.get("ok"):
            self.caller.msg(res.get("message", "No ferry sails that route from this landing."))
            return

        dest_dock_key = res["destination_dock"]
        dest_room = _find_dock_room(dest_dock_key)
        if dest_room is None:
            self.caller.msg(
                f"The ferryman shakes his head: the landing at {FERRY_DOCKS[dest_dock_key]['name']} is closed to traffic."
            )
            return

        _sync_player_dict(self.caller, state)
        if self.caller.location != dest_room:
            self.caller.move_to(dest_room, quiet=True)
        self.caller.msg(
            f"{res['message']} You step ashore at {dest_room.key} (passage: {_format_copper(res['fare_paid_copper'])})."
        )


class CmdPlaza(Command):
    """
    See the Guild Masters stationed around Tidebell Square.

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
                    f"{m['master_name']} of the {m['guild_name']} holds court in Tidebell Square.\n"
                    f"  Teaches: {', '.join(m.get('trains', [])) or 'general lore'}\n"
                    f"  Services: {', '.join(m.get('services', [])) or 'none'}"
                )
                return
        lines = [f"Guild Masters gathered at Tidebell Square ({len(masters)} orders):"]
        for m in masters:
            lines.append(f"  {m['guild']:18s} : {m['master_name']} ({m['guild_name']})")
        lines.append("Stand in Tidebell Square and type: train <guild> <skill> [points]")
        self.caller.msg("\n".join(lines))


class CmdTrain(Command):
    """
    Train a skill at a Guild Master.

    Usage:
      train <skill>
      train <guild> <skill> [points]
    """

    key = "train"
    locks = "cmd:all()"
    help_category = "Guilds"
    priority = 1

    def func(self):
        parts = self.args.strip().lower().split()
        if not parts:
            self.caller.msg(
                "Train what? Use 'train <skill>' for your current order, or 'train <guild> <skill> [points]' at a Guild Master."
            )
            return

        # 1. Single-argument classic train <skill> delegates to commands.prestige.CmdTrain
        if len(parts) == 1:
            from commands.prestige import CmdTrain as PrestigeCmdTrain
            cmd = PrestigeCmdTrain()
            cmd.caller = self.caller
            cmd.args = self.args
            cmd.cmdstring = getattr(self, "cmdstring", "train")
            cmd.func()
            return

        # 2. If first token is not a Tidebell Square guild master, try classic prestige training
        try:
            gm_slug = resolve_guild_master(parts[0])
        except KeyError:
            gm_slug = None
        if gm_slug is None:
            from commands.prestige import CmdTrain as PrestigeCmdTrain
            cmd = PrestigeCmdTrain()
            cmd.caller = self.caller
            cmd.args = self.args
            cmd.cmdstring = getattr(self, "cmdstring", "train")
            cmd.func()
            return

        if not _has_guild_master_here(self.caller):
            self.caller.msg(
                "No Guild Master stands here to instruct you. Return to Tidebell Square to train."
            )
            return

        guild, skill = parts[0], parts[1]
        from world import prestige as _P
        from world import overcap_play as _OC
        from world import guild_master_training as _MT
        _key = _P.normalize(skill)
        if _key and _OC.raw_mastery(self.caller, _key) >= min(100, _OC.normal_ceiling(self.caller, _key)):
            ok, why = _MT.location_check(self.caller, _key)
            if not ok:
                self.caller.msg(why)
                return
            from commands.prestige import CmdTrain as PrestigeCmdTrain
            cmd = PrestigeCmdTrain()
            cmd.caller = self.caller
            cmd.args = _key + ((" " + parts[2]) if len(parts) >= 3 else "")
            cmd.cmdstring = "train"
            cmd.func()
            return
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
            unlocks = [
                a.get("message", str(a)) if isinstance(a, dict) else str(a)
                for a in (res.get("announcements") or res.get("unlocks") or [])
            ]
            unlock_txt = "\n  New technique unlocked: " + " ".join(str(u) for u in unlocks) if unlocks else ""
            self.caller.msg(
                f"{res['message']} Your {skill.replace('_', ' ')} now stands at {res.get('after', 0.0):.0f}% "
                f"(tuition: {_format_copper(res['cost_copper'])}).{unlock_txt}"
            )
        else:
            self.caller.msg(f"The Guild Master shakes their head: {res.get('message')}")


class CmdService(Command):
    """
    Request a guild craft or rite from an NPC Guild Master or a fellow player.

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
                "Request which service? Available: " + ", ".join(sorted(GUILD_SERVICES.keys()))
            )
            return
        svc = parts[0]
        provider = parts[1] if len(parts) > 1 and parts[1] in ("npc", "player") else "npc"
        friend = "friend" in parts
        state = _ensure_player_dict(self.caller)
        res = request_guild_master_service(svc, provider=provider, player=state, friend=friend)
        _sync_player_dict(self.caller, state)
        if res.get("ok"):
            self.caller.msg(
                f"{res.get('message')} (settled for {_format_copper(res.get('cost_copper', 0))})."
            )
        else:
            self.caller.msg(f"The request is refused: {res.get('message')}")


class CmdGuildTree(Command):
    """
    Inspect the Wildchild and HOLM guild mastery tree.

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
            try:
                from world import guilds as _G
                self.caller.msg(_G.guilds_roster_text(self.caller))
                return
            except Exception:
                pass
            self.caller.msg(
                f"The realm recognizes {len(WILDCHILD_GUILDS)} guild paths, {len(WILDCHILD_SKILLS)} skills, "
                f"{len(WILDCHILD_SPELLS)} spells, {len(MASTERY_LINKS)} masteries, and {len(CROSS_SKILL_SYNERGIES)} synergies. "
                "Inspect a guild with: guildtree <guild_slug>"
            )
            return
        g = WILDCHILD_GUILDS.get(query)
        if g:
            try:
                from world import guild_reveal
                if not guild_reveal.can_see_guild(self.caller, query):
                    g = None
            except Exception:
                pass
        if not g:
            try:
                from world import guild_reveal
                matches = [k for k in WILDCHILD_GUILDS if query in k and guild_reveal.can_see_guild(self.caller, k)][:8]
            except Exception:
                matches = [k for k in WILDCHILD_GUILDS if query in k][:8]
            self.caller.msg(f"No guild called '{query}'. Closest orders: {', '.join(matches) or 'none'}.")
            return
        lines = [
            f"{g['name']} (HOLM order: {g.get('holm_name', g['name'])}, root: {g.get('alpha_root')}, tier {g.get('tier')}, max level {g.get('max_level')})",
            f"  Skills: {', '.join(g.get('skills', [])) or 'none'}",
            f"  Spells: {', '.join(g.get('spells', [])) or 'none'}",
            f"  Masteries: {', '.join(g.get('masteries', [])) or 'none'}",
        ]
        if query in ("necromancer", "necroscope", "high_lich"):
            fams = ", ".join(f"{k} (cap {v['max_level']})" for k, v in SNOOP_NECROMANCER_SPEC["familiars"].items())
            lines.append(f"  Snoop Necromancer Familiars: {fams}")
        if query == "lava_mage":
            lava_items = [k for k, v in REBOOT_BOUND_GEAR.items() if v.get("guild") == "lava_mage"]
            lines.append(f"  Reboot-bound lava gear: {', '.join(lava_items)} (cast 'mold lava')")
        if query == "dragon_lord":
            lines.append("  Shift via: use 'shapeshift' dragon (super-tank and burst, 20% XP, cannot join parties)")
        self.caller.msg("\n".join(lines))


def load_audio_prefs(caller):
    """Load persistent audio preferences, migrating older session-only settings."""
    from collections.abc import Mapping

    saved = caller.db.v5_audio_prefs
    if not saved:
        legacy = getattr(caller.ndb, "v5_audio_prefs", None)
        if isinstance(legacy, AudioPreferences):
            saved = legacy.to_dict()
        elif isinstance(legacy, Mapping):
            saved = legacy
    data = AudioPreferences().to_dict()
    data.update({"music_enabled": True, "sfx_enabled": True})
    if isinstance(saved, AudioPreferences):
        saved = saved.to_dict()
    if saved and (isinstance(saved, Mapping) or hasattr(saved, "items")):
        for key in data:
            if key in saved:
                data[key] = saved[key]
    base = {key: data[key] for key in AudioPreferences().to_dict()}
    normalized = AudioPreferences(**base).to_dict()
    normalized["music_enabled"] = bool(data["music_enabled"])
    normalized["sfx_enabled"] = bool(data["sfx_enabled"])
    return normalized


def audio_settings_payload(caller, data=None):
    from world.audio_cues import AudioCueDispatcher

    data = dict(data or load_audio_prefs(caller))
    location = getattr(caller, "location", None)
    zone = resolve_zone_track(getattr(location, "key", "valenholm"))
    base = {key: data[key] for key in AudioPreferences().to_dict()}
    track = AudioCueDispatcher().emit_music(zone, AudioPreferences(**base), force=True)
    return {
        "type": "audio_cue",
        "kind": "settings",
        "action": "apply",
        "event": "audio_prefs",
        "prefs": data,
        "zone_track": zone,
        "music": track if track and track.get("action") == "play" else None,
    }


class CmdAudio(Command):
    """
    Configure HOLM Webclient music and sound effects.

    Usage:
      music on
      music off
      music <0-100>
      sound on
      sound off
      audio on
      audio off
      audio mute
      audio music <0-100>
      sfx <0-100>
      audio sfx <0-100>
      audio status

    music on/off controls music only. sound and audio control all sound.
    """

    key = "audio"
    aliases = ["sound", "music", "sfx"]
    locks = "cmd:all()"
    help_category = "System"

    def func(self):
        import math

        data = load_audio_prefs(self.caller)
        name = str(getattr(self, "cmdname", None) or getattr(self, "cmdstring", None) or self.key).lower()
        parts = (self.args or "").strip().lower().split()
        usage = (
            "Use: music on/off, music <0-100>, sound on/off, audio on/off, "
            "audio mute, sfx <0-100>, or audio status."
        )
        changed = False

        def set_all(on):
            data["muted"] = not on
            data["enabled"] = on
            if on:
                data["music_enabled"] = True
                data["sfx_enabled"] = True

        def enable_channel(channel):
            other = "sfx_enabled" if channel == "music_enabled" else "music_enabled"
            if data["muted"] or not data["enabled"]:
                # Previously everything was muted: turn on only the requested channel.
                data[other] = False
            data["muted"] = False
            data["enabled"] = True
            data[channel] = True
            if data["master_volume"] <= 0:
                data["master_volume"] = 0.8

        target = parts[0] if parts else ""
        if len(parts) == 2 and parts[0] in ("music", "sfx", "sound", "audio"):
            target, rest = parts[0], parts[1:]
            action = rest[0] if rest else ""
        elif len(parts) <= 1:
            target = name if name in ("music", "sfx", "sound", "audio") else "audio"
            action = parts[0] if parts else "status"
        else:
            self.caller.msg(usage)
            return

        volume = None
        if action not in ("", "status", "on", "off", "mute", "unmute"):
            raw = action[:-1] if action.endswith("%") else action
            try:
                volume = float(raw)
            except ValueError:
                self.caller.msg(usage)
                return
            if not math.isfinite(volume):
                self.caller.msg(usage)
                return
            volume = max(0.0, min(100.0, volume)) / 100.0

        if action in ("", "status"):
            pass
        elif volume is not None:
            if target == "music":
                field, channel = "music_volume", "music_enabled"
            elif target == "sfx":
                field, channel = "sfx_volume", "sfx_enabled"
            else:
                field, channel = "master_volume", None
            data[field] = volume
            if volume > 0:
                if channel:
                    enable_channel(channel)
                else:
                    set_all(True)
            changed = True
        elif action in ("on", "unmute"):
            if target == "music":
                enable_channel("music_enabled")
                if data["music_volume"] <= 0:
                    data["music_volume"] = 0.7
            elif target == "sfx":
                enable_channel("sfx_enabled")
                if data["sfx_volume"] <= 0:
                    data["sfx_volume"] = 0.8
            else:
                set_all(True)
                if data["master_volume"] <= 0:
                    data["master_volume"] = 0.8
            changed = True
        else:
            if target == "music" and action == "off":
                data["music_enabled"] = False
            elif target == "sfx" and action == "off":
                data["sfx_enabled"] = False
            else:
                set_all(False)
            changed = True

        if changed or not self.caller.db.v5_audio_prefs:
            self.caller.db.v5_audio_prefs = dict(data)
            if getattr(self.caller.ndb, "v5_audio_prefs", None):
                self.caller.ndb.v5_audio_prefs = None

        payload = audio_settings_payload(self.caller, data)
        silent = data["muted"] or not data["enabled"]
        music = "on" if not silent and data["music_enabled"] else "off"
        effects = "on" if not silent and data["sfx_enabled"] else "off"
        state_str = "muted" if data["muted"] else ("active" if data["enabled"] else "off")
        self.caller.msg(
            text=(
                f"Audio is {state_str}: music {music} at {int(round(data['music_volume'] * 100))}%, "
                f"effects {effects} at {int(round(data['sfx_volume'] * 100))}%, "
                f"current ambience: {payload['zone_track']}."
            ),
            audio_cue=payload,
        )


class CmdScales(Command):
    """
    Display canonical HOLM scales (Equipment condition, Hunger, Alignment, AC, Damage, Spellbooks, Rings).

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
            item = {"name": "Fine Steel Broadsword", "condition": "Excellent", "max_condition": "Excellent"}
            decay_equipment(item, steps=3)
            after_decay = (item["condition"], item["max_condition"])
            repair_equipment(item, steps=2)
            after_rep = (item["condition"], item["max_condition"])
            self.caller.msg(
                f"Equipment wear example: after heavy fighting, condition falls to {after_decay[0]} of {after_decay[1]}; "
                f"after a skilled smith's repair, it restores to {after_rep[0]} of {after_rep[1]} (permanent wear lowers ceiling)."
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
                f"The realm holds {len(SPELLBOOKS)} Spellbooks and {len(RINGS_OF_KNOWLEDGE)} Rings of Knowledge (0.45 kg each). "
                f"With them equipped, Identify casts at {pct_id}% and Flame Blade at {pct_fb}%."
            )
            return
        self.caller.msg(
            f"HOLM canonical scales: {len(EQUIPMENT_CONDITION_SCALE)} equipment tiers, {len(HUNGER_SCALE)} hunger states, "
            f"{len(ALIGNMENT_SCALE)} alignment tiers, {len(ARMOR_CLASS_SCALE)} armor tiers, "
            f"{len(DAMAGE_SCALE)} damage tiers across {len(DAMAGE_TYPES)} damage types, "
            f"{len(SPELLBOOKS)} Spellbooks, and {len(RINGS_OF_KNOWLEDGE)} Rings of Knowledge."
        )


class CmdFerryAlias(CmdFerry):
    key = "ferry"
    aliases = ["embark", "cross", "ride", "passage"]


class CmdPayFerryman(Command):
    """
    Pay Charon the Ferryman in Hell to cross the Cinder River.

    Usage:
      pay ferryman
      pay charon
    """

    key = "pay"
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        if not _at_cinder_ferry(self.caller):
            self.caller.msg("Pay whom? Merchants use 'buy <item>' and Charon waits only at the Cinder Ferry in Hell.")
            return
        from world import hell_overhaul
        hell_overhaul.start_crossing(self.caller, 0)


def _at_cinder_ferry(caller):
    """True when the caller is a soul in Hell."""
    from world import hell_overhaul

    return hell_overhaul.is_dead_soul(caller)


def mentions_ferryman(text):
    low = (text or "").lower()
    return any(w in low for w in ("ferryman", "ferry man", "boatman", "charon"))


def try_ferryman_request(caller, text=""):
    """Talking to Charon explains the toll; asking for passage boards the longboat."""
    if not _at_cinder_ferry(caller):
        return False
    from world import hell_overhaul

    low = (text or "").lower()
    if any(w in low for w in ("passage", "cross", "boat", "ride", "take me")):
        hell_overhaul.start_crossing(caller, 0)
    else:
        caller.msg(hell_overhaul.charon_talk(caller))
    return True


def v5_commands():
    return [
        CmdFerryAlias(),
        CmdPayFerryman(),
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
