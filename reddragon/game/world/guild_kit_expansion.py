"""
Full Level 1 to 20 guild ability and spell expansion for HOLM.

Fills every level from 1 to 20 across all 16 main guilds and completes
coverage for the 4 freestanding guilds, drawing inspiration from the
offline Islands of Myth archives (Wildchild and DaranMadrox) with
original HOLM mechanics and a clear Level 10 to 15 power jump.

Rules:
- Fighter abilities stay instant (kind="skill", no chant).
- Caster spells (kind="spell") use the two-round chant and quick chant system.
- No em or en dashes anywhere in prose or descriptions.
- Flavor lines are plain uncolored text, concise for mobile screens.
"""

import random

# ------------------------------------------------------------------ 20+ line deadpan flavor pools
STRIKE_FLAVOR_LINES = (
    "You commit to the follow-through before your target finishes blinking.",
    "Nothing fancy, just momentum and bad intentions delivered on schedule.",
    "Your stance settles and the blow lands where the armor forgot to be.",
    "You step inside their guard like you own the floor tiles.",
    "The strike lands with the dull finality of a tax collector's knock.",
    "You put your whole shoulder behind it and let physics write the receipt.",
    "A clean angle, a short arc, and an immediate complaint from the target.",
    "You strike where yesterday's bruise was still trying to heal.",
    "Your footwork does half the talking; the impact finishes the sentence.",
    "No dramatic speech, just a very persuasive piece of violence.",
    "You catch them mid-breath and cancel the rest of their plans.",
    "That was less a duel and more an unscheduled anatomy lesson.",
    "You drive forward with the calm efficiency of a butcher before noon.",
    "The blow arrives slightly ahead of their ability to care.",
    "You twist through the strike and leave their guard pointing at nothing.",
    "A crisp, economical hit that respects everyone's time except theirs.",
    "You land it squarely and let gravity handle the diplomacy.",
    "Your strike cuts through their posture like rain through cheap wool.",
    "They braced for a feint and received the full invoice instead.",
    "You snap the attack home with the quiet satisfaction of a closed ledger.",
    "Clean timing, ugly result, zero wasted motion.",
    "You hit hard enough to make their ancestors reconsider the family trade.",
)

WARD_FLAVOR_LINES = (
    "You settle into a guard that looks boring until someone tries to break it.",
    "Your defense locks in with the stubborn grace of a wet oak door.",
    "You brace your posture and invite the room to waste its effort.",
    "A calm breath, a steady guard, and suddenly incoming trouble has to queue.",
    "You tighten your stance until even bad luck needs an appointment.",
    "The ward settles around you like a coat bought two sizes too practical.",
    "You fold your guard close and leave very little worth swinging at.",
    "Your defense hums quietly, unimpressed by the local wildlife.",
    "You anchor your heels and make yourself deeply inconvenient to hurt.",
    "The barrier takes hold with the quiet arrogance of thick stone.",
    "You shift into a guarded rhythm that turns panic into paperwork.",
    "A measured layer of protection wraps around you without asking permission.",
    "You square your shoulders and let the first mistake belong to someone else.",
    "Your ward clicks into place like a bolt on a tavern shutter.",
    "You harden your guard and wait for the room to run out of ideas.",
    "Protection settles over you, plain, solid, and mildly insulting to attackers.",
    "You set your defense and dare the next blow to justify itself.",
    "The stance holds firm, leaving very few polite ways to hit you.",
    "You raise your guard with the patience of a bridge under a flood.",
    "A steady ward takes root, turning lethal blows into mere rudeness.",
    "You draw the line at your own ribs and refuse further negotiations.",
    "Your defense locks down with cold, methodical certainty.",
)

BUFF_FLAVOR_LINES = (
    "You steady your breathing and remind your body who is in charge.",
    "A sharp wave of focus clears the static out of your head.",
    "Your pulse settles into a slower, meaner rhythm.",
    "You shake off the ache and decide to be stubborn for a few more minutes.",
    "Fresh strength rolls through your shoulders like a second wind with teeth.",
    "You tighten your grip and feel the fatigue step back a pace.",
    "Focus snaps into place, crisp as cold air at dawn.",
    "You draw a measured breath and put the tired parts of yourself on hold.",
    "Your posture straightens and the room suddenly looks smaller.",
    "A quiet surge of grit patches over the worst of the wear.",
    "You gather yourself with the grim efficiency of someone who refuses to nap.",
    "Your nerves settle into cold clarity and useful impatience.",
    "You tap your reserves and find there is still plenty left in the cellar.",
    "The strain eases, replaced by a very practical sort of stubbornness.",
    "You center your weight and let discipline do the heavy lifting.",
    "A jolt of resolve steadies your hands and sharpens your eye.",
    "You pull your focus tight and leave doubt outside the door.",
    "Your second wind arrives right on time, slightly out of breath.",
    "You brace your spirit and feel the bruises lose their enthusiasm.",
    "Clarity settles over you like frost on iron.",
    "You rally your strength without bothering to make a speech about it.",
    "Your focus locks in, calm, dry, and ready for the next mistake.",
)

TRAP_FLAVOR_LINES = (
    "You arm the mechanism with two fingers and a complete lack of sympathy.",
    "The trap clicks into place, smiling quietly at the floor.",
    "You set the trigger and step back before curiosity gets expensive.",
    "A neat little surprise now waits for the first pair of careless boots.",
    "You tuck the snare into the shadows where optimism goes to limp.",
    "The spring seats itself with a soft, deeply untrustworthy tick.",
    "You finish the rig and let the room's next visitor do the heavy work.",
    "It is small, ugly, and positioned right where people love to rush.",
    "You lay the trap with the quiet pride of a bad host.",
    "The mechanism settles in, patient as a spider with a pension.",
    "You check the tension once and decide it is someone else's problem now.",
    "A tidy piece of engineering now guards the ankles of the unwary.",
    "You anchor the snare and leave the room looking deceptively polite.",
    "The trigger is set fine enough to resent a heavy sigh.",
    "You arm the device and step aside with professional indifference.",
    "One more reason for the local monsters to watch where they step.",
    "You lock the pin and give the floor a subtle, vindictive upgrade.",
    "The rig disappears into the dust, waiting for enthusiasm to walk past.",
    "You test the latch, nod once, and let gravity handle the encore.",
    "A sharp little greeting now sits squarely in the path of trouble.",
    "You finish the setup cleanly; the room is officially less friendly.",
    "The snare lies ready, quiet, patient, and thoroughly unfair.",
)

