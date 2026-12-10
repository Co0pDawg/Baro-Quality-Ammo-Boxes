# Quality Ammo Boxes (Updated)

**This is not my original work.** The mod is
[Quality Ammo Boxes](https://steamcommunity.com/sharedfiles/filedetails/?id=2949353464) by
[Azra](https://steamcommunity.com/profiles/76561198072645889), who also made the LuaCs version,
[Quality Ammo Boxes LUA](https://steamcommunity.com/sharedfiles/filedetails/?id=2954460511).
This rebuild contains none of their files. All original design is theirs, and this comes down if
Azra asks. See [CREDITS.md](CREDITS.md).

A maintained rebuild of Quality Ammo Boxes for current Barotrauma (1.15.38.1, with the Home &
Harbor DLC). Crafted ammo boxes get quality (+10% max condition per quality level), and they count
as weapons, so the weapon quality talents (Weapon Artisan, Weaponsmith) apply when you fabricate
them.

## Documentation

Player pages are in [docs/wiki](docs/wiki/Home.md):

- [How it works](docs/wiki/Home.md): the two packages, how to get quality boxes, and side effects.
- [Base-game boxes](docs/wiki/Base-boxes.md) and [Home & Harbor boxes](docs/wiki/Home-and-Harbor-boxes.md): recipes,
  materials and unlocks.
- [Balance](docs/wiki/Balance.md): shots per box at each quality level, compared with vanilla and with the
  original mod.

## Building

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

To play from a local build, copy `QualityAmmoBoxes/` to the game's `LocalMods/` folder and enable
it. Do not run it together with the Workshop packages or the original mod.

### Two packages for the Workshop

`--workshop` builds the two packages that go on the Workshop instead of the single local one:

| Folder | Package name | Contents |
|---|---|---|
| `QualityAmmoBoxes/` | Quality Ammo Boxes - H&H Updated | The 19 base-game boxes (18 `ammobox` plus the defense bot box). Needs nothing beyond the game. |
| `QualityAmmoBoxesHH/` | Quality Ammo Boxes H&H - Home & Harbor Boxes | The 11 Home & Harbor boxes (cutting laser, swarm torpedo, Thales cannon). Needs the DLC. |

The packages hold different items, so neither needs the other and load order between them does not
matter. Players without the DLC install only the base. The old local name, "Quality Ammo Boxes
(Updated)", stays in the base package's `altnames`.

```sh
.venv/Scripts/python -I tools/build.py "D:/Steam Library/steamapps/common/Barotrauma" --workshop
.venv/Scripts/python -I tests/verify.py "D:/Steam Library/steamapps/common/Barotrauma" --workshop
```

Per-package names, `altnames` and (once published) Workshop ids are in `workshop.json`. The
verifier checks that the two packages together equal the full selected set, with no box in both.

### Build switches

| Switch | Effect |
|---|---|
| `--workshop` | Build the two Workshop packages (above) into `build/workshop/` instead of one package. Not allowed with `--no-dlc`. |
| `--quality-step F` | Max condition per quality level (default `0.1` = +10%). |
| `--no-weapon-tag` | Do not add the `weapon` tag; weapon quality talents then skip ammo boxes. |
| `--no-dlc` | Leave out the Home & Harbor boxes (needed if the DLC is not installed). |
| `--out DIR` | Output folder (default `QualityAmmoBoxes/`, or `build/workshop/` with `--workshop`). |

Pass the same switches to `tests/verify.py`.

The `weapon` tag (on by default, as in the original mod) has side effects in the base game: bots
on "Find weapon" or "Prepare for boarding" may pick up ammo boxes, and weapon holders in older subs
accept them. Without it, boxes still gain quality from the crafter's Weapons skill (a chance of +1 from
skill 50 and of +2 from skill 75, later for harder recipes; see [docs/wiki](docs/wiki/Home.md)); the defense bot box has no skill requirement, so skill does not help it.
Without the tag, Weapon Artisan and Weaponsmith no longer apply.

## Workshop

The Steam pages and previews are in `docs/workshop/`, and the publishing steps are in
[docs/workshop/PUBLISHING.md](docs/workshop/PUBLISHING.md). The previews are made by
`tools/preview.py` from your game install:

```sh
.venv/Scripts/python -I tools/preview.py "D:/Steam Library/steamapps/common/Barotrauma"
```

## Possible later add-on

Support for modded ammo boxes through LuaCs (as the original author's "Quality Ammo Boxes LUA",
Workshop item 2954460511, does) is a possible later add-on; this version is plain XML only.

## License

The code and docs in this repo (`tools/`, `tests/`, this README and `docs/`) are MIT licensed; see
`LICENSE`. The generated packages are not part of the repo: they are copied from Barotrauma's own
item files (and, for the add-on, Home & Harbor's), which belong to their owners and are not covered
by that license. The two preview PNGs in `docs/workshop/previews/` contain sprites from the game's
own art, which the MIT license does not cover either; see [CREDITS.md](CREDITS.md).
