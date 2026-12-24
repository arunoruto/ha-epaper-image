"""Constants for E-paper Image."""
from __future__ import annotations

from typing import Final

DOMAIN: Final = "epaper_image"

# The colours each kind of panel can show, as RGB.
PALETTES: Final[dict[str, tuple[tuple[int, int, int], ...]]] = {
    "black_white": ((0, 0, 0), (255, 255, 255)),
    "4_greys": ((0, 0, 0), (85, 85, 85), (170, 170, 170), (255, 255, 255)),
    "black_white_red": ((0, 0, 0), (255, 255, 255), (255, 0, 0)),
    "black_white_yellow": ((0, 0, 0), (255, 255, 255), (255, 255, 0)),
    "black_white_red_yellow": ((0, 0, 0), (255, 255, 255), (255, 0, 0), (255, 255, 0)),
    # Spectra 6
    "6_colors": (
        (0, 0, 0), (255, 255, 255), (255, 255, 0), (255, 0, 0), (0, 0, 255), (0, 255, 0),
    ),
    # ACeP 7-colour
    "7_colors": (
        (0, 0, 0), (255, 255, 255), (0, 255, 0), (0, 0, 255), (255, 0, 0),
        (255, 255, 0), (255, 128, 0),
    ),
}

DEFAULT_PALETTE: Final = "black_white"
DEFAULT_WIDTH: Final = 800
DEFAULT_HEIGHT: Final = 480
MIN_SIZE: Final = 16
MAX_SIZE: Final = 4096
# Brightness and contrast in percent; 100 leaves the picture as it is.
DEFAULT_TONE: Final = 100
MAX_TONE: Final = 200
