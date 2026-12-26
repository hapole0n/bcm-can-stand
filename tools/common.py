"""Paths and small helpers shared by the scripts that draw the pictures."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "style"))

import film  # noqa: E402
import numpy as np  # noqa: E402
import okna as o  # noqa: E402
from okna import Box, Screen  # noqa: E402
from PIL import Image  # noqa: E402

ASSETS = ROOT / "docs" / "assets"
DIARY = ROOT / "docs" / "diary"
PHOTOS = ROOT / "docs" / "photos"

FIELD_COLOURS = {
    "SOF": (128, 128, 128),
    "ID": (16, 82, 206),
    "flags": (128, 128, 128),
    "DLC": (196, 118, 34),
    "byte": (0, 128, 128),
    "CRC": (122, 59, 150),
    "ACK": (26, 152, 80),
}


def field_kind(name: str) -> str:
    """Group of a field of gmlan.wire.Decoded: SOF, ID, flags, DLC, byte, CRC or ACK."""
    if name.startswith("ID") and name != "IDE":
        return "ID"
    if name.startswith("byte"):
        return "byte"
    return name if name in ("SOF", "DLC", "CRC", "ACK") else "flags"


def dithered(picture: Image.Image, w: int, h: int, colours: int = 24, strength: float = 22) -> Image.Image:
    """A picture resized to w x h and reduced to a few colours."""
    small = picture.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    return film.dither_all(np.asarray(small)[None], colours, strength)[0]


def photo(path: Path, box: tuple[int, int, int, int] | None = None) -> Image.Image:
    """Open a photo and cut a part out of it."""
    picture = Image.open(path).convert("RGB")
    return picture.crop(box) if box else picture


def marker(s: Screen, x: int, y: int, colour, r: int = 3) -> None:
    """A small square that marks a corner."""
    s.d.rectangle([x - r, y - r, x + r, y + r], outline=o.BLACK, fill=None)
    s.d.rectangle([x - r + 1, y - r + 1, x + r - 1, y + r - 1], outline=colour)


__all__ = ["ASSETS", "DIARY", "FIELD_COLOURS", "PHOTOS", "ROOT", "Box", "Image", "Screen", "dithered", "field_kind"]
__all__ += ["film", "marker", "np", "o", "photo"]
