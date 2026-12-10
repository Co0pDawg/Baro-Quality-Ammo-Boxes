# Balance

[Home](Home.md)

## Shots per box

Quality 0 is the same as vanilla. Vanilla ammo boxes have no quality, so they never go higher.

These numbers are worked out from the game files: maximum condition divided by the condition each
shot uses, rounded up. They were not counted in game. A real box may give one shot more or less.

### Coilgun and Double Coilgun

| Box | Condition used per shot | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|---|
| Depleted Fuel Coilgun Ammunition Box | 0.5 | 200 | 220 | 240 | 260 |
| Coilgun Ammunition Box | 0.5 | 200 | 220 | 240 | 260 |
| Physicorium Coilgun Ammunition Box | 0.5 | 200 | 220 | 240 | 260 |
| Explosive Coilgun Ammunition Box | 1.0 | 100 | 110 | 120 | 130 |
| Piercing Coilgun Ammunition Box | 0.67 | 150 | 165 | 180 | 195 |
| Coilgun Harpoon Box | 35 | 3 | 4 | 4 | 4 |

### Chaingun

| Box | Condition used per shot | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|---|
| Chaingun Ammunition Box | 0.20 | 500 | 550 | 600 | 650 |
| Physicorium Chaingun Ammunition Box | 0.20 | 500 | 550 | 600 | 650 |
| Shredder Chaingun Ammunition Box | 0.25 | 400 | 440 | 480 | 520 |

### Flak Cannon

| Box | Condition used per shot | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|---|
| Spreader Flak Shells Box | 2.5 | 40 | 44 | 48 | 52 |
| Focused Flak Shells Box | 2.5 | 40 | 44 | 48 | 52 |
| Physicorium Flak Shells Box | 2.5 | 40 | 44 | 48 | 52 |
| Explosive Flak Shells Box | 2.5 | 40 | 44 | 48 | 52 |
| Gravity Flak Shells Box | 5 | 20 | 22 | 24 | 26 |

### Pulse Laser

| Box | Condition used per shot | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|---|
| Pulse Laser Fuel Box | 2.25 | 45 | 49 | 54 | 58 |
| Pulse Tri-Laser Fuel Box | 3.5 | 29 | 32 | 35 | 38 |
| EMP Pulse Fuel Box | 2.25 | 45 | 49 | 54 | 58 |
| Overcharged Pulse Laser Fuel Box | 5 | 20 | 22 | 24 | 26 |

### Defense Bot

| Box | Condition used per shot | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|---|
| Defense Bot Ammunition Rounds | 0.5 | 200 | 220 | 240 | 260 |

### Sarissa Cutting Laser

The laser drains its box while the beam is on, so these are **seconds of beam**, not shots.

| Box | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|
| Sarissa Basic Modulator | 100 s | 110 s | 120 s | 130 s |
| Sarissa Focusing Modulator | 100 s | 110 s | 120 s | 130 s |
| Sarissa Anti-Bio Modulator | 60 s | 66 s | 72 s | 78 s |

### Swarm Torpedo Launcher

| Box | Condition used per shot | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|---|
| High-Explosive Swarm Torpedo Ammunition Box | 1 | 90 | 99 | 108 | 117 |
| Anti-Armor Swarm Torpedo Ammunition Box | 1 | 90 | 99 | 108 | 117 |
| Incendiary Swarm Torpedo Ammunition Box | 1 | 90 | 99 | 108 | 117 |
| Advanced Swarm Torpedo Ammunition Box | 1 | 90 | 99 | 108 | 117 |

### Thales Arc Cannon

| Box | Condition used per shot | Vanilla (and quality 0) | Quality 1 | Quality 2 | Quality 3 |
|---|---|---|---|---|---|
| Thales Primer | 10 | 10 | 11 | 12 | 13 |
| Thales Chaining Primer | 10 | 10 | 11 | 12 | 13 |
| Thales Focused Primer | 10 | 10 | 11 | 12 | 13 |
| Thales Ionization Primer | 10 | 10 | 11 | 12 | 13 |

## What this mod changes compared with vanilla

