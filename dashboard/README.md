# Vehicle card

An optional dashboard card for Ford Remote, laid out for a tablet. It shows the vehicle's picture with fuel, doors, tires, windows, oil life, odometer, battery and location around it, any dash warnings, a remote start button and a single lock/unlock button.

HACS installs the integration only, so add this card by hand.

## Add it

1. Install [button-card](https://github.com/custom-cards/button-card).
2. Copy [vehicle-card.yaml](vehicle-card.yaml) and change the entity IDs to yours (see below).
3. On your dashboard, choose **Edit > Add card > Manual** and paste it in.

## Entity IDs

The card uses renamed entities such as `lock.ford_explorer`. Ford Remote's own IDs contain the VIN, so either rename your entities to match or replace the IDs in the file. Find each one on the vehicle's device page by its name there. Names can differ slightly by language and vehicle.

| ID in the card | Name in Ford Remote |
| --- | --- |
| `device_tracker.ford_explorer` | Vehicle Tracker |
| `image.ford_explorer` | Vehicle Picture |
| `lock.ford_explorer` | Doors (lock) |
| `switch.ford_explorer_remote_start` | RC: Start |
| `sensor.ford_explorer_remote_start_time_left` | RC: Remaining Time |
| `sensor.ford_explorer_ignition` | Ignition |
| `sensor.ford_explorer_indicators` | Indicators |
| `sensor.ford_explorer_last_refresh` | Last Refresh |
| `sensor.ford_explorer_fuel` | Fuel |
| `sensor.ford_explorer_fuel_range` | Fuel Range |
| `sensor.ford_explorer_doors` | Doors (sensor) |
| `sensor.ford_explorer_tire_pressure` | Tire Pressure Monitoring System & Pressures |
| `sensor.ford_explorer_windows` | Window Positions |
| `sensor.ford_explorer_oil_life` | Oil Life |
| `sensor.ford_explorer_odometer` | Odometer |
| `sensor.ford_explorer_battery` | Battery (12V) |

The card also says "Explorer" in its title and prompts. Fuel range and odometer are labeled in miles, so change `mi` if yours report kilometers.

## Lock and unlock button

- **Locked:** reads "Unlock doors" and asks before unlocking.
- **Anything else, including an unknown status:** reads "Lock doors" and locks without asking.
- **While locking or unlocking:** ignores taps.

Unlocking only works after you turn on **Allow unlocking the doors from Home Assistant** in the integration's options. The button follows the last status Ford sent, which can lag behind the vehicle. Anyone who can reach the dashboard can use it.

Starting the vehicle also asks first. Never start it in a closed or attached garage.
