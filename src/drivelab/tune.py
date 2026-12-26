"""Controllers from formulas, no guessing: modulus optimum for the current, symmetrical optimum for the speed."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from .drive import Config


@dataclass(frozen=True)
class Gains:
    """Gains of the controllers as the core uses them. The integral gains are for one step."""

    kp_i: float
    ki_i: float
    kp_w: float
    ki_w: float
    kp_p: float

    def dict(self) -> dict:
        return asdict(self)


def delays(c: Config) -> tuple[float, float]:
    """Sum of the small delays in the current loop and in the speed loop, s."""
    current = 1.5 / c.fpwm  # one period until the new duty works, half a period of the bridge
    hold = 0.5 * c.divide / c.fpwm
    # an encoder gives the mean speed of the last period, that is half a period late
    return current, 2 * current + hold + c.w_filter + (hold if c.encoder_lines else 0)


def tune(c: Config) -> Gains:
    """Gains from the parameters of the motor and the delays, without trial and error.

    The zero of the current controller cancels the slow time constant L/R of the winding, the gain follows from the
    delays that stay. The speed loop sees the closed current loop as one more delay. The position loop is eight times
    slower than the speed loop: a faster one passed the target on moves below a tenth of a turn, because the current
    needs time to change its sign.
    """
    m, k = c.motor, c.motor.k(c.vf)
    ti, tw = delays(c)
    kp_i = m.la / (2 * ti) / c.vdc
    kp_w = m.j / (2 * k * tw)
    return Gains(kp_i, kp_i * m.ra / m.la / c.fpwm, kp_w, kp_w / (4 * tw) * c.divide / c.fpwm, 1 / (16 * tw))


def open_loop(c: Config, loop: str, f: np.ndarray) -> np.ndarray:
    """Frequency response of the open current or speed loop, with the delays as real delays.

    Uses the gains of the drive when it has them and the gains from the formulas otherwise."""
    g, m, s = Gains(**{**tune(c).dict(), **c.gains}), c.motor, 2j * np.pi * np.asarray(f, float)
    ti, _ = delays(c)
    pi_i = (g.kp_i + g.ki_i * c.fpwm / s) * c.vdc
    current = pi_i * np.exp(-s * ti) / (m.ra + s * m.la)
    if loop == "current":
        return current
    tw = c.divide / c.fpwm
    pi_w = g.kp_w + g.ki_w / tw / s
    return pi_w * current / (1 + current) * np.exp(-s * 0.5 * tw) / (1 + s * c.w_filter) * m.k(c.vf) / (m.b + s * m.j)


def margins(c: Config, loop: str) -> dict:
    """Crossover frequency, phase margin and gain margin."""
    f = np.logspace(0, np.log10(c.fpwm / 2), 40_000)
    h = open_loop(c, loop, f)
    mag, ph = np.abs(h), np.unwrap(np.angle(h))
    ph -= 2 * np.pi * round((ph[0] + np.pi / 2) / (2 * np.pi))
    i = int(np.argmax(mag < 1))
    j = int(np.argmax(ph < -np.pi)) or len(f) - 1
    return {
        "crossover_hz": float(f[i]),
        "phase_margin_deg": float(180 + np.degrees(ph[i])),
        "gain_margin_db": float(-20 * np.log10(mag[j])),
    }
