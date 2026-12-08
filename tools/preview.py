"""Generate the Steam Workshop preview images for Quality Ammo Boxes.

Each preview is a 512x512 PNG: three ammo box sprites fanned over a generated,
blurred dark-purple "game UI" background, with the title in a bold monospace font
from the game and a thick black outline. The sprites are cut from the installed
game's textures, at the position the game's item XML gives for each box, so only
boxes that still ship can appear. The output is deterministic: a fixed random seed
and no metadata in the PNG.

Usage: python -I tools/preview.py "<Barotrauma install dir>" [--out DIR]
"""

from __future__ import annotations

import argparse
import random
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_DIR / "docs" / "workshop" / "previews"

SIZE = 512
BACKGROUND_SEED = 20261206
TITLE_FONT = Path("Content") / "Fonts" / "SourceCodePro-Semibold.otf"
DLC_DIR = Path("DLC") / "Home & Harbor"
MODDIR_TOKEN = "%moddir%"
OUTLINE_RGB = (0, 0, 0)

# Fan layout, in output pixels: (center x, center y, rotation in degrees
# counter-clockwise, sprite scale). The middle box sits highest and in front, as in the
# original mod's preview.
FAN = (
    (132, 218, 14.0, 1.75),
    (384, 218, -14.0, 1.75),
    (256, 142, 0.0, 1.85),
)
TITLE_BOTTOM_MARGIN = 26
TITLE_SIZE = 62
SUBTITLE_SIZE = 36
LINE_GAP = 2
OUTLINE_WIDTH = 5


class PreviewError(Exception):
    """Raised when the game data does not contain what a preview needs."""


@dataclass(frozen=True)
class Preview:
    """One preview image: the file name, the boxes to show and the title lines.

    `boxes` lists (item identifier, folder under the game dir to search for its XML),
    in the order left, right, middle of the fan.
    """

    filename: str
    boxes: tuple[tuple[str, Path], ...]
    subtitle: str | None


BASE_ITEMS = Path("Content") / "Items" / "Weapons"
DLC_ITEMS = DLC_DIR / "Content" / "Items" / "Weapons"

PREVIEWS = (
    Preview(
        filename="quality-ammo-boxes.png",
        boxes=(
            ("pulselaserammobox", BASE_ITEMS),
            ("pulselaserammoboxtrilaser", BASE_ITEMS),
            ("coilgunammobox", BASE_ITEMS),
        ),
        subtitle=None,
    ),
    Preview(
        filename="quality-ammo-boxes-hh.png",
        boxes=(
            ("swarmtorpedoammobox_antiarmor", DLC_ITEMS),
            ("swarmtorpedoammobox_incendiary", DLC_ITEMS),
            ("swarmtorpedoammobox_explosive", DLC_ITEMS),
        ),
        subtitle="H&H add-on",
    ),
)


def resolve_texture(game_dir: Path, xml_path: Path, texture: str) -> Path:
    """Return the file a `<Sprite texture=...>` value points at.

    A leading `%ModDir%` means the Home & Harbor folder, a path starting with
    `Content/` is relative to the game folder, and any other path is relative to the
    item XML's folder.
    """
    normalized = texture.replace("\\", "/")
    if normalized.lower().startswith(MODDIR_TOKEN):
        return game_dir / DLC_DIR / normalized[len(MODDIR_TOKEN) :].lstrip("/")
    if normalized.startswith("Content/"):
        return game_dir / normalized
    return xml_path.parent / normalized


def load_sprite(game_dir: Path, search_dir: Path, identifier: str) -> Image.Image:
    """Cut the box sprite for `identifier` out of its texture, as the item XML says."""
    for xml_path in sorted((game_dir / search_dir).rglob("*.xml")):
        try:
            root = ET.parse(xml_path).getroot()
        except ET.ParseError:
            continue
        for item in root.iter("Item"):
            sprite = item.find("Sprite")
            if item.get("identifier") != identifier or sprite is None:
                continue
            texture = sprite.get("texture")
            rect = sprite.get("sourcerect")
            if texture is None or rect is None:
                raise PreviewError(f"{identifier}: sprite has no texture or sourcerect")
            x, y, w, h = (int(part) for part in rect.split(","))
            texture_path = resolve_texture(game_dir, xml_path, texture)
            with Image.open(texture_path) as sheet:
                return sheet.convert("RGBA").crop((x, y, x + w, y + h))
    raise PreviewError(
        f"no item {identifier!r} with a sprite under {game_dir / search_dir}"
    )


