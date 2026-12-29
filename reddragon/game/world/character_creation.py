"""Gate gameplay rewards until a new character leaves the Hall of Races."""


def in_hall(room):
    if room is None:
        return False
    return bool(
        "hall of races" in str(getattr(room, "key", "") or "").lower()
        or getattr(room.db, "is_hall_of_races", False)
        or room.tags.has("hall_of_races", category="holm_id")
    )


def rewards_allowed(char):
    if char is None or not hasattr(char, "db"):
        return True
    db = char.db
    if db.is_monster:
        return True
    if db.character_creation_pending:
        return False
    if db.character_creation_finished:
        return True
    # Existing characters predate these flags. Only an unstarted character in
    # the Hall of Races is blocked.
    if in_hall(getattr(char, "location", None)):
        from world import races

        if races.is_unchosen_race(db.race):
            return False
    return True


def begin(char):
    if char.db.character_creation_finished:
        return
    char.db.character_creation_pending = True


def on_move(char, source_location):
    if char.db.is_monster:
        return True
    blocked = not rewards_allowed(char)
    if not blocked and not (in_hall(source_location) and not char.db.character_creation_finished):
        return True
    if in_hall(char.location):
        if blocked:
            begin(char)
            return False
        return True
    if blocked:
        from world import races

        if char.location is None or races.is_unchosen_race(char.db.race):
            begin(char)
            return False
    if in_hall(source_location) or blocked:
        char.db.character_creation_pending = False
        char.db.character_creation_finished = True
        pending = char.db.creation_deferred_roll
        if pending:
            char.attributes.remove("creation_deferred_roll")
            from evennia.utils.utils import delay

            delay(0.1, deliver_deferred_roll, char.pk, dict(pending), persistent=True)
    return True


def deliver_deferred_roll(char_id, pcts):
    from evennia.objects.models import ObjectDB

    char = ObjectDB.objects.filter(id=char_id).first()
    if char is not None and rewards_allowed(char):
        from world import achievements, races

        race = races.find_race(char.db.race)
        achievements.on_roll(char, char.db.stats, pcts, race)
        achievements.on_accept_race(char, char.db.stats, pcts, race)
