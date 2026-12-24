"""Turn a picture into one an e-paper panel can show."""
from __future__ import annotations

import io

from PIL import Image, ImageEnhance, ImageOps


def render(
    data: bytes,
    width: int,
    height: int,
    colors: tuple[tuple[int, int, int], ...],
    brightness: float = 1.0,
    contrast: float = 1.0,
) -> bytes:
    """Fit a picture to the panel and dither it to the panel's colours.

    The picture fills the panel and is cropped in the middle where the aspect
    ratios differ. Transparent parts become white, like paper. ``brightness``
    and ``contrast`` are Pillow enhancement factors (1.0 leaves the picture
    as it is), applied before dithering. Returns a
    palette PNG with only ``colors`` in it, at the smallest bit depth that
    holds them.
    """
    with Image.open(io.BytesIO(data)) as source:
        if "A" in source.getbands():
            with Image.new("RGBA", source.size, "white") as paper:
                flat = Image.alpha_composite(paper, source.convert("RGBA"))
        else:
            flat = source.convert("RGB")
    with flat:
        fitted = ImageOps.fit(flat.convert("RGB"), (width, height), Image.Resampling.LANCZOS)
    for enhancer, factor in ((ImageEnhance.Brightness, brightness), (ImageEnhance.Contrast, contrast)):
        if factor != 1.0:
            with fitted:
                fitted = enhancer(fitted).enhance(factor)
    with Image.new("P", (1, 1)) as palette:
        palette.putpalette([channel for color in colors for channel in color])
        with fitted:
            dithered = fitted.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG)
    out = io.BytesIO()
    with dithered:
        dithered.save(out, format="PNG", optimize=True)
    return out.getvalue()
