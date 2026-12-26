"""Logs in the two text formats of candump from the Linux can-utils."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from gmlan.ids import Identifier
from gmlan.wire import Frame

# (1732503776.120000) can0 1E1#00FF0500
COMPACT = re.compile(r"^\((?P<time>\d+\.\d+)\)\s+(?P<bus>\S+)\s+(?P<id>[0-9A-Fa-f]+)#(?P<data>[0-9A-Fa-f]*)\s*$")
#  can1  10264040   [5]  00 00 00 00 00
WIDE = re.compile(
    r"^\s*(?:\((?P<time>\d+\.\d+)\)\s+)?(?P<bus>\S+)\s+(?P<id>[0-9A-Fa-f]+)"
    r"\s+\[(?P<length>\d)\]\s*(?P<data>[0-9A-Fa-f ]*)$"
)


@dataclass(frozen=True, slots=True)
class Entry:
    """One line of a log."""

    time: float | None
    bus: str
    frame: Frame

    def compact(self) -> str:
        """The format of candump -l, which canplayer can send again."""
        return f"({self.time or 0.0:.6f}) {self.bus} {self.frame.identifier}#{self.frame.data.hex().upper()}"


def parse_line(line: str) -> Entry:
    """Read one line in either format. Raises ValueError with the text of a line that fits neither."""
    match = COMPACT.match(line) or WIDE.match(line)
    if not match:
        raise ValueError(f"not a candump line: {line.strip()!r}")
    data = bytes.fromhex(match["data"].replace(" ", ""))
    length = match.groupdict().get("length")
    if length is not None and int(length) != len(data):
        raise ValueError(f"{length} bytes announced, {len(data)} found: {line.strip()!r}")
    time = float(match["time"]) if match["time"] else None
    return Entry(time, match["bus"], Frame(Identifier.parse(match["id"]), data))


def read(source: Path | str | Iterable[str]) -> Iterator[Entry]:
    """Entries of a log file or of any iterable of lines. Empty lines and comments (#) are skipped."""
    lines = Path(source).read_text(encoding="ascii").splitlines() if isinstance(source, str | Path) else source
    for line in lines:
        if line.strip() and not line.lstrip().startswith("#"):
            yield parse_line(line)


def write(path: Path | str, entries: Iterable[Entry], comments: Iterable[str] = ()) -> int:
    """Write the compact format, comments first. Returns the number of frames."""
    lines = [entry.compact() for entry in entries]
    Path(path).write_text("\n".join([*comments, *lines]) + "\n", encoding="ascii")
    return len(lines)
