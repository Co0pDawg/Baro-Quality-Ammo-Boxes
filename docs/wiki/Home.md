# Quality Ammo Boxes

Ammo boxes get quality, like tools and weapons do. A higher-quality box holds more ammo.

This is a rebuild of [Quality Ammo Boxes](https://steamcommunity.com/sharedfiles/filedetails/?id=2949353464)
by [Azra](https://steamcommunity.com/profiles/76561198072645889). All original design is theirs.
See [Credits](../../CREDITS.md).

## Pages

- [Base-game boxes](Base-boxes.md): the 19 boxes in the main package.
- [Home & Harbor boxes](Home-and-Harbor-boxes.md): the 11 boxes in the add-on.
- [Balance](Balance.md): shots per box at each quality level, and what changed.

## The two packages

| Package | What it covers | Needs |
|---|---|---|
| [Quality Ammo Boxes - H&H Updated](https://steamcommunity.com/sharedfiles/filedetails/?id=3852991912) | 19 base-game boxes | The game only |
| [Quality Ammo Boxes H&H - Home & Harbor Boxes](https://steamcommunity.com/sharedfiles/filedetails/?id=3852992252) | 11 Home & Harbor boxes | The Home & Harbor DLC |

The two do not depend on each other, and their load order does not matter. Do not run them together
with Azra's original. In multiplayer the server and every player need the same packages.

There are no new items, keys, commands or settings. You use the boxes as you always did.

## What quality does

Each quality level adds 10% to the box's maximum condition. Ammo is paid for out of condition, so
the box fires more before it runs out. Quality goes from 0 (normal) to 3. A crafted box starts full.

Quality does nothing else: no extra damage, range or fire rate.

## How to get a quality box

### Craft it

Craft boxes at a fabricator as usual. Base-game boxes use the normal Fabricator. Home & Harbor boxes
use the **Fabricator (Descendants)** only.

You get quality from two things, added together, up to 3:

**1. Talents.** Each of these adds 1 level, every time:

| Talent | Who | Applies to |
|---|---|---|
| Weapon Artisan | Engineer | Items tagged as weapons, which includes every box here |
| Weaponsmith | Security Officer | Items tagged as weapons, which includes every box here |
| Loyal Assistant | Assistant | Any item with quality, for the assistant and for crew whose job matches the apprenticeship |

**2. Weapons skill.** From skill 50 you may roll +1. From skill 75, a successful +1 roll may be
followed by a second, for +2. Harder recipes need more skill. Each cell shows
"chance of at least +1 / chance of +2":

| Recipe's skill requirement | Skill 50 | Skill 60 | Skill 75 | Skill 90 | Skill 100 |
|---|---|---|---|---|---|
| 25 | 17% / 0% | 33% / 0% | 58% / 17% | 83% / 60% | 100% / 100% |
| 30 | 11% / 0% | 29% / 0% | 55% / 12% | 82% / 56% | 100% / 100% |
| 35 | 4% / 0% | 23% / 0% | 52% / 7% | 81% / 53% | 100% / 100% |
| 40 | 0% / 0% | 17% / 0% | 48% / 2% | 79% / 49% | 100% / 100% |
| 50 | 0% / 0% | 0% / 0% | 38% / 0% | 75% / 38% | 100% / 100% |
| 55 | 0% / 0% | 0% / 0% | 31% / 0% | 72% / 30% | 100% / 100% |
| 60 | 0% / 0% | 0% / 0% | 22% / 0% | 69% / 20% | 100% / 100% |
| 65 | 0% / 0% | 0% / 0% | 11% / 0% | 64% / 6% | 100% / 100% |

**A quirk of the game's dice:** even a 0% chance of +1 comes up about 1 time in 100. So any craft can
give +1 by luck, and other figures in the table can be up to one point low. A lucky +2 is far rarer,
because the +1 has to succeed first.

The defense bot box has no skill requirement, so your Weapons skill does not help it. Only talents and
that 1-in-100 luck raise it.

### Find it

Boxes placed in wrecks, enemy subs and other places that are not yours can now spawn with quality.
It gets more likely, and higher, as level difficulty rises. Friendly outposts and your own sub do
not roll quality this way.

## Reusing an empty box

Every box has a second recipe in the fabricator, listed as "(recycle)" after the box's name. It takes
an empty box, at 10% condition or less, plus materials. It needs the same or a lower Weapons skill.

Which empty box it accepts:

- Thales primers: an empty Thales primer, of any kind.
- Defense bot rounds: an empty box of defense bot rounds.
- All other boxes: any empty ammo box, except a Thales primer or defense bot rounds.

## Side effects of the weapon tag

The boxes are tagged as weapons so the weapon talents apply. The game then treats them as weapons in
two other ways:

- Bots told to "Find weapon" or "Prepare for boarding" may pick up ammo boxes.
- Weapon holders on older subs accept ammo boxes.

## Not covered

Ammo boxes added by other mods get no quality from this mod.

---
Source (game 1.15.38.1): `Content/Talents/`, the box definitions under `Content/Items/` and
`DLC/Home & Harbor/Content/Items/`, and the game's published code for the quality roll, loot quality
and condition (`Fabricator.cs`, `Quality.cs`, `AutoItemPlacer.cs`, `Item.cs`).
