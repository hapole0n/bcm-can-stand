"""Drawn screens, where the right answer is known before the reading."""

import numpy as np
import pytest

from gmlan.draw import photograph, screen, shot_of
from gmlan.fragments import Piece, beginning, ending, examine, fits, frames_with_crc, pieces, zero_frames
from gmlan.ids import Identifier
from gmlan.trace import read_bits
from gmlan.wire import Frame, WireError


@pytest.mark.parametrize("seed", range(6))
def test_random_frames_come_back(tmp_path, seed):
    rng = np.random.default_rng(seed)
    identifier = Identifier(int(rng.integers(1 << 29)), extended=True)
    frame = Frame(identifier, bytes(rng.integers(0, 256, int(rng.integers(0, 4))).tolist()))
    raw = frame.wire_bits()
    start = float(rng.uniform(230, 3000 - len(raw) * 30))
    picture = photograph(screen(raw, start, noise=0.02, rng=rng), tmp_path / "drawn.png", rng=rng)
    found = [examine(piece) for piece in pieces(read_bits(shot_of(picture)).text())]
    assert len(found) == 1
    assert found[0].decoded is not None and found[0].decoded.crc_ok
    assert found[0].decoded.frame == frame


def test_a_cut_frame_is_named_by_its_beginning(tmp_path):
    frame = Frame(Identifier.parse("106B8040"), bytes(8))
    picture = photograph(screen(frame.wire_bits(), 1500), tmp_path / "drawn.png")
    found = [examine(piece) for piece in pieces(read_bits(shot_of(picture)).text())]
    assert [f.kind for f in found] == ["beginning"]
    assert found[0].identifier == frame.identifier


def test_the_checksum_finds_every_zero_frame_of_the_sender():
    for text in ("10220040", "102CC040", "106B8040"):
        frame = Frame(Identifier.parse(text), bytes(8))
        assert frame in frames_with_crc(frame.crc)


def test_the_fast_search_agrees_with_the_slow_one():
    slow = [f for f in zero_frames(range(0x100, 0x180), lengths=(5, 8)) if f.crc == 0x0734]
    fast = [f for f in frames_with_crc(0x0734, lengths=(5, 8)) if 0x100 <= f.identifier.parameter < 0x180]
    assert slow == fast == [Frame(Identifier.parse("10264040"), bytes(5))]


def test_an_end_with_unknown_first_run():
    frame = Frame(Identifier.parse("10220040"), bytes(8))
    text = "".join(map(str, frame.wire_bits()))
    for seen in range(30, 60):
        piece = Piece(0, text[-seen:], cut_left=True, cut_right=False)
        assert ending(piece).crc == frame.crc
        assert fits(piece, frame)


def test_question_marks_fit_both_values():
    frame = Frame(Identifier.parse("10220040"), bytes(8))
    text = "".join(map(str, frame.wire_bits()))
    piece = Piece(0, "?" + text[-39:], cut_left=True, cut_right=False)
    assert fits(piece, frame)
    assert not fits(Piece(0, text[-40:-1] + "1", True, False), frame)


def test_reading_stops_at_an_unsure_bit():
    text = "".join(map(str, Frame(Identifier.parse("10264040"), bytes(5)).wire_bits()))
    identifier, seen = beginning(Piece(0, text[:26] + "?" + text[27:60], False, True))
    assert 15 < seen < 26
    assert identifier.value == Identifier.parse("10264040").value >> (29 - seen) << (29 - seen)


def test_quiet_bus_has_no_pieces():
    assert pieces("1" * 90) == []


def test_too_short_an_end():
    with pytest.raises(WireError, match="too few"):
        ending(Piece(0, "00010", True, False))
