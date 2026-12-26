from evennia import default_cmds
from evennia.commands.default.syscommands import SystemMultimatch

from commands.aliases import CmdCommandAlias, CmdUncommand
from commands.autowalk import CmdAutopilot, CmdPausePilot
from commands.emotes import CmdEmoteApropos, CmdShowEmote
from commands.look import CmdReddragonLook
from commands.movement import movement_commands
from commands.nomatch import CmdReddragonNoMatch
from commands.syncworld import CmdSyncWorld


class CharacterCmdSet(default_cmds.CharacterCmdSet):
    key = "DefaultCharacter"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()
        self.add(CmdSyncWorld())
        self.add(CmdReddragonLook())
        for cmd in movement_commands():
            self.add(cmd)
        self.add(CmdEmoteApropos())
        self.add(CmdShowEmote())
        self.add(CmdCommandAlias())
        self.add(CmdUncommand())
        self.add(CmdAutopilot())
        self.add(CmdPausePilot())
        self.add(CmdReddragonNoMatch())


class AccountCmdSet(default_cmds.AccountCmdSet):
    key = "DefaultAccount"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()
        self.add(CmdSyncWorld())
        self.add(CmdReddragonNoMatch())


class UnloggedinCmdSet(default_cmds.UnloggedinCmdSet):
    key = "DefaultUnloggedin"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()


class SessionCmdSet(default_cmds.SessionCmdSet):
    key = "DefaultSession"

    def at_cmdset_creation(self):
        super().at_cmdset_creation()
