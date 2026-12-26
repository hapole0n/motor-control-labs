"""Linear differential equations of laboratory 3 and three solvers of my own, compared with the exact answer."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

Rhs = Callable[[float, np.ndarray], np.ndarray]


def euler(f: Rhs, t: float, y: np.ndarray, h: float) -> np.ndarray:
    """One slope at the start of the step. Error of the whole run is proportional to h."""
    return y + h * f(t, y)


def heun(f: Rhs, t: float, y: np.ndarray, h: float) -> np.ndarray:
    """Mean of the slopes at both ends. Error proportional to h^2."""
    a = f(t, y)
    return y + h / 2 * (a + f(t + h, y + h * a))


def rk4(f: Rhs, t: float, y: np.ndarray, h: float) -> np.ndarray:
    """Four slopes. Error proportional to h^4."""
    a = f(t, y)
    b = f(t + h / 2, y + h / 2 * a)
    c = f(t + h / 2, y + h / 2 * b)
    d = f(t + h, y + h * c)
    return y + h / 6 * (a + 2 * b + 2 * c + d)


METHODS = {"Euler": euler, "Heun": heun, "RK4": rk4}


def solve(method: Callable, f: Rhs, y0: Sequence[float], t_end: float, steps: int) -> tuple[np.ndarray, np.ndarray]:
    """All points of a run with a constant step."""
    h, y = t_end / steps, np.asarray(y0, float)
    out = np.empty((steps + 1, len(y)))
    out[0] = y
    for k in range(steps):
        y = out[k + 1] = method(f, k * h, y, h)
    return np.linspace(0, t_end, steps + 1), out


def linear(coefficients: Sequence[float], u: float = 1.0) -> Rhs:
    """a_n y^(n) + ... + a_1 y' + a_0 y = u as a system of first order. Highest derivative first."""
    a = np.asarray(coefficients, float)
    n = len(a) - 1
    m = np.eye(n, k=1)
    m[-1] = -a[:0:-1] / a[0]
    b = np.zeros(n)
    b[-1] = u / a[0]
    return lambda t, y: m @ y + b


def exact(coefficients: Sequence[float], t: np.ndarray, u: float = 1.0) -> np.ndarray:
    """Answer from the roots of the characteristic polynomial. Starting values are zero, no root is repeated."""
    a = np.asarray(coefficients, float)
    r = np.roots(a)
    steady = u / a[-1]
    # y = steady + sum(c_k exp(r_k t)), all derivatives up to n-1 are zero at the start
    c = np.linalg.solve(np.vander(r, increasing=True).T, np.r_[-steady, np.zeros(len(r) - 1)].astype(complex))
    return steady + (c[None] * np.exp(np.outer(t, r))).sum(1).real


def stable(coefficients: Sequence[float]) -> bool:
    """Criterion of Routh, without computing the roots."""
    a = [float(x) for x in coefficients]
    if a[0] < 0:
        a = [-x for x in a]
    if min(a) <= 0:
        return False
    top, low = a[0::2], a[1::2]
    while low:
        if low[0] <= 0:
            return False
        low += [0.0] * (len(top) - len(low))
        top, low = low, [top[i + 1] - top[0] * low[i + 1] / low[0] for i in range(len(top) - 1)]
        while low and abs(low[-1]) < 1e-12:
            low.pop()
    return True


def order(
    method: Callable, coefficients: Sequence[float], t_end: float, steps: Sequence[int]
) -> tuple[list[float], float]:
    """Errors at the end of the run for several numbers of steps and the order: the slope on a log scale."""
    f, y0 = linear(coefficients), np.zeros(len(coefficients) - 1)
    truth = exact(coefficients, np.array([t_end]))[0]
    errors = [abs(solve(method, f, y0, t_end, n)[1][-1, 0] - truth) for n in steps]
    return errors, float(-np.polyfit(np.log(steps), np.log(errors), 1)[0])
