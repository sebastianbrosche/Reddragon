"""HOLM Gnosis newbie area map: Jensid Land (rebuilt from the Islands of Myth layout).

Layout traced from the offline map archive
(reference/silvanthalas/maps/gossamer/yensidland.html): 36 rooms.
Exports AREA and MOBS in the schema used by world.gnosis.
All 29 previous room ids, quest rooms and monster definitions are kept.
"""
AREA = {'id': 'jensid_land',
 'name': 'Jensid Land',
 'short': 'Jensid Land',
 'aliases': ['jensid', 'jensid land', 'yensid', 'yensidland', 'yensid land', '1'],
 'level_band': '1-2',
 'blurb': 'Painted hedges, grinning cats, rogue brooms.',
 'entry': 'jl_gate',
 'rooms': [{'id': 'jl_hat_stall',
            'title': "Hatter's Hat Stall",
            'desc': 'A market stall stacked with top hats,\n'
                    'bonnets, and one helmet that does not\n'
                    'belong. Price tags hang from every\n'
                    'brim, each one reading SIX PENCE MORE\n'
                    'THAN YESTERDAY.',
            'exits': {'east': 'jl_checker_path', 'southwest': 'jl_ivory_gate'},
            'mobs': [],
            'peaceful': True},
           {'id': 'jl_checker_path',
            'title': 'Checkerboard Path',
            'desc': 'Black and white paving stones\n'
                    'alternate underfoot, and a few of them\n'
                    'are warm. A sign reads PLEASE DO NOT\n'
                    'MOVE THE PIECES, which suggests\n'
                    'somebody does.',
            'exits': {'west': 'jl_hat_stall', 'southeast': 'jl_paint_alcove'},
            'mobs': ['card_soldier_sprout', 'cheshire_kitten']},
           {'id': 'jl_iom_tulips',
            'title': 'Trumpeting Tulips',
            'desc': 'Tall tulips open and shut with a faint\n'
                    'brass blare. A gardener has hung\n'
                    'earplugs on a hook, but only the left\n'
                    'one of each pair remains.',
            'exits': {'east': 'jl_iom_orchard', 'southwest': 'jl_rose_arch'},
            'mobs': ['lantern_moth_imp', 'croquet_flamingo']},
           {'id': 'jl_iom_orchard',
            'title': 'Upside-Down Orchard',
            'desc': 'Trees grow with their roots in the air\n'
                    'and their branches planted firmly in\n'
                    'the grass. The apples fall upward,\n'
                    'which has ruined several picnics and\n'
                    'one perfectly good kite.',
            'exits': {'west': 'jl_iom_tulips', 'southeast': 'jl_iom_clocks'},
            'mobs': ['cheshire_kitten']},
           {'id': 'jl_ivory_gate',
            'title': 'Ivory Side Gate',
            'desc': 'A small ivory gate stands shut and\n'
                    'locked, its keyhole stuffed with rose\n'
                    'petals. Beyond it the lanes of Jensid\n'
                    'Land fade into painted fog.',
            'exits': {'south': 'jl_card_walk', 'northeast': 'jl_hat_stall'},
            'mobs': [],
            'peaceful': True},
           {'id': 'jl_paint_alcove',
            'title': 'Paintbrush Alcove',
            'desc': 'A painted nook off the spiral hedge,\n'
                    'crowded with paint pots, dripping\n'
                    'brushes, and a ladder nobody has\n'
                    'climbed in years. The wall here reads\n'
                    'MICKEY in wobbly red letters.',
            'exits': {'south': 'jl_spiral_hedge', 'northwest': 'jl_checker_path'},
            'mobs': ['card_soldier_sprout']},
           {'id': 'jl_rose_arch',
            'title': 'Rose Arch Walk',
            'desc': 'White roses climb a wrought iron arch,\n'
                    'and a bucket of red paint waits\n'
                    'beneath them with a brush still wet.\n'
                    'The roses look like they know what is\n'
                    'coming.',
            'exits': {'south': 'jl_north_lane', 'northeast': 'jl_iom_tulips'},
            'mobs': ['rose_sprite']},
           {'id': 'jl_iom_clocks',
            'title': 'Cuckoo Clock Garden',
            'desc': 'Wooden clocks hang from every branch,\n'
                    'each insisting on a different hour.\n'
                    'The cuckoos have formed a committee\n'
                    'and refuse to discuss it.',
            'exits': {'south': 'jl_iom_ribbons', 'northwest': 'jl_iom_orchard'},
            'mobs': ['painted_hare']},
           {'id': 'jl_card_walk',
            'title': 'Card Soldier Walk',
            'desc': 'A straight gravel walk lined with\n'
                    'clipped yews cut into the shapes of\n'
                    'playing card soldiers. Someone has\n'
                    'given every yew a frown, and the\n'
                    'frowns seem to follow you.',
            'exits': {'north': 'jl_ivory_gate', 'southeast': 'jl_gate'},
            'mobs': ['card_soldier_sprout']},
           {'id': 'jl_spiral_hedge',
            'title': 'Spiral Hedge Turn',
            'desc': 'The hedge curls like a snail shell\n'
                    'around a gravel bend. Fresh brush\n'
                    'strokes glisten on the leaves at\n'
                    'shoulder height.',
            'exits': {'north': 'jl_paint_alcove',
                      'east': 'jl_north_lane',
                      'southwest': 'jl_hedges'},
            'mobs': ['painted_hare', 'dormouse_footman']},
           {'id': 'jl_north_lane',
            'title': 'North Hedge Lane',
            'desc': 'The lane bends twice for no reason a\n'
                    'gardener would admit. Red paint has\n'
                    'run down the hedge in long streaks,\n'
                    'like the maze is blushing.',
            'exits': {'north': 'jl_rose_arch',
                      'west': 'jl_spiral_hedge',
                      'southeast': 'jl_moon_dial'},
            'mobs': ['painted_hare']},
           {'id': 'jl_iom_ribbons',
            'title': 'Ribbon Maze',
            'desc': 'Silk ribbons stretch between silver\n'
                    'stakes, fluttering despite the still\n'
                    'air. One ribbon has tied itself into a\n'
                    'neat bow around a very patient\n'
                    'hedgehog.',
            'exits': {'north': 'jl_iom_clocks', 'southwest': 'jl_iom_pond'},
            'mobs': ['rose_sprite']},
           {'id': 'jl_gate',
            'title': 'Jensid Land Gate',
            'desc': 'A crooked archway painted in peeling\n'
                    'gold opens onto manicured lanes where\n'
                    'the hedges look suspiciously alert. A\n'
                    'pale blue return portal hums beside\n'
                    'the gatepost (type |wportal|n to\n'
                    'return to Gnosis).',
            'exits': {'east': 'jl_hedges', 'northwest': 'jl_card_walk'},
            'mobs': ['cheshire_kitten']},
           {'id': 'jl_hedges',
            'title': 'Painted Hedge Maze',
            'desc': 'Two-meter boxwood walls drip fresh red\n'
                    'paint onto the gravel path. Half-empty\n'
                    'buckets sit abandoned beside startled\n'
                    'hares.',
            'exits': {'south': 'jl_courtyard',
                      'west': 'jl_gate',
                      'northeast': 'jl_spiral_hedge'},
            'mobs': ['painted_hare']},
           {'id': 'jl_moon_dial',
            'title': 'Moon Dial Corner',
            'desc': 'A stone sundial stands in the corner,\n'
                    'its face painted with a crescent moon\n'
                    'instead of numbers. It tells the time\n'
                    'badly and seems proud of it.',
            'exits': {'south': 'jl_briar_bridge',
                      'east': 'jl_iom_pond',
                      'northwest': 'jl_north_lane'},
            'mobs': ['dormouse_footman']},
           {'id': 'jl_iom_pond',
            'title': 'Custard Pond',
            'desc': 'A pond of thick yellow custard\n'
                    'trembles whenever the wind passes.\n'
                    'Paper boats sail across it slowly, and\n'
                    'the ducks prefer to walk.',
            'exits': {'west': 'jl_moon_dial', 'northeast': 'jl_iom_ribbons'},
            'mobs': ['hookah_puff']},
           {'id': 'jl_courtyard',
            'title': 'Broomstick Courtyard',
            'desc': 'Wet cobblestones glisten where\n'
                    'enchanted brooms keep sweeping the\n'
                    'exact same puddle back and forth\n'
                    'across a 6 m square.',
            'exits': {'north': 'jl_hedges', 'south': 'jl_mushroom_ring'},
            'mobs': ['broom_construct']},
           {'id': 'jl_glade',
            'title': 'Cheshire Tea Glade',
            'desc': 'An overturned banquet table sits\n'
                    'beneath a crooked oak, surrounded by\n'
                    'chipped porcelain cups and\n'
                    'suspiciously lively tea.',
            'exits': {'east': 'jl_tea_terrace', 'southwest': 'jl_mushroom_ring'},
            'mobs': ['teacup_slime', 'cheshire_kitten']},
           {'id': 'jl_tea_terrace',
            'title': 'Trellis Tea Terrace',
            'desc': 'Wicker chairs circle a table set for\n'
                    'seven, though only three cups are\n'
                    'clean. A wooden trellis thick with\n'
                    'jasmine stands beside the terrace, its\n'
                    'top reached by a gently rising garden\n'
                    'path.',
            'exits': {'west': 'jl_glade', 'southeast': 'jl_trellis_top'},
            'mobs': ['march_hare_cousin', 'teacup_slime']},
           {'id': 'jl_briar_bridge',
            'title': 'Briar Bridge',
            'desc': 'An arched wooden bridge crosses a lily\n'
                    'pond, its rails wrapped in flowering\n'
                    'briar. The lilies below are shaped\n'
                    'like teacups, and something under the\n'
                    'bridge is slurping.',
            'exits': {'north': 'jl_moon_dial', 'south': 'jl_trellis_top'},
            'mobs': ['treacle_ooze', 'painted_hare']},
           {'id': 'jl_root_cellar',
            'title': 'Oak Root Cellar',
            'desc': 'Cool earth walls are held back by the\n'
                    'roots of the crooked oak above.\n'
                    'Shelves of jam jars line the cellar,\n'
                    'and several jars are licking their\n'
                    'lids.',
            'exits': {'east': 'jl_mushroom_ring', 'southwest': 'jl_sugar_pantry'},
            'mobs': ['jam_jar_mimic']},
           {'id': 'jl_mushroom_ring',
            'title': 'Toadstool Ring',
            'desc': 'Fat toadstools with blue caps grow in\n'
                    'a lopsided ring. A brass hookah sits\n'
                    'on the largest one, cold and\n'
                    'abandoned, beside a very small door in\n'
                    'the oak roots.',
            'exits': {'north': 'jl_courtyard',
                      'west': 'jl_root_cellar',
                      'northeast': 'jl_glade',
                      'southeast': 'jl_fountain'},
            'mobs': ['hookah_puff']},
           {'id': 'jl_trellis_top',
            'title': 'Jasmine Trellis Top',
            'desc': 'The jasmine trellis towers over a\n'
                    'seating terrace reached by the rising\n'
                    'garden paths. From here the hedge maze\n'
                    'spreads out below, and it looks far\n'
                    'more like a grin than it does from the\n'
                    'ground.',
            'exits': {'north': 'jl_briar_bridge',
                      'east': 'jl_watch_nest',
                      'northwest': 'jl_tea_terrace',
                      'southwest': 'jl_iom_portraits'},
            'mobs': ['cheshire_kitten']},
           {'id': 'jl_watch_nest',
            'title': "Hatter's Watch Nest",
            'desc': 'A tiny railed nest sits among the\n'
                    'upper branches of the jasmine trellis,\n'
                    'just wide enough for a lookout and a\n'
                    'hat stand. Ribbons flutter from the\n'
                    'rail, and the whole of Jensid Land\n'
                    'lies below.',
            'exits': {'west': 'jl_trellis_top', 'southeast': 'jl_looking_glass'},
            'mobs': ['dormouse_footman']},
           {'id': 'jl_sugar_pantry',
            'title': 'Sugar Cube Pantry',
            'desc': 'Sacks of sugar slump against the\n'
                    'pantry wall, and a set of tiny silver\n'
                    'tongs hangs from a nail. Something\n'
                    'small and quick has been tunneling\n'
                    'through the sugar.',
            'exits': {'south': 'jl_porcelain_grotto', 'northeast': 'jl_root_cellar'},
            'mobs': ['sugar_mouse', 'jam_jar_mimic']},
           {'id': 'jl_fountain',
            'title': 'Treacle Fountain',
            'desc': 'A stone fountain trickles slow golden\n'
                    'treacle instead of water. Sticky paw\n'
                    'prints circle the basin, and the smell\n'
                    'of burnt sugar hangs in the air.',
            'exits': {'east': 'jl_iom_portraits', 'northwest': 'jl_mushroom_ring'},
            'mobs': ['treacle_ooze']},
           {'id': 'jl_iom_portraits',
            'title': 'Portrait Hedge',
            'desc': 'Framed portraits hang in the leaves\n'
                    'without any visible wall. The painted\n'
                    'nobles whisper among themselves and\n'
                    'fall silent when you turn toward them.',
            'exits': {'west': 'jl_fountain', 'northeast': 'jl_trellis_top'},
            'mobs': ['painted_hare']},
           {'id': 'jl_looking_glass',
            'title': 'Looking Glass Lawn',
            'desc': 'A tall standing mirror rises from the\n'
                    'lawn on a silver frame. Your\n'
                    'reflection waves a moment after you\n'
                    'do, and it seems to find this very\n'
                    'funny.',
            'exits': {'south': 'jl_queen_arbor', 'northwest': 'jl_watch_nest'},
            'mobs': ['mirror_shade']},
           {'id': 'jl_porcelain_grotto',
            'title': 'Porcelain Grotto',
            'desc': 'Broken teacups and saucers have been\n'
                    'cemented into the grotto walls to make\n'
                    'a glittering mosaic. The mosaic forms\n'
                    'a cat, and the cat is missing.',
            'exits': {'north': 'jl_sugar_pantry', 'southeast': 'jl_flamingo_lawn'},
            'mobs': ['teacup_slime', 'sugar_mouse']},
           {'id': 'jl_queen_arbor',
            'title': 'Queen of Hearts Arbor',
            'desc': 'Red roses have been painted onto white\n'
                    'rose bushes, and the paint is still\n'
                    'tacky. A heart-shaped bench faces a\n'
                    'sign that says OFF WITH THEIR HEADS,\n'
                    'then adds PLEASE.',
            'exits': {'north': 'jl_looking_glass', 'southwest': 'jl_lantern_walk'},
            'mobs': ['card_soldier_sprout', 'rose_sprite']},
           {'id': 'jl_flamingo_lawn',
            'title': 'Flamingo Croquet Lawn',
            'desc': 'Pink lawn stripes run north to south,\n'
                    'and wire hoops lean at lazy angles.\n'
                    'The flamingos here have opinions about\n'
                    'the rules and express them with their\n'
                    'beaks.',
            'exits': {'east': 'jl_croquet_green', 'northwest': 'jl_porcelain_grotto'},
            'mobs': ['croquet_flamingo', 'hedgehog_ball']},
           {'id': 'jl_croquet_green',
            'title': "Queen's Croquet Green",
            'desc': 'A wide green where the hoops have been\n'
                    'hammered flat by losing tempers.\n'
                    'Painted stakes mark the corners, each\n'
                    'one topped with a tiny crown.',
            'exits': {'west': 'jl_flamingo_lawn', 'southeast': 'jl_iom_raspberry'},
            'mobs': ['hedgehog_ball']},
           {'id': 'jl_dormouse_nook',
            'title': 'Dormouse Nook',
            'desc': 'A cushioned hollow under a trimmed\n'
                    'hedge, full of tiny blankets and\n'
                    'crumbs of seed cake. A teapot large\n'
                    'enough to sleep in sits in the middle,\n'
                    'snoring faintly.',
            'exits': {'east': 'jl_lantern_walk', 'southwest': 'jl_grin_hollow'},
            'mobs': ['dormouse_footman', 'sugar_mouse']},
           {'id': 'jl_lantern_walk',
            'title': 'Lantern Hedge Walk',
            'desc': 'Paper lanterns hang from the hedge on\n'
                    'silk cords, glowing a soft amber even\n'
                    'in daylight. Moths the size of saucers\n'
                    'bump against them and giggle.',
            'exits': {'west': 'jl_dormouse_nook', 'northeast': 'jl_queen_arbor'},
            'mobs': ['lantern_moth_imp']},
           {'id': 'jl_iom_raspberry',
            'title': 'Raspberry Wheel',
            'desc': 'A circular bed of red raspberries\n'
                    'surrounds a marble cat with no grin.\n'
                    'Somewhere nearby, a grin complains\n'
                    'that someone has taken its cat.',
            'exits': {'east': 'jl_grin_hollow', 'northwest': 'jl_croquet_green'},
            'mobs': ['march_hare_cousin']},
           {'id': 'jl_grin_hollow',
            'title': 'Grinning Hollow',
            'desc': 'A hollow in the hedge where the\n'
                    'branches twist into a wide, toothy\n'
                    'smile. Striped fur clings to the\n'
                    'twigs, and the smile widens when you\n'
                    'look away.',
            'exits': {'west': 'jl_iom_raspberry', 'northeast': 'jl_dormouse_nook'},
            'mobs': ['cheshire_kitten', 'march_hare_cousin', 'mirror_shade']}]}

