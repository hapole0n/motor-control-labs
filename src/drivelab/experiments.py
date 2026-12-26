"""Every number of the README comes from here. `drivelab results` writes them to results.json."""

from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from . import circuits, ode
from .drive import Config, Result, run
from .motor import LAB5, LAB8
from .tune import delays, margins, tune

DATA = Path("data/simulink")
LOAD = 5.0
"""Torque on the shaft in laboratory 8, N m."""


def laboratory(transistors: int = 2, fpwm: float = 5000.0) -> Config:
    """The drive of the report: the speed controller sets the duty, knows no limits, the field is off at the start."""
    return Config(
        mode="speed-only",
        transistors=transistors,
        field_on=False,
        fpwm=fpwm,
        ron=0.1,
        w0=1.0,
        divide=1,
        antiwindup=False,
        sum0=1.0,
        gains={"kp_w": 0.1, "ki_w": 1.0 / fpwm},
    )


def cascade(**changes) -> Config:
    """The new drive: controllers from the formulas, filter on the reference."""
    c = Config(**changes)
    return c.with_(gains=tune(c).dict(), ref_filter=4 * delays(c)[1])


def positioning(**changes) -> Config:
    """Cascade with the position loop on top. Brakes with 70 % of what 30 A can do."""
    c = cascade(mode="position", **changes)
    return c.with_(brake=0.7 * c.motor.k(c.vf) * c.i_max / c.motor.j)


def settled(t: np.ndarray, x: np.ndarray, target: float, band: float) -> float:
    """Time of the last sample outside the band around the target."""
    return float(t[np.flatnonzero(np.abs(x - target) > band)[-1]])


def start(c: Config, seconds: float = 3.0) -> tuple[Result, dict]:
    """Start to 100 rad/s against 5 N m, the experiment of laboratory 8."""
    r = run(c, seconds, 100.0, LOAD, substeps=round(1e6 / c.fpwm))
    return r, {
        "peak_speed": float(r.w.max()),
        "overshoot_percent": float(r.w.max() - 100),
        "peak_current_a": float(r.i.max()),
        "lowest_current_a": float(r.i.min()),
        "settled_2_percent_s": settled(r.t, r.w, 100, 2),
    }


def read_old(name: str) -> dict[str, np.ndarray]:
    """A curve read from the scope pictures of the old reports."""
    path = DATA / f"{name}.csv"
    head = path.read_text().split("\n", 1)[0].split(",")
    return dict(zip(head, np.loadtxt(path, delimiter=",", skiprows=1).T, strict=True))


def rms(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.sqrt(np.mean((a - b) ** 2)))


def lab5(la: float) -> Result:
    """Motor switched straight to 240 V, no bridge, no load."""
    return run(
        Config(motor=replace(LAB5, la=la), vdc=240, vf=240, ron=0, vdiode=0, mode="duty", field_on=False), 9.1, 1.0
    )


def against_reports() -> dict:
    """New model over the curves of 2024."""
    out: dict = {"lab5": {}, "lab8": {}}
    sims = {la: lab5(la) for la in (0.028, 0.0028)}
    for name in ("blocks", "transfer_functions"):
        old = read_old(f"lab5_{name}")
        out["lab5"][name] = {
            "peak_speed_report": float(old["speed_rad_s"].max()),
            **{
                f"rms_speed_la_{la}": rms(old["speed_rad_s"], np.interp(old["time_s"], r.t, r.w))
                for la, r in sims.items()
            },
        }
    out["lab5"]["peak_speed_la_0.028"], out["lab5"]["peak_speed_la_0.0028"] = (
        float(sims[la].w.max()) for la in (0.028, 0.0028)
    )
    for tr, name in ((2, "two_transistors"), (3, "three_transistors")):
        old, r = read_old(f"lab8_{name}"), run(laboratory(tr), 9.1, 100.0, LOAD, substeps=200)
        out["lab8"][name] = {
            "peak_speed_report": float(old["speed_rad_s"].max()),
            "peak_speed": float(r.w.max()),
            "peak_current_report": float(old["current_a"].max()),
            "peak_current": float(r.i.max()),
            "lowest_current_report": float(old["current_a"].min()),
            "lowest_current": float(r.i.min()),
            "rms_speed": rms(old["speed_rad_s"], np.interp(old["time_s"], r.t, r.w)),
        }
    return out


def small_steps() -> dict:
    """Overshoot of steps that stay inside all limits, next to the value from the textbook."""
    c = cascade(ron=0.0, vdiode=0.0)
    locked = c.with_(motor=replace(LAB8, j=1e9), mode="current")
    i = run(locked, 0.25, lambda t: np.where(t >= 0.2, 6.0, 5.0), substeps=1000).i[2000:]
    out = {"current": {"measured": float(i.max() - 6) * 100, "theory": 100 * float(np.exp(-np.pi))}}
    for name, f, theory in (("speed", 0.0, 43.4), ("speed_filtered", c.ref_filter, 8.1)):
        w = run(
            c.with_(ref_filter=f, w0=100.0), 1.0, lambda t: np.where(t >= 0.7, 100.05, 100.0), LOAD, substeps=1000
        ).w[7000:]
        out[name] = {"measured": float((w.max() - 100.05) / 0.05 * 100), "theory": theory}
    return out


