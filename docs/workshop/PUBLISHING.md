# Publishing to the Steam Workshop

The in-game steps for Barotrauma 1.15.34.1, for two packages: the base and the Home & Harbor add-on. UI
names in quotes are the game's English texts, cited as `EnglishVanilla.xml:<line>` (in
`<Barotrauma>/Content/Texts/English/`). Names marked *(Steam)* are Steam's own web pages, not game texts.
The two filelist notes below are carried over from earlier Workshop publishes; check them on the
first publish.

| | Base | Add-on |
|---|---|---|
| Folder | `QualityAmmoBoxes/` | `QualityAmmoBoxesHH/` |
| Title (= package name) | `Quality Ammo Boxes - H&H Updated` | `Quality Ammo Boxes H&H - Home & Harbor Boxes` |
| Description | `quality-ammo-boxes.bbcode` | `quality-ammo-boxes-hh.bbcode` |
| Preview | `previews/quality-ammo-boxes.png` | `previews/quality-ammo-boxes-hh.png` |
| Tags | "Item", "Weapons" | "Item", "Weapons" |

Files are in `docs/workshop/`. Names and ids per package are in `workshop.json`.

## Before you start

- [ ] The boot test passes with the exact packages you are about to publish. Don't upload before it does.
- [ ] Build both packages from the installed game and verify them:

  ```sh
  .venv/Scripts/python -I tools/build.py "<Barotrauma>" --workshop
  .venv/Scripts/python -I tests/verify.py "<Barotrauma>" --workshop
  ```

  The packages are written to `build/workshop/`. The verifier must print no failures.
- [ ] The previews are in `docs/workshop/previews/`, each 512x512 and under 1 MB (the game refuses a
  larger one, `EnglishVanilla.xml:230`). Regenerate them with `tools/preview.py` if the game's art changed.
- [ ] Copy `build/workshop/QualityAmmoBoxes/` and `build/workshop/QualityAmmoBoxesHH/` into
  `<Barotrauma>/LocalMods/`. Replace any older copies completely, including the old single
  "Quality Ammo Boxes (Updated)" package.
- [ ] Do the final boot test from those LocalMods copies: both enabled, load a campaign, check that the boxes
  show quality and that the add-on loads with the DLC.

### Two things the publish button does to the filelist

- **The Title becomes the package name.** Leave the Title exactly as the package name, with a plain `&`
  (the table above). The published copy's filelist gets `name` = the Title.
- **The LocalMods filelist is rewritten.** After a publish the game saves the LocalMods filelist again
  with the new `steamworkshopid`. The rewrite drops XML comments and sets `gameversion` to the running
  game. So copy back only the `steamworkshopid`, never the whole file.
- **Form edits to Mod version are saved back too.** After a publish the game rewrites the LocalMods
  filelist (including `modversion` if it was changed in the form), so compare it with `workshop.json`
  and copy back only the `steamworkshopid` and `modversion`.

## 1. Publish the base first, as Hidden

1. Main menu: "Mods" (`EnglishVanilla.xml:177`).
2. The "Publish" tab (`EnglishVanilla.xml:277`).
3. Under "Not published" (`EnglishVanilla.xml:285`), select **Quality Ammo Boxes - H&H Updated**.
4. Fill in the form:

| Field | Text key | Value |
|---|---|---|
| "Preview Image", "Browse..." | `EnglishVanilla.xml:205-206` | `docs/workshop/previews/quality-ammo-boxes.png` |
| "Title" | `EnglishVanilla.xml:201` | Leave it: `Quality Ammo Boxes - H&H Updated` |
| "Description" | `EnglishVanilla.xml:202` | Paste all of `docs/workshop/quality-ammo-boxes.bbcode` |
| "Mod version" | `EnglishVanilla.xml:283` | Check it reads the package's `modversion` from `workshop.json` |
| "Tags" | `EnglishVanilla.xml:203`, `240`, `9471` | "Item", "Weapons" |
| "Visibility" | `EnglishVanilla.xml:259`, `263` | "Hidden" |

