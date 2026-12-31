"""Commands for Christmas and birthday presents."""

import math

from evennia import Command
from world import gifts as G


def handle_talk(caller, words, verb="talk"):
    low = [w.lower() for w in words]
    if not low:
        return False
    if low[0] in ("santa",):
        rest = low[1:]
    elif low[:2] == ["saint", "nicholas"]:
        rest = low[2:]
    elif low[0] == "postmaster":
        rest = low[1:]
    else:
        return False
    tag = "postmaster" if low[0] == "postmaster" else "santa"
    if not G.at_npc(caller, tag):
        G.tell(caller, G.location_hint("birthday" if tag == "postmaster" else "christmas"))
        return True
    topic = " ".join(rest)
    wants = any(w in topic.split() for w in ("present", "presents", "gift", "gifts", "parcel", "parcels"))
    if tag == "santa" and (wants or (verb == "ask" and not topic)):
        G.claim(caller, "christmas")
    elif tag == "postmaster" and wants:
        G.collect(caller)
    else:
        G.speak(caller, tag)
        if tag == "santa":
            G.tell(caller, "Type ask santa for a present to request your yearly present.")
        else:
            G.tell(caller, "Type collect to pick up waiting presents.")
    return True


class CmdChristmas(Command):
    """
    See when Santa gives presents, or ask Santa for your present.

    Usage:
      christmas
      santa
      santa present
      ask santa for a present
    """
    key = "christmas"
    aliases = ["santa"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        here = G.at_npc(caller, "santa")
        if arg in ("present", "gift", "claim"):
            G.claim(caller, "christmas")
            return
        if arg:
            G.tell(caller, "Type christmas, or santa present while standing with Santa.")
            return
        if here:
            G.speak(caller, "santa")
        start, end = G.window("christmas")
        if G.is_open("christmas"):
            G.tell(caller, "Santa is giving presents now.")
        else:
            when = G.day_name(start) if start == end else "%s through %s" % (G.day_name(start), G.day_name(end))
            G.tell(caller, "Santa gives presents on %s." % when)
        G.tell(caller, G.location_hint("christmas"))
        year = G.claim_year("christmas")
        if G.eligible(caller) and G.claimed(caller, "christmas", year):
            G.tell(caller, "Your account has already received its present for %d." % year)
        else:
            G.tell(caller, "Type ask santa for a present. Each account receives one present per year.")


class CmdTickets(Command):
    """
    Show your gift tickets and the remaining time on an active Ticket of Life.

    Usage:
      tickets
    """
    key = "tickets"
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        G.show_tickets(self.caller)


class CmdBirthday(Command):
    """
    Show your character's birthday and any presents waiting at the post.

    Your birthday is the anniversary of the day your character was created.
    The first present arrives on your first anniversary.

    Usage:
      birthday
    """
    key = "birthday"
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        if self.args.strip():
            G.tell(caller, "Your character's birthday is the day it was created and cannot be changed.")
        if not G.eligible(caller):
            G.warn(caller, "Only saved adventurer characters have birthday presents.")
            return
        G.check_birthday(caller)
        created = G.created_date(caller)
        day = G.today()
        G.tell(caller, "%s was created on %d %s %d." % (
            caller.key, created.day, created.strftime("%B"), created.year))
        if created.month == 2 and created.day == 29:
            G.tell(caller, "In years without 29 February, the birthday is on 28 February.")
        this_year = G.anniversary(created, day.year)
        if day.year > created.year and this_year == day:
            G.tell(caller, "Today is your birthday.")
        else:
            year = day.year if this_year > day else day.year + 1
            year = max(year, created.year + 1)
            nxt = G.anniversary(created, year)
            G.tell(caller, "Your next birthday is %d %s %d." % (nxt.day, nxt.strftime("%B"), nxt.year))
        notice = G.login_notice(caller)
        if notice:
            G.tell(caller, notice)
        else:
            G.tell(caller, "No birthday present is waiting for you.")


class CmdCollect(Command):
    """
    Collect birthday presents from the Postmaster in Valenholm City Bank.

    Usage:
      collect
    """
    key = "collect"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        arg = self.args.strip().lower()
        if arg and arg not in ("present", "presents", "gift", "gifts", "mail", "parcel", "parcels", "all", "birthday"):
            G.tell(self.caller, "Type collect to pick up your presents from the Postmaster.")
            return
        G.collect(self.caller)


ADMIN_HELP = (
    "giftadmin",
    "giftadmin open | close | auto",
    "giftadmin window <MM-DD> <MM-DD>",
    "giftadmin life <minutes>",
    "giftadmin setup",
    "giftadmin test <character>",
    "giftadmin mail <character>",
    "giftadmin reset <character>",
)


class CmdGiftAdmin(Command):
    """
    Manage and test Christmas and birthday presents.

    Usage:
      giftadmin
      giftadmin open
      giftadmin close
      giftadmin auto
      giftadmin window <MM-DD> <MM-DD>
      giftadmin life <minutes>
      giftadmin setup
      giftadmin test <character>
      giftadmin mail <character>
      giftadmin reset <character>

    open and close override the Christmas calendar. auto returns to the calendar.
    test gives a separate Christmas test present without using the yearly claim.
    mail sends a test birthday parcel to the character.
    reset clears this year's Christmas claim for the character's account.
    """
    key = "giftadmin"
    locks = "cmd:perm(Admin)"
    help_category = "Building"

    def allowed(self):
        return bool(self.access(self.caller, "cmd"))

    def target(self, name):
        from evennia.objects.models import ObjectDB
        if not name:
            return self.caller
        qs = ObjectDB.objects.filter(db_typeclass_path="typeclasses.characters.Character", db_key__iexact=name)
        found = list(qs[:2])
        if len(found) != 1:
            G.warn(self.caller, "Could not find one character called %s." % name)
            return None
        return found[0]

    def func(self):
        c = self.caller
        if not self.allowed():
            G.warn(c, "Only wizards can manage presents.")
            return
        parts = self.args.strip().split()
        action = parts[0].lower() if parts else "status"
        rest = " ".join(parts[1:])

        if action in ("open", "close", "auto") and len(parts) == 1:
            G.state(create=True).db.mode_christmas = "closed" if action == "close" else action
            G.tell(c, "Christmas is now %s." % ("open" if G.is_open("christmas") else "closed"))
            if action == "auto":
                G.tell(c, "Santa follows the calendar again.")
            return

        if action == "window":
            try:
                if len(parts) != 3:
                    raise ValueError()
                G.set_window("christmas", parts[1], parts[2])
            except ValueError:
                G.warn(c, "Usage: giftadmin window <MM-DD> <MM-DD>")
                return
            G.tell(c, "Christmas presents are available from %s through %s, inclusive." % (
                G.day_name(parts[1]), G.day_name(parts[2])))
            return

        if action == "life":
            try:
                if len(parts) != 2:
                    raise ValueError()
                minutes = int(parts[1])
                if not 1 <= minutes <= 1440:
                    raise ValueError()
            except ValueError:
                G.warn(c, "Usage: giftadmin life <minutes>, from 1 to 1440.")
                return
            G.state(create=True).db.life_minutes = minutes
            G.tell(c, "New Tickets of Life will last %d minutes when used." % minutes)
            return

        if action == "setup":
            G.startup()
            G.tell(c, "The Christmas tree, Santa and the Postmaster have been checked.")
            return

        if action in ("test", "mail", "reset"):
            target = self.target(rest)
            if target is None:
                return
            if not G.eligible(target):
                G.warn(c, "That character cannot receive presents.")
                return
            if action == "test":
                made = G.award(target, "christmas")
                G.show_awards(target, "christmas", made)
                G.tell(c, "Gave %s a test Christmas present." % target.key)
            elif action == "mail":
                # A separate test parcel does not consume a yearly birthday.
                from evennia.utils.create import create_message
                post = G.find("postmaster")
                msg = create_message(post if post is not None else "The Postmaster",
                                     "A test birthday present is waiting at the Postmaster.",
                                     receivers=target, header="Birthday present")
                msg.tags.add("new", category="mail")
                parcels = G.pending(target)
                parcels.append({"event": "birthday", "year": G.today().year, "mail": int(msg.pk),
                                "sent": G.today().isoformat(), "test": True})
                target.db.holm_gift_mail = parcels
                target.msg(G.login_notice(target))
                if target != c:
                    G.tell(c, "Sent %s a test birthday parcel." % target.key)
            else:
                year = G.claim_year("christmas")
                G.reset_claim(target, "christmas", year)
                G.tell(c, "Cleared the %d Christmas claim for %s's account." % (year, target.key))
            return

        start, end = G.window("christmas")
        c.msg("\n".join([
            "Christmas: %s (%s)." % ("open" if G.is_open("christmas") else "closed", G.mode("christmas")),
            "Window: %s through %s." % (start, end),
            "Ticket of Life: %d minutes." % G.life_minutes(),
        ] + list(ADMIN_HELP[1:])))


def gift_commands():
    return [CmdChristmas(), CmdTickets(), CmdBirthday(), CmdCollect(), CmdGiftAdmin()]
