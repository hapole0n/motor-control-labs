"""Averages and ripple of the bridge against formulas."""

from dataclasses import replace

import numpy as np
import pytest

from drivelab import LAB8, Config, run

LOCKED = replace(LAB8, j=1e9)


@pytest.mark.parametrize("duty", [0.2, 0.5, -0.35])
def test_mean_voltage_is_duty_times_supply(duty):
    r = run(Config(motor=LOCKED, mode="duty", ron=0, vdiode=0), 0.2, duty, substeps=200, wave=(1900, 50))
    assert r.wave[:, 1].mean() == pytest.approx(duty * 230, rel=0.01)
    assert r.wave[:, 2].mean() == pytest.approx(duty * 230 / LAB8.ra, rel=0.01)


@pytest.mark.parametrize("duty", [0.25, 0.5, 0.75])
def test_ripple(duty):
    f = 10_000
    r = run(Config(motor=LOCKED, mode="duty", ron=0, vdiode=0, fpwm=f), 0.2, duty, substeps=1000, wave=(1990, 5))
    assert np.ptp(r.wave[:, 2]) == pytest.approx(230 * duty * (1 - duty) / (LAB8.la * f), rel=0.02)


def test_two_transistors_never_let_the_current_turn_round():
    kw = dict(mode="duty", w0=120.0, ron=0.05)
    two, three = (run(Config(transistors=n, **kw), 0.3, 0.1) for n in (2, 3))
    assert two.i.min() >= 0
    assert three.i.min() < -5


def test_dead_time_costs_voltage():
    kw = dict(motor=LOCKED, mode="duty", ron=0, vdiode=0)
    a, b = (run(Config(deadtime=d, **kw), 0.2, 0.5, substeps=1000, wave=(1990, 5)).wave[:, 1].mean() for d in (0, 2e-6))
    assert a - b == pytest.approx(230 * 2e-6 * 10_000, rel=0.02)


@pytest.mark.parametrize("duty", [0.5, -0.5])
def test_diode_takes_its_voltage_in_the_pause(duty):
    c = Config(motor=LOCKED, mode="duty", transistors=2, ron=0, vdiode=0.8)
    r = run(c, 0.2, duty, substeps=1000, wave=(1990, 1))
    assert r.wave[5, 1] == pytest.approx(-0.8 if duty > 0 else 0.8)


@pytest.mark.parametrize("duty", [0.5, -0.5])
def test_upper_diode_adds_its_voltage_to_the_supply(duty):
    """Just after the duty has changed its sign the current still runs the old way and goes back to the supply."""
    c = Config(motor=LOCKED, mode="duty", transistors=2, ron=0, vdiode=0.8)
    r = run(c, 0.2, lambda t: np.where(t < 0.1, duty, -duty), substeps=1000, wave=(1002, 1))
    assert r.wave[5, 2] * duty > 0
    assert r.wave[5, 1] == pytest.approx(-230.8 if duty > 0 else 230.8)
