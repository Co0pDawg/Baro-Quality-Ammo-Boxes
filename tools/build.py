"""Generate the Quality Ammo Boxes content package from the installed game's items.

Barotrauma's <Override> replaces a whole item, so every ammo box is copied from the
current game definition and only this mod's change is applied: a <Quality> block that
adds max condition per quality level, and (optionally) the `weapon` tag so the weapon
quality talents apply when fabricating. Rerun after every game update.

Usage: python -I tools/build.py "<Barotrauma install dir>" [--out DIR]
       [--quality-step F] [--no-weapon-tag] [--no-dlc]
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

MOD_NAME = "Quality Ammo Boxes (Updated)"
MOD_VERSION = "2.0.0"
REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_DIR / "QualityAmmoBoxes"
DEFAULT_QUALITY_STEP = 0.1

# An item is an ammo box if it carries one of these tags. Variants (variantof=...) are
# skipped: the game resolves them against the overridden parent, so they inherit it.
SELECT_TAGS = ("ammobox", "thalescannonammo", "defensebotammo")
WEAPON_TAG = "weapon"
MODDIR_RE = re.compile(re.escape("%ModDir%"), re.IGNORECASE)


def literal(text: str) -> Callable[[re.Match[str]], str]:
    """Return a re.sub replacement that inserts `text` as-is (no backslash escapes)."""
    return lambda _: text


class BuildError(Exception):
    """Raised when the game data does not fit what the build expects."""


@dataclass(frozen=True)
class SourceFile:
    """One item file from a game package list.

    `path` is the file on disk, `rel_out` its path in the output package, and
    `dlc_name` the owning DLC package name (None for the base game).
    """

    path: Path
    rel_out: str
    dlc_name: str | None


def attr_key(el: ET.Element, name: str) -> str | None:
    """Return the element's own spelling of attribute `name` (case-insensitive)."""
    lowered = name.lower()
    return next((k for k in el.attrib if k.lower() == lowered), None)


def attr(el: ET.Element, name: str) -> str | None:
    """Return the value of attribute `name` (case-insensitive), or None."""
    key = attr_key(el, name)
    return None if key is None else el.attrib[key]


def item_files(root: ET.Element) -> list[str]:
    """Return the `file` of every <Item> entry in a content package list."""
    files = []
    for entry in root:
        if entry.tag.lower() == "item":
            file = attr(entry, "file")
            if file:
                files.append(file)
    return files


def _rel_out(prefix: str, package_dir: Path, path: Path) -> str:
    try:
        rel = path.relative_to(package_dir).as_posix()
    except ValueError as err:
        raise BuildError(f"{path} is outside its package folder {package_dir}") from err
    if rel.lower().startswith("content/"):
        rel = rel[len("content/") :]
    return f"Items/{prefix}/{rel}"


def package_files(game_dir: Path, include_dlc: bool) -> list[SourceFile]:
    """List item files in load order: vanilla first, then each DLC folder by name."""
    vanilla = ET.parse(game_dir / "Content" / "ContentPackages" / "Vanilla.xml")
    sources = [
        SourceFile(game_dir / f, _rel_out("Vanilla", game_dir, game_dir / f), None)
        for f in item_files(vanilla.getroot())
    ]
    if not include_dlc:
        return sources
    for filelist in sorted((game_dir / "DLC").glob("*/filelist.xml")):
        dlc_dir = filelist.parent
        root = ET.parse(filelist).getroot()
        name = (attr(root, "name") or "").strip()
        if not name:
            raise BuildError(f"{filelist} has no package name")
        prefix = re.sub(r"[^A-Za-z0-9]+", "", dlc_dir.name) or "DLC"
        for f in item_files(root):
            path = Path(MODDIR_RE.sub(literal(dlc_dir.as_posix()), f))
            if not path.is_absolute():
                path = game_dir / path
            sources.append(SourceFile(path, _rel_out(prefix, dlc_dir, path), name))
    return sources


def top_level_items(root: ET.Element) -> Iterator[tuple[str, ET.Element]]:
    """Yield (identifier, element) for items under the root or an <Override>."""
    for child in root:
        if child.tag.lower() == "override":
            yield from top_level_items(child)
            continue
        ident = attr(child, "identifier")
        if ident:
            yield ident.lower(), child


def split_tags(value: str | None) -> list[str]:
    """Split a tags attribute into lowercased, trimmed, non-empty tags."""
    return [t.strip().lower() for t in (value or "").split(",") if t.strip()]


def is_selected(el: ET.Element) -> bool:
    """Return True for a non-variant item tagged with one of SELECT_TAGS."""
    if attr(el, "variantof") is not None:
        return False
    return any(t in SELECT_TAGS for t in split_tags(attr(el, "tags")))


def find_selected(
    game_dir: Path, include_dlc: bool
) -> list[tuple[str, SourceFile, ET.Element]]:
    """Return selected items in source-file then document order; later wins."""
    winners: dict[str, tuple[int, int, SourceFile, ET.Element]] = {}
    for file_index, source in enumerate(package_files(game_dir, include_dlc)):
        root = ET.parse(source.path).getroot()
        for doc_index, (ident, el) in enumerate(top_level_items(root)):
            winners[ident] = (file_index, doc_index, source, el)
    chosen = sorted(
        (v for v in winners.values() if is_selected(v[3])), key=lambda v: v[:2]
    )
    return [(attr(el, "identifier") or "", src, el) for _, _, src, el in chosen]


