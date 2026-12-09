"""Check a built Quality Ammo Boxes package against the installed game.

The game side is re-derived here on purpose, without importing tools/build.py, so a
bug in the build's selection or copying cannot also pass this check. Every generated
item must equal the current game item plus exactly the mod's change, the item set must
equal the ammo-box tag rule, and a fresh build must reproduce the output byte-for-byte.

With --workshop, checks the two Workshop packages under --out instead: the base package
holds exactly the base-game boxes and the add-on exactly the DLC boxes, with no box in
both, and each filelist.xml carries the name, modversion, altnames and steamworkshopid
that workshop.json gives.

Usage: python -I tests/verify.py "<Barotrauma install dir>" [--out DIR]
       [--quality-step F] [--no-weapon-tag] [--no-dlc | --workshop]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Mapping
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = REPO_DIR / "tools" / "build.py"
DEFAULT_OUT = REPO_DIR / "QualityAmmoBoxes"
DEFAULT_WORKSHOP_OUT = REPO_DIR / "build" / "workshop"
WORKSHOP_CONFIG = REPO_DIR / "workshop.json"
WORKSHOP_FOLDERS = {"base": "QualityAmmoBoxes", "addon": "QualityAmmoBoxesHH"}
EXPECTED_NAME = "Quality Ammo Boxes (Updated)"
EXPECTED_VERSION = "2.0.0"
AMMO_TAGS = {"ammobox", "thalescannonammo", "defensebotammo"}

# Condition-spending containers that are deliberately not ammo boxes for this mod.
EXCLUDED = {
    "alienpowercell": "alien power cell, a battery, not turret ammo",
    "fuelrod": "reactor fuel rod; vanilla already gives it <Quality>",
    "thoriumfuelrod": "reactor fuel rod; vanilla already gives it <Quality>",
    "fulguriumfuelrod": "reactor fuel rod; vanilla already gives it <Quality>",
    "fulguriumfuelrodvolatile": "reactor fuel rod; vanilla already gives it <Quality>",
    "railguncanistershell": "railgun shell (railgunammo), not an ammo box",
    "smgmagazine": "handheld magazine, not a turret ammo box",
    "hmgmagazine": "handheld magazine, not a turret ammo box",
    "assaultriflemagazine": "handheld magazine, not a turret ammo box",
    "chaosbazookacell": "handheld weapon cell (Home & Harbor), not an ammo box",
}

# (tag, attributes, text, tail, children); text and tail are whitespace-trimmed.
Canon = tuple[str, tuple[tuple[str, str], ...], str, str, tuple["Canon", ...]]
MODDIR = re.compile(r"%moddir%", re.IGNORECASE)
MODVERSION_RE = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


def low(el: ET.Element) -> dict[str, str]:
    """Return the element's attributes with lowercased names and trimmed values."""
    return {k.lower(): v.strip() for k, v in el.attrib.items()}


def canonical(el: ET.Element, with_tail: bool = False) -> Canon:
    """Return a comparable form: lowercased names, trimmed values and text.

    Comments are dropped. The tail (text after the element, inside its parent) is
    kept for children, so text anywhere inside an item is compared.
    """
    attrs = tuple(sorted(low(el).items()))
    text = (el.text or "").strip()
    tail = (el.tail or "").strip() if with_tail else ""
    kids = tuple(canonical(c, True) for c in el if isinstance(c.tag, str))
    return (el.tag.lower(), attrs, text, tail, kids)


def norm_tags(value: str) -> str:
    """Normalise a tags value for comparison, keeping each tag's case and order."""
    return ",".join(t.strip() for t in value.split(",") if t.strip())


def expected_canon(item: Canon, dlc_name: str | None, weapon_tag: bool) -> Canon:
    """Return the canonical game item with the mod's changes other than <Quality>."""

    def rewrite(node: Canon) -> Canon:
        tag, attrs, text, tail, kids = node
        if dlc_name is not None:
            target = f"%ModDir:{dlc_name}%"
            attrs = tuple((k, MODDIR.sub(lambda _: target, v)) for k, v in attrs)
        return (tag, attrs, text, tail, tuple(rewrite(k) for k in kids))

    tag, attrs, text, tail, kids = rewrite(item)
    out = []
    for k, v in attrs:
        if k == "tags":
            v = norm_tags(v)
            names = [t.lower() for t in v.split(",")]
            if weapon_tag and "weapon" not in names:
                v = f"{v},weapon" if v else "weapon"
        out.append((k, v))
    return (tag, tuple(out), text, tail, kids)


