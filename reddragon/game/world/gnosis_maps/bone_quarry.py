"""HOLM Gnosis newbie area map: Bone Quarry (rebuilt from an Islands of Myth layout).

This area had no Islands of Myth original, so its layout follows the
similarly themed Southcape Catacombs from the offline Wildchild map mirror
(reference/silvanthalas/maps/southcape/catacombs.html): 36 rooms,
a four-row grid of galleries joined by three north-south passages.
Exports AREA and MOBS in the schema used by world.gnosis.
All 28 previous room ids are kept, including the quest rooms.
"""
AREA = {'id': 'bone_quarry',
 'name': 'Bone Quarry',
 'short': 'Bone Quarry',
 'aliases': ['quarry', 'bone', 'bone quarry', '22'],
 'level_band': '2-3',
 'blurb': 'Chalk pit, skeletons, marrow hounds, vultures.',
 'entry': 'bq_rim',
 'rooms': [{'id': 'bq_rim',
            'title': 'Chalk Quarry Rim',
            'desc': 'White limestone terraces step down into a fossil-strewn pit. A return portal '
                    'hums beside a surveyor stake (|wportal|n).',
            'exits': {'east': 'bq_pit', 'north': 'bq_ridge'},
            'mobs': ['rib_crawler']},
           {'id': 'bq_pit',
            'title': 'Excavation Pit',
            'desc': 'Abandoned wheelbarrows and chalk dust surround half-dug fossil beds where '
                    'restless skeletons rattle.',
            'exits': {'east': 'bq_iom_029', 'west': 'bq_rim'},
            'mobs': ['chalk_skeleton', 'rib_crawler']},
           {'id': 'bq_ridge',
            'title': 'Vulture Ridge',
            'desc': 'Jagged chalk ledges overlook the quarry floor, littered with picked-clean '
                    'bones and glaring vultures.',
            'exits': {'east': 'bq_shelf',
                      'north': 'bq_spoil',
                      'south': 'bq_rim',
                      'northeast': 'bq_cairn'},
            'mobs': ['quarry_vulture']},
           {'id': 'bq_iom_029',
            'title': 'Cold Deep Gallery',
            'desc': 'The deepest gallery is cold and silent, the chalk walls damp to the touch.',
            'exits': {'east': 'bq_survey',
                      'west': 'bq_pit',
                      'northwest': 'bq_shelf',
                      'northeast': 'bq_iom_020',
                      'southeast': 'bq_fossil'},
            'mobs': ['chalk_wight', 'limestone_adder']},
           {'id': 'bq_shelf',
            'title': 'Marrow Shelf',
            'desc': 'Deeply cut limestone blocks shelter rattling bone hounds chewing noisily on '
                    'ancient femurs.',
            'exits': {'west': 'bq_ridge', 'northeast': 'bq_roost', 'southeast': 'bq_iom_029'},
            'mobs': ['marrow_hound', 'chalk_skeleton']},
           {'id': 'bq_spoil',
            'title': 'Spoil Heap',
            'desc': 'A mound of rejected chalk blocks rises west of the rim, each one stamped with '
                    "a foreman's chalk cross and then abandoned. Bone rats have made a tidy warren "
                    'of the gaps, and they resent visitors who step on the roof.',
            'exits': {'east': 'bq_cairn', 'north': 'bq_wheel', 'south': 'bq_ridge'},
            'mobs': ['bone_rat', 'bone_rat']},
           {'id': 'bq_survey',
            'title': "Surveyor's Hut",
            'desc': 'A leaning timber hut with a slate roof holds a warped table, a rusted '
                    'theodolite, and a ledger of tonnage nobody will ever collect. The last entry '
                    "reads: 'Bones again. Recommend closing. Nobody listened.'",
            'exits': {'east': 'bq_fossil', 'west': 'bq_iom_029'},
            'mobs': []},
           {'id': 'bq_iom_020',
            'title': 'Wide Chalk Cut',
            'desc': 'The gallery opens into a wide cut in the chalk, its walls pale and smooth.',
            'exits': {'east': 'bq_iom_021', 'southwest': 'bq_iom_029', 'northeast': 'bq_iom_012'},
            'mobs': ['chalk_skeleton', 'rib_crawler']},
           {'id': 'bq_cairn',
            'title': 'Boundary Cairn',
            'desc': "A stack of flat stones marks the quarry's old western boundary, though the "
                    'pit has long since eaten past it. A dust moth circles the cairn as if '
                    'inspecting the paperwork.',
            'exits': {'east': 'bq_roost', 'west': 'bq_spoil', 'southwest': 'bq_ridge'},
            'mobs': ['dust_moth']},
           {'id': 'bq_wheel',
            'title': 'Wheelbarrow Track',
            'desc': 'Twin ruts worn by decades of loaded barrows run along the upper terrace, pale '
                    'with ground chalk. A cracked barrow lies on its side, and something bony is '
                    'using it as a nest.',
            'exits': {'east': 'bq_kennel', 'south': 'bq_spoil'},
            'mobs': ['rib_crawler']},
           {'id': 'bq_fossil',
            'title': 'Fossil Ledge',
            'desc': 'High above the ridge, a wind-scoured ledge exposes a spiral ammonite nearly '
                    '60 cm across, locked in the limestone like a coin in amber. Vultures perch '
                    'here to judge the climbers below.',
            'exits': {'east': 'bq_cut',
                      'north': 'bq_pool',
                      'west': 'bq_survey',
                      'northwest': 'bq_iom_029'},
            'mobs': ['quarry_vulture', 'dust_moth']},
           {'id': 'bq_iom_021',
            'title': 'Fossil Shell Cut',
            'desc': 'Fossil shells stud the chalk walls, curled like tiny stone snails.',
            'exits': {'east': 'bq_pool',
                      'west': 'bq_iom_020',
                      'northwest': 'bq_iom_012',
                      'northeast': 'bq_iom_013'},
            'mobs': ['fossil_crab', 'rib_crawler']},
           {'id': 'bq_roost',
            'title': 'Bald Roost',
            'desc': 'The eastern crag is white with droppings and scattered with small skulls, '
                    'buttons, and one very chewed surveyor hat. Several vultures shuffle along the '
                    'lip, pretending not to notice you.',
            'exits': {'east': 'bq_iom_012', 'west': 'bq_cairn', 'southwest': 'bq_shelf'},
            'mobs': ['quarry_vulture', 'quarry_vulture']},
           {'id': 'bq_kennel',
            'title': 'Bone Kennel',
            'desc': 'A row of stone dog pens stands east of the shelf, their iron gates rusted '
                    'open. The quarry dogs never left. They simply stopped needing food, water, or '
                    'a pulse.',
            'exits': {'east': 'bq_seam', 'west': 'bq_wheel'},
            'mobs': ['marrow_hound', 'bone_rat']},
           {'id': 'bq_cut',
            'title': 'First Terrace Cut',
            'desc': 'A broad step cut into the pit wall drops below the excavation floor, its face '
                    'striped with grey flint bands. Chalk dust hangs in the still air, and loose '
                    'ribs click underfoot.',
            'exits': {'east': 'bq_floor', 'west': 'bq_fossil'},
            'mobs': ['rib_crawler', 'chalk_skeleton']},
           {'id': 'bq_pool',
            'title': 'Rainwater Pool',
            'desc': 'Rain collects in a shallow basin at the terrace foot, milky white with '
                    'dissolved chalk. Pale crabs pick over drowned beetles at the waterline with '
                    'the patience of tax collectors.',
            'exits': {'east': 'bq_stair', 'south': 'bq_fossil', 'west': 'bq_iom_021'},
            'mobs': ['fossil_crab', 'fossil_crab']},
           {'id': 'bq_iom_012',
            'title': 'Cart Track Cut',
            'desc': 'Cart tracks run along the floor of the cut, worn deep by years of hauling.',
            'exits': {'west': 'bq_roost', 'southwest': 'bq_iom_020', 'southeast': 'bq_iom_021'},
            'mobs': ['bone_rat', 'bone_rat']},
           {'id': 'bq_seam',
            'title': 'Ammonite Seam',
            'desc': 'A horizontal seam of coiled shells runs along the north wall, hundreds of '
                    "them packed like a baker's tray. Someone has pried out the finest specimens, "
                    'leaving neat round holes and a guilty pile of chips.',
            'exits': {'east': 'bq_nest', 'west': 'bq_kennel', 'north': 'bq_seam_hollow'},
            'mobs': ['fossil_crab']},
           {'id': 'bq_floor',
            'title': 'Quarry Floor',
            'desc': 'The flat floor of the middle terrace is scattered with sawn blocks, each '
                    'numbered in faded red paint. A skeleton sits on one of them, apparently '
                    'waiting for a delivery that is several centuries late.',
            'exits': {'east': 'bq_bridge', 'west': 'bq_cut'},
            'mobs': ['chalk_skeleton']},
           {'id': 'bq_stair',
            'title': 'Chisel Stair',
            'desc': 'A stair of squared blocks descends from the marrow shelf, every tread scored '
                    'by chisel marks and claw marks in equal measure. Gnawed femurs are stacked '
                    'neatly against the wall, sorted by size.',
            'exits': {'west': 'bq_pool', 'northwest': 'bq_iom_013', 'northeast': 'bq_deep'},
            'mobs': ['marrow_hound']},
           {'id': 'bq_iom_013',
            'title': 'Propped Ceiling Cut',
            'desc': 'A wooden prop holds up a sagging stretch of chalk ceiling.',
            'exits': {'east': 'bq_deep', 'southwest': 'bq_iom_021', 'southeast': 'bq_stair'},
            'mobs': ['rib_crawler']},
           {'id': 'bq_nest',
            'title': 'Marrow Nest',
            'desc': 'A hollow beneath an overhang is lined with cracked bones, dry grass, and the '
                    'odd boot. The bone hounds sleep here between meals, and they wake up hungry.',
            'exits': {'east': 'bq_iom_004', 'west': 'bq_seam', 'north': 'bq_marrow_den'},
            'mobs': ['marrow_hound', 'marrow_hound']},
           {'id': 'bq_bridge',
            'title': 'Plank Bridge',
            'desc': 'Three grey planks span a sawn channel in the quarry floor, bowing politely '
                    'under any weight at all. Below, the channel drops into shadow and the faint '
                    'sound of something chewing.',
            'exits': {'west': 'bq_floor', 'northwest': 'bq_winch', 'northeast': 'bq_chute'},
            'mobs': ['bone_rat']},
           {'id': 'bq_winch',
            'title': 'Winch Platform',
            'desc': 'A timber platform holds a great oak winch drum wound with frayed rope, its '
                    'brake lever tied down with wire. The hook below sways gently, though there is '
                    'no wind. Below, the pit opens out: terraces stepping down in crooked shelves, '
                    'cart tracks bending around spoil heaps, and dark cuts disappearing into the '
                    'chalk where the quarrymen followed the bone.',
            'exits': {'east': 'bq_chute', 'northeast': 'bq_gallery', 'southeast': 'bq_bridge'},
            'mobs': ['chalk_skeleton']},
           {'id': 'bq_deep',
            'title': 'Deep Bench',
            'desc': 'The lowest worked bench of the quarry is cold and dim, its walls rising 12 m '
                    'to the rim. Half-finished blocks stand in rows like a congregation waiting '
                    'for a sermon.',
            'exits': {'west': 'bq_iom_013', 'southwest': 'bq_stair', 'northeast': 'bq_iom_005'},
            'mobs': ['chalk_skeleton', 'rib_crawler']},
           {'id': 'bq_iom_004',
            'title': 'Scattered Bones Cut',
            'desc': 'Bones lie scattered in the chalk dust, too old and too large to be '
                    'comfortable.',
            'exits': {'east': 'bq_iom_005', 'west': 'bq_nest'},
            'mobs': ['bone_rat']},
           {'id': 'bq_sump',
            'title': 'Chalk Sump',
            'desc': 'Water seeps from the east wall into a sump the colour of weak milk, and pale '
                    'crabs cluster on the slick stone. An old pump handle sticks out of the water, '
                    'bent at a regretful angle.',
            'exits': {'north': 'bq_crypt', 'northwest': 'bq_chute'},
            'mobs': ['fossil_crab']},
           {'id': 'bq_chute',
            'title': 'Rubble Chute',
            'desc': 'A sloping chute of broken stone spills down from the terraces above, and '
                    'loose chips slide away at every step. Rats dart between the rubble, carrying '
                    'off anything smaller than a fist.',
            'exits': {'west': 'bq_winch', 'southwest': 'bq_bridge', 'southeast': 'bq_sump'},
            'mobs': ['bone_rat', 'bone_rat']},
           {'id': 'bq_gallery',
            'title': 'Pick Gallery',
            'desc': 'A long gallery follows the richest stone, its walls pocked with pick holes '
                    'and hung with dead lanterns. The picks themselves are gone, but the skeletons '
                    'who swung them are still on shift.',
            'exits': {'east': 'bq_alcove',
                      'northwest': 'bq_iom_005',
                      'southwest': 'bq_winch',
                      'southeast': 'bq_crypt'},
            'mobs': ['chalk_skeleton', 'chalk_skeleton']},
           {'id': 'bq_iom_005',
            'title': 'Damp Chalk Cut',
            'desc': 'The cut smells of damp chalk and old bones.',
            'exits': {'west': 'bq_iom_004', 'southwest': 'bq_deep', 'southeast': 'bq_gallery'},
            'mobs': ['fossil_crab']},
           {'id': 'bq_crypt',
            'title': 'Ossuary Cut',
            'desc': 'The quarrymen cut into an older burial here, and the wall is a honeycomb of '
                    'niches stacked with skulls. A chalk wight stands guard over them with the air '
                    'of a clerk who has counted everything twice. The cut bends away on both '
                    'sides, and the skulls all seem to be facing whichever way you came in.',
            'exits': {'north': 'bq_iom_017', 'south': 'bq_sump', 'northwest': 'bq_gallery'},
            'mobs': ['chalk_wight']},
           {'id': 'bq_alcove',
            'title': 'Femur Alcove',
            'desc': 'A shallow alcove off the ossuary holds a pyramid of giant femurs, each longer '
                    'than a grown man is tall. Whatever animal they came from, it is best that it '
                    'stayed dead.',
            'exits': {'east': 'bq_iom_017', 'west': 'bq_gallery', 'northeast': 'bq_slag'},
            'mobs': ['marrow_hound', 'rib_crawler']},
           {'id': 'bq_tunnel',
            'title': 'Slag Tunnel Mouth',
            'desc': 'A rough tunnel mouth opens in the chalk, its walls streaked black where lime '
                    'burners once dumped their waste. The passage beyond has collapsed after a few '
                    "paces, but the collapse uncovered a lime burner's niche: a soot-blackened "
                    'clay lamp, a tally stick notched for every kiln fired, and a small bag of '
                    'bone dice worn smooth by bored night shifts.',
            'exits': {'east': 'bq_slag'},
            'mobs': ['rib_crawler']},
           {'id': 'bq_iom_017',
            'title': 'Bone Niche Gallery',
            'desc': 'The eastern gallery is lined with niches cut into the chalk, some still '
                    'holding bones.',
            'exits': {'north': 'bq_offering', 'south': 'bq_crypt', 'west': 'bq_alcove'},
            'mobs': ['dust_moth']},
           {'id': 'bq_slag',
            'title': 'Slag Drift',
            'desc': 'The tunnel widens into a drift choked with glassy grey slag and cracked lime '
                    'crust. A limestone adder lies coiled on the warmest patch, unimpressed by the '
                    'cold world above.',
            'exits': {'east': 'bq_offering', 'west': 'bq_tunnel', 'southwest': 'bq_alcove'},
            'mobs': ['limestone_adder', 'bone_rat']},
           {'id': 'bq_offering',
            'title': 'Old Offering Niche',
            'desc': "A carved niche at the tunnel's end holds a stone bowl of ancient coins, now "
                    'green and fused together. Dust moths flutter around it as if the offering '
                    'still mattered to someone.',
            'exits': {'south': 'bq_iom_017', 'west': 'bq_slag'},
            'mobs': ['dust_moth', 'chalk_wight']},
           {'id': 'bq_seam_hollow',
            'title': 'Ammonite Hollow',
            'desc': 'A narrow hollow behind the ammonite seam, just wide enough for a determined '
                    'collector and far too narrow for a comfortable exit. The finest shells were '
                    'never pried out here. They sit in the chalk in perfect spirals, and beneath '
                    "them a canvas satchel holds a fossil hunter's brass loupe, a notebook of "
                    "sketches, and the fossil hunter's hat, which nobody has had the heart to "
                    'move.',
            'exits': {'south': 'bq_seam'},
            'mobs': ['fossil_crab']},
           {'id': 'bq_marrow_den',
            'title': 'Marrow Hound Den',
            'desc': 'A low den dug back into the chalk behind the marrow nest, warm with the smell '
                    'of old bones and dog. The floor is a carpet of gnawed femurs, and at the '
                    "back, half buried, lies a quarryman's strongbox with its lock chewed off. "
                    'Whatever was inside has been rearranged into a nest, and it includes a silver '
                    'whistle, a coil of good rope and several coins the hounds found too hard to '
                    'eat.',
            'exits': {'south': 'bq_nest'},
            'mobs': ['marrow_hound']}]}
