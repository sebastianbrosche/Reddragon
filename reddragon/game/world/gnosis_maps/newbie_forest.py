"""HOLM Gnosis newbie area map: Newbie Forest (rebuilt from the Islands of Myth layout).

Layout traced from the offline map archive
(reference/silvanthalas/maps/emerald/newbie_forest.html): 31 rooms.
Exports AREA and MOBS in the schema used by world.gnosis.
All 30 previous room ids, quest rooms and monster definitions are kept.
"""
AREA = {'id': 'newbie_forest',
 'name': 'Newbie Forest',
 'short': 'Newbie Forest',
 'aliases': ['forest', 'newbie forest', '4'],
 'level_band': '1-3',
 'blurb': 'Mossy trails, badgers, tree forts, and an orc runt camp.',
 'entry': 'nf_edge',
 'rooms': [{'id': 'nf_camp',
            'title': 'Orc Runt Camp',
            'desc': 'A lopsided lean-to of bark and wet\n'
                    'sticks surrounds a smoky firepit\n'
                    'littered with stolen turnip peels.',
            'exits': {'south': 'nf_midden'},
            'mobs': ['orc_runt']},
           {'id': 'nf_hermit',
            'title': "Hermit's Hut",
            'desc': 'A turf-roofed hut leans against the\n'
                    "ravine's far slope, its door hanging\n"
                    'open and its garden gone wild with\n'
                    'mint.',
            'exits': {'southeast': 'nf_iom_rowan'},
            'mobs': [],
            'peaceful': True},
           {'id': 'nf_platform',
            'title': "Ranger's Tree Platform",
            'desc': 'A plank platform is lashed among the\n'
                    'lower branches of a tall pine. A worn\n'
                    'slope climbs to it through the trees,\n'
                    'and the forest canopy spreads out\n'
                    'beyond the rails.',
            'exits': {'south': 'nf_ridge'},
            'mobs': []},
           {'id': 'nf_owlroost',
            'title': 'Owl Roost',
            'desc': 'Pellets of fur and tiny bones litter\n'
                    'the ground beneath a dead pine. Round\n'
                    'yellow eyes blink down from a high\n'
                    'hollow.',
            'exits': {'south': 'nf_sett_deep'},
            'mobs': ['tawny_owl']},
           {'id': 'nf_midden',
            'title': 'Orc Runt Midden',
            'desc': 'A stinking heap of bones, turnip tops,\n'
                    'and broken crockery marks where the\n'
                    'orc runts dump their leavings.',
            'exits': {'north': 'nf_camp', 'east': 'nf_palisade'},
            'mobs': ['orc_runt', 'forest_boar']},
           {'id': 'nf_palisade',
            'title': 'Orc Runt Palisade',
            'desc': 'Sharpened stakes lashed with vine form\n'
                    'a crooked fence around a second,\n'
                    'larger camp. Crude boasts are\n'
                    'scratched into the wood.',
            'exits': {'south': 'nf_watch', 'west': 'nf_midden'},
            'mobs': ['orc_runt', 'orc_runt_scout']},
           {'id': 'nf_iom_rowan',
            'title': 'Rowan Path',
            'desc': 'Rowan trees lean over the path, their\n'
                    'red berries bright against the dark\n'
                    'firs. A bundle of dried herbs hangs\n'
                    'from a branch, left here by the hermit\n'
                    'for visitors he does not want.',
            'exits': {'south': 'nf_ravine', 'northwest': 'nf_hermit'},
            'mobs': ['red_squirrel']},
           {'id': 'nf_ridge',
            'title': 'Pine Ridge',
            'desc': 'The ground climbs to a stony ridge\n'
                    'where the pines thin out and the wind\n'
                    'carries the smell of distant\n'
                    'woodsmoke.',
            'exits': {'north': 'nf_platform', 'south': 'nf_sett'},
            'mobs': ['pine_marten']},
           {'id': 'nf_sett_deep',
            'title': 'Deep Sett Chamber',
            'desc': 'The tunnel ends in a round chamber\n'
                    'where generations of badgers have\n'
                    'slept. Claw grooves stripe the walls\n'
                    'like tally marks.',
            'exits': {'north': 'nf_owlroost',
                      'southwest': 'nf_sett',
                      'east': 'nf_beetree'},
            'mobs': ['bramble_badger', 'mossy_slime']},
           {'id': 'nf_beetree',
            'title': 'Hollow Bee Tree',
            'desc': 'A lightning-split oak hums with a wild\n'
                    'hive. Golden honeycomb glints inside\n'
                    'the crack, guarded by a cloud of busy\n'
                    'bees.',
            'exits': {'south': 'nf_foxden', 'west': 'nf_sett_deep'},
            'mobs': ['wild_honeybee', 'pine_marten']},
           {'id': 'nf_fort',
            'title': 'Abandoned Tree Fort',
            'desc': 'A crooked tree fort of salvaged boards\n'
                    'sits low in the spreading crown of an\n'
                    'old pine. A rope swing dangles beside\n'
                    'the ramp leading into it.',
            'exits': {'south': 'nf_canopy'},
            'mobs': ['pine_marten', 'red_squirrel']},
           {'id': 'nf_stumps',
            'title': 'Logging Stumps',
            'desc': 'Sawed stumps stand in rows like squat\n'
                    'stools, and wood chips crunch\n'
                    'underfoot. Someone has been cutting\n'
                    'here without asking.',
            'exits': {'east': 'nf_watch'},
            'mobs': ['stag_beetle']},
           {'id': 'nf_watch',
            'title': 'Orc Runt Watch Post',
            'desc': 'A rickety platform of poles overlooks\n'
                    'the southern trails. Whoever was meant\n'
                    'to be watching has clearly wandered\n'
                    'off.',
            'exits': {'north': 'nf_palisade', 'east': 'nf_ravine', 'west': 'nf_stumps'},
            'mobs': ['orc_runt_scout']},
           {'id': 'nf_ravine',
            'title': 'Fern Ravine',
            'desc': 'A narrow ravine cuts through the\n'
                    'eastern forest, its slopes thick with\n'
                    'ferns and slick with leaf mold.',
            'exits': {'north': 'nf_iom_rowan',
                      'south': 'nf_rootcellar',
                      'west': 'nf_watch'},
            'mobs': ['red_fox']},
           {'id': 'nf_cave_deep',
            'title': 'Bat Hollow',
            'desc': 'The cave narrows into a hollow where\n'
                    'bats hang in clusters from the\n'
                    'ceiling, squeaking in their sleep.',
            'exits': {'southwest': 'nf_cave'},
            'mobs': ['cave_bat_pup', 'mossy_slime']},
           {'id': 'nf_sett',
            'title': 'Badger Sett Tunnels',
            'desc': 'Low earthen passages run between the\n'
                    'roots along a sandy bank, lined with\n'
                    'dry grass bedding and gnawed bones.\n'
                    'Enough daylight reaches the inner\n'
                    'chambers through gaps in the roots to\n'
                    'show the badger tracks.',
            'exits': {'north': 'nf_ridge',
                      'south': 'nf_badger',
                      'northeast': 'nf_sett_deep'},
            'mobs': ['bramble_badger']},
           {'id': 'nf_foxden',
            'title': 'Fox Earth',
            'desc': 'A sandy burrow opens beneath a fallen\n'
                    'trunk, ringed with feathers and the\n'
                    'faint musk of fox.',
            'exits': {'north': 'nf_beetree', 'south': 'nf_fern'},
            'mobs': ['red_fox']},
           {'id': 'nf_canopy',
            'title': 'Canopy Rope Bridge',
            'desc': 'A swaying rope bridge strung between\n'
                    'two giant pines creaks underfoot, with\n'
                    'nothing but green air below.',
            'exits': {'north': 'nf_fort', 'southwest': 'nf_fern'},
            'mobs': ['green_woodpecker']},
           {'id': 'nf_rootcellar',
            'title': 'Old Root Cellar',
            'desc': 'A forgotten root cellar opens onto the\n'
                    'forest at ground level, its shelves\n'
                    'furred with mould and its jars long\n'
                    'since burst.',
            'exits': {'north': 'nf_ravine', 'southeast': 'nf_mushroom'},
            'mobs': ['mossy_slime', 'stag_beetle']},
           {'id': 'nf_cave',
            'title': 'Ravine Cave',
            'desc': 'A dry cave opens under the ravine\n'
                    'wall, cool and echoing. Small shapes\n'
                    'flutter overhead whenever a stone is\n'
                    'kicked.',
            'exits': {'south': 'nf_mushroom', 'northeast': 'nf_cave_deep'},
            'mobs': ['cave_bat_pup']},
           {'id': 'nf_badger',
            'title': 'Badger Sett Entrance',
            'desc': 'A heap of fresh sand spills from a\n'
                    'burrow mouth under a bank of roots.\n'
                    'The smell of badger is unmistakable\n'
                    'and unfriendly.',
            'exits': {'north': 'nf_sett', 'south': 'nf_bramble'},
            'mobs': ['bramble_badger', 'forest_boar']},
           {'id': 'nf_deadfall',
            'title': 'Mossy Deadfall',
            'desc': 'A toppled spruce lies across the path,\n'
                    'furred with moss and shelf fungus.\n'
                    'Somebody has carved a tiny smiling\n'
                    'face into the exposed wood.',
            'exits': {'east': 'nf_fern', 'southwest': 'nf_clearing'},
            'mobs': ['stag_beetle', 'mossy_slime']},
           {'id': 'nf_fern',
            'title': 'Fern Hollow',
            'desc': 'Waist-high ferns fill a shallow dip in\n'
                    'the forest floor, and something small\n'
                    'rustles away the moment you stop\n'
                    'walking.',
            'exits': {'north': 'nf_foxden',
                      'west': 'nf_deadfall',
                      'northeast': 'nf_canopy',
                      'southeast': 'nf_birch'},
            'mobs': ['red_squirrel']},
           {'id': 'nf_mushroom',
            'title': 'Mushroom Ring',
            'desc': 'A ring of red-capped toadstools\n'
                    'circles a patch of darker grass. The\n'
                    'air smells of wet earth and old\n'
                    'secrets.',
            'exits': {'north': 'nf_cave',
                      'east': 'nf_pool',
                      'northwest': 'nf_rootcellar'},
            'mobs': ['mossy_slime']},
           {'id': 'nf_pool',
            'title': 'Brook Pool',
            'desc': 'The brook widens into a still brown\n'
                    'pool beneath overhanging hazel.\n'
                    'Dragonflies stitch the air above the\n'
                    'water.',
            'exits': {'east': 'nf_willow', 'west': 'nf_mushroom'},
            'mobs': ['forest_toad', 'mossy_slime']},
           {'id': 'nf_willow',
            'title': 'Willow Marsh',
            'desc': 'Old willows trail their leaves into\n'
                    'black, sucking mud. The ground\n'
                    'squelches and sighs with every step.',
            'exits': {'east': 'nf_brook', 'west': 'nf_pool'},
            'mobs': ['forest_toad', 'mossy_slime']},
           {'id': 'nf_brook',
            'title': 'Forest Brook',
            'desc': 'A clear brook chatters over brown\n'
                    'stones, cold enough to ache the teeth.\n'
                    'Deer tracks dimple the muddy bank.',
            'exits': {'east': 'nf_bramble', 'west': 'nf_willow'},
            'mobs': ['forest_toad']},
           {'id': 'nf_bramble',
            'title': 'Bramble Bend',
            'desc': 'Thorny blackberry canes narrow the\n'
                    'track to 2 m wide. Fresh claw marks\n'
                    'score the dirt outside a root den.',
            'exits': {'north': 'nf_badger',
                      'south': 'nf_edge',
                      'east': 'nf_clearing',
                      'west': 'nf_brook'},
            'mobs': ['bramble_badger']},
           {'id': 'nf_clearing',
            'title': 'Pine Needle Clearing',
            'desc': 'A 10 m sun-dappled glade opens beneath\n'
                    'an ancient spruce, smelling sharply of\n'
                    'resin and damp earth. Wild bees drone\n'
                    'somewhere high in the branches.',
            'exits': {'west': 'nf_bramble', 'northeast': 'nf_deadfall'},
            'mobs': ['mossy_slime', 'bramble_badger']},
           {'id': 'nf_birch',
            'title': 'Silver Birch Stand',
            'desc': 'Pale birch trunks rise like candle\n'
                    'wax, their bark peeling in papery\n'
                    'curls. Woodpecker holes pepper the\n'
                    'oldest tree.',
            'exits': {'northwest': 'nf_fern'},
            'mobs': ['red_squirrel', 'green_woodpecker']},
           {'id': 'nf_edge',
            'title': 'Newbie Forest Edge',
            'desc': 'Tall pines filter the daylight into\n'
                    'cool green bands over a needle-strewn\n'
                    'trail. A return portal shimmers by a\n'
                    'mossy stump (type |wportal|n to return\n'
                    'to Gnosis).',
            'exits': {'north': 'nf_bramble'},
            'mobs': ['mossy_slime']}]}