def normalise_generated(item: Canon) -> Canon:
    """Normalise the top-level tags attribute of a generated item."""
    tag, attrs, text, tail, kids = item
    attrs = tuple((k, norm_tags(v) if k == "tags" else v) for k, v in attrs)
    return (tag, attrs, text, tail, kids)


def listed_items(root: ET.Element) -> list[str]:
    """Return the `file` values of <Item> entries in a package list."""
    return [
        low(e)["file"]
        for e in root
        if isinstance(e.tag, str) and e.tag.lower() == "item" and "file" in low(e)
    ]


def game_files(game_dir: Path, include_dlc: bool) -> list[tuple[Path, str | None]]:
    """Return (item file, DLC package name or None) in the game's package order."""
    vanilla = ET.parse(game_dir / "Content/ContentPackages/Vanilla.xml").getroot()
    files: list[tuple[Path, str | None]] = [
        (game_dir / f, None) for f in listed_items(vanilla)
    ]
    if include_dlc:
        for filelist in sorted((game_dir / "DLC").glob("*/filelist.xml")):
            root = ET.parse(filelist).getroot()
            name = low(root).get("name", "")
            for f in listed_items(root):
                match = MODDIR.match(f)
                if match:
                    path = filelist.parent / f[match.end() :].lstrip("/")
                else:
                    path = game_dir / f
                files.append((path, name))
    return files


def items_under(root: ET.Element) -> Iterator[tuple[str, ET.Element]]:
    """Yield (identifier, element) for game items under the root or an <Override>."""
    for child in root:
        if not isinstance(child.tag, str):
            continue
        if child.tag.lower() == "override":
            yield from items_under(child)
        elif "identifier" in low(child):
            yield low(child)["identifier"].lower(), child


def generated_items(root: ET.Element) -> tuple[list[tuple[str, ET.Element]], list[str]]:
    """Return a generated file's items and any structure problems.

    The file must be <Items> holding exactly one <Override> that holds only item
    definitions with an identifier, and no text outside them.
    """
    problems = []
    kids = [c for c in root if isinstance(c.tag, str)]
    if root.tag.lower() != "items" or (root.text or "").strip():
        problems.append(
            f"root is <{root.tag}> with text {root.text!r}, not bare <Items>"
        )
    if len(kids) != 1 or kids[0].tag.lower() != "override":
        problems.append(f"root holds {[c.tag for c in kids]}, not one <Override>")
    items = []
    for override in kids:
        if (override.text or "").strip() or (override.tail or "").strip():
            problems.append(f"text around or inside <{override.tag}>")
        if override.tag.lower() != "override":
            continue
        for child in override:
            if not isinstance(child.tag, str):
                continue
            ident = low(child).get("identifier", "")
            if child.tag.lower() == "override" or not ident:
                problems.append(f"<{child.tag}> without an identifier in <Override>")
            else:
                items.append((ident.lower(), child))
            if (child.tail or "").strip():
                problems.append(f"text after <{child.tag}> in <Override>")
    return items, problems


def game_items(
    game_dir: Path, include_dlc: bool
) -> dict[str, tuple[ET.Element, str | None]]:
    """Return the effective definition of every item; later definitions win."""
    found: dict[str, tuple[ET.Element, str | None]] = {}
    for path, dlc in game_files(game_dir, include_dlc):
        for ident, el in items_under(ET.parse(path).getroot()):
            found[ident] = (el, dlc)
    return found


def is_ammo_box(el: ET.Element) -> bool:
    """Apply the selection rule: non-variant and tagged with an ammo-box tag."""
    attrs = low(el)
    tags = {t.strip().lower() for t in attrs.get("tags", "").split(",")}
    return "variantof" not in attrs and bool(tags & AMMO_TAGS)


def spends_condition(el: ET.Element) -> bool:
    """Return True if an <ItemContainer> has an OnUse effect lowering condition."""
    for container in el:
        if not isinstance(container.tag, str):
            continue
        if container.tag.lower() != "itemcontainer":
            continue
        for effect in container.iter():
            if not isinstance(effect.tag, str) or effect.tag.lower() != "statuseffect":
                continue
            attrs = low(effect)
            if attrs.get("type", "").lower() != "onuse":
                continue
            try:
                if float(attrs.get("condition", "0")) < 0:
                    return True
            except ValueError:
                continue
    return False


