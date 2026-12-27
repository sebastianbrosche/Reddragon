"""
Commands for Exiled Monarchs, Sovereign Brands, Double Agent betrayal, and Multi-Reboot Dynasties.

  exiles [monarch]              inspect the 6 exiled Monarchs, their islands, odds, and quests
  brand                         inspect your current Sovereign Brand and political standing
  brand swear <monarch>         swear one Sovereign Brand for this reboot
  brand quest <quest_id>        complete an exile Kingmaker quest (shifts Ascendancy odds)
  brand loyalist <quest_id>     crush an exile plot for the sitting Monarch
  brand betray <monarch>        Double Agent: sell out an exile's manifest to the sitting Crown
  dynasty                       inspect the sitting Monarch's Ruling Agenda and Tyrant's Spiral
"""

import json

from evennia import Command
from evennia.server.models import ServerConfig

from world.content_packs import ascendancy_exiles as AE


def _sitting_monarch_key():
    try:
        from world import dm_persona
        p = dm_persona.active_persona()
        slug = str(p.get("slug") or "").strip().lower()
        if slug in AE.MONARCH_KEYS:
            return slug
    except Exception:
        pass
    return "butcher"


def _resolve_monarch(text):
    t = " ".join((text or "").strip().lower().replace("the ", "").split())
    if not t:
        return None
    if t in AE.MONARCH_KEYS:
        return t
    for k in AE.MONARCH_KEYS:
        if k.startswith(t) or AE.MONARCH_NAMES[k].lower().replace("the ", "").startswith(t):
            return k
    return None


def _get_odds(sitting):
    raw = ServerConfig.objects.conf("holm_ascendancy_odds", default="")
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and set(data.keys()) == set(AE.MONARCH_KEYS):
                return data
        except Exception:
            pass
    odds = AE.new_odds(sitting)
    ServerConfig.objects.conf("holm_ascendancy_odds", value=json.dumps(odds))
    return odds


def _save_odds(odds):
    ServerConfig.objects.conf("holm_ascendancy_odds", value=json.dumps(odds))


def _consecutive_reigns():
    try:
        val = int(ServerConfig.objects.conf("holm_dynasty_reigns", default=1) or 1)
        return max(1, val)
    except Exception:
        return 1


def _player_state(char):
    raw = char.db.ascendancy_state
    if isinstance(raw, str) and raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    st = AE.new_player_state(char.key)
    char.db.ascendancy_state = json.dumps(st)
    return st


def _save_player_state(char, st):
    char.db.ascendancy_state = json.dumps(st)


