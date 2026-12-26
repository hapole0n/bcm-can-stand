"""The blinking measured on the clips, and the model next to it."""

import numpy as np
import pytest

from gmlan.lamps import TURN_SIGNALS, Recording, edges, fit_blink, load, rocker_times
from gmlan.panel import BLINK_HZ, DUTY, Panel, parse_script, sample


@pytest.mark.parametrize(("hz", "duty"), [(1.2, 0.5), (1.54, 0.46), (1.97, 0.35)])
def test_a_known_blinking_is_found_again(hz, duty):
    times = np.arange(0, 18, 0.1)
    lit = ((times - 0.13) * hz) % 1 < duty
    recording = Recording("made", times, {lamp: 100.0 + 100 * lit for lamp in TURN_SIGNALS})
    blink = fit_blink(*edges(recording))
    assert blink.hz == pytest.approx(hz, abs=0.01)
    assert blink.duty == pytest.approx(duty, abs=0.05)


def test_the_real_lamps(root):
    for recording in load(root).values():
        blink = fit_blink(*edges(recording))
        assert blink.hz == pytest.approx(BLINK_HZ, abs=0.03)
        assert blink.duty == pytest.approx(DUTY, abs=0.04)
        assert 60 <= blink.hz * 60 <= 120  # the range that UN Regulation 48 allows for turn signals


def test_rockers_go_down_the_row(root):
    recording = load(root)["V42"]
    gaps = [rocker_times(recording)[lamp] for lamp in TURN_SIGNALS]
    assert [len(g) for g in gaps] == [1, 1, 1, 1]
    starts, stops = [g[0][0] for g in gaps], [g[0][1] for g in gaps]
    assert starts == sorted(starts) and stops == sorted(stops)
    assert all(3 < b - a < 8 for a, b in zip(starts, stops, strict=True))


def test_the_model_follows_the_clip(root):
    recording = load(root)["V43"]
    blink = fit_blink(*edges(recording))
    start = blink.start_s - 1 / blink.hz
    states = sample(Panel(blink.hz, blink.duty), parse_script("0 on hazard"), recording.times - start)
    model = np.array([state["L1"] for state in states])
    assert (model == recording.lit()["L1"]).mean() > 0.9
