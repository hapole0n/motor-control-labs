"""Circuits of laboratories 1 and 4: first order RC and RL after the switch closes, sine currents by complex numbers."""

from __future__ import annotations

import numpy as np


def rc_voltage(t: np.ndarray, vin: float, r: float, c: float) -> np.ndarray:
    """Voltage of an empty capacitor after the switch closes."""
    return vin * (1 - np.exp(-np.asarray(t) / (r * c)))


def rl_current(t: np.ndarray, vin: float, r: float, inductance: float) -> np.ndarray:
    """Current of a coil after the switch closes."""
    return vin / r * (1 - np.exp(-np.asarray(t) * r / inductance))


def impedance(f: float, r: float = 0.0, inductance: float = 0.0, c: float | None = None) -> complex:
    """Series connection of a resistor, a coil and a capacitor."""
    w = 2 * np.pi * f
    return complex(r, w * inductance - (1 / (w * c) if c else 0))


def sine_current(t: np.ndarray, v_rms: float, f: float, z: complex) -> np.ndarray:
    """Current in an impedance on a sine voltage that is zero and rising at t = 0. v_rms is what a meter shows."""
    i = np.sqrt(2) * v_rms / z
    return abs(i) * np.sin(2 * np.pi * f * np.asarray(t) + np.angle(i))