def check_quality(item: Canon, quality_step: float) -> str | None:
    """Return an error if `item` is not exactly the mod's <Quality> block."""
    tag, attrs, text, tail, kids = item
    if tag != "quality" or attrs or text or tail or len(kids) != 1:
        return f"last child is not a bare <Quality> with one stat: {item}"
    stat_tag, stat_attrs, stat_text, stat_tail, stat_kids = kids[0]
    stat = dict(stat_attrs)
    if (
        stat_tag != "qualitystat"
        or stat_kids
        or stat_text
        or stat_tail
        or set(stat) != {"stattype", "value"}
    ):
        return f"unexpected quality stat: {kids[0]}"
    if stat["stattype"] != "Condition":
        return f"quality stattype {stat['stattype']!r} is not Condition"
    try:
        value = float(stat["value"])
    except ValueError:
        return f"quality value {stat['value']!r} is not a number"
    if not math.isclose(value, quality_step):
        return f"quality value {value} != {quality_step}"
    return None


def compare_trees(built: Path, fresh: Path) -> list[str]:
    """Return differences between two output folders, byte for byte."""
    a = {p.relative_to(built).as_posix(): p for p in built.rglob("*") if p.is_file()}
    b = {p.relative_to(fresh).as_posix(): p for p in fresh.rglob("*") if p.is_file()}
    out = [f"stale: {r} missing from {built}" for r in sorted(set(b) - set(a))]
    out += [f"stale: {r} not made by a fresh build" for r in sorted(set(a) - set(b))]
    out += [
        f"stale: {r} differs from a fresh build"
        for r in sorted(set(a) & set(b))
        if a[r].read_bytes() != b[r].read_bytes()
    ]
    return out


def rebuild(
    game_dir: Path,
    quality_step: float,
    weapon_tag: bool,
    include_dlc: bool,
    dest: Path,
    workshop: bool = False,
) -> None:
    """Run tools/build.py into `dest` with the given switches."""
    cmd = [sys.executable, "-I", str(BUILD_SCRIPT), str(game_dir), "--out", str(dest)]
    cmd += ["--quality-step", repr(quality_step)]
    if not weapon_tag:
        cmd.append("--no-weapon-tag")
    if not include_dlc:
        cmd.append("--no-dlc")
    if workshop:
        cmd.append("--workshop")
    subprocess.run(cmd, check=True, timeout=300, capture_output=True)


def stale(
    game_dir: Path,
    out_dir: Path,
    quality_step: float,
    weapon_tag: bool,
    include_dlc: bool,
    workshop: bool,
) -> list[str]:
    """Rebuild into a temp folder and return differences from `out_dir`."""
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "out"
        try:
            rebuild(game_dir, quality_step, weapon_tag, include_dlc, fresh, workshop)
        except subprocess.CalledProcessError as err:
            stderr = (err.stderr or b"").decode("utf-8", "replace").strip()
            return [f"staleness rebuild failed: {stderr}"]
        except subprocess.TimeoutExpired:
            return ["staleness rebuild timed out"]
        return compare_trees(out_dir, fresh)


def base_meta(game_dir: Path) -> dict[str, str]:
    """Return the filelist attributes every package shares, from the game."""
    vanilla_xml = ET.parse(game_dir / "Content/ContentPackages/Vanilla.xml").getroot()
    return {
        "corepackage": "false",
        "gameversion": low(vanilla_xml).get("gameversion", ""),
    }


