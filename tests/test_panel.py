"""The model of the panel: what has to be true for every script."""

import random

import pytest

from gmlan.panel import LAMPS, ROCKERS, Flasher, Function, Panel, parse_script, play, sample

TURN = ("L1", "L2", "L3", "L4")


def test_everything_is_dark_at_the_start():
    assert not any(Panel().lamps().values())


def test_period_and_duty():
    changes = [c for c in play(Panel(hz=1.5, duty=0.4), parse_script("0 on hazard"), 10) if c.lamp == "L1"]
    on = [c.time for c in changes if c.lit]
    off = [c.time for c in changes if not c.lit]
    assert on == pytest.approx([k / 1.5 for k in range(len(on))])
    assert [b - a for a, b in zip(on, off, strict=False)] == pytest.approx([0.4 / 1.5] * len(off))


def test_four_turn_signals_are_always_in_step():
    for state in sample(Panel(), parse_script("0 on hazard"), [0.01 * k for k in range(500)]):
        assert len({state[name] for name in TURN}) == 1


def test_one_side_blinks_alone():
    seen = {
        name
        for state in sample(Panel(), parse_script("0 on left"), [0.01 * k for k in range(200)])
        for name, lit in state.items()
        if lit
    }
    assert seen == {"L1", "L3"}


def test_a_broken_wire_does_not_disturb_the_others():
    times = [0.013 * k for k in range(800)]
    whole = sample(Panel(), parse_script("0 on hazard; 1 on position; 4 on stop"), times)
    broken = sample(Panel(), parse_script("0 on hazard; 1 on position; 4 on stop; 3 break 2; 7 close 2"), times)
    for time, a, b in zip(times, whole, broken, strict=True):
        assert {k: v for k, v in a.items() if k != "L2"} == {k: v for k, v in b.items() if k != "L2"}
        assert b["L2"] == (a["L2"] and not 3 <= time < 7)


@pytest.mark.parametrize("number", range(1, 9))
def test_every_rocker_has_its_own_lamp(number):
    panel = Panel()
    for function in Function:
        panel.switch(function)
    panel.rocker(number, closed=False)
    assert [name for name, lit in panel.lamps().items() if not lit] == [ROCKERS[number - 1]]


def test_position_lamps_have_no_rocker():
    assert set(LAMPS) - set(ROCKERS) == {"L5", "L6", "L7", "L8"}


def test_random_scripts():
    rng = random.Random(3)
    for _ in range(40):
        lines = []
        for _ in range(12):
            time = rng.uniform(0, 5)
            if rng.random() < 0.5:
                lines.append(f"{time} {rng.choice(['on', 'off'])} {rng.choice(list(Function))}")
            else:
                lines.append(f"{time} {rng.choice(['break', 'close'])} {rng.randint(1, 8)}")
        script = parse_script("\n".join(lines))
        changes = list(play(Panel(), script, 6))
        assert [c.time for c in changes] == sorted(c.time for c in changes)
        state = dict.fromkeys(LAMPS, False)
        for change in changes:  # a lamp that goes on was off, and the other way round
            assert state[change.lamp] is not change.lit
            state[change.lamp] = change.lit
        assert state == sample(Panel(), script, [6.0])[0]


def test_switching_on_twice_does_not_restart():
    once = sample(Panel(), parse_script("0 on hazard"), [0.05 * k for k in range(60)])
    twice = sample(Panel(), parse_script("0 on hazard; 0.4 on hazard; 1.1 on left"), [0.05 * k for k in range(60)])
    assert once == twice


@pytest.mark.parametrize("text", ["1 on", "x on hazard", "1 jump 2", "1 on radio"])
def test_wrong_scripts(text):
    with pytest.raises(ValueError, match=r"."):
        list(play(Panel(), parse_script(text), 2))


def test_wrong_numbers():
    with pytest.raises(ValueError, match="rockers"):
        Panel().rocker(9, closed=False)
    with pytest.raises(ValueError, match="duty"):
        Flasher(duty=1.2)
    with pytest.raises(ValueError, match="backwards"):
        Panel().advance(-1)
