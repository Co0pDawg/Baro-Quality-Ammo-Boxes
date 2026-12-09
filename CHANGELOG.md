# Changelog

Versions are per Workshop package: each package's `modversion` is in `workshop.json`.

## Home & Harbor add-on 2.0.2 (game 1.15.38.1)

- Re-synced the Cutting Laser ammo boxes with the 1.15.38.1 hotfix. The previously published copy
  (2.0.1) held the older item definitions, so enabling it reverted the hotfix:
  - `cuttinglaserammo_basic`: burn damage 40 → 45, burn and laceration penetration 0.2 → 0.3.
  - `cuttinglaserammo_antiarmor`: gains the `hit_structure_burstglow` hit particle colour.
- `gameversion` is now 1.15.38.1.
- Each package now has its own `modversion` in `workshop.json`; `--workshop` writes it and
  `tests/verify.py --workshop` checks it. `MOD_VERSION` only versions the single local package.
- The version in the repo was 2.0.0 while the published add-on read 2.0.1 (changed in the publish form);
  this release moves the repo to 2.0.2, past what is published.

## Base package 2.0.0 (not re-released)

No item changed in 1.15.38.1, so the published base stays at 2.0.0. `gameversion` is used only for the
multiplayer file-hash check, not to block loading, so the published copy keeps working on 1.15.38.1.
Its next release can pick up the new `gameversion`.

## 2.0.0

First Workshop release: base package (19 boxes, no DLC needed) and the Home & Harbor add-on (11 boxes).