MOBS = {'cheshire_kitten': {'key': 'cheshire kitten',
                     'short': 'cheshire kitten',
                     'aliases': ['kitten', 'cheshire', 'cat'],
                     'level': 1,
                     'hp': 22,
                     'dmg_min': 1,
                     'dmg_max': 3,
                     'xp': 125,
                     'attack': 'scratches',
                     'weight_kg': 2.4,
                     'sentient': False,
                     'anatomy': 'quadruped',
                     'desc': 'A striped kitten about 30 cm long with a grin that '
                             'lingers half a second too long.'},
 'painted_hare': {'key': 'painted hare',
                  'short': 'painted hare',
                  'aliases': ['hare', 'rabbit'],
                  'level': 1,
                  'hp': 24,
                  'dmg_min': 1,
                  'dmg_max': 3,
                  'xp': 128,
                  'attack': 'kicks',
                  'weight_kg': 3.5,
                  'sentient': False,
                  'anatomy': 'quadruped',
                  'desc': 'A twitchy 45 cm hare splashed with red hedge paint and zero '
                          'patience for visitors.'},
 'broom_construct': {'key': 'broomstick imp',
                     'short': 'animated broom',
                     'aliases': ['broom', 'broomstick'],
                     'level': 2,
                     'hp': 34,
                     'dmg_min': 2,
                     'dmg_max': 4,
                     'xp': 185,
                     'attack': 'swats',
                     'weight_kg': 4.2,
                     'sentient': False,
                     'anatomy': 'construct',
                     'desc': 'A 1.3 m birch broom marching in tight circles and '
                             'whacking ankles with its bristles.'},
 'teacup_slime': {'key': 'teacup slime',
                  'short': 'teacup slime',
                  'aliases': ['slime', 'teacup', 'ooze'],
                  'level': 2,
                  'hp': 36,
                  'dmg_min': 2,
                  'dmg_max': 4,
                  'xp': 185,
                  'attack': 'splashes',
                  'weight_kg': 5.0,
                  'sentient': False,
                  'anatomy': 'amorphous',
                  'desc': 'A lukewarm wobble of pale tea-colored jelly that smells '
                          'faintly of bergamot and mold.'},
 'card_soldier_sprout': {'key': 'card soldier topiary',
                         'short': 'topiary soldier',
                         'aliases': ['topiary', 'soldier', 'card'],
                         'level': 2,
                         'hp': 38,
                         'dmg_min': 2,
                         'dmg_max': 5,
                         'xp': 185,
                         'attack': 'pokes',
                         'weight_kg': 30.0,
                         'sentient': False,
                         'anatomy': 'construct',
                         'desc': 'A 1.6 m yew clipped into a card soldier, holding a '
                                 'hedge-trimmer spear and taking its orders from '
                                 'nobody.'},
 'croquet_flamingo': {'key': 'croquet flamingo',
                      'short': 'croquet flamingo',
                      'aliases': ['flamingo', 'bird'],
                      'level': 2,
                      'hp': 30,
                      'dmg_min': 2,
                      'dmg_max': 4,
                      'xp': 185,
                      'attack': 'pecks',
                      'weight_kg': 3.0,
                      'sentient': False,
                      'anatomy': 'avian',
                      'desc': 'A pink flamingo that stands in for a croquet mallet and '
                              'resents being swung by the legs.'},
 'hedgehog_ball': {'key': 'croquet hedgehog',
                   'short': 'hedgehog',
                   'aliases': ['hedgehog', 'ball'],
                   'level': 1,
                   'hp': 20,
                   'dmg_min': 1,
                   'dmg_max': 3,
                   'xp': 123,
                   'attack': 'rolls into',
                   'weight_kg': 1.1,
                   'sentient': False,
                   'anatomy': 'quadruped',
                   'desc': 'A 25 cm hedgehog curled into a prickly ball, waiting to be '
                           'kicked toward the nearest hoop or shin.'},
 'dormouse_footman': {'key': 'dormouse footman',
                      'short': 'dormouse',
                      'aliases': ['dormouse', 'footman', 'mouse'],
                      'level': 1,
                      'hp': 18,
                      'dmg_min': 1,
                      'dmg_max': 2,
                      'xp': 122,
                      'attack': 'nips',
                      'weight_kg': 0.3,
                      'sentient': False,
                      'anatomy': 'quadruped',
                      'desc': 'A sleepy dormouse in a tiny waistcoat that bites anyone '
                              'who interrupts its nap.'},
 'rose_sprite': {'key': 'rose sprite',
                 'short': 'rose sprite',
                 'aliases': ['sprite', 'rose'],
                 'level': 2,
                 'hp': 28,
                 'dmg_min': 2,
                 'dmg_max': 4,
                 'xp': 185,
                 'attack': 'pricks',
                 'weight_kg': 0.6,
                 'sentient': False,
                 'anatomy': 'spectral',
                 'desc': 'A palm-sized sprite of red petals and thorns that drifts '
                         'between the rose bushes, humming off key.'},
 'march_hare_cousin': {'key': 'mad march hare',
                       'short': 'march hare',
                       'aliases': ['hare', 'march hare', 'mad hare'],
                       'level': 2,
                       'hp': 34,
                       'dmg_min': 2,
                       'dmg_max': 5,
                       'xp': 185,
                       'attack': 'thumps',
                       'weight_kg': 4.0,
                       'sentient': False,
                       'anatomy': 'quadruped',
                       'desc': 'A wild-eyed hare with straw in its fur that checks a '
                               'broken pocket watch before every kick.'},
 'jam_jar_mimic': {'key': 'jam jar mimic',
                   'short': 'jam jar',
                   'aliases': ['jar', 'jam', 'mimic'],
                   'level': 2,
                   'hp': 40,
                   'dmg_min': 2,
                   'dmg_max': 4,
                   'xp': 185,
                   'attack': 'splats',
                   'weight_kg': 3.2,
                   'sentient': False,
                   'anatomy': 'construct',
                   'desc': 'A 30 cm jam jar with a lid like a snapping jaw, sticky '
                           'with strawberry jam and bad intentions.'},
 'sugar_mouse': {'key': 'sugar mouse',
                 'short': 'sugar mouse',
                 'aliases': ['mouse', 'sugar'],
                 'level': 1,
                 'hp': 15,
                 'dmg_min': 1,
                 'dmg_max': 2,
                 'xp': 120,
                 'attack': 'nibbles',
                 'weight_kg': 0.2,
                 'sentient': False,
                 'anatomy': 'quadruped',
                 'desc': 'A white mouse crusted in sugar crystals, bold from a '
                         'lifetime of raiding the pantry.'},
 'hookah_puff': {'key': 'hookah smoke puff',
                 'short': 'smoke puff',
                 'aliases': ['puff', 'smoke', 'hookah'],
                 'level': 1,
                 'hp': 22,
                 'dmg_min': 1,
                 'dmg_max': 3,
                 'xp': 127,
                 'attack': 'chokes',
                 'weight_kg': 0.4,
                 'sentient': False,
                 'anatomy': 'amorphous',
                 'desc': 'A drifting puff of blue hookah smoke that curls into rude '
                         'shapes and stings the eyes.'},
 'mirror_shade': {'key': 'mirror shade',
                  'short': 'mirror shade',
                  'aliases': ['shade', 'reflection', 'mirror'],
                  'level': 2,
                  'hp': 32,
                  'dmg_min': 2,
                  'dmg_max': 4,
                  'xp': 185,
                  'attack': 'claws',
                  'weight_kg': 0.1,
                  'sentient': False,
                  'anatomy': 'spectral',
                  'desc': 'A pale reflection that stepped out of the looking glass and '
                          'kept your face, slightly smug.'},
 'treacle_ooze': {'key': 'treacle ooze',
                  'short': 'treacle ooze',
                  'aliases': ['ooze', 'treacle', 'slime'],
                  'level': 2,
                  'hp': 42,
                  'dmg_min': 2,
                  'dmg_max': 4,
                  'xp': 185,
                  'attack': 'engulfs',
                  'weight_kg': 9.0,
                  'sentient': False,
                  'anatomy': 'amorphous',
                  'desc': 'A slow golden blob of treacle that swallows boots, spoons, '
                          'and the occasional unlucky kitten.'},
 'lantern_moth_imp': {'key': 'lantern moth',
                      'short': 'lantern moth',
                      'aliases': ['moth', 'lantern'],
                      'level': 1,
                      'hp': 20,
                      'dmg_min': 1,
                      'dmg_max': 3,
                      'xp': 125,
                      'attack': 'buffets',
                      'weight_kg': 0.5,
                      'sentient': False,
                      'anatomy': 'avian',
                      'desc': 'A saucer-sized moth with wings like painted paper '
                              'lanterns, giggling as it batters your head.'}}
