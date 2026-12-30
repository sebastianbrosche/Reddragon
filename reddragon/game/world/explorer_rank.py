"""
HOLM Explorer Rank: unique rooms visited, world percent, rank tiers,
milestone rewards and the server-wide explorer leaderboard.

Builds on the existing unique-room tracking in world.score_sheet
(char.db.rooms_explored), so no new movement hook is needed.
"""

import time

MILESTONES = (
    # rooms, gold, bonus XP, flavor line
    (25, 5, 150, "You have worn a path where there was only grass."),
    (50, 10, 400, "The locals have started to recognise your boots."),
    (100, 25, 1000, "Cartographers nod at you in the street. They do not nod at everyone."),
    (250, 60, 3000, "You know which doors stick and which innkeepers lie."),
    (500, 150, 8000, "Innkeepers now argue about which of them you stayed with."),
    (1000, 400, 20000, "Maps of Holm have begun to include notes in your handwriting."),
    (2000, 1000, 50000, "There are places on Holm that only you remember the way to."),
)

RANKS = (
    (0, "Lost Tourist"),
    (10, "Curious Wanderer"),
    (25, "Pathfinder"),
    (50, "Wayfarer"),
    (100, "Trailwise Scout"),
    (250, "Cartographer's Friend"),
    (500, "Far Walker"),
    (1000, "Horizon Chaser"),
    (2000, "Legend of the Roads"),
)


def _is_player(obj):
    if obj is None:
        return False
    if getattr(obj.db, "is_monster", False) or getattr(obj.db, "is_npc", False):
        return False
    return bool(getattr(obj, "has_account", False)) or bool(getattr(obj.db, "rooms_explored", None)) \
        or bool(getattr(obj.db, "explored_rooms", None))


def explored_ids(char):
    """Unique room ids this character has visited."""
    from world import score_sheet

    ids = set(score_sheet._explored_ids(char))
    extra = getattr(char.db, "explored_rooms", None) or []
    try:
        for x in extra:
            try:
                ids.add(int(x))
            except (TypeError, ValueError):
                pass
    except TypeError:
        pass
    return ids


def sync(char):
    """Keep char.db.explored_rooms in step with the score sheet tracking."""
    try:
        from world import score_sheet

        score_sheet.record_room_explored(char)
    except Exception:
        pass
    ids = explored_ids(char)
    stored = getattr(char.db, "explored_rooms", None)
    if stored is None or len(stored) != len(ids):
        char.db.explored_rooms = sorted(ids)
    return ids


def world_total():
    from world import score_sheet

    return max(1, int(score_sheet.world_room_count() or 0))


def world_pct(char):
    n = len(explored_ids(char))
    return min(100.0, 100.0 * n / float(max(world_total(), n)))


def rank_for(n):
    title = RANKS[0][1]
    for need, name in RANKS:
        if n >= need:
            title = name
    return title


def next_rank(n):
    for need, name in RANKS:
        if n < need:
            return need, name
    return None


def next_milestone(n):
    for rooms, gold, xp, flavor in MILESTONES:
        if n < rooms:
            return rooms, gold, xp, flavor
    return None


def check_milestones(char, announce=True):
    """Award any explorer milestones reached and not yet claimed. Returns list of room counts."""
    if char is None or getattr(char.db, "is_monster", False):
        return []
    n = len(sync(char))
    claimed = set(int(x) for x in (getattr(char.db, "explorer_milestones", None) or []))
    awarded = []
    for rooms, gold, xp, flavor in MILESTONES:
        if n >= rooms and rooms not in claimed:
            claimed.add(rooms)
            awarded.append(rooms)
            char.db.gold = int(getattr(char.db, "gold", 0) or 0) + gold
            char.db.xp = int(getattr(char.db, "xp", 0) or 0) + xp
            try:
                from world import player_stats

                player_stats.record_xp(char, xp)
            except Exception:
                pass
            if announce:
                char.msg("Explorer milestone: %d unique rooms. %s" % (rooms, flavor))
                char.msg("|yYou receive %d gold|n and %d bonus XP. Your rank: %s." % (
                    gold, xp, rank_for(n)))
    if awarded:
        char.db.explorer_milestones = sorted(claimed)
    return awarded


def explore_text(char):
    n = len(sync(char))
    check_milestones(char)
    total = max(world_total(), n)
    pct = min(100.0, 100.0 * n / float(total))
    lines = ["EXPLORER RANK"]
    lines.append("Unique rooms visited: %d of %d" % (n, total))
    lines.append("World explored: %.1f%%" % pct)
    lines.append("Rank: %s" % rank_for(n))
    nr = next_rank(n)
    if nr:
        lines.append("Next rank: %s at %d rooms" % (nr[1], nr[0]))
    nm = next_milestone(n)
    if nm:
        lines.append("Next milestone: %d rooms (%d to go)" % (nm[0], nm[0] - n))
        lines.append("Reward: %d gold and %d bonus XP" % (nm[1], nm[2]))
    else:
        lines.append("All explorer milestones reached.")
    lines.append("See the leaderboard with: explorers")
    return "\n".join(lines)


def all_players():
    from evennia.objects.models import ObjectDB

    out = []
    for obj in ObjectDB.objects.filter(db_typeclass_path__icontains="characters"):
        try:
            if _is_player(obj):
                out.append(obj)
        except Exception:
            pass
    return out


def leaderboard(limit=10):
    rows = []
    for p in all_players():
        n = len(explored_ids(p))
        if n > 0:
            rows.append((n, p.key))
    rows.sort(key=lambda r: (-r[0], r[1].lower()))
    return rows[:limit]


def leaderboard_text(viewer=None, limit=10):
    rows = leaderboard(limit)
    lines = ["EXPLORERS OF HOLM"]
    if not rows:
        lines.append("Nobody has wandered anywhere yet.")
        return "\n".join(lines)
    for i, (n, name) in enumerate(rows, 1):
        mark = " (you)" if viewer is not None and name == viewer.key else ""
        lines.append("%2d. %-16s %5d" % (i, name[:16], n))
        if mark:
            lines[-1] += mark
    if viewer is not None:
        mine = len(explored_ids(viewer))
        lines.append("You: %d rooms, %s" % (mine, rank_for(mine)))
    return "\n".join(lines)


# ------------------------------------------------------------------ runtime hooks
_INSTALLED = False


def install():
    """Wrap existing hooks at runtime so shared files stay untouched.

    - score_sheet.record_room_explored: award explorer milestones on discovery.
    - combat.monster_died: apply Double XP, count boss kills, check level milestones.
    """
    global _INSTALLED
    if _INSTALLED:
        return
    _INSTALLED = True
    try:
        from world import score_sheet

        orig = score_sheet.record_room_explored
        if not getattr(orig, "_retention", False):
            def record_room_explored(char, room=None, _orig=orig):
                res = _orig(char, room)
                try:
                    if res and char is not None and not getattr(char.db, "is_monster", False):
                        check_milestones(char)
                        from world import session_summary

                        session_summary.note_new_room(char)
                except Exception:
                    pass
                return res

            record_room_explored._retention = True
            score_sheet.record_room_explored = record_room_explored
    except Exception:
        pass
    try:
        from world import combat

        orig_died = combat.monster_died
        if not getattr(orig_died, "_retention", False):
            def monster_died(char, target, *a, _orig=orig_died, **kw):
                from world import session_summary

                return session_summary.on_monster_died(_orig, char, target, a, kw)

            monster_died._retention = True
            combat.monster_died = monster_died
    except Exception:
        pass
