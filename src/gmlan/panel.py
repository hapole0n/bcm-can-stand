"""A model of the front panel: twelve lamps, eight rocker switches and the blinking of the turn signals.

This is a simulation made for this repository. It is not the program of the stand and it does not talk to the module.
Two numbers in it are measured on the recordings of the real stand: the blink frequency and the share of time for
which the turn signals are lit (see lamps.py and docs/frames.md).
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum

BLINK_HZ = 1.54
DUTY = 0.46


class Function(StrEnum):
    """What the body control module can be told to do in this model."""

    LEFT = "left"
    RIGHT = "right"
    HAZARD = "hazard"
    POSITION = "position"
    DIPPED = "dipped"
    STOP = "stop"


@dataclass(frozen=True, slots=True)
class Lamp:
    """One lamp of the panel."""

    name: str
    kind: str
    side: str
    end: str


LAMPS = {
    lamp.name: lamp
    for lamp in (
        Lamp("L1", "turn", "left", "front"),
        Lamp("L2", "turn", "right", "front"),
        Lamp("L3", "turn", "left", "rear"),
        Lamp("L4", "turn", "right", "rear"),
        Lamp("L5", "position", "left", "front"),
        Lamp("L6", "position", "right", "front"),
        Lamp("L7", "position", "left", "rear"),
        Lamp("L8", "position", "right", "rear"),
        Lamp("L9", "dipped", "left", "front"),
        Lamp("L10", "dipped", "right", "front"),
        Lamp("L11", "stop", "left", "rear"),
        Lamp("L12", "stop", "right", "rear"),
    )
}
ROCKERS = ("L1", "L2", "L3", "L4", "L9", "L10", "L11", "L12")  # rocker 1 breaks the wire of L1, and so on


class Phase(StrEnum):
    """States of the flasher."""

    OFF = "off"
    LIT = "lit"
    DARK = "dark"


@dataclass(frozen=True, slots=True)
class Change:
    """A lamp went on or off."""

    time: float
    lamp: str
    lit: bool

    def __str__(self) -> str:
        return f"{self.time:8.3f} s  {self.lamp:<3} {'on' if self.lit else 'off'}"


class Flasher:
    """State machine of the turn signals: off, lit, dark, lit, dark, ... It does not know about broken wires."""

    def __init__(self, hz: float = BLINK_HZ, duty: float = DUTY) -> None:
        if hz <= 0 or not 0 < duty < 1:
            raise ValueError("the frequency has to be positive and the duty between 0 and 1")
        self.lit_s, self.dark_s = duty / hz, (1 - duty) / hz
        self.phase = Phase.OFF
        self.left_s = float("inf")

    def switch(self, on: bool) -> None:
        """Start with the lit phase, stop at once. Switching on twice does not restart the blinking."""
        if on and self.phase is Phase.OFF:
            self.phase, self.left_s = Phase.LIT, self.lit_s
        elif not on:
            self.phase, self.left_s = Phase.OFF, float("inf")

    def advance(self, seconds: float) -> None:
        """Move on by no more than the rest of the running phase."""
        if self.phase is Phase.OFF:
            return
        self.left_s -= seconds
        if self.left_s <= 1e-12:
            lit = self.phase is Phase.LIT
            self.phase, self.left_s = (Phase.DARK, self.dark_s) if lit else (Phase.LIT, self.lit_s)


class Panel:
    """The panel with its switches. Time moves only in advance()."""

    def __init__(self, hz: float = BLINK_HZ, duty: float = DUTY) -> None:
        self.time = 0.0
        self.flasher = Flasher(hz, duty)
        self.active: set[Function] = set()
        self.broken: set[str] = set()

    def switch(self, function: Function | str, on: bool = True) -> None:
        """Turn a function of the module on or off."""
        function = Function(function)
        (self.active.add if on else self.active.discard)(function)
        self.flasher.switch(bool(self.active & {Function.LEFT, Function.RIGHT, Function.HAZARD}))

    def rocker(self, number: int, closed: bool) -> None:
        """Break (closed=False) or restore the wire of one lamp. The module does not notice it."""
        if not 1 <= number <= len(ROCKERS):
            raise ValueError(f"there are rockers 1 to {len(ROCKERS)}, not {number}")
        (self.broken.discard if closed else self.broken.add)(ROCKERS[number - 1])

    def driven(self, lamp: Lamp) -> bool:
        """True when the module puts voltage on the output of a lamp."""
        if lamp.kind == "turn":
            asked = Function.HAZARD in self.active or Function(lamp.side) in self.active
            return asked and self.flasher.phase is Phase.LIT
        return Function(lamp.kind) in self.active

    def lamps(self) -> dict[str, bool]:
        """Which lamps are lit now."""
        return {name: self.driven(lamp) and name not in self.broken for name, lamp in LAMPS.items()}

    def advance(self, seconds: float) -> list[Change]:
        """Let time pass and report every lamp that changed because of the flasher."""
        if seconds < 0:
            raise ValueError("time does not run backwards")
        end, changes = self.time + seconds, []
        while self.time < end:
            step = min(end - self.time, self.flasher.left_s)
            before = self.lamps()
            self.flasher.advance(step)
            self.time = end if step >= end - self.time else self.time + step
            changes += [Change(self.time, name, lit) for name, lit in self.lamps().items() if lit != before[name]]
        return changes


@dataclass(frozen=True, slots=True)
class Action:
    """One line of a script: at a time, do something with a function or a rocker."""

    time: float
    verb: str
    target: str

    def apply(self, panel: Panel) -> None:
        """Carry the action out."""
        if self.verb in ("on", "off"):
            panel.switch(self.target, self.verb == "on")
        else:
            panel.rocker(int(self.target), self.verb == "close")


def parse_script(text: str) -> list[Action]:
    """Read lines like '4.4 break 1' or '0 on hazard'. Lines are separated by new lines or semicolons."""
    actions = []
    for line in text.replace(";", "\n").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 3 or parts[1] not in ("on", "off", "break", "close"):
            raise ValueError(f"expected 'time on|off|break|close target', got {line!r}")
        actions.append(Action(float(parts[0]), parts[1], parts[2]))
    return sorted(actions, key=lambda a: a.time)


def play(panel: Panel, script: Iterable[Action], seconds: float) -> Iterator[Change]:
    """Run a script and yield every change of a lamp in the order of time."""
    for action in [*script, None]:
        until = min(action.time, seconds) if action else seconds
        if until > panel.time:
            yield from panel.advance(until - panel.time)
        if action is None or action.time > seconds:
            break
        before = panel.lamps()
        action.apply(panel)
        yield from (Change(panel.time, name, lit) for name, lit in panel.lamps().items() if lit != before[name])


def sample(panel: Panel, script: Iterable[Action], times: Iterable[float]) -> list[dict[str, bool]]:
    """States of all lamps at given moments, which have to be in rising order."""
    waiting, states = list(script), []
    for time in times:
        while waiting and waiting[0].time <= time:
            action = waiting.pop(0)
            panel.advance(max(action.time - panel.time, 0))
            action.apply(panel)
        panel.advance(max(time - panel.time, 0))
        states.append(panel.lamps())
    return states