class CmdExiles(Command):
    """
    Inspect the six Exiled Monarchs, their outer island strongholds, Ascendancy odds, and quests.

    Usage:
      exiles
      exiles <monarch>
    """

    key = "exiles"
    aliases = ["exile", "kingmaker"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        sitting = _sitting_monarch_key()
        odds = _get_odds(sitting)
        arg = (self.args or "").strip()

        if arg:
            key = _resolve_monarch(arg)
            if not key:
                caller.msg("Unknown Monarch '%s'. Valid Monarchs: %s." % (arg, ", ".join(AE.MONARCH_KEYS)))
                return
            isl = AE.EXILE_ISLANDS[key]
            bar = "=" * 72
            lines = [
                bar,
                " %s (%s)".center(72) % (AE.MONARCH_NAMES[key].upper(), "SITTING ON THRONE" if key == sitting else "EXILED"),
                bar,
                "  Title        : %s" % AE.MONARCH_TITLES[key],
                "  Stronghold   : %s (%s)" % (isl["island_name"], isl.get("compass", "Outer Archipelago")),
                "  Next-Crown %% : %.1f%%" % float(odds.get(key, 0.0)),
                "  Theme        : %s" % isl.get("theme", ""),
                "",
                "  Rooms on %s:" % isl["island_name"],
            ]
            for rm in isl.get("rooms", []):
                lines.append("    - %s (%s, %.1f m wide)" % (rm["name"], rm.get("enclosure", "open"), float(rm.get("width_m", 4.0))))
            lines.append("")
            lines.append("  Kingmaker Quests:")
            for q in isl.get("quests", []):
                lines.append("    [%s] %s (+%.0f%% odds)" % (q["id"], q["title"], float(q.get("odds_shift", 0))))
                lines.append("      %s" % q.get("summary", ""))
            lines.append("")
            lines.append("  Commands: brand swear %s | brand quest <id> | brand betray %s" % (key, key))
            lines.append(bar)
            caller.msg("\n".join(lines))
            return

        bar = "=" * 72
        lines = [
            bar,
            " THE ASCENDANCY GAMES: EXILED MONARCH ISLANDS".center(72),
            bar,
            "  Sitting Monarch : |Y%s|n (Next-Crown odds: %.1f%%)" % (AE.MONARCH_NAMES[sitting], float(odds.get(sitting, 0.0))),
            "",
            "  The Six Banished Rivals plotting from the Outer Islands:",
        ]
        for key in AE.exiled_monarchs(sitting):
            isl = AE.EXILE_ISLANDS[key]
            qids = ", ".join(q["id"] for q in isl.get("quests", []))
            lines.append(
                "    %-13s | %-26s | %5.1f%% | quests: %s"
                % (AE.MONARCH_NAMES[key], isl["island_name"][:26], float(odds.get(key, 0.0)), qids)
            )
        lines.append("")
        lines.append("  Inspect an exile: exiles <monarch>  |  Swear allegiance: brand swear <monarch>")
        lines.append("  Check the Throne's Dynasty & Tyrant's Spiral: dynasty")
        lines.append(bar)
        caller.msg("\n".join(lines))


class CmdBrand(Command):
    """
    Manage your persistent Sovereign Brand, Kingmaker quests, and Double Agent schemes.

    Usage:
      brand
      brand swear <monarch>
      brand quest <quest_id>
      brand loyalist <quest_id>
      brand betray <monarch>
    """

    key = "brand"
    aliases = ["sovereignbrand", "allegiance"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        sitting = _sitting_monarch_key()
        odds = _get_odds(sitting)
        st = _player_state(caller)
        parts = (self.args or "").strip().split()

        if not parts:
            cur = st.get("brand")
            fav = st.get("royal_favor")
            traitor = st.get("traitor_mark")
            bar = "=" * 72
            lines = [
                bar,
                " SOVEREIGN BRAND & POLITICAL STANDING".center(72),
                bar,
                "  Sitting Monarch : |Y%s|n" % AE.MONARCH_NAMES[sitting],
                "  Your Brand      : %s" % (AE.MONARCH_NAMES[cur] if cur in AE.MONARCH_NAMES else "None (unsworn this reboot)"),
                "  Royal Favor     : %s" % (AE.MONARCH_NAMES[fav] if fav in AE.MONARCH_NAMES else "None"),
                "  Traitor's Mark  : %s" % ("|rACTIVE|n" if traitor else "Clear"),
                "  Double Agent    : %d betrayal(s) on record" % len(st.get("betrayed", [])),
            ]
            if fav and fav in AE.MONARCH_KEYS:
                perks = AE.royal_favor_perks(fav)
                lines.append("  Favor Perks     : %s" % ", ".join(perks[:3]))
            lines.append("")
            lines.append("  Usage: brand swear <monarch> | brand quest <id> | brand loyalist <id> | brand betray <monarch>")
            lines.append(bar)
            caller.msg("\n".join(lines))
            return

        sub = parts[0].lower()
        rest = " ".join(parts[1:]).strip()

        if sub == "swear":
            key = _resolve_monarch(rest)
            if not key:
                caller.msg("Swear to which Monarch? Valid: %s." % ", ".join(AE.MONARCH_KEYS))
                return
            try:
                AE.swear_brand(st, key)
            except AE.AscendancyError as err:
                caller.msg("|r%s|n" % err)
                return
            _save_player_state(caller, st)
            caller.msg(
                "|YYou take the Sovereign Brand of %s!|n "
                "One Brand per reboot: if %s holds the Crown next reboot you gain Royal Favor; "
                "if they lose, expect a Traitor's Mark."
                % (AE.MONARCH_NAMES[key], AE.MONARCH_NAMES[key])
            )
            return

        if sub in ("quest", "loyalist"):
            if not rest:
                caller.msg("Specify a quest ID from 'exiles <monarch>'. Example: brand %s <quest_id>" % sub)
                return
            try:
                res = AE.complete_kingmaker_quest(odds, rest, sitting, loyalist=(sub == "loyalist"))
            except AE.AscendancyError as err:
                caller.msg("|r%s|n" % err)
                return
            _save_odds(odds)
            q_mon = res.get("monarch") or sitting
            if sub == "quest" and q_mon != sitting:
                try:
                    AE.receive_manifest(st, q_mon, sitting)
                    _save_player_state(caller, st)
                except Exception:
                    pass
            caller.msg(
                "|g%s action completed for quest '%s'!|n Next-Crown odds updated: %s now at %.1f%%."
                % (
                    "Loyalist" if sub == "loyalist" else "Kingmaker",
                    rest,
                    AE.MONARCH_NAMES.get(q_mon, q_mon),
                    float(odds.get(q_mon, 0.0)),
                )
            )
            return

        if sub == "betray":
            key = _resolve_monarch(rest)
            if not key or key == sitting:
                caller.msg("Betray which exiled Monarch? Type 'exiles' to see the six banished rivals.")
                return
            if key not in st.get("manifests", []):
                try:
                    AE.receive_manifest(st, key, sitting)
                except Exception:
                    pass
            try:
                res = AE.betray_exile(st, key, sitting, odds=odds)
            except AE.AscendancyError as err:
                caller.msg("|r%s|n" % err)
                return
            _save_player_state(caller, st)
            _save_odds(odds)
            gold = int(res.get("gold", AE.BETRAYAL_GOLD))
            try:
                from world import evennia_systems as sysmod
                sysmod.add_silver(caller, gold)
            except Exception:
                pass
            caller.msg(
                "|Y*** DOUBLE AGENT BETRAYAL! ***|n\n"
                "You hand %s's secret manifest straight to %s's spymasters! "
                "You receive %d silver in blood money, and %s's odds crash to %.1f%%. "
                "If they ever reclaim the Throne, they will remember your name."
                % (AE.MONARCH_NAMES[key], AE.MONARCH_NAMES[sitting], gold, AE.MONARCH_NAMES[key], float(odds.get(key, 0.0)))
            )
            return

        caller.msg("Usage: brand | brand swear <monarch> | brand quest <id> | brand loyalist <id> | brand betray <monarch>")


class CmdDynasty(Command):
    """
    Inspect the sitting Monarch's Ruling Agenda, consecutive reigns, and the Tyrant's Spiral.

    Usage:
      dynasty
    """

    key = "dynasty"
    aliases = ["agenda", "tyrant"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        sitting = _sitting_monarch_key()
        reigns = _consecutive_reigns()
        info = AE.evaluate_dynasty_stage(sitting, reigns)
        agenda = AE.RULING_AGENDAS.get(sitting, {})
        bar = "=" * 72
        lines = [
            bar,
            " DYNASTY & TYRANT'S SPIRAL".center(72),
            bar,
            "  Sitting Monarch : |Y%s|n (%s)" % (AE.MONARCH_NAMES[sitting], AE.MONARCH_TITLES[sitting]),
            "  Consecutive Reign: Reign %d (%s)" % (reigns, info.get("stage_label", "Fresh Crown")),
            "  Ruling Agenda   : %s" % agenda.get("agenda_name", "Sovereign Rule"),
            "  Tax Policy      : %s" % agenda.get("tax_policy", "Standard levy"),
            "  Mass Extinction : %s" % agenda.get("extinction_event", "None active"),
            "  Regicide Bounty : %d silver" % int(info.get("regicide_bounty", AE.BASE_REGICIDE_BOUNTY)),
        ]
        opp = info.get("opposing_merchants", [])
        if opp:
            lines.append("  Opposing Shops  : %s (%s)" % (", ".join(opp), info.get("merchant_status", "grumbling")))
        fled = info.get("fled_merchants", [])
        if fled:
            lines.append("  |rBoarded & Fled  : %s have fled Valenholm for the outer exile islands!|n" % ", ".join(fled))
        lines.append("")
        lines.append("  See the six banished rivals with: exiles  |  Manage your allegiance: brand")
        lines.append(bar)
        caller.msg("\n".join(lines))


def ascendancy_commands():
    return [CmdExiles(), CmdBrand(), CmdDynasty()]