def make_background(rng: random.Random) -> Image.Image:
    """Return a dark, blurred purple backdrop with a few soft UI-like blocks."""
    image = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    for row in range(SIZE):
        shade = row / SIZE
        draw.line(
            [(0, row), (SIZE, row)],
            fill=(
                int(18 + 14 * shade),
                int(10 + 6 * shade),
                int(34 + 26 * (1 - abs(shade - 0.45) * 1.6)),
            ),
        )
    palette = (
        (72, 52, 120),
        (120, 52, 70),
        (52, 92, 140),
        (150, 96, 48),
        (60, 40, 96),
        (40, 120, 110),
    )
    for _ in range(26):
        w = rng.randint(24, 120)
        h = rng.randint(14, 80)
        x = rng.randint(-10, SIZE - w // 2)
        y = rng.randint(-10, SIZE - h // 2)
        color = rng.choice(palette)
        draw.rectangle((x, y, x + w, y + h), fill=color, outline=None)
        draw.rectangle(
            (x + 3, y + 3, x + w - 3, y + 6), fill=tuple(c + 40 for c in color)
        )
    for _ in range(7):
        y = rng.randint(0, SIZE)
        draw.line([(0, y), (SIZE, y)], fill=(90, 60, 150), width=2)
    blurred = image.filter(ImageFilter.GaussianBlur(6))
    dark = Image.new("RGB", (SIZE, SIZE), (10, 6, 20))
    return Image.blend(blurred, dark, 0.6)


def paste_box(
    canvas: Image.Image, sprite: Image.Image, spec: tuple[int, int, float, float]
) -> None:
    """Scale, rotate and paste one box sprite with a soft drop shadow."""
    cx, cy, angle, scale = spec
    size = (round(sprite.width * scale), round(sprite.height * scale))
    scaled = sprite.resize(size, Image.Resampling.LANCZOS)
    rotated = scaled.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    shadow = Image.new("RGBA", rotated.size, (0, 0, 0, 0))
    shadow.putalpha(rotated.getchannel("A").point(lambda a: a * 110 // 255))
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    left = cx - rotated.width // 2
    top = cy - rotated.height // 2
    canvas.paste(shadow, (left + 3, top + 6), shadow)
    canvas.paste(rotated, (left, top), rotated)


def text_height(text: str, font: ImageFont.FreeTypeFont) -> int:
    """Return the outlined height of one title line."""
    _, top, _, bottom = font.getbbox(text, stroke_width=OUTLINE_WIDTH)
    return int(bottom - top)


def draw_line(
    canvas: Image.Image, text: str, font: ImageFont.FreeTypeFont, top: int
) -> None:
    """Draw one centered, outlined title line whose glyphs start at `top`."""
    draw = ImageDraw.Draw(canvas)
    left, text_top, right, bottom = (
        int(edge)
        for edge in draw.textbbox((0, 0), text, font=font, stroke_width=OUTLINE_WIDTH)
    )
    x = (SIZE - (right - left)) // 2 - left
    y = top - text_top
    draw.text(
        (x, y),
        text,
        font=font,
        fill=OUTLINE_RGB,
        stroke_width=OUTLINE_WIDTH,
        stroke_fill=OUTLINE_RGB,
    )
    # Fill the letters with a white-to-lavender gradient, like the original's title.
    # One pixel of stroke on the fill makes the semibold font read as bold.
    mask = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(mask).text(
        (x, y), text, font=font, fill=255, stroke_width=1, stroke_fill=255
    )
    gradient = Image.new("RGB", canvas.size)
    gradient_draw = ImageDraw.Draw(gradient)
    glyph_top = y + text_top
    glyph_height = max(1, bottom - text_top)
    for row in range(max(0, glyph_top), min(SIZE, y + bottom)):
        t = min(1.0, max(0.0, (row - glyph_top) / glyph_height))
        gradient_draw.line(
            [(0, row), (SIZE, row)],
            fill=(255 - int(34 * t), 255 - int(30 * t), 255 - int(6 * t)),
        )
    canvas.paste(gradient, (0, 0), mask)


def render(game_dir: Path, preview: Preview) -> Image.Image:
    """Build one preview image."""
    canvas = make_background(random.Random(BACKGROUND_SEED))
    sprites = [load_sprite(game_dir, folder, ident) for ident, folder in preview.boxes]
    # Paint the side boxes first so the middle one overlaps them.
    for sprite, spec in zip(sprites, FAN, strict=True):
        paste_box(canvas, sprite, spec)
    font_path = game_dir / TITLE_FONT
    title_font = ImageFont.truetype(str(font_path), TITLE_SIZE)
    lines = [("Quality", title_font), ("Ammo Boxes", title_font)]
    if preview.subtitle:
        lines.append(
            (preview.subtitle, ImageFont.truetype(str(font_path), SUBTITLE_SIZE))
        )
    heights = [text_height(text, font) for text, font in lines]
    top = SIZE - TITLE_BOTTOM_MARGIN - sum(heights) - LINE_GAP * (len(lines) - 1)
    for (text, font), height in zip(lines, heights, strict=True):
        draw_line(canvas, text, font, top)
        top += height + LINE_GAP
    return canvas


def main(argv: list[str] | None = None) -> int:
    """Write both previews and print their sizes."""
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0] if __doc__ else ""
    )
    parser.add_argument("game_dir", type=Path, help="Barotrauma install folder")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output folder")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        for preview in PREVIEWS:
            image = render(args.game_dir, preview)
            target = args.out / preview.filename
            image.save(target, format="PNG", optimize=True)
            print(
                f"{target}: {image.width}x{image.height}, {target.stat().st_size} bytes"
            )
    except (PreviewError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
