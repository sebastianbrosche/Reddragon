"""
Smart natural-language help system for HOLM.

Understands real player questions such as:
  help how do I pick a race
  help how do I teleport back to the start
  help how do I join a guild
  help how do I level up
  help how do I save
  help how do I heal
  help how does death work
  help bloodburn / wimpy / chat / plaques / color / ambient

Falls back seamlessly to standard Evennia help and Wildchild spell/skill help.
"""

import re
from commands.v5_commands import CmdHolmHelp, WILDCHILD_SKILLS, WILDCHILD_SPELLS, _slugify, render_help


STOPWORDS = {
    "a", "an", "and", "are", "at", "be", "can", "do", "does", "for", "from",
    "get", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "please",
    "should", "the", "there", "this", "to", "what", "when", "where", "which",
    "who", "why", "with", "would", "you", "your",
}

HOLM_FAQ = [
    {
        "id": "race",
        "title": "Choosing Your Race",
        "phrases": [
            "pick a race", "choose a race", "select a race", "pick race",
            "choose race", "change race", "what race", "which race",
        ],
        "keywords": ["race", "races", "pickrace", "chooserace", "species", "human", "elf", "dwarf", "gnome", "orc"],
        "answer": (
            "Type |wpickrace|n to see the recommended starter races, or |wpickrace all|n for all 27 playable races.\n"
            "Inspect any race with |wraceinfo <race>|n (for example: |wraceinfo elf|n).\n"
            "Lock in your choice with |wpickrace <race>|n (for example: |wpickrace human|n)."
        ),
    },
    {
        "id": "teleport",
        "title": "Returning to the Start (Warp)",
        "phrases": [
            "teleport back", "back to the start", "back to start", "return to start",
            "get back to", "go back to start", "adventurer guild", "i am lost", "im lost",
        ],
        "keywords": ["teleport", "warp", "start", "home", "lost", "stuck", "recall", "entrance"],
        "answer": (
            "Type |wwarp|n from anywhere in the city to teleport straight back to the Adventurer Guild Entrance.\n"
            "You can also type |wmap|n to see your current street and nearby landmarks."
        ),
    },
    {
        "id": "guild",
        "title": "Joining a Guild",
        "phrases": [
            "join a guild", "pick a guild", "choose a guild", "join guild",
            "pick a class", "choose a class", "become a paladin", "become a warrior",
        ],
        "keywords": ["guild", "guilds", "class", "join", "portal", "paladin", "warrior", "mage", "rogue", "cleric", "order"],
        "answer": (
            "1. Reach Level 3 by fighting north on Longship Row and typing |wadvance|n in the Level Room (|we|n from Adventurer Guild Entrance).\n"
            "2. From the Adventurer Guild Entrance, walk |wsw|n into the Portal Room.\n"
            "3. Step through one of the seven base guild doorways: |wwarrior|n, |wevoker|n, |wmartial_artist|n, |wheathen|n, |wweaver|n, |wshifter|n, |wwayfarer|n.\n"
            "4. Inside that Guild Hall, type |wjoin|n (or |wjoin guild|n) to swear your oath, or |wtalk <guildmaster>|n for the full menu.\n"
            "Type |wguilds|n anytime to list the guilds open to you. Many more branch off the seven as you rise. Others exist. They are not taking walk-ins."
        ),
    },
    {
        "id": "level",
        "title": "Leveling Up & Experience",
        "phrases": [
            "level up", "gain a level", "how to level", "spend xp", "spend experience",
            "advance level", "get stronger",
        ],
        "keywords": ["level", "advance", "xp", "exp", "experience", "achman", "train"],
        "answer": (
            "1. Walk |wn|n from the Adventurer Guild Entrance onto Longship Row and fight monsters with |wkill <monster>|n.\n"
            "2. When you have enough XP, walk |ws|n back to the Adventurer Guild Entrance and then |we|n into the Level Room.\n"
            "3. Type |wadvance|n before Achman the Judge to spend XP and gain a level (plus max HP and a full heal).\n"
            "Once in a guild, advance guild ranks with |wadvance guild|n inside your Guild Hall."
        ),
    },
    {
        "id": "save",
        "title": "Saving Your Character",
        "phrases": [
            "save my game", "save progress", "save character", "how to save", "log out",
        ],
        "keywords": ["save", "saving", "quit", "logout", "disconnect", "progress"],
        "answer": (
            "HOLM saves your character, gear, XP, level, and achievements automatically in real time.\n"
            "There is no manual save command needed. Type |wquit|n whenever you want to disconnect safely."
        ),
    },
    {
        "id": "heal",
        "title": "Healing, Eating & Recovering HP/SP",
        "phrases": [
            "heal myself", "restore hp", "restore health", "get health back", "regain hp",
            "how to eat", "how to drink", "restore mana",
        ],
        "keywords": ["heal", "healing", "hp", "health", "eat", "food", "drink", "potion", "rest", "mana", "sp", "recover"],
        "answer": (
            "Your HP and SP regenerate naturally when you are out of combat.\n"
            "You can also eat food (|weat <item>|n), drink from flasks or potions (|wdrink <item>|n), "
            "or visit Herbalist Sela in the Apothecary for healing salves.\n"
            "Tip: set |wwimpy 25|n so you automatically flee before a tough fight kills you."
        ),
    },
    {
        "id": "death",
        "title": "Death, HELL & Charon's Ferry",
        "phrases": [
            "death work", "when i die", "if i die", "leave hell", "get out of hell",
            "escape hell", "cross the river", "river acheron",
        ],
        "keywords": ["death", "die", "died", "dying", "hell", "lucifer", "charon", "ferryman", "acheron", "boat", "resurrect", "reincarnate"],
        "answer": (
            "If your HP hits 0, you wake up in |rHELL|n before Lucifer Morningstar.\n"
            "From HELL:\n"
            "  |we|n -> Hall of Resurrection\n"
            "  |ww|n -> Hall of Reincarnation\n"
            "  |ws|n -> Docks of the River Acheron (|wtalk to ferryman|n, then |wenter boat|n to pay the toll and cross back)\n"
            "After crossing, walk east through the Tunnel of Flame to return straight to the Adventurer Guild Entrance."
        ),
    },
    {
        "id": "bloodburn",
        "title": "Blood Bar",
        "phrases": [
            "blood burn", "blood bar", "how does bloodburn",
        ],
        "keywords": ["bloodburn", "bloodbar", "blood"],
        "answer": (
            "The Blood Bar lets you channel your rage for a fierce combat surge at the cost of health.\n"
            "Type |wboom|n to inspect your Blood Bar or unleash it during a fight."
        ),
    },
    {
        "id": "wimpy",
        "title": "Wimpy (Auto-Flee)",
        "phrases": [
            "auto flee", "run away", "flee automatically", "set wimpy",
        ],
        "keywords": ["wimpy", "flee", "escape", "retreat"],
        "answer": (
            "Type |wwimpy <percent>|n (for example: |wwimpy 25|n) to automatically flee combat when your HP drops to or below that percentage.\n"
            "Type |wwimpy 0|n to never auto-flee, or |wflee|n manually during any fight."
        ),
    },
    {
        "id": "chat",
        "title": "Global Chat & Talking",
        "phrases": [
            "talk to players", "global chat", "other players", "send a message",
        ],
        "keywords": ["chat", "ooc", "gchat", "say", "tell", "who", "channel"],
        "answer": (
            "Use |wchat <message>|n (aliases: |wooc|n, |wgchat|n) to speak on the global channel seen by all online players.\n"
            "Type |wchat off|n to mute global chat or |wchat on|n to rejoin.\n"
            "Use |wsay <message>|n to speak to people in your current room, and |wwho|n to see who is online."
        ),
    },
    {
        "id": "plaques",
        "title": "Plaques & Realm Rankings",
        "phrases": [
            "top players", "read plaque", "leaderboard", "guild plaque",
        ],
        "keywords": ["plaque", "plaques", "rank", "ranking", "rankings", "leaderboard", "top"],
        "answer": (
            "Type |wplaques|n anywhere to see the realm's top adventurers.\n"
            "Inside any Guild Hall or the Plaque Rooms (|ww|n from the Adventurer Guild Entrance), type |wread plaque|n to inspect the white marble plaque."
        ),
    },
    {
        "id": "color",
        "title": "ANSI Colors",
        "phrases": [
            "turn off color", "turn on color", "change colors", "ansi colors",
        ],
        "keywords": ["color", "colour", "colors", "colours", "ansi"],
        "answer": (
            "ANSI colors are ON by default so rooms, exits, items, monsters, and combat hits are easy to scan.\n"
            "Type |wcolor off|n for plain text or |wcolor on|n to restore colors."
        ),
    },
    {
        "id": "ambient",
        "title": "Ambient Environmental Messages",
        "phrases": [
            "turn off ambient", "silence ambient", "stop ambient", "environmental messages",
        ],
        "keywords": ["ambient", "ambients", "environment", "environmental", "atmosphere"],
        "answer": (
            "Ambient cues telegraph moon tides, arcane ley surges, nearby roaming mobs, and city watch bells.\n"
            "Type |wambient off|n to silence them completely, or |wambient on|n to turn them back on."
        ),
    },
    {
        "id": "equipment",
        "title": "Weapons, Armor & Inventory",
        "phrases": [
            "wield a weapon", "equip a weapon", "pick up", "put on armor", "wear armor",
        ],
        "keywords": ["wield", "weapon", "weapons", "wear", "armor", "equip", "equipment", "inventory", "get", "drop", "keep"],
        "answer": (
            "Pick up starter weapons on the floor at the Adventurer Guild Entrance with |wget <item>|n.\n"
            "Wield any weapon you carry with |wwield weapon|n (or |wwield <item>|n), and wear armor with |wwear <item>|n.\n"
            "Check your gear with |weq|n and your pack with |wi|n. Mark precious items safe from dropping with |wkeep <item>|n."
        ),
    },
    {
        "id": "combat",
        "title": "Combat, Skills & Spells",
        "phrases": [
            "how to fight", "attack a monster", "kill a monster", "use skills", "cast spells",
        ],
        "keywords": ["combat", "fight", "fighting", "kill", "attack", "skill", "skills", "spell", "spells", "cast", "summary"],
        "answer": (
            "Start a fight with |wkill <monster>|n (for example: |wkill rat|n on Longship Row north of the Guild Entrance).\n"
            "Type |wskills|n to see your abilities, |wuse '<skill>'|n for martial skills, |wcast '<spell>'|n for spells, and |wsummary|n for your combat stats."
        ),
    },
    {
        "id": "achievements",
        "title": "Achievements & Sovereign Decrees",
        "phrases": [
            "read achievement", "how do achievements", "sovereign decree",
        ],
        "keywords": ["achievement", "achievements", "boon", "decree", "sovereign"],
        "answer": (
            "Type |wachievements|n to list your unlocked milestones.\n"
            "Type |wachievements read <name>|n to read the full Sovereign decree for any achievement."
        ),
    },
]


