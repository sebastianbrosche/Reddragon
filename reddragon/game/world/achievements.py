"""
Sovereign Achievements and Decrees for HOLM (Valenholm).

Three lifespans:
  1. Reboot       keyed to the current reboot_id, expires when the reboot rotates.
  2. Incarnation  bound to the current race and guild, cleared on reincarnate.
  3. Legendary    permanent, survives reboots and reincarnations. Reserved strictly
                  for Server-First feats (tracked globally) and true late-game feats.
                  At most two Legendary Boons can be equipped at a time.

Default unlock notifications are a single compact line. Players read the full
bespoke Sovereign decree on demand with: achievements read <title or number>.

Every hook is wrapped so an achievement bug can never break combat, casting,
race rolling, guild oaths, or prestige.
"""

import json
import re
import textwrap
import time

LEGENDARY_SLOTS = 2
SERVER_FIRSTS_CONF_KEY = "reddragon_server_firsts"

BEAST_WORDS = (
    "rat", "hound", "dog", "beetle", "ferret", "magpie", "tom", "cat", "weasel", "crab",
    "pigeon", "piglet", "boar", "jackal", "mongrel", "wolf", "werewolf", "bear", "spider",
    "snake", "bat", "crow", "fox", "toad", "frog", "lizard", "vermin", "beast",
)