UTILITY_FLAVOR_LINES = (
    "You take stock of your surroundings with practiced, unhurried precision.",
    "A few quiet adjustments and the job is done without drama.",
    "You read the signs the room left behind and put them to work.",
    "Nothing explodes, which for field craft counts as an unqualified triumph.",
    "You handle the details cleanly while everyone else is still squinting.",
    "A small bit of craft saves a large amount of wandering later.",
    "You check your bearings, nod once, and keep moving.",
    "Practical work, plainly done, with no need for applause.",
    "You sort the signal from the clutter and take what is useful.",
    "Your training turns guesswork into a short, tidy routine.",
    "You work with the calm speed of someone who has done this in the rain.",
    "A quiet bit of preparation pays off before the trouble even starts.",
    "You inspect the lay of the land and file the useful parts away.",
    "No grand gestures, just reliable craft doing what it says on the tin.",
    "You measure twice, act once, and leave the improvising to amateurs.",
    "The technique settles into place with dry, dependable accuracy.",
    "You read the room's habits and bend them slightly in your favor.",
    "A clean bit of fieldwork that keeps the rest of the day civilized.",
    "You follow the craft step by step and get an honest result.",
    "Experience does the heavy lifting while your hands stay steady.",
    "You finish the task neatly and keep your boots dry.",
    "Another small edge earned the boring, reliable way.",
)


def pick_flavor(pool, rng=None):
    return (rng or random).choice(pool)


def _sk(desc, style="strike", power=1.5, aliases=None, max_pct=100, **extra):
    d = {
        "kind": "skill",
        "origin": "main",
        "style": style,
        "desc": desc,
        "aliases": list(aliases or []),
        "max_pct": max_pct,
    }
    if style in ("strike", "aoe", "trap"):
        d["power"] = power
    d.update(extra)
    return d


def _sp(desc, cost, style="attack", low=10, high=16, chant="arcanum veritas",
        flourish="Arcane power gathers around your hands!", element="", aliases=None,
        max_pct=100, **extra):
    d = {
        "kind": "spell",
        "origin": "main",
        "style": style,
        "cost": cost,
        "low": low,
        "high": high,
        "chant": chant,
        "flourish": flourish,
        "element": element,
        "desc": desc,
        "aliases": list(aliases or []),
        "max_pct": max_pct,
    }
    d.update(extra)
    return d


