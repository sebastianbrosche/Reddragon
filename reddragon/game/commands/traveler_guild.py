"""
Travelers' Guild skill and spell commands (29 Dec 2026).
"""

from evennia import Command


class _TravelerCmd(Command):
    locks = "cmd:all()"
    help_category = "Travelers' Guild"
    skill = ""

    def run(self, TG):
        raise NotImplementedError

    def func(self):
        from world import traveler_guild as TG

        msg = self.run(TG)
        if msg:
            self.caller.msg(TG.wrap(msg))


class CmdLight(_TravelerCmd):
    """Cast light, a Travelers' Guild spell. Usage: light"""

    key = "light"
    aliases = ["cast light"]

    def run(self, TG):
        return TG.do_light(self.caller)


class CmdFindFirewood(_TravelerCmd):
    """Find firewood outdoors. Usage: find firewood"""

    key = "find firewood"
    aliases = ["scavenge wood", "scavenge", "gather wood", "firewood", "find wood"]

    def run(self, TG):
        return TG.do_find_firewood(self.caller)


class CmdCampfire(_TravelerCmd):
    """Build a campfire from firewood. Usage: campfire"""

    key = "campfire"
    aliases = ["build campfire", "fire building", "make camp"]

    def run(self, TG):
        verb = (self.cmdstring or "").lower()
        if verb in ("extinguish", "douse"):
            fire = TG.fire_here(self.caller.location)
            if fire is None or not getattr(fire.db, "traveler_fire_until", None):
                return "There is no traveler campfire here to put out."
            fire.delete()
            return "You scatter the campfire."
        return TG.do_campfire(self.caller)


class CmdForage(_TravelerCmd):
    """Forage for wild food outdoors. Usage: forage"""

    key = "forage"

    def run(self, TG):
        return TG.do_forage(self.caller)


class CmdHerbGathering(_TravelerCmd):
    """Gather healing herbs outdoors. Usage: herb gathering"""

    key = "herb gathering"
    aliases = ["gather herbs", "herbs"]

    def run(self, TG):
        return TG.do_herb_gathering(self.caller)


class CmdCook(_TravelerCmd):
    """Cook foraged food over a campfire. Usage: cook [food]"""

    key = "cook"

    def run(self, TG):
        return TG.do_cook(self.caller, self.args)


class CmdTrailRations(_TravelerCmd):
    """Pack a cooked meal into trail rations. Usage: trail rations"""

    key = "trail rations"
    aliases = ["rations", "pack rations"]

    def run(self, TG):
        return TG.do_trail_rations(self.caller)


class CmdTrack(_TravelerCmd):
    """Read tracks of nearby creatures. Usage: track"""

    key = "track"
    aliases = ["tracking"]

    def run(self, TG):
        return TG.do_track(self.caller, self.args)


class CmdForcedMarch(_TravelerCmd):
    """Push on and recover energy. Usage: forced march"""

    key = "forced march"

    def run(self, TG):
        return TG.do_forced_march(self.caller)


class CmdWeatherEndurance(_TravelerCmd):
    """Show weather endurance. Usage: weather endurance"""

    key = "weather endurance"

    def run(self, TG):
        return TG.do_weather(self.caller)


class CmdCampLore(_TravelerCmd):
    """Show camp lore. Usage: camp lore"""

    key = "camp lore"

    def run(self, TG):
        return TG.do_camp_lore(self.caller)


class CmdTinning(_TravelerCmd):
    """Preserve food into travel tins. Usage: tinning [food]"""

    key = "tinning"
    aliases = ["tin"]

    def run(self, TG):
        return TG.do_tinning(self.caller, self.args)


class CmdTorchMaking(_TravelerCmd):
    """Craft a pitch torch from firewood. Usage: torch making"""

    key = "torch making"
    aliases = ["make torch"]

    def run(self, TG):
        return TG.do_torch_making(self.caller)


class CmdSkinning(_TravelerCmd):
    """Skin a corpse for hides. Usage: skinning [corpse]"""

    key = "skinning"
    aliases = ["skin"]

    def run(self, TG):
        return TG.do_skinning(self.caller, self.args)


class CmdFishing(_TravelerCmd):
    """Fish outdoors or near water. Usage: fishing"""

    key = "fishing"
    aliases = ["fish"]

    def run(self, TG):
        return TG.do_fishing(self.caller)


class CmdHerbPreservation(_TravelerCmd):
    """Press carried herbs into stronger salves. Usage: herb preservation"""

    key = "herb preservation"
    aliases = ["preserve herbs"]

    def run(self, TG):
        return TG.do_herb_preservation(self.caller)


class CmdAwareness(_TravelerCmd):
    """Survey the room for traps and hidden foes. Usage: awareness"""

    key = "awareness"

    def run(self, TG):
        return TG.do_awareness(self.caller)


def traveler_guild_commands():
    return [
        CmdLight(), CmdTinning(), CmdFindFirewood(), CmdTorchMaking(),
        CmdCampfire(), CmdSkinning(), CmdForage(), CmdFishing(),
        CmdHerbGathering(), CmdHerbPreservation(), CmdCook(),
        CmdTrailRations(), CmdTrack(), CmdForcedMarch(),
        CmdWeatherEndurance(), CmdCampLore(), CmdAwareness(),
    ]