def check_package(
    game_dir: Path,
    out_dir: Path,
    wanted_meta: Mapping[str, str],
    game: Mapping[str, tuple[ET.Element, str | None]],
    selected: set[str],
    quality_step: float,
    weapon_tag: bool,
) -> tuple[list[str], dict[str, ET.Element]]:
    """Check one package folder; return (failures, generated items by identifier).

    Checks the filelist (exact attributes, entries == files on disk), LF endings,
    file structure, and every selected item against the game item plus the mod
    change. The item set itself is left to the caller.
    """
    failures: list[str] = []
    try:
        filelist = ET.parse(out_dir / "filelist.xml").getroot()
    except (OSError, ET.ParseError) as err:
        return [f"filelist.xml: cannot parse: {err}"], {}
    meta = low(filelist)
    if filelist.tag.lower() != "contentpackage" or meta != wanted_meta:
        failures.append(f"filelist root {filelist.tag} {meta} != {wanted_meta}")

    listed = listed_items(filelist)
    on_disk = {
        p.relative_to(out_dir).as_posix()
        for p in out_dir.rglob("*")
        if p.is_file() and p.name != "filelist.xml"
    }
    rels = [f.removeprefix("%ModDir%/") for f in listed]
    malformed = any(not f.startswith("%ModDir%/") for f in listed)
    if malformed or len(set(rels)) != len(rels):
        failures.append(f"filelist entries malformed or repeated: {listed}")
    if set(rels) != on_disk:
        failures.append(f"filelist {sorted(rels)} != files on disk {sorted(on_disk)}")
    for p in out_dir.rglob("*"):
        if p.is_file() and b"\r" in p.read_bytes():
            failures.append(f"{p.relative_to(out_dir).as_posix()}: CR line endings")

    built: dict[str, ET.Element] = {}
    for rel in rels:
        try:
            root = ET.parse(out_dir / rel).getroot()
        except (OSError, ET.ParseError) as err:
            failures.append(f"{rel}: cannot parse: {err}")
            continue
        items, problems = generated_items(root)
        failures += [f"{rel}: {p}" for p in problems]
        for ident, el in items:
            if ident in built:
                failures.append(f"{ident}: defined twice")
            if "variantof" in low(el):
                failures.append(f"{ident}: variant in output")
            built[ident] = el

    dlc_dirs = {
        low(ET.parse(f).getroot()).get("name", ""): f.parent
        for f in (game_dir / "DLC").glob("*/filelist.xml")
    }
    for ident in sorted(set(built) & selected):
        source, dlc = game[ident]
        gen = canonical(built[ident])
        if not gen[4]:
            failures.append(f"{ident}: no children")
            continue
        problem = check_quality(gen[4][-1], quality_step)
        if problem:
            failures.append(f"{ident}: {problem}")
        if any(c.tag.lower() == "quality" for c in source if isinstance(c.tag, str)):
            failures.append(f"{ident}: game item already has <Quality>")
        want = expected_canon(canonical(source), dlc, weapon_tag)
        got = normalise_generated((*gen[:4], gen[4][:-1]))
        if got != want:
            failures.append(f"{ident}: differs from the game item plus the mod change")
        if dlc is not None:
            prefix = f"%ModDir:{dlc}%/"
            for node in built[ident].iter():
                for value in node.attrib.values():
                    if value.startswith(prefix):
                        target = (
                            dlc_dirs.get(dlc, game_dir / "missing")
                            / value[len(prefix) :]
                        )
                        if not target.is_file():
                            failures.append(f"{ident}: {value} does not resolve")
    return failures, built


def unlisted_containers(
    game: Mapping[str, tuple[ET.Element, str | None]], selected: set[str]
) -> list[str]:
    """Return a failure per condition-spending item that is not selected or EXCLUDED."""
    failures = []
    for ident, (el, _) in sorted(game.items()):
        if "variantof" in low(el) or not spends_condition(el):
            continue
        if ident in EXCLUDED and ident in selected:
            failures.append(f"{ident}: both selected and EXCLUDED")
        elif ident not in EXCLUDED and ident not in selected:
            failures.append(
                f"{ident}: spends condition like an ammo box but is neither "
                "selected nor in EXCLUDED"
            )
    return failures


def set_difference(label: str, got: set[str], want: set[str]) -> list[str]:
    """Return a failure if `got` differs from `want`, naming extra and missing."""
    if got == want:
        return []
    return [
        f"{label}item set differs: extra {sorted(got - want)}, "
        f"missing {sorted(want - got)}"
    ]


def check(
    game_dir: Path,
    out_dir: Path,
    quality_step: float = 0.1,
    weapon_tag: bool = True,
    include_dlc: bool = True,
    staleness: bool = True,
) -> tuple[list[str], list[str]]:
    """Run every check and return (failures, generated identifiers)."""
    game = game_items(game_dir, include_dlc)
    selected = {i for i, (el, _) in game.items() if is_ammo_box(el)}
    wanted_meta = {
        "name": EXPECTED_NAME,
        "modversion": EXPECTED_VERSION,
        **base_meta(game_dir),
    }
    failures, built = check_package(
        game_dir, out_dir, wanted_meta, game, selected, quality_step, weapon_tag
    )
    failures += set_difference("", set(built), selected)
    failures += unlisted_containers(game, selected)
    if staleness:
        failures += stale(
            game_dir, out_dir, quality_step, weapon_tag, include_dlc, False
        )
    return failures, sorted(built)


