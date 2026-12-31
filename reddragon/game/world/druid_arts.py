[... earlier output omitted: 538 lines, 24228 characters dropped from the start ...]
    beast.db.druid_trial_for = char.id
    beast.db.druid_trial_form = form
    beast.db.no_loot = True
    char.db.druid_form_quest = form
    char.db.druid_form_trial = beast.id
    lines = [
        "You call for the %s trial. A spirit beast steps out of the air." % FORMS[form]["name"],
        "Beat it to earn the form. If you fall, the quest fails and you must wait.",
    ]
    if form == "dragon":
        lines.append("The elder spirit is far stronger than the animal trials.")
    return "\n".join(lines)


def form_quest_abandon(char):
    form = getattr(char.db, "druid_form_quest", None)
    if not form:
        return "You are not on a form quest."
    _clear_trial(char)
    char.db.druid_form_quest = None
    return "You abandon the %s form quest. The spirit leaves, unimpressed." % form


def _clear_trial(char):
    tid = getattr(char.db, "druid_form_trial", None)
    if tid:
        from evennia.objects.models import ObjectDB
        obj = ObjectDB.objects.filter(id=tid).first()
        if obj is not None and getattr(obj.db, "druid_trial_for", None) == char.id:
            obj.delete()
    char.db.druid_form_trial = None


def on_trial_won(char, form):
    forms = earned_forms(char)
    forms.add(form)
    char.db.druid_forms = sorted(forms)
    char.db.druid_form_quest = None
    char.db.druid_form_trial = None
    char.msg("|cYou earned the %s form.|n The spirit bows and fades. Use: shift %s" % (FORMS[form]["name"], form))