# lifespan: reboot | incarnation | legendary
# Only true Server-First feats and true Late-Game feats may use lifespan == "legendary".
ACHIEVEMENTS = {
    # ---------------------------------------------------------- reboot (temporary)
    "certified_rat_chow": {
        "name": "Certified Rat Chow",
        "lifespan": "reboot",
        "tier": "Reboot",
        "issuer": "The High Marshal of Valenholm",
        "how": "Fall twice in a row to the same low-level monster.",
        "boon": "+15% damage against beasts and vermin",
        "lines": [
            "Word reached the garrison that {foe} bested you twice in succession.",
            "High Sovereign Valen permits no citizen of Valenholm to lose their nerve",
            "to gutter vermin. Take this writ of vengeance and settle the score.",
        ],
    },
    "first_blood_of_the_reboot": {
        "name": "First Blood of the Reboot",
        "lifespan": "reboot",
        "tier": "Reboot",
        "issuer": "High Sovereign Valen",
        "how": "Be the first to slay a monster in this reboot.",
        "boon": "+3% experience from kills (this reboot)",
        "lines": [
            "The bells of Valenholm had barely stilled from the turning of the realm",
            "when {name} drew the first blood of the new cycle.",
            "Let the watchtowers mark your blade swift and ready.",
        ],
    },
    "fistfight_with_destiny": {
        "name": "Fistfight With Destiny",
        "lifespan": "reboot",
        "tier": "Reboot",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay a monster with no weapon wielded.",
        "boon": "+10% unarmed damage",
        "lines": [
            "You brought down {foe} with bare knuckles alone, refusing steel or staff.",
            "The Crown of Valenholm respects a fighter who needs no iron to hold a street.",
        ],
    },
    "cursed_by_the_dice": {
        "name": "Cursed by the Dice",
        "lifespan": "reboot",
        "tier": "Reboot",
        "issuer": "The Crown of Valenholm",
        "how": "Roll stats averaging below -15% overall.",
        "boon": "+2% critical hit chance",
        "lines": [
            "Fortune dealt you a grim hand at your birthright roll, {name}.",
            "By decree of High Sovereign Valen, those who march forward anyway",
            "shall carry the Crown's small grace in battle.",
        ],
    },
    "tactical_cowardice": {
        "name": "Tactical Withdrawal",
        "lifespan": "reboot",
        "tier": "Reboot",
        "issuer": "The High Marshal of Valenholm",
        "how": "Flee from a Level 1 monster.",
        "boon": "+5% dodge chance",
        "lines": [
            "You broke off from {foe} before the fight was lost.",
            "Valenholm has plenty of graves for heroes who forgot how to run.",
            "Keep your footing light while this cycle endures.",
        ],
    },
    "pied_piper": {
        "name": "Pied Piper of Valenholm",
        "lifespan": "reboot",
        "tier": "Reboot",
        "issuer": "The Crown of Valenholm",
        "how": "Clear every living rat from the streets of Valenholm.",
        "boon": "+10% damage against vermin and stray cats",
        "lines": [
            "Not a single sewer rat remains alive within the walls of Valenholm.",
            "The granary wardens send their gratitude, though the alley cats now prowl hungry.",
        ],
    },
    "hound_friend": {
        "name": "Hound-Friend",
        "lifespan": "reboot",
        "tier": "Reboot",
        "issuer": "High Sovereign Valen",
        "how": "Feed a street dog until it bonds with you as a loyal companion.",
        "boon": "+5% dodge chance while your street dog trots beside you",
        "lines": [
            "A stray hound of Valenholm has sworn itself to your heels.",
            "The Crown favours those who earn loyalty without coin or chain.",
        ],
    },
    "one_percent_club": {
        "name": "The One Percent Club",
        "lifespan": "reboot",
        "tier": "Reboot",
        "rarity": "rare",
        "issuer": "The High Marshal of Valenholm",
        "how": "Escape a fight with less than 1% HP (or 1 HP) remaining.",
        "boon": "+12% dodge chance",
        "lines": [
            "You slipped away from {foe} with a single breath left between you and the flagstones.",
            "The Sovereign's healers call that sheer stubbornness, and reward your footwork.",
        ],
    },
    "twenty_fold_martyr": {
        "name": "Twenty-Fold Martyr",
        "lifespan": "reboot",
        "tier": "Reboot",
        "rarity": "rare",
        "issuer": "High Sovereign Valen",
        "how": "Fall twenty times in a single reboot and keep rising.",
        "boon": "+15% damage against all foes",
        "lines": [
            "Twenty times you fell in the streets of Valenholm, and twenty times you stood back up.",
            "The Crown grants a boon of iron grit to those who refuse to stay down.",
        ],
    },
    # ---------------------------------------------------------- incarnation (temporary)
    "penny_slot_grandma": {
        "name": "Penny Slot Grandma",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Lucky Lever Room",
        "how": "Pull the slot machine one hundred times.",
        "boon": "A sore arm and the respect of the machine",
        "lines": [
            "One hundred pulls, {name}. Somewhere a grandmother with a cup of coins",
            "and a cigarette nods at you across the smoke. You are one of them now.",
            "The machine has started calling you sweetie.",
        ],
    },
    "rising_blade": {
        "name": "Rising Blade of Valenholm",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Crown of Valenholm",
        "how": "Reach Level 2 or higher in this incarnation.",
        "boon": "+5 Max HP, +2% experience from kills",
        "lines": [
            "You have stepped beyond your first uncertain hours in Valenholm, {name}.",
            "May your steel hold true as the deeper roads open before you.",
        ],
    },
    "freak_of_nature": {
        "name": "Blessed Bloodline",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "High Sovereign Valen",
        "how": "Accept a race roll with one stat at least +35% above baseline.",
        "boon": "Title: Blessed Bloodline, +2% experience from kills",
        "lines": [
            "The royal heralds took note when your birthright roll struck {stat}.",
            "Such natural talent is rare in Valenholm. Spend it on deeds worthy of song.",
        ],
    },
    "oathbound": {
        "name": "Oathbound",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Silver Seal of Valenholm",
        "how": "Swear an oath to a guild in the Hall of Guild Masters.",
        "boon": "Title: Oathbound, +3% gold from kills",
        "lines": [
            "By witness of the Silver Seal, {name} has taken the oath of {guild}.",
            "Serve your order well in this life, for the realm remembers those who keep faith.",
        ],
    },
    "moon_touched": {
        "name": "Moon-Touched",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Sovereign's Chancery of Valenholm",
        "how": "Cast a Cosmologist or Druid spell while the three-moon sky boosts it.",
        "boon": "Title: Moon-Touched, +2% critical hit chance",
        "lines": [
            "The three moons lent their tide to your spellwork over Valenholm.",
            "The Chancery records your attunement for the span of this incarnation.",
        ],
    },
    # ---------------------------------------------------------- single-species tiered milestones (50 / 100 / 250)
    "rat_catcher": {
        "name": "Rat Catcher",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 50 rats (sewer rats, barn rats, or any rat species).",
        "boon": "+3% damage against rats and vermin",
        "lines": [
            "Fifty rats sent to the great gutter in the sky.",
            "The granary wardens of Valenholm admit you are at least as useful as an alley cat, {name}.",
        ],
    },
    "vermin_nemesis": {
        "name": "Vermin Nemesis",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 100 rats (sewer rats, barn rats, or any rat species).",
        "boon": "+5% damage against rats and vermin",
        "lines": [
            "One hundred rats laid flat across the flagstones.",
            "The watch captains of Valenholm stopped joking about your career choices, {name}.",
        ],
    },
    "plague_of_rats": {
        "name": "Plague of Rats",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Slay 250 rats across your career.",
        "boon": "+8% damage against rats and vermin (permanent)",
        "lines": [
            "Two hundred and fifty rats have learned your footsteps and failed to outrun them.",
            "High Sovereign Valen grants {name} permanent authority over every rodent in the realm.",
        ],
    },
    "slime_mop": {
        "name": "Slime Mop",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 50 slimes or oozes.",
        "boon": "+3% damage against slimes",
        "lines": [
            "Fifty slimes scraped off your boots and returned to puddle form.",
            "Your laundry bill is heroic, {name}, even if your opponents had no bones.",
        ],
    },
    "gelatin_bane": {
        "name": "Gelatin Bane",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 100 slimes or oozes.",
        "boon": "+5% damage against slimes",
        "lines": [
            "One hundred slimes reduced to lukewarm dampness.",
            "Valenholm's alchemists politely ask you to stop ruining their sample jars, {name}.",
        ],
    },
    "ooze_apocalypse": {
        "name": "Ooze Apocalypse",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Slay 250 slimes or oozes across your career.",
        "boon": "+8% damage against slimes (permanent)",
        "lines": [
            "Two hundred and fifty oozes mopped off the map.",
            "Even the dampest cellar in Valenholm dries out when {name} walks past.",
        ],
    },
    "goblin_nuisance": {
        "name": "Goblin Nuisance",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 50 goblins.",
        "boon": "+3% damage against goblins",
        "lines": [
            "Fifty goblins parted from their stolen tinware.",
            "Local goblin mothers now use {name} to threaten misbehaving runts.",
        ],
    },
    "goblin_bane": {
        "name": "Goblin Bane",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 100 goblins.",
        "boon": "+5% damage against goblins",
        "lines": [
            "One hundred goblins dropped where they stood.",
            "The road wardens of Valenholm appreciate the sudden drop in saucepan thefts, {name}.",
        ],
    },
    "goblin_extinction": {
        "name": "Goblin Extinction",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Slay 250 goblins across your career.",
        "boon": "+8% damage against goblins (permanent)",
        "lines": [
            "Two hundred and fifty goblins removed from the local census.",
            "High Sovereign Valen seals your name as a permanent hazard to goblin kind, {name}.",
        ],
    },
    "web_sweeper": {
        "name": "Web Sweeper",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 50 spiders.",
        "boon": "+3% damage against spiders",
        "lines": [
            "Fifty spiders flattened with grim efficiency.",
            "Every cellar keeper in Valenholm owes {name} a drink and a fresh broom.",
        ],
    },
    "arachnid_dread": {
        "name": "Arachnid Dread",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 100 spiders.",
        "boon": "+5% damage against spiders",
        "lines": [
            "One hundred spiders sent curling into the dust.",
            "Nothing with eight legs sleeps soundly while {name} is still lacing boots.",
        ],
    },
    "eight_legged_ruin": {
        "name": "Eight-Legged Ruin",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Slay 250 spiders across your career.",
        "boon": "+8% damage against spiders (permanent)",
        "lines": [
            "Two hundred and fifty spiders cleared from tunnel and grove alike.",
            "The Crown grants {name} permanent mastery over every web-spinner in the realm.",
        ],
    },
    "species_hunter_50": {
        "name": "Species Specialist",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 50 monsters of any single species.",
        "boon": "+3% damage against mastered species",
        "lines": [
            "Fifty kills of {foe} without losing focus.",
            "That is no longer hunting, {name}. That is a personal grudge with paperwork.",
        ],
    },
    "species_hunter_100": {
        "name": "Species Nemesis",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 100 monsters of any single species.",
        "boon": "+5% damage against mastered species",
        "lines": [
            "One hundred kills of {foe} recorded in the garrison ledger.",
            "Valenholm's clerks are running out of tally ink on your behalf, {name}.",
        ],
    },
    "species_hunter_250": {
        "name": "Species Extinctionist",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Slay 250 monsters of any single species across your career.",
        "boon": "+8% damage against mastered species (permanent)",
        "lines": [
            "Two hundred and fifty kills of {foe}.",
            "High Sovereign Valen notes that {name} has turned one species into a cautionary tale.",
        ],
    },
    # ---------------------------------------------------------- distinct-species explorer milestones (25 / 50 / 100)
    "field_naturalist": {
        "name": "Field Naturalist",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Crown of Valenholm",
        "how": "Slay 25 different monster species across your career.",
        "boon": "+2% experience from kills",
        "lines": [
            "Twenty-five distinct species logged the hard way.",
            "Most scholars study wildlife with a sketchbook, {name}. You used steel.",
        ],
    },
    "bestiary_hunter": {
        "name": "Bestiary Hunter",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Crown of Valenholm",
        "how": "Slay 50 different monster species across your career.",
        "boon": "+4% experience from kills",
        "lines": [
            "Fifty different species crossed off the realm's bestiary.",
            "At this point, {name}, wildlife is studying you right back.",
        ],
    },
    "apex_cataloguer": {
        "name": "Apex Cataloguer",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Slay 100 different monster species across your career.",
        "boon": "+6% experience from kills (permanent)",
        "lines": [
            "One hundred distinct species faced and bested across Valenholm and beyond.",
            "High Sovereign Valen seals your name atop the Royal Bestiary forever, {name}.",
        ],
    },
    # ---------------------------------------------------------- legendary: Server-First feats (permanent)
    "first_paladin": {
        "name": "First Oath of the Silver Dawn",
        "lifespan": "legendary",
        "tier": "Server-First Legendary",
        "rarity": "legendary",
        "server_first": True,
        "issuer": "High Sovereign Valen",
        "how": "Be the first adventurer in Valenholm's history to swear the Paladin oath.",
        "boon": "+5% melee and holy damage, enhanced corpse purification fervor (permanent)",
        "lines": [
            "Hear this decree from the High Throne of Valenholm.",
            "{name} stood first before the altar and took the sacred oath of the Paladin.",
            "When shadow gathers at the gates, let history remember who raised the silver shield first.",
            "This boon is sealed in perpetuity and endures across every age and rebirth.",
        ],
    },
    "first_mage": {
        "name": "First Flame of the Arcane Spire",
        "lifespan": "legendary",
        "tier": "Server-First Legendary",
        "rarity": "legendary",
        "server_first": True,
        "issuer": "High Sovereign Valen",
        "how": "Be the first adventurer in Valenholm's history to join a Mage or Arcane guild.",
        "boon": "+5% spell power (permanent)",
        "lines": [
            "By royal seal of High Sovereign Valen, {name} is named the First Flame.",
            "You were the first mortal of this realm to bind your name to the Arcane arts.",
            "May the ley-lines of Valenholm answer your call across every incarnation.",
        ],
    },
    "first_barbarian": {
        "name": "First Blood of the Iron Wilds",
        "lifespan": "legendary",
        "tier": "Server-First Legendary",
        "rarity": "legendary",
        "server_first": True,
        "issuer": "High Sovereign Valen",
        "how": "Be the first adventurer in Valenholm's history to join a Barbarian or Ironbound order.",
        "boon": "+5% melee damage (permanent)",
        "lines": [
            "Let the war-horns sound from the battlements of Valenholm.",
            "{name} was the first to claim the untamed fury of the Iron Wilds.",
            "The Crown sets your name in bronze upon the Hall of Firsts forever.",
        ],
    },
    "first_level_50": {
        "name": "First Sovereign Champion",
        "lifespan": "legendary",
        "tier": "Server-First Legendary",
        "rarity": "legendary",
        "server_first": True,
        "issuer": "High Sovereign Valen",
        "how": "Be the first adventurer in Valenholm's history to reach Level 50.",
        "boon": "+5% experience from kills (permanent)",
        "lines": [
            "No living soul before {name} had climbed to the fiftieth rung of mastery.",
            "High Sovereign Valen names you First Champion of Valenholm, your banner",
            "hung beside the Crown's own for as long as the city endures.",
        ],
    },
    "first_world_boss": {
        "name": "First Breaker of Calamity",
        "lifespan": "legendary",
        "tier": "Server-First Legendary",
        "rarity": "legendary",
        "server_first": True,
        "issuer": "High Sovereign Valen",
        "how": "Be the first adventurer in Valenholm's history to slay a World Boss.",
        "boon": "+8% damage against bosses (permanent)",
        "lines": [
            "When {foe} threatened to shatter the borders of Valenholm, {name} struck the killing blow.",
            "You are the first of this age to topple a World Boss. Your name is carved into the Sovereign Stone.",
        ],
    },
    # ---------------------------------------------------------- legendary: Late-Game feats (permanent)
    "eclipse_walker": {
        "name": "Eclipse Walker",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "The Sovereign's Chancery of Valenholm",
        "how": "Cast a spell or win a fight during a solar or lunar eclipse.",
        "boon": "+5% spell power (permanent)",
        "lines": [
            "While the heavens darkened over Valenholm and lesser folk barred their doors,",
            "{name} stood beneath the black sun and prevailed.",
            "The Crown honours your steady hand with an enduring arcane blessing.",
        ],
    },
    "master_pied_piper": {
        "name": "Master Pied Piper",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "The Crown of Valenholm",
        "how": "Complete the Valenholm rat wipeout across 3 separate reboots.",
        "boon": "+8% damage against beasts and vermin (permanent)",
        "lines": [
            "Three cycles, three complete clearings of the undercity.",
            "The Crown of Valenholm grants you permanent mastery over every creeping pest in the realm.",
        ],
    },
    "regicide": {
        "name": "Regicide",
        "lifespan": "legendary",
        "tier": "Legendary",
        "rarity": "legendary",
        "late_game": True,
        "issuer": "The Crown of Valenholm",
        "how": "Slay the sitting Sovereign Monarch in the Sovereign Throne Room.",
        "boon": "+10% damage against all foes (permanent)",
        "lines": [
            "You ascended the Citadel stairs and struck down {foe} upon the Sovereign Throne.",
            "The bells of Valenholm toll in stunned silence, {name}.",
            "History bends around the hand that topples a crown.",
        ],
    },
    "godslayer": {
        "name": "Godslayer",
        "lifespan": "legendary",
        "tier": "Legendary",
        "rarity": "legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Strip a manifesting God Avatar's immortality with God-Bane and slay it.",
        "boon": "+8% critical hit chance against bosses and immortals (permanent)",
        "lines": [
            "You shattered the immortality of {foe} and left a deity bleeding upon the flagstones of Valenholm.",
            "High Sovereign Valen seals this decree in gold: no mortal blade has ever struck higher.",
        ],
    },
    "true_ascendant": {
        "name": "True Ascendant",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "issuer": "High Sovereign Valen",
        "how": "Complete a True Prestige.",
        "boon": "+3% experience from kills (permanent)",
        "lines": [
            "You surrendered all you had built and stepped into rebirth carrying only wisdom.",
            "The High Throne of Valenholm salutes an Ascendant who walks the long road.",
        ],
    },
    # ---------------------------------------------------------- Gossamer Fen (far southeast party swamp)
    "fen_wayfarer": {
        "name": "Fen Wayfarer",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Cartographers of Valenholm",
        "how": "Explore all eight regions of The Gossamer Fen.",
        "boon": "+2% experience from kills",
        "lines": [
            "You walked every drowned lane, poison hummock and root-catacomb of The Gossamer Fen.",
            "Cartographer Brann says your boots deserve their own pension, {name}.",
        ],
    },
    "wisp_proof": {
        "name": "Not Fooled by Swamp Gas",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 10 Will-o'-Wisps in The Gossamer Fen.",
        "boon": "+2% dodge chance",
        "lines": [
            "Ten marsh-lights snuffed without stepping into a single bottomless sinkhole.",
            "The Lantern Fen will have to try harder to misplace {name}.",
        ],
    },
    "classic_trio_slayer": {
        "name": "Shadows of Gossamer",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay the Old Druid of the Nature, the Mistweaver, and the Huge Spidranox.",
        "boon": "+3% damage against monsters",
        "lines": [
            "The Old Druid, the Mistweaver, and the Huge Spidranox all fell before your party.",
            "The oldest legends of Gossamer Swamp just became history, {name}.",
        ],
    },
    "bog_breaker": {
        "name": "Bog Breaker",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Survive being dragged under by a Mire Lurker and slay it.",
        "boon": "+3% damage against monsters",
        "lines": [
            "A Mire Lurker dragged you into the black silt and lived to regret the invitation.",
            "Valenholm salutes {name} for refusing to drown on schedule.",
        ],
    },
    "drowned_sovereign_bane": {
        "name": "Bane of the Drowned Sovereign",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "High Sovereign Valen",
        "how": "Slay Vaelgrath, the Drowned Sovereign beneath the Drowned Shrine.",
        "boon": "+4% experience from kills",
        "lines": [
            "Vaelgrath sat upon the Silt Throne for thirty drowned years until {name} arrived.",
            "The southeast coast breathes easier tonight.",
        ],
    },
    "first_drowned_sovereign": {
        "name": "First to Drain the Silt Throne",
        "lifespan": "legendary",
        "tier": "Legendary",
        "late_game": True,
        "server_first": True,
        "issuer": "High Sovereign Valen",
        "how": "Be the first adventurer in the realm to slay Vaelgrath, the Drowned Sovereign.",
        "boon": "+5% experience from kills (permanent)",
        "lines": [
            "History records that {name} was the very first to topple Vaelgrath from the Silt Throne.",
            "High Sovereign Valen seals this decree permanently in bronze.",
        ],
    },
    "farm_poultry_menace": {
        "name": "Scourge of the Coop",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Yeomanry of the Long Fields",
        "how": "Slay 25 chickens, roosters, or geese in the Long Fields Farmland.",
        "boon": "+3% gold from beasts",
        "lines": [
            "Not a single rooster in the eastern coops dares crow while {name} walks the lane.",
            "Farmer Bramwell enters your tally into the barn ledger with grim approval.",
        ],
    },
    "farm_chicken_centurion": {
        "name": "Featherweight Champion",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Yeomanry of the Long Fields",
        "how": "Slay 100 chickens, roosters, or geese in the Long Fields Farmland.",
        "boon": "+5% damage against farm beasts",
        "lines": [
            "One hundred poultry bested across the coops, silos, and reed banks.",
            "The farmyard pillows will stay stuffed until next century thanks to {name}.",
        ],
    },
    "farm_horse_breaker": {
        "name": "Pasture Breaker",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Old Stablehand Joric",
        "how": "Slay 25 pasture horses in the Great Horse Pastures.",
        "boon": "+2% experience in the farmland",
        "lines": [
            "Twenty-five oat-fed pasture horses taught to respect a drawn blade.",
            "Old Joric chalks {name}'s mark onto the Great Horse Barn gatepost.",
        ],
    },
    "farm_horse_centurion": {
        "name": "Scourge of the Saddle",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Old Stablehand Joric",
        "how": "Slay 100 pasture horses in the Great Horse Pastures.",
        "boon": "+5% damage against horses",
        "lines": [
            "One hundred mares, geldings, and stallions felled across the forty paddocks.",
            "Even the iron-shod stallions step back from the feed trough when {name} arrives.",
        ],
    },
    "farm_goblin_exterminator": {
        "name": "Warren Sweeper",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 25 raiding goblins in the Long Fields or Sunken Warren.",
        "boon": "+5% damage against goblins",
        "lines": [
            "Twenty-five raiding goblins driven back into the clay beneath the Great Hay Barn.",
            "Valenholm notes that {name} keeps the southeast road clear of kettle-armored vermin.",
        ],
    },
    "farm_warboss_slayer": {
        "name": "Grubsnout's Undoing",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Farmer Bramwell of the Long Fields",
        "how": "Defeat Warboss Grubsnout in Grubsnout's Snatch-Hall.",
        "boon": "+1 AC in outdoor areas",
        "lines": [
            "Warboss Grubsnout's weathercock crown lies dented in the mud of his own hall.",
            "The Long Fields owe {name} a quiet season and a full smokehouse.",
        ],
    },
    "farm_reaper_banisher": {
        "name": "Keeper of the Boundary Stone",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Hilda Bramwell of the Long Fields",
        "how": "Defeat The Hollow Reaper at the Toppled Boundary Stone.",
        "boon": "+5% critical chance against undead",
        "lines": [
            "The frost broke across the west acre the moment {name} cut down The Hollow Reaper.",
            "Hilda Bramwell hangs a ward-ribbon on the kitchen lintel in your honor.",
        ],
    },
    "celestial_boon_1": {
        "name": "Celestial Boon 1",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "The god you serve",
        "how": "Bring 5 proven converts to your god through preaching.",
        "boon": "A permanent Celestial Boon while you stay faithful",
        "lines": [
            "Your god counted your flock and found it real.",
            "A Celestial Boon settles on you, and stays while your faith does.",
        ],
    },
    "celestial_boon_2": {
        "name": "Celestial Boon 2",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "The god you serve",
        "how": "Bring 15 proven converts to your god through preaching.",
        "boon": "A permanent Celestial Boon while you stay faithful",
        "lines": [
            "Your god counted your flock and found it real.",
            "A Celestial Boon settles on you, and stays while your faith does.",
        ],
    },
    "celestial_boon_3": {
        "name": "Celestial Boon 3",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "The god you serve",
        "how": "Bring 50 proven converts to your god through preaching.",
        "boon": "A permanent Celestial Boon while you stay faithful",
        "lines": [
            "Your god counted your flock and found it real.",
            "A Celestial Boon settles on you, and stays while your faith does.",
        ],
    },
}

