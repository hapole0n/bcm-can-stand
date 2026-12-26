"""Logs in the formats of candump."""

import pytest

from gmlan.ids import Identifier
from gmlan.log import Entry, parse_line, read, write
from gmlan.player import stand
from gmlan.wire import Frame


def test_both_formats_give_the_same_frame():
    wide = parse_line("  can1  10264040   [5]  00 00 00 00 00")
    compact = parse_line("(1764036480.120000) can1 10264040#0000000000")
    assert wide.frame == compact.frame == Frame(Identifier.parse("10264040"), bytes(5))
    assert (wide.time, compact.time) == (None, 1764036480.12)


def test_write_and_read(tmp_path):
    entries = stand(0.5)
    path = tmp_path / "x.log"
    assert write(path, entries, ["# a comment"]) == len(entries) > 100
    again = list(read(path))
    assert [(e.bus, e.frame) for e in again] == [(e.bus, e.frame) for e in entries]
    assert max(abs(a.time - b.time) for a, b in zip(again, entries, strict=True)) < 1e-6


def test_python_can_reads_the_same_log(tmp_path):
    can = pytest.importorskip("can")
    entries = stand(0.2)
    path = tmp_path / "x.log"
    write(path, entries)
    with can.CanutilsLogReader(path) as log:
        messages = list(log)
    assert len(messages) == len(entries)
    for message, entry in zip(messages, entries, strict=True):
        assert message.arbitration_id == entry.frame.identifier.value
        assert message.is_extended_id == entry.frame.identifier.extended
        assert bytes(message.data) == entry.frame.data
        assert message.channel == entry.bus


@pytest.mark.parametrize("line", ["hello", "can1 10264040 [4] 00 00 00", "(1.0) can0 12#00", "can0 0F1 [1] 0"])
def test_broken_lines_are_named(line):
    with pytest.raises(ValueError, match=r"."):
        parse_line(line)


def test_time_is_optional():
    assert Entry(None, "can0", Frame(Identifier.parse("0F1"))).compact() == "(0.000000) can0 0F1#"
