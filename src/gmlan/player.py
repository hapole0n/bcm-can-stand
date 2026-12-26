"""A virtual bus that writes a log in the format of candump.

The identifiers are the ones that were read from the photos and the clip of the stand. The bytes are those that were
seen, with three exceptions. Five low speed frames were seen only at their beginning and get zero bytes. The counter of
1F3 was seen in one step, the other steps are a guess. The counters of 0F1 and 1E1 go on in the order that fits what
was seen. How often each frame is sent could not be read, so the periods below are my choice.
The log is for trying the tools without hardware. It is not a recording.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from heapq import heapify, heappop, heappush

from gmlan.ids import Identifier
from gmlan.log import Entry
from gmlan.wire import Frame

HIGH_SPEED, LOW_SPEED = 500_000, 33_333
FRAME_END_BITS = 1 + 7 + 3  # delimiter of the acknowledge slot, end of frame, pause before the next one


@dataclass(frozen=True, slots=True)
class Message:
    """A frame that is sent again and again. data gets the number of the sending and returns the bytes."""

    identifier: str
    period_s: float
    data: Callable[[int], bytes]

    def frame(self, number: int) -> Frame:
        """The frame for one sending."""
        return Frame(Identifier.parse(self.identifier), self.data(number))


def constant(text: str) -> Callable[[int], bytes]:
    """Data that never change."""
    data = bytes.fromhex(text)
    return lambda number: data


def brake_pedal(number: int) -> bytes:
    """0F1: a counter from 0 to 3 in bits 4 and 5 of the first byte and its complement in bits 2 and 3."""
    count = number % 4
    return bytes([0x81 | count << 4 | (3 - count) << 2, 0x00, 0x00, 0x40])


def wheel_buttons(number: int) -> bytes:
    """1E1: the counter in the third byte and the same counter with a minus sign in the second."""
    count = number % 4
    return bytes([0x00, -count & 0xFF, 0x04 | count, 0x00])


def two_counters(number: int) -> bytes:
    """1F3: the two upper bits of the first two bytes count together. Seen: 40 40 00. The other steps are a guess."""
    count = number % 4 << 6
    return bytes([count, count, 0x00])


HIGH_SPEED_MESSAGES = (
    Message("0F1", 0.010, brake_pedal),
    Message("1E1", 0.030, wheel_buttons),
    Message("1F3", 0.020, two_counters),
    Message("3C9", 0.100, constant("0706000000000000")),
    Message("451", 0.020, constant("000000000000")),
)
LOW_SPEED_MESSAGES = (
    Message("1020C040", 0.250, constant("00" * 5)),
    Message("10210040", 0.200, constant("00" * 8)),
    Message("10220040", 0.200, constant("00" * 8)),
    Message("1022E040", 0.200, constant("00" * 8)),
    Message("10248040", 0.500, constant("00" * 7)),
    Message("10264040", 0.200, constant("00" * 5)),
    Message("102CA040", 0.200, constant("00" * 8)),
    Message("102CC040", 0.200, constant("00" * 8)),
    Message("106B8040", 0.200, constant("00" * 8)),
)


def bus(messages: Iterable[Message], bitrate: float, seconds: float, name: str) -> Iterator[Entry]:
    """One bus. A frame waits while the bus is busy, and of all waiting frames the lowest identifier wins.

    The time stamp is the end of the frame, when a receiver has it complete.
    """
    messages = tuple(messages)
    due = [(0.0, i, 0) for i in range(len(messages))]
    heapify(due)
    waiting: list[tuple[int, int, int]] = []
    now = 0.0
    while True:
        while due and due[0][0] <= now:
            time, i, number = heappop(due)
            heappush(waiting, (Identifier.parse(messages[i].identifier).value, i, number))
            heappush(due, (time + messages[i].period_s, i, number + 1))
        if not waiting:
            now = due[0][0]
            continue
        _, i, number = heappop(waiting)
        frame = messages[i].frame(number)
        now += (len(frame.wire_bits()) + FRAME_END_BITS) / bitrate
        if now > seconds:
            return
        yield Entry(now, name, frame)


def stand(seconds: float) -> list[Entry]:
    """Both buses of the stand, merged in the order of time."""
    high = bus(HIGH_SPEED_MESSAGES, HIGH_SPEED, seconds, "can0")
    low = bus(LOW_SPEED_MESSAGES, LOW_SPEED, seconds, "can1")
    return sorted([*high, *low], key=lambda entry: entry.time or 0.0)


def load(entries: Iterable[Entry], bitrate: float, seconds: float) -> float:
    """Share of the time for which the bus is busy, 0 to 1."""
    return sum(len(e.frame.wire_bits()) + FRAME_END_BITS for e in entries) / bitrate / seconds