| Stat | Vanilla | This mod | Why |
|---|---|---|---|
| Quality on ammo boxes | None | +10% maximum condition per level, 0 to 3 | The point of the mod: skilled crafters make boxes that last longer |
| `weapon` tag | Not on these boxes | Added | So the weapon quality talents apply, as in Azra's original |
| Boxes found in wrecks and enemy subs | Always normal | Can have quality | The game does this for any item that has quality |
| Recipes, materials, prices, size, handling, damage | Current game | Unchanged | Each box is copied from the current game before the two changes above |

## What changed compared with Azra's original

Azra's mod (Workshop 2949353464) holds its own copies of 14 boxes, made for game version 1.0.8. A
copy replaces the whole item, so it also replaces every vanilla change made since.

| Topic | Azra's copies | This rebuild |
|---|---|---|
| Boxes covered | 14 | 30 (19 base game, 11 Home & Harbor) |
| Quality bonus | +10% per level | The same |
| `weapon` tag | Yes | The same |
| Flak shells | 4 condition per shot: 25 shots at quality 0 | 2.5, as in current vanilla: 40 shots |
| Holding a box | Needs both hands, no slowdown | Current vanilla: either hand, 20% slower movement while held |
| Recipes | Raw metals | Current vanilla: munition materials (see the box pages) |
| Physicorium boxes | Craftable from the start | Current vanilla: need a blueprint |
| Store prices | Older values for some boxes | Current vanilla |
| Recycle recipe | Needs an empty box of the same type | Current vanilla: any empty ammo box (defense bot rounds and Thales primers have their own rules, see [Home](Home.md)) |

### Shots, for the 14 boxes the original covered

Each cell reads "quality 0 to quality 3".

| Box | With Azra's original | With this rebuild |
|---|---|---|
| Coilgun Ammunition Box | 200 to 260 | 200 to 260 |
| Physicorium Coilgun Ammunition Box | 200 to 260 | 200 to 260 |
| Explosive Coilgun Ammunition Box | 100 to 130 | 100 to 130 |
| Piercing Coilgun Ammunition Box | 150 to 195 | 150 to 195 |
| Depleted Fuel Coilgun Ammunition Box | 200 to 260 | 200 to 260 |
| Chaingun Ammunition Box | 500 to 650 | 500 to 650 |
| Physicorium Chaingun Ammunition Box | 500 to 650 | 500 to 650 |
| Shredder Chaingun Ammunition Box | 400 to 520 | 400 to 520 |
| Pulse Laser Fuel Box | 45 to 58 | 45 to 58 |
| Pulse Tri-Laser Fuel Box | 29 to 38 | 29 to 38 |
| Spreader Flak Shells Box | 25 to 33 | 40 to 52 |
| Focused Flak Shells Box | 25 to 33 | 40 to 52 |
| Physicorium Flak Shells Box | 25 to 33 | 40 to 52 |
| Explosive Flak Shells Box | 25 to 33 | 40 to 52 |

Even a quality 3 flak box from the original holds fewer shells than a normal vanilla box today.

### The 16 boxes the original did not cover

Coilgun Harpoon Box, Gravity Flak Shells Box, EMP Pulse Fuel Box, Overcharged Pulse Laser Fuel Box, Defense Bot Ammunition Rounds, Sarissa Basic Modulator, Sarissa Focusing Modulator, Sarissa Anti-Bio Modulator, High-Explosive Swarm Torpedo Ammunition Box, Anti-Armor Swarm Torpedo Ammunition Box, Incendiary Swarm Torpedo Ammunition Box, Advanced Swarm Torpedo Ammunition Box, Thales Primer, Thales Chaining Primer, Thales Focused Primer, Thales Ionization Primer.

---
Source (game 1.15.38.1): box definitions under `Content/Items/` and `DLC/Home & Harbor/Content/Items/`;
`Content/Characters/Defensebot/Ragdolls/DefensebotDefaultRagdoll.xml` (defense bot); the game's published
`Item.cs`, `Quality.cs`, `Turret.cs` and `AutoItemPlacer.cs`; Azra's original, Workshop 2949353464,
`Items/QualityAmmo.xml`.