LIFESPAN_LABEL = {
    "reboot": "Reboot",
    "incarnation": "Incarnation",
    "legendary": "Legendary",
}

MAGE_GUILDS = {"mage", "arcane evoker", "stormbinder", "elemental", "cosmologist", "necromancer", "coven of mind", "aegisweaver"}
BARBARIAN_GUILDS = {"barbarian", "ironbound", "berserker", "warrior", "ashen fist"}


# ------------------------------------------------------------ helpers
def _log_error():
    try:
        from evennia.utils import logger
        logger.log_trace()
    except Exception:
        pass


def slugify(text):
    return "_".join((text or "").strip().lower().replace("-", " ").split())


def find_achievement(text):
    want = slugify(text)
    if not want:
        return None
    if want in ACHIEVEMENTS:
        return want
    for slug, spec in ACHIEVEMENTS.items():
        if slugify(spec["name"]) == want:
            return slug
    matches = [s for s, spec in ACHIEVEMENTS.items()
               if slugify(spec["name"]).startswith(want) or s.startswith(want)]
    return matches[0] if len(matches) == 1 else None


def current_reboot_id():
    try:
        from world import reboot_meta
        return reboot_meta.reboot_id()
    except Exception:
        return "reboot-0"


def _race(char):
    try:
        return char.db.race or "Unchosen"
    except Exception:
        return "Unchosen"


