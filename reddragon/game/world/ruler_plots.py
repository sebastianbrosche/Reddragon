"""Pre-made plots for the hourly Sovereign. The model only chooses from this menu."""

# lever values refer to existing deterministic game systems.
PLOTS = {
    "hunting_tax": {
        "description": "Market levy: all shops raise prices 12% for 30 min. Use when one area is heavily farmed.",
        "lever": "crisis", "arg": "curfew", "duration": 1800,
        "targets": "areas", "effect": "Shops: +12% prices for 30 min",
    },
    "species_bounty": {
        "description": "Royal bounty: online hunters of a heavily hunted species gain +5 King's Grace.",
        "lever": "species_favor", "targets": "species",
        "effect": "Hunters gain +5 royal favor",
    },
    "faction_feud": {
        "description": "The throne and its rival clash; market prices rise 25% for 15 min.",
        "lever": "crisis", "arg": "riot", "duration": 900,
        "targets": "factions", "effect": "Feud: +25% prices for 15 min",
    },
    "merchant_embargo": {
        "description": "Merchant embargo: shops close for 10 min.",
        "lever": "crisis", "arg": "shop_strike", "duration": 600,
        "targets": "towns", "effect": "Shops closed for 10 min",
    },
    "tidebell_festival": {
        "description": "Five minute peaceful brass parade in Tidebell Square; gathers online players there.",
        "lever": "interlude", "arg": "clockwork_brass_parade",
        "targets": "square", "effect": "Tidebell Square: 5 min peace",
    },
    "guild_muster": {
        "description": "The crown musters an online guild; its online members gain +5 town reputation.",
        "lever": "guild_reputation", "targets": "guilds",
        "effect": "Guild gains +5 town reputation",
    },
    "camped_spawn_curse": {
        "description": "Monsters adapt: an often camped species covers its weak spot against aimed attacks.",
        "lever": "weakspot", "targets": "weakspots",
        "effect": "Camped beasts cover weak spots",
    },
    "varied_play": {
        "description": "Reward online players who slew at least 3 different species this hour with +8 King's Grace.",
        "lever": "varied_favor", "targets": "varied",
        "effect": "Varied hunters: +8 royal favor",
    },
    "harbour_blockade": {
        "description": "Harbour blockade closes ferries for 10 min and raises shop prices.",
        "lever": "crisis", "arg": "blockade", "duration": 600,
        "targets": "towns", "effect": "Ferries closed for 10 min",
    },
    "royal_truce": {
        "description": "The crown and its rival make peace; shops are 15% cheaper for 30 min. Good after many deaths.",
        "lever": "crisis", "arg": "great_gathering_peace", "duration": 1800,
        "targets": "towns", "effect": "Shops: -15% prices for 30 min",
    },
    "royal_whim": {
        "description": "Change the Sovereign's current whim, rewarding a different unusual activity with favor.",
        "lever": "whim", "targets": "whims",
        "effect": "New royal whim; type whim",
    },
    "golden_jubilee": {
        "description": "Rain gold across the main city streets to celebrate adventurers leveling up.",
        "lever": "global", "arg": "golden_rain",
        "targets": "realm", "effect": "Gold rains on city streets",
    },
    "mastery_drill": {
        "description": "All players get 100% skill mastery for 3 min. Encourages trying unfamiliar skills.",
        "lever": "global", "arg": "skills_maxed",
        "targets": "realm", "effect": "Full skills for 3 minutes",
    },
    "snarky_proclamation": {
        "description": "One snarky proclamation only, with no mechanical effect.",
        "lever": "announce", "targets": "realm", "effect": "",
    },
}

_REACTIONS = {
    "achiever_bounty": {
        "description": "Place a temporary bounty on the achiever for 30 min.",
        "lever": "town_reputation.outlaw", "effect": "Bounty on achiever for 30 min",
    },
    "kin_revenge": {
        "description": "The slaughtered species seeks revenge: two angry kin appear near the achiever.",
        "lever": "ecosystem.spawn", "effect": "Angry kin seek revenge",
    },
    "honour_achiever": {
        "description": "Honour the achiever with royal favour and town reputation.",
        "lever": "kings_grace.set_favor", "effect": "Achiever gains royal honour",
    },
    "tax_achiever": {
        "description": "Tax the achiever 5 percent of their silver, up to 50 silver.",
        "lever": "evennia_systems.add_silver", "effect": "Achiever pays an achievement tax",
    },
    "rat_guild_complaint": {
        "description": "The rat guild files a complaint: the rat hunter loses 5 town reputation.",
        "lever": "town_reputation.adjust", "effect": "Rat guild cuts achiever reputation",
    },
    "dogs_shun": {
        "description": "Street dogs shun the dog killer for one hour and leave rooms they enter.",
        "lever": "ecosystem.dogs", "effect": "Street dogs shun achiever 1 hour",
    },
    "rival_hires_achiever": {
        "description": "The rival ruler hires the achiever for 10 silver.",
        "lever": "ruler_ascendancy.choose_side", "effect": "Rival ruler hires achiever",
    },
}
for _id, _plot in _REACTIONS.items():
    _plot.update({"targets": "achievers", "achievement": True})
    PLOTS[_id] = _plot