def _tokenize(text):
    clean = re.sub(r"[^a-z0-9\s]", " ", (text or "").lower())
    return [t for t in clean.split() if t and t not in STOPWORDS]


def answer_natural_help(query):
    """Score a natural-language question against HOLM_FAQ. Return formatted answer or None."""
    raw = re.sub(r"[^a-z0-9\s]", " ", (query or "").lower()).strip()
    if not raw:
        return None
    tokens = _tokenize(raw)
    if not tokens:
        return None

    best_entry = None
    best_score = 0
    for entry in HOLM_FAQ:
        score = 0
        for phrase in entry["phrases"]:
            if phrase in raw:
                score += 6
        kw_set = set(entry["keywords"])
        for tok in tokens:
            if tok in kw_set:
                score += 3
            else:
                for kw in kw_set:
                    if len(tok) >= 4 and (kw.startswith(tok) or tok.startswith(kw)):
                        score += 1
                        break
        if score > best_score:
            best_score = score
            best_entry = entry

    if best_entry is None or best_score < 3:
        return None
    return "|C[HOLM Help: %s]|n\n%s" % (best_entry["title"], best_entry["answer"])


def _has_exact_command(caller, topic):
    """Return True if topic exactly matches a command key or alias on caller."""
    low = (topic or "").strip().lower()
    if not low or " " in low:
        return False
    try:
        for cmd in caller.cmdset.current.commands:
            if cmd.key.lower() == low:
                return True
            if any(a.lower() == low for a in (cmd.aliases or [])):
                return True
    except Exception:
        pass
    return False