def _guild(char):
    try:
        return char.db.char_class or "Adventurer"
    except Exception:
        return "Adventurer"


def _store(char, attr):
    val = getattr(char.db, attr, None)
    if not hasattr(val, "keys"):
        val = {}
        setattr(char.db, attr, val)
    return dict(val)


def quiet(char):
    return bool(getattr(char.db, "snark_quiet", False))


def is_beast(monster):
    text = " ".join(str(x or "") for x in (
        getattr(monster.db, "monster_id", ""), getattr(monster.db, "short_name", ""), monster.key)).lower()
    text = text.replace("_", " ")
    return any(w in text.split() or w in text for w in BEAST_WORDS)


_RANK_PREFIX_RE = re.compile(
    r"^(?:seasoned|veteran|relentless|young|ancient|feral|elder|runt|giant)\s+",
    re.IGNORECASE,
)

SPECIES_FAMILIES = {
    "rat": {
        "pattern": re.compile(r"\brat(?:s)?\b", re.IGNORECASE),
        "tiers": ((50, "rat_catcher"), (100, "vermin_nemesis"), (250, "plague_of_rats")),
    },
    "slime": {
        "pattern": re.compile(r"\b(?:slime|slimes|ooze|oozes|gelatin|jelly)\b", re.IGNORECASE),
        "tiers": ((50, "slime_mop"), (100, "gelatin_bane"), (250, "ooze_apocalypse")),
    },
    "goblin": {
        "pattern": re.compile(r"\bgoblin(?:s)?\b", re.IGNORECASE),
        "tiers": ((50, "goblin_nuisance"), (100, "goblin_bane"), (250, "goblin_extinction")),
    },
    "spider": {
        "pattern": re.compile(r"\b(?:spider|spiders|spinner|arachnid|tarantula)\b", re.IGNORECASE),
        "tiers": ((50, "web_sweeper"), (100, "arachnid_dread"), (250, "eight_legged_ruin")),
    },
}

GENERIC_SPECIES_TIERS = (
    (50, "species_hunter_50"),
    (100, "species_hunter_100"),
    (250, "species_hunter_250"),
)

EXPLORER_SPECIES_TIERS = (
    (25, "field_naturalist"),
    (50, "bestiary_hunter"),
    (100, "apex_cataloguer"),
)


_SPECIES_PREFIX_RE = re.compile(
    r"^(?:a|an|the|risen|zombie|ghoul|ghostly|skeletal|undead|shambling|restless)\s+",
    re.IGNORECASE,
)


def species_of(monster):
    db = getattr(monster, "db", None)
    if db is not None:
        val = (
            getattr(db, "species", None)
            or getattr(db, "monster_id", None)
            or getattr(db, "short_name", None)
        )
        if val:
            return str(val)
    return str(getattr(monster, "key", "creature"))


def normalized_species(monster):
    """Return a canonical lowercase species key stripped of articles, ranks, and undead prefixes."""
    raw = species_of(monster).replace("_", " ").replace("-", " ").strip().lower()
    raw = re.sub(r"\s+", " ", raw)
    while True:
        cleaned = _RANK_PREFIX_RE.sub("", raw).strip()
        cleaned = _SPECIES_PREFIX_RE.sub("", cleaned).strip()
        if cleaned == raw:
            break
        raw = cleaned
    return raw or "creature"


_UNDEAD_SPECIES = {
    "zombie": "zombie", "zombies": "zombie", "zombified": "zombie",
    "ghoul": "ghoul", "ghouls": "ghoul", "ghast": "ghast", "ghasts": "ghast",
    "skeleton": "skeleton", "skeletons": "skeleton", "skeletal": "skeleton",
    "wraith": "wraith", "wraiths": "wraith", "wraithlike": "wraith",
    "ghost": "ghost", "ghosts": "ghost", "ghostly": "ghost",
    "specter": "specter", "specters": "specter", "spectre": "specter", "spectres": "specter",
    "spectral": "specter",
    "revenant": "revenant", "revenants": "revenant",
    "wight": "wight", "wights": "wight",
    "mummy": "mummy", "mummies": "mummy", "mummified": "mummy",
    "lich": "lich", "liches": "lich",
    "vampire": "vampire", "vampires": "vampire", "vampiric": "vampire",
    "banshee": "banshee", "banshees": "banshee",
    "draugr": "draugr", "draugar": "draugr",
}


