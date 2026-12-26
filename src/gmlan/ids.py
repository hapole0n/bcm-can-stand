"""Identifiers on the two GMLAN buses.

The low speed bus uses 29-bit identifiers with a fixed layout: 3 bits of priority, 13 bits that name the
parameter carried in the data, 13 bits with the address of the sender. The high speed bus uses 11-bit
identifiers, plain numbers without inner fields. The layout is described in docs/frames.md with its sources.
"""

from __future__ import annotations

from dataclasses import dataclass

PARAMETER_SHIFT = 13
PRIORITY_SHIFT = 26
FIELD_MASK = 0x1FFF
STANDARD_MAX = 0x7FF
EXTENDED_MAX = 0x1FFFFFFF


@dataclass(frozen=True, slots=True, order=True)
class Identifier:
    """One CAN identifier. A lower number wins the arbitration, so sorting gives the order on the bus."""

    value: int
    extended: bool = False

    def __post_init__(self) -> None:
        top = EXTENDED_MAX if self.extended else STANDARD_MAX
        if not 0 <= self.value <= top:
            raise ValueError(f"identifier {self.value:#x} does not fit in {29 if self.extended else 11} bits")

    @classmethod
    def parse(cls, text: str) -> Identifier:
        """Read the notation of candump: three hexadecimal digits are 11-bit, eight digits are 29-bit."""
        text = text.strip()
        if len(text) == 3:
            return cls(int(text, 16))
        if len(text) == 8:
            return cls(int(text, 16), extended=True)
        raise ValueError(f"{text!r}: expected 3 or 8 hexadecimal digits")

    @classmethod
    def build(cls, priority: int, parameter: int, source: int) -> Identifier:
        """Put a 29-bit GMLAN identifier together from its three fields."""
        if not 0 <= priority <= 7:
            raise ValueError("priority has 3 bits")
        if not 0 <= parameter <= FIELD_MASK or not 0 <= source <= FIELD_MASK:
            raise ValueError("parameter and source have 13 bits each")
        return cls(priority << PRIORITY_SHIFT | parameter << PARAMETER_SHIFT | source, extended=True)

    @property
    def priority(self) -> int | None:
        """Priority field, 0 is the most urgent. None for 11-bit identifiers."""
        return self.value >> PRIORITY_SHIFT if self.extended else None

    @property
    def parameter(self) -> int | None:
        """Number of the parameter in the data field. None for 11-bit identifiers."""
        return self.value >> PARAMETER_SHIFT & FIELD_MASK if self.extended else None

    @property
    def source(self) -> int | None:
        """Address of the module that sent the frame. None for 11-bit identifiers."""
        return self.value & FIELD_MASK if self.extended else None

    def __str__(self) -> str:
        return f"{self.value:08X}" if self.extended else f"{self.value:03X}"

    def explain(self) -> str:
        """The fields in one line of plain text."""
        if not self.extended:
            return f"{self}: 11-bit identifier, high speed bus, no inner fields"
        return f"{self}: priority {self.priority}, parameter 0x{self.parameter:03X}, source 0x{self.source:03X}"
