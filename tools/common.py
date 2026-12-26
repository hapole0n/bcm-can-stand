"""Paths and small helpers shared by the scripts that draw the pictures."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "style"))

import film  # noqa: E402
import numpy as np  # noqa: E402
import okna as o  # noqa: E402
import ostre  # noqa: E402
from okna import Box, Screen  # noqa: E402
from PIL import Image  # noqa: E402

ASSETS = ROOT / "docs" / "assets"
DIARY = ROOT / "docs" / "diary"
PHOTOS = ROOT / "docs" / "photos"
FOOTAGE = ROOT / "footage"  # the films of the release, they are not in the repository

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


def clip(name: str, w: int, h: int, start: float = 0, seconds: float = 60, fps: int = 10, **crop) -> list[Image.Image]:
    """Frames of a film of the release, cut for a box of w x h units."""
    return ostre.klip(FOOTAGE / name, start, seconds, fps, w, h, ostrosc=crop.pop("sharpen", 0.25), **crop)


def sharp(path: Path, w: int, h: int, cx: float = 0.5, cy: float = 0.5, zoom: float = 1.0) -> Image.Image:
    """A photo cut for a box of w x h units."""
    return ostre.kadr(Image.open(path), w, h, cx, cy, zoom)


def photo(path: Path, box: tuple[int, int, int, int] | None = None) -> Image.Image:
    """Open a photo and cut a part out of it."""
    picture = Image.open(path).convert("RGB")
    return picture.crop(box) if box else picture


def marker(s: Screen, x: int, y: int, colour, r: int = 3) -> None:
    """A small square that marks a corner."""
    s.d.rectangle([x - r, y - r, x + r, y + r], outline=o.BLACK, fill=None)
    s.d.rectangle([x - r + 1, y - r + 1, x + r - 1, y + r - 1], outline=colour)


__all__ = ["ASSETS", "DIARY", "FIELD_COLOURS", "FOOTAGE", "PHOTOS", "ROOT", "Box", "Image", "Screen", "clip"]
__all__ += ["field_kind", "film", "marker", "np", "o", "ostre", "photo", "sharp"]