def undead_species_from_name(name):
    """Return the canonical undead type named by a monster, if any."""
    text=str(name or "").lower()
    words=re.findall(r"[a-z]+", text)
    # Ghost shrimp and ghost crabs are named after their pale appearance.
    if "ghost shrimp" in " ".join(words) or "ghost crab" in " ".join(words):
        return None
    for word in words:
        if word in _UNDEAD_SPECIES:
            return _UNDEAD_SPECIES[word]
    # Living animals such as bone beetles and bone pickers are not skeletons.
    if len(words) >= 2 and words[0] == "bone" and words[1] in ("rat", "hound", "wolf", "dog"):
        return "skeleton"
    if "bone" in words and "guard" in words:
        return "skeleton"
    if "undead" in words:
        return "undead"
    return None


def undead_species(monster):
    db=getattr(monster,"db",None)
    names=[]
    if db is not None:
        for attr in ("species","short_name"):
            value=getattr(db,attr,None)
            if value:
                names.append(value)
    names.append(getattr(monster,"key",""))
    if db is not None:
        value=getattr(db,"monster_id",None)
        if value:
            names.append(value)
    for name in names:
        kind=undead_species_from_name(name)
        if kind:
            # Prefer a specific type found later over a generic "undead".
            if kind != "undead":
                return kind
    for name in names:
        if undead_species_from_name(name)=="undead":
            return "undead"
    if db is not None and getattr(db,"is_undead",False):
        for name in names:
            words=re.findall(r"[a-z]+",str(name or "").lower())
            if "shade" in words:
                return "shade"
            if "phantom" in words:
                return "phantom"
        return "undead"
    return None


def species_head_noun(name):
    """The creature type in a monster name (Sebastian 29 Dec 20:30).

    'sneaky cobble goblin' and 'goblin runt' are both goblins; adjectives,
    places and ranks never make a new species. 'Watchman of Valenholm' is a watchman.
    """
    text = str(name or "").replace("_", " ").lower()
    text = re.split(r"\s+(?:of|from|in|with)\s+", text)[0]
    words = re.findall(r"[a-z]+", text)
    if not words:
        return "creature"
    for fam, spec in SPECIES_FAMILIES.items():
        if spec["pattern"].search(" ".join(words)):
            return fam
    head = words[-1]
    if head in ("runt", "whelp", "pup", "cub", "kit", "chief", "king", "queen", "elder", "scout", "brute") and len(words) > 1:
        head = words[-2]
    return head


def first_kill_species(monster):
    return undead_species(monster) or species_head_noun(species_of(monster))


def first_kill_seen(species, seen):
    for old in seen:
        if old == species or species_head_noun(old) == species:
            return True
        # Compare old entries from before undead variants shared one species.
        if species in set(_UNDEAD_SPECIES.values()) | {"undead"}:
            if undead_species_from_name(old)==species:
                return True
    return False


def _monster_identity_text(monster):
    parts = [
        getattr(monster.db, "monster_id", "") if getattr(monster, "db", None) else "",
        getattr(monster.db, "short_name", "") if getattr(monster, "db", None) else "",
        getattr(monster, "key", ""),
    ]
    return " ".join(str(p or "").replace("_", " ") for p in parts).lower()


def species_family(monster):
    """Return canonical species family ('rat', 'slime', 'goblin', 'spider') or None."""
    if monster is None:
        return None
    blob = _monster_identity_text(monster)
    for fam, spec in SPECIES_FAMILIES.items():
        if spec["pattern"].search(blob):
            return fam
    return None


def is_rat_species(monster):
    return species_family(monster) == "rat"


def is_slime_species(monster):
    return species_family(monster) == "slime"


def is_goblin_species(monster):
    return species_family(monster) == "goblin"


def is_spider_species(monster):
    return species_family(monster) == "spider"


def species_kill_counts(char):
    """Return career dict of {normalized_species: kill_count}."""
    raw = getattr(char.db, "ach_species_kills", None)
    if not hasattr(raw, "items"):
        return {}
    return {str(k): int(v or 0) for k, v in raw.items()}


def distinct_species_count(char):
    """Return total unique monster species slain across this character's career."""
    return len(species_kill_counts(char))


def wields_weapon(char):
    return any(getattr(obj.db, "wielded", False) for obj in char.contents)


# ------------------------------------------------------------ global Server-First registry
def _get_server_firsts():
    try:
        from evennia.server.models import ServerConfig
        val = ServerConfig.objects.conf(SERVER_FIRSTS_CONF_KEY, default="{}")
        if isinstance(val, str):
            parsed = json.loads(val) if val.strip() else {}
            if isinstance(parsed, dict):
                return parsed
        elif isinstance(val, dict):
            return dict(val)
    except Exception:
        _log_error()
    return {}


def _save_server_firsts(data):
    try:
        from evennia.server.models import ServerConfig
        ServerConfig.objects.conf(SERVER_FIRSTS_CONF_KEY, value=json.dumps(dict(data)))
    except Exception:
        _log_error()


def server_first_holder(slug):
    """Return the record dict for who claimed a Server-First slug, or None."""
    return _get_server_firsts().get(slug)


def all_server_firsts():
    """Return a copy of all claimed Server-First records."""
    return _get_server_firsts()


def claim_server_first(slug, char):
    """Atomically claim a global Server-First feat if unclaimed. Returns True if char won it."""
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return False
    if char is None or slug not in ACHIEVEMENTS:
        return False
    firsts = _get_server_firsts()
    if slug in firsts:
        return False
    firsts[slug] = {
        "char_key": str(char.key),
        "char_id": getattr(char, "id", None),
        "at": time.time(),
    }
    _save_server_firsts(firsts)
    return True


def reset_server_first(slug=None):
    """Reset one Server-First claim (or all if slug is None). Used by tests and admin cleanup."""
    if slug is None:
        _save_server_firsts({})
        return
    firsts = _get_server_firsts()
    if slug in firsts:
        del firsts[slug]
        _save_server_firsts(firsts)


# ------------------------------------------------------------ earned sets
def reboot_earned(char):
    rid = current_reboot_id()
    return {k: v for k, v in _store(char, "ach_reboot").items()
            if k in ACHIEVEMENTS and hasattr(v, "get") and v.get("reboot_id") == rid}


def incarnation_earned(char):
    race, guild = _race(char), _guild(char)
    out = {}
    for k, v in _store(char, "ach_incarnation").items():
        if k not in ACHIEVEMENTS or not hasattr(v, "get"):
            continue
        if v.get("race") == race and v.get("guild") == guild:
            out[k] = v
    return out


def legendary_earned(char):
    return {k: v for k, v in _store(char, "ach_legendary").items() if k in ACHIEVEMENTS}


def all_earned_ordered(char):
    """Return a deterministic list of (index, slug, record) for all achievements char holds."""
    merged = []
    for bucket in (legendary_earned(char), incarnation_earned(char), reboot_earned(char)):
        for slug, rec in bucket.items():
            merged.append((slug, rec))
    merged.sort(key=lambda item: float(item[1].get("at", 0) or 0))
    return [(i + 1, slug, rec) for i, (slug, rec) in enumerate(merged)]


def equipped_legendaries(char):
    eq = list(getattr(char.db, "ach_legendary_equipped", None) or [])
    owned = legendary_earned(char)
    return [s for s in eq if s in owned][:LEGENDARY_SLOTS]


# ------------------------------------------------------------ Legendary Boon swap lock
BOON_SHRINE_ROOMS = {
    "adv_guild_entrance": "Adventurer Guild Entrance",
    "landmark_ff": "The Drowned Dragon",
    "landmark_ca": "Cathedral of Valenholm",
    "landmark_pv": "Ninefold Hearth",
}


def _room_ids(room):
    ids = set()
    if room is None:
        return ids
    for cat in ("illium_id", "iom_id", "valenholm_id"):
        try:
            ids.update(room.tags.get(category=cat, return_list=True) or [])
        except Exception:
            pass
    return ids


def in_boon_shrine(char):
    """Return the shrine name if char stands in a safe town or shrine room, else ''."""
    room = getattr(char, "location", None)
    ids = _room_ids(room)
    for rid, name in BOON_SHRINE_ROOMS.items():
        if rid in ids:
            return name
    if room is not None and getattr(room.db, "boon_shrine", False):
        return room.key
    return ""


