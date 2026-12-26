"""Solvers and circuits of the first laboratories."""

import numpy as np
import pytest

from drivelab import circuits, ode

EQUATIONS = {"first": (1, 2), "second": (2, 1, 4), "third": (3, 2, 1, 4)}


@pytest.mark.parametrize(("name", "order"), [("Euler", 1), ("Heun", 2), ("RK4", 4)])
def test_order_of_the_solvers(name, order):
    assert ode.order(ode.METHODS[name], EQUATIONS["second"], 5.0, (200, 400, 800, 1600))[1] == pytest.approx(
        order, abs=0.06
    )


@pytest.mark.parametrize("a", EQUATIONS.values())
def test_exact_answer_satisfies_the_equation(a):
    t = np.linspace(0, 5, 20_001)
    y, h = ode.exact(a, t), t[1]
    d = [y]
    for _ in a[1:]:
        d.append(np.gradient(d[-1], h, edge_order=2))
    left = sum(k * x for k, x in zip(a[::-1], d, strict=True))
    assert left[50:-50] == pytest.approx(1, abs=1e-4)
    assert y[0] == pytest.approx(0, abs=1e-12)


def test_first_equation_as_matlab_solved_it():
    t = np.linspace(0, 5, 50)
    assert ode.exact((1, 2), t) == pytest.approx(0.5 - np.exp(-2 * t) / 2)


def test_criterion_of_routh_agrees_with_the_roots():
    rng = np.random.default_rng(3)
    for _ in range(2000):
        a = rng.uniform(0.1, 5, rng.integers(2, 7))
        assert ode.stable(a) == bool(np.roots(a).real.max() < 0), a
    assert not ode.stable(EQUATIONS["third"])


def test_circuits():
    assert circuits.rc_voltage(300e-6, 12, 10, 30e-6) == pytest.approx(12 * (1 - np.exp(-1)))
    assert circuits.rl_current(3e-3, 12, 10, 30e-3) == pytest.approx(1.2 * (1 - np.exp(-1)))


def test_capacitor_current_leads():
    t = np.linspace(0, 0.02, 2001)
    i = circuits.sine_current(t, 230, 50, circuits.impedance(50, c=10e-6))
    assert i.max() == pytest.approx(1.022, abs=1e-3)
    assert i[0] == pytest.approx(i.max())  # largest where the voltage goes through zero


def test_coil_and_resistor():
    z = circuits.impedance(50, r=10, c=3e-6)
    assert z == pytest.approx(10 - 1061.03j, abs=0.01)
    assert np.angle(circuits.impedance(50, inductance=3e-3)) == pytest.approx(np.pi / 2)
