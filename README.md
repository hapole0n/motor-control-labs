English | [Polski](README.pl.md)

# motor-control-labs

![Animated banner: cross section of a DC motor that turns, with needles for speed and current and an oscilloscope](docs/assets/banner.gif)

[![CI](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![C and Python](https://img.shields.io/badge/C%20and%20Python-3.11%2B-008080)

A DC motor, an H bridge and three controllers in cascade: position, speed and current. Every switching of the transistors is simulated in C, and ten seconds of the drive with a step of one microsecond take less than a second. The gains come from formulas. The motor reaches 100 rad/s in 0.13 s and its current stays at the limit of 30 A.

My laboratory report from December 2024 ended like this: "The speed feedback has been done. However, I do not know how to do the current feedback, and even less the cascade." Two years later I came back to that motor and did both.

![Start of the motor with the controller from the report and with the cascade, side by side](docs/assets/race.gif)

On the left is the controller from the report. The lines are the new simulation, the white points are read from the Simulink picture in the report. On the right is the cascade with the same motor, supply and load.

| Start to 100 rad/s against 5 N m | Highest speed | Highest current | Within 2 % after |
|---|---:|---:|---:|
| report, two transistors | 218.8 rad/s | 82.7 A | 1.49 s |
| report, three transistors | 218.8 rad/s | 82.7 A | 0.80 s |
| cascade, the same start | 100.5 rad/s | 30.0 A | 0.58 s |
| cascade, field winding switched on first | 100.1 rad/s | 30.0 A | 0.13 s |

`drivelab start` prints this table. All numbers of this page are in [results.json](results.json), written by `drivelab results`.

## Why the old controller ran over

The speed controller set the duty of the bridge directly and did not know that a duty cannot be larger than 1. During the whole start its integral kept growing. The motor passed 100 rad/s at full voltage and needed another 119 rad/s before the integral was used up. Then the transistor closed and the motor coasted down to 34 rad/s, because with two transistors nothing brakes it.

## How the cascade works

```mermaid
flowchart LR
    A[target angle] --> P[position, P]
    P -->|speed wanted| S[speed, PI, 1 kHz]
    S -->|current wanted, at most 30 A| C[current, PI, 10 kHz]
    C -->|duty| H[H bridge]
    H --> M[DC motor]
    M -.->|current| C
    M -.->|speed| S
    M -.->|angle| P
```

The speed controller does not set a voltage any more. It asks for a current, and this request has a limit. Each controller stops its integral when its output is at the limit and the error pushes further.

### Gains from formulas

The new duty works one period of the bridge after the measurement, and the pulse sits in the middle of the period. Together this is a delay of 1.5 periods, T = 150 us.

- Current loop, modulus optimum: `kp = L / (2 T Vdc)`, and the zero of the controller cancels the time constant L/R of the winding. The open loop is then `exp(-s T) / (2 T s)`. It crosses 1 at `1 / (4 pi T)` = 531 Hz, where the delay costs half a radian, so the phase margin is 90 - 28.6 = 61.4 degrees for any motor.
- Speed loop, symmetrical optimum: `kp = J / (2 k Tw)`, `Ti = 4 Tw`, with Tw = 0.8 ms as the sum of the small delays and k as the torque per ampere.

![Gain and phase of the open current and speed loops with the margins marked](docs/assets/bode.png)

The textbook gives the overshoot of both loops for a small step. The simulation with real switching is close to it:

| Small step | Simulated | Textbook |
|---|---:|---:|
| current | 3.7 % | 4.3 % |
| speed | 49.8 % | 43.4 % |
| speed, with a filter on the reference | 6.6 % | 8.1 % |

The filter is used in all the runs above. After a load step of 10 N m the speed falls by 1.2 rad/s and is back within 0.2 rad/s after 9 ms.

### Two or three transistors

![Path of the current in the bridge for both ways of switching](docs/assets/bridge.gif)

The same duty of 0.30 at the same speed, slowed to 200 Hz so that it can be seen. With two transistors the pause runs through a diode, the current stops at zero and the motor coasts. With three transistors Q2 conducts during the pause, the current can turn round, and the motor brakes and returns energy to the supply.

### Position

![Ten turns of the shaft: angle, speed and current](docs/assets/position.png)

Far from the target the position controller asks for the speed from which 70 % of the full torque can still stop the motor, and close to it for a speed proportional to the distance. Ten turns take 0.550 s without overshoot. With 30 A no controller could do it faster than in 0.489 s.

### The same controllers in integers

[core/pi.c](core/pi.c) has every controller in double precision and in 32 bit integers. In a run with a start, a load step and a change of direction the speeds of the two versions differ by at most 0.01 rad/s. On an ATmega328P at 16 MHz one step of the current controller takes 863 clock cycles, 54 us, so it fits into the 100 us period of the bridge. I measured this in the simulator simavr with [tools/avr_cycles.py](tools/avr_cycles.py), not on a board.

## Is it the same motor

I read the curves out of the scope pictures in my old reports and laid the new model over them.

- Laboratory 8, two transistors: highest current 82.7 A in the report and 82.7 A here, highest speed 218.1 and 218.8 rad/s. The speeds differ by 0.8 rad/s (root mean square). One pixel of the old picture is 1.4 rad/s.
- Laboratory 8, three transistors: braking current -31.3 A in the report and -30.9 A here. The peak of the speed is 5 rad/s lower in the report and I do not know why.
- Laboratory 5: the comparison found a mistake.

![Speed and current of laboratory 5, points from the report and lines from the new model](docs/assets/inductance.png)

In that report I modelled one motor twice, with integrators and with transfer functions. The pictures looked alike and I went on. They are not alike: one peak is at 412 rad/s, the other at 407. The new model gives the second curve only with an inductance of 0.0028 H. The task said 0.028 H.

## What went wrong and what I changed

| Where | Mistake | Now |
|---|---|---|
| laboratory 5, 2024 | inductance ten times too small in the second model | found by laying the curves over each other, `tests/test_reports.py` keeps the proof |
| laboratory 8, 2024 | integral without a limit, 119 % overshoot, 83 A | limits and a stopped integral in every controller |
| laboratory 8, 2024 | report says 100 RPM, the signal was in rad/s, so the motor ran at 955 RPM | units in the names of all columns |
| laboratory 1, 2024 | capacitor current 14 times too small and with the wrong sign of the phase | `circuits.py` with complex impedance |
| this repository | the first position loop, tuned on ten turns, passed the target by 31 % on a move of 0.7 degree, because the current needs 7 ms to change its sign | half the gain, tests with seven distances from 0.7 degree to 25 turns |
| this repository | the first reading of the old pictures missed the current of 0 A, the line is darker there | lower threshold, brightness as weight in `tools/read_scope.py` |

## Run it

A C compiler is needed.

```bash
git clone https://github.com/hapole0n/motor-control-labs
cd motor-control-labs
pip install -e ".[test]"
drivelab start
drivelab tune --fpwm 20000 --divide 5
drivelab position --turns 3
pytest
```

In Python:

```python
from drivelab import Config, run, tune

c = Config(mode="speed", fpwm=20_000)
r = run(c.with_(gains=tune(c).dict()), 1.0, ref=100, load=lambda t: 10.0 * (t > 0.5))
print(r.w[-1], r.i.max())
```

[notebooks/cascade.ipynb](notebooks/cascade.ipynb) goes through the whole drive with plots.

## Structure

```text
core/        drive.c: motor, bridge and loops, pi.c: controllers in both versions
src/drivelab motor, drive (binding), tune, experiments, ode, circuits, command line
firmware/    measurement of the controllers on an ATmega328P
coursework/  MATLAB code from the reports, unchanged
data/        curves read from the old scope pictures (docs/simulink)
tests/       47 tests: energy balance, algebra, margins, limits, integers, old reports
tools/       reading of the pictures, clock cycles, figures of this page
```

## Limits

- Simulation only. No real motor was connected.
- The motor is a preset from the Simulink library: constant parameters, no saturation of the iron, no heating.
- The supply is ideal and takes the braking energy back. A real one needs a braking resistor or a battery.
- With an encoder of 1000 lines and no filter the current ripples by 3.5 A, with a filter of 2 ms by 0.7 A, but then a load step costs 2.8 rad/s instead of 1.3. The tables above use ideal sensors.

## About

Laboratories of the course Modelling and Simulation of Real-Time Systems, Lublin University of Technology, autumn 2024. The simulation in C, the cascade and the tests were written in December 2026.

Oleh Kropyva, mail@kropyva.com
