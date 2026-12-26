"""Bits out of the flat picture of an oscilloscope screen.

Two things give the bits away. The scope draws a bright vertical line at every change of level, and a bright
horizontal line at the top of the pulse for as long as the bus is dominant. On a photo both are blurred and reach into
the next bit, so looking at every bit alone is not safe.

The reader goes the other way round. It takes a row of bits, computes how bright the picture would have to be, and
compares that with the photo. The row with the smallest difference is the answer. The brightness inside a bit depends
only on the bit itself and its two neighbours, so the best row out of 2^n is found with dynamic programming (Viterbi).
The bit time, the place of the first bit and the blur are found in the same way: the values that fit best.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import product
from math import erf

import numpy as np
from PIL import Image

from gmlan.scope import PULSE_BODY, PX, Shot, grid_pitch

LOW_SPEED_BIT_US = 30.0  # 33 333 bit/s
SCREEN = (0.12, 15.2)  # the part of the graticule that is read, without its frame, in divisions
TOP_LINE = (1.35, 1.95)  # rows where the top of the pulses can be, in divisions
UNSURE = 0.3  # bits with a smaller margin are printed as a question mark
REACH_BITS = 7  # no more than six bits pass without an edge, so this window always sees both levels

BLURS, WIDTHS, DELAYS = (0.08, 0.14, 0.2, 0.28, 0.36), (0.1, 0.15, 0.2, 0.27, 0.35), (0, 0.1, 0.2, 0.3)
NEIGHBOURS = np.array(list(product((0, 1), repeat=3)))  # the bit before, the bit itself, the bit after
DOMINANT = 1 - NEIGHBOURS

_phi = np.vectorize(lambda z: 0.5 * (1 + erf(z / 2**0.5)), otypes=[float])


@dataclass(frozen=True, slots=True)
class Evidence:
    """Brightness along the time axis, 0 dark to 1 bright, and how much each column may be trusted."""

    first_px: int
    edges: np.ndarray
    top: np.ndarray
    edges_weight: np.ndarray
    top_weight: np.ndarray


@dataclass(frozen=True, slots=True)
class Shape:
    """How the lines look on the photo, in units of one bit."""

    blur: float = 0.2  # of the ends of the top line
    width: float = 0.2  # of the vertical lines
    delay: float = 0.1  # falling edges come later than rising ones, the bus is discharged slowly


@dataclass(frozen=True, slots=True)
class Reading:
    """A row of bits with the time scale that was found. 0 is dominant (high on the single wire bus)."""

    bits: tuple[int, ...]
    margins: tuple[float, ...]
    start_px: float
    bit_px: float
    shape: Shape
    misfit: float

    def text(self, unsure: float = UNSURE) -> str:
        """The bits as characters, with a question mark where the other value fits almost as well."""
        return "".join("?" if m < unsure else str(b) for b, m in zip(self.bits, self.margins, strict=True))

    def left_px(self, index: int) -> float:
        """Column where a bit begins."""
        return self.start_px + index * self.bit_px


def _local(line: np.ndarray, reach: int, floor: float = 0.3) -> np.ndarray:
    """Scale to 0..1 against the darkest and the brightest value nearby. Quiet parts are not blown up to noise."""
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(line, reach, mode="reflect"), 2 * reach + 1)
    low, high = np.percentile(windows, 8, axis=1), windows.max(1)
    contrast = np.maximum(high - low, floor * (high - low).max())
    return np.clip((line - low) / np.maximum(contrast, 1e-9), 0, 1)


def collect(shot: Shot, flat: Image.Image, bit_px: float, screen: tuple[float, float] = SCREEN) -> Evidence:
    """Measure the two profiles on the flat picture and take away the columns that something else covers."""
    x0, x1 = (int(x * PX) for x in screen)
    weights = np.ones((2, x1 - x0))
    for place, touched in ((shot.burst, slice(0, 1)), (shot.trigger, slice(0, 2))):
        if place:
            a, b = (max(int(x * PX) - x0, 0) for x in place)
            weights[touched, a:b] = 0
    green = np.asarray(flat, float)[:, x0:x1, 1]
    reach = int(REACH_BITS * bit_px)
    edges = _local(np.median(green[int(PULSE_BODY[0] * PX) : int(PULSE_BODY[1] * PX)], axis=0), reach)
    # the row of the top line is looked for near the edges only, elsewhere the dotted grid would be taken for it
    busy = np.convolve(edges * weights[0] > 0.5, np.ones(int(6 * bit_px)), "same") > 0
    r0, r1 = (int(r * PX) for r in TOP_LINE)
    brightness = np.convolve(green[r0:r1, busy if busy.any() else slice(None)].mean(1), np.ones(9) / 9, "same")
    row = r0 + int(brightness.argmax())
    top = green[row - 4 : row + 5].mean(0) - green[row - 34 : row - 18].mean(0)
    return Evidence(x0, edges, _local(top, reach), weights[0], weights[1])


def expected(at: np.ndarray, shape: Shape) -> tuple[np.ndarray, np.ndarray]:
    """Brightness inside one bit for the eight combinations of NEIGHBOURS.

    at are places between 0 (the bit begins) and 1 (it ends). Returns the top line and the vertical lines.
    """
    before, here, after = DOMINANT.T[:, :, None]
    left = np.where((before == 1) & (here == 0), shape.delay, 0.0)
    right = 1 + np.where((here == 1) & (after == 0), shape.delay, 0.0)
    begun, ended = _phi((at - left) / shape.blur), _phi((at - right) / shape.blur)
    top = before * (1 - begun) + here * (begun - ended) + after * ended
    lines = (before != here) * np.exp(-0.5 * ((at - left) / shape.width) ** 2)
    lines = lines + (here != after) * np.exp(-0.5 * ((at - right) / shape.width) ** 2)
    return top, np.minimum(lines, 1)


def bit_costs(seen: Evidence, start: float, bit_px: float, shape: Shape) -> np.ndarray:
    """Mean squared difference between photo and model, one row per bit, one column per combination."""
    count = int((len(seen.top) - start) // bit_px)
    steps = int(np.ceil(bit_px))
    at = (np.arange(steps) + 0.5) / steps
    places = start + bit_px * (np.arange(count)[:, None] + at[None])
    columns = np.arange(len(seen.top))
    top, lines = expected(at[None], shape)
    cost = np.zeros((count, len(NEIGHBOURS)))
    for line, weight, model in ((seen.edges, seen.edges_weight, lines), (seen.top, seen.top_weight, top)):
        found = np.interp(places, columns, line)[:, None]
        trust = np.interp(places, columns, weight)[:, None]
        cost += (trust * (found - model[None]) ** 2).mean(2)
    return cost


def cheapest_row(costs: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """Viterbi search. Returns the total cost, the bits, and for every bit how much the other value would cost more."""
    n = len(costs)
    cube = costs.reshape(n, 2, 2, 2)
    forward, backward = np.zeros((n + 1, 2, 2)), np.zeros((n + 1, 2, 2))
    for k in range(n):
        forward[k + 1] = (forward[k][:, :, None] + cube[k]).min(0)
    for k in range(n - 1, -1, -1):
        backward[k] = (cube[k] + backward[k + 1][None]).min(2)
    per_value = (forward[:n] + backward[:n]).min(1)
    return float(forward[n].min()), per_value.argmin(1), np.abs(per_value[:, 0] - per_value[:, 1])


def read_bits(shot: Shot, flat: Image.Image | None = None, bit_us: float = LOW_SPEED_BIT_US) -> Reading:
    """Read the low speed channel over the whole width of the screen, quiet parts included.

    Only the nominal bit time has to be known. Where the frames are follows from the bits, see fragments.py.
    The two unknowns of the clock are the width of a bit and its phase in the middle of the edges. Taken there, and
    not at the left end of the screen, they do not depend on each other and can be searched one after the other.
    """
    nominal = shot.px(bit_us)
    seen = collect(shot, flat or shot.flat(), nominal)
    strong = seen.edges * seen.edges_weight > 0.5
    middle = float(np.flatnonzero(strong).mean()) if strong.any() else len(strong) / 2
    best: tuple[float, float, float, Shape, np.ndarray, np.ndarray] | None = None

    def attempt(phases: Iterable[float], widths: Iterable[float], shapes: Iterable[Shape]) -> None:
        nonlocal best
        for bit_px, phase, shape in product(widths, phases, shapes):
            costs = bit_costs(seen, (middle - phase * bit_px) % bit_px, bit_px, shape)
            total, bits, margins = cheapest_row(costs)
            if best is None or total / len(costs) < best[0]:
                best = total / len(costs), phase, bit_px, shape, bits, margins

    attempt(np.arange(0, 1, 0.1), nominal * np.arange(0.98, 1.0201, 0.0025), [Shape()])
    shapes = [Shape(*s) for s in product(BLURS, WIDTHS, DELAYS)]
    for finest in (1.0, 0.4):
        attempt([best[1]], [best[2]], shapes)
        phases, scales = finest * np.arange(-3, 4) * 0.03, 1 + finest * np.arange(-2, 3) * 0.001
        attempt(best[1] + phases, best[2] * scales, [best[3]])
    misfit, phase, bit_px, shape, bits, margins = best
    start = seen.first_px + (middle - phase * bit_px) % bit_px
    return Reading(tuple(int(b) for b in bits), tuple(float(m) for m in margins), start, bit_px, shape, misfit)


def bit_time(shot: Shot, flat: Image.Image, reading: Reading, first: int, last: int) -> tuple[float, float]:
    """Bit time in microseconds and its standard error, from the edges between two bits of a reading.

    A straight line goes through the centres of the vertical lines. Falling and rising edges get an offset of their
    own. The dotted grid of the same part of the screen is the ruler.
    """
    seen = collect(shot, flat, reading.bit_px)
    line, origin = seen.edges, reading.start_px - seen.first_px
    rows, centres = [], []
    for k in range(first, last + 1):
        if reading.bits[k] == reading.bits[k - 1]:
            continue
        low, high = (int(origin + reading.bit_px * (k + side * 0.45)) for side in (-1, 1))
        at = np.arange(max(low, 0), min(high + 1, len(line)))
        weight = np.clip(line[at] - 0.35, 0, None)
        if weight.sum() > 0:
            rows.append([1.0, float(k), float(reading.bits[k])])
            centres.append(float((at * weight).sum() / weight.sum()))
    if len(rows) < 6:
        raise ValueError("too few edges for a time measurement")
    a, b = np.array(rows), np.array(centres)
    solution, *_ = np.linalg.lstsq(a, b, rcond=None)
    spread = float(((a @ solution - b) ** 2).sum() / (len(b) - 3))
    error = float(np.sqrt(spread * np.linalg.inv(a.T @ a)[1, 1]))
    window = ((reading.left_px(first)) / PX, (reading.left_px(last)) / PX)
    pitch = grid_pitch(flat, window)
    return float(solution[1]) * shot.us_per_div / pitch, error * shot.us_per_div / pitch
