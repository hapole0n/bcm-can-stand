"""A CAN 2.0 data frame as the row of bits that an oscilloscope shows.

Bits follow the convention of the standard: 0 is dominant, 1 is recessive. On the single wire bus of the stand
dominant is the high level, on the pair of the high speed bus dominant is the state with a voltage between the lines.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from gmlan.ids import Identifier

CRC_POLYNOMIAL = 0x4599
CRC_BITS = 15
STUFF_LIMIT = 5


class WireError(ValueError):
    """The row of bits cannot be a CAN data frame."""


def crc15(bits: Iterable[int]) -> int:
    """Checksum of CAN 2.0 over a row of bits, first bit first."""
    crc = 0
    for bit in bits:
        feedback = bit ^ (crc >> (CRC_BITS - 1) & 1)
        crc = crc << 1 & 0x7FFF
        if feedback:
            crc ^= CRC_POLYNOMIAL
    return crc


def to_bits(value: int, width: int) -> list[int]:
    """Number to bits, most significant first."""
    return [value >> i & 1 for i in range(width - 1, -1, -1)]


def from_bits(bits: Iterable[int]) -> int:
    """Bits to number, most significant first."""
    value = 0
    for bit in bits:
        value = value << 1 | bit
    return value


def stuff(bits: Sequence[int]) -> list[int]:
    """Insert the opposite bit after every five equal ones."""
    out: list[int] = []
    run, last = 0, None
    for bit in bits:
        out.append(bit)
        run = run + 1 if bit == last else 1
        last = bit
        if run == STUFF_LIMIT:
            last = 1 - bit
            out.append(last)
            run = 1
    return out


def unstuff(bits: Sequence[int]) -> tuple[list[int], list[int]]:
    """Take the inserted bits out. Returns the useful bits and the places where stuff bits were."""
    out: list[int] = []
    places: list[int] = []
    run, last, skip = 0, None, False
    for i, bit in enumerate(bits):
        if skip:
            if bit == last:
                raise WireError(f"six equal bits in a row at bit {i}")
            places.append(i)
            run, last, skip = 1, bit, False
            continue
        out.append(bit)
        run = run + 1 if bit == last else 1
        last = bit
        skip = run == STUFF_LIMIT
    return out, places


@dataclass(frozen=True, slots=True)
class Frame:
    """Identifier and data of one frame."""

    identifier: Identifier
    data: bytes = b""

    def __post_init__(self) -> None:
        if len(self.data) > 8:
            raise ValueError("a CAN 2.0 frame carries at most 8 bytes")

    def head_bits(self) -> list[int]:
        """Start bit, identifier, control field and data, before the checksum and without stuff bits."""
        value = self.identifier.value
        if self.identifier.extended:
            bits = [0, *to_bits(value >> 18, 11), 1, 1, *to_bits(value & 0x3FFFF, 18), 0, 0, 0]
        else:
            bits = [0, *to_bits(value, 11), 0, 0, 0]
        bits += to_bits(len(self.data), 4)
        for byte in self.data:
            bits += to_bits(byte, 8)
        return bits

    @property
    def crc(self) -> int:
        """Checksum that belongs to this frame."""
        return crc15(self.head_bits())

    def wire_bits(self, acknowledged: bool = True) -> list[int]:
        """Everything from the start bit to the acknowledge slot, with stuff bits, as seen on the bus."""
        return [*stuff(self.head_bits() + to_bits(self.crc, CRC_BITS)), 1, 0 if acknowledged else 1]

    def seconds(self, bitrate: float) -> float:
        """Time from the start bit to the end of the acknowledge slot."""
        return len(self.wire_bits()) / bitrate

    def __str__(self) -> str:
        return f"{self.identifier} [{len(self.data)}] {self.data.hex(' ').upper()}".rstrip()


@dataclass(frozen=True, slots=True)
class Field:
    """A named part of the frame. start and stop count bits on the wire, stuff bits included."""

    name: str
    start: int
    stop: int
    value: int


@dataclass(frozen=True, slots=True)
class Decoded:
    """Result of reading a row of bits."""

    frame: Frame
    crc_read: int
    acknowledged: bool
    stuff_places: tuple[int, ...]
    fields: tuple[Field, ...] = field(default=())

    @property
    def crc_ok(self) -> bool:
        """True when the checksum on the wire is the one that follows from the frame."""
        return self.crc_read == self.frame.crc


def decode(raw: Sequence[int]) -> Decoded:
    """Read one data frame from bits on the wire, starting with the start bit.

    Raises WireError when the bits break the format. A wrong checksum does not raise, see Decoded.crc_ok.
    """
    reader = _Reader(raw)
    if reader.take("SOF", 1) != 0:
        raise WireError("the first bit has to be dominant")
    base = reader.take("ID 28-18" if len(raw) > 13 else "ID", 11)
    flag = reader.take("SRR/RTR", 1)
    if reader.take("IDE", 1):
        if not flag:
            raise WireError("the SRR bit of an extended frame has to be recessive")
        identifier = Identifier(base << 18 | reader.take("ID 17-0", 18), extended=True)
        remote = reader.take("RTR", 1)
        reader.take("r1 r0", 2)
    else:
        identifier, remote = Identifier(base), flag
        reader.take("r0", 1)
    if remote:
        raise WireError("remote frames carry no data and are not read here")
    length = min(reader.take("DLC", 4), 8)
    data = bytes(reader.take(f"byte {i}", 8) for i in range(length))
    crc = reader.take("CRC", CRC_BITS)
    reader.finish_stuffing()
    if reader.take("CRC delimiter", 1, stuffed=False) != 1:
        raise WireError("the CRC delimiter has to be recessive")
    acknowledged = reader.take("ACK", 1, stuffed=False) == 0
    return Decoded(Frame(identifier, data), crc, acknowledged, tuple(reader.places), tuple(reader.fields))


class _Reader:
    """Walks along the wire bits, skips stuff bits and remembers where every field was."""

    def __init__(self, raw: Sequence[int]) -> None:
        self.raw, self.at = raw, 0
        self.run, self.last = 0, -1
        self.places: list[int] = []
        self.fields: list[Field] = []

    def _next(self) -> int:
        if self.at >= len(self.raw):
            raise WireError(f"the row of bits ends after {len(self.raw)} bits, inside the frame")
        bit = self.raw[self.at]
        self.at += 1
        return bit

    def finish_stuffing(self) -> None:
        """Swallow the stuff bit that is due after five equal bits."""
        if self.run == STUFF_LIMIT:
            place, bit = self.at, self._next()
            if bit == self.last:
                raise WireError(f"six equal bits in a row at bit {place}")
            self.places.append(place)
            self.run, self.last = 1, bit

    def take(self, name: str, count: int, stuffed: bool = True) -> int:
        value, start = 0, -1
        for _ in range(count):
            if stuffed:
                self.finish_stuffing()
            start = self.at if start < 0 else start
            bit = self._next()
            value = value << 1 | bit
            if stuffed:
                self.run = self.run + 1 if bit == self.last else 1
                self.last = bit
        self.fields.append(Field(name, start, self.at, value))
        return value
