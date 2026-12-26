"""Sharp drawings for the windows of the films: motor, bridge, dials and scope.

Coordinates are units of the desktop (1 unit = 2 pixels of the picture). Everything is drawn four times larger than a
unit and scaled down once, so lines are smooth. The functions get numbers from the simulation and draw them."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parent / "style" / "fonts"
K = 4
INK, PAPER, DARK, GRID = (24, 28, 36), (236, 238, 241), (6, 24, 32), (24, 66, 76)
GREEN, AMBER, BLUE, RED, ICE = (46, 230, 110), (255, 184, 28), (120, 170, 255), (232, 62, 48), (62, 134, 240)
COPPER, IDLE = (201, 122, 48), (138, 108, 78)


def mix(a, b, k):
    k = min(max(float(k), 0.0), 1.0)
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b, strict=True))


@lru_cache(None)
def font(size: float, bold: bool) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"LiberationSans-{'Bold' if bold else 'Regular'}.ttf"), round(size * K))


class Pic:
    """Canvas in units. done() gives the picture with 2w x 2h pixels."""

    def __init__(self, w: int, h: int, bg=PAPER):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * K, h * K), bg)
        self.d = ImageDraw.Draw(self.im)

    def line(self, pts, fill, width=1.0):
        p = [(x * K, y * K) for x, y in pts]
        self.d.line(p, fill=fill, width=max(1, round(width * K)), joint="curve")

    def disc(self, x, y, r, fill=None, edge=None, width=0.75):
        self.d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill, edge, round(width * K))

    def rect(self, x0, y0, x1, y1, fill=None, edge=None, width=0.75, radius=0.0):
        self.d.rounded_rectangle([x0 * K, y0 * K, x1 * K, y1 * K], radius * K, fill, edge, round(width * K))

    def poly(self, pts, fill, edge=None):
        self.d.polygon([(x * K, y * K) for x, y in pts], fill, edge)

    def text(self, x, y, s, size=11.0, fill=INK, bold=False, anchor="la"):
        self.d.text((x * K, y * K), s, fill, font(size, bold), anchor)

    def arc_arrow(self, cx, cy, r, start, sweep, fill, width=4.0):
        """Arc with a head. Angles in radians, counterclockwise."""
        if abs(sweep) < 0.05:
            return
        a = np.linspace(start, start + sweep, 40)
        self.line([(cx + r * np.cos(q), cy - r * np.sin(q)) for q in a], fill, width)
        e, s = start + sweep, np.sign(sweep)
        tip = e + s * 2.2 * width / r
        self.poly(
            [
                (cx + (r - 1.4 * width) * np.cos(e), cy - (r - 1.4 * width) * np.sin(e)),
                (cx + (r + 1.4 * width) * np.cos(e), cy - (r + 1.4 * width) * np.sin(e)),
                (cx + r * np.cos(tip), cy - r * np.sin(tip)),
            ],
            fill,
        )

    def done(self) -> Image.Image:
        return self.im.resize((self.w * 2, self.h * 2), Image.BOX)


# motor --------------------------------------------------------------------------------------------------------------
def _metal(size: int, base, depth: float, turn: float) -> np.ndarray:
    """Turned metal: light that depends on the direction from the centre, with fine rings."""
    y, x = np.mgrid[0:size, 0:size] - (size - 1) / 2
    a, r = np.arctan2(-y, x), np.hypot(x, y)
    light = 1 + depth * np.cos(2 * (a - turn)) + 0.4 * depth * np.cos(4 * (a - turn) + 1) + 0.02 * np.sin(r * 1.1)
    return np.clip(np.array(base)[None, None] * light[..., None], 0, 255).astype(np.uint8)


def _disc_mask(size: int, r: float) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    c = (size - 1) / 2
    ImageDraw.Draw(m).ellipse([c - r, c - r, c + r, c + r], 255)
    return m


@lru_cache(8)
def _stator(r: int, bg) -> Image.Image:
    """Housing, magnet poles and field windings. r is the outer radius in units."""
    p = Pic(2 * r, 2 * r, bg)
    n, rk = 2 * r * K, r * K
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2
        x, y = r + 0.955 * r * np.cos(a), r - 0.955 * r * np.sin(a)
        p.disc(x, y, 0.045 * r, (120, 126, 134), INK, 0.6)
    p.im.paste(Image.fromarray(_metal(n, (138, 146, 158), 0.24, 1.0)), mask=_disc_mask(n, 0.96 * rk))
    p.disc(r, r, 0.96 * r, None, INK, 1)
    p.disc(r, r, 0.855 * r, (34, 40, 50), INK, 1)
    for side in (-1, 1):
        a = np.linspace(-0.62, 0.62, 30)
        out, inn = 0.85 * r, 0.615 * r
        shoe = [(r + side * inn * np.cos(q), r - inn * np.sin(q)) for q in a]
        body = [(r + side * out * np.cos(q), r - out * np.sin(q)) for q in 0.42 * a[::-1]]
        p.poly(shoe + body, (150, 158, 170))
        p.line([*shoe, *body, shoe[0]], INK, 0.75)
        for s in (-1, 1):  # section through the field winding
            for i in range(3):
                for j in range(3):
                    q, z = s * (0.40 + 0.085 * j), (0.70 + 0.062 * i) * r
                    p.disc(r + side * z * np.cos(q), r - z * np.sin(q), 0.029 * r, COPPER, (90, 52, 18), 0.5)
        p.text(r + side * 0.725 * r, r, "N" if side < 0 else "S", 0.15 * r, RED if side < 0 else ICE, True, "mm")
    return p.im


@lru_cache(8)
def _iron(r: int) -> tuple[Image.Image, Image.Image]:
    size = 2 * r * K
    return Image.fromarray(_metal(size, (176, 183, 194), 0.20, 0.9)), _disc_mask(size, 0.585 * r * K)


SLOTS = 12


def _rotor(r: int, bg, angle: float, current: float, full: float) -> np.ndarray:
    im = _stator(r, bg).copy()
    light, mask = _iron(r)
    im.paste(light, mask=mask)
    p = Pic.__new__(Pic)
    p.w = p.h = 2 * r
    p.im, p.d = im, ImageDraw.Draw(im)
    p.disc(r, r, 0.585 * r, None, INK, 0.75)
    level = min(abs(current) / full, 1) ** 0.6
    for k in range(SLOTS):
        a = angle + k * 2 * np.pi / SLOTS
        c, s = np.cos(a), np.sin(a)
        p.line([(r + 0.46 * r * c, r - 0.46 * r * s), (r + 0.58 * r * c, r - 0.58 * r * s)], (34, 40, 50), 0.045 * r)
        x, y = r + 0.465 * r * c, r - 0.465 * r * s
        into = (c < 0) == (current > 0)  # the commutator keeps this pattern fixed in space
        hot = RED if into else ICE
        edge = min(abs(c) / 0.18, 1)  # a coil under a brush changes its direction
        colour = mix(IDLE, hot, level * edge)
        p.disc(x, y, 0.082 * r, colour, INK, 0.75)
        if level * edge > 0.25:
            q, ink = 0.036 * r, mix(colour, (255, 255, 255), 0.85)
            if into:
                p.line([(x - q, y - q), (x + q, y + q)], ink, 0.02 * r)
                p.line([(x - q, y + q), (x + q, y - q)], ink, 0.02 * r)
            else:
                p.disc(x, y, 0.026 * r, ink)
    p.disc(r + 0.325 * r * np.cos(angle), r - 0.325 * r * np.sin(angle), 0.035 * r, (255, 255, 255), INK, 0.5)
    for s in (-1, 1):  # brushes
        p.rect(0.945 * r, r + s * 0.30 * r - 0.055 * r, 1.055 * r, r + s * 0.30 * r + 0.055 * r, (44, 44, 48), INK, 0.6)
    p.disc(r, r, 0.245 * r, COPPER, INK, 0.75)
    for k in range(SLOTS):
        a = angle + (k + 0.5) * 2 * np.pi / SLOTS
        c, s = np.cos(a), np.sin(a)
        p.line([(r + 0.12 * r * c, r - 0.12 * r * s), (r + 0.24 * r * c, r - 0.24 * r * s)], (84, 46, 14), 0.016 * r)
    p.disc(r, r, 0.12 * r, (206, 212, 220), INK, 0.75)
    a = np.array([angle - 0.32, angle + 0.32])
    key = [(r + z * r * np.cos(q), r - z * r * np.sin(q)) for z, q in ((0.07, a[0]), (0.118, a[0]), (0.118, a[1]))]
    p.poly([*key, (r + 0.07 * r * np.cos(a[1]), r - 0.07 * r * np.sin(a[1]))], INK)
    return np.asarray(im, np.uint16)


def motor(p: Pic, cx: float, cy: float, r: int, angle: float, turn: float, current: float, full: float = 30.0):
    """Cross section of the motor. turn is the angle covered during the frame, it becomes the blur of the picture."""
    n = 1 + min(int(abs(turn) / 0.05), 3)
    bg = p.im.getpixel((round((cx - r) * K) + 1, round((cy - r) * K) + 1))
    acc = sum(_rotor(r, bg, angle - turn * 0.5 * k / n, current, full) for k in range(n)) // n
    p.im.paste(Image.fromarray(acc.astype(np.uint8)), (round((cx - r) * K), round((cy - r) * K)))


def torque(p: Pic, cx, cy, r, drive: float, load: float, full: float = 24.0):
    """Arrows round the motor: torque of the motor in green, load in red."""
    p.arc_arrow(cx, cy, r, np.pi / 2 - 0.12 * np.sign(drive), 1.25 * drive / full, (24, 160, 80), 0.05 * r)
    p.arc_arrow(cx, cy, r, -np.pi / 2 + 0.12 * np.sign(load or 1), -1.25 * load / full, RED, 0.05 * r)


def dial(p: Pic, cx, cy, r, value, top, label, unit, colour=RED, digits=0):
    """Needle instrument with the zero in the middle."""
    p.disc(cx, cy, r, (92, 98, 108), INK, 1)
    p.disc(cx, cy, 0.92 * r, (252, 252, 248), INK, 0.6)
    for k in range(-10, 11):
        a = np.pi / 2 - k / 10 * 2.1
        q = 0.70 if k % 5 == 0 else 0.77
        p.line([(cx + z * r * np.cos(a), cy - z * r * np.sin(a)) for z in (q, 0.85)], INK, 1.1 if k % 5 == 0 else 0.6)
    p.text(cx, cy - 0.34 * r, label, 0.21 * r, (70, 76, 86), False, "mm")
    text = f"{value:.{digits}f}"
    p.text(cx, cy + 0.50 * r, "0" if text == "-0" else text, 0.36 * r, INK, True, "mm")
    p.text(cx, cy + 0.76 * r, unit, 0.19 * r, (70, 76, 86), False, "mm")
    a = np.pi / 2 - float(np.clip(value / top, -1.08, 1.08)) * 2.1
    c, s = np.cos(a), np.sin(a)
    p.poly(
        [
            (cx - 0.035 * r * s, cy - 0.035 * r * c),
            (cx + 0.035 * r * s, cy + 0.035 * r * c),
            (cx + 0.80 * r * c, cy - 0.80 * r * s),
        ],
        colour,
    )
    p.disc(cx, cy, 0.09 * r, INK)


# bridge -------------------------------------------------------------------------------------------------------------
def bridge(
    p: Pic, x, y, w, h, on: set[str], i: float, full: float, shift: float, diode: str | None = None, spin: float = 0.0
):
    """Four transistors with their diodes and the motor between them. on: the transistors that conduct now.

    The way of the current is lit, the dots run in its direction."""
    u = h / 100
    xs, xl, xr = x + 0.07 * w, x + 0.30 * w, x + 0.86 * w
    top, low, mid, cm = y + 6 * u, y + 94 * u, y + 50 * u, x + 0.58 * w
    wire = (110, 118, 130)
    for a, b in (
        ((xs, top), (xr, top)),
        ((xs, low), (xr, low)),
        ((xs, top), (xs, low)),
        ((xl, mid), (xr, mid)),
        ((xl, top), (xl, low)),
        ((xr, top), (xr, low)),
    ):
        p.line([a, b], wire, 1.6 * u)
    colour, live = (AMBER if i > 0 else ICE), abs(i) > 0.02
    path, back = [], False
    if live:
        path, back = _path(on, diode, i, xs, xl, xr, top, low, mid)
        glow = mix(DARK, colour, 0.30)
        p.line(path, glow, 7.5 * u)
        p.line(path, mix(DARK, colour, 0.75), 2.6 * u)
    for name, cx, cy in (
        ("Q1", xl, (top + mid) / 2),
        ("Q2", xl, (low + mid) / 2),
        ("Q3", xr, (top + mid) / 2),
        ("Q4", xr, (low + mid) / 2),
    ):
        lit = name in on
        s = 9.5 * u
        fill = (24, 122, 66) if lit else (46, 56, 68)
        p.rect(cx - s, cy - s, cx + s, cy + s, fill, GREEN if lit else (112, 122, 136), 1.2 * u, 2.5 * u)
        p.text(cx, cy, name, 9.5 * u, (255, 255, 255) if lit else (168, 178, 190), True, "mm")
        dx = cx + 19 * u
        hot = diode == name
        edge = colour if hot else (112, 122, 136)
        p.line([(cx, cy - 14 * u), (dx, cy - 14 * u), (dx, cy + 14 * u), (cx, cy + 14 * u)], edge, 1.0 * u)
        p.poly([(dx - 5 * u, cy + 4 * u), (dx + 5 * u, cy + 4 * u), (dx, cy - 4 * u)], edge)
        p.line([(dx - 5 * u, cy - 4.5 * u), (dx + 5 * u, cy - 4.5 * u)], edge, 1.4 * u)
    p.disc(cm, mid, 15 * u, (150, 158, 170), (220, 226, 232), 1.2 * u)
    for k in range(3):
        a = spin + k * 2 * np.pi / 3
        p.line([(cm, mid), (cm + 13 * u * np.cos(a), mid - 13 * u * np.sin(a))], (96, 104, 116), 2.4 * u)
    p.disc(cm, mid, 7.5 * u, (206, 212, 220), INK, 0.8 * u)
    p.text(cm, mid, "M", 9 * u, INK, True, "mm")
    back = back and live
    p.rect(
        xs - 11 * u, mid - 14 * u, xs + 11 * u, mid + 14 * u, (46, 56, 68), ICE if back else (170, 178, 190), 1.2 * u
    )
    p.text(xs, mid - 5 * u, "230", 8.5 * u, (255, 255, 255), True, "mm")
    p.text(xs, mid + 5 * u, "V", 8.5 * u, (255, 255, 255), True, "mm")
    if live:
        q = np.array(path, float)
        z = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        size = (1.6 + 1.6 * min(abs(i) / full, 1)) * u
        for d in np.arange((shift * u) % (11 * u), z[-1], 11 * u):
            a, b = np.interp(d, z, q[:, 0]), np.interp(d, z, q[:, 1])
            blocks = [(cm, mid, 16), (xs, mid, 15), *((c, (e + mid) / 2, 10) for c in (xl, xr) for e in (top, low))]
            if not any(abs(a - bx) < s * u and abs(b - by) < s * u for bx, by, s in blocks):
                p.disc(a, b, size, mix(colour, (255, 255, 255), 0.55))


def _path(on, diode, i, xs, xl, xr, top, low, mid):
    """Closed way of the current. The second value says that it flows back into the supply."""
    if "Q1" in on and "Q4" in on:
        way = [(xs, mid), (xs, top), (xl, top), (xl, mid), (xr, mid), (xr, low), (xs, low), (xs, mid)]
        return (way if i > 0 else way[::-1]), i < 0
    if "Q3" in on and "Q2" in on:
        way = [(xs, mid), (xs, top), (xr, top), (xr, mid), (xl, mid), (xl, low), (xs, low), (xs, mid)]
        return (way if i < 0 else way[::-1]), i > 0
    way = [(xl, mid), (xr, mid), (xr, low), (xl, low), (xl, mid)]
    return (way if i > 0 else way[::-1]), False


# scope --------------------------------------------------------------------------------------------------------------
class Scope:
    """Field of an oscilloscope with a scale at the left. add() draws a curve up to the present moment."""

    def __init__(self, p: Pic, x, y, w, h, lo, hi, t0, t1, marks=(), colour=GREEN, title="", left=30, size=10.0):
        self.p, self.x, self.y, self.w, self.h = p, x + left, y, w - left, h
        self.lo, self.hi, self.t0, self.t1 = lo, hi, t0, t1
        p.rect(x, y, x + w, y + h, DARK)
        for k in range(9):
            q = self.x + k * self.w / 8
            p.line([(q, y), (q, y + h)], GRID, 0.5)
        for v in marks:
            z = self.py(v)
            p.line([(self.x, z), (x + w, z)], GRID, 0.8)
            p.text(self.x - 4, min(max(z, y + size / 2), y + h - size / 2), f"{v:g}", size, colour, False, "rm")
        self.title, self.colour, self.size = title, colour, size

    def px(self, t):
        return self.x + (np.asarray(t) - self.t0) / (self.t1 - self.t0) * self.w

    def py(self, v):
        return self.y + self.h - (np.clip(v, self.lo, self.hi) - self.lo) / (self.hi - self.lo) * self.h

    def add(self, t, v, colour, now=None, width=1.6, glow=True, head=False):
        k = np.linspace(self.t0, self.t1, int(self.w * 2))
        k = k[(k >= t[0]) & (k <= (t[-1] if now is None else now))]
        if len(k) < 2:
            return
        x, y = self.px(k), self.py(np.interp(k, t, v))
        pts = list(zip(x.tolist(), y.tolist(), strict=True))
        if glow:
            self.p.line(pts, mix(DARK, colour, 0.35), width * 3)
        self.p.line(pts, colour, width)
        if head:
            self.p.disc(x[-1], y[-1], 4.2, mix(DARK, colour, 0.5))
            self.p.disc(x[-1], y[-1], 2.4, (255, 255, 255))

    def label(self, corner: str = "ra"):
        """Name of the curve in a corner: ra right top, rd right bottom, ld left bottom."""
        x = self.x + (self.w - 5 if corner[0] == "r" else 5)
        y = self.y + (3 if corner[1] == "a" else self.h - 3)
        self.p.text(x, y, self.title, self.size, self.colour, False, corner)