def boon_swap_check(char):
    """Return (allowed, reason). Legendary Boons swap only out of combat, at a shrine."""
    try:
        from world import combat
        if combat.in_combat(char):
            return False, (
                "You cannot swap Legendary Boons in the middle of a fight. "
                "Step back to a safe shrine in Valenholm first."
            )
    except Exception:
        pass
    if not in_boon_shrine(char):
        return False, (
            "Legendary Boons can only be swapped while resting in a safe town or shrine: "
            "the Adventurer Guild Entrance, The Drowned Dragon, the Cathedral of Valenholm, "
            "or the Ninefold Hearth."
        )
    return True, ""


def has(char, slug):
    spec = ACHIEVEMENTS.get(slug)
    if not spec:
        return False
    life = spec["lifespan"]
    if life == "reboot":
        return slug in reboot_earned(char)
    if life == "incarnation":
        return slug in incarnation_earned(char)
    return slug in legendary_earned(char)


# ------------------------------------------------------------ formatting & decrees
def _tier_label(spec):
    return spec.get("tier") or LIFESPAN_LABEL.get(spec["lifespan"], "Reboot")


def unread_slugs(char):
    """Return list of unread achievement slugs (oldest to newest)."""
    if char is None:
        return []
    raw = getattr(char.db, "ach_unread", None)
    if not raw:
        return []
    return [s for s in list(raw) if s in ACHIEVEMENTS and has(char, s)]


def mark_read(char, slug):
    """Mark an achievement decree as read."""
    if char is None or not slug:
        return
    cur = unread_slugs(char)
    if slug in cur:
        cur = [s for s in cur if s != slug]
        char.db.ach_unread = cur


def pop_unread_decree(char):
    """Pop the newest unread achievement, mark it read, and return its formatted decree (or None)."""
    cur = unread_slugs(char)
    if not cur:
        return None
    slug = cur[-1]
    mark_read(char, slug)
    rec = {}
    for _, s, r in all_earned_ordered(char):
        if s == slug:
            rec = r
            break
    return format_decree(char, slug, ctx=rec.get("ctx"))


def compact_notice(slug):
    """Single-line default notification shown on achievement unlock (no |Y so yellow stays aggro-only)."""
    spec = ACHIEVEMENTS[slug]
    return "|c[Achievement]|n %s. Type |wach|n to read." % spec["name"]


def _wrap_balanced(text, width=36):
    """Wrap text strictly within width and avoid stray single-word orphan last lines."""
    clean = " ".join(str(text or "").split())
    if not clean:
        return []
    w = max(24, min(36, int(width or 36)))
    wrapped = textwrap.wrap(
        clean,
        width=w,
        break_long_words=False,
        break_on_hyphens=False,
    )
    if len(wrapped) >= 2:
        last_words = wrapped[-1].split()
        prev_words = wrapped[-2].split()
        if len(last_words) == 1 and len(prev_words) >= 3:
            cand_last = prev_words[-1] + " " + wrapped[-1]
            cand_prev = " ".join(prev_words[:-1])
            if len(cand_last) <= w and len(cand_prev) >= 8:
                wrapped[-2] = cand_prev
                wrapped[-1] = cand_last
    return wrapped


def format_decree(char, slug, ctx=None):
    """Render the full bespoke Sovereign decree cleanly within 36 columns."""
    from world.formatting import divider, screen_width

    spec = ACHIEVEMENTS[slug]
    tier = _tier_label(spec)
    issuer = spec.get("issuer") or "High Sovereign Valen"
    full = {"name": char.key, "foe": "your foe", "guild": _guild(char), "stat": "remarkable"}
    if isinstance(ctx, dict):
        full.update({k: v for k, v in ctx.items() if v is not None})

    w = min(screen_width(char), 36)
    bar = "|c" + divider(char, ch="=", width=w) + "|n"
    lines = [
        bar,
        "|cROYAL DECREE OF VALENHOLM|n",
    ]
    title_plain = "%s (%s)" % (spec["name"], tier)
    if len(title_plain) <= w:
        lines.append("|W%s|n |w(%s)|n" % (spec["name"], tier))
    else:
        for wl in _wrap_balanced(spec["name"], width=w):
            lines.append("|W%s|n" % wl)
        lines.append("|w(%s)|n" % tier)
    for wl in _wrap_balanced("By: %s" % issuer, width=w):
        lines.append("|c%s|n" % wl)
    lines.append("")

    # Join spec lines into a single flowing paragraph before wrapping so pre-split
    # source lines never produce stray single-word wrapped lines.
    parts = []
    for line in spec["lines"]:
        try:
            parts.append(line.format(**full).strip())
        except Exception:
            parts.append(str(line).strip())
    paragraph = " ".join(p for p in parts if p)
    for wl in _wrap_balanced(paragraph, width=w - 1):
        lines.append(" " + wl)

    lines.append("")
    for wl in _wrap_balanced("Boon: %s" % spec["boon"], width=w):
        lines.append(wl)
    if spec["lifespan"] == "reboot":
        footer = "Lasts until next reboot."
    elif spec["lifespan"] == "incarnation":
        footer = "Lasts while %s / %s." % (_race(char), _guild(char))
    else:
        footer = "Permanent. ach equip %s" % spec["name"].lower()
    for wl in _wrap_balanced(footer, width=w):
        lines.append("|x%s|n" % wl)
    lines.append(bar)
    return "\n".join(lines)


def read_decree_text(char, query):
    """Resolve an achievement by number or title, mark it read, and return its Sovereign decree."""
    raw = (query or "").strip()
    if not raw:
        unread = pop_unread_decree(char)
        if unread:
            return unread
        return "Read which decree? Type |wach list|n, then |wach <#>|n."

    earned = all_earned_ordered(char)
    if raw.isdigit():
        idx = int(raw)
        for num, slug, rec in earned:
            if num == idx:
                mark_read(char, slug)
                return format_decree(char, slug, ctx=rec.get("ctx"))
        return "No unlocked achievement #%d. Type |wach list|n." % idx

    slug = find_achievement(raw)
    if not slug:
        return "No achievement matches '%s'. Type |wach list|n." % raw
    if not has(char, slug):
        spec = ACHIEVEMENTS[slug]
        return "You have not unlocked %s yet. How: %s" % (spec["name"], spec["how"])

    mark_read(char, slug)
    rec = {}
    for _, s, r in earned:
        if s == slug:
            rec = r
            break
    return format_decree(char, slug, ctx=rec.get("ctx"))


def award(char, slug, **ctx):
    """Grant an achievement if not already held for its lifespan. Returns True if new."""
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return False
    try:
        spec = ACHIEVEMENTS.get(slug)
        if not spec or char is None or has(char, slug):
            return False
        life = spec["lifespan"]
        now = time.time()
        full = {"name": char.key, "foe": "your foe", "guild": _guild(char), "stat": "remarkable"}
        full.update({k: v for k, v in ctx.items() if v is not None})

        if life == "reboot":
            data = _store(char, "ach_reboot")
            data = {k: v for k, v in data.items() if hasattr(v, "get") and v.get("reboot_id") == current_reboot_id()}
            data[slug] = {"reboot_id": current_reboot_id(), "at": now, "ctx": full}
            char.db.ach_reboot = data
        elif life == "incarnation":
            data = incarnation_earned(char)
            data[slug] = {"race": _race(char), "guild": _guild(char), "at": now, "ctx": full}
            char.db.ach_incarnation = data
        else:
            data = legendary_earned(char)
            data[slug] = {"at": now, "ctx": full}
            char.db.ach_legendary = data
            eq = equipped_legendaries(char)
            if len(eq) < LEGENDARY_SLOTS:
                eq.append(slug)
                char.db.ach_legendary_equipped = eq

        unread = unread_slugs(char)
        if slug not in unread:
            unread.append(slug)
            char.db.ach_unread = unread

        char.msg(compact_notice(slug))
        return True
    except Exception:
        _log_error()
        return False


