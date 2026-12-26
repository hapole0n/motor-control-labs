"""Read the curves out of the Simulink scope pictures of my reports (docs/simulink) and write them to data/simulink.

The grid lines of a picture give the scale. In every pixel column the curve is the mean row of the yellow pixels,
weighted with their brightness."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# picture, crop, row and value of two grid lines, columns of 0 s and 10 s
SCOPES = {
    "lab5_blocks": {
        "speed_rad_s": ("lab5_blocks_speed", None, (425, 0), (31, 450), (20, 1906)),
        "current_a": ("lab5_blocks_current", None, (391, 0), (38, 100), (20, 1906)),
    },
    "lab5_transfer_functions": {
        "speed_rad_s": ("lab5_transfer_functions_speed", None, (425, 0), (26, 450), (20, 1906)),
        "current_a": ("lab5_transfer_functions_current", None, (393, 0), (39, 100), (20, 1906)),
    },
    "lab8_two_transistors": {
        "speed_rad_s": ("lab8_two_transistors_speed", None, (184, 0), (44, 200), (14, 1277)),
        "current_a": ("lab8_two_transistors_current", None, (188, 0), (37, 80), (14, 1277)),
        "torque_nm": ("lab8_two_transistors_torque", None, (174, 0), (66, 20), (14, 1277)),
    },
    "lab8_three_transistors": {
        "speed_rad_s": ("lab8_three_transistors", (0, 0, 1371, 220), (193, 0), (41, 200), (17, 1358)),
        "current_a": ("lab8_three_transistors", (0, 232, 1371, 450), (146, 0), (30, 80), (17, 1358)),
        "torque_nm": ("lab8_three_transistors", (0, 460, 1371, 674), (119, 0), (17, 25), (17, 1358)),
    },
}


def read(picture, crop, low, high, columns, seconds=9.0) -> tuple[np.ndarray, np.ndarray]:
    """Times and values of one curve. The last second is hidden by the legend."""
    with Image.open(ROOT / "docs" / "simulink" / f"{picture}.png") as im:
        a = np.asarray((im.crop(crop) if crop else im).convert("RGB"), float)
    red, green, blue = np.moveaxis(a, 2, 0)
    weight = np.where((red > 50) & (np.abs(red - green) < 30) & (blue < 0.4 * red), red, 0)
    x = np.arange(columns[0] + 1, columns[0] + round((columns[1] - columns[0]) * seconds / 10))
    weight = weight[:, x]
    seen = weight.sum(0) > 0
    rows = (weight * np.arange(len(a))[:, None]).sum(0)[seen] / weight.sum(0)[seen]
    value = low[1] + (rows - low[0]) * (high[1] - low[1]) / (high[0] - low[0])
    return (x[seen] - columns[0]) / (columns[1] - columns[0]) * 10, value


def main() -> None:
    for name, curves in SCOPES.items():
        found = {k: read(*v) for k, v in curves.items()}
        t = np.arange(0, 8.99, 0.005)
        table = np.stack([t] + [np.interp(t, *f) for f in found.values()], 1)
        with open(ROOT / "data" / "simulink" / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["time_s", *found])
            w.writerows([f"{r[0]:.3f}", *(f"{v:.2f}" for v in r[1:])] for r in table)
        print(name, {k: f"{len(f[0])} columns, {f[1].min():.1f} to {f[1].max():.1f}" for k, f in found.items()})


if __name__ == "__main__":
    main()
