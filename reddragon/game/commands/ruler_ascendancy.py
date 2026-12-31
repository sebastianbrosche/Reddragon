"""
Player and admin commands for HOLM Ruler Ascendancy world events.

Player commands:
  realm / politics / reign          show ruler, rival, tension, crisis, side
  realm side <people|ruler|rival>   choose your faction
  realm act [action]                take a political action for your side
  realm talk                        speak with a realm envoy via EvMenu
  realm rumor                       hear current uncoloured NPC gossip
  realm history                     list past reigns and outcomes

Builder/Admin commands:
  ruleradmin coronate [archetype]   force a coronation (new reign arc)
  ruleradmin crisis [kind] [secs]   force a time-capped crisis for testing
  ruleradmin tension <0-100>        set world tension
  ruleradmin resolve [side]         force reign resolution and rewards
  ruleradmin clear                  clear active crises immediately
  ruleradmin archetypes             list all 13 ruler archetypes

Zero em dashes or en dashes.
"""

from __future__ import annotations

from evennia import Command
from evennia.utils.evmenu import EvMenu

from world import ruler_archetypes as RA
from world import ruler_ascendancy as ASC


# ======================================================================
# Evennia-native EvMenu Envoy Conversation
# ======================================================================

def _menu_root(caller, raw_string, **kwargs):
    st = ASC.get_state()
    ruler = st["ruler"]
    rival = st["rival"]
    rec = ASC.get_player_record(caller)
    side = rec.get("side")
    side_line = ASC.SIDE_LABELS[side] if side else "no side yet"
    text = (
        "A travel-stained realm envoy lowers his hood beside the square.\n\n"
        "%s (%s) holds the throne, and %s %s. "
        "World tension stands at %d of 100 (%s). You currently back %s.\n\n"
        "%s"
        % (
            ruler.get("name", "The Sovereign"),
            ruler.get("label", "Ruler"),
            rival.get("name", "the rival"),
            rival.get("claim", "claims the crown"),
            int(round(st["tension"])),
            st["phase"],
            side_line,
            ASC.npc_gossip_line(),
        )
    )
    options = [
        {"key": "1", "desc": "Back the People (strikers, guilds, reform)", "goto": (_menu_pick_side, {"side": "people"})},
        {"key": "2", "desc": "Back the Crown (order, levies, stability)", "goto": (_menu_pick_side, {"side": "ruler"})},
        {"key": "3", "desc": "Back the Rival (spies, sabotage, new king)", "goto": (_menu_pick_side, {"side": "rival"})},
        {"key": "4", "desc": "Take an assignment for your current side", "goto": "_menu_actions"},
        {"key": "q", "desc": "Step back into the crowd", "goto": "_menu_exit"},
    ]
    return text, options


def _menu_pick_side(caller, raw_string, side="people", **kwargs):
    _ok, msg = ASC.choose_side(caller, side)
    text = "%s\n\nThe envoy nods once and makes a small mark in a pocket ledger." % msg
    options = [
        {"key": "1", "desc": "Take an assignment now", "goto": "_menu_actions"},
        {"key": "2", "desc": "Return to the briefing", "goto": "_menu_root"},
        {"key": "q", "desc": "Leave the envoy", "goto": "_menu_exit"},
    ]
    return text, options


def _menu_actions(caller, raw_string, **kwargs):
    rec = ASC.get_player_record(caller)
    side = rec.get("side")
    if side not in ASC.VALID_SIDES:
        text = "The envoy taps his inkwell. 'Pick a side first, friend. Neutrality pays nothing.'"
        options = [
            {"key": "1", "desc": "Choose a side", "goto": "_menu_root"},
            {"key": "q", "desc": "Leave", "goto": "_menu_exit"},
        ]
        return text, options
    actions = ASC.SIDE_ACTIONS[side]
    text = "Available work for %s:" % ASC.SIDE_LABELS[side]
    options = []
    for idx, (akey, spec) in enumerate(actions.items(), 1):
        options.append({
            "key": str(idx),
            "desc": "%s (%s)" % (spec["label"], akey),
            "goto": (_menu_do_action, {"action_key": akey}),
        })
    options.append({"key": "b", "desc": "Back", "goto": "_menu_root"})
    options.append({"key": "q", "desc": "Leave", "goto": "_menu_exit"})
    return text, options


def _menu_do_action(caller, raw_string, action_key=None, **kwargs):
    _ok, msg = ASC.perform_action(caller, action_key=action_key)
    options = [
        {"key": "1", "desc": "Back to briefing", "goto": "_menu_root"},
        {"key": "q", "desc": "Leave the envoy", "goto": "_menu_exit"},
    ]
    return msg, options


