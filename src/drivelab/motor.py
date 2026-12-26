"""The motor of laboratories 5 and 8 and what algebra says about it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Motor:
    """Separately excited DC motor. SI units."""

    ra: float = 2.581
    la: float = 0.028
    rf: float = 281.3
    lf: float = 156.0
    laf: float = 0.9483
    j: float = 0.02215
    b: float = 0.002953
    tf: float = 0.0

    def field(self, vf: float) -> float:
        """Field current after the start, A."""
        return vf / self.rf

    def k(self, vf: float) -> float:
        """Torque per ampere, which is also the voltage per rad/s."""
        return self.laf * self.field(vf)

    def steady(self, va: float, vf: float, load: float = 0.0) -> tuple[float, float]:
        """Speed and armature current at which all sums are zero."""
        k = self.k(vf)
        w = (k * va / self.ra - load - self.tf) / (self.b + k * k / self.ra)
        return w, (va - k * w) / self.ra


LAB5 = Motor()
"""Parameters from the task of laboratory 5, without dry friction."""

LAB8 = Motor(rf=281.2, tf=0.5161)
"""The same motor as the library block of laboratory 8 describes it: with dry friction."""
