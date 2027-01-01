"""
Commands for Task Points (TP), the 44 Wishes catalog, and Equipment Sacrifice.

  tp                            view your Task Points, exploration %, and active wishes
  wishes [tier]                 browse all 44 Wishes (greater, lesser, holm, one_time)
  wish <name>                   spend Task Points at the Wishing Pool of Valenholm
  sacrifice <item> [confirm]    permanently sacrifice rare/antique gear for Task Points
"""

import json

from evennia import Command

from world.content_packs import task_points_wishes as TP


def _get_record(char):
    raw = char.db.tp_record
    if isinstance(raw, str) and raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    rec = TP.new_character_record()
    char.db.tp_record = json.dumps(rec)
    return rec


def _save_record(char, rec):
    char.db.tp_record = json.dumps(rec)


def _resolve_wish_key(text):
    t = " ".join((text or "").strip().lower().replace("_", " ").split())
    if not t:
        return None
    slug = t.replace(" ", "_")
    if slug in TP.WISHES:
        return slug
    for k, w in TP.WISHES.items():
        if w["name"].lower() == t or k == t:
            return k
    hits = [k for k, w in TP.WISHES.items() if k.startswith(slug) or w["name"].lower().startswith(t)]
    if len(hits) == 1:
        return hits[0]
    sub = [k for k, w in TP.WISHES.items() if t in w["name"].lower() or slug in k]
    if len(sub) == 1:
        return sub[0]
    return None


def _item_to_sacrifice_dict(obj):
    rarity = getattr(obj.db, "rarity", None) or getattr(obj.db, "tier", None) or "common"
    reboots = int(getattr(obj.db, "reboots_survived", 0) or getattr(obj.db, "age_reboots", 0) or 0)
    inscriptions = int(getattr(obj.db, "inscriptions", 0) or 0)
    living = bool(getattr(obj.db, "living_bond", False))
    return {
        "name": obj.key,
        "rarity": str(rarity),
        "reboots_survived": reboots,
        "inscriptions": inscriptions,
        "living_bond": living,
    }


