[... earlier output omitted: 1145 lines, 44609 characters dropped from the start ...]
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
        if not raw:
            self.caller.msg("Drink what? Check your inventory for carried potions or brews.")
            return
        parts = raw.split()
        query = parts[0].lower()
        target_skill = parts[1].lower() if len(parts) > 1 else None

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
            if target_skill is None and "hell" in cid:
                target_skill = "sword_mastery"
            state = _ensure_player_dict(self.caller)
            tracker = _get_cooldown_tracker(self.caller)
            res = use_consumable(cid, tracker, state, now=time.time(), target_skill=target_skill)
            _sync_player_dict(self.caller, state)
            if res.get("ok"):
                item.delete()
                self.caller.msg(
                    f"You uncork the vial and drink it down. {res['message']} "
                    f"(Recovery window: {res['cooldown_s']:.0f} s.)"
                )
            else:
                self.caller.msg(
                    f"Your stomach rejects another draught so soon. {res['message']} "
                    f"(Wait {res.get('ready_in_s', 0.0):.0f} s.)"
                )
            return

        # Delegate ordinary carried drinks/food to equipment.py
        try:
            from commands.equipment import CmdDrink
            cmd = CmdDrink()
            cmd.caller = self.caller
            cmd.args = self.args
            cmd.cmdstring = self.cmdstring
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
    See the Guild Masters stationed around Valenholm Central Square.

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
                    f"{m['master_name']} of the {m['guild_name']} holds court in Valenholm Central Square.\n"
                    f"  Teaches: {', '.join(m.get('trains', [])) or 'general lore'}\n"
                    f"  Services: {', '.join(m.get('services', [])) or 'none'}"
                )
                return
        lines = [f"Guild Masters gathered at Valenholm Central Square ({len(masters)} orders):"]
        for m in masters:
            lines.append(f"  {m['guild']:18s} : {m['master_name']} ({m['guild_name']})")
        lines.append("Stand in Central Square and type: train <guild> <skill> [points]")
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

        # 2. If first token is not a Central Square guild master, try classic prestige training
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
                "No Guild Master stands here to instruct you. Return to Valenholm Central Square to train."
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
