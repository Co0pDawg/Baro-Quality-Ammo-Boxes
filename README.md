# Quality Ammo Boxes (Updated)

A maintained rebuild of [Quality Ammo Boxes](https://steamcommunity.com/sharedfiles/filedetails/?id=2949353464)
for current Barotrauma. Crafted ammo boxes get quality (+10% max condition per quality level), and
they count as weapons, so the weapon quality talents (Weapon Artist, Weaponsmith) apply when you
fabricate them.

Credit for the idea and the original mod goes to its author, Steam Workshop item 2949353464. This
repo contains none of that mod's files and is not published on the Workshop.

This repo ships no item data. The mod is built from your own game install (see below), so it
always matches your game version.

## How it works

Plain XML cannot patch part of an item, so the mod overrides each ammo box with a full copy.
Instead of hand-kept copies that go stale, `tools/build.py` copies every ammo box from the
**installed game** and applies only the mod's change:

- adds `<Quality><QualityStat stattype="Condition" value="0.1" /></Quality>`;
- adds the `weapon` tag (unless already present);
- on Home & Harbor items, rewrites `%ModDir%` to `%ModDir:Home & Harbor Expansion%` so their
  textures still load from the DLC folder.

Ammo boxes are found by tag (`ammobox`, `thalescannonammo`, `defensebotammo`) in the game's own
package lists, so new boxes are picked up automatically. Variants such as
`coilgunammobox_blanks` inherit the change from their parent.

## Build, verify, deploy

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -I tools/build.py "D:/Steam Library/steamapps/common/Barotrauma"
.venv/Scripts/python -I tests/verify.py "D:/Steam Library/steamapps/common/Barotrauma"
.venv/Scripts/python -m pytest -q tests
```

The verifier fails if any generated item differs from the game item plus the mod's change, if the
set of boxes differs from the tag rule, if a condition-spending container is neither selected nor
listed in its `EXCLUDED`, or if a fresh build does not reproduce `QualityAmmoBoxes/` byte for byte.
Rebuild and verify after every game update.

To play, copy `QualityAmmoBoxes/` to the game's `LocalMods/` folder, enable it, and disable the
Workshop copy.

### Build switches

| Switch | Effect |
|---|---|
| `--quality-step F` | Max condition per quality level (default `0.1` = +10%). |
| `--no-weapon-tag` | Do not add the `weapon` tag; weapon quality talents then skip ammo boxes. |
| `--no-dlc` | Leave out the Home & Harbor boxes (needed if the DLC is not installed). |
| `--out DIR` | Output folder (default `QualityAmmoBoxes/`). |

Pass the same switches to `tests/verify.py`.

The `weapon` tag (on by default, as in the original mod) has side effects in the base game: most
monsters target `weapon`-tagged items in your sub, bots on "Find weapon" or "Prepare for boarding"
may pick up ammo boxes, and weapon holders in older subs accept them. Without it, boxes still gain
quality from the crafter's Weapons skill (from 50 a chance of +1, from 75 a chance of +2).

## Possible later add-on

Support for modded ammo boxes through LuaCs (as the original author's "Quality Ammo Boxes LUA",
Workshop item 2954460511, does) is a possible later add-on; this version is plain XML only.

## License

The code and docs in this repo (`tools/`, `tests/`, this README) are MIT licensed; see `LICENSE`.
The generated `QualityAmmoBoxes/` package is not part of the repo: it is copied from Barotrauma's
own item files (and, with the DLC switch on, Home & Harbor's), which belong to their owners and are
not covered by that license.