class CmdTaskPoints(Command):
    """
    Show your Task Points balance, exploration milestones, active wishes, and body metrics.

    Usage:
      tp
    """

    key = "tp"
    aliases = ["taskpoints", "task points"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        rec = _get_record(caller)
        metrics = TP.body_metrics(rec)
        wishes_owned = rec.get("wishes", {}) or {}
        bar = "=" * 72
        lines = [
            bar,
            " TASK POINTS & WISHES (ZERO PAY-TO-WIN)".center(72),
            bar,
            "  Available TP     : |Y%d TP|n  (Lifetime earned: %d TP, spent: %d TP)" % (
                int(rec.get("tp", 0)), int(rec.get("tp_earned_total", rec.get("tp_earned", 0)) or 0),
                max(0, int(rec.get("tp_earned_total", 0) or 0) - int(rec.get("tp", 0) or 0))
            ),
            "  Earn TP from     : Quests, Map Exploration %%, Hidden Rooms, Equipment Sacrifice",
            "  Wishing Granter  : %s" % TP.WISH_GRANTER,
            "  Sacrifice Altar  : %s" % TP.SACRIFICE_ALTAR,
            "  Body Metrics     : %d cm tall, %d kg carry capacity" % (
                int(metrics["height_cm"]), int(metrics["carry_kg"])
            ),
            "  Milestones Hit   : %s" % (
                ", ".join("%d%%" % m for m in rec.get("milestones", [])) or "None yet"
            ),
        ]
        if wishes_owned:
            wlist = ", ".join("%s (x%d)" % (TP.WISHES[k]["name"] if k in TP.WISHES else k, v) for k, v in wishes_owned.items())
            lines.append("  Active Wishes    : |g%s|n" % wlist)
        else:
            lines.append("  Active Wishes    : None yet (type 'wishes' to browse all %d wishes)" % len(TP.WISHES))
        lines.append("")
        lines.append("  Commands: wishes [greater|lesser|holm] | wish <name> | sacrifice <item> confirm")
        lines.append(bar)
        caller.msg("\n".join(lines))


class CmdWishes(Command):
    """
    Browse the 44 Task Point Wishes (classic Islands of Myth and HOLM originals).

    Usage:
      wishes
      wishes greater
      wishes lesser
      wishes holm
    """

    key = "wishes"
    aliases = ["wishlist"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        rec = _get_record(caller)
        arg = (self.args or "").strip().lower()
        tier = arg if arg in ("greater", "lesser", "holm", "one_time", "repeatable") else None
        if arg and tier is None:
            caller.msg("Filter options: wishes [greater | lesser | holm | one_time | repeatable]")
            return

        if tier == "holm":
            items = [w for w in TP.list_wishes(record=rec) if w.get("source") == TP.HOLM]
        elif tier in ("one_time", "repeatable"):
            want_rep = (tier == "repeatable")
            items = [w for w in TP.list_wishes(record=rec) if bool(w.get("repeatable")) == want_rep]
        else:
            items = TP.list_wishes(tier=tier, record=rec)

        bar = "=" * 72
        header = " THE WISHING POOL OF VALENHOLM (%d WISHES%s)" % (
            len(items), (" - " + tier.upper()) if tier else ""
        )
        lines = [
            bar,
            header.center(72),
            bar,
            "  Your Balance: |Y%d TP|n   (Zero pay-to-win: earned only in-game)" % int(rec.get("tp", 0)),
            "",
        ]
        for w in items:
            cost = w.get("next_cost")
            cost_str = ("%3d TP" % int(cost)) if cost is not None else "  MAX "
            rank = int(w.get("current_rank", 0))
            rank_str = (" [rank %d]" % rank) if rank > 0 else ""
            lines.append("  %-26s | %s | %-7s | %s%s" % (
                w["name"][:26], cost_str, str(w.get("tier", "")).upper()[:7], w.get("desc", "")[:48], rank_str
            ))
        lines.append("")
        lines.append("  Spend TP with: wish <name>  |  Filter: wishes greater | wishes lesser | wishes holm")
        lines.append(bar)
        caller.msg("\n".join(lines))


class CmdWish(Command):
    """
    Spend Task Points to claim a permanent Wish at the Wishing Pool of Valenholm.

    Usage:
      wish <name>
    """

    key = "wish"
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip()
        if not arg:
            caller.msg("Wish for what? Type 'wishes' to browse all %d available wishes." % len(TP.WISHES))
            return
        wkey = _resolve_wish_key(arg)
        if not wkey:
            caller.msg("No wish matches '%s'. Type 'wishes' to see the full catalog." % arg)
            return
        from world import guild_master_training as MT
        if wkey in MT.CAP_WISHES:
            ok, why = MT.wish_check(caller, MT.CAP_WISHES[wkey])
            if not ok:
                caller.msg(why)
                return
        rec = _get_record(caller)
        res = TP.grant_wish(rec, wkey)
        if not res.get("ok"):
            caller.msg("|r%s|n" % res.get("reason", "The Wishing Pool refuses that wish."))
            return
        _save_record(caller, rec)
        w = TP.WISHES[wkey]
        caller.msg(
            "|Y*** WISH GRANTED: %s (Rank %d) ***|n\n"
            "  Spent %d TP. Remaining balance: %d TP.\n"
            "  Effect: %s"
            % (w["name"], int(res.get("rank", 1)), int(res.get("cost", 0)), int(rec.get("tp", 0)), w.get("desc", ""))
        )


class CmdSacrifice(Command):
    """
    Permanently sacrifice equipment at the Collector's Altar to earn Task Points.
    Rarer and older (antique) gear yields far more Task Points.

    Usage:
      sacrifice <item>
      sacrifice <item> confirm
    """

    key = "sacrifice"
    aliases = ["sac", "offer"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        words = (self.args or "").strip().split()
        if not words:
            caller.msg("Sacrifice which item, or offer your life to a god? Usage: sacrifice <item> [confirm] | sacrifice <god> <maxed skill> [confirm]")
            return
        try:
            from world import pantheon
            if pantheon.find_god(words[0]) is not None:
                from commands.wave3_commands import CmdPrestigeSacrifice
                cmd = CmdPrestigeSacrifice()
                cmd.caller = caller
                cmd.args = self.args
                cmd.func()
                return
        except Exception:
            pass
        confirm = len(words) >= 2 and words[-1].lower() == "confirm"
        query = " ".join(words[:-1] if confirm else words).strip().lower()

        inv = [o for o in caller.contents if not getattr(o.db, "worn", False) and not getattr(o.db, "wielded", False)]
        match = None
        for obj in inv:
            if obj.key.lower() == query or any(a.lower() == query for a in obj.aliases.all()):
                match = obj
                break
        if match is None:
            for obj in inv:
                if query in obj.key.lower():
                    match = obj
                    break
        if match is None:
            caller.msg("You are not carrying an unequipped item matching '%s'. (Remove or unwield it first.)" % query)
            return

        item_dict = _item_to_sacrifice_dict(match)
        est = TP.calculate_sacrifice_tp(item_dict)
        if not confirm:
            caller.msg(
                "At %s, sacrificing |w%s|n (%s, %d reboots old) would permanently destroy it for |Y%d TP|n.\n"
                "To proceed, type: |wsacrifice %s confirm|n"
                % (TP.SACRIFICE_ALTAR, match.key, item_dict["rarity"], item_dict["reboots_survived"], int(est["total_tp"]), query)
            )
            return

        rec = _get_record(caller)
        res = TP.sacrifice_equipment(rec, item_dict)
        if not res.get("ok"):
            caller.msg("|r%s|n" % res.get("reason", "That item cannot be sacrificed."))
            return
        _save_record(caller, rec)
        name = match.key
        match.delete()
        caller.msg(
            "|YThe Collector's Altar consumes %s in a quiet flare of violet ash!|n\n"
            "  You earn |Y+%d TP|n (New balance: %d TP)."
            % (name, int(res.get("tp_awarded", 0)), int(rec.get("tp", 0)))
        )


def wish_commands():
    return [CmdTaskPoints(), CmdWishes(), CmdWish(), CmdSacrifice()]