def clear_incarnation(char):
    """Called on reincarnate: incarnation achievements and their binding vanish."""
    try:
        char.db.ach_incarnation = {}
        char.db.ach_life_kills = 0
    except Exception:
        _log_error()


def clear_all(char):
    for attr in ("ach_reboot", "ach_incarnation", "ach_legendary", "ach_legendary_equipped",
                 "ach_death_streak", "ach_life_kills", "ach_trail_species",
                 "ach_species_kills", "ach_species_milestones", "snark_quiet"):
        if char.attributes.has(attr):
            char.attributes.remove(attr)


# ------------------------------------------------------------ boons
def _active_boons(char):
    active = set(reboot_earned(char))
    active.update(incarnation_earned(char))
    active.update(equipped_legendaries(char))
    return active


def damage_mult(char, target=None, unarmed=None):
    """Multiplier for player melee damage from active achievement boons and mutators."""
    mult = 1.0
    try:
        boons = _active_boons(char)
        beast = target is not None and is_beast(target)
        is_boss = target is not None and bool(getattr(target.db, "is_world_boss", False) or getattr(target.db, "is_boss", False))
        if beast and "certified_rat_chow" in boons:
            mult *= 1.15
        fam = species_family(target) if target is not None else None
        if (beast or fam == "rat"):
            if "rat_catcher" in boons:
                mult *= 1.03
            if "vermin_nemesis" in boons:
                mult *= 1.05
            if "plague_of_rats" in boons:
                mult *= 1.08
        if fam == "slime":
            if "slime_mop" in boons:
                mult *= 1.03
            if "gelatin_bane" in boons:
                mult *= 1.05
            if "ooze_apocalypse" in boons:
                mult *= 1.08
        if fam == "goblin":
            if "goblin_nuisance" in boons:
                mult *= 1.03
            if "goblin_bane" in boons:
                mult *= 1.05
            if "goblin_extinction" in boons:
                mult *= 1.08
        if fam == "spider":
            if "web_sweeper" in boons:
                mult *= 1.03
            if "arachnid_dread" in boons:
                mult *= 1.05
            if "eight_legged_ruin" in boons:
                mult *= 1.08
        if target is not None:
            ms = getattr(char.db, "ach_species_milestones", None) or {}
            tiers = ms.get(normalized_species(target), []) if hasattr(ms, "get") else []
            if 250 in tiers and "species_hunter_250" in boons:
                mult *= 1.08
            elif 100 in tiers and "species_hunter_100" in boons:
                mult *= 1.05
            elif 50 in tiers and "species_hunter_50" in boons:
                mult *= 1.03
        if beast and "pied_piper" in boons:
            mult *= 1.10
        if beast and "master_pied_piper" in boons:
            mult *= 1.08
        if "twenty_fold_martyr" in boons:
            mult *= 1.15
        if "first_paladin" in boons:
            mult *= 1.05
        if "first_barbarian" in boons:
            mult *= 1.05
        if is_boss and "first_world_boss" in boons:
            mult *= 1.08
        if "regicide" in boons:
            mult *= 1.10
        if unarmed is None:
            unarmed = not wields_weapon(char)
        if unarmed and "fistfight_with_destiny" in boons:
            mult *= 1.10
        from world import reboot_meta
        mult *= reboot_meta.melee_mult(char)
    except Exception:
        _log_error()
    return mult


def crit_bonus(char):
    try:
        boons = _active_boons(char)
        bonus = 0.02 if "cursed_by_the_dice" in boons else 0.0
        if "moon_touched" in boons:
            bonus += 0.02
        if "godslayer" in boons:
            bonus += 0.08
        from world import reboot_meta
        return bonus + reboot_meta.crit_bonus()
    except Exception:
        return 0.0


def dodge_bonus(char):
    try:
        bonus = 0.05 if "tactical_cowardice" in reboot_earned(char) else 0.0
        if "hound_friend" in reboot_earned(char):
            bonus += 0.05
        if "one_percent_club" in reboot_earned(char):
            bonus += 0.12
        try:
            from world import dm_persona
            bonus += dm_persona.dodge_bonus()
        except Exception:
            pass
        return bonus
    except Exception:
        return 0.0


def spell_mult(char):
    try:
        eq = equipped_legendaries(char)
        mult = 1.0
        if "eclipse_walker" in eq:
            mult *= 1.05
        if "first_mage" in eq:
            mult *= 1.05
        return mult
    except Exception:
        return 1.0


def xp_mult(char):
    try:
        boons = _active_boons(char)
        mult = 1.0
        if "first_blood_of_the_reboot" in boons:
            mult *= 1.03
        if "rising_blade" in boons:
            mult *= 1.02
        if "freak_of_nature" in boons:
            mult *= 1.02
        if "true_ascendant" in boons:
            mult *= 1.03
        if "first_level_50" in boons:
            mult *= 1.05
        if "apex_cataloguer" in boons:
            mult *= 1.06
        elif "bestiary_hunter" in boons:
            mult *= 1.04
        elif "field_naturalist" in boons:
            mult *= 1.02
        return mult
    except Exception:
        return 1.0


# ------------------------------------------------------------ event hooks
def _monster_label(monster):
    try:
        return monster.tier_name()
    except Exception:
        return getattr(monster.db, "short_name", None) or monster.key


def _eclipse_now():
    try:
        from world import celestial
        return bool(celestial.sky_state().get("eclipses"))
    except Exception:
        return False


def _broadcast_server_first(char, slug):
    try:
        from evennia.server.sessionhandler import SESSIONS
        spec = ACHIEVEMENTS[slug]
        line = "|Y[Sovereign Herald]|n %s has claimed the Server-First Legendary feat: %s!" % (
            char.key, spec["name"]
        )
        for sess in SESSIONS.get_sessions():
            puppet = sess.get_puppet()
            if puppet is not None and puppet != char:
                puppet.msg(line)
    except Exception:
        pass


def on_kill(char, monster, unarmed=None):
    try:
        if unarmed is None:
            unarmed = not wields_weapon(char)
        char.db.ach_death_streak = {}
        from world import reboot_meta
        try:
            from world import chronicle
            chronicle.record_kill()
        except Exception:
            pass
        if reboot_meta.claim_first_blood(char):
            award(char, "first_blood_of_the_reboot")
            try:
                from world import chronicle
                chronicle.record_first_blood(char.key, _monster_label(monster))
            except Exception:
                pass
            try:
                from evennia.server.sessionhandler import SESSIONS
                for sess in SESSIONS.get_sessions():
                    puppet = sess.get_puppet()
                    if puppet is not None and puppet != char:
                        puppet.msg("|Y[Valenholm Herald]|n %s drew the first blood of this reboot." % char.key)
            except Exception:
                pass
        if unarmed:
            award(char, "fistfight_with_destiny", foe=_monster_label(monster))
        life = int(char.db.ach_life_kills or 0) + 1
        char.db.ach_life_kills = life

        # Career per-species kill tracking (accurate species triggers + 50/100/250 tiers)
        sp_key = normalized_species(monster)
        sp_counts = species_kill_counts(char)
        sp_counts[sp_key] = int(sp_counts.get(sp_key, 0)) + 1
        char.db.ach_species_kills = sp_counts

        # Named species family milestones (e.g. rats-only Vermin Nemesis at 100 rats)
        fam = species_family(monster)
        if fam and fam in SPECIES_FAMILIES:
            pat = SPECIES_FAMILIES[fam]["pattern"]
            fam_total = sum(cnt for k, cnt in sp_counts.items() if pat.search(k))
            for threshold, slug in SPECIES_FAMILIES[fam]["tiers"]:
                if fam_total >= threshold:
                    award(char, slug, foe=sp_key)

        # Generic per-species 50 / 100 / 250 milestones for ANY monster species
        sp_total = sp_counts[sp_key]
        raw_ms = getattr(char.db, "ach_species_milestones", None)
        sp_ms = dict(raw_ms) if hasattr(raw_ms, "items") else {}
        unlocked_for_sp = list(sp_ms.get(sp_key, []))
        ms_changed = False
        for threshold, slug in GENERIC_SPECIES_TIERS:
            if sp_total >= threshold:
                if threshold not in unlocked_for_sp:
                    unlocked_for_sp.append(threshold)
                    ms_changed = True
                award(char, slug, foe=sp_key)
        if ms_changed:
            sp_ms[sp_key] = unlocked_for_sp
            char.db.ach_species_milestones = sp_ms

        # Distinct-species explorer milestones (25 / 50 / 100 unique species)
        distinct_total = len(sp_counts)
        for threshold, slug in EXPLORER_SPECIES_TIERS:
            if distinct_total >= threshold:
                award(char, slug)
        if _eclipse_now():
            award(char, "eclipse_walker")
        if getattr(monster.db, "is_world_boss", False):
            if claim_server_first("first_world_boss", char):
                award(char, "first_world_boss", foe=_monster_label(monster))
                _broadcast_server_first(char, "first_world_boss")
    except Exception:
        _log_error()


