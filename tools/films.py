"""Films of the readme. Every angle, current and switching in them comes from the simulation.

python tools/films.py [NAME ...]                                writes docs/assets/*.webp
python tools/films.py banner --look 0,20,60 --out /tmp/look      only some frames, as PNG
python tools/films.py --mp4 FOLDER                               the same films as mp4 too (needs ffmpeg)"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools" / "style"), str(ROOT / "tools")]
import render as rd  # noqa: E402
from okna import NAVY, Box  # noqa: E402
from ostre import Ostry, zapisz  # noqa: E402
from render import AMBER, BLUE, DARK, GREEN, ICE, INK, PAPER, RED, Pic, Scope  # noqa: E402

from drivelab import __version__, run  # noqa: E402
from drivelab import experiments as ex  # noqa: E402
from drivelab.drive import conducting  # noqa: E402

ASSETS = ROOT / "docs" / "assets"


def put(s: Ostry, c: Box, p: Pic, dx=0, dy=0):
    s.foto(Box(c.x + dx, c.y + dy, p.w, p.h), p.done())


def at(r, t: float) -> int:
    return min(int(t * r.config.fpwm), len(r.t) - 1)


def banner():
    """Start, load, change of direction, stop."""
    base = Ostry(840, 280)
    status = [f"drivelab {__version__}"]
    c = base.window(10, 10, 178, 236, "readme", "notepad", menu=["File", "Edit", "Help"], status=status)
    base.lines(c.x + 8, c.y + 2, ["Motor", "control"], "h1", NAVY, 36)
    base.lines(c.x + 9, c.y + 82, ["DC motor, H bridge", "and three controllers", "in cascade, in C"], "lead", step=19)
    base.lines(c.x + 9, c.b - 30, ["100 rad/s in 0.13 s", "current limit 30 A"], "uib", step=14)

    def ref(t):
        return np.select([t < 0.03, t < 0.72, t < 1.18], [0.0, 100.0, -100.0], 0.0)

    def load(t):
        return np.where((t >= 0.32) & (t < 0.56), 12.0, 0.0)

    seconds, n, slow = 1.45, 144, 7.0
    r = run(ex.cascade(), seconds, ref, load)
    k_of = r.config.motor.k(230.0)
    for f in range(n):
        t = f / n * seconds
        k, k0 = at(r, t), at(r, max(t - seconds / n, 0))
        i, w = r.i[k], r.w[k]
        s = base.copy()
        c = s.window(196, 6, 322, 242, "motor.avi", "motor", status=["simulation", "shaft slowed 7 times"])
        p = Pic(c.w - 2, c.h - 2)
        loaded = load(np.array(t))
        rd.motor(p, 104, p.h / 2, 84, r.th[k] / slow, (r.th[k] - r.th[k0]) / slow, i)
        rd.torque(p, 104, p.h / 2, 92, k_of * i, float(loaded))
        p.text(5, 3, "torque", 10, (24, 140, 70), True)
        if loaded:
            p.text(5, p.h - 15, "load", 10, RED, True)
        rd.dial(p, 257, 48, 44, w, 100, "speed", "rad/s")
        rd.dial(p, 257, 143, 44, i, 30, "current", "A")
        put(s, c, p, 1, 1)
        c = s.window(526, 6, 306, 128, "bridge, 10 kHz slowed down", "power")
        p = Pic(c.w - 2, c.h - 2, DARK)
        phase = (f / 16) % 1
        on, diode = conducting(r.duty[k], phase, i)
        rd.bridge(p, 0, 0, p.w, p.h, on, i, 30, f * 3.2, diode, r.th[k] / slow)
        put(s, c, p, 1, 1)
        c = s.window(526, 140, 306, 108, "scope.exe", "scope")
        p = Pic(c.w - 2, c.h - 2, DARK)
        up = Scope(p, 0, 0, p.w, 46, -118, 118, 0, seconds, (-100, 0, 100), GREEN, "speed, rad/s", 32)
        low = Scope(p, 0, 47, p.w, p.h - 47, -36, 36, 0, seconds, (-30, 0, 30), AMBER, "current, A", 32, 9.0)
        up.add(r.t, r.w_ref, BLUE, t, 1.0, False)
        up.add(r.t, r.w, GREEN, t, 1.8, True, True)
        low.add(r.t, r.i, AMBER, t, 1.8, True, True)
        up.label()
        low.label()
        put(s, c, p, 1, 1)
        tasks = [("notepad", "readme"), ("motor", "motor.avi"), ("power", "bridge"), ("scope", "scope.exe")]
        s.taskbar(tasks, f"{t * 1000:04.0f} ms", active=1)
        yield s


def race():
    """Laboratory 8 with the controller of 2024 and with the cascade. White points: the Simulink scope of the report."""
    old = ex.read_old("lab8_two_transistors")
    a = run(ex.laboratory(2).with_(ron=0.1), 2.0, 100.0, ex.LOAD)
    b = run(ex.cascade(field_on=False, w0=1.0), 2.0, 100.0, ex.LOAD)
    seconds, n, slow = 1.8, 132, 10.0
    for f in range(n + 24):
        t = min(f, n) / n * seconds
        s = Ostry(840, 330)
        for x, r, title, icon, mine in (
            (8, a, "my report, December 2024", "folder", True),
            (424, b, "three controllers in cascade, 2026", "motor", False),
        ):
            k, k0 = at(r, t), at(r, max(t - seconds / n, 0))
            top = f"highest {r.w[: k + 1].max():.0f} rad/s, {np.abs(r.i[: k + 1]).max():.0f} A"
            c = s.window(x, 8, 408, 314, title, icon, status=[top, f"t = {t:.2f} s"])
            p = Pic(c.w - 2, c.h - 2)
            turn = (r.th[k] - r.th[k0]) / slow if f <= n else 0.0
            rd.motor(p, 72, 66, 60, r.th[k] / slow, turn, r.i[k], 60)
            rd.dial(p, 200, 66, 58, r.w[k], 220, "speed", "rad/s", RED if r.w[k] > 105 else INK)
            rd.dial(p, 332, 66, 58, r.i[k], 90, "current", "A", RED if abs(r.i[k]) > 31 else INK)
            p.rect(0, 134, p.w, p.h, DARK)
            up = Scope(p, 0, 134, p.w, 80, 0, 235, 0, seconds, (0, 100, 200), GREEN, "speed, rad/s", 34)
            low = Scope(p, 0, 216, p.w, p.h - 216, 0, 95, 0, seconds, (0, 30, 80), AMBER, "current, A", 34, 9.5)
            y = float(up.py(100))
            for q in np.arange(up.x, up.x + up.w, 8):
                p.line([(q, y), (q + 4, y)], BLUE, 1)
            up.add(r.t, r.w, GREEN, t, 1.8, True, True)
            low.add(r.t, np.abs(r.i), AMBER, t, 1.8, True, True)
            if mine:
                for q in np.arange(0.03, t, 0.045):
                    for z, name in ((up, "speed_rad_s"), (low, "current_a")):
                        v = np.interp(q, old["time_s"], old[name])
                        p.disc(float(z.px(q)), float(z.py(max(v, 0))), 1.7, (255, 255, 255))
            up.label()
            low.label()
            put(s, c, p, 1, 1)
        yield s


def slow():
    """The current loop at work: 1.8 ms of the bridge at 100 rad/s, slowed down 5000 times."""
    first, periods, sub = 400, 18, 200
    heavy = ex.LAB8.__class__(**{**ex.LAB8.__dict__, "j": 1e9})  # the speed does not change in this moment
    step = (first + 1.5) / 10_000

    def ref(t):
        return np.where((t >= step) & (t < step + 11e-4), 1.0, -1.0)

    r = run(ex.cascade(motor=heavy, mode="current", w0=100.0), 0.06, ref, substeps=sub, wave=(first, periods))
    t, v, i = r.wave.T
    ms = (t - t[0]) * 1000
    n = periods * 10
    for f in range(n):
        k = int(f / n * len(t))
        on, diode = conducting(r.duty[first + k // sub], (k % sub) / sub, i[k])
        if on == {"Q2", "Q4"}:
            what = "pause: the current goes round" if i[k] >= 0 else "pause: the motor brakes"
        else:
            what = "pulse: the supply drives the motor" if v[k] * i[k] >= 0 else "pulse: energy goes back to the supply"
        s = Ostry(840, 380)
        status = [f"t = {ms[k]:.2f} ms", "slowed down 5000 times", f"current {i[k]:+.1f} A", what]
        c = s.window(8, 8, 824, 364, "bridge at 10 kHz", "power", status=status)
        p = Pic(c.w - 2, c.h - 2, DARK)
        rd.bridge(p, 20, 4, p.w - 40, 186, on, i[k], 1.5, f * 1.6, diode, r.config.w0 * t[k])
        volts = Scope(p, 0, 192, p.w, 48, -260, 380, 0, ms[-1], (-230, 0, 230), BLUE, "voltage on the motor, V", 34)
        amps = Scope(p, 0, 242, p.w, p.h - 242, -1.6, 1.9, 0, ms[-1], (-1, 0, 1), AMBER, "current, A, blue: wanted", 34)
        amps.add(ms, ref(t), ICE, None, 1.0, False)
        volts.add(ms, v, BLUE, ms[k], 1.3, False)
        amps.add(ms, i, AMBER, ms[k], 2.0, True, True)
        volts.label()
        amps.label()
        put(s, c, p, 1, 1)
        yield s


def brake():
    """The duty falls from 0.70 to 0.30: two transistors coast, three brake."""
    runs = [(m, ex.braking(m)[0]) for m in (2, 3)]
    t0, seconds, n, slow = 0.85, 1.6, 120, 14.0
    for f in range(n + 16):
        t = t0 + min(f, n) / n * seconds
        s = Ostry(840, 330)
        for x, (m, r) in zip((8, 424), runs, strict=True):
            k, k0 = at(r, t), at(r, max(t - seconds / n, 0))
            back = -230 * (r.duty * np.minimum(r.i, 0))[: k + 1].sum() / r.config.fpwm if m == 3 else 0.0
            name = ("two transistors: the motor coasts", "three transistors: the motor brakes")[m - 2]
            status = [f"duty {r.duty[k]:.2f}", f"returned to the supply {back:.0f} J"]
            c = s.window(x, 8, 408, 314, name, "motor", status=status)
            p = Pic(c.w - 2, c.h - 2, DARK)
            p.rect(0, 0, 146, 146, PAPER)
            turn = (r.th[k] - r.th[k0]) / slow if f <= n else 0.0
            rd.motor(p, 73, 73, 66, r.th[k] / slow, turn, r.i[k], 25)
            on, diode = conducting(r.duty[k], (f / 14) % 1, r.i[k], m)
            shift, spin = min(f, n) * 3.0, r.th[k] / slow
            rd.bridge(p, 146, 14, p.w - 150, 118, on, r.i[k], 25, shift, diode, spin)
            up = Scope(p, 0, 150, p.w, 74, 0, 225, t0, t0 + seconds, (0, 100, 200), GREEN, "speed, rad/s", 34)
            low = Scope(p, 0, 226, p.w, p.h - 226, -32, 14, t0, t0 + seconds, (-30, 0), AMBER, "current, A", 34, 9.5)
            up.add(r.t, r.w, GREEN, t, 1.8, True, True)
            low.add(r.t, r.i, AMBER, t, 1.8, True, True)
            up.label()
            low.label()
            put(s, c, p, 1, 1)
        yield s


def _three(what: str, titles, notes, seconds: float, n: int):
    """The same task with one gain too small, right and too large."""
    runs = [ex.wrong_gain(what, q)[0] for q in ex.FACTORS[what]]
    slow = 12.0
    for f in range(n + 14):
        t = min(f, n) / n * seconds
        s = Ostry(840, 312)
        for j, (r, title, note) in enumerate(zip(runs, titles, notes, strict=True)):
            k, k0 = at(r, t), at(r, max(t - seconds / n, 0))
            c = s.window(6 + j * 278, 6, 272, 300, title, "motor", status=[note])
            p = Pic(c.w - 2, c.h - 2)
            if what == "position":
                _pointer(p, 134, 126, 112, float(np.degrees(r.th[k])))
                up = Scope(p, 0, 138, p.w, p.h - 138, 0, 14, 0, seconds, (0, 5, 10), GREEN, "angle, degrees", 28)
                up.add(r.t, np.full(len(r.t), 10.0), BLUE, None, 1.0, False)
                up.add(r.t, np.degrees(r.th), GREEN, t, 1.8, True, True)
            else:
                turn = (r.th[k] - r.th[k0]) / slow if f <= n else 0.0
                rd.motor(p, 66, 68, 60, r.th[k] / slow, turn, r.i[k])
                rd.dial(p, 196, 68, 60, r.i[k], 30, "current", "A", INK if j == 1 else RED)
                up = Scope(
                    p, 0, 138, p.w, p.h - 138, 88, 111, 0, seconds, (90, 95, 100, 105), GREEN, "speed, rad/s", 28
                )
                up.add(r.t, r.w_ref, BLUE, None, 1.0, False)
                up.add(r.t, r.w, GREEN, t, 1.8, True, True)
                if t >= 0.4:
                    x = float(up.px(0.4))
                    p.line([(x, up.y), (x, up.y + up.h)], RED, 0.8)
                    p.text(x + 3, up.y + up.h - 14, "load 15 N m", 9.5, RED, True)
            up.label()
            put(s, c, p, 1, 1)
        yield s


def _pointer(p: Pic, cx, cy, r, degrees: float):
    """Pointer on the shaft over a scale from -2 to 14 degrees. Its movement is drawn five times wider."""

    def place(v, q):
        a = np.pi / 2 - np.radians((v - 6) * 5)
        return cx + q * np.cos(a), cy - q * np.sin(a)

    for v in range(-2, 15):
        p.line([place(v, r * (0.90 if v % 5 else 0.85)), place(v, r * 0.97)], INK, 0.6 if v % 5 else 1.2)
        if v % 5 == 0:
            p.text(*place(v, r * 0.77), f"{v}", 11, INK, True, "mm")
    p.line([place(10, r * 0.86), place(10, r * 1.03)], ICE, 4)
    p.line([(cx, cy), place(degrees, r * 0.94)], RED, 2.6)
    p.disc(cx, cy, 10, (150, 158, 170), INK, 1)


def gain_speed():
    """Both gains of the speed controller."""
    titles = ("gains 20 times too small", "gains from the formula", "gains 5 times too large")
    yield from _three("speed", titles, ("swings, sags under load", "holds the speed", "the current shakes"), 0.8, 110)


def gain_integral():
    """Only the integral of the speed controller."""
    titles = ("no integral", "integral from the formula", "integral 10 times too large")
    notes = ("1.1 rad/s stay missing", "the error goes to zero", "swings and does not settle")
    yield from _three("integral", titles, notes, 0.8, 110)


def gain_position():
    """The gain of the position controller."""
    titles = ("gain 10 times too small", "gain from the formula", "gain 10 times too large")
    notes = ("creeps, in place after 0.50 s", "in place after 0.05 s", "passes the target, shakes")
    yield from _three("position", titles, notes, 0.55, 100)


FILMS = {
    "banner": (banner, "banner", 50, 80),
    "race": (race, "race", 60, 78),
    "slow": (slow, "slow_motion", 50, 78),
    "brake": (brake, "braking", 60, 78),
    "gain_speed": (gain_speed, "gain_speed", 60, 76),
    "gain_integral": (gain_integral, "gain_integral", 60, 76),
    "gain_position": (gain_position, "gain_position", 60, 76),
}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("films", nargs="*", help=", ".join(FILMS))
    a.add_argument("--look", help="numbers of frames, written as PNG")
    a.add_argument("--out", type=Path, default=ASSETS)
    a.add_argument("--mp4", type=Path)
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    look = {int(x) for x in a.look.split(",")} if a.look else None
    for name in a.films or FILMS:
        make, file, ms, quality = FILMS[name]
        frames = []
        for f, s in enumerate(make()):
            if look is None:
                frames.append(s.gotowa())
            elif f in look:
                Image.fromarray(s.gotowa()).save(a.out / f"{file}_{f:03}.png")
        if look is not None:
            continue
        size = zapisz(frames, a.out / f"{file}.webp", ms, quality)
        print(f"{file}.webp {len(frames)} frames, {len(frames) * ms / 1000:.1f} s, {size / 1e6:.2f} MB", flush=True)
        if a.mp4:
            a.mp4.mkdir(parents=True, exist_ok=True)
            h, w = frames[0].shape[:2]
            cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}"]
            cmd += ["-r", f"{1000 / ms}", "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p"]
            cmd += ["-movflags", "+faststart", "-map_metadata", "-1", str(a.mp4 / f"motor_{file}.mp4")]
            subprocess.run(cmd, input=b"".join(x.tobytes() for x in frames), check=True)


if __name__ == "__main__":
    main()