def _menu_exit(caller, raw_string, **kwargs):
    return "The envoy folds his ledger and melts back into the square.", None


ENVOY_MENU = {
    "_menu_root": _menu_root,
    "_menu_pick_side": _menu_pick_side,
    "_menu_actions": _menu_actions,
    "_menu_do_action": _menu_do_action,
    "_menu_exit": _menu_exit,
}


# ======================================================================
# Player Command: realm / politics / reign
# ======================================================================

class CmdRealm(Command):
    """
    Inspect realm politics, pick a faction, and act in the ascendancy game.

    Usage:
      realm
      politics
      realm side <people|ruler|rival>
      realm act [action]
      realm talk
      realm rumor
      realm history
    """

    key = "realm"
    aliases = ["politics", "reign"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        raw = (self.args or "").strip()
        if not raw:
            caller.msg(ASC.render_realm_status(caller))
            return

        parts = raw.split()
        sub = parts[0].lower()
        rest = parts[1:]

        if sub in ("status", "info"):
            caller.msg(ASC.render_realm_status(caller))
            return

        if sub in ("side", "join", "faction", "pledge"):
            if not rest:
                caller.msg("Choose a side: realm side <people|ruler|rival>")
                return
            _ok, msg = ASC.choose_side(caller, rest[0])
            caller.msg(msg)
            return

        if sub in ("act", "action", "do", "work"):
            action_key = rest[0] if rest else None
            _ok, msg = ASC.perform_action(caller, action_key=action_key)
            caller.msg(msg)
            return

        if sub in ("talk", "envoy", "menu"):
            EvMenu(caller, ENVOY_MENU, startnode="_menu_root", cmd_on_exit=None)
            return

        if sub in ("rumor", "rumour", "gossip", "crier"):
            caller.msg("%s\n%s" % (ASC.town_crier_line(), ASC.npc_gossip_line()))
            return

        if sub in ("masquerade", "ball", "mask"):
            from world import ruler_masquerade as MASQ

            if not rest or rest[0].lower() in ("status", "info"):
                caller.msg(MASQ.render_masquerade_status(caller))
                return
            msub = rest[0].lower()
            margs = rest[1:]
            if msub == "join":
                _ok, msg = MASQ.join_masquerade(caller)
                caller.msg(msg)
                return
            if msub == "watch":
                _ok, msg = MASQ.watch_crowd(caller)
                caller.msg(msg)
                return
            if msub == "unmask" and margs:
                _ok, msg = MASQ.unmask_suspect(caller, " ".join(margs))
                caller.msg(msg)
                return
            if msub == "eject" and margs:
                _ok, msg = MASQ.eject_suspect(caller, " ".join(margs))
                caller.msg(msg)
                return
            if msub == "bribe" and margs:
                _ok, msg = MASQ.bribe_suspect(caller, " ".join(margs))
                caller.msg(msg)
                return
            if msub == "pledge" and margs:
                try:
                    amt = int(margs[0])
                except ValueError:
                    caller.msg("Usage: realm masquerade pledge <gold>")
                    return
                _ok, msg = MASQ.pledge_trust(caller, amt)
                caller.msg(msg)
                return
            if msub == "subdue":
                _ok, msg = MASQ.subdue_breaker(caller)
                caller.msg(msg)
                return
            if msub == "strike":
                _ok, msg = MASQ.attempt_breach(char=caller)
                caller.msg(msg)
                return
            caller.msg(
                "Usage: realm masquerade <status|join|watch|unmask|eject|bribe|pledge|subdue|strike>"
            )
            return

        if sub in ("history", "chronicle", "past"):
            st = ASC.get_state()
            hist = st.get("history") or []
            if not hist:
                caller.msg("No past reigns have concluded yet in this chronicle.")
                return
            lines = ["=== PAST REIGNS ==="]
            for h in hist[-8:]:
                lines.append(
                    "Reign #%d: %s (%s) -> %s"
                    % (h["reign_number"], h["ruler"], h.get("archetype", ""), h["outcome"])
                )
            caller.msg("\n".join(lines))
            return

        caller.msg(
            "Unknown realm subcommand. Try: realm, realm side <people|ruler|rival>, "
            "realm act [action], realm talk, realm rumor, realm history."
        )


# ======================================================================
# Builder / Admin Command: ruleradmin / coronate
# ======================================================================

class CmdRulerAdmin(Command):
    """
    Admin controls for HOLM ruler ascendancy testing and tuning.

    Usage:
      ruleradmin status
      ruleradmin coronate [archetype]
      ruleradmin crisis [ferry_strike|shop_strike|guard_withdrawal|curfew|riot|blockade] [seconds]
      ruleradmin tension <0-100>
      ruleradmin resolve [people|ruler|rival]
      ruleradmin clear
      ruleradmin archetypes
    """

    key = "ruleradmin"
    aliases = ["coronate", "realmadmin"]
    locks = "cmd:perm(Builder)"
    help_category = "Admin"

    def func(self):
        caller = self.caller
        raw = (self.args or "").strip()
        cmd_used = (self.cmdstring or "").strip().lower()

        # Convenience: 'coronate [archetype]' directly triggers coronation
        if cmd_used == "coronate":
            arch = raw.split()[0].lower() if raw else None
            if arch and arch not in RA.ARCHETYPES:
                caller.msg("Unknown archetype '%s'. Valid: %s" % (arch, ", ".join(RA.ARCHETYPE_KEYS)))
                return
            ruler = ASC.on_coronation(archetype=arch, reason="admin_coronation", announced=True)
            caller.msg("Crowned %s (%s). Reign arc started." % (ruler["name"], ruler["label"]))
            return

        if not raw or raw.lower() == "status":
            caller.msg(ASC.render_realm_status(caller))
            return

        parts = raw.split()
        sub = parts[0].lower()
        rest = parts[1:]

        if sub == "archetypes":
            lines = ["Ruler archetypes (%d):" % len(RA.ARCHETYPE_KEYS)]
            for key in RA.ARCHETYPE_KEYS:
                spec = RA.ARCHETYPES[key]
                lines.append("  %s: %s" % (key, spec["label"]))
            caller.msg("\n".join(lines))
            return

        if sub == "coronate":
            arch = rest[0].lower() if rest else None
            if arch and arch not in RA.ARCHETYPES:
                caller.msg("Unknown archetype '%s'. Valid: %s" % (arch, ", ".join(RA.ARCHETYPE_KEYS)))
                return
            ruler = ASC.on_coronation(archetype=arch, reason="admin_coronation", announced=True)
            caller.msg("Crowned %s (%s). Reign arc started." % (ruler["name"], ruler["label"]))
            return

        if sub == "crisis":
            kind = rest[0].lower() if rest else None
            if kind and kind not in ASC.EFFECT_SPECS:
                caller.msg("Unknown crisis '%s'. Valid: %s" % (kind, ", ".join(ASC.EFFECT_SPECS.keys())))
                return
            dur = None
            if len(rest) >= 2:
                try:
                    dur = int(rest[1])
                except ValueError:
                    caller.msg("Duration must be an integer number of seconds.")
                    return
            eff = ASC.trigger_crisis(kind=kind, duration=dur, force=True)
            if eff:
                caller.msg(
                    "Triggered crisis: %s (%d seconds, hard cap %ds)."
                    % (eff["label"], eff["max_duration"], ASC.HARD_MAX_EFFECT_DURATION)
                )
            else:
                caller.msg("Could not trigger crisis.")
            return

        if sub == "tension":
            if not rest:
                caller.msg("Usage: ruleradmin tension <0-100>")
                return
            try:
                val = float(rest[0])
            except ValueError:
                caller.msg("Tension must be a number from 0 to 100.")
                return
            old_t, new_t = ASC.set_tension(val)
            caller.msg("World tension changed from %.1f to %.1f." % (old_t, new_t))
            return

        if sub == "resolve":
            winner = rest[0].lower() if rest else None
            if winner and winner not in ASC.VALID_SIDES:
                caller.msg("Winner must be people, ruler, or rival.")
                return
            res = ASC.resolve_reign(force_winner=winner)
            caller.msg(
                "Reign resolved: %s (%d rewarded). Next ruler: %s (%s)."
                % (
                    res["outcome"],
                    len(res["rewarded"]),
                    res["next_ruler"]["name"],
                    res["next_ruler"]["label"],
                )
            )
            return

        if sub == "masquerade":
            from world import ruler_masquerade as MASQ

            dur = None
            if rest:
                try:
                    dur = int(rest[0])
                except ValueError:
                    caller.msg("Duration must be an integer number of seconds.")
                    return
            st = MASQ.start_masquerade(duration=dur, room=caller.location)
            caller.msg("Started Clover Masquerade (%d masked NPC guests)." % len(st["guests"]))
            return

        if sub == "clear":
            n = ASC.clear_crises()
            caller.msg("Cleared %d active crisis effect(s)." % n)
            return

        caller.msg(
            "Usage: ruleradmin <status|coronate|crisis|tension|resolve|clear|archetypes>"
        )


def ruler_ascendancy_commands():
    return [CmdRealm(), CmdRulerAdmin()]
