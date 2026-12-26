"""The other direction: a known frame drawn as an oscilloscope screen and photographed at an angle.

Only here is the right answer known in advance, so the reader is tested on these pictures. They are simpler than real
photos: no reflections, no lens errors, one channel.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from gmlan.scope import PX, Point, Shot, perspective
from gmlan.trace import LOW_SPEED_BIT_US

DIVISIONS = (15.4, 7.4)
ZERO_ROW, HIGH_ROW = 4.03, 1.67  # rows of the two levels in divisions, as on the photos (2 V per division)
BACKGROUND, GRID, PEN = (14, 40, 104), (120, 170, 220), (214, 255, 206)
CORNERS = ((302.0, 214.0), (826.0, 650.0), (676.0, 842.0), (246.0, 452.0))  # close to the photo both-buses


def screen(
    bits: Sequence[int],
    start_us: float,
    us_per_div: float = 200.0,
    bit_us: float = LOW_SPEED_BIT_US,
    rise_us: float = 3.0,
    noise: float = 0.0,
    rng: np.random.Generator | None = None,
) -> Image.Image:
    """The flat screen, 120 pixels per division. start_us is the time of the first bit from the left edge.

    Before and after the given bits the bus is quiet (recessive, low). noise is the ripple of the level in divisions.
    """
    width, height = (round(d * PX) for d in DIVISIONS)
    picture = Image.new("RGB", (width, height), BACKGROUND)
    pen = ImageDraw.Draw(picture)
    for row in range(1, int(DIVISIONS[1]) + 1):
        for x in range(0, width, 15):
            pen.ellipse([x - 1, row * PX - 7, x + 1, row * PX - 5], fill=GRID)
    for column in range(int(DIVISIONS[0]) + 1):
        for y in range(0, height, 12):
            pen.ellipse([column * PX + 83, y, column * PX + 85, y + 2], fill=GRID)
    us = np.arange(width) * us_per_div / PX
    levels = np.concatenate([[1], np.asarray(bits), [1]])
    edges = start_us + bit_us * np.arange(len(bits) + 1)
    level = levels[np.searchsorted(edges, us, side="right")]
    drop = 1.0 - level
    keep = np.exp(-us_per_div / PX / max(rise_us, 1e-6))
    for i in range(1, width):  # the line is charged and discharged through a resistance
        drop[i] += (drop[i - 1] - drop[i]) * keep
    if noise:
        drop = drop + (rng or np.random.default_rng(0)).normal(0, noise, width)
    rows = (ZERO_ROW - (ZERO_ROW - HIGH_ROW) * drop) * PX
    pen.line([(int(x), float(y)) for x, y in enumerate(rows)], fill=PEN, width=5, joint="curve")
    return picture


def photograph(
    flat: Image.Image,
    path: Path,
    corners: Sequence[Point] = CORNERS,
    size: tuple[int, int] = (900, 1000),
    blur: float = 0.8,
    grain: float = 3.0,
    rng: np.random.Generator | None = None,
) -> Path:
    """Look at the flat screen at an angle, make it a little unsharp and noisy, and save it."""
    w, h = flat.size
    seen = flat.transform(
        size,
        Image.Transform.PERSPECTIVE,
        perspective([(0, 0), (w, 0), (w, h), (0, h)], corners),
        Image.Resampling.BICUBIC,
        fillcolor=(18, 18, 20),
    ).filter(ImageFilter.GaussianBlur(blur))
    if grain:
        values = np.asarray(seen, float) + (rng or np.random.default_rng(0)).normal(0, grain, (size[1], size[0], 3))
        seen = Image.fromarray(np.clip(values, 0, 255).astype(np.uint8))
    seen.save(path)
    return path


def shot_of(path: Path, corners: Sequence[Point] = CORNERS, us_per_div: float = 200.0) -> Shot:
    """The description of a drawn photo, ready for the reader."""
    return Shot(path.stem, path, tuple(corners), us_per_div, 2.0, DIVISIONS)
