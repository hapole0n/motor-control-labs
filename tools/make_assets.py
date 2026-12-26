"""Charts of the readme and the slow film of the two ways of switching. The other films are in films.py.

python tools/make_assets.py [bridge charts]"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools" / "style")]
from okna import BLACK, GREEN, GRID, LIGHT, SCOPE, SHADOW, WHITE, Box, Screen  # noqa: E402
from wykres import okno, plt  # noqa: E402

from drivelab import LAB8, run  # noqa: E402
from drivelab import experiments as ex  # noqa: E402
from drivelab.tune import margins, open_loop  # noqa: E402

OUT = ROOT / "docs" / "assets"
AMBER, REF, STEEL, STEEL_D, COPPER = (255, 176, 0), (120, 170, 255), (150, 158, 168), (104, 112, 124), (196, 118, 34)
HOT, COLD, IDLE = (226, 58, 48), (52, 120, 230), (120, 104, 84)


class Gif:
    """One byte per pixel and a common palette of at most 256 exact colours, written at 2x."""

    def __init__(self):
        self.index, self.frames = {}, []

    def add(self, im):
        a = np.asarray(im).astype(np.uint32)
        codes, inv = np.unique((a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2], return_inverse=True)
        ids = np.array([self.index.setdefault(int(c), len(self.index)) for c in codes])
        self.frames.append(ids[inv].reshape(a.shape[:2]).astype(np.uint8))

    def save(self, path, ms):
        assert len(self.index) <= 256, len(self.index)
        pal = [v for c in self.index for v in (c >> 16, (c >> 8) & 255, c & 255)]
        ims = []
        for f in self.frames:
            p = Image.fromarray(np.repeat(np.repeat(f, 2, 0), 2, 1), "P")
            p.putpalette(pal + [0] * (768 - len(pal)))
            ims.append(p)
        ims[0].save(path, save_all=True, append_images=ims[1:], duration=ms, loop=0, optimize=False, disposal=1)
        if shutil.which("gifsicle"):
            subprocess.run(["gifsicle", "-O3", "--batch", str(path)], check=True)
        print(path.name, len(self.frames), "frames", path.stat().st_size // 1024, "KB")


def ring(s, cx, cy, r, fill, edge=BLACK):
    s.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=edge)


def trace(s: Screen, b: Box, t, y, lo, hi, t0, t1, colour, width=1):
    """Polyline of a signal between two times, one point per pixel column."""
    k = np.linspace(t0, t1, b.w)
    k = k[(k >= t[0]) & (k <= t[-1])]
    if len(k) < 2:
        return
    v = np.interp(k, t, y)
    x = b.x + np.round((k - t0) / (t1 - t0) * (b.w - 1)).astype(int)
    r = b.b - 1 - np.round((v - lo) / (hi - lo) * (b.h - 1)).astype(int)
    s.d.line(list(zip(x.tolist(), np.clip(r, b.y, b.b - 1).tolist(), strict=True)), fill=colour, width=width)


def panel(s: Screen, b: Box, top: int, step: int, colour, unit: str, t1: float) -> Box:
    """Empty oscilloscope field with a scale at the left. Returns the box of the curve."""
    s.rect(b, SCOPE)
    c = Box(b.x + 34, b.y + 3, b.w - 34, b.h - 6)
    s.scope_grid(c, 9, 4)
    s.d.line([(c.x, b.y), (c.x, b.b - 1)], fill=GRID)
    for v in range(0, top + 1, step):
        y = c.b - 1 - round(v / top * (c.h - 1))
        s.text(c.x - 4 - s.width(str(v), "small"), min(max(y - 6, b.y), b.b - 12), str(v), "small", colour)
        s.d.line([(c.x - 2, y), (c.x, y)], fill=colour)
    s.text(c.r - 4 - s.width(unit, "small"), c.y, unit, "small", colour)
    return c


def bridge():
    """Path of the current in the bridge, two ways of switching with the same duty."""
    f = 200.0
    base = dict(
        motor=LAB8.__class__(**{**LAB8.__dict__, "j": 1e9}), mode="duty", fpwm=f, w0=100.0, ron=0.05, vdiode=0.8
    )
    waves = [run(ex.Config(transistors=n, **base), 0.5, 0.30, substeps=1000, wave=(90, 2)).wave for n in (2, 3)]
    n, g = 64, Gif()
    for k in range(n):
        s = Screen(840, 340)
        at = int(k / n * 2000)
        for x, w, title, three in ((8, waves[0], "two transistors", False), (424, waves[1], "three transistors", True)):
            v, i = w[at, 1], w[at, 2]
            pulse = v > 150
            if pulse:
                text = "pulse: supply drives the motor" if i >= 0 else "pulse: energy goes back"
            elif i > 0.02:
                text = "pause: through Q2 and Q4" if three else "pause: through diode and Q4"
            elif i < -0.02:
                text = "pause: the motor brakes"
            else:
                text = "pause: the motor coasts"
            c = s.window(x, 8, 408, 324, title, "motor", status=["yellow: current, A", "blue: voltage", text])
            _schematic(s, c.x + c.w // 2, c.y + 4, pulse, i, three, k)
            box = Box(c.x + 2, c.y + 172, c.w - 4, c.h - 174)
            s.sunken(box, SCOPE)
            box = box.pad(2)
            z = Box(box.x + 34, box.y + 3, box.w - 34, box.h - 6)
            s.scope_grid(z, 8, 4)
            s.d.line([(z.x, box.y), (z.x, box.b - 1)], fill=GRID)
            for val in (8, 0, -8):
                y = z.b - 1 - round((val + 10) / 20 * (z.h - 1))
                s.text(z.x - 4 - s.width(f"{val}", "small"), y - 6, f"{val}", "small", AMBER)
                s.d.line([(z.x - 2, y), (z.x if val else z.r - 1, y)], fill=AMBER if val else GRID)
            volts = np.where(np.abs(w[:, 1]) > 150, 9.0, np.where(np.abs(w[:, 1]) < 5, 0.0, w[:, 1] / 230 * 9))
            trace(s, z, w[:, 0], volts, -10, 10, w[0, 0], w[-1, 0], (70, 120, 200))
            trace(s, z, w[:, 0], w[:, 2], -10, 10, w[0, 0], w[-1, 0], AMBER, 2)
            px = z.x + round(at / 2000 * (z.w - 1))
            s.d.line([(px, z.y), (px, z.b - 1)], fill=(160, 200, 210))
            py = z.b - 1 - round((i + 10) / 20 * (z.h - 1))
            s.d.rectangle([px - 2, py - 2, px + 2, py + 2], fill=WHITE)
        g.add(s.im)
    g.save(OUT / "bridge.gif", 90)
    s.save(OUT / "bridge.png")


def _schematic(s: Screen, cx: int, y: int, pulse: bool, i: float, three: bool, k: int):
    """Four transistors with their diodes, the motor in the middle and the path of the current."""
    top, bottom, mid = y + 12, y + 154, y + 83
    xl, xr, xs = cx - 84, cx + 84, cx - 176
    wire = BLACK
    for a, b in (
        ((xs, top), (xr, top)),
        ((xs, bottom), (xr, bottom)),
        ((xs, top), (xs, mid - 8)),
        ((xs, mid + 8), (xs, bottom)),
        ((xl, mid), (cx - 20, mid)),
        ((cx + 20, mid), (xr, mid)),
    ):
        s.d.line([a, b], fill=wire)
    s.d.line([(xs - 12, mid - 8), (xs + 12, mid - 8)], fill=wire)
    s.d.line([(xs - 6, mid - 3), (xs + 6, mid - 3)], fill=wire, width=2)
    s.d.line([(xs, mid - 3), (xs, mid + 8)], fill=wire)
    s.text(xs + 14, mid - 6, "230 V", "small")
    on = {"Q1": pulse, "Q2": three and not pulse, "Q3": False, "Q4": True}
    diode = not pulse and not three and abs(i) > 0.02
    for name, x, a, b in (("Q1", xl, top, mid), ("Q2", xl, mid, bottom), ("Q3", xr, top, mid), ("Q4", xr, mid, bottom)):
        m = (a + b) // 2
        s.d.line([(x, a), (x, m - 14)], fill=wire)
        s.d.line([(x, m + 14), (x, b)], fill=wire)
        s.d.rectangle([x - 11, m - 14, x + 11, m + 14], fill=GREEN if on[name] else LIGHT, outline=BLACK)
        s.text(x - 16 - s.width(name, "uib") if x == xr else x + 16, m - 7, name, "uib", BLACK if on[name] else SHADOW)
        dx = x + (24 if x == xr else -24)
        hot = name == "Q2" and diode
        s.d.line([(x, a + 8), (dx, a + 8), (dx, b - 8), (x, b - 8)], fill=wire)
        s.d.polygon([(dx - 6, m + 5), (dx + 6, m + 5), (dx, m - 5)], fill=AMBER if hot else LIGHT, outline=BLACK)
        s.d.line([(dx - 6, m - 6), (dx + 6, m - 6)], fill=wire)
    ring(s, cx, mid, 20, STEEL)
    s.text(cx - 6, mid - 10, "M", "leadb")
    if abs(i) < 0.02:
        return
    if pulse:
        path = [(xs, mid - 8), (xs, top), (xl, top), (xl, mid), (xr, mid), (xr, bottom), (xs, bottom), (xs, mid + 8)]
    elif three:
        path = [(xl, mid), (xr, mid), (xr, bottom), (xl, bottom), (xl, mid)]
    else:
        path = [
            (xl, mid),
            (xr, mid),
            (xr, bottom),
            (xl, bottom),
            (xl, bottom - 8),
            (xl - 24, bottom - 8),
            (xl - 24, mid + 8),
            (xl, mid + 8),
            (xl, mid),
        ]
    if i < 0:
        path = path[::-1]
    points = np.array(path, float)
    length = np.r_[0, np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    step = 16
    for d in np.arange((k * 4) % step, length[-1], step):
        x, z = np.interp(d, length, points[:, 0]), np.interp(d, length, points[:, 1])
        if z != mid or abs(x - cx) > 22:
            s.d.ellipse([x - 3, z - 3, x + 3, z + 3], fill=HOT if i > 0 else COLD, outline=BLACK)


def charts():
    inductance()
    bode()
    wrong_gains()
    position()


def inductance():
    """Laboratory 5: two models of one motor that did not agree."""
    old = {n: ex.read_old(f"lab5_{n}") for n in ("blocks", "transfer_functions")}
    new = {la: ex.lab5(la) for la in (0.028, 0.0028)}
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.4, 3.7))
    for ax, column, name, t0, t1 in ((a, "speed_rad_s", "w", 0.35, 1.2), (b, "current_a", "i", 0.0, 0.12)):
        for la, colour in ((0.028, "#000080"), (0.0028, "#d02020")):
            r = new[la]
            k = (r.t >= t0) & (r.t <= t1)
            ax.plot(r.t[k], getattr(r, name)[k], color=colour, lw=1.4, label=f"new model, L = {la} H")
        for key, colour, label in (
            ("blocks", "#000080", "report, integrators"),
            ("transfer_functions", "#d02020", "report, transfer functions"),
        ):
            t, y = old[key]["time_s"], old[key][column]
            k = (t >= t0 + (0.004 if name == "i" else 0)) & (t <= t1)
            step = 1 if name == "i" else 6
            ax.plot(t[k][::step], y[k][::step], "o", ms=4, mfc="none", color=colour, label=label)
        ax.set_xlabel("time, s")
    a.set_title("speed near the peak, rad/s")
    b.set_title("armature current after the start, A")
    a.set_ylim(300, 420)
    a.legend(fontsize=8.5, loc="lower center")
    okno(
        fig,
        OUT / "inductance.png",
        "laboratory 5, one motor, two answers",
        "chart",
        ["points: my report of November 2024", "lines: new model"],
    )


def bode():
    """Open loops with their margins."""
    c = ex.cascade()
    f = np.logspace(0, np.log10(5000), 1500)
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.4, 4.6), sharex=True)
    for loop, colour in (("current", "#c47622"), ("speed", "#008080")):
        h, m = open_loop(c, loop, f), margins(c, loop)
        phase = np.degrees(np.unwrap(np.angle(h)))
        phase -= 360 * round((phase[0] + 90) / 360)
        a.semilogx(
            f, 20 * np.log10(np.abs(h)), color=colour, label=f"{loop} loop, crosses 0 dB at {m['crossover_hz']:.0f} Hz"
        )
        b.semilogx(f, phase, color=colour, label=f"{loop} loop, margin {m['phase_margin_deg']:.0f} degrees")
        at = m["crossover_hz"]
        a.plot(at, 0, "o", color=colour)
        b.plot([at, at], [-180, m["phase_margin_deg"] - 180], color=colour, lw=3, alpha=0.5)
        b.plot(at, m["phase_margin_deg"] - 180, "o", color=colour)
    a.axhline(0, color="k", lw=0.8)
    b.axhline(-180, color="k", lw=0.8)
    a.set_ylim(-40, 70)
    b.set_ylim(-270, -80)
    a.set_title("gain, dB")
    b.set_title("phase, degrees")
    b.set_xlabel("frequency, Hz")
    a.legend(fontsize=9)
    b.legend(fontsize=9, loc="lower left")
    okno(
        fig,
        OUT / "bode.png",
        "open loops of the cascade",
        "scope",
        ["gains from the formulas in tune.py", "delays taken as real delays"],
    )


def wrong_gains():
    """How to read the diagram: gain and phase of the speed loop with three gains."""
    f = np.logspace(0.5, np.log10(1500), 1200)
    fig, (a, b) = plt.subplots(2, 1, figsize=(9.4, 5.0), sharex=True)
    for factor, colour, name in (
        (0.05, "#7a3b96", "20 times too small"),
        (1.0, "#008080", "from the formula"),
        (5.0, "#d02020", "5 times too large"),
    ):
        c = ex.scaled(ex.cascade(), ex.GAINS["speed"], factor)
        h, m = open_loop(c, "speed", f), margins(c, "speed")
        phase = np.degrees(np.unwrap(np.angle(h)))
        phase -= 360 * round((phase[0] + 180) / 360)
        at, left = m["crossover_hz"], m["phase_margin_deg"]
        a.semilogx(f, 20 * np.log10(np.abs(h)), color=colour, label=f"gains {name}")
        a.plot(at, 0, "o", color=colour, ms=8)
        b.plot([at, at], [-180, left - 180], color=colour, lw=4, alpha=0.6)
        b.plot(at, left - 180, "o", color=colour, ms=8)
        text = f"{left:.0f} degrees left" if left > 0 else f"{-left:.0f} degrees too late:\nit shakes"
        b.annotate(
            text,
            (at, left - 180),
            (-4, 14) if left > 0 else (8, -4),
            textcoords="offset points",
            color=colour,
            ha="right" if left > 0 else "left",
        )
        b.axvline(at, color=colour, lw=0.8, ls=":")
        a.axvline(at, color=colour, lw=0.8, ls=":")
    b.semilogx(f, phase, color="#000000", lw=1.4)
    a.axhline(0, color="k", lw=0.8)
    b.axhline(-180, color="k", lw=0.8)
    b.text(3.4, -192, "at -180 degrees the correction pushes the wrong way", va="top", fontsize=9)
    a.set_ylim(-45, 65)
    b.set_ylim(-300, -110)
    a.set_title("how strongly the loop answers, dB (at 0 the answer is as large as the error)")
    b.set_title("how late the answer comes, degrees")
    b.set_xlabel("how fast the error swings, Hz")
    a.legend(fontsize=9)
    status = ["speed loop of the cascade", "the bar is the reserve at the point where the gain crosses 0 dB"]
    okno(fig, OUT / "wrong_gains.png", "one loop, three gains", "chart", status)


def position():
    """Ten turns and stop."""
    c, goal = ex.positioning(), 20 * np.pi
    r, p = run(c, 0.7, goal), ex.position(10)
    fig, axes = plt.subplots(1, 3, figsize=(9.4, 2.9))
    for ax, y, title, colour in zip(
        axes,
        (r.th / 2 / np.pi, r.w, r.i),
        ("angle, turns", "speed, rad/s", "current, A"),
        ("#000080", "#008080", "#c47622"),
        strict=True,
    ):
        ax.plot(r.t, y, color=colour)
        ax.set_title(title)
        ax.set_xlabel("time, s")
    axes[0].axhline(10, color="#808080", lw=0.8, ls="--")
    axes[0].axvline(p["limit_s"], color="#d02020", lw=1, ls=":")
    axes[0].text(
        p["limit_s"] - 0.015, 1.0, "limit for 30 A", rotation=90, ha="right", va="bottom", color="#d02020", fontsize=9
    )
    okno(
        fig,
        OUT / "position.png",
        "ten turns and stop",
        "chart",
        [
            f"in place after {p['seconds']:.3f} s",
            f"30 A cannot do it faster than in {p['limit_s']:.3f} s",
            "no overshoot",
        ],
    )


def main(what):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in what or ("bridge", "charts"):
        globals()[name]()


if __name__ == "__main__":
    main(sys.argv[1:])