def on_level_up(char, new_level):
    try:
        lvl = int(new_level or 1)
        if lvl >= 2:
            award(char, "rising_blade")
        if lvl >= 50:
            if claim_server_first("first_level_50", char):
                award(char, "first_level_50")
                _broadcast_server_first(char, "first_level_50")
    except Exception:
        _log_error()


def on_player_death(char, monster):
    try:
        char.db.ach_life_kills = 0
        if monster is None:
            char.db.ach_death_streak = {}
            return
        species = species_of(monster)
        streak = dict(char.db.ach_death_streak or {})
        count = int(streak.get("count", 0)) + 1 if streak.get("species") == species else 1
        char.db.ach_death_streak = {"species": species, "count": count}
        level = int(getattr(monster.db, "level", 1) or 1)
        try:
            from world import chronicle
            chronicle.record_notable_death(char.key, _monster_label(monster))
        except Exception:
            pass
        if count >= 2 and level <= 3:
            award(char, "certified_rat_chow", foe=_monster_label(monster))
        rid = current_reboot_id()
        drec = char.db.ach_reboot_deaths
        if not hasattr(drec, "get") or drec.get("reboot_id") != rid:
            drec = {"reboot_id": rid, "count": 0}
        dcount = int(drec.get("count", 0)) + 1
        char.db.ach_reboot_deaths = {"reboot_id": rid, "count": dcount}
        if dcount >= 20:
            award(char, "twenty_fold_martyr", foe=_monster_label(monster))
    except Exception:
        _log_error()


def on_flee(char, monster):
    try:
        if monster is None:
            return
        if int(getattr(monster.db, "level", 1) or 1) <= 1:
            award(char, "tactical_cowardice", foe=_monster_label(monster))
        hp = int(getattr(char.db, "hp", 1) or 1)
        mx = max(1, int(getattr(char.db, "max_hp", 1) or 1))
        if hp <= 1 or (hp / float(mx)) < 0.01:
            award(char, "one_percent_club", foe=_monster_label(monster))
    except Exception:
        _log_error()


def on_roll(char, rolled, pcts, race):
    try:
        vals = [int(pcts[s]) for s in pcts] if pcts else []
        if vals and sum(vals) / float(len(vals)) < -15.0:
            award(char, "cursed_by_the_dice")
    except Exception:
        _log_error()


def on_accept_race(char, rolled, pcts, race):
    try:
        best = None
        for s, p in dict(pcts or {}).items():
            if best is None or int(p) > best[1]:
                best = (s, int(p))
        if best and best[1] >= 35:
            award(char, "freak_of_nature", stat="%s %+d%%" % (best[0], best[1]))
    except Exception:
        _log_error()


def on_join_guild(char, guild):
    """Handle guild join achievements: Server-First Legendary for first ever, else Incarnation."""
    try:
        g = str(guild or "").strip().lower()
        if g == "paladin":
            if claim_server_first("first_paladin", char):
                award(char, "first_paladin", guild=guild)
                _broadcast_server_first(char, "first_paladin")
                return
        elif g in MAGE_GUILDS:
            if claim_server_first("first_mage", char):
                award(char, "first_mage", guild=guild)
                _broadcast_server_first(char, "first_mage")
                return
        elif g in BARBARIAN_GUILDS:
            if claim_server_first("first_barbarian", char):
                award(char, "first_barbarian", guild=guild)
                _broadcast_server_first(char, "first_barbarian")
                return
        award(char, "oathbound", guild=guild)
    except Exception:
        _log_error()


def on_cast(char, key, celestial_bonus):
    try:
        if celestial_bonus and celestial_bonus > 0:
            award(char, "moon_touched")
        if _eclipse_now():
            award(char, "eclipse_walker")
    except Exception:
        _log_error()


def on_true_prestige(char):
    award(char, "true_ascendant")


# ------------------------------------------------------------ display
def compact_achievements_list(char):
    """Crisp 38-column numbered list of unlocked decrees for 'ach' and 'ach list'."""
    from world.formatting import divider

    bar = divider(char, ch="-")
    earned = all_earned_ordered(char)
    unread = set(unread_slugs(char))
    lines = ["|cAchievements|n", bar]
    if not earned:
        lines.append("No decrees unlocked yet.")
        lines.append("Explore, fight, or roll stats.")
    else:
        for num, slug, _ in earned:
            spec = ACHIEVEMENTS[slug]
            tag = " |w[new]|n" if slug in unread else ""
            lines.append("%2d. %s%s" % (num, spec["name"], tag))
    lines.append(bar)
    lines.append("Read: |wach <#>|n  All: |wach full|n")
    return "\n".join(lines)


def achievements_text(char):
    """Full 38-column achievements overview (never uses |Y so yellow stays aggro-only)."""
    from world.formatting import divider

    bar = divider(char, ch="=")
    lines = [bar, "|cACHIEVEMENTS|n (%s)" % char.key, bar]

    earned = all_earned_ordered(char)
    unread = set(unread_slugs(char))
    if earned:
        lines.append("|cUnlocked Decrees|n (|wach <#>|n)")
        for num, slug, _ in earned:
            spec = ACHIEVEMENTS[slug]
            tag = " [new]" if slug in unread else ""
            lines.append(" %2d. %s%s" % (num, spec["name"], tag))
        lines.append("")

    rid = current_reboot_id()
    rb = reboot_earned(char)
    lines.append("|cReboot|n (%s)" % rid)
    for slug, spec in ACHIEVEMENTS.items():
        if spec["lifespan"] != "reboot":
            continue
        mark = "|g[x]|n" if slug in rb else "[ ]"
        lines.append(" %s %s" % (mark, spec["name"]))

    inc = incarnation_earned(char)
    lines.append("")
    lines.append("|cIncarnation|n (%s/%s)" % (_race(char), _guild(char)))
    for slug, spec in ACHIEVEMENTS.items():
        if spec["lifespan"] != "incarnation":
            continue
        mark = "|g[x]|n" if slug in inc else "[ ]"
        lines.append(" %s %s" % (mark, spec["name"]))

    leg = legendary_earned(char)
    eq = equipped_legendaries(char)
    lines.append("")
    lines.append("|cLegendary|n (%d/%d eq)" % (len(eq), LEGENDARY_SLOTS))
    for slug, spec in ACHIEVEMENTS.items():
        if spec["lifespan"] != "legendary":
            continue
        if slug in eq:
            mark = "|c[*]|n"
        elif slug in leg:
            mark = "|g[x]|n"
        else:
            mark = "[ ]"
        lines.append(" %s %s" % (mark, spec["name"]))

    try:
        from world import god_worship as _GW

        faith = _GW.achievements_lines(char)
        if faith:
            lines.append(faith)
    except Exception:
        pass
    lines.append(bar)
    lines.append("Read: |wach <#>|n | Equip: |wach equip <name>|n")
    return "\n".join(lines)


def max_hp_bonus(char):
    """Flat Max HP bonus from active achievement boons."""
    try:
        boons = _active_boons(char)
        return 5 if "rising_blade" in boons else 0
    except Exception:
        return 0


def gold_mult(char):
    """Gold multiplier from active achievement boons."""
    try:
        boons = _active_boons(char)
        return 1.03 if "oathbound" in boons else 1.0
    except Exception:
        return 1.0
