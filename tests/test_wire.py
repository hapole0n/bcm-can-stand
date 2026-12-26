"""Frames as bits on the wire, against known answers from other programs."""

import random

import pytest

from gmlan.ids import Identifier
from gmlan.player import FRAME_END_BITS
from gmlan.wire import Frame, WireError, crc15, decode, from_bits, stuff, to_bits, unstuff


def reference(root):
    """Frames and their exact lengths computed by can-utils."""
    for line in (root / "tests/data/frame_lengths.csv").read_text(encoding="ascii").splitlines():
        if not line.startswith("#"):
            text, length = line.split(",")
            identifier, data = text.split("#")
            yield Frame(Identifier.parse(identifier), bytes.fromhex(data)), int(length)


def test_crc_check_value():
    # CRC-15/CAN in the catalogue of Greg Cook: the text 123456789 gives 059E
    bits = [bit for byte in b"123456789" for bit in to_bits(byte, 8)]
    assert crc15(bits) == 0x059E


def test_lengths_agree_with_can_utils(root):
    # the length depends on every stuff bit, also inside the checksum, so a wrong checksum would show up here
    frames = list(reference(root))
    assert len(frames) == 400
    for frame, length in frames:
        assert len(frame.wire_bits()) + FRAME_END_BITS == length, frame


def test_decode_gives_the_frame_back(root):
    for frame, _ in reference(root):
        decoded = decode(frame.wire_bits())
        assert decoded.frame == frame
        assert decoded.crc_ok and decoded.acknowledged


def test_no_run_is_longer_than_five_and_stuffing_can_be_undone():
    rng = random.Random(2)
    for _ in range(300):
        bits = [rng.random() < 0.15 for _ in range(rng.randrange(1, 90))]
        bits = [int(b) for b in bits]
        wire = stuff(bits)
        text = "".join(map(str, wire))
        assert "000000" not in text and "111111" not in text
        useful, places = unstuff(wire)
        assert useful[: len(bits)] == bits
        assert len(wire) == len(bits) + len(places)


def test_every_single_wrong_bit_is_noticed():
    frame = Frame(Identifier.parse("10264040"), bytes(5))
    good = frame.wire_bits()
    for i in range(len(good) - 1):  # the last bit is the acknowledge slot, it belongs to the receiver
        bad = good.copy()
        bad[i] ^= 1
        try:
            decoded = decode(bad)
        except WireError:
            continue
        assert not decoded.crc_ok, f"bit {i}"


def test_missing_acknowledge_is_reported():
    assert not decode(Frame(Identifier.parse("0F1"), b"\x99").wire_bits(acknowledged=False)).acknowledged


def test_places_of_the_fields():
    decoded = decode(Frame(Identifier.parse("10264040"), bytes(5)).wire_bits())
    fields = {f.name: f for f in decoded.fields}
    assert fields["SOF"].start == 0 and fields["ACK"].stop == 108
    assert fields["DLC"].value == 5
    assert from_bits(to_bits(fields["CRC"].value, 15)) == 0x0734


@pytest.mark.parametrize("bits", [[1] * 40, [0] * 40, [0, 1] * 5, []])
def test_rows_that_are_no_frame(bits):
    with pytest.raises(WireError):
        decode(bits)


def test_remote_frames_are_refused():
    bits = Frame(Identifier.parse("123")).head_bits()
    bits[12] = 1
    with pytest.raises(WireError, match="remote"):
        decode([*stuff(bits + to_bits(crc15(bits), 15)), 1, 0])


def test_nine_bytes_do_not_fit():
    with pytest.raises(ValueError, match="8 bytes"):
        Frame(Identifier.parse("123"), bytes(9))
