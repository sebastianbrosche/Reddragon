from evennia import default_cmds
from evennia.commands.default.syscommands import SystemMultimatch

from commands.aliases import CmdCommandAlias, CmdUncommand
from commands.autowalk import CmdAutopilot, CmdPausePilot
from commands.traveler_autowalk import CmdTravelerAutowalk
from commands.equipment import (
    CmdDrop,
    CmdEquipment,
    CmdGet,
    CmdInventory,
    CmdKeep,
    CmdRemove,
    CmdSyncEq,
    CmdGive,
    CmdFeed,
    CmdUnkeep,
    CmdUnwield,
    CmdWear,
    CmdWield,
    consumable_commands,
)
from commands.emotes import CmdEmoteApropos, CmdShowEmote
from commands.look import CmdReddragonLook
from commands.mapcmd import CmdMap
from commands.ferry_service import CmdFerrySchedule
from commands.syncillium import CmdSyncIllium
from commands.movement import CmdWarp, movement_commands
from commands.travel_canon import travel_canon_commands
from commands.speedwalk import CmdSpeedwalk
from commands.nomatch import CmdReddragonNoMatch
from commands.syncworld import CmdSyncWorld
from commands.quests import quest_commands
from commands.combat import combat_commands
from commands.corpse import corpse_commands
from commands.spells import spell_commands
from commands.prestige import prestige_commands, CmdSkills
from commands.playground import playground_commands
from commands.races import race_commands
from commands.celestial import celestial_commands
from commands.achievements import achievement_commands
from commands.ecosystem import ecosystem_commands
from commands.throne import throne_commands
from commands.town_reputation import town_reputation_commands
from commands.pantheon import pantheon_commands
from commands.blood_bar import blood_bar_commands
from commands.events import event_commands
from commands.ascendancy import ascendancy_commands
from commands.wishes import wish_commands
from commands.wave3_commands import wave3_commands
from commands.overcap import overcap_commands
from commands.v4_commands import v4_commands
from commands.v5_commands import v5_commands
from commands.hell_commands import hell_overhaul_commands
from commands.stats_commands import stats_commands
from commands.plaque_commands import plaque_commands
from commands.preferences import preference_commands
from commands.chat import chat_commands
from commands.smart_help import smart_help_commands
from commands.druid_clouds import druid_cloud_commands
from commands.vision import vision_commands
from commands.kings_grace import kings_grace_commands
from commands.weakspots import weakspot_commands
from commands.secret_entrances import secret_entrance_commands
from commands.bloodmancer import bloodmancer_commands
from commands.hexing import hexing_commands
from commands.puzzles_kol import puzzle_commands
from commands.campfire import campfire_commands
from commands.traveler_guild import traveler_guild_commands
from commands.gnosis import gnosis_commands
from commands.newbie_quests import newbie_quest_commands
from commands.onboarding import onboarding_commands
from commands.party import party_commands


