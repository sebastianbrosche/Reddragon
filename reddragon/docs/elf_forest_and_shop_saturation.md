# Elf Forest of Misty Islands and Dynamic Merchant Stock Saturation

## 1. Elf Forest of Misty Islands (`world/area_elf_forest.py`)

A large, non-grid gold-farming woodland on Misty Islands tuned for L10 to L24 players. Following Sebastian's 30 Dec 2026 design direction, the Elf Forest delivers modest XP per kill while rewarding players with rich gold drops and sellable elven valuables worth 500 to 2,000 gold each.

### Topology and Regions (68 Rooms, Zero 2x2 Grids)
- **Entry link**: Connects bidirectionally from `mis_overworld` (Mists Waystone Clearing) into `ef_misty_dock` (Misty Islands Dock and Trading Quay).
- **The Misty Islands Dock and Birch Landing** (`misty_dock`, 8 rooms): Safe harbor quay, lantern pier, tidepool dead end, coastal boardwalk, and the Mossy Stone Archway. Home to **Brannock the Dockside Armorer**.
- **Silver-Birch Glades and Misty Brook** (`silver_glades`, 16 rooms): Winding birch trails, stepping-stone brook crossings, clean southern and northern farming loops, and rewarding dead ends (Moss-Draped Root Hollow, Hidden Amber Pool).
- **Elevated Rope Tree-Bridges and Watchtowers** (`canopy_bridges`, 16 rooms): Vertical rope ladders, swaying hemp sky-bridges, an upper canopy loop, and the Ruined Elven Watchtower belfry.
- **Elven Hunter Encampments and Pavilion Ruins** (`hunter_camps`, 14 rooms): Fletching yards, field silver-forge pavilion, archery butts, sunken silver cache, and **Vespera the Traveling Fence** tucked inside a hidden smuggler hollow.
- **The Moonwell Clearing and Noble Patrol Grounds** (`moonwell_sanctum`, 14 rooms): Ancient Moonwell archway, luminous reflecting basins, Silver-Leaf Amphitheater, Noble Patrol Pavilion, waterfall grotto, and Lord Thaelen's Silverwarden Glade.

### Gold-Farming Balance
- **14 Elven Mob Species (L10 to L24)**: Elven Forest Scout, Elven Mist-Forager, Silver-Birch Bowman, Birch-Glade Skirmisher, Misty Brook Strider, Canopy Sentinel, Elven Veil-Dancer, Elven Silver-Blade, Master Elven Fletcher, Elven Mist-Weaver, Moonwell Acolyte, Canopy Warden, Noble Patrol Captain (miniboss), and Lord Thaelen the Silverwarden (boss).
- **Modest XP**: 180 to 950 XP per kill (mean 472 XP), keeping the zone distinct from power-XP grinding spots.
- **High Gold and Valuables**: 45 to 320 coin drops plus 48% to 100% drop chance on 16 elven valuables, silk armor pieces, moonstone brooches, and filigree weapons valued between **500 and 2,000 gold** each.

## 2. Dynamic Merchant Stock Saturation (`world/shop_economy.py` + `commands/systems.py`)

To prevent unlimited dumping of identical farmed loot onto a single merchant at full value, buyback offers scale down dynamically based on what that merchant already holds in `buyback_stock`.

### Saturation Curve
| Identical Copies in Stock | Multiplier |
| :--- | :--- |
| 0 copies | 100% |
| 1 copy | 85% |
| 2 copies | 70% |
| 3 copies | 55% |
| 4 copies | 42% |
| 5 copies | 30% |
| 6+ copies | 25% (floor) |

- **Mild Category Saturation**: Once a merchant holds more than 4 other items in the same category (`armor`, `weapon`, or `valuable`), an additional 3% discount per extra item applies (floored at 75% category multiplier, combined floor 25%).
- **Time Decay and Reset**: Buyback stock decays lazily by 1 unit every 15 minutes (`SATURATION_DECAY_SECONDS = 900`), or clears cleanly via `decay_merchant_stock(merchant, force_reset=True)`.
- **Player Feedback**: Plain-text merchant flavor lines explain reduced offers during `sell` and `value`, encouraging farmers to rotate between Brannock at the Misty Islands dock, Vespera in the forest hollow, and merchants on other islands.
