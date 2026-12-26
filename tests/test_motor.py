"""The model against algebra and against the conservation of energy."""

from dataclasses import replace

import numpy as np
import pytest

from drivelab import LAB5, LAB8, Config, run

DIRECT = Config(motor=LAB5, vdc=240, vf=240, ron=0, vdiode=0, mode="duty", field_on=False, fpwm=50_000)


@pytest.mark.parametrize("load", [0.0, 5.0, 20.0])
def test_steady_state_is_the_one_from_algebra(load):
    r = run(DIRECT.with_(field_on=True), 4.0, 1.0, load, substeps=2)
    w, i = LAB5.steady(240, 240, load)
    assert r.w[-1] == pytest.approx(w, rel=1e-4)
    assert r.i[-1] == pytest.approx(i, rel=1e-3)


def test_field_grows_with_its_own_time_constant():
    r = run(DIRECT, 0.6, 1.0, substeps=2)
    tau = LAB5.lf / LAB5.rf
    k = np.argmax(r.t >= tau)
    assert r.i_field[k] == pytest.approx(240 / LAB5.rf * (1 - np.exp(-1)), rel=1e-3)


def test_energy_from_the_supply_goes_somewhere():
    m = LAB8
    r = run(DIRECT.with_(motor=m, field_on=True), 0.5, 1.0, 5.0, substeps=2)
    dt = r.t[1]

    def integral(x):
        return float(np.sum((x[1:] + x[:-1]) / 2) * dt)

    supplied = integral(240 * r.i)
    heat = integral(m.ra * r.i**2)
    stored = m.la * r.i[-1] ** 2 / 2 + m.j * r.w[-1] ** 2 / 2
    shaft = integral((5.0 + m.tf * np.sign(r.w) + m.b * r.w) * r.w)
    assert heat + stored + shaft == pytest.approx(supplied, rel=2e-3)


def test_dry_friction_holds_the_shaft():
    r = run(Config(mode="current", gains={"kp_i": 0.4, "ki_i": 0.004}), 0.2, 0.6, 0.0)
    assert LAB8.k(230) * 0.6 < LAB8.tf
    assert np.all(r.w == 0)


def test_friction_stops_the_motor_and_does_not_turn_it_back():
    r = run(Config(motor=replace(LAB8, tf=2.0), mode="duty", w0=50.0, field_on=True, transistors=2), 2.0, 0.0, 0.0)
    assert r.w.min() >= 0
    assert r.w[-1] == 0