def load_step(c: Config) -> dict:
    """10 N m more on the shaft at 100 rad/s."""
    r = run(c.with_(w0=100.0), 3.0, 100.0, lambda t: np.where(t >= 1.5, LOAD + 10, LOAD), substeps=round(1e6 / c.fpwm))
    k = int(1.5 * c.fpwm)
    return {
        "dip_rad_s": float(r.w[k - 1] - r.w[k:].min()),
        "back_within_0.2_s": settled(r.t[k:], r.w[k:], 100, 0.2) - 1.5,
    }


def integers() -> dict:
    """The whole drive with integer controllers against the same drive in double precision."""
    c = cascade()

    def ref(t):
        return np.where(t >= 0.05, 100.0, 0.0) - np.where(t >= 0.5, 200.0, 0.0)

    def load(t):
        return np.where(t >= 0.3, 10.0, 0.0)

    a, b = (run(c.with_(fixed=f), 1.0, ref, load) for f in (False, True))
    return {
        "largest_speed_difference": float(np.abs(a.w - b.w).max()),
        "largest_current_difference": float(np.abs(a.i - b.i).max()),
    }


def sensors() -> list[dict]:
    """12 bit current measurement and encoders with several resolutions."""
    out = []
    for lines, w_filter in ((0, 0.0), (5000, 0.0), (1000, 0.0), (1000, 0.002)):
        c = cascade(encoder_lines=lines, adc_bits=12 if lines else 0, w_filter=w_filter)
        r = run(c, 1.0, 100.0, LOAD)
        out.append(
            {
                "encoder_lines": lines,
                "filter_ms": w_filter * 1e3,
                "speed_ripple": float(r.w[-3000:].std()),
                "current_ripple": float(r.i[-3000:].std()),
                "dip_rad_s": load_step(c)["dip_rad_s"],
                "phase_margin_deg": margins(c, "speed")["phase_margin_deg"],
            }
        )
    return out


def position(turns: float = 10.0) -> dict:
    """Turn the shaft and stop."""
    c, goal = positioning(), 2 * np.pi * turns
    r = run(c, 3.0, goal)
    return {
        "turns": turns,
        "seconds": settled(r.t, r.th, goal, max(1e-3, 5e-4 * abs(goal))),
        "overshoot_mrad": float(max(r.th.max() - goal, 0) * 1e3),
        "peak_speed": float(r.w.max()),
        "limit_s": float(2 * np.sqrt(goal * c.motor.j / (c.motor.k(c.vf) * c.i_max))),
    }


def solvers() -> dict:
    """Order of the three solvers on the second order equation of laboratory 3, stability of all three equations."""
    eq = {"first": (1, 2), "second": (2, 1, 4), "third": (3, 2, 1, 4)}
    steps = (200, 400, 800, 1600)
    orders = {n: ode.order(m, eq["second"], 5.0, steps)[1] for n, m in ode.METHODS.items()}
    return {
        "order": orders,
        "stable": {n: ode.stable(a) for n, a in eq.items()},
        "third_at_25": float(ode.exact(eq["third"], np.array([25.0]))[0]),
    }


def capacitor() -> dict:
    """Task 1 of laboratory 1: 230 V, 50 Hz, 10 uF."""
    i = np.sqrt(2) * 230 / circuits.impedance(50, c=10e-6)
    return {
        "amplitude_a": float(abs(i)),
        "phase_deg": float(np.degrees(np.angle(i))),
        "amplitude_report_a": float(230 * 2 * np.pi * 50e-6),
        "phase_report_deg": -90.0,
    }


def speed() -> dict:
    """Ten seconds of the drive with a step of 1 microsecond."""
    c, best = cascade(), np.inf
    for _ in range(3):
        t = time.perf_counter()
        r = run(c, 10.0, 100.0, LOAD)
        best = min(best, time.perf_counter() - t)
    return {"steps": r.steps, "seconds": float(best)}


def everything() -> dict:
    c = cascade()
    return {
        "gains": tune(c).dict(),
        "margins": {loop: margins(c, loop) for loop in ("current", "speed")},
        "start": {
            "report_two_transistors": start(laboratory(2))[1],
            "report_three_transistors": start(laboratory(3))[1],
            "cascade_same_start": start(cascade(field_on=False, w0=1.0))[1],
            "cascade_field_first": start(c)[1],
        },
        "load_step": {"report": load_step(laboratory(3).with_(field_on=True, sum0=0.42)), "cascade": load_step(c)},
        "small_steps": small_steps(),
        "integers": integers(),
        "sensors": sensors(),
        "position": [position(n) for n in (0.002, 0.05, 1.0, 10.0)],
        "against_reports": against_reports(),
        "solvers": solvers(),
        "capacitor": capacitor(),
        "speed": speed(),
    }