MOBS = {'chalk_skeleton': {'key': 'chalk skeleton',
                    'short': 'chalk skeleton',
                    'aliases': ['skeleton', 'chalk'],
                    'level': 2,
                    'hp': 36,
                    'dmg_min': 2,
                    'dmg_max': 5,
                    'xp': 185,
                    'attack': 'clatters at',
                    'weight_kg': 16.0,
                    'sentient': False,
                    'anatomy': 'skeletal',
                    'desc': 'A dusty 1.6 m quarry skeleton missing two ribs and its '
                            'temper.'},
 'marrow_hound': {'key': 'marrow hound',
                  'short': 'marrow hound',
                  'aliases': ['hound', 'marrow', 'dog'],
                  'level': 3,
                  'hp': 46,
                  'dmg_min': 3,
                  'dmg_max': 6,
                  'xp': 303,
                  'attack': 'snaps at',
                  'weight_kg': 14.0,
                  'sentient': False,
                  'anatomy': 'skeletal',
                  'desc': 'A rattling 75 cm bone dog that still chases anything that '
                          'moves.'},
 'quarry_vulture': {'key': 'quarry vulture',
                    'short': 'quarry vulture',
                    'aliases': ['vulture', 'quarry', 'bird'],
                    'level': 2,
                    'hp': 34,
                    'dmg_min': 2,
                    'dmg_max': 5,
                    'xp': 185,
                    'attack': 'tears at',
                    'weight_kg': 4.2,
                    'sentient': False,
                    'anatomy': 'avian',
                    'desc': 'A bald-headed 70 cm vulture waiting optimistically for '
                            'you to trip.'},
 'rib_crawler': {'key': 'rib crawler',
                 'short': 'rib crawler',
                 'aliases': ['crawler', 'rib'],
                 'level': 2,
                 'hp': 30,
                 'dmg_min': 2,
                 'dmg_max': 4,
                 'xp': 185,
                 'attack': 'scratches',
                 'weight_kg': 5.0,
                 'sentient': False,
                 'anatomy': 'skeletal',
                 'desc': 'A scuttling ribcage walking briskly on six crooked finger '
                         'bones.'},
 'bone_rat': {'key': 'bone rat',
              'short': 'bone rat',
              'aliases': ['rat', 'bone'],
              'level': 2,
              'hp': 28,
              'dmg_min': 2,
              'dmg_max': 4,
              'xp': 185,
              'attack': 'gnaws',
              'weight_kg': 1.6,
              'sentient': False,
              'anatomy': 'quadruped',
              'desc': 'A lean 30 cm quarry rat with chalk-white fur and a taste for '
                      'old leather.'},
 'dust_moth': {'key': 'dust moth',
               'short': 'dust moth',
               'aliases': ['moth', 'dust'],
               'level': 2,
               'hp': 24,
               'dmg_min': 1,
               'dmg_max': 4,
               'xp': 185,
               'attack': 'flutters at',
               'weight_kg': 0.2,
               'sentient': False,
               'anatomy': 'avian',
               'desc': 'A pale 14 cm moth whose wings shed chalk dust with every lazy '
                       'beat.'},
 'fossil_crab': {'key': 'fossil crab',
                 'short': 'fossil crab',
                 'aliases': ['crab', 'fossil'],
                 'level': 2,
                 'hp': 34,
                 'dmg_min': 2,
                 'dmg_max': 5,
                 'xp': 185,
                 'attack': 'pinches',
                 'weight_kg': 3.1,
                 'sentient': False,
                 'anatomy': 'arachnid',
                 'desc': 'A stone-grey 28 cm crab whose shell is ridged like an '
                         'ancient ammonite.'},
 'limestone_adder': {'key': 'limestone adder',
                     'short': 'limestone adder',
                     'aliases': ['adder', 'snake', 'limestone'],
                     'level': 3,
                     'hp': 42,
                     'dmg_min': 3,
                     'dmg_max': 6,
                     'xp': 303,
                     'attack': 'bites',
                     'weight_kg': 2.2,
                     'sentient': False,
                     'anatomy': 'serpent',
                     'desc': 'A 1.2 m grey adder banded like the flint seams it sleeps '
                             'beside.'},
 'chalk_wight': {'key': 'chalk wight',
                 'short': 'chalk wight',
                 'aliases': ['wight', 'chalk'],
                 'level': 3,
                 'hp': 50,
                 'dmg_min': 3,
                 'dmg_max': 6,
                 'xp': 303,
                 'attack': 'claws',
                 'weight_kg': 48.0,
                 'sentient': False,
                 'anatomy': 'skeletal',
                 'desc': 'A tall 1.8 m wight crusted in white chalk, still wearing a '
                         "quarryman's leather apron."}}
