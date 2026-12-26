"""drivelab tune | start | position | brake | gains | results"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import experiments as ex
from .tune import delays, margins, tune


def _drive(p: argparse.ArgumentParser) -> None:
    p.add_argument("--fpwm", type=float, default=10_000, help="switching frequency, Hz (default 10000)")
    p.add_argument("--divide", type=int, default=10, help="speed loop runs once in so many periods (default 10)")
    p.add_argument("--i-max", type=float, default=30, help="current limit, A (default 30)")
    p.add_argument("--transistors", type=int, choices=(2, 3), default=3)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="drivelab", description="DC motor, H bridge and cascade control")
    sub = p.add_subparsers(dest="command", required=True)
    _drive(sub.add_parser("tune", help="gains from the formulas and stability margins"))
    s = sub.add_parser("start", help="start to 100 rad/s against 5 N m, old controller and cascade")
    _drive(s)
    s = sub.add_parser("position", help="turn the shaft by a number of turns and stop")
    s.add_argument("--turns", type=float, default=10)
    sub.add_parser("brake", help="duty from 0.70 to 0.30 with two and with three transistors")
    sub.add_parser("gains", help="what happens when one gain is too small or too large")
    s = sub.add_parser("results", help="run all experiments and write results.json")
    s.add_argument("--out", type=Path, default=Path("results.json"))
    a = p.parse_args(argv)
    if a.command == "results":
        a.out.write_text(json.dumps(_round(ex.everything()), indent=2) + "\n")
        print(f"wrote {a.out}")
        return 0
    if a.command == "position":
        r = ex.position(a.turns)
        print(f"{a.turns:g} turns in {r['seconds']:.3f} s, overshoot {r['overshoot_mrad']:.3f} mrad")
        print(f"30 A cannot do it faster than in {r['limit_s']:.3f} s")
        return 0
    if a.command == "brake":
        for n in (2, 3):
            b = ex.braking(n)[1]
            print(f"{n} transistors: below 100 rad/s after {b['below_100_rad_s_after_s']:.2f} s", end=", ")
            print(f"lowest current {b['lowest_current_a']:.1f} A, returned to the supply {b['returned_j']:.0f} J")
        return 0
    if a.command == "gains":
        _gains()
        return 0
    c = ex.cascade(fpwm=a.fpwm, divide=a.divide, i_max=a.i_max, transistors=a.transistors)
    if a.command == "tune":
        ti, tw = delays(c)
        print(f"delays: current loop {ti * 1e6:.0f} us, speed loop {tw * 1e6:.0f} us")
        for k, v in tune(c).dict().items():
            print(f"{k:5} {v:.6g}")
        for loop in ("current", "speed"):
            m = margins(c, loop)
            print(f"{loop:8} crossover {m['crossover_hz']:.0f} Hz", end=", ")
            print(f"phase margin {m['phase_margin_deg']:.1f} deg, gain margin {m['gain_margin_db']:.1f} dB")
        return 0
    print(f"{'':32}{'peak rad/s':>11}{'peak A':>9}{'settled s':>11}")
    for name, q in (
        ("report, two transistors", ex.laboratory(2)),
        ("report, three transistors", ex.laboratory(3)),
        ("cascade, same start", c.with_(field_on=False, w0=1.0)),
        ("cascade, field first", c),
    ):
        m = ex.start(q)[1]
        print(f"{name:32}{m['peak_speed']:11.1f}{m['peak_current_a']:9.1f}{m['settled_2_percent_s']:11.3f}")
    return 0


def _gains() -> None:
    print("speed controller, start to 100 rad/s, 15 N m from 0.4 s")
    for what, label in (("speed", "both gains"), ("integral", "integral only")):
        for f in ex.FACTORS[what]:
            m = ex.wrong_gain(what, f)[1]
            print(f"  {label:14} x {f:<5g} lowest with load {m['lowest_speed_with_load']:5.1f} rad/s", end=", ")
            print(f"at the end {m['mean_speed_at_the_end']:5.1f} rad/s", end=", ")
            low, high = m["lowest_current_at_the_end_a"], m["highest_current_at_the_end_a"]
            deviation = m["standard_deviation_of_the_current_at_the_end_a"]
            print(f"current from {low:5.1f} to {high:4.1f} A (standard deviation {deviation:4.1f} A)")
    print("position controller, move of 10 degrees")
    for f in ex.FACTORS["position"]:
        m = ex.wrong_gain("position", f)[1]
        place = m["in_place_after_s"]
        print(f"  {'gain':14} x {f:<5g} highest {m['peak_deg']:5.2f} degrees", end=", ")
        print("never at rest" if place is None else f"in place after {place:.3f} s")
    limit = ex.shaking_limit()
    print("speed loop shakes when its gains are", end=" ")
    print(f"{limit['formula']:.2f} times larger (gain margin), {limit['simulation']:.2f} times (simulation)")


def _round(x):
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_round(v) for v in x]
    return float(f"{x:.6g}") if isinstance(x, float) else x


if __name__ == "__main__":
    sys.exit(main())
