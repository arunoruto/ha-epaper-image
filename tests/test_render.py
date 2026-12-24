"""Fitting and dithering a picture for a panel."""
from __future__ import annotations

import io

from PIL import Image
import pytest

from custom_components.epaper_image.const import PALETTES
from custom_components.epaper_image.render import render

from .conftest import picture


def _open(png: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(png))
    img.load()
    return img


@pytest.mark.parametrize("name", list(PALETTES))
def test_only_the_panel_colours(name: str) -> None:
    colors = PALETTES[name]
    img = _open(render(picture(), 800, 480, colors))
    assert img.format == "PNG"
    assert img.size == (800, 480)
    used = {color for _, color in img.convert("RGB").getcolors(len(colors))}
    assert used <= set(colors)
    assert len(used) > 1


@pytest.mark.parametrize(
    ("name", "bits"),
    [("black_white", 1), ("4_greys", 2), ("black_white_red", 2), ("7_colors", 4)],
)
def test_smallest_bit_depth(name: str, bits: int) -> None:
    png = render(picture(), 800, 480, PALETTES[name])
    # IHDR: bit depth at byte 24, colour type 3 (palette) at byte 25.
    assert (png[24], png[25]) == (bits, 3)


def test_portrait_panel_crops_the_middle() -> None:
    # Black left third, white right two thirds; a portrait crop of the middle
    # keeps both, centred.
    src = Image.new("RGB", (1500, 900), "white")
    src.paste("black", (0, 0, 500, 900))
    out = io.BytesIO()
    src.save(out, format="PNG")
    img = _open(render(out.getvalue(), 480, 800, PALETTES["black_white"])).convert("L")
    assert img.size == (480, 800)
    assert img.getpixel((5, 400)) == 0
    assert img.getpixel((475, 400)) == 255


def test_transparent_becomes_paper_white() -> None:
    png = render(picture(size=(800, 480), mode="RGBA", color=(0, 0, 0, 0)), 800, 480,
                 PALETTES["black_white"])
    assert _open(png).convert("L").getextrema() == (255, 255)


def _black_share(png: bytes, box: tuple[int, int, int, int] | None = None) -> float:
    img = _open(png).convert("L").crop(box) if box else _open(png).convert("L")
    return img.histogram()[0] / (img.width * img.height)


def test_brightness() -> None:
    # A mid grey dithers to about half black; brighter means fewer black dots.
    grey = picture(size=(200, 200), color=(128, 128, 128))
    colors = PALETTES["black_white"]
    plain = _black_share(render(grey, 200, 200, colors))
    assert 0.4 < plain < 0.6
    assert _black_share(render(grey, 200, 200, colors, brightness=1.3)) < plain - 0.15
    assert _black_share(render(grey, 200, 200, colors, brightness=0.7)) > plain + 0.15


def test_contrast() -> None:
    # Dark grey left, light grey right: more contrast makes the left side black.
    src = Image.new("RGB", (200, 200), (192, 192, 192))
    src.paste((64, 64, 64), (0, 0, 100, 200))
    out = io.BytesIO()
    src.save(out, format="PNG")
    colors = PALETTES["black_white"]
    left = (0, 0, 100, 200)

    plain = _black_share(render(out.getvalue(), 200, 200, colors), left)
    assert 0.65 < plain < 0.85
    assert _black_share(render(out.getvalue(), 200, 200, colors, contrast=2.0), left) > 0.98
    assert _black_share(render(out.getvalue(), 200, 200, colors, contrast=0.5), left) < plain - 0.1
