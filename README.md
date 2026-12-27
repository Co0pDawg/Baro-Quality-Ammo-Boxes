# Quality Ammo Boxes - H&H Updated

**This is not my original work.** The mod is
[Quality Ammo Boxes](https://steamcommunity.com/sharedfiles/filedetails/?id=2949353464) by
[Azra](https://steamcommunity.com/profiles/76561198072645889), who also made the LuaCs version,
[Quality Ammo Boxes LUA](https://steamcommunity.com/sharedfiles/filedetails/?id=2954460511).
This rebuild contains none of their files. All original design is theirs, and this comes down if
Azra asks. See [CREDITS.md](CREDITS.md).

Crafted ammo boxes get quality (+10% max condition per quality level), so a higher-quality box holds more ammo. They count
as weapons, so the weapon quality talents (Weapon Artisan, Weaponsmith) apply when you fabricate
them. A maintained rebuild of Quality Ammo Boxes for current Barotrauma (1.15.38.1, with the Home &
Harbor DLC).

<!-- screenshot: docs/images/quality-ammo-boxes.png (in-game, added later) -->

## Get it

Two packages on the Steam Workshop. They hold different items, so neither needs the other and load order between them does not matter:

- [Quality Ammo Boxes - H&H Updated](https://steamcommunity.com/sharedfiles/filedetails/?id=3852991912): the 19 base-game boxes. Needs nothing beyond the game.
- [Quality Ammo Boxes H&H - Home & Harbor Boxes](https://steamcommunity.com/sharedfiles/filedetails/?id=3852992252): the 11 Home & Harbor boxes (cutting laser, swarm torpedo, Thales cannon). Needs the Home & Harbor DLC. Players without the DLC install only the base.

Requirements:

- Barotrauma 1.15.38.1.
- Home & Harbor DLC, only for the add-on package.
- Do not run a local build together with the Workshop packages or the original mod.

To install from this repo instead, build the packages (see [For developers](#for-developers)) and copy `QualityAmmoBoxes/` (and `QualityAmmoBoxesHH/`) to the game's `LocalMods/` folder.

## What it does

Each quality level adds 10% to an ammo box's maximum condition. Ammo is paid for out of condition, so the box fires more before it runs out. Quality does nothing else: no extra damage, range or fire rate. The boxes count as weapons, so the weapon quality talents (Weapon Artisan, Weaponsmith) apply when you fabricate them, and your Weapons skill can also add quality. There are no new items, keys, commands or settings: you use the boxes as you always did.

Player pages are in [docs/wiki](docs/wiki/Home.md):

- [How it works](docs/wiki/Home.md): the two packages, how to get quality boxes, and side effects.
- [Base-game boxes](docs/wiki/Base-boxes.md) and [Home & Harbor boxes](docs/wiki/Home-and-Harbor-boxes.md): recipes,
  materials and unlocks.
- [Balance](docs/wiki/Balance.md): shots per box at each quality level, compared with vanilla and with the
  original mod.

## Testing status

- Published on the Workshop after a boot test. It has not been play-tested in game.
- A verifier (`tests/verify.py`) and unit tests (`tests/`, pytest) check every generated item against the installed game.
- Multiplayer has not been tested. In multiplayer the server and every player need the same packages.

## Compatibility and known issues

- Because the boxes count as weapons, bots on "Find weapon" or "Prepare for boarding" may pick up ammo boxes, and weapon holders in older subs accept them.
- The defense bot box has no skill requirement, so your Weapons skill does not help it.
- Not tested with Azra's LuaCs version, [Quality Ammo Boxes LUA](https://steamcommunity.com/sharedfiles/filedetails/?id=2954460511). This version is plain XML only; use one or the other.

## For developers

The repo ships no item data: `tools/build.py` copies every ammo box from the installed game and applies only the mod's change, so it matches your game version. How it works, the build switches, the two-package build and the Workshop notes are in [docs/development.md](docs/development.md). Rebuild and verify after every game update.

```sh
python -I tools/build.py "<Barotrauma install dir>"
python -I tests/verify.py "<Barotrauma install dir>"
python -m pytest -q tests
```

## License

The code and docs in this repo (`tools/`, `tests/`, this README and `docs/`) are MIT licensed; see
`LICENSE`. The generated packages are not part of the repo: they are copied from Barotrauma's own
item files (and, for the add-on, Home & Harbor's), which belong to their owners and are not covered
by that license. The two preview PNGs in `docs/workshop/previews/` contain sprites from the game's
own art, which the MIT license does not cover either; see [CREDITS.md](CREDITS.md).

<sub>🤖 Generated with [Claude Code](https://claude.com/claude-code), built with [Orc-istration](https://github.com/Co0pDawg/Orc-istration) 🧌 in [Orca ADE](https://github.com/stablyai/orca) 🐋</sub>
