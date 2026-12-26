"""The virtual bus."""

from itertools import pairwise

from gmlan.player import (
    FRAME_END_BITS,
    HIGH_SPEED,
    HIGH_SPEED_MESSAGES,
    LOW_SPEED,
    LOW_SPEED_MESSAGES,
    Message,
    brake_pedal,
    bus,
    constant,
    load,
    stand,
    wheel_buttons,
)

BUSES = (("can0", HIGH_SPEED, HIGH_SPEED_MESSAGES), ("can1", LOW_SPEED, LOW_SPEED_MESSAGES))


def test_frames_do_not_overlap():
    for name, bitrate, messages in BUSES:
        entries = list(bus(messages, bitrate, 3, name))
        for before, after in pairwise(entries):
            length = (len(after.frame.wire_bits()) + FRAME_END_BITS) / bitrate
            assert after.time - before.time >= length - 1e-9


def test_the_lowest_identifier_wins_when_all_start_together():
    for name, bitrate, messages in BUSES:
        first = [e.frame.identifier for e in bus(messages, bitrate, 3, name)][: len(messages)]
        assert first == sorted(first)


def test_nothing_is_lost():
    entries = list(bus(HIGH_SPEED_MESSAGES, HIGH_SPEED, 5, "can0"))
    for message in HIGH_SPEED_MESSAGES:
        count = sum(str(e.frame.identifier) == message.identifier for e in entries)
        assert abs(count - 5 / message.period_s) <= 1


def test_the_load_is_the_sum_of_the_messages():
    messages = [Message("100", 0.01, constant("0011223344556677"))]
    entries = list(bus(messages, HIGH_SPEED, 1, "can0"))
    bits = len(entries[0].frame.wire_bits()) + FRAME_END_BITS
    assert load(entries, HIGH_SPEED, 1) == bits * len(entries) / HIGH_SPEED


def test_counters_as_on_the_photo():
    first_bytes = [brake_pedal(k)[0] for k in range(5)]
    assert first_bytes == [0x8D, 0x99, 0xA5, 0xB1, 0x8D]
    assert {brake_pedal(k)[1:] for k in range(4)} == {b"\x00\x00\x40"}
    assert [wheel_buttons(k).hex().upper() for k in range(4)] == ["00000400", "00FF0500", "00FE0600", "00FD0700"]


def test_both_buses_in_order():
    entries = stand(1)
    assert {e.bus for e in entries} == {"can0", "can1"}
    assert [e.time for e in entries] == sorted(e.time for e in entries)