def workshop_meta(config_path: Path) -> dict[str, dict[str, str]]:
    """Return the filelist attributes workshop.json asks for, per package key.

    altnames and steamworkshopid are expected only when non-empty. Raises OSError,
    ValueError, KeyError or TypeError on an unreadable or malformed config.
    """
    data = json.loads(config_path.read_text(encoding="utf-8"))
    wanted: dict[str, dict[str, str]] = {}
    for key in WORKSHOP_FOLDERS:
        entry = data[key]
        modversion = entry["modversion"]
        if not isinstance(modversion, str) or not MODVERSION_RE.fullmatch(modversion):
            raise ValueError(f"{key!r} modversion {modversion!r} is malformed")
        meta = {"name": str(entry["name"]), "modversion": modversion}
        altnames = ",".join(entry["altnames"])
        if altnames:
            meta["altnames"] = altnames
        if entry["steamworkshopid"]:
            meta["steamworkshopid"] = str(entry["steamworkshopid"])
        wanted[key] = meta
    return wanted


def check_workshop(
    game_dir: Path,
    out_dir: Path,
    quality_step: float = 0.1,
    weapon_tag: bool = True,
    staleness: bool = True,
    config_path: Path = WORKSHOP_CONFIG,
) -> tuple[list[str], dict[str, list[str]]]:
    """Check both Workshop packages under `out_dir`.

    Returns (failures, generated identifiers per WORKSHOP_FOLDERS key). The base
    package must hold exactly the selected base-game boxes and no %ModDir: path, the
    add-on exactly the selected DLC boxes, and no box may be in both.
    """
    try:
        wanted = workshop_meta(config_path)
    except (OSError, ValueError, KeyError, TypeError) as err:
        return [f"{config_path}: cannot read workshop config: {err!r}"], {}
    game = game_items(game_dir, True)
    selected = {i for i, (el, _) in game.items() if is_ammo_box(el)}
    want_sets = {
        "base": {i for i in selected if game[i][1] is None},
        "addon": {i for i in selected if game[i][1] is not None},
    }
    shared = base_meta(game_dir)
    failures: list[str] = []
    built: dict[str, set[str]] = {}
    for key, folder in WORKSHOP_FOLDERS.items():
        package_dir = out_dir / folder
        found, items = check_package(
            game_dir,
            package_dir,
            {**wanted[key], **shared},
            game,
            selected,
            quality_step,
            weapon_tag,
        )
        failures += [f"{folder}: {f}" for f in found]
        built[key] = set(items)
        failures += set_difference(f"{folder}: ", built[key], want_sets[key])
    for path in sorted((out_dir / WORKSHOP_FOLDERS["base"]).rglob("*")):
        if path.is_file() and b"%moddir:" in path.read_bytes().lower():
            rel = path.relative_to(out_dir).as_posix()
            failures.append(f"{rel}: %ModDir: path in the base package")
    both = built["base"] & built["addon"]
    if both:
        failures.append(f"in both packages: {sorted(both)}")
    failures += set_difference("union: ", built["base"] | built["addon"], selected)
    failures += unlisted_containers(game, selected)
    if staleness:
        failures += stale(game_dir, out_dir, quality_step, weapon_tag, True, True)
    return failures, {key: sorted(idents) for key, idents in built.items()}


def main(argv: list[str] | None = None) -> int:
    """Run the checks from the command line; return 1 on any failure."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("game_dir", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--quality-step", type=float, default=0.1)
    parser.add_argument("--no-weapon-tag", action="store_true")
    parser.add_argument("--no-dlc", action="store_true")
    parser.add_argument("--workshop", action="store_true")
    args = parser.parse_args(argv)
    if args.workshop:
        if args.no_dlc:
            print("error: --no-dlc cannot be used with --workshop", file=sys.stderr)
            return 1
        failures, per_package = check_workshop(
            args.game_dir,
            args.out or DEFAULT_WORKSHOP_OUT,
            args.quality_step,
            not args.no_weapon_tag,
        )
        counts = [f"{WORKSHOP_FOLDERS[k]} {len(v)}" for k, v in per_package.items()]
        checked = sum(len(v) for v in per_package.values())
        for failure in failures:
            print("FAIL", failure)
        print(
            f"{checked} items checked ({', '.join(counts)}), {len(failures)} failures"
        )
        return 1 if failures else 0
    failures, idents = check(
        args.game_dir,
        args.out or DEFAULT_OUT,
        args.quality_step,
        not args.no_weapon_tag,
        not args.no_dlc,
    )
    for failure in failures:
        print("FAIL", failure)
    print(f"{len(idents)} items checked, {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