def on_trial_failed(char):
    form = getattr(char.db, "druid_form_quest", None)
    if not form:
        return
    _clear_trial(char)
    retry = dict(getattr(char.db, "druid_form_retry", None) or {})
    retry[form] = time.time() + QUEST_RETRY_SECONDS
    char.db.druid_form_retry = retry
    char.db.druid_form_quest = None
    char.msg("The %s trial is lost. You may try again in %d minutes." % (form, QUEST_RETRY_SECONDS // 60))


def check_trial(char):
    """Grant the form if the trial beast is gone and the player still stands."""
    form = getattr(char.db, "druid_form_quest", None)
    if not form:
        return
    if int(getattr(char.db, "hp", 1) or 0) <= 0:
        on_trial_failed(char)
        return
    tid = getattr(char.db, "druid_form_trial", None)
    from evennia.objects.models import ObjectDB
    obj = ObjectDB.objects.filter(id=tid).first() if tid else None
    if obj is None or int(getattr(obj.db, "hp", 0) or 0) <= 0 or getattr(obj.db, "is_corpse", False):
        on_trial_won(char, form)


def shift(char, text):
    check_trial(char)
    t = " ".join(str(text or "").lower().split())
    if t in ("", "forms", "list"):
        return forms_text(char)
    if t in ("back", "human", "natural", "revert", "none"):
        return revert(char)
    if not can_use_beast(char):
        return "Shifting belongs to the Shapeshifter branch of the Druids, from Guild Level 5."
    form = normalize_form(t)
    if not form:
        return "You know no form called '%s'. Forms: %s." % (text, ", ".join(FORMS))
    if form not in earned_forms(char):
        return "You have not earned the %s form. Start with: form quest %s" % (FORMS[form]["name"], form)
    spec = FORMS[form]
    char.db.druid_form = form
    char.db.v5_form = form
    try:
        from world import extreme_classes
        if form == "dragon":
            extreme_classes.enter_dragon_form(char)
        else:
            extreme_classes.leave_dragon_form(char)
    except Exception:
        pass
    lines = [pick(SHIFT_LINES),
             "You are a %s: %s." % (spec["name"], spec["role"]),
             "Drawback: %s." % spec["drawback"]]
    if not spec["carry"]:
        lines.append("This form cannot hold items. Dropped gear stays where it fell.")
    if form == "dragon":
        lines.append("Call your pack with: pack")
    return "\n".join(lines)


def revert(char):
    if not current_form(char):
        return "You are already in your natural form."
    char.db.druid_form = None
    char.db.v5_form = "human"
    try:
        from world import extreme_classes
        extreme_classes.leave_dragon_form(char)
    except Exception:
        pass
    dismiss_pack(char, quiet=True)
    return pick(REVERT_LINES)


def forms_text(char):
    check_trial(char)
    earned = earned_forms(char)
    cur = current_form(char)
    lines = ["Shapeshifter forms (current: %s):" % (FORMS[cur]["name"] if cur else "natural")]
    gl = guild_level(char)
    for key, spec in FORMS.items():
        if key in earned:
            state = "earned"
        elif gl < spec["gl"]:
            state = "opens at Guild Level %d" % spec["gl"]
        else:
            state = "quest: form quest %s" % key
        lines.append("  %-7s %-28s %s" % (key, spec["role"], state))
        lines.append("          drawback: %s" % spec["drawback"])
    quest = getattr(char.db, "druid_form_quest", None)
    if quest:
        lines.append("Active form quest: %s." % quest)
    lines.append("Use: shift <form>, shift back")
    return "\n".join(lines)


def form_damage_mult(char, rng=None):
    form = current_form(char)
    if not form:
        return 1.0
    spec = FORMS[form]
    mult = spec["dmg"]
    if form == "wolf":
        pack = len(pack_members(char)) + wolf_allies(char)
        mult += min(0.30, 0.10 * pack)
    return mult


def wolf_allies(char):
    room = getattr(char, "location", None)
    if room is None:
        return 0
    n = 0
    for obj in room.contents:
        if obj is not char and getattr(obj, "has_account", False) and current_form(obj) == "wolf":
            n += 1
    return n


def form_taken_mult(char):
    form = current_form(char)
    if not form:
        return 1.0
    mult = FORMS[form]["taken"]
    if form == "wolf":
        mult -= min(0.15, 0.05 * (len(pack_members(char)) + wolf_allies(char)))
    return max(0.4, mult)


def carry_blocked(char):
    form = current_form(char)
    return bool(form and not FORMS[form]["carry"])


# ------------------------------------------------------------------ companions and pack
COMPANIONS = {
    "falcon": {"gl": 4, "major": False, "dmg": 0.25, "role": "minor scout"},
    "wolf": {"gl": 6, "major": True, "dmg": 0.45, "role": "pack fighter"},
    "eagle": {"gl": 8, "major": True, "dmg": 0.50, "role": "striker from above"},
    "bear": {"gl": 10, "major": True, "dmg": 0.55, "role": "front line companion"},
}

COMPANION_PROTO = {
    "key": "a druid companion",
    "typeclass": "typeclasses.objects.Object",
    "attrs": [("druid_companion", True)],
    "locks": "get:false()",
}

CALL_LINES = [
    "You whistle, low and long. Something in the trees answers.",
    "A shape trots out of the undergrowth and sits beside you.",
    "You call. After a moment, the wild sends someone.",
    "Wings beat once overhead, and your companion lands.",
    "The animal arrives as if it had been waiting behind the nearest tree.",
    "You kneel, murmur, and a companion pads into view.",
    "Leaves rustle. Your companion steps out, unhurried.",
    "It comes when called. It does not come quickly.",
    "Your companion looks at you as if you were late.",
    "A soft growl of greeting. It will do.",
    "The forest lends you a friend, for now.",
    "Your companion arrives and immediately inspects your boots.",
    "It sits. It waits. It expects to be useful.",
    "You call once. That is enough.",
    "The animal appears, calm and entirely unimpressed.",
    "Something loyal finds you.",
    "Your companion arrives with dirt on its paws and purpose in its eyes.",
    "It comes out of the green and stands at your side.",
    "A quiet arrival. A steady gaze.",
    "The wild answers, in fur and feathers.",
    "Your companion arrives and yawns, ready.",
    "It is here. It would like you to know it chose to come.",
]


def companions(char):
    out = []
    for obj in list(getattr(char, "contents", []) or []):
        if getattr(obj.db, "druid_companion", False):
            out.append(obj)
    room = getattr(char, "location", None)
    for obj in list(getattr(room, "contents", []) or []):
        if getattr(obj.db, "druid_companion", False) and getattr(obj.db, "druid_owner", None) == char.id:
            out.append(obj)
    return out


def pack_members(char):
    return [c for c in companions(char) if getattr(c.db, "druid_pack", False)]


def companion_limit(char):
    major = 1
    if current_form(char) == "dragon" or "dragon" in earned_forms(char):
        major = 3
    return major, 1


def call_companion(char, text):
    if not is_druid(char):
        return "Only Druids call animal companions."
    kind = " ".join(str(text or "").lower().split()) or "falcon"
    if kind not in COMPANIONS:
        return "Call which companion? Choose: %s." % ", ".join(COMPANIONS)
    spec = COMPANIONS[kind]
    if guild_level(char) < spec["gl"]:
        return "The %s answers Druids from Guild Level %d." % (kind, spec["gl"])
    have = companions(char)
    if any(c.db.druid_kind == kind for c in have):
        return "Your %s is already with you." % kind
    major, minor = companion_limit(char)
    n_major = sum(1 for c in have if COMPANIONS.get(c.db.druid_kind, {}).get("major"))
    n_minor = len(have) - n_major
    if spec["major"] and n_major >= major:
        return "You can keep %d major companion%s. Send one away first: companion dismiss" % (major, "" if major == 1 else "s")
    if not spec["major"] and n_minor >= minor:
        return "You can keep one falcon. Send it away first: companion dismiss"
    if not spend_sp(char, 12):
        return None
    from evennia.prototypes.spawner import spawn
    proto = dict(COMPANION_PROTO, key="a loyal %s" % kind)
    comp = spawn(proto)[0]
    comp.location = char
    comp.db.druid_kind = kind
    comp.db.druid_owner = char.id
    comp.db.desc = "A %s that follows a Druid. It %s." % (kind, "fights beside you" if spec["major"] else "scouts ahead")
    comp.aliases.add(kind)
    comp.aliases.add("companion")
    return "%s\nYour %s joins you (%s)." % (pick(CALL_LINES), kind, spec["role"])


def companion_command(char, text):
    t = " ".join(str(text or "").lower().split())
    have = companions(char)
    if t in ("", "list", "status"):
        if not have:
            return "No companions follow you. Use: companion call wolf"
        return "Companions: " + ", ".join(c.db.druid_kind for c in have)
    if t.startswith("call"):
        return call_companion(char, t[4:])
    if t in ("dismiss", "send away", "release"):
        if not have:
            return "No companions follow you."
        for c in have:
            c.delete()
        return "Your companions slip back into the wild."
    if t == "gather":
        if not have:
            return "No companion follows you to gather."
        from commands.druid_gather import is_forest
        if not is_forest(char.location):
            return "Your companion finds nothing to gather here. Try a forest or grove."
        from evennia.utils.create import create_object
        got = []
        for key, tag in (("Root", "druid root"), ("Handful of leaves", "druid leaf")):
            obj = create_object("typeclasses.items.GameItem", key=key, location=char)
            obj.tags.add(tag, category="crafting_material")
            obj.db.weight = 0.3
            got.append(key.lower())
        return "Your companion brings back %s." % " and a ".join(got)
    return "Use: companion call <falcon|wolf|eagle|bear>, companion gather, companion dismiss"


def companion_round(char, target):
    """Companions strike the owner's target once per combat round."""
    if target is None or int(getattr(target.db, "hp", 0) or 0) <= 0:
        return []
    lines = []
    for comp in companions(char):
        kind = comp.db.druid_kind
        spec = COMPANIONS.get(kind, COMPANIONS["wolf"])
        if not spec["major"] and random.random() < 0.5:
            continue
        dmg = max(1, int(round(base_damage(char) * spec["dmg"])))
        lines.append("Your %s strikes %s for %d." % (kind, _monster_name(target), dmg))
        if deal(char, target, dmg):
            break
    return lines


def call_pack(char):
    if current_form(char) != "dragon":
        return "Only a Dragon Lord calls the animal pack. Shift into dragon form first."
    dismiss_pack(char, quiet=True)
    from evennia.prototypes.spawner import spawn
    made = []
    for kind in ("bear", "wolf", "wolf"):
        comp = spawn(dict(COMPANION_PROTO, key="a pack %s" % kind))[0]
        comp.location = char
        comp.db.druid_kind = kind
        comp.db.druid_owner = char.id
        comp.db.druid_pack = True
        comp.aliases.add("pack " + kind)
        made.append(kind)
    return "You roar, and the pack answers: %s. They fight beside you until you shift back." % ", ".join(made)


def dismiss_pack(char, quiet=False):
    pack = pack_members(char)
    for c in pack:
        c.delete()
    if pack and not quiet:
        return "The pack disperses."
    return None


BREATH_COOLDOWN = "druid_dragon_breath"


def dragon_breath(char, text):
    if current_form(char) != "dragon":
        return "Only a dragon breathes like that. Shift into dragon form first."
    from world import evennia_systems
    cds = evennia_systems.cooldowns_of(char)
    if not cds.ready(BREATH_COOLDOWN):
        return "Your breath is still gathering. Wait %d seconds." % int(cds.time_left(BREATH_COOLDOWN) + 0.99)
    room = char.location
    from world import combat
    foes = [o for o in (room.contents if room else []) if combat.is_monster(o) and int(o.db.hp or 0) > 0]
    if not foes:
        return "There is nothing here to burn."
    if not spend_sp(char, 30):
        return None
    cds.add(BREATH_COOLDOWN, 24)
    lines = ["You breathe a storm of dragon fire across the room."]
    for foe in list(foes):
        dmg = max(1, int(round(base_damage(char) * 2.6)))
        lines.append("  %s takes %d." % (_monster_name(foe), dmg))
        deal(char, foe, dmg)
    lines.append("Dragon breath needs 24 seconds to gather again.")
    return "\n".join(lines)


# ------------------------------------------------------------------ thornblade
INFUSIONS = {
    "fire": {"gl": 17, "bonus": 0.25, "dot": 0.08, "stun": 0.0, "element": "fire",
             "good_against": ("ice", "frost", "cold", "plant", "undead")},
    "strength": {"gl": 18, "bonus": 0.30, "dot": 0.0, "stun": 0.08, "element": "physical",
                 "good_against": ("caster", "mage", "weak")},
    "acid": {"gl": 19, "bonus": 0.18, "dot": 0.0, "stun": 0.0, "element": "acid",
             "good_against": ("armored", "armour", "armor", "golem", "shell", "construct")},
    "poison": {"gl": 20, "bonus": 0.22, "dot": 0.12, "stun": 0.0, "element": "poison",
               "good_against": ("living", "beast", "human", "flesh")},
    "lightning": {"gl": 20, "bonus": 0.28, "dot": 0.0, "stun": 0.12, "element": "lightning",
                  "good_against": ("water", "wet", "metal", "storm")},
}
WARDS = {
    "fire": {"gl": 18, "reduce": 0.20, "regen": 0, "text": "fire warding, less fire and spell harm"},
    "power": {"gl": 18, "reduce": 0.08, "regen": 2, "text": "power warding, steady regeneration"},
    "bark": {"gl": 15, "reduce": 0.12, "regen": 0, "text": "bark ward, tougher hide"},
}

INFUSE_LINES = [
    "You press the spirit into the grain until it stays.",
    "The weapon drinks the infusion and glows for a moment.",
    "You whisper the old words. The leaves listen.",
    "Power settles into the weapon like sap into wood.",
    "The infusion takes. The weapon feels heavier with intent.",
    "You work slowly. The grove prefers it that way.",
    "A faint shimmer runs along the edge, then fades.",
    "The weapon hums once and goes quiet.",
    "You bind the spirit in place with patience.",
    "It is done. The weapon remembers what you gave it.",
    "The infusion sinks in and waits to be used.",
    "You feel the weapon warm under your hands.",
    "The spirit agrees, reluctantly, to stay.",
    "Green light flickers and settles.",
    "The weapon accepts the gift without thanks.",
    "You finish, and the air smells of rain and leaves.",
    "The infusion holds. For now.",
    "You tie off the last thread of power.",
    "The weapon is ready, and a little smug.",
    "It takes. You nod, as if that helped.",
    "The spirit settles in like a bird on a branch.",
    "Done. The weapon is no longer just a weapon.",
]


def wielded(char):
    try:
        return [o for o in char.contents if getattr(o.db, "wielded", False)]
    except Exception:
        return []


def weapon_kind(item):
    from world.guild_lineup import _is_leaf_or_wood_staff
    if not _is_leaf_or_wood_staff(item):
        return None
    if getattr(item.db, "druid_weapon", None) == "root staff":
        return "staff"
    name = str(item.key or "").lower()
    if "staff" in name:
        return "staff"
    return "leaf"


def druid_weapons(char):
    out = []
    for o in wielded(char):
        k = weapon_kind(o)
        if k:
            out.append((o, k))
    return out


def _enchants(item):
    data = getattr(item.db, "druid_enchants", None)
    data = dict(data) if isinstance(data, dict) or hasattr(data, "items") else {}
    if data.get("reboot") != _reboot_id():
        return {"reboot": _reboot_id(), "infusion": None, "ward": None}
    return data


def can_thorn(char):
    return branch_open(char, "thorn") or branch_of(char) == "thorn"


def scout(char, text):
    if not is_druid(char):
        return "Only Druids scout a monster this way."
    mob, err = find_monster(char, text)
    if err:
        return err
    lines = ["You study %s." % _monster_name(mob)]
    try:
        from world import mob_reboot_kits
        lines.extend(mob_reboot_kits.format_mob_scout_lines(mob, detailed=True))
    except Exception:
        pass
    blob = " ".join(lines).lower() + " " + str(mob.key).lower() + " " + str(getattr(mob.db, "desc", "") or "").lower()
    best = None
    for name, spec in INFUSIONS.items():
        if any(w in blob for w in spec["good_against"]):
            best = name
            break
    if best is None:
        best = "poison" if guild_level(char) >= 20 else "fire"
        lines.append("No clear weakness shows. Fire is a fair first guess.")
    else:
        lines.append("It looks weak to %s." % best)
    ward = "fire" if any(w in blob for w in ("mage", "caster", "spell", "fire", "magic")) else "bark"
    lines.append("Suggested infusion: %s. Suggested ward for a root staff: %s." % (best, ward))
    char.db.druid_scouted = {"id": mob.id, "infusion": best, "ward": ward}
    return "\n".join(lines)


def infuse(char, text):
    if not can_thorn(char):
        return "Infusions belong to Thornblades, or Druids from Guild Level 5."
    kind = " ".join(str(text or "").lower().split()).replace("infuse ", "").replace(" power", "")
    if kind not in INFUSIONS:
        return "Infuse with what? Choose: %s." % ", ".join(INFUSIONS)
    weapons = druid_weapons(char)
    if not weapons:
        return "Wield a leaf blade or a root staff first."
    spec = INFUSIONS[kind]
    if guild_level(char) < spec["gl"] and branch_of(char) != "thorn":
        return "The %s infusion opens at Guild Level %d." % (kind, spec["gl"])
    if not spend_sp(char, 10):
        return None
    done = []
    for item, wk in weapons:
        data = _enchants(item)
        data["infusion"] = kind
        item.db.druid_enchants = data
        done.append(item.key)
        if wk == "leaf":
            break
    scouted = getattr(char.db, "druid_scouted", None) or {}
    note = ""
    if scouted and scouted.get("infusion") == kind:
        note = " It matches what you scouted."
    return "%s\n%s now holds the %s infusion.%s" % (pick(INFUSE_LINES), " and ".join(done), kind, note)


def ward(char, text):
    if not can_thorn(char):
        return "Wards belong to Thornblades, or Druids from Guild Level 5."
    kind = " ".join(str(text or "").lower().split()).replace("warding", "").strip() or "bark"
    if kind not in WARDS:
        return "Which ward? Choose: %s." % ", ".join(WARDS)
    staffs = [o for o, k in druid_weapons(char) if k == "staff"]
    if not staffs:
        leaves = [o for o, k in druid_weapons(char) if k == "leaf"]
        if leaves:
            return "A leaf blade holds no ward. Only a root staff holds an infusion and a ward together."
        return "Wield a root staff first."
    if not spend_sp(char, 10):
        return None
    data = _enchants(staffs[0])
    data["ward"] = kind
    staffs[0].db.druid_enchants = data
    return "You weave a ward into %s: %s." % (staffs[0].key, WARDS[kind]["text"])


def release_spirits(char):
    n = 0
    for item, _k in druid_weapons(char):
        item.db.druid_enchants = {"reboot": _reboot_id(), "infusion": None, "ward": None}
        n += 1
    return "You release the spirits from %d weapon%s." % (n, "" if n == 1 else "s") if n else "Wield a leaf blade or a root staff first."


def enchants_text(char):
    weapons = druid_weapons(char)
    if not weapons:
        return "You wield no leaf blade or root staff."
    lines = []
    for item, k in weapons:
        data = _enchants(item)
        if k == "leaf":
            lines.append("%s (leaf blade, harder hits): infusion %s." % (item.key, data.get("infusion") or "none"))
        else:
            lines.append("%s (root staff, infusion plus ward): infusion %s, ward %s." % (
                item.key, data.get("infusion") or "none", data.get("ward") or "none"))
    return "\n".join(lines)


def weapon_damage_mult(char, target=None):
    """Leaf blades hit harder than root staffs; infusions add their bonus."""
    weapons = druid_weapons(char)
    if not weapons:
        return 1.0
    mult = 1.0
    leaves = [w for w in weapons if w[1] == "leaf"]
    staffs = [w for w in weapons if w[1] == "staff"]
    if leaves:
        mult *= 1.25 + (0.15 if len(leaves) >= 2 else 0.0)
    elif staffs:
        mult *= 1.0
    for item, _k in weapons:
        inf = _enchants(item).get("infusion")
        if inf in INFUSIONS:
            mult *= 1.0 + INFUSIONS[inf]["bonus"]
    return mult


def weapon_taken_mult(char):
    mult = 1.0
    for item, k in druid_weapons(char):
        if k != "staff":
            continue
        w = _enchants(item).get("ward")
        if w in WARDS:
            mult *= 1.0 - WARDS[w]["reduce"]
    return mult


def infusion_after_hit(char, target):
    """Damage over time and stun chance from infusions. Stun stays a chance."""
    lines = []
    if target is None or int(getattr(target.db, "hp", 0) or 0) <= 0:
        return lines
    for item, _k in druid_weapons(char):
        inf = _enchants(item).get("infusion")
        spec = INFUSIONS.get(inf)
        if not spec:
            continue
        if spec["dot"] > 0:
            extra = max(1, int(round(base_damage(char) * spec["dot"] * 2)))
            lines.append("The %s infusion burns %s for %d." % (inf, _monster_name(target), extra))
            if deal(char, target, extra):
                break
        if spec["stun"] > 0 and random.random() < spec["stun"]:
            try:
                from world import combat_control
                res = combat_control.apply_stun(target, rounds=1, attacker=char)
                if res:
                    lines.append("The %s infusion stuns %s." % (inf, _monster_name(target)))
            except Exception:
                pass
    return lines


def ward_regen(char):
    total = 0
    for item, k in druid_weapons(char):
        if k == "staff":
            w = _enchants(item).get("ward")
            total += WARDS.get(w, {}).get("regen", 0)
    if total:
        hp, mx = int(char.db.hp or 0), int(char.db.max_hp or 1)
        char.db.hp = min(mx, hp + total)


# ------------------------------------------------------------------ adept of the stones
FORGE_TOTAL = 15000
GEM_VALUES = {"amethyst": 100, "garnet": 100, "topaz": 110, "moonstone": 110, "onyx": 160,
              "emerald": 170, "ruby": 180, "sapphire": 180, "opal": 240, "diamond": 320}

CRYSTAL_LINES = [
    "The gems soften into light and settle into one crystal.",
    "You press the stones together until they forget being separate.",
    "Light folds inward. A power crystal rests in your palm.",
    "The crystal forms with a sound like ice cracking.",
    "You finish, and the crystal hums at a pitch only you hear.",
    "Gem dust drifts away. The crystal stays.",
    "The stones give up their shape and keep their strength.",
    "A slow glow builds, then holds.",
    "You breathe out. The crystal breathes in.",
    "The work is done, and your hands tingle.",
    "The crystal is warm, heavy, and quietly dangerous.",
    "Stone becomes light. Light becomes stone again.",
    "You hold the crystal up. It holds something back.",
    "The gems are gone. The power is not.",
    "A faint pulse runs through the crystal, like a heartbeat.",
    "You close your fingers around it. It fits.",
    "The crystal settles, patient as a mountain.",
    "It is small. It is not weak.",
    "The forge of your will cools.",
    "You made a crystal out of patience and expensive rocks.",
    "The power crystal gleams, ready to be merged or drained.",
    "Done. The crystal waits for the focus.",
]


def can_adept(char):
    return branch_open(char, "stones")


def _adept_state(char):
    st = getattr(char.db, "druid_crystal", None)
    st = dict(st) if isinstance(st, dict) or hasattr(st, "items") else {}
    if st.get("reboot") != _reboot_id():
        st = {"reboot": _reboot_id(), "paid": 0, "forged": False, "power": [],
              "size": 0, "charge": 0, "capacity": 0}
    st.setdefault("power", [])
    return st


def _save_crystal(char, st):
    char.db.druid_crystal = st


def carried_gems(char):
    out = []
    for obj in list(getattr(char, "contents", []) or []):
        if getattr(obj.db, "wielded", False) or getattr(obj.db, "worn", False):
            continue
        name = str(obj.key or "").lower()
        if getattr(obj.db, "is_gem", False) or any(g in name for g in GEM_VALUES):
            out.append(obj)
    return out


def gem_value(obj):
    try:
        v = int(getattr(obj.db, "value", 0) or 0)
    except Exception:
        v = 0
    name = str(obj.key or "").lower()
    for g, val in GEM_VALUES.items():
        if g in name:
            return max(v, val)
    return max(v, 50)


def forge(char, text=""):
    """forge focus gem [pay <sp> | gems | status]"""
    if not can_adept(char):
        return "The focus crystal belongs to Adepts of the Stones, or Druids from Guild Level 8."
    st = _adept_state(char)
    t = " ".join(str(text or "").lower().split())
    if t in ("status", "look"):
        return crystal_text(char)
    if t.startswith("gem") or t == "gems":
        return create_power_crystal(char)
    pay = None
    if t.startswith("pay"):
        try:
            pay = int(t.split()[1])
        except Exception:
            return "Pay how many spell points? Try: forge focus gem pay 3000"
    if st["forged"]:
        return "Your focus crystal is already forged for this reboot. " + crystal_text(char)
    sp = int(getattr(char.db, "sp", 0) or 0)
    need = FORGE_TOTAL - int(st["paid"])
    amount = need if pay is None else max(0, min(pay, need))
    if amount <= 0:
        return "Name a positive amount of spell points."
    if sp < amount:
        return "That needs %d spell points. You have %d. Pay in parts with: forge focus gem pay <sp>" % (amount, sp)
    char.db.sp = sp - amount
    st["paid"] = int(st["paid"]) + amount
    if st["paid"] >= FORGE_TOTAL:
        st["forged"] = True
        st["size"] = max(int(st["size"]), 100)
        st["capacity"] = 3
        st["charge"] = 1
        _save_crystal(char, st)
        char.db.focus_gem_reboot = _reboot_id()
        return ("You forge your focus crystal. It holds until the realm reboots.\n"
                "Feed it with power crystals (forge focus gem gems, then merge crystals) and charge it with: drain crystal")
    _save_crystal(char, st)
    return "You pour %d spell points into the unfinished crystal. %d of %d paid." % (amount, st["paid"], FORGE_TOTAL)


def create_power_crystal(char):
    st = _adept_state(char)
    gems = carried_gems(char)
    if not gems:
        return "You carry no gems to make a power crystal."
    if not spend_sp(char, 60):
        return None
    value = sum(gem_value(g) for g in gems)
    count = len(gems)
    for g in gems:
        g.delete()
    if random.random() < 0.08:
        return "The gems flare and crack. Nothing remains but dust and regret."
    power = list(st["power"])
    power.append(value)
    st["power"] = power
    _save_crystal(char, st)
    return "%s\n%d gems become a power crystal worth %d. You hold %d power crystal%s." % (
        pick(CRYSTAL_LINES), count, value, len(power), "" if len(power) == 1 else "s")


def merge_crystals(char):
    if not can_adept(char):
        return "Only Adepts of the Stones merge power crystals."
    st = _adept_state(char)
    if not st["forged"]:
        return "Forge your focus crystal first: forge focus gem"
    power = list(st["power"])
    if not power:
        return "You have no power crystals to merge. Make one with: forge focus gem gems"
    gained = sum(power)
    st["size"] = int(st["size"]) + gained
    st["capacity"] = 3 + int(st["size"]) // 400
    st["charge"] = min(int(st["capacity"]), int(st["charge"]) + max(1, gained // 500))
    st["power"] = []
    _save_crystal(char, st)
    return "You merge %d power crystal%s into your focus crystal. It grows to size %d and holds %d of %d charges." % (
        len(power), "" if len(power) == 1 else "s", st["size"], st["charge"], st["capacity"])


def drain_crystal(char):
    if not can_adept(char):
        return "Only Adepts of the Stones drain power into a crystal."
    st = _adept_state(char)
    if not st["forged"]:
        return "Forge your focus crystal first: forge focus gem"
    if int(st["charge"]) >= int(st["capacity"]):
        return "Your focus crystal is already full (%d charges)." % st["capacity"]
    if not spend_sp(char, 250):
        return None
    st["charge"] = int(st["charge"]) + 1
    _save_crystal(char, st)
    return "You drain power into the focus crystal. It holds %d of %d charges." % (st["charge"], st["capacity"])


def _crystal_power(char, st):
    gl = guild_level(char)
    power = 1.0 + min(1.5, int(st["size"]) / 2000.0)
    if gl >= 12:
        power *= 1.15  # focus crystal energy
    return power


def gem_spell(char, text, area=False):
    if not can_adept(char):
        return "Gem spells belong to Adepts of the Stones, or Druids from Guild Level 8."
    st = _adept_state(char)
    if area and guild_level(char) < 15:
        return "Gem flash opens at Guild Level 15."
    if not st["forged"]:
        return "You have no focus crystal this reboot. Forge one: forge focus gem"
    if int(st["charge"]) <= 0:
        return "Your focus crystal is empty. Charge it with: drain crystal"
    from world import combat
    room = char.location
    if area:
        foes = [o for o in (room.contents if room else []) if combat.is_monster(o) and int(o.db.hp or 0) > 0]
        if not foes:
            return "There are no enemies here."
    else:
        foe, err = find_monster(char, text)
        if err:
            return err
        foes = [foe]
    cost = 120 if area else 80
    if guild_level(char) >= 13:
        cost = int(cost * 0.85)  # crystal efficiency
    if not spend_sp(char, cost):
        return None
    st["charge"] = int(st["charge"]) - 1
    _save_crystal(char, st)
    power = _crystal_power(char, st) * (2.6 if area else 3.6)
    lines = ["You point your focus crystal at %s." % ("every foe here" if area else _monster_name(foes[0])),
             "Stored light bursts out, far harder than any blade."]
    for foe in list(foes):
        dmg = max(1, int(round(base_damage(char) * power)))
        lines.append("  %s takes %d." % (_monster_name(foe), dmg))
        deal(char, foe, dmg)
    lines.append("The crystal holds %d of %d charges." % (st["charge"], st["capacity"]))
    return "\n".join(lines)


def crystal_text(char):
    st = _adept_state(char)
    if not st["forged"]:
        return "Focus crystal: not forged this reboot (%d of %d spell points paid)." % (st["paid"], FORGE_TOTAL)
    return "Focus crystal: size %d, charge %d of %d, power crystals held %d." % (
        st["size"], st["charge"], st["capacity"], len(st["power"]))


# ------------------------------------------------------------------ ranger style: scent, camp
def scent(char, text=""):
    if not is_druid(char):
        return "Only Druids read tracks this way."
    form = current_form(char)
    room = char.location
    lines = []
    if form in ("falcon", "eagle"):
        lines.append("From above, the land opens up.")
    here = [o for o in (room.contents if room else []) if getattr(o.db, "is_monster", False)]
    if here:
        lines.append("Fresh tracks circle here: %s." % ", ".join(sorted({_monster_name(o) for o in here})[:3]))
    for ex in (room.exits if room else []):
        dest = ex.destination
        if dest is None:
            continue
        names = sorted({_monster_name(o) for o in dest.contents if getattr(o.db, "is_monster", False)})
        if names:
            lines.append("%s: tracks of %s" % (ex.key, ", ".join(names[:2])))
        if form in ("falcon", "eagle"):
            for ex2 in dest.exits:
                d2 = ex2.destination
                if d2 is None or d2 == room:
                    continue
                far = sorted({_monster_name(o) for o in d2.contents if getattr(o.db, "is_monster", False)})
                if far:
                    lines.append("%s then %s: distant %s" % (ex.key, ex2.key, ", ".join(far[:2])))
    try:
        from world import tracking

        lines.extend(tracking.scent_lines(char))
    except Exception:
        pass
    return "\n".join(lines[:12]) if lines else "You study the ground but find no fresh tracks."


def camp(char):
    if not is_druid(char):
        return "Only Druids make a druid camp."
    room = char.location
    if not is_outdoors(room):
        return "A camp needs open sky. Go outside."
    from world import campfire
    if campfire.has_campfire(room):
        return "A campfire already crackles here. Rest beside it."
    from evennia.utils.create import create_object
    fire = create_object("typeclasses.objects.Object", key="a small druid campfire", location=room)
    fire.db.is_campfire = True
    fire.db.traveler_fire_until = time.time() + 900
    fire.db.traveler_fire_owner = char.key
    fire.locks.add("get:false()")
    fire.aliases.add("campfire")
    fire.db.desc = "A small ring of stones holds a steady fire. Resting here heals faster."
    return "You gather dry wood, lay stones and light a small campfire. Rest here to recover faster."


# ------------------------------------------------------------------ branch choice and overview
def choose_branch(char, text):
    if not is_druid(char):
        return "Only Druids choose a Druid branch."
    t = " ".join(str(text or "").lower().split())
    if not t:
        b = branch_of(char)
        return "Your Druid branch: %s. Choose with: druid branch <shapeshifter|stones|thornblade>" % (b or "none yet")
    if t in BEAST_NAMES:
        b = "beast"
    elif t in STONE_NAMES:
        b = "stones"
    elif t in THORN_NAMES:
        b = "thorn"
    else:
        return "Choose one: shapeshifter, stones, thornblade."
    if branch_of(char) == "thorn" and b != "thorn":
        return "You are a Thornblade. Your branch is already chosen."
    if guild_level(char) < BRANCH_GL[b]:
        return "That branch opens at Guild Level %d." % BRANCH_GL[b]
    char.db.druid_branch = b
    label = {"beast": "Shapeshifter", "stones": "Adept of the Stones", "thorn": "Thornblade"}[b]
    return "You follow the %s branch." % label


def overview(char):
    lines = ["Druid arts (Guild Level %d, branch: %s)" % (guild_level(char), branch_of(char) or "none yet")]
    lines.append("Base: gather roots, gather leaves, craft leaf blade, craft root staff, scout <monster>, scent, camp")
    lines.append("Companions: companion call <falcon|wolf|eagle|bear>, companion gather, companion dismiss")
    lines.append("Shapeshifter: form quest <form>, forms, shift <form>, shift back, pack, breath")
    lines.append("Stones: forge focus gem [pay <sp>|gems|status], merge crystals, drain crystal, gem blast [foe], gem flash")
    lines.append("Thornblade: scout <monster>, infuse <fire|strength|acid|poison|lightning>, ward <bark|fire|power>, enchants")
    lines.append("Branch: druid branch <shapeshifter|stones|thornblade>")
    return "\n".join(lines)


# ------------------------------------------------------------------ combat hooks
def outgoing_mult(char, target=None):
    mult = 1.0
    try:
        mult *= form_damage_mult(char)
    except Exception:
        pass
    try:
        mult *= weapon_damage_mult(char, target)
    except Exception:
        pass
    return mult


def incoming_mult(char):
    mult = 1.0
    try:
        mult *= form_taken_mult(char)
    except Exception:
        pass
    try:
        mult *= weapon_taken_mult(char)
    except Exception:
        pass
    return mult


def after_player_hit(char, target):
    lines = []
    try:
        lines.extend(infusion_after_hit(char, target))
    except Exception:
        pass
    try:
        if target is not None and getattr(target, "pk", None) and int(getattr(target.db, "hp", 0) or 0) > 0:
            lines.extend(companion_round(char, target))
    except Exception:
        pass
    try:
        ward_regen(char)
    except Exception:
        pass
    try:
        check_trial(char)
    except Exception:
        pass
    return lines


def after_player_hurt(char):
    try:
        if int(getattr(char.db, "hp", 1) or 0) <= 0 and getattr(char.db, "druid_form_quest", None):
            on_trial_failed(char)
    except Exception:
        pass
