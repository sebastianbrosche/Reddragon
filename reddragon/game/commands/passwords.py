"""
Password commands for HOLM saved characters.

  setpassword <new password>          Choose or change your own password.
  @setpassword <account> = <password> Staff only: set a password for an account
                                      that was saved before passwords were
                                      required, or that forgot its password.
"""

from evennia import default_cmds

Command = default_cmds.MuxCommand


class CmdSetPassword(Command):
    """
    Choose or change the password of your saved character.

    Usage:
      setpassword <new password>

    Saved characters log in with their name and password. Temporary
    characters choose a password when they save: save <name> <password>.
    """

    key = "setpassword"
    aliases = ["setpass"]
    locks = "cmd:pperm(Player)"
    help_category = "Character"
    account_caller = True

    def func(self):
        from server.conf.autologin import password_problem

        account = self.account
        if account is None:
            self.msg("You need to be logged in to set a password.")
            return
        if getattr(account.db, "ephemeral", False):
            self.msg(
                "Temporary characters are not saved yet. Save yours and choose a "
                "password with |wsave <name> <password>|n."
            )
            return
        new_password = self.args.strip()
        problem = password_problem(new_password)
        if problem:
            self.msg("Usage: setpassword <new password>. " + problem)
            return
        account.set_password(new_password)
        account.save()
        account.db.holm_password_chosen = True
        self.msg(
            "|gPassword set.|n Next time you connect, type |w%s|n and then your password."
            % account.username
        )
        # Old resume tokens stop working when the password changes; refresh this client.
        try:
            from server.conf.login_tokens import send_token

            for sess in account.sessions.all():
                send_token(sess, account)
        except Exception:
            pass


class CmdAdminSetPassword(Command):
    """
    Set the password of an account (staff only).

    Usage:
      @setpassword <account> = <new password>
    """

    key = "@setpassword"
    locks = "cmd:pperm(Admin)"
    help_category = "Admin"
    account_caller = True

    def func(self):
        from evennia.accounts.models import AccountDB
        from server.conf.autologin import password_problem

        if not self.rhs:
            self.msg("Usage: @setpassword <account> = <new password>")
            return
        name = self.lhs.strip()
        new_password = self.rhs.strip()
        problem = password_problem(new_password)
        if problem:
            self.msg(problem)
            return
        account = AccountDB.objects.filter(username__iexact=name).first()
        if account is None:
            self.msg("No account named '%s'." % name)
            return
        account.set_password(new_password)
        account.save()
        account.db.holm_password_chosen = True
        self.msg("Password set for %s." % account.username)


def password_commands():
    return [CmdSetPassword(), CmdAdminSetPassword()]
