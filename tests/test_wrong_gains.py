"""Braking and the experiments with a wrong gain."""

import numpy as np
import pytest

from drivelab import experiments as ex
from drivelab import run
from drivelab.drive import conducting
from drivelab.tune import margins


def test_only_three_transistors_brake():
    two, three = (ex.braking(n)[1] for n in (2, 3))
    assert two["lowest_current_a"] == 0 and three["lowest_current_a"] < -20
    assert two["below_100_rad_s_after_s"] > 10 * three["below_100_rad_s_after_s"]


def test_energy_of_braking_adds_up():
    """What the shaft loses goes to the supply, into the resistances and into friction."""
    r = ex.braking(3)[0]
    c, m, h = r.config, r.config.motor, 1 / r.config.fpwm
    k = (r.t >= 1) & (r.t < 1.3)
    w, i = r.w[k], r.i[k]
    stored = 0.5 * m.j * (w[0] ** 2 - w[-1] ** 2) + 0.5 * m.la * (i[0] ** 2 - i[-1] ** 2)
    heat = ((m.ra + 2 * c.ron) * i**2).sum() * h
    friction = (m.b * w**2 + m.tf * w).sum() * h
    supply = (c.vdc * r.duty[k] * i).sum() * h
    assert supply < -150
    assert stored + supply == pytest.approx(heat + friction, rel=0.01)


def test_margins_belong_to_the_gains_of_the_drive():
    c = ex.cascade()
    a, b = margins(c, "speed"), margins(ex.scaled(c, ("kp_w", "ki_w"), 2.0), "speed")
    assert a["gain_margin_db"] - b["gain_margin_db"] == pytest.approx(20 * np.log10(2), abs=0.02)
    assert b["phase_margin_deg"] < a["phase_margin_deg"]


def test_gain_margin_predicts_where_the_drive_starts_to_shake():
    limit = ex.shaking_limit()
    assert limit["simulation"] == pytest.approx(limit["formula"], rel=0.15)


def test_one_wrong_gain():
    speed, integral, position = (
        [ex.wrong_gain(w, f)[1] for f in ex.FACTORS[w]] for w in ("speed", "integral", "position")
    )
    swing = [m["highest_current_at_the_end_a"] - m["lowest_current_at_the_end_a"] for m in speed]
    assert max(swing[:2]) < 1 and swing[2] > 20
    assert speed[0]["lowest_speed_with_load"] < speed[1]["lowest_speed_with_load"] - 3
    # without the integral an error stays that is as large as torque / (k kp)
    c = ex.cascade()
    torque = 15 + c.motor.tf + c.motor.b * 100
    left = 100 - integral[0]["mean_speed_at_the_end"]
    assert left == pytest.approx(torque / (c.motor.k(230) * c.gains["kp_w"]), rel=0.05)
    assert position[0]["in_place_after_s"] > 5 * position[1]["in_place_after_s"]
    assert position[2]["in_place_after_s"] is None


@pytest.mark.parametrize("transistors", [2, 3])
@pytest.mark.parametrize("duty", [0.6, -0.6])
def test_conducting_transistors_match_the_voltage_of_the_core(transistors, duty):
    """The films light the transistors with conducting(), so it has to agree with the bridge in C."""
    c = ex.Config(mode="duty", transistors=transistors)
    r = run(c, 0.02, duty, 1.0 * np.sign(duty), substeps=1000, wave=(150, 1))
    for s in range(5, 1000, 10):
        on, diode = conducting(duty, s / 1000, r.wave[s, 2], transistors)
        volts = r.wave[s, 1]
        want = 230 if on == {"Q1", "Q4"} else -230 if on == {"Q2", "Q3"} else 0
        assert volts == pytest.approx(want, abs=8), (s, on, diode)
        assert (diode is not None) == (transistors == 2 and want == 0)