# ------------------------------------------------------------------ New abilities catalogue
NEW_ABILITIES = {
    # === IRONBOUND ===
    "shield bash": _sk("Drive your shield boss into a foe for a bruising stagger.", "strike", 1.40, ["bash"]),
    "fevered strength": _sk("Draw on battle-heated sinew to shrug off wounds and steady your grip.", "buff", aliases=["fevered"]),
    "charge": _sk("Close the gap in a heavy rush that hits like a falling beam.", "strike", 1.75),
    "cry of the defender": _sk("Bellow a steadfast challenge that hardens your guard against blows.", "ward", aliases=["defender cry"]),
    "bladed fury": _sk("Unleash a twin-arc flurry of steel that punishes open guards.", "strike", 1.90, ["bfury"]),
    "berserker stance": _sk("Surrender to disciplined battle fury to rally your stamina.", "buff", aliases=["berserk"]),
    "hamstring": _sk("Cut low behind the knee to hobble a dangerous foe.", "strike", 2.00),
    "biofeedback": _sk("Master your pulse and breathing to knit bruising mid-campaign.", "buff"),
    "iron bulwark": _sk("Lock shield and shoulder into an unyielding wall of steel.", "ward", aliases=["bulwark"]),
    "champion trance": _sk("Enter the cold clarity of veteran warlords to restore your vigor.", "buff", aliases=["trance"]),
    "deathblow": _sk("Commit every ounce of weight and steel to a single finishing strike.", "strike", 2.25, ["db"]),

    # === ASHEN FIST ===
    "flying kick": _sk("Launch off your back foot with a snapping high kick.", "strike", 1.40, ["fkick"]),
    "bouncing toad": _sk("Drop into a springy, unpredictable crouch that turns aside hits.", "ward", aliases=["toad"]),
    "dragon tail sweep": _sk("Whip a low spinning leg sweep across every foe in reach.", "aoe", 1.50, ["tail sweep"]),
    "chi of yin": _sk("Draw quiet inner balance around yourself to soften incoming blows.", "ward", aliases=["yin"]),
    "focus chi": _sk("Gather disciplined chi to mend bruised ribs and steady your stance.", "buff", aliases=["fchi"]),
    "fists of elements": _sk("Strike with knuckles charged by wind, stone, and ember.", "strike", 1.95, ["elemental fists"]),
    "crane strike": _sk("Snap a precision fingertip blow straight into a nerve cluster.", "strike", 2.00, ["crane"]),
    "stone body": _sk("Harden your frame through breath control until blows glance off.", "ward"),
    "hundred palms": _sk("Blur your hands into a relentless barrage across every enemy here.", "aoe", 1.70, ["hpalms"]),
    "dragon possession": _sk("Channel the fierce spirit of the dragon to renew body and breath.", "buff", aliases=["dragon"]),
    "fists of legend": _sk("Deliver the master form of the Ashen Fist in one shattering blow.", "strike", 2.25, ["legend"]),

    # === SHARED NATURE / CASTER SPELLS (IoM Wildchild) ===
    "barkskin": _sp("Harden your skin into rough oak bark that turns aside blows.", 7, "ward", 0, 0,
                    "cortex quercus", "Rough pale bark ripples across your forearms!", "earth", ["bark"]),
    "spirit wind": _sp("Call a biting gale of forest spirits across every foe, indoors or out.", 11, "aoe", 12, 18,
                       "ventus spiritus", "A cold woodland gale howls through the room!", "air", ["swind"]),
    "rock rain": _sp("Summon a pelting hail of stone from the open sky. Works outdoors only.", 13, "aoe", 15, 22,
                     "imber lapidum", "Heavy stones rattle down from the open sky!", "earth", ["rrain"],
                     outdoors_only=True),
    "magic dart": _sp("Fire a crisp needle of raw arcane force at a single foe.", 6, "attack", 9, 15,
                      "sagitta arcana", "A sharp dart of blue force snaps from your fingertips!", "arcane", ["mdart"]),
    "magic blast": _sp("Hurl a concentrated sphere of arcane force at a foe.", 10, "attack", 15, 22,
                       "vis arcana", "A bright sphere of force detonates against your target!", "arcane", ["mblast"]),
    "armor of faith": _sp("Wrap yourself in quiet holy conviction that dulls incoming strikes.", 7, "ward", 0, 0,
                          "lorica fidei", "A pale mantle of conviction settles over your shoulders!", "holy", ["aof"]),
    "arrow of light": _sp("Loose a bright shaft of condensed sunlight at an enemy.", 9, "attack", 12, 18,
                          "sagitta lucis", "A clean shaft of white light streaks toward your foe!", "holy", ["aol"]),
    "hand of balance": _sp("Bring down an impartial judgment of light and weight upon a foe.", 11, "attack", 15, 23,
                           "manus librae", "An unseen weight of pale light presses down!", "holy", ["hob"]),
    "harm body": _sp("Wither flesh and sinew with a cold necromantic touch.", 8, "attack", 11, 17,
                     "tabes carnis", "A gray chill spreads from your fingers!", "necrotic", ["harm"]),
    "mind sponge": _sp("Layer your mind with absorbent stillness that softens attacks.", 8, "ward", 0, 0,
                       "spongia mentis", "A hush settles around your temples!", "psychic", ["msponge"]),
    "mana drain": _sp("Siphon vital arcane spark from a foe to mend your own strength.", 10, "drain", 14, 21,
                      "hauri vim", "Pale threads of stolen spark reel back to your palm!", "necrotic", ["mdrain"]),
    "aura of healing": _sp("Wrap yourself in a warm golden glow that knits deep wounds.", 11, "heal", 20, 30,
                           "aura sanitatis", "Warm golden light washes over your wounds!", "holy", ["aoh"]),
    "consecrate ground": _sp("Sanctify the floor beneath your feet, searing every hostile foe here.", 14, "aoe", 17, 25,
                             "terra sancta", "Bright sigils flare across the ground!", "holy", ["cground"]),

    # === SYLVAN WARDEN ===
    "drumming limbs": _sk("Rain rapid staff or blade blows like branches in a storm.", "strike", 1.50, ["drumming"]),
    "venom infusion": _sp("Coat your strike in bitter woodland sap that burns on contact.", 9, "attack", 11, 17,
                          "venenum silvae", "Dark green sap hisses along your weapon!", "poison", ["venom"]),
    "balm of protection": _sp("Apply a pungent forest salve that closes cuts and steadies breath.", 8, "heal", 14, 22,
                              "unguentum viride", "The sharp scent of crushed pine resin fills the air!", "earth", ["balm"]),
    "inner walls": _sp("Raise quiet rings of heartwood resolve around your body.", 10, "ward", 0, 0,
                       "muri interni", "The steady strength of old timber braces your stance!", "earth", ["iwalls"]),
    "call wolf": _sp("Summon a phantom timber wolf to lunge at your target.", 11, "attack", 16, 24,
                     "voca lupum", "A gray timber wolf leaps from the brush!", "earth", ["wolf"]),
    "infuse strength": _sk("Draw sap-strong endurance from the wilds to mend and rally.", "buff", aliases=["istrength"]),
    "thorn lash": _sk("Whip a barbed woodland arc straight through a foe's guard.", "strike", 2.00, ["tlash"]),
    "call bear": _sp("Summon a spectral hill bear to slam your enemy.", 14, "attack", 19, 27,
                     "voca ursum", "A massive spirit bear rears and swipes!", "earth", ["bear"]),
    "magical growth": _sp("Coax living greenery to stitch wounds and restore vitality.", 12, "heal", 22, 32,
                          "cresce vita", "Fresh green shoots uncurl briefly as your wounds close!", "earth", ["mgrowth"]),
    "wrath of the canopy": _sp("Unleash tearing branches and storm wind across every foe here.", 16, "aoe", 20, 29,
                               "ira silvae", "The canopy answers with a crushing storm of timber and wind!", "earth", ["canopy"]),

    # === STORMBINDER ===
    "air shield": _sp("Spin a tight cyclone of rushing air around yourself to turn blows.", 9, "ward", 0, 0,
                      "scutum aeris", "A whistling wall of wind curls around your cloak!", "air", ["ashield"]),
    "flame blade": _sp("Ignite a roaring tongue of fire and cleave straight through a foe.", 11, "attack", 16, 24,
                       "gladius ignis", "A bright blade of white-hot flame erupts from your hand!", "fire", ["fblade"]),
    "body of fire": _sp("Sheathe your form in living cinder that scorches incoming blows.", 11, "ward", 0, 0,
                        "corpus ignis", "Heat shimmer and bright embers veil your form!", "fire", ["bof"]),
    "black mist": _sp("Roll a choking bank of acrid storm fog across every foe here.", 14, "aoe", 17, 25,
                      "nebula nigra", "Heavy black mist pours across the floor!", "acid", ["bmist"]),
    "body of earth": _sp("Turn your stance heavy and unyielding as basalt.", 12, "ward", 0, 0,
                         "corpus terrae", "A gray sheen of stone steadies your limbs!", "earth", ["boe"]),
    "chain elemental bolts": _sp("Arc fire, frost, and lightning between every enemy in the room.", 16, "aoe", 19, 27,
                                 "catena elementorum", "Tri-colored bolts leap wildly from foe to foe!", "lightning", ["cbolts"]),
    "body of air": _sp("Lighten your frame with swift gale currents to rally your vigor.", 10, "buff", 0, 0,
                       "corpus aeris", "Cool wind lifts the weight from your shoulders!", "air", ["boa"]),
    "cataclysm": _sp("Collapse sky, fire, and thunder onto every enemy in the room.", 18, "aoe", 22, 31,
                     "ruina caeli", "Thunder cracks and sheets of flame engulf the chamber!", "fire", ["cata"]),

    # === GROVEKEEPER ===
    "gaian touch": _sp("Draw deep warmth from the earth to mend heavy wounds.", 11, "heal", 20, 30,
                       "tactus gaiae", "Warmth rises through your boots and knits your flesh!", "earth", ["gaian"]),
    "gem blast": _sp("Shatter a crystal shard into a razor-sharp volley at one foe.", 13, "attack", 18, 26,
                     "fragor gemmae", "Glittering shards of quartz tear toward your target!", "earth", ["gblast"]),
    "drain soil energy": _sp("Pull life from foe and loam alike to restore your own health.", 12, "drain", 15, 22,
                             "hauri humum", "Dark roots of mist draw vigor back into your hands!", "earth", ["dsoil"]),
    "spirit blessing": _sp("Call an ancient grove spirit to shield you from harm.", 12, "ward", 0, 0,
                           "benedictio spiritus", "A calm woodland aura settles over your shoulders!", "earth", ["sbless"]),
    "call dryad": _sp("Summon a grove dryad's song to restore deep vitality.", 14, "heal", 26, 38,
                      "voca dryadem", "A soft woodland hymn mends your battered frame!", "earth", ["dryad"]),
    "worldroot quake": _sp("Heave ancient roots through the floor under every enemy here.", 18, "aoe", 22, 30,
                           "motus radicis", "The ground buckles as iron-hard roots burst upward!", "earth", ["quake"]),

    # === SHAPESHIFTER ===
    "wolf pounce": _sk("Spring low and fast to tear at a foe's flank.", "strike", 1.40, ["pounce"]),
    "thick hide": _sk("Shift your skin into tough, scar-proof pelt.", "ward", aliases=["hide"]),
    "blood scent": _sk("Catch the iron tang of battle and rally your feral stamina.", "buff", aliases=["scent"]),
    "razor talons": _sk("Extend curved predator claws for a vicious raking slash.", "strike", 1.80, ["talons"]),
    "caustic cyclone": _sp("Whip an acidic vortex of venom and wind around every foe here.", 13, "aoe", 15, 23,
                           "turbo veneni", "A hissing funnel of green mist spins across the room!", "acid", ["cyclone"]),
    "bear maul": _sk("Shift weight into heavy ursine paws for a bone-rattling slam.", "strike", 2.05, ["maul"]),
    "serpent coil": _sk("Flow like a striking viper to slip past incoming blows.", "ward", aliases=["coil"]),
    "alpha frenzy": _sk("Let the pack-leader howl surge through your veins.", "buff", aliases=["frenzy"]),
    "wyvern rend": _sp("Lash your target with spectral wyvern talons and blistering venom.", 14, "attack", 23, 32,
                       "laceratio draconis", "Spectral wyvern talons tear across your foe in a spray of venom!", "acid", ["wyvern"]),
    "apex form": _sk("Unleash the full fury of the apex beast in one devastating strike.", "strike", 2.25, ["apex"]),

    # === ARCANE EVOKER ===
    "acidic spray": _sp("Fan a stinging sheet of alchemical acid across every enemy here.", 11, "aoe", 11, 17,
                        "imber acidi", "Hissing droplets of green acid fan across the room!", "acid", ["aspray"]),
    "cone of cold": _sp("Breathe a freezing wedge of winter across every foe in front of you.", 13, "aoe", 15, 23,
                        "conus frigoris", "A blinding cone of frost snaps through the air!", "cold", ["cone"]),
    "concussive force": _sp("Slam an invisible wall of pure kinetic force into one target.", 12, "attack", 17, 25,
                            "impulsus purus", "The air cracks like a whip against your target!", "arcane", ["cforce"]),
    "corrosive cloud": _sp("Fill the room with blistering vapors that eat through armor.", 15, "aoe", 18, 26,
                           "nubes edax", "Yellow-green fumes billow across every foe here!", "acid", ["ccloud"]),
    "channel energy": _sp("Draw ambient void-spark inward to steady your frame.", 8, "buff", 0, 0,
                          "ductus vis", "Crisp arcane current hums along your collarbones!", "arcane", ["channel"]),
    "dissolving spray": _sp("Blast a concentrated torrent of solvent arcana across the room.", 16, "aoe", 20, 28,
                            "torrens solventis", "A searing wash of pale acid sweeps the chamber!", "acid", ["dspray"]),
    "breath of magic": _sp("Wrap yourself in a shimmering veil of raw evocation.", 12, "ward", 0, 0,
                           "halitus magiae", "Bright arcane dust orbits you in a tight shield!", "arcane", ["bmagic"]),
    "void disintegration": _sp("Unravel a target's edges with a searing beam of pure void.", 18, "attack", 24, 34,
                               "dissolve omnia", "A thin white-violet lance scorches straight through the air!", "arcane", ["disintegrate"]),

    # === COSMOLOGIST ===
    "lunar spark": _sp("Snap a silver mote of moonlight at a single foe.", 6, "attack", 9, 14,
                       "scintilla lunae", "A pale silver mote darts across the room!", "arcane", ["lspark"]),
    "tidal pull": _sp("Tug at a foe's lifeblood with the cold gravity of the moon.", 9, "drain", 10, 15,
                      "trahere aestum", "A cold lunar tug drains your target's strength!", "cold", ["tidal"]),
    "zenith flare": _sp("Focus high-noon radiance into a blinding bolt.", 10, "attack", 13, 19,
                        "fulgor zenith", "A sharp flare of noon light strikes home!", "fire", ["zenith"]),
    "astral veil": _sp("Cloak yourself in starlit distance that confuses incoming blows.", 9, "ward", 0, 0,
                       "velum astrale", "Faint starlight blurs your outline!", "arcane", ["aveil"]),
    "gravity well": _sp("Fold a heavy pocket of weight over every enemy in the room.", 12, "aoe", 14, 20,
                        "puteus gravitatis", "The air groans as sudden weight slams downward!", "arcane", ["gwell"]),
    "solar lance": _sp("Hurl a spear of concentrated solar fire at a single target.", 12, "attack", 17, 25,
                       "hasta solis", "A white-gold spear of light sears the air!", "fire", ["slance"]),
    "eclipse ward": _sp("Interpose a dark lunar ring between yourself and danger.", 11, "ward", 0, 0,
                        "scutum eclipsis", "A ring of silver-rimmed shadow orbits you!", "arcane", ["eward"]),
    "comet strike": _sp("Call down a freezing shard of wandering star-ice on one foe.", 14, "attack", 20, 28,
                        "lapsus cometae", "An icy blue streak slams down from above!", "cold", ["comet"]),
    "celestial harmony": _sp("Align your breath with the turning spheres to rally your vigor.", 9, "buff", 0, 0,
                             "harmonia caeli", "A quiet chime steadies your pulse!", "arcane", ["harmony"]),
    "nebula rift": _sp("Tear open a glowing cloud of star-dust across every foe here.", 16, "aoe", 19, 27,
                       "rima nebulae", "Swirling violet star-dust engulfs the room!", "arcane", ["nebula"]),
    "void horizon": _sp("Draw warmth and breath from a foe into the cold between stars.", 15, "drain", 18, 26,
                        "terminus vacui", "A pale ring of void siphons your target's heat!", "void", ["horizon"]),
    "supernova": _sp("Detonate a miniature dying star across every enemy in the room.", 18, "aoe", 23, 32,
                     "stella moriens", "Blinding solar fire blooms across the entire chamber!", "fire", ["nova"]),

    # === AEGISWEAVER ===
    "aegis pulse": _sp("Snap a kinetic ward-ripple outward into a single enemy.", 7, "attack", 10, 15,
                       "pulsus aegidis", "A crisp ring of runic force strikes your foe!", "arcane", ["apulse"]),
    "greater physical shield": _sp("Weave a thick layered ward against steel and claw.", 9, "ward", 0, 0,
                                   "scutum maius", "Interlocking translucent plates lock around you!", "arcane", ["gps"]),
    "spellbreaker": _sp("Shatter a target's focus with a jarring abjuration bolt.", 10, "attack", 13, 20,
                        "frange magiam", "A resonant chime cracks against your enemy!", "arcane", ["sbreaker"]),
    "iron will": _sp("Brace your mind against stuns, fear, and fatigue.", 8, "buff", 0, 0,
                     "voluntas ferrea", "Your jaw sets with cold, unshakable resolve!", "arcane", ["iwill"]),
    "magical void": _sp("Collapse ambient magic into a crushing vacuum across every foe here.", 13, "aoe", 15, 22,
                        "vacuum magicum", "Sound vanishes for a heartbeat as force implodes!", "void", ["mvoid"]),
    "bastion of runes": _sp("Anchor rotating glyph-shields around yourself.", 12, "ward", 0, 0,
                            "arx runarum", "Bright geometric glyphs wheel slowly around your ribs!", "arcane", ["bastion"]),
    "nullify bolt": _sp("Drive a heavy anti-magic lance straight through a foe.", 13, "attack", 19, 27,
                        "telum nullum", "A stark white bolt cuts cleanly through the air!", "arcane", ["nullify"]),
    "prismatic dome": _sp("Raise a multi-faceted crystal barrier around yourself.", 13, "ward", 0, 0,
                          "tholus prismaticus", "Seven-hued panes of light form a quiet dome!", "arcane", ["pdome"]),
    "arcane backlash": _sp("Turn stored ward tension outward across every enemy here.", 15, "aoe", 19, 27,
                           "ictus reflexus", "Stored runic tension snaps outward in a bright shockwave!", "arcane", ["backlash"]),
    "sanctum of stillness": _sp("Step into a pocket of absolute calm to steady your body.", 10, "buff", 0, 0,
                                "sanctum quietis", "A hushed ring of pale light restores your composure!", "arcane", ["stillness"]),
    "absolute aegis": _sp("Detonate a masterwork ward-lattice across every foe in the room.", 18, "aoe", 22, 31,
                          "aegis absoluta", "A cathedral of bright runes expands and shatters outward!", "arcane", ["aaegis"]),

    # === PALADIN ===
    "smite": _sk("Channel righteous weight into a single crushing weapon strike.", "strike", 1.45),
    "lay on hands": _sp("Press your gauntlet to your wounds and mend them with holy warmth.", 8, "heal", 14, 22,
                        "manus sanans", "Warm pale gold light flows from your palms!", "holy", ["loh"]),
    "consecrate weapon": _sk("Bless your steel with a brisk oath, rallying your battle strength.", "buff", aliases=["cweapon"]),
    "shield of dawn": _sk("Raise an unyielding paladin guard that blunts incoming fury.", "ward", aliases=["sdawn"]),
    "crusader strike": _sk("Drive forward with a disciplined two-handed holy blow.", "strike", 1.80, ["crusader"]),
    "oathbound charge": _sk("Thunder into your foe behind a wall of sworn steel.", "strike", 1.95, ["ocharge"]),
    "consecrate shield": _sk("Inscribe a swift ward upon your guard to turn aside heavy hits.", "ward", aliases=["cshield"]),
    "righteous cleave": _sk("Sweep blessed steel in a wide arc through every foe here.", "aoe", 1.70, ["rcleave"]),
    "avatar regeneration": _sp("Call down an avatar's steady grace to restore deep wounds.", 14, "heal", 26, 38,
                               "gratia avatari", "Your pulse quickens as bright grace closes your wounds!", "holy", ["aregen"]),
    "judgment of the sun": _sp("Bring down the full weight of your vow in one searing pillar of sunlight.", 15, "attack", 23, 32,
                               "iudicium solis", "A blazing pillar of noon light crashes down upon your foe!", "holy", ["sunjudgment"]),

    # === DAWNWEAVER ===
    "cure light wounds": _sp("Soothe cuts and bruises with a crisp prayer of mending.", 6, "heal", 12, 18,
                             "sana vulnera", "Soft white light knits your scrapes!", "holy", ["clw"]),
    "minor refresh": _sp("Lift weariness from your limbs with a brief blessing.", 5, "buff", 0, 0,
                         "refice leviter", "A cool breeze of clarity eases your tired shoulders!", "holy", ["mrefresh"]),
    "major refresh": _sp("Wash away deep campaign fatigue with a bright benediction.", 9, "buff", 0, 0,
                         "refice plene", "Bright vigor flows back through your arms!", "holy", ["majrefresh"]),
    "solar flare": _sp("Call down a blinding column of noon fire on one enemy.", 14, "attack", 20, 28,
                       "flamma solis", "A searing pillar of white-gold light drops from above!", "holy", ["sflare"]),
    "chant of the high priest": _sp("Intone a resonant cathedral ward that turns aside blows.", 13, "ward", 0, 0,
                                    "cantus summus", "A deep, steady chorus settles around you like armor!", "holy", ["highpriest"]),
    "prayer for mankind": _sp("Speak a sweeping blessing that restores heavy vitality.", 15, "heal", 28, 40,
                              "prex generis", "A warm wave of dawn light steadies your breath and wounds!", "holy", ["pfm"]),
    "dawn reckoning": _sp("Unleash the full glare of sunrise across every hostile foe here.", 18, "aoe", 22, 31,
                          "iudicium aurorae", "Blinding morning light sweeps across the entire room!", "holy", ["reckoning"]),

    # === OSSUARY ===
    "energy field": _sp("Raise a crackling shroud of dark static around your robes.", 9, "ward", 0, 0,
                        "campus umbrae", "Pale violet static hums around your cloak!", "necrotic", ["efield"]),
    "mind blast": _sp("Slam a cold psychic spike straight into an enemy's skull.", 12, "attack", 17, 25,
                      "ictus mentis", "A sharp crack of cold thought hits your target!", "psychic", ["mblast2"]),
    "corpse explosion": _sp("Detonate necrotic pressure across every enemy in the room.", 15, "aoe", 18, 27,
                            "ruptura mortis", "A grim shockwave of bone-chill force tears through the room!", "necrotic", ["cexp"]),
    "mind surge": _sp("Flood your nerves with cold necromantic focus.", 9, "buff", 0, 0,
                      "undae mentis", "Cold clarity snaps through your veins!", "necrotic", ["msurge"]),
    "soul harvest": _sp("Reap a deep draught of vitality from a living foe.", 21, "drain", 18, 26,
                        "messis animae", "Pale mist spirals from your target into your palm!", "necrotic", ["sharvest"]),
    "death rites": _sp("Bind grave-ward sigils over your chest to blunt incoming blows.", 13, "ward", 0, 0,
                       "ritus mortis", "Cold ash-gray runes settle across your shoulders!", "necrotic", ["drites"]),
    "plague of the crypt": _sp("Release a rolling wave of tomb-chill across every foe here.", 18, "aoe", 22, 32,
                               "pestis cryptae", "A suffocating tide of grave-fog swallows the room!", "necrotic", ["plague"]),

    # === INQUISITOR OF DUSK ===
    "scourge of dusk": _sp("Lash a foe with a stinging ribbon of twilight fire.", 9, "attack", 12, 18,
                           "flagellum vesperis", "A dark crimson ribbon snaps through the air!", "shadow", ["scourge"]),
    "blood oath": _sp("Seal a grim vow to steel your body against pain.", 7, "buff", 0, 0,
                      "iuramentum sanguinis", "A dark pulse steadies your hands!", "shadow", ["boath"]),
    "censure": _sp("Pronounce a crushing dusk verdict upon a single enemy.", 12, "attack", 17, 25,
                   "censura noctis", "Heavy shadow slams down on your target!", "shadow", ["cens"]),
    "shroud of penance": _sp("Wrap yourself in iron-gray dusk that softens every blow.", 11, "ward", 0, 0,
                             "velum poenae", "A sober cloak of twilight hardens around you!", "shadow", ["penance"]),
    "crimson sentence": _sp("Exact a bitter blood toll that heals you as it wounds.", 14, "drain", 17, 25,
                            "sententia rubra", "A dark crimson thread draws life back to you!", "necrotic", ["csentence"]),
    "inquisition wave": _sp("Sweep a ring of condemning dusk fire through every foe here.", 15, "aoe", 18, 26,
                            "unda inquisitionis", "A ring of somber ember rolls across the floor!", "shadow", ["iwave"]),
    "dark absolution": _sp("Mend your wounds through austere twilight discipline.", 13, "heal", 24, 34,
                           "absolutio noctis", "Cool twilight closes your cuts without fuss!", "shadow", ["absolution"]),
    "unravelling verdict": _sp("Tear apart a target's defenses with a stark dusk lance.", 16, "attack", 21, 30,
                               "verdictum finis", "A razor shaft of dusk light pierces your foe!", "shadow", ["verdict"]),
    "eclipse of judgment": _sp("Drop the full weight of twilight over every enemy in the room.", 18, "aoe", 23, 32,
                               "eclipsis iudicii", "The light dims as dark fire engulfs every foe here!", "shadow", ["ejudgment"]),

    # === COVEN OF MIND ===
    "synaptic jolt": _sp("Snap a brisk static jolt across a target's nerves.", 7, "attack", 10, 15,
                         "ictus nervi", "A crisp spark leaps invisibly into your foe!", "psychic", ["sjolt"]),
    "augment": _sp("Sharpen muscle and nerve through focused telekinetic discipline.", 7, "buff", 0, 0,
                   "auge corpus", "Your focus tightens and your posture straightens!", "psychic", ["aug"]),
    "cytokinesis": _sp("Coax damaged tissue to knit itself through calm psychic will.", 9, "heal", 16, 24,
                       "divide cellam", "A quiet hum runs beneath your skin as cuts close!", "psychic", ["cyto"]),
    "dream of anticipation": _sp("Read incoming blows half a heartbeat before they land.", 11, "ward", 0, 0,
                                 "somnium praesagii", "The room slows slightly as your guard aligns!", "psychic", ["anticipation"]),
    "mind shatter": _sp("Crack a foe's focus with a jarring psychic detonation.", 12, "attack", 17, 25,
                        "frange mentem", "A silent shockwave rattles your target!", "psychic", ["mshatter"]),
    "dream of delaeus": _sp("Drag a foe's waking mind into a punishing nightmare.", 14, "attack", 19, 27,
                            "somnium delaei", "Your target staggers under an unseen waking dream!", "psychic", ["delaeus"]),
    "ethereal siphon": _sp("Draw calm psychic vigor from an enemy's panic.", 13, "drain", 16, 24,
                           "hauri aetherem", "Cool silver threads reel back from your foe!", "psychic", ["esiphon"]),
    "psionic storm": _sp("Unleash a shrieking tempest of raw thought across every foe here.", 16, "aoe", 19, 28,
                         "procella mentis", "The air hums violently as psychic force sweeps the room!", "psychic", ["pstorm"]),
    "astral focus": _sp("Align your inner eye to steady mind and body.", 10, "buff", 0, 0,
                        "acies astralis", "A cool, crystal clarity settles behind your eyes!", "psychic", ["afocus"]),
    "mental collapse": _sp("Crush a single target's mind beneath unbearable psychic pressure.", 18, "attack", 24, 34,
                           "ruina mentis", "A brutal spike of silence slams into your target!", "psychic", ["mcollapse"]),

    # === GILDED TROUPE ===
    "vaulting strike": _sk("Spring forward in a clean acrobatic arc and cut on the landing.", "strike", 1.40, ["vault"]),
    "eye of the beholder": _sp("Perform a brisk theatrical flourish that steadies your nerve.", 6, "buff", 0, 0,
                               "oculus spectantis", "You cut a crisp little jig and catch your breath!", "arcane", ["beholder"]),
    "allegory of athol": _sp("Deliver a stinging verse of bardic resonance at one enemy.", 9, "attack", 12, 18,
                             "allegoria atholi", "A resonant chord snaps sharply against your foe!", "arcane", ["allegory"]),
    "riposte flourish": _sk("Turn a flashy feint into a deep, accurate counter-slash.", "strike", 1.80, ["riposte"]),
    "epic of aurvex": _sp("Chant a heroic stanza that turns aside incoming blows.", 10, "ward", 0, 0,
                          "carmen aurvexi", "A bright cadence wraps around your stance!", "arcane", ["aurvex"]),
    "tumbling slash": _sk("Cartwheel through the fray, nicking every foe in reach.", "aoe", 1.55, ["tumble"]),
    "glory of kreativ": _sp("Sing a soaring refrain that knits battered flesh.", 10, "heal", 18, 28,
                            "gloria kreativi", "A clear, steady melody eases your wounds!", "arcane", ["kreativ"]),
    "epic of endowment": _sp("Recite a triumphant verse that restores battle vigor.", 9, "buff", 0, 0,
                             "carmen doni", "A proud refrain puts steel back in your step!", "arcane", ["endowment"]),
    "blade pirouette": _sk("Spin cleanly inside a foe's reach for a wicked precision cut.", "strike", 2.05, ["pirouette"]),
    "encore ballad": _sp("Strike up a defiant rhythm that shields you from harm.", 12, "ward", 0, 0,
                         "carmen iterum", "A brisk tempo keeps incoming blows off-beat!", "arcane", ["encore"]),
    "curtain call": _sk("Sweep steel in a wide theatrical arc across every enemy here.", "aoe", 1.75, ["curtain"]),
    "grand finale": _sp("Unleash a thunderous chord of arcane brilliance across the room.", 17, "aoe", 22, 31,
                        "finis magnus", "A deafening crescendo of bright sparks engulfs every foe!", "arcane", ["finale"]),

    # === NIGHTBLADE ===
    "quick slash": _sk("Flick a fast, economical blade across an open rib.", "strike", 1.40, ["qslash"]),
    "fluttering wall": _sk("Weave cloak and daggers into a deceptive defensive blur.", "ward", aliases=["fwall"]),
    "hamstring cut": _sk("Slice low across the tendon to slow a dangerous mark.", "strike", 1.80, ["hcut"]),
    "limber up": _sk("Stretch shoulders and wrists to shake off battle strain.", "buff", aliases=["limber"]),
    "awaken shadow": _sk("Pull room shadows tight around your cloak to turn aside hits.", "ward", aliases=["ashadow"]),
    "artery slash": _sk("Aim a cold, surgical cut at a vital vessel.", "strike", 1.95, ["artery"]),
    "shaded ally": _sk("Lean on shadow-craft to steady your pulse and focus.", "buff", aliases=["sally"]),
    "eviscerate": _sk("Drive twin edges deep for a ruthless close-quarters finish.", "strike", 2.05, ["evis"]),
    "smoke screen": _sk("Pop a pocket of fine ash to blind incoming swings.", "ward", aliases=["smoke"]),
    "blade vortex": _sk("Spin through the room in a tight ring of steel.", "aoe", 1.75, ["bvortex"]),
    "shadow execution": _sk("Step out of the dimness for a lethal masterwork finisher.", "strike", 2.25, ["execute"]),

    # === FREESTANDING ADDITIONS ===
    "wayfarer stride": _sk("Pace your breathing and footsteps to recover stamina on the road.", "buff", aliases=["stride"]),
    "heavy weight": _sp("Load a foe's boots with sudden planar gravity.", 9, "attack", 11, 17,
                        "pondus grave", "Invisible weight drags heavily at your target!", "arcane", ["hweight"]),
    "party heavy weight": _sp("Press sudden planar gravity onto every enemy in the room.", 14, "aoe", 15, 22,
                              "pondus omnium", "Heavy planar pressure slams down across the room!", "arcane", ["phweight"]),
}


