"""Compile the integer controllers for an ATmega328P, run them in simavr and print the number of clock cycles."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from drivelab import Config, fixed_gains, tune

ROOT = Path(__file__).resolve().parents[1]


def main() -> dict:
    c = Config()
    current, speed = fixed_gains(c, tune(c))
    text = "".join(
        f"#define {n} {{{g.kp}L, {g.ki}L, {g.lo}L, {g.hi}L, 0, {g.shift}, 1}}\n"
        for n, g in (("CURRENT", current), ("SPEED", speed))
    )
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "gains.h").write_text(text)
        elf = str(Path(d) / "cycles.elf")
        # the conversion from floating point runs on the PC, the microcontroller gets integers only
        subprocess.run(
            [
                "avr-gcc",
                "-mmcu=atmega328p",
                "-DF_CPU=16000000UL",
                "-O2",
                "-Wall",
                "-ffunction-sections",
                "-Wl,--gc-sections",
                "-I",
                d,
                str(ROOT / "firmware/cycles.c"),
                str(ROOT / "core/pi.c"),
                "-o",
                elf,
                "-lm",
            ],
            check=True,
        )
        out = subprocess.run(
            ["simavr", "-m", "atmega328p", "-f", "16000000", elf], capture_output=True, text=True, timeout=60
        )
        size = (
            subprocess.run(["avr-size", elf], check=True, capture_output=True, text=True).stdout.splitlines()[1].split()
        )
    m = re.search(r"(\d+) (\d+) (\d+)", re.sub(r"\x1b\[[0-9;]*m", "", out.stdout + out.stderr))
    i, w, e = map(int, m.groups())
    return {
        "current_cycles": i - e,
        "speed_cycles": w - e,
        "current_us": (i - e) / 16,
        "speed_us": (w - e) / 16,
        "flash_bytes": int(size[0]) + int(size[1]),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--limit-us", type=float, help="fail when one step of the current controller takes longer")
    limit = p.parse_args().limit_us
    found = main()
    print(json.dumps(found, indent=2))
    if limit and found["current_us"] > limit:
        sys.exit(f"{found['current_us']:.1f} us, the limit is {limit:g} us")
