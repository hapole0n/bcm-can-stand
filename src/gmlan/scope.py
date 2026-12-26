"""A photo of an oscilloscope as a measuring instrument.

The photo is taken at an angle. The four corners of the graticule are known, so the picture can be turned into the view
straight from the front, with 120 pixels per division. After that time runs along x, voltage along y, and the dotted
grid is the ruler. Reading the bits is the job of trace.py.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

PX = 120  # pixels per division in the flat picture
PULSE_BODY = (2.35, 3.45)  # rows between the top of the pulses and the zero line, in divisions from the top
TABLE = Path("data") / "scope_photos.json"
Point = tuple[float, float]


def perspective(source: Sequence[Point], target: Sequence[Point]) -> tuple[float, ...]:
    """Eight coefficients of the projective map that takes the four target points to the four source points."""
    rows, values = [], []
    for (u, v), (x, y) in zip(source, target, strict=True):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        values += [u, v]
    return tuple(np.linalg.solve(np.array(rows, float), np.array(values, float)))


@dataclass(frozen=True, slots=True)
class Shot:
    """A photo of the screen together with the settings that are printed on it.

    burst is the part of the screen, in divisions, where a frame of the high speed bus covers the pulses of the
    other channel. trigger is the place of the dotted vertical line in the middle. Both hide evidence.
    """

    name: str
    photo: Path
    corners: tuple[Point, Point, Point, Point]
    us_per_div: float
    volts_per_div: float | None
    divisions: tuple[float, float]
    burst: tuple[float, float] | None = None
    trigger: tuple[float, float] | None = None

    @classmethod
    def load(cls, name: str, root: Path | str = ".") -> Shot:
        """Read a shot from data/scope_photos.json of the repository."""
        table = json.loads((Path(root) / TABLE).read_text(encoding="utf-8"))
        if name not in table["shots"]:
            raise KeyError(f"no shot named {name!r}, known are: {', '.join(table['shots'])}")
        shot, grid = table["shots"][name], table["graticule"]
        corners = tuple((float(x), float(y)) for x, y in shot["corners"])
        burst, trigger = (tuple(shot[key]) if shot.get(key) else None for key in ("burst", "trigger"))
        divisions = (grid["divisions_wide"], grid["divisions_high"])
        photo = Path(root) / shot["photo"]
        return cls(name, photo, corners, shot["us_per_div"], shot["volts_per_div"], divisions, burst, trigger)

    def flat(self) -> Image.Image:
        """The screen seen straight from the front, 120 pixels per division."""
        width, height = (round(d * PX) for d in self.divisions)
        target = [(0, 0), (width, 0), (width, height), (0, height)]
        with Image.open(self.photo) as photo:
            return photo.convert("RGB").transform(
                (width, height),
                Image.Transform.PERSPECTIVE,
                perspective(self.corners, target),
                Image.Resampling.BICUBIC,
            )

    def us(self, pixels: float) -> float:
        """Width in the flat picture to microseconds."""
        return pixels / PX * self.us_per_div

    def px(self, us: float) -> float:
        """Microseconds to width in the flat picture."""
        return us / self.us_per_div * PX

    def volts(self, pixels: float) -> float:
        """Height in the flat picture to volts."""
        if self.volts_per_div is None:
            raise ValueError("the volts per division are not legible on this photo")
        return pixels / PX * self.volts_per_div


def names(root: Path | str = ".") -> list[str]:
    """Names of all shots in the table."""
    return list(json.loads((Path(root) / TABLE).read_text(encoding="utf-8"))["shots"])


def grid_pitch(flat: Image.Image, window: tuple[float, float] | None = None) -> float:
    """Distance of the dotted vertical lines in pixels, measured in a part of the screen.

    It would be 120 everywhere if the corners were clicked perfectly and the lens drew straight lines. The grid is
    the better ruler for time, so the bit time is given relative to the pitch found here.
    """
    a = np.asarray(flat, float).mean(2)[int(0.15 * PX) : int(1.25 * PX)]
    x0, x1 = (0, a.shape[1]) if window is None else (int(window[0] * PX), int(window[1] * PX))
    lines = np.median(a, axis=0) + a.mean(0)
    reach = 14
    padded = np.pad(lines, reach, mode="edge")
    lines = (lines - np.median(np.lib.stride_tricks.sliding_window_view(padded, 2 * reach + 1), axis=1))[x0:x1]
    columns = np.arange(len(lines))
    best = (-np.inf, float(PX), 0.0)
    for pitch in np.arange(PX * 0.98, PX * 1.02, 0.1):
        offsets = np.arange(0, pitch, 0.5)
        at = offsets[:, None] + pitch * np.arange(int((len(lines) - pitch) // pitch) + 1)[None]
        scores = np.interp(at, columns, lines).mean(1)
        if scores.max() > best[0]:
            best = (float(scores.max()), float(pitch), float(offsets[scores.argmax()]))
    _, pitch, offset = best
    numbers, centres = [], []
    for k, at in enumerate(np.arange(offset, len(lines) - 8, pitch)):
        near = columns[max(int(at) - 7, 0) : int(at) + 9]
        weight = np.clip(lines[near] - 0.4 * lines[near].max(), 0, None)
        if weight.sum() > 0:
            numbers.append(k)
            centres.append(float((near * weight).sum() / weight.sum()))
    return float(np.polyfit(numbers, centres, 1)[0]) if len(numbers) > 2 else pitch


def line_row(flat: Image.Image, columns: Sequence[int], rows: tuple[float, float]) -> float:
    """Row of the middle of a level line, for example the zero line. rows are given in divisions from the top."""
    strip = np.asarray(flat, float)[:, list(columns), 1].mean(1)
    at = np.arange(int(rows[0] * PX), int(rows[1] * PX))
    weight = np.clip(strip[at] - np.median(strip[at]) - 0.4 * np.ptp(strip[at]), 0, None)
    return float((at * weight).sum() / weight.sum())


def top_row(flat: Image.Image, columns: Sequence[int], rows: tuple[float, float], pen_px: float = 4.0) -> float:
    """Row of the highest edge of a burst that is drawn as a solid block."""
    strip = np.asarray(flat, float)[:, list(columns), 1].mean(1)[int(rows[0] * PX) : int(rows[1] * PX)]
    half = (strip.max() + strip.min()) / 2
    return int(rows[0] * PX) + int(np.flatnonzero(strip > half)[0]) + pen_px / 2


def burst_us(shot: Shot, flat: Image.Image, window: tuple[float, float], pen_px: float = 4.0) -> float:
    """Length of a burst whose single bits are too narrow to be told apart, from its first to its last edge.

    pen_px is the thickness of the drawn line. Half of it sticks out on either side of the burst.
    """
    a = np.asarray(flat, float)[int(PULSE_BODY[0] * PX) : int(PULSE_BODY[1] * PX)]
    green = np.median(a[:, :, 1] - a[:, :, 2], axis=0)[int(window[0] * PX) : int(window[1] * PX)]
    plateau = np.percentile(green, 90)
    middle = int(np.flatnonzero(green > 0.8 * plateau).mean())

    def crossing(side: np.ndarray) -> float:
        """Distance from the middle to the place where the brightness is halfway to the background."""
        half = (plateau + side.min()) / 2
        i = int(np.flatnonzero(side < half)[0])
        return i - 1 + float((side[i - 1] - half) / (side[i - 1] - side[i]))

    return shot.us(crossing(green[middle::-1]) + crossing(green[middle:]) - pen_px)
