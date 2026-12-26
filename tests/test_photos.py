"""The real photos and the stills from the clip.

The whole frame and the three ends are confirmed by their checksums. The beginnings are not, they stand here so that
a change of the reader does not go unnoticed.
"""

import pytest

from gmlan.fragments import examine, pieces
from gmlan.scope import Shot, burst_us, grid_pitch, line_row, names, top_row
from gmlan.trace import bit_time, read_bits
from gmlan.wire import WireError

BEGINNINGS = {  # name of the picture: identifier and how many of its 29 bits were seen at least
    "both-buses": ("102CA040", 24),
    "monitor": ("10264040", 24),
    "clip-003": ("10248040", 24),
    "clip-006": ("10210040", 24),
    "clip-024": ("1020C040", 29),
    "clip-036": ("1022E040", 24),
    "clip-039": ("10220040", 24),
}
ENDS = {  # name of the picture: checksum and the only frame with zero bytes that fits
    "both-buses": (0x330D, "106B8040"),
    "position-lamps": (0x4D5F, "102CC040"),
    "clip-003": (0x53CE, "10220040"),
}


@pytest.fixture(scope="module")
def readings(root):
    """Every picture is read once."""
    result = {}
    for name in names(root):
        shot = Shot.load(name, root)
        flat = shot.flat()
        reading = read_bits(shot, flat)
        result[name] = shot, flat, reading, [examine(piece) for piece in pieces(reading.text())]
    return result


def test_the_whole_frame(readings):
    *_, findings = readings["whole-frame"]
    assert len(findings) == 1
    decoded = findings[0].decoded
    assert str(decoded.frame) == "10264040 [5] 00 00 00 00 00"
    assert decoded.crc_read == decoded.frame.crc == 0x0734
    assert decoded.crc_ok and decoded.acknowledged
    assert len(decoded.stuff_places) == 12


def test_bit_time_of_the_whole_frame(readings):
    shot, flat, reading, findings = readings["whole-frame"]
    first = findings[0].piece.first
    us, error = bit_time(shot, flat, reading, first, first + 107)
    assert us == pytest.approx(30.0, abs=0.1)  # 33 333 bit/s
    assert error < 0.05


@pytest.mark.parametrize("name", BEGINNINGS)
def test_beginnings(readings, name):
    identifier, seen = BEGINNINGS[name]
    found = [f for f in readings[name][3] if f.kind == "beginning"]
    assert len(found) == 1
    assert str(found[0].identifier) == identifier
    assert found[0].identifier_bits >= seen


@pytest.mark.parametrize("name", ENDS)
def test_ends(readings, name):
    crc, identifier = ENDS[name]
    found = [f for f in readings[name][3] if f.tail]
    assert len(found) == 1
    assert found[0].tail.crc == crc
    assert found[0].tail.acknowledged
    assert [str(c) for c in found[0].candidates] == [f"{identifier} [8] 00 00 00 00 00 00 00 00"]


def test_faint_trace_gives_only_the_upper_part(readings):
    found = [f for f in readings["lamps-lit"][3] if f.kind == "beginning"]
    assert str(found[0].identifier).startswith("102CA")
    assert 15 <= found[0].identifier_bits < 24


def test_empty_channel_gives_nothing(readings):
    assert readings["high-speed-burst"][3] == []


def test_voltages_and_burst(readings):
    shot, flat, *_ = readings["both-buses"]
    zero, high = (3.7, 4.4), (1.3, 2.0)
    pulses = [c for a, b in ((100, 165), (208, 278), (318, 388)) for c in range(a, b)]
    assert shot.volts(line_row(flat, pulses, zero) - line_row(flat, pulses, high)) == pytest.approx(4.76, abs=0.1)
    level = line_row(flat, range(800, 900), zero) - top_row(flat, range(942, 968), (1.4, 3.0))
    assert shot.volts(level) == pytest.approx(3.7, abs=0.2)
    assert burst_us(shot, flat, (7.5, 9.0)) == pytest.approx(147, abs=5)


def test_grid_is_straight(readings):
    for name in ("whole-frame", "both-buses", "high-speed-burst"):
        assert grid_pitch(readings[name][1]) == pytest.approx(120, abs=0.6)


def test_no_volts_without_a_scale(readings):
    with pytest.raises(ValueError, match="not legible"):
        readings["whole-frame"][0].volts(10)


def test_unknown_name(root):
    with pytest.raises(KeyError, match="known are"):
        Shot.load("nothing", root)


def test_wire_error_is_a_value_error():
    assert issubclass(WireError, ValueError)