def apply_changes(
    el: ET.Element,
    quality_step: float,
    weapon_tag: bool,
    dlc_name: str | None,
) -> list[str]:
    """Apply this mod's change to one item in place and return what was applied.

    Raises BuildError if the item already has a <Quality> block.
    """
    ident = attr(el, "identifier")
    if any(c.tag.lower() == "quality" for c in el):
        raise BuildError(f"{ident} already has a <Quality> block; refusing to merge")
    applied = []
    if dlc_name is not None:
        target = f"%ModDir:{dlc_name}%"
        rewrites = 0
        for node in el.iter():
            for key, value in node.attrib.items():
                new, count = MODDIR_RE.subn(literal(target), value)
                if count:
                    node.attrib[key] = new
                    rewrites += count
        if rewrites:
            applied.append(f"%ModDir% x{rewrites}")
    if weapon_tag:
        tags_key = attr_key(el, "tags")
        if tags_key is None:
            raise BuildError(f"{ident} has no tags attribute")
        tags = el.attrib[tags_key]
        if WEAPON_TAG not in split_tags(tags):
            el.attrib[tags_key] = f"{tags},{WEAPON_TAG}" if tags.strip() else WEAPON_TAG
            applied.append("weapon tag")
    quality = ET.SubElement(el, "Quality")
    ET.SubElement(
        quality, "QualityStat", {"stattype": "Condition", "value": str(quality_step)}
    )
    applied.append(f"quality {quality_step}")
    return applied


def game_version(game_dir: Path) -> str:
    """Return the gameversion of the installed Vanilla package."""
    vanilla = ET.parse(game_dir / "Content" / "ContentPackages" / "Vanilla.xml")
    return attr(vanilla.getroot(), "gameversion") or ""


def write_xml(root: ET.Element, path: Path) -> None:
    """Write `root` as indented UTF-8 XML with LF line endings."""
    ET.indent(root, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    path.write_bytes(data.replace(b"\r\n", b"\n") + b"\n")


def build(
    game_dir: Path,
    out_dir: Path,
    quality_step: float = DEFAULT_QUALITY_STEP,
    weapon_tag: bool = True,
    include_dlc: bool = True,
) -> list[str]:
    """Write the package to `out_dir` and return the summary lines.

    Replaces `out_dir/Items` and `out_dir/filelist.xml`; nothing else in `out_dir`
    is touched. Raises BuildError on unexpected game data.
    """
    selected = find_selected(game_dir, include_dlc)
    if not selected:
        raise BuildError("no ammo boxes found in the game's package lists")
    by_file: dict[str, list[ET.Element]] = {}
    summary = []
    for ident, source, el in selected:
        applied = apply_changes(el, quality_step, weapon_tag, source.dlc_name)
        by_file.setdefault(source.rel_out, []).append(el)
        src = source.path.relative_to(game_dir).as_posix()
        summary.append(f"{ident}  {src} -> {source.rel_out}  [{', '.join(applied)}]")

    items_dir = out_dir / "Items"
    if items_dir.exists():
        shutil.rmtree(items_dir)
    for rel_out, elements in by_file.items():
        root = ET.Element("Items")
        ET.SubElement(root, "Override").extend(elements)
        write_xml(root, out_dir / rel_out)

    package = ET.Element(
        "contentpackage",
        {
            "name": MOD_NAME,
            "modversion": MOD_VERSION,
            "corepackage": "false",
            "gameversion": game_version(game_dir),
        },
    )
    for rel_out in by_file:
        ET.SubElement(package, "Item", {"file": f"%ModDir%/{rel_out}"})
    write_xml(package, out_dir / "filelist.xml")
    summary.append(
        f"Wrote {len(selected)} items in {len(by_file)} files to {out_dir} "
        f"({sum(1 for _, s, _ in selected if s.dlc_name is None)} base game, "
        f"{sum(1 for _, s, _ in selected if s.dlc_name is not None)} DLC)"
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    """Parse the command line, build, print the summary and return the exit code."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("game_dir", type=Path, help="Barotrauma install directory")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help="output dir (default: %(default)s)",
    )
    parser.add_argument(
        "--quality-step",
        type=float,
        default=DEFAULT_QUALITY_STEP,
        help="max condition gained per quality level (default: %(default)s = +10%%)",
    )
    parser.add_argument(
        "--no-weapon-tag",
        action="store_true",
        help="do not add the weapon tag (weapon quality talents then skip ammo boxes)",
    )
    parser.add_argument(
        "--no-dlc", action="store_true", help="skip DLC ammo boxes (Home & Harbor)"
    )
    args = parser.parse_args(argv)
    try:
        lines = build(
            args.game_dir,
            args.out,
            args.quality_step,
            not args.no_weapon_tag,
            not args.no_dlc,
        )
    except BuildError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
