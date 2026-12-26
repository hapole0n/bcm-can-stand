"""The blinking of the real lamps, measured on two video clips of the stand.

data/lamp_brightness.csv has the brightness of the four turn signals for every frame of the video. From it follow the
frequency, the share of time for which the lamps are lit, and the moments at which the rocker switches were used.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

TABLE = Path("data") / "lamp_brightness.csv"
FILM = Path("data") / "switches_film.csv"
TURN_SIGNALS = ("L1", "L2", "L3", "L4")
LONGEST_DARK_S = 0.8  # a turn signal that stays dark longer than this is disconnected


@dataclass(frozen=True, slots=True)
class Recording:
    """Brightness of the turn signals in one clip."""

    clip: str
    times: np.ndarray
    brightness: dict[str, np.ndarray]

    def lit(self) -> dict[str, np.ndarray]:
        """True where a lamp is brighter than halfway between its dark and its bright level."""
        states = {}
        for lamp, values in self.brightness.items():
            low, high = np.percentile(values, [10, 95])
            states[lamp] = values > (low + high) / 2
        return states

    def connected(self) -> dict[str, np.ndarray]:
        """True where a lamp takes part in the blinking, False where its rocker is open."""
        result = {}
        for lamp, lit in self.lit().items():
            at = self.times[lit]
            before = np.array([t - at[at <= t].max(initial=self.times[0]) for t in self.times])
            after = np.array([at[at >= t].min(initial=self.times[-1]) - t for t in self.times])
            result[lamp] = before + after <= LONGEST_DARK_S
        return result


def _rows(path: Path) -> list[dict[str, str]]:
    """A table with a comment in front of it."""
    return list(csv.DictReader(x for x in path.read_text(encoding="ascii").splitlines() if not x.startswith("#")))


def _recording(clip: str, rows: list[dict[str, str]]) -> Recording:
    values = {lamp: np.array([float(row[lamp]) for row in rows]) for lamp in TURN_SIGNALS}
    return Recording(clip, np.array([float(row["time_s"]) for row in rows]), values)


def load_film(root: Path | str = ".") -> Recording:
    """Read data/switches_film.csv, the film on the first screen of the README. The rockers 3 and 4 are closed in it."""
    return _recording("switches", _rows(Path(root) / FILM))


def load(root: Path | str = ".") -> dict[str, Recording]:
    """Read data/lamp_brightness.csv."""
    rows = _rows(Path(root) / TABLE)
    recordings = {}
    for clip in dict.fromkeys(row["clip"] for row in rows):
        recordings[clip] = _recording(clip, [row for row in rows if row["clip"] == clip])
    return recordings


@dataclass(frozen=True, slots=True)
class Blink:
    """Period and lit share of the turn signals, with standard errors. start_s is the first rising edge."""

    hz: float
    hz_error: float
    duty: float
    duty_error: float
    start_s: float
    edges: int

    def lit(self, times: np.ndarray | Iterable[float]) -> np.ndarray:
        """True where a square wave with these numbers is in its lit part."""
        return ((np.asarray(times) - self.start_s) * self.hz) % 1 < self.duty


def edges(recording: Recording) -> tuple[np.ndarray, np.ndarray]:
    """Moments at which connected lamps go on (first array) and off (second), between two video frames each.

    The lamps blink in step, so the same moment seen on several lamps is one observation and counts once.
    """
    middle = (recording.times[1:] + recording.times[:-1]) / 2
    lit, connected = recording.lit(), recording.connected()
    on, off = [], []
    for lamp in TURN_SIGNALS:
        both = connected[lamp][1:] & connected[lamp][:-1]
        step = np.diff(lit[lamp].astype(int))
        on.append(middle[both & (step == 1)])
        off.append(middle[both & (step == -1)])
    return np.unique(np.concatenate(on)), np.unique(np.concatenate(off))


def fit_blink(on: np.ndarray, off: np.ndarray, hz: Iterable[float] = tuple(np.arange(1.0, 2.5, 0.005))) -> Blink:
    """Straight line through the edges: the n-th one comes n periods after the first.

    A first guess of the frequency numbers the edges, least squares do the rest. The two kinds of edges share the
    period and have a start of their own. The distance of the starts is the lit time.
    """

    def turns(times: np.ndarray, frequency: float) -> np.ndarray:
        """Position of every edge inside its period, around the mean direction, in turns from -0.5 to 0.5."""
        angle = np.exp(2j * np.pi * times * frequency)
        return np.angle(angle / angle.mean()) / (2 * np.pi)

    guess = min(hz, key=lambda f: float((turns(on, f) ** 2).sum() + (turns(off, f) ** 2).sum()))
    rows, values = [], []
    for kind, times in enumerate((on, off)):
        numbers = np.round((times - times[0]) * guess - turns(times, guess) + turns(times, guess)[0])
        rows += [[n, 1.0 - kind, float(kind)] for n in numbers]
        values += list(times)
    a, b = np.array(rows), np.array(values)
    solution, *_ = np.linalg.lstsq(a, b, rcond=None)
    period, rise, fall = (float(x) for x in solution)
    spread = float(((a @ solution - b) ** 2).sum() / (len(b) - 3))
    covariance = spread * np.linalg.inv(a.T @ a)
    lit_error = np.sqrt(covariance[1, 1] + covariance[2, 2] - 2 * covariance[1, 2])
    return Blink(
        hz=1 / period,
        hz_error=float(np.sqrt(covariance[0, 0])) / period**2,
        duty=((fall - rise) / period) % 1,
        duty_error=float(lit_error) / period,
        start_s=rise % period,
        edges=len(b),
    )


def fit_start(recording: Recording, lamp: str, hz: float, duty: float) -> float:
    """Start of the first lit part, for a film too short to fit the frequency too. The middle of the best starts."""
    starts = np.arange(0, 1 / hz, 0.005)
    lit = recording.lit()[lamp]
    same = [float((Blink(hz, 0, duty, 0, s, 0).lit(recording.times) == lit).mean()) for s in starts]
    angle = np.exp(2j * np.pi * hz * starts[np.isclose(same, max(same))]).sum()
    return float(np.angle(angle) / (2 * np.pi * hz)) % (1 / hz)


def rocker_times(recording: Recording) -> dict[str, list[tuple[float, float]]]:
    """For every lamp the stretches of time in which it was disconnected."""
    gaps = {}
    for lamp, on in recording.connected().items():
        change = np.flatnonzero(np.diff(np.concatenate([[1], on.astype(int), [1]])))
        ends = np.append(recording.times, recording.times[-1])
        gaps[lamp] = [(float(ends[a]), float(ends[b])) for a, b in zip(change[::2], change[1::2], strict=True)]
    return gaps
