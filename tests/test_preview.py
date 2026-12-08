"""Tests for tools/preview.py: the texture path rule, plus a real-game render."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

import preview

GAME_DIR = Path("D:/Steam Library/steamapps/common/Barotrauma")


@pytest.mark.parametrize(
    ("texture", "expected"),
    [
        (
            "%ModDir%/Content/Items/box.png",
            "game/DLC/Home & Harbor/Content/Items/box.png",
        ),
        ("%moddir%\\Content\\box.png", "game/DLC/Home & Harbor/Content/box.png"),
        ("Content/Items/Weapons/box.png", "game/Content/Items/Weapons/box.png"),
        ("box.png", "game/Content/Items/Weapons/box.png"),
    ],
    ids=["moddir", "moddir-backslash-case", "content", "relative"],
)
def test_resolve_texture(texture: str, expected: str) -> None:
    """Resolve %ModDir%, Content/ and item-relative texture paths."""
    game = Path("game")
    xml_path = game / "Content" / "Items" / "Weapons" / "box.xml"
    assert preview.resolve_texture(game, xml_path, texture) == Path(expected)


@pytest.mark.skipif(not GAME_DIR.is_dir(), reason="Barotrauma is not installed")
def test_previews_from_installed_game(tmp_path: Path) -> None:
    """Write both 512x512 previews under 1 MB, byte-identical across runs."""
    runs = []
    for name in ("first", "second"):
        out = tmp_path / name
        assert preview.main([str(GAME_DIR), "--out", str(out)]) == 0
        runs.append({p.name: p.read_bytes() for p in out.iterdir()})
    names = {p.filename for p in preview.PREVIEWS}
    assert (
        set(runs[0])
        == names
        == {
            "quality-ammo-boxes.png",
            "quality-ammo-boxes-hh.png",
        }
    )
    assert runs[0] == runs[1]
    for name in names:
        path = tmp_path / "first" / name
        assert path.stat().st_size < 1024 * 1024
        with Image.open(path) as image:
            assert image.format == "PNG"
            assert image.size == (512, 512)
