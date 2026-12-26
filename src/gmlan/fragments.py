"""Frames that are cut off by the edge of the screen, and what still follows from them.

A screen of 3 ms holds about 100 bits of the low speed bus, a frame with 8 bytes has about 130. So most of the
pictures show a beginning, an end or the middle of a frame:

- a beginning gives the identifier directly, bit by bit;
- an end gives the checksum. Together with the zero bytes in front of it that is enough to look for the frame;
- a middle can only be compared with candidates.

A question mark in a row of bits stands for a bit that was not sure enough on the photo.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from gmlan.ids import Identifier
from gmlan.wire import CRC_BITS, CRC_POLYNOMIAL, STUFF_LIMIT, Decoded, Frame, WireError, decode, from_bits, unstuff

QUIET = re.compile(r"^1{6,}|[1?]{8,}")  # at the edge of the screen six are enough, stuffing forbids them in a frame
IDENTIFIER_BITS = 29
STAND_SENDER = 0x040


@dataclass(frozen=True, slots=True)
class Piece:
    """A row of bits between two quiet parts of the bus, or between a quiet part and the edge of the screen."""

    first: int
    text: str
    cut_left: bool
    cut_right: bool

    @property
    def kind(self) -> str:
        """frame, beginning, end or middle."""
        return {(False, False): "frame", (False, True): "beginning", (True, False): "end", (True, True): "middle"}[
            self.cut_left, self.cut_right
        ]


def pieces(text: str, shortest: int = 8) -> list[Piece]:
    """Cut a row of bits at the quiet parts. Six recessive bits in a row never happen inside a frame.

    The recessive bits that end a frame (delimiter after the acknowledge bit and the seven that follow) belong to the
    quiet part, so a complete frame ends with its acknowledge bit.
    """
    quiet = [m.span() for m in QUIET.finditer(text) if m.group().count("1") > STUFF_LIMIT]
    borders = [(0, 0), *quiet, (len(text), len(text))]
    found = []
    for (_, start), (stop, _) in pairwise(borders):
        if stop - start >= shortest and "0" in text[start:stop]:
            found.append(Piece(start, text[start:stop], cut_left=start == 0, cut_right=stop == len(text)))
    return found


def whole(piece: Piece) -> Decoded:
    """Decode a complete frame. Raises WireError when a bit is unsure or the format is broken."""
    if "?" in piece.text:
        raise WireError("the frame has unsure bits")
    return decode([int(c) for c in piece.text])


def beginning(piece: Piece) -> tuple[Identifier, int]:
    """Identifier of a 29-bit frame whose end is not on the screen.

    Reading stops at the first unsure bit. Returns the identifier with zeros in the unseen places and the number of
    its bits that were seen.
    """
    useful, _ = unstuff([int(c) for c in piece.text.split("?")[0]])
    if len(useful) < 15 or useful[0] != 0 or useful[12:14] != [1, 1]:
        raise WireError("not the beginning of a frame with a 29-bit identifier")
    seen = (useful[1:12] + useful[14:32])[:IDENTIFIER_BITS]
    return Identifier(from_bits(seen) << (IDENTIFIER_BITS - len(seen)), extended=True), len(seen)


@dataclass(frozen=True, slots=True)
class Tail:
    """The end of a frame."""

    crc: int
    zeros_before_crc: int
    acknowledged: bool


def ending(piece: Piece) -> Tail:
    """Take the stuff bits out of the end of a frame and find the checksum.

    How long the first run of equal bits was cannot be known, so it is left out, and so is the bit after it, which
    can be a stuff bit.
    """
    bits = [int(c) for c in piece.text.rsplit("?", 1)[-1]]
    first = next((i for i in range(1, len(bits)) if bits[i] != bits[i - 1]), len(bits))
    body = bits[first:-2]
    if len(body) < CRC_BITS + 6 or bits[-2] != 1:
        raise WireError("too few bits in front of the end of the frame")
    useful: list[int] = []
    run, last, stuffed = 1, body[0], False
    for bit in body[1:]:
        if stuffed:
            if bit == last:
                raise WireError("six equal bits in a row")
            run, last, stuffed = 1, bit, False
            continue
        useful.append(bit)
        run = run + 1 if bit == last else 1
        last = bit
        stuffed = run == STUFF_LIMIT
    data = useful[:-CRC_BITS]
    zeros = next((i for i, bit in enumerate(reversed(data)) if bit), len(data))
    return Tail(from_bits(useful[-CRC_BITS:]), zeros, bits[-1] == 0)


def frames_with_crc(
    crc: int, source: int = STAND_SENDER, priority: int = 4, lengths: Sequence[int] = range(9)
) -> list[Frame]:
    """All low speed frames of one sender that carry only zero bytes and have the given checksum."""
    found = []
    parameters = np.arange(0x2000)
    for length in lengths:
        base = Frame(Identifier.build(priority, 0, source), bytes(length)).head_bits()
        remainder = np.zeros(len(parameters), int)
        for place, bit in enumerate(base):
            value: np.ndarray | int = bit
            if 4 <= place <= 11:  # the upper eight bits of the parameter
                value = parameters >> (12 - (place - 4)) & 1
            elif 14 <= place <= 18:  # the lower five
                value = parameters >> (4 - (place - 14)) & 1
            feedback = value ^ (remainder >> (CRC_BITS - 1) & 1)
            remainder = (remainder << 1 & 0x7FFF) ^ np.where(feedback, CRC_POLYNOMIAL, 0)
        for parameter in parameters[remainder == crc]:
            found.append(Frame(Identifier.build(priority, int(parameter), source), bytes(length)))
    return found


def fits(piece: Piece, frame: Frame) -> bool:
    """True when the frame, as it looks on the wire, contains the seen bits in the right place."""
    wire = "".join(map(str, frame.wire_bits()))
    pattern = piece.text.replace("?", ".")
    if piece.cut_left and piece.cut_right:
        return re.search(pattern, wire) is not None
    if piece.cut_left:
        return re.search(pattern + "$", wire) is not None
    return re.match(pattern, wire) is not None


def zero_frames(
    parameters: Iterable[int] = range(0x2000),
    source: int = STAND_SENDER,
    priority: int = 4,
    lengths: Sequence[int] = range(9),
) -> Iterator[Frame]:
    """Low speed frames of one sender with nothing but zero bytes."""
    for parameter in parameters:
        for length in lengths:
            yield Frame(Identifier.build(priority, parameter, source), bytes(length))


@dataclass(frozen=True, slots=True)
class Finding:
    """What one piece says. The fields that the piece does not contain stay None."""

    piece: Piece
    kind: str
    identifier: Identifier | None = None
    identifier_bits: int = 0
    decoded: Decoded | None = None
    tail: Tail | None = None
    candidates: tuple[Frame, ...] = ()

    @property
    def proof(self) -> str:
        """How the result was checked."""
        if self.decoded:
            return "checksum" if self.decoded.crc_ok else "wrong checksum"
        if self.tail:
            return "checksum, one frame with zero bytes fits" if len(self.candidates) == 1 else "checksum only"
        return "none, the end is not on the screen" if self.identifier else "none"

    def __str__(self) -> str:
        if self.decoded:
            return f"whole frame {self.decoded.frame}, checksum {self.decoded.crc_read:04X}, {self.proof}"
        if self.tail:
            found = ", ".join(map(str, self.candidates)) or "no frame with zero bytes fits"
            return f"end of a frame, checksum {self.tail.crc:04X}: {found}"
        if self.identifier:
            unseen = 29 - self.identifier_bits
            rest = f", last {unseen} bits not seen" if unseen else ""
            return f"beginning of a frame, identifier {self.identifier}{rest}"
        return f"{self.kind} of a frame, {len(self.piece.text)} bits, not enough to name it"


def examine(piece: Piece) -> Finding:
    """Get as much out of a piece as it holds."""
    if not piece.cut_left:
        try:
            decoded = whole(piece)
            return Finding(piece, "frame", decoded.frame.identifier, IDENTIFIER_BITS, decoded)
        except WireError:
            pass  # the end is missing or not readable, the identifier may still be there
        try:
            identifier, seen = beginning(piece)
            return Finding(piece, "beginning", identifier, seen)
        except WireError:
            return Finding(piece, "beginning")
    if not piece.cut_right:
        try:
            tail = ending(piece)
        except WireError:
            return Finding(piece, "end")
        candidates = tuple(frame for frame in frames_with_crc(tail.crc) if fits(piece, frame))
        return Finding(piece, "end", tail=tail, candidates=candidates)
    return Finding(piece, "middle")