class CmdSmartHelp(CmdHolmHelp):
    """
    Universal HOLM help with natural-language question support.

    Usage:
      help
      help <command | topic | skill | spell>
      help how do I pick a race
      help how do I teleport back to the start
    """

    key = "help"
    aliases = ["helpv5", "holmhelp", "?"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        topic = (self.args or "").strip()
        cmdname = (self.cmdstring or "help").lower()
        low_party = " ".join(topic.lower().split())
        if low_party in ("boring old fighter", "boring old fighters", "steel dancer", "blade dancer"):
            from world import way_of_steel as WS

            spec = WS.BRANCHES["steel_dancer"]
            intro = "%s is a Way of Steel weapon specialty (%s). It follows Oathknight or Paladin." % (
                spec["name"], spec["role"])
            self.caller.msg(intro + "\n" + WS.branch_skills_text("steel_dancer"))
            return
        if low_party == "party":
            from world import party_hints

            self.caller.msg(party_hints.help_text(self.caller))
            return
        if low_party in ("party dice", "pdice"):
            from commands.party import CmdPartyDice

            self.caller.msg(CmdPartyDice.__doc__.strip())
            return
        if not topic:
            self.caller.msg(render_help(None))
            return

        from commands.v5_commands import _show_chant_help

        if _show_chant_help(self.caller, topic):
            return

        # 0. Progressive mastery-gated spell/skill help (Wave E).
        try:
            from world.mastery_help import render_mastery_help

            prog = render_mastery_help(self.caller, topic)
            if prog:
                self.caller.msg(prog)
                return
        except Exception:
            pass

        # 1. Exact Wildchild spell or skill match.
        slug = _slugify(topic)
        if slug in WILDCHILD_SPELLS or slug in WILDCHILD_SKILLS or slug in ("shapeshift", "dragon_lord", "dragon_form"):
            super().func()
            return

        # 2. If it is a multi-word question (natural language), try smart FAQ first.
        is_question = (" " in topic) or topic.endswith("?")
        if is_question:
            faq = answer_natural_help(topic)
            if faq:
                self.caller.msg(faq)
                return

        # 3. Exact Evennia command match takes priority for single-word commands.
        if _has_exact_command(self.caller, topic):
            from evennia.commands.default.help import CmdHelp as DefaultCmdHelp

            if not hasattr(self, "topic"):
                self.parse()
            if not getattr(self, "cmdset", None):
                self.cmdset = self.caller.cmdset.current
            DefaultCmdHelp.func(self)
            return

        # 4. Known newbie_onboarding topic match.
        rendered = render_help(topic)
        if cmdname in ("helpv5", "holmhelp") or (
            "Unknown help topic" not in rendered and "No specific topic" not in rendered
        ):
            self.caller.msg(rendered)
            return

        # 5. Single-word smart FAQ match (e.g. "help hell", "help bloodburn", "help race").
        faq = answer_natural_help(topic)
        if faq:
            self.caller.msg(faq)
            return

        # 6. Standard Evennia fallback.
        if not hasattr(self, "topic"):
            self.parse()
        if not getattr(self, "cmdset", None):
            self.cmdset = self.caller.cmdset.current
        super().func()


def smart_help_commands():
    return [CmdSmartHelp()]