class CharacterCmdSet(default_cmds.CharacterCmdSet):
    key = "DefaultCharacter"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()
        self.add(CmdSyncWorld())
        self.add(CmdReddragonLook())
        for cmd in movement_commands():
            self.add(cmd)
        self.add(CmdWarp())
        self.add(CmdSpeedwalk())
        self.add(CmdEmoteApropos())
        self.add(CmdShowEmote())
        self.add(CmdCommandAlias())
        self.add(CmdUncommand())
        self.add(CmdAutopilot())
        self.add(CmdPausePilot())
        self.add(CmdTravelerAutowalk())
        self.add(CmdMap())
        self.add(CmdFerrySchedule())
        self.add(CmdSyncIllium())
        self.add(CmdReddragonNoMatch())
        for cmd in (CmdGet(), CmdDrop(), CmdKeep(), CmdUnkeep(), CmdWear(), CmdRemove(),
                    CmdWield(), CmdUnwield(), CmdEquipment(), CmdInventory(), CmdSyncEq(),
                    CmdGive(), CmdFeed()):
            self.add(cmd)
        for cmd in consumable_commands():
            self.add(cmd)
        for cmd in quest_commands():
            self.add(cmd)
        for cmd in combat_commands():
            self.add(cmd)
        for cmd in corpse_commands():
            self.add(cmd)
        for cmd in spell_commands():
            self.add(cmd)
        self.add(CmdSkills())
        for cmd in prestige_commands():
            self.add(cmd)
        from commands.lineup_commands import lineup_commands
        for cmd in lineup_commands():
            self.add(cmd)
        from commands.mage import mage_commands
        for cmd in mage_commands():
            self.add(cmd)
        from commands.ashen_fist import ashen_fist_commands
        for cmd in ashen_fist_commands():
            self.add(cmd)
        from commands.openings import openings_commands
        for cmd in openings_commands():
            self.add(cmd)
        for cmd in playground_commands():
            self.add(cmd)
        for cmd in race_commands():
            self.add(cmd)
        for cmd in celestial_commands():
            self.add(cmd)
        for cmd in achievement_commands():
            self.add(cmd)
        for cmd in ecosystem_commands():
            self.add(cmd)
        for cmd in throne_commands():
            self.add(cmd)
        for cmd in town_reputation_commands():
            self.add(cmd)
        for cmd in pantheon_commands():
            self.add(cmd)
        for cmd in blood_bar_commands():
            self.add(cmd)
        for cmd in event_commands():
            self.add(cmd)
        for cmd in ascendancy_commands():
            self.add(cmd)
        for cmd in wish_commands():
            self.add(cmd)
        for cmd in wave3_commands():
            self.add(cmd)
        for cmd in overcap_commands():
            self.add(cmd)
        for cmd in v4_commands():
            self.add(cmd)
        for cmd in v5_commands():
            self.add(cmd)
        for cmd in stats_commands():
            self.add(cmd)
        for cmd in plaque_commands():
            self.add(cmd)
        for cmd in hell_overhaul_commands():
            self.add(cmd)
        for cmd in preference_commands():
            self.add(cmd)
        for cmd in chat_commands():
            self.add(cmd)
        for cmd in smart_help_commands():
            self.add(cmd)
        for cmd in druid_cloud_commands():
            self.add(cmd)
        for cmd in vision_commands():
            self.add(cmd)
        for cmd in kings_grace_commands():
            self.add(cmd)
        for cmd in weakspot_commands():
            self.add(cmd)
        from commands.way_of_steel_cmds import way_of_steel_commands
        for cmd in way_of_steel_commands():
            self.add(cmd)
        for cmd in secret_entrance_commands():
            self.add(cmd)
        for cmd in bloodmancer_commands():
            self.add(cmd)
        for cmd in hexing_commands():
            self.add(cmd)
        for cmd in puzzle_commands():
            self.add(cmd)
        for cmd in campfire_commands():
            self.add(cmd)
        for cmd in gnosis_commands():
            self.add(cmd)
        for cmd in newbie_quest_commands():
            self.add(cmd)
        for cmd in traveler_guild_commands():
            self.add(cmd)
        for cmd in onboarding_commands():
            self.add(cmd)
        # Party system goes last so the real 'party' command replaces the old v5 stub.
        for cmd in party_commands():
            self.add(cmd)
        for cmd in travel_canon_commands():
            self.add(cmd)
        # Re-add the Trade channel after newbie quest aliases, which otherwise replace it.
        from commands.dawnweaver import dawnweaver_commands
        for cmd in dawnweaver_commands():
            self.add(cmd)
        from commands.chat import CmdTrade as ChannelCmdTrade
        self.add(ChannelCmdTrade())
        # The shared newbie action command can be displaced by overlapping aliases.
        from commands.newbie_quests import CmdPull
        self.add(CmdPull())
        # Retention features: Explorer Rank, LFG, session summary, prompt, screenreader.
        from commands.retention_cmds import retention_commands
        for cmd in retention_commands():
            self.add(cmd)
        # Timed global events and Grand Ticket Lottery commands.
        from commands.events_cmd import events_commands
        for cmd in events_commands():
            self.add(cmd)
        # Nemesis bounty board and hidden world discoveries.
        from commands.nemesis import nemesis_commands
        for cmd in nemesis_commands():
            self.add(cmd)
        from commands.discoveries import discovery_commands
        for cmd in discovery_commands():
            self.add(cmd)
        from commands.pet_bounty import pet_bounty_commands
        for cmd in pet_bounty_commands():
            self.add(cmd)

        # XP refund perk: unlearn (Wayfarer 10, Mage 12, Heathen 12).
        from commands.unlearn import unlearn_commands
        for cmd in unlearn_commands():
            self.add(cmd)

        # Witch broom, cauldron potions, Unraveler blood, souls and patrons.
        from commands.witch_unraveler import witch_unraveler_commands
        for cmd in witch_unraveler_commands():
            self.add(cmd)

        # Druid woodsman gathering: gather roots, leaves, binding.
        from commands.druid_gather import gather_commands
        for cmd in gather_commands():
            self.add(cmd)

        # Druid deepening: forms, crystals, thornblade enchants, companions.
        from commands.druid_arts import druid_arts_commands
        for cmd in druid_arts_commands():
            self.add(cmd)



        # First-time player hints toggle (hints off / hints on).
        from commands.first_steps import first_steps_commands
        for cmd in first_steps_commands():
            self.add(cmd)
        # Gear wear and smith repair: repair, repair all, repair estimate.
        from commands.gear_repair import gear_repair_commands
        for cmd in gear_repair_commands():
            self.add(cmd)

        # Offline dictionary and personal vocabulary.
        from commands.glossary import glossary_commands
        for cmd in glossary_commands():
            self.add(cmd)

        # Quest log: the alchemy journal and discoveries share the 'journal'
        # alias and displaced 'quests' entirely. Re-add it last so the log works.
        from commands.quests import CmdQuests
        self.add(CmdQuests())
        # Typing and English progress: typing, words.
        from commands.literacy import literacy_commands
        for cmd in literacy_commands():
            self.add(cmd)
        # Ruler ascendancy politics and admin controls: realm, politics, ruleradmin.
        from commands.ruler_ascendancy import ruler_ascendancy_commands
        for cmd in ruler_ascendancy_commands():
            self.add(cmd)

        # Scent tracking counterplay: cover tracks, false trail, pass without trace.
        from commands.tracking import tracking_commands
        for cmd in tracking_commands():
            self.add(cmd)

        # Necromancer branch of Heathen: corpses, minions, lichdom.
        from commands.necromancer import necromancer_commands
        for cmd in necromancer_commands():
            self.add(cmd)

        # Barbarian longship raids on coastal towns: raid, raid join.
        from commands.barbarian_raids import raid_commands
        for cmd in raid_commands():
            self.add(cmd)

        # Christmas and birthday presents.
        from commands.gifts import gift_commands
        for cmd in gift_commands():
            self.add(cmd)

        # World lore: lore, lore <topic>.
        from commands.lore import lore_commands
        for cmd in lore_commands():
            self.add(cmd)


class AccountCmdSet(default_cmds.AccountCmdSet):
    key = "DefaultAccount"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()
        self.add(CmdSyncWorld())
        self.add(CmdReddragonNoMatch())
        from commands.chat import CmdWizard, CmdLast

        self.add(CmdWizard())
        self.add(CmdLast())
        from commands.passwords import password_commands
        for cmd in password_commands():
            self.add(cmd)
        from commands.retention_cmds import CmdWho as RetentionWho
        self.add(RetentionWho())
        # Wayfarer guild deepening (31 Dec 2026).
        try:
            from commands.wayfarer_commands import wayfarer_commands
            for cmd in wayfarer_commands():
                self.add(cmd)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()


class UnloggedinCmdSet(default_cmds.UnloggedinCmdSet):
    key = "DefaultUnloggedin"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()


class SessionCmdSet(default_cmds.SessionCmdSet):
    key = "DefaultSession"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()