# ------------------------------------------------------------------ Curated Level 1 to 20 maps
# Every main guild has at least 1 real ability at EVERY level 1 through 20.
GUILD_LEVEL_PLANS = {
    "Ironbound": {
        "attack": 1, "parry": 2, "cleave": 3, "shield bash": 4, "iron stance": 5,
        "sunder blow": 6, "war cry": 7, "fevered strength": 8, "shield wall": 9, "blade dance": 10,
        "charge": 11, "cry of the defender": 12, "bladed fury": 13, "berserker stance": 14, "steel tempest": 15,
        "hamstring": 16, "biofeedback": 17, "iron bulwark": 18, "champion trance": 19, "deathblow": 20,
    },
    "Ashen Fist": {
        "attack": 1, "dodge": 2, "unarmed strike": 3, "flying kick": 3, "focus breath": 4, "tiger claw": 5,
        "whirlwind": 6, "iron palm": 7, "inner calm": 8, "bouncing toad": 9, "wyrm palm": 10,
        "dragon tail sweep": 11, "chi of yin": 12, "focus chi": 13, "fists of elements": 14, "shockwave palm": 15,
        "crane strike": 16, "stone body": 17, "hundred palms": 18, "dragon possession": 19, "fists of legend": 20,
    },
    "Sylvan Warden": {
        "attack": 1, "willow roots": 1, "dodge": 2, "barkskin": 3, "whirling boughs": 4,
        "drumming limbs": 5, "ember infusion": 6, "venom infusion": 7, "storm infusion": 8, "balm of protection": 9,
        "pathfinder": 10, "spirit wind": 11, "inner walls": 12, "rock rain": 13, "call wolf": 14,
        "briar storm": 15, "infuse strength": 16, "thorn lash": 17, "call bear": 18, "magical growth": 19,
        "wrath of the canopy": 20,
    },
    "Stormbinder": {
        # Islands of Myth Elemental listed order (skill_order.md): light and darkness 1,
        # magic dart 2, ceremony 3, mind sponge 4, essence eye 5, spectral push 6,
        # magical economy 8, honor of the gods 9, magic blast 10, stone fist 11,
        # flame tongue 13, determine effectiveness 14, floating disc 15, cold flesh 16,
        # casting 17, stone rain 18, stun shield 20. Older HOLM spells keep their levels.
        "arcane light": 1, "darkness": 1, "magic dart": 2, "ceremony": 3, "mind sponge": 4,
        "essence eye": 5, "spectral push": 6, "magical economy": 8, "honor of the gods": 9,
        "magic blast": 10, "stone fist": 11, "flame tongue": 13, "determine effectiveness": 14,
        "floating disc": 15, "cold flesh": 16, "casting": 17, "stone rain": 18, "stun shield": 20,
        "spellcraft": 1, "fire wave": 1, "cinder armor": 3, "frost lance": 4,
        "magma boulder": 5, "mist shroud": 6, "chain tempest": 7, "lightning bolt": 8, "chain lightning": 9,
        "shocking grasp": 10, "air shield": 11, "quick chant": 12, "flame blade": 13, "body of fire": 14,
        "maelstrom": 15, "black mist": 16, "body of earth": 17, "chain elemental bolts": 18, "body of air": 19,
        "cataclysm": 20,
    },
    "Grovekeeper": {
        "mace mastery": 1, "minor heal": 1, "hurl boulder": 1, "earthen touch": 2, "call tempest": 3,
        "call lightning": 4, "stone skin": 5, "barkskin": 6, "wild harmony": 7, "thunderhead": 8,
        "squall": 9, "acid mist": 10, "spirit wind": 11, "quick chant": 12, "rock rain": 13,
        "gaian touch": 14, "earthshaker": 15, "gem blast": 16, "drain soil energy": 17, "spirit blessing": 18,
        "call dryad": 19, "worldroot quake": 20,
    },
    "Shapeshifter": {
        "attack": 1, "dodge": 2, "wolf pounce": 3, "feral claw": 4, "rending bite": 5,
        "thick hide": 6, "beast shift": 7, "caustic gale": 8, "blood scent": 9, "predator instinct": 10,
        "razor talons": 11, "rock rain": 12, "caustic cyclone": 13, "spirit wind": 14, "primal roar": 15,
        "bear maul": 16, "serpent coil": 17, "alpha frenzy": 18, "wyvern rend": 19, "apex form": 20,
    },
    "Arcane Evoker": {
        # Islands of Myth Evoker listed order (skill_order.md): light and darkness 1,
        # magic dart 2, ceremony 3, mind sponge 4, essence eye 5, spectral push 6,
        # magical economy 8, honor of the gods 9, magic blast 10, fire dart 11,
        # determine effectiveness 13, ice dart 14, floating disc, casting and
        # evocation 16, magic wind 17, channel energy 19. Older HOLM spells keep
        # their levels, moved only where needed so the listed order holds.
        "arcane light": 1, "darkness": 1, "magic dart": 2, "ceremony": 3, "mind sponge": 4,
        "essence eye": 5, "spectral push": 6, "magical economy": 8, "honor of the gods": 9,
        "magic blast": 10, "fire dart": 11, "determine effectiveness": 13, "ice dart": 14,
        "floating disc": 16, "casting": 16, "evocation": 16, "magic wind": 17,
        "spellcraft": 1, "spark": 1, "fire wave": 2,
        "prismatic bolt": 5, "force lance": 6, "aether surge": 7, "acidic spray": 8, "lightning bolt": 9,
        "shocking grasp": 10, "magic blast": 10, "quick chant": 12, "cone of cold": 13, "concussive force": 14,
        "arcane nova": 15, "corrosive cloud": 16, "channel energy": 17, "dissolving spray": 18, "breath of magic": 19,
        "void disintegration": 20,
    },
    "Cosmologist": {
        "spellcraft": 1, "arcane light": 1, "starlight bolt": 1, "crimson tide": 2, "lunar spark": 3,
        "silver ward": 4, "tidal pull": 5, "moon scrying": 6, "zenith flare": 7, "starfall": 8,
        "astral veil": 9, "umbral eclipse": 10, "gravity well": 11, "quick chant": 12, "solar lance": 13,
        "eclipse ward": 14, "meteor shower": 15, "comet strike": 16, "celestial harmony": 17, "nebula rift": 18,
        "void horizon": 19, "supernova": 20,
    },
    "Aegisweaver": {
        "spellcraft": 1, "arcane light": 1, "disrupt arcana": 1, "warding veil": 2, "magic dart": 3,
        "aegis pulse": 4, "mirror barrier": 5, "greater physical shield": 6, "earthbind": 7, "spellbreaker": 8,
        "iron will": 9, "runic shield": 10, "magic blast": 11, "quick chant": 12, "magical void": 13,
        "bastion of runes": 14, "runic nova": 15, "nullify bolt": 16, "prismatic dome": 17, "arcane backlash": 18,
        "sanctum of stillness": 19, "absolute aegis": 20,
    },
    "Paladin": {
        "attack": 1, "sanctify": 1, "mace mastery": 2, "dawn judgment": 2, "smite": 3,
        "armor of faith": 4, "radiant ward": 5, "lay on hands": 6, "arrow of light": 7, "consecrate weapon": 8,
        "shield of dawn": 9, "parry": 10, "crusader strike": 11, "hand of balance": 12, "aura of healing": 13,
        "oathbound charge": 14, "consecrated wave": 15, "consecrate ground": 16, "consecrate shield": 17,
        "righteous cleave": 18, "avatar regeneration": 19, "judgment of the sun": 20,
    },
    "Dawnweaver": {
        "staff mastery": 1, "minor heal": 1, "dawn judgment": 1, "sanctify": 2, "cure light wounds": 3,
        "arcane light": 4, "arrow of light": 5, "sunlit mend": 6, "armor of faith": 7, "radiant ward": 8,
        "minor refresh": 9, "cleanse spirit": 10, "hand of balance": 11, "quick chant": 12, "aura of healing": 13,
        "consecrate ground": 14, "radiant burst": 15, "major refresh": 16, "solar flare": 17,
        "chant of the high priest": 18, "prayer for mankind": 19, "dawn reckoning": 20,
    },
    "Ossuary": {
        "spellcraft": 1, "spark": 1, "siphon life": 2, "magic dart": 3, "corpse burst": 4,
        "harm body": 5, "mind rend": 6, "mind sponge": 7, "bone ward": 8, "energy field": 9,
        "grave rites": 10, "magic blast": 11, "quick chant": 12, "mana drain": 13, "mind blast": 14,
        "bone storm": 15, "corpse explosion": 16, "mind surge": 17, "soul harvest": 18, "death rites": 19,
        "plague of the crypt": 20,
    },
    "Inquisitor of Dusk": {
        "mace mastery": 1, "sanctify": 1, "dusk brand": 1, "soul flay": 2, "arrow of light": 3,
        "harm body": 4, "blood tithe": 5, "scourge of dusk": 6, "anathema": 7, "blood oath": 8,
        "hand of balance": 9, "iron penance": 10, "mana drain": 11, "quick chant": 12, "censure": 13,
        "shroud of penance": 14, "dusk tempest": 15, "crimson sentence": 16, "inquisition wave": 17,
        "dark absolution": 18, "unravelling verdict": 19, "eclipse of judgment": 20,
    },
    "Coven of Mind": {
        "spellcraft": 1, "arcane light": 1, "mind lance": 1, "clairvoyance": 2, "magic dart": 3,
        "synaptic jolt": 4, "aetheric shield": 5, "augment": 6, "dream of titans": 7, "mind sponge": 8,
        "cytokinesis": 9, "diffuse magic": 10, "magic blast": 11, "quick chant": 12, "dream of anticipation": 13,
        "mind shatter": 14, "psychic wave": 15, "dream of delaeus": 16, "ethereal siphon": 17,
        "psionic storm": 18, "astral focus": 19, "mental collapse": 20,
    },
    "Gilded Troupe": {
        "attack": 1, "dodge": 2, "vaulting strike": 3, "troupe stance": 4, "warsong": 5,
        "eye of the beholder": 6, "hymn of clarity": 7, "glory ballad": 8, "allegory of athol": 9,
        "limber grace": 10, "riposte flourish": 11, "epic of aurvex": 12, "tumbling slash": 13,
        "glory of kreativ": 14, "dazzling crescendo": 15, "epic of endowment": 16, "blade pirouette": 17,
        "encore ballad": 18, "curtain call": 19, "grand finale": 20,
    },
    "Nightblade": {
        "attack": 1, "dodge": 2, "quick slash": 3, "backstab": 4, "shadowstep": 5,
        "flurry": 6, "venom coat": 7, "honed eye": 8, "fluttering wall": 9, "throat strike": 10,
        "hamstring cut": 11, "limber up": 12, "awaken shadow": 13, "artery slash": 14, "fan of knives": 15,
        "shaded ally": 16, "eviscerate": 17, "smoke screen": 18, "blade vortex": 19, "shadow execution": 20,
    },
    "Heathen": {
        "spellcraft": 1, "spark": 1, "siphon life": 2, "magic dart": 3, "corpse burst": 4,
        "harm body": 5, "mind rend": 6, "mind sponge": 7, "bone ward": 8, "energy field": 9,
        "grave rites": 10, "magic blast": 11, "quick chant": 12, "mana drain": 13, "mind blast": 14,
        "bone storm": 15, "corpse explosion": 16, "mind surge": 17, "soul harvest": 18, "death rites": 19,
        "plague of the crypt": 20,
    },
    "Wayfarer": {
        "attack": 1, "dodge": 2, "vaulting strike": 3, "troupe stance": 4, "warsong": 5,
        "eye of the beholder": 6, "hymn of clarity": 7, "glory ballad": 8, "allegory of athol": 9,
        "limber grace": 10, "riposte flourish": 11, "epic of aurvex": 12, "tumbling slash": 13,
        "glory of kreativ": 14, "dazzling crescendo": 15, "epic of endowment": 16, "blade pirouette": 17,
        "encore ballad": 18, "curtain call": 19, "grand finale": 20,
    },
    # Freestanding guilds
    "Travelers' Guild": {
        "light": 1, "find firewood": 1, "campfire": 1, "forage": 1,
        "herb gathering": 2, "cook": 3, "trail rations": 4, "track": 5,
        "camp lore": 6, "forced march": 7, "weather endurance": 8, "haggle": 9,
        "wayfarer stride": 10,
    },
    "Navigators' Guild": {
        "call beacon": 1, "navigation stone": 2, "shimmering portal": 3, "guild portal": 4,
        "summon": 5, "heavy weight": 6, "party summon": 7, "teleport": 8,
        "word of recall": 9, "read tidal rift": 10, "party heavy weight": 11, "quick chant": 12,
    },
    "Cartographers' Guild": {
        "survey": 1, "sketch map": 1, "detect secret doors": 2, "read terrain": 3,
        "sense shift": 4, "counter navigate": 5, "send scout": 7, "chart island": 8,
        "copy map": 9, "sell map": 10,
    },
    "Order of the Trap Assassin": {
        "attack": 1, "dodge": 1, "caltrops": 2, "tripwire": 3, "blade sentinel": 4,
        "wake of fire": 5, "lightning sentry": 6, "death sentry": 6, "cloak of shadows": 7,
        "burst of speed": 8, "remote trigger": 9, "disarm trap": 10,
    },
}


def register_into(guilds_mod):
    """Register all new abilities and attach them to guilds_mod registries."""
    for key, spec in NEW_ABILITIES.items():
        if key not in guilds_mod.ABILITIES:
            guilds_mod.ABILITIES[key] = dict(spec)
        if key not in guilds_mod.ALL_ABILITIES:
            guilds_mod.ALL_ABILITIES[key] = dict(spec)
        if key not in guilds_mod.ABILITY_ORDER:
            guilds_mod.ABILITY_ORDER.append(key)
        if key not in guilds_mod.ALL_ABILITY_ORDER:
            guilds_mod.ALL_ABILITY_ORDER.append(key)
        for al in spec.get("aliases", []):
            guilds_mod.ABILITY_ALIASES.setdefault(al.lower(), key)
        guilds_mod.ABILITY_ALIASES.setdefault(key.replace(" ", "_"), key)

    for gname, plan in GUILD_LEVEL_PLANS.items():
        gdata = guilds_mod.GUILDS.get(gname)
        if not gdata:
            continue
        skills = gdata.setdefault("skills", [])
        for ab in plan:
            if ab != "quick chant" and ab not in skills:
                skills.append(ab)