MOBS = {'mossy_slime': {'key': 'mossy slime',
                 'short': 'mossy slime',
                 'aliases': ['slime', 'mossy'],
                 'level': 1,
                 'hp': 26,
                 'dmg_min': 1,
                 'dmg_max': 3,
                 'xp': 130,
                 'attack': 'engulfs',
                 'weight_kg': 7.0,
                 'sentient': False,
                 'anatomy': 'amorphous',
                 'desc': 'A damp green blob studded with pine needles and '
                         'half-digested twigs.'},
 'bramble_badger': {'key': 'bramble badger',
                    'short': 'bramble badger',
                    'aliases': ['badger'],
                    'level': 2,
                    'hp': 40,
                    'dmg_min': 2,
                    'dmg_max': 5,
                    'xp': 185,
                    'attack': 'claws',
                    'weight_kg': 11.0,
                    'sentient': False,
                    'anatomy': 'quadruped',
                    'desc': 'A grumpy 70 cm striped badger that treats the entire '
                            'footpath as a personal insult.'},
 'orc_runt': {'key': 'orc runt',
              'short': 'orc runt',
              'aliases': ['orc', 'runt'],
              'level': 3,
              'hp': 52,
              'dmg_min': 3,
              'dmg_max': 6,
              'xp': 303,
              'attack': 'clubs',
              'weight_kg': 58.0,
              'sentient': True,
              'anatomy': 'humanoid',
              'desc': 'A scrawny 1.4 m orc clutching a splintered branch and bragging '
                      'to nobody.'},
 'red_squirrel': {'key': 'red squirrel',
                  'short': 'red squirrel',
                  'aliases': ['squirrel'],
                  'level': 1,
                  'hp': 16,
                  'dmg_min': 1,
                  'dmg_max': 2,
                  'xp': 120,
                  'attack': 'bites',
                  'weight_kg': 0.4,
                  'sentient': False,
                  'anatomy': 'quadruped',
                  'desc': 'A 25 cm tuft-eared squirrel that throws pine cones with '
                          'real malice.'},
 'green_woodpecker': {'key': 'green woodpecker',
                      'short': 'green woodpecker',
                      'aliases': ['woodpecker', 'bird'],
                      'level': 1,
                      'hp': 18,
                      'dmg_min': 1,
                      'dmg_max': 3,
                      'xp': 123,
                      'attack': 'pecks',
                      'weight_kg': 0.3,
                      'sentient': False,
                      'anatomy': 'avian',
                      'desc': 'A 32 cm green bird with a red crown and a beak like a '
                              "carpenter's chisel."},
 'forest_boar': {'key': 'young forest boar',
                 'short': 'young boar',
                 'aliases': ['boar', 'pig'],
                 'level': 3,
                 'hp': 50,
                 'dmg_min': 3,
                 'dmg_max': 6,
                 'xp': 303,
                 'attack': 'gores',
                 'weight_kg': 45.0,
                 'sentient': False,
                 'anatomy': 'quadruped',
                 'desc': 'A bristly 90 cm boar with small tusks and a habit of '
                         'charging first.'},
 'wild_honeybee': {'key': 'wild honeybee swarm',
                   'short': 'honeybee swarm',
                   'aliases': ['bee', 'bees', 'honeybee', 'swarm'],
                   'level': 1,
                   'hp': 14,
                   'dmg_min': 1,
                   'dmg_max': 3,
                   'xp': 122,
                   'attack': 'stings',
                   'weight_kg': 0.2,
                   'sentient': False,
                   'anatomy': 'avian',
                   'desc': 'A buzzing knot of wild bees that treats every visitor as a '
                           'bear.'},
 'pine_marten': {'key': 'pine marten',
                 'short': 'pine marten',
                 'aliases': ['marten'],
                 'level': 2,
                 'hp': 32,
                 'dmg_min': 2,
                 'dmg_max': 4,
                 'xp': 185,
                 'attack': 'bites',
                 'weight_kg': 1.6,
                 'sentient': False,
                 'anatomy': 'quadruped',
                 'desc': 'A sleek 50 cm marten with a cream throat and quick, clever '
                         'paws.'},
 'tawny_owl': {'key': 'tawny owl',
               'short': 'tawny owl',
               'aliases': ['owl', 'bird'],
               'level': 2,
               'hp': 30,
               'dmg_min': 2,
               'dmg_max': 4,
               'xp': 185,
               'attack': 'rakes',
               'weight_kg': 0.6,
               'sentient': False,
               'anatomy': 'avian',
               'desc': 'A round-headed owl with a 90 cm wingspan and talons built for '
                       'mice.'},
 'red_fox': {'key': 'red fox',
             'short': 'red fox',
             'aliases': ['fox'],
             'level': 2,
             'hp': 34,
             'dmg_min': 2,
             'dmg_max': 4,
             'xp': 185,
             'attack': 'snaps at',
             'weight_kg': 6.5,
             'sentient': False,
             'anatomy': 'quadruped',
             'desc': "A russet fox with a white-tipped brush and a thief's easy "
                     'confidence.'},
 'stag_beetle': {'key': 'stag beetle',
                 'short': 'stag beetle',
                 'aliases': ['beetle', 'stag'],
                 'level': 1,
                 'hp': 22,
                 'dmg_min': 1,
                 'dmg_max': 3,
                 'xp': 125,
                 'attack': 'pinches',
                 'weight_kg': 0.3,
                 'sentient': False,
                 'anatomy': 'arachnid',
                 'desc': 'A glossy 8 cm beetle whose antler-shaped jaws look far too '
                         'ambitious.'},
 'orc_runt_scout': {'key': 'orc runt scout',
                    'short': 'orc runt scout',
                    'aliases': ['scout', 'orc', 'runt'],
                    'level': 3,
                    'hp': 48,
                    'dmg_min': 3,
                    'dmg_max': 5,
                    'xp': 303,
                    'attack': 'jabs',
                    'weight_kg': 52.0,
                    'sentient': True,
                    'anatomy': 'humanoid',
                    'desc': 'A wiry 1.3 m orc with a sharpened stick and a stolen '
                            'cooking pot for a helmet.'},
 'forest_toad': {'key': 'forest toad',
                 'short': 'forest toad',
                 'aliases': ['toad'],
                 'level': 1,
                 'hp': 20,
                 'dmg_min': 1,
                 'dmg_max': 2,
                 'xp': 122,
                 'attack': 'slaps',
                 'weight_kg': 0.7,
                 'sentient': False,
                 'anatomy': 'quadruped',
                 'desc': 'A warty brown toad squatting in the mud like a disapproving '
                         'landlord.'},
 'cave_bat_pup': {'key': 'cave bat',
                  'short': 'cave bat',
                  'aliases': ['bat'],
                  'level': 1,
                  'hp': 18,
                  'dmg_min': 1,
                  'dmg_max': 3,
                  'xp': 123,
                  'attack': 'bites',
                  'weight_kg': 0.2,
                  'sentient': False,
                  'anatomy': 'avian',
                  'desc': 'A small brown bat with a 30 cm wingspan and a shrill, '
                          'offended squeak.'}}
