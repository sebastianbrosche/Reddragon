"""
Bridge quest and exploration rewards into the Task Point balance (31 Dec 2026).

The tp command reads char.db.tp_record (world.content_packs.task_points_wishes),
but no quest completion and no exploration milestone ever credited it.
These helpers credit it once per quest id, and add exploration milestone TP.
"""

import json


def _load(char):
    from world.content_packs import task_points_wishes as TP
    raw = char.attributes.get("tp_record")
    if isinstance(raw, str) and raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return TP.new_character_record()


def _save(char, rec):
    char.db.tp_record = json.dumps(rec)


def award_quest(char, quest_id, tier="minor"):
    """Credit quest Task Points once per quest id. Returns TP awarded (0 if already paid)."""
    if char is None:
        return 0
    try:
        from world.content_packs import task_points_wishes as TP
        rec = _load(char)
        res = TP.award_quest_tp(rec, str(quest_id), tier)
        awarded = int(res.get("awarded", 0) or 0)
        if awarded:
            _save(char, res["record"])
            try:
                from world import town_reputation

                town_reputation.on_quest_complete(char, quest_id)
            except Exception:
                pass
            char.msg("|gQuest reward: %d Task Point%s. Type tp to see your balance.|n"
                     % (awarded, "" if awarded == 1 else "s"))
        return awarded
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return 0


def award_exploration(char, amount):
    """Credit exploration milestone Task Points to the spendable balance."""
    amount = int(amount or 0)
    if char is None or amount <= 0:
        return 0
    try:
        from world.content_packs import task_points_wishes as TP
        rec = TP._rec(_load(char))
        TP._credit(rec, amount, "exploration_milestone", "area milestone")
        _save(char, rec)
        return amount
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return 0
