"""Tuning against the theory it comes from, limits, integers, position."""

import numpy as np
import pytest

from drivelab import Config, fixed_gains, run, tune
from drivelab import experiments as ex
from drivelab.drive import I_SCALE, PiFixed, PiFloat, step_fixed, step_float
from drivelab.tune import delays, margins


@pytest.mark.parametrize("fpwm", [5_000, 10_000, 40_000])
def test_margin_of_the_current_loop(fpwm):
    """Open loop exp(-s T) / (2 T s): it crosses 1 at 1 / (2 T), the delay takes half a radian there."""
    c = Config(fpwm=fpwm)
    m = margins(c, "current")
    assert m["crossover_hz"] == pytest.approx(1 / (4 * np.pi * delays(c)[0]), rel=1e-3)
    assert m["phase_margin_deg"] == pytest.approx(90 - np.degrees(0.5), abs=0.1)


def test_small_steps_overshoot_as_the_textbook_says():
    s = ex.small_steps()
    assert s["current"]["measured"] == pytest.approx(s["current"]["theory"], abs=1.5)
    assert s["speed"]["measured"] == pytest.approx(s["speed"]["theory"], abs=8)
    assert s["speed_filtered"]["measured"] == pytest.approx(s["speed_filtered"]["theory"], abs=3)


def test_cascade_keeps_the_current_limit():
    r, m = ex.start(ex.cascade(field_on=False, w0=1.0))
    assert np.abs(r.i).max() < 30.5
    assert m["overshoot_percent"] < 1
    assert m["settled_2_percent_s"] < ex.start(ex.laboratory(3))[1]["settled_2_percent_s"]


def test_without_antiwindup_the_speed_runs_over():
    c = ex.cascade(field_on=False)
    good, bad = (ex.start(c.with_(antiwindup=a))[1]["overshoot_percent"] for a in (True, False))
    assert bad > 20 > 1 > good


def test_integer_controller_follows_the_double_one():
    c, g = Config(), tune(Config())
    fixed, _ = fixed_gains(c, g)
    double = PiFloat(kp=g.kp_i, ki=g.ki_i, lo=-1, hi=1, sum=0, antiwindup=1)
    rng = np.random.default_rng(1)
    worst = 0.0
    for e in rng.normal(0, 1.0, 5000):
        n = round(e / I_SCALE * 32768)
        worst = max(worst, abs(step_fixed(fixed, n) / 32768 - step_float(double, n / 32768 * I_SCALE)))
    assert worst < 2 / 32768


def test_integer_controller_survives_the_largest_errors():
    f = PiFixed(kp=2**31 - 1, ki=2**31 - 1, lo=-32768, hi=32767, sum=0, shift=30, antiwindup=1)
    for e in (32767, -32768):
        out = [step_fixed(f, e) for _ in range(20_000)]
        assert out[-1] == (32767 if e > 0 else -32768)
        assert min(out) >= -32768 and max(out) <= 32767


def test_whole_drive_in_integers():
    d = ex.integers()
    assert d["largest_speed_difference"] < 0.05
    assert d["largest_current_difference"] < 0.5


@pytest.mark.parametrize("turns", [0.002, 0.01, 0.05, 0.3, 1, 10, -25])
def test_position_without_overshoot(turns):
    c, goal = ex.positioning(), 2 * np.pi * turns
    r = run(c, 2.0, goal)
    assert r.th[-1] == pytest.approx(goal, abs=1e-3)
    assert (r.th * np.sign(goal)).max() - abs(goal) < 1e-3


def test_ten_turns_near_the_limit_of_the_motor():
    p = ex.position(10)
    assert p["limit_s"] < p["seconds"] < 1.15 * p["limit_s"]
