"""Python side of the C core."""

from __future__ import annotations

import ctypes as ct
from dataclasses import dataclass, field, replace

import numpy as np

from . import _core
from .motor import LAB8, Motor

_lib = ct.CDLL(_core.__file__)
_D, _I = ct.c_double, ct.c_int32


class _C(ct.Structure):
    _fields_ = (
        [
            (n, _D)
            for n in ["ra", "la", "rf", "lf", "laf", "j", "b", "tf", "vdc", "vf", "ron", "vdiode", "fpwm", "deadtime"]
        ]
        + [(n, _I) for n in ["transistors", "mode", "fixed", "antiwindup"]]
        + [(n, _D) for n in ["kp_i", "ki_i", "kp_w", "ki_w", "kp_p", "i_max", "w_max", "brake", "ref_filter"]]
        + [
            ("divide", _I),
            ("w_filter", _D),
            ("adc_bits", _I),
            ("encoder_lines", _I),
            ("field_on", _I),
            ("w0", _D),
            ("sum0", _D),
        ]
    )


class PiFixed(ct.Structure):
    """Integer controller as the C core and the microcontroller see it."""

    _fields_ = [
        ("kp", _I),
        ("ki", _I),
        ("lo", _I),
        ("hi", _I),
        ("sum", ct.c_int64),
        ("shift", ct.c_uint8),
        ("antiwindup", ct.c_uint8),
    ]


class PiFloat(ct.Structure):
    """The same controller in double precision."""

    _fields_ = [("kp", _D), ("ki", _D), ("lo", _D), ("hi", _D), ("sum", _D), ("antiwindup", _I)]


_ptr = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
_lib.drive_run.restype = ct.c_int64
_lib.drive_run.argtypes = [ct.POINTER(_C), _ptr, _ptr, _I, _I, _ptr, ct.c_void_p, _I, _I]
_lib.pi_fixed_step.restype = _I
_lib.pi_fixed_step.argtypes = [ct.POINTER(PiFixed), _I]
_lib.pi_float_step.restype = _D
_lib.pi_float_step.argtypes = [ct.POINTER(PiFloat), _D]
_lib.pi_fixed_from.restype = None
_lib.pi_fixed_from.argtypes = [ct.POINTER(PiFixed)] + [_D] * 6
I_SCALE, W_SCALE = 128.0, 512.0
MODES = {"duty": 0, "speed-only": 1, "current": 2, "speed": 3, "position": 4}
COLUMNS = ("t", "w", "th", "i", "i_field", "duty", "i_ref", "w_ref", "torque")


@dataclass(frozen=True)
class Config:
    """Everything about the drive except the reference and the load."""

    motor: Motor = LAB8
    vdc: float = 230.0
    vf: float = 230.0
    ron: float = 0.05
    vdiode: float = 0.8
    fpwm: float = 10_000.0
    deadtime: float = 0.0
    transistors: int = 3
    mode: str = "speed"
    fixed: bool = False
    antiwindup: bool = True
    gains: dict = field(default_factory=dict)
    i_max: float = 30.0
    w_max: float = 250.0
    brake: float = 0.0
    ref_filter: float = 0.0
    divide: int = 10
    w_filter: float = 0.0
    adc_bits: int = 0
    encoder_lines: int = 0
    field_on: bool = True
    w0: float = 0.0
    sum0: float = 0.0

    def with_(self, **kw) -> Config:
        return replace(self, **kw)


@dataclass
class Result:
    data: np.ndarray
    wave: np.ndarray | None
    steps: int
    config: Config

    def __getattr__(self, name):
        if name in COLUMNS:
            return self.data[:, COLUMNS.index(name)]
        raise AttributeError(name)


def run(
    config: Config, seconds: float, ref, load=0.0, substeps: int = 100, wave: tuple[int, int] | None = None
) -> Result:
    """Simulate the drive.

    ref and load are numbers or functions of an array of times. wave = (first period, number of periods) keeps the
    voltage and the current inside these periods, not only at their start.
    """
    n = round(seconds * config.fpwm)
    t = np.arange(n) / config.fpwm
    r, m = (
        np.ascontiguousarray(np.broadcast_to(np.asarray(f(t) if callable(f) else f, float), n)) for f in (ref, load)
    )
    g = {"kp_i": 0.0, "ki_i": 0.0, "kp_w": 0.0, "ki_w": 0.0, "kp_p": 0.0, **config.gains}
    c, mo = _C(), config.motor
    for k in ["ra", "la", "rf", "lf", "laf", "j", "b", "tf"]:
        setattr(c, k, getattr(mo, k))
    for k in [
        "vdc",
        "vf",
        "ron",
        "vdiode",
        "fpwm",
        "deadtime",
        "transistors",
        "i_max",
        "w_max",
        "brake",
        "ref_filter",
        "divide",
        "w_filter",
        "adc_bits",
        "encoder_lines",
        "w0",
        "sum0",
    ]:
        setattr(c, k, getattr(config, k))
    for k, v in g.items():
        setattr(c, k, v)
    c.mode, c.fixed, c.antiwindup, c.field_on = (
        MODES[config.mode],
        int(config.fixed),
        int(config.antiwindup),
        int(config.field_on),
    )
    out = np.empty((n, len(COLUMNS)))
    w = np.empty((wave[1] * substeps, 3)) if wave else None
    steps = _lib.drive_run(ct.byref(c), r, m, n, substeps, out, w.ctypes.data if wave else None, *(wave or (0, 0)))
    return Result(out, w, steps, config)


def conducting(duty: float, phase: float, current: float, transistors: int = 3) -> tuple[set[str], str | None]:
    """Transistors that conduct at a moment of the period (0 to 1), and the diode that carries the current.

    The same rules as in core/drive.c: the pulse sits in the middle of the period, in the pause the current goes round
    through Q2 and Q4, or with two transistors through one of them and a diode. Q1 and Q2 are the left leg, Q3 and Q4
    the right one, the odd numbers are at the top. A pause that starts with a current against the duty is not
    described for two transistors, the drive does not get there.
    """
    a, forward = min(abs(duty), 1.0), duty >= 0
    if (1 - a) / 2 <= phase < (1 + a) / 2:
        return ({"Q1", "Q4"} if forward else {"Q3", "Q2"}), None
    if transistors == 3:
        return {"Q2", "Q4"}, None
    diode = "Q2" if forward else "Q4"
    return ({"Q4"} if forward else {"Q2"}), (diode if abs(current) > 1e-9 else None)


def fixed_gains(c: Config, gains) -> tuple[PiFixed, PiFixed]:
    """Current and speed controller in integers, with the scales of the core."""
    current, speed = PiFixed(antiwindup=1), PiFixed(antiwindup=1)
    _lib.pi_fixed_from(ct.byref(current), gains.kp_i, gains.ki_i, I_SCALE, 1.0, -1.0, 1.0)
    _lib.pi_fixed_from(ct.byref(speed), gains.kp_w, gains.ki_w, W_SCALE, I_SCALE, -c.i_max, c.i_max)
    return current, speed


def step_fixed(controller: PiFixed, error: int) -> int:
    """One step of the integer controller."""
    return _lib.pi_fixed_step(ct.byref(controller), error)


def step_float(controller: PiFloat, error: float) -> float:
    """One step of the controller in double precision."""
    return _lib.pi_float_step(ct.byref(controller), error)