5. Press "Publish item" (`EnglishVanilla.xml:215`). On success the game says "... is now available in the
   Steam Workshop!" (`EnglishVanilla.xml:227`). If the item needs the Workshop legal agreement, accept it.

## 2. Copy the base id back to the repo

Open `<Barotrauma>/LocalMods/QualityAmmoBoxes/filelist.xml` and copy its `steamworkshopid="..."` value
into the base entry's `steamworkshopid` in `workshop.json`. Change nothing else. Then rebuild with
`tools/build.py "<Barotrauma>" --workshop`, run the `--workshop` verifier, and copy the rebuilt folders
into LocalMods again, so a rebuild keeps the id and a later update updates this item instead of making a new
one.

## 3. Publish the add-on, as Hidden

1. In `docs/workshop/quality-ammo-boxes-hh.bbcode`:
   - delete the first line, the `<!-- TODO(owner): confirm add-on tested in play -->` comment, once the
     add-on has been played, and only then. If it has not been played, do not publish the add-on page with
     a tested claim;
   - replace every `BASE_PAGE_URL` with the base page's URL
     (`https://steamcommunity.com/sharedfiles/filedetails/?id=<base id>`).
2. Check nothing is left: `grep -n "TODO\|BASE_PAGE_URL" docs/workshop/*.bbcode` prints nothing.
3. Publish **Quality Ammo Boxes H&H - Home & Harbor Boxes** as in step 1: its own preview
   (`quality-ammo-boxes-hh.png`) and description, tags "Item", "Weapons", visibility "Hidden". For "Mod
   version", check it reads the package's `modversion` from `workshop.json`.
4. Copy its `steamworkshopid` from `<Barotrauma>/LocalMods/QualityAmmoBoxesHH/filelist.xml` into the add-on
   entry of `workshop.json` (step 2), rebuild, verify, and copy the rebuilt folders to LocalMods again.
   Without the id in `workshop.json`, the next build publishes the add-on as a new item.
5. On the add-on's Steam page, use "Add/Remove Required Items" *(Steam)* to add the base package as a
   required item. This is a page setting only; the packages do not depend on each other and need no load order.

## 4. Subscribe test

1. "Mods", then "Installed mods" (`EnglishVanilla.xml:275`). Disable the two LocalMods copies first.
2. The game installs the Workshop copy right after each publish, so both should already be listed.
   Subscribe to a Hidden item on Steam only if it is missing (the owner can see Hidden items). Enable the
   Workshop copies.
3. Check that the mod list shows the new names, that the base boxes show quality, and that the add-on's
   boxes appear (the DLC is installed).
4. Disable the Workshop copies and enable the LocalMods copies again for development.

## 5. Switch to Public

Set each item's visibility to Public on its Steam page *(Steam)*, or in the game: "Publish" tab, select the
item under "Published" (`EnglishVanilla.xml:284`), "Visibility" "Public" (`EnglishVanilla.xml:261`), then
"Update" (`EnglishVanilla.xml:314`).

## 6. Same day

1. Edit the base page's description on Steam so its "Home & Harbor add-on" mention links to the add-on's page
   (the base was published first, so it has no link yet).
2. Notify Azra with the drafts in [notify-authors.md](notify-authors.md): replace `<link>` with the base page's
   URL and `<addon link>` with the add-on's. Post where Azra still replies (the file explains).
3. Give Mod Support Bot the two Workshop links.
4. Record the Workshop ids in `README.md` and `CREDITS.md`, and put them in the PR description.

## Updating later

1. Bump the changed package's `modversion` in `workshop.json` (not `MOD_VERSION` in `tools/build.py`, which
   only versions the single local package), rebuild with `--workshop`, run the verifier, and copy only the
   package(s) that changed to LocalMods.
2. "Mods", "Publish" tab, select the item under "Published". Check "Mod version" reads the bumped
   version. Fill in "Change note" (`EnglishVanilla.xml:211`)
   and press "Update" (`EnglishVanilla.xml:314`).
3. Do the same for the other package if its items changed.
