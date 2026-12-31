"""
Repair command for HOLM gear wear (world.gear_wear).

Usage:
  repair estimate [item]
  repair <item>
  repair all

Stand with a smith or armorer. Prices scale with item value and damage.
"""

from evennia import Command

from world import gear_wear as GW

NO_SMITH = (
    "No smith or armorer here. Try Forgemaster Torin at the "
    "Blacksmith, the Weaponsmith or the Armorer in Valenholm."
)


def _gold(n):
    return "%d gold" % int(n)


class CmdRepair(Command):
    """
    Repair worn armor and weapons at a smith or armorer.

    Usage:
      repair estimate
      repair estimate <item>
      repair <item>
      repair all

    Gear wears down slowly over hundreds of fights. The smith
    restores it to pristine for gold, based on the item's value
    and how damaged it is.
    """

    key = "repair"
    aliases = ["mend", "fix gear"]
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        args = (self.args or "").strip()
        # The clockwork attic newbie quest uses 'repair clock'. Let it answer first.
        try:
            from world import newbie_quests

            if newbie_quests.try_newbie_quest_action(caller, "repair", args):
                return
        except Exception:
            pass
        low = args.lower()
        smith = GW.repairer_in_room(caller)
        if not smith:
            caller.msg(NO_SMITH)
            return
        if not args or low in ("estimate", "est", "cost"):
            self._estimate(caller, None)
            return
        if low.startswith("estimate ") or low.startswith("est "):
            self._estimate(caller, args.split(None, 1)[1].strip())
            return
        if low == "all":
            self._repair_all(caller, smith)
            return
        self._repair_one(caller, smith, args)

    def _estimate(self, caller, name):
        if name:
            item = self._find(caller, name)
            if not item:
                return
            cost = GW.repair_cost(item, owner=caller)
            if cost <= 0:
                caller.msg("%s is pristine. No repair needed." % item.key)
            else:
                caller.msg("%s is %s. Repair: %s." % (item.key, GW.tier_of(item), _gold(cost)))
            return
        gear = GW.carried_gear(caller)
        damaged = [g for g in gear if GW.repair_cost(g, owner=caller) > 0]
        if not gear:
            caller.msg("You carry no armor or weapons.")
            return
        if not damaged:
            caller.msg("All your gear is pristine. No repair needed.")
            return
        lines = ["Repair estimate:"]
        total = 0
        for g in damaged:
            cost = GW.repair_cost(g, owner=caller)
            total += cost
            lines.append("  %s (%s): %s" % (g.key, GW.tier_of(g), _gold(cost)))
        lines.append("All: %s. You carry %s." % (_gold(total), _gold(GW.purse(caller))))
        caller.msg("\n".join(lines))

    def _find(self, caller, name):
        gear = GW.carried_gear(caller)
        low = name.lower()
        exact = [g for g in gear if g.key.lower() == low]
        if exact:
            return exact[0]
        partial = [g for g in gear if low in g.key.lower() or any(low == str(a).lower() for a in g.aliases.all())]
        if not partial:
            caller.msg("You carry no armor or weapon called '%s'." % name)
            return None
        if len(partial) > 1:
            caller.msg("Which one? " + ", ".join(g.key for g in partial[:6]))
            return None
        return partial[0]

    def _repair_one(self, caller, smith, name):
        item = self._find(caller, name)
        if not item:
            return
        cost = GW.repair_cost(item, owner=caller)
        if cost <= 0:
            caller.msg("%s looks it over. '%s is already pristine.'" % (smith.key, item.key))
            return
        have = GW.purse(caller)
        if have < cost:
            caller.msg("Repairing %s costs %s. You carry %s." % (item.key, _gold(cost), _gold(have)))
            return
        GW.spend(caller, cost)
        GW.repair_item(item)
        caller.msg("%s repairs %s for %s. It is pristine again.\n%s" % (
            smith.key, item.key, _gold(cost), GW.smith_remark()))

    def _repair_all(self, caller, smith):
        damaged = GW.damaged_gear(caller)
        if not damaged:
            caller.msg("%s looks over your gear. 'Nothing here needs me.'" % smith.key)
            return
        have = GW.purse(caller)
        done, spent, skipped = [], 0, []
        for item in damaged:
            cost = GW.repair_cost(item, owner=caller)
            if spent + cost > have:
                skipped.append(item)
                continue
            GW.spend(caller, cost)
            GW.repair_item(item)
            spent += cost
            done.append(item)
        lines = []
        if done:
            lines.append("%s repairs %s for %s." % (
                smith.key, ", ".join(i.key for i in done), _gold(spent)))
            lines.append(GW.smith_remark())
        if skipped:
            lines.append("Not enough gold for %s." % ", ".join(i.key for i in skipped))
        caller.msg("\n".join(lines))


def gear_repair_commands():
    GW.install_hooks()
    return [CmdRepair()]
