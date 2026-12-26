English | [Polski](README.pl.md)

# motor-control-labs

![A DC motor in section starts, gets a load, changes direction and stops. Next to it needles, the H bridge with the way of the current and a scope](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/motor-control-labs/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![C and Python](https://img.shields.io/badge/C%20and%20Python-3.11%2B-008080)

My laboratory report from December 2024 ended like this: "The speed feedback has been done. However, I do not know how to do the current feedback, and even less the cascade." Two years later I came back to that motor. Now both are here.

This is a simulation of a DC motor, an H bridge and three controllers in cascade: position, speed and current. The motor reaches 100 rad/s in 0.13 s and the current stays at its limit of 30 A. The core is written in C and calculates every switching of the transistors with a step of one microsecond. Ten seconds of the drive take it less than a second.

![The same start with the controller from my report and with the cascade: motors, needles, speed and current](docs/assets/race.webp)

On the left is the controller from the report. The lines are the new simulation, the white points are read from the Simulink picture in the report. On the right is the cascade with the same motor, supply and load.

| Start to 100 rad/s against 5 N m | Highest speed | Highest current | Within 2 % after |
|---|---:|---:|---:|
| report, two transistors | 218.8 rad/s | 82.7 A | 1.49 s |
| report, three transistors | 218.8 rad/s | 82.7 A | 0.80 s |
| cascade, the same start | 100.5 rad/s | 30.0 A | 0.58 s |
| cascade, field winding switched on first | 100.1 rad/s | 30.0 A | 0.13 s |

`drivelab start` prints this table. The results of the simulation are in [results.json](results.json), written by `drivelab results`.

The old controller set the duty of the bridge directly and did not know that a duty cannot be larger than 1. During the whole start its integral kept growing. The motor passed 100 rad/s at full voltage and gained another 119 rad/s before the integral was used up. Then it coasted down to 34 rad/s, because with two transistors nothing brakes it.

At the beginning of the film the shaft turns backwards. The field winding is switched on together with the bridge and its current grows slowly, so for a moment the load is stronger than the motor: -3.7 rad/s with the old controller (-4.3 in the picture of the report), -10.7 with the cascade, which limits the current. That is why the last row of the table switches the field on first.

## Inside the bridge

![Two milliseconds of the bridge: the transistors switch, the lit way of the current changes, the current follows the wanted value](docs/assets/slow_motion.webp)

This is 1.8 ms of the current loop, slowed down 5000 times. The controller wants the current to go from -1 A to 1 A and back. At first the motor brakes and every pulse sends energy back to the supply. After the step the controller leaves the voltage on for a few periods, then it returns to short pulses that hold 1 A. On the way down it turns the voltage round.

## Braking

![The duty falls: with two transistors the motor coasts, with three it brakes and returns energy](docs/assets/braking.webp)

The duty falls from 0.70 to 0.30, there is no load and no controller. With two transistors the pause runs through a diode, the current cannot turn round and the motor needs 2.46 s to get below 100 rad/s. With three transistors it needs 0.19 s. The current goes to -27 A, and 200 J of the 374 J that the shaft loses return to the supply.

The cascade uses three transistors. It stops the motor from 100 rad/s in 0.09 s.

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

The gains come from formulas: the modulus optimum for the current, the symmetrical optimum for the speed. [docs/details.md](docs/details.md) has the derivation, the stability margins and the position loop, which turns the shaft ten times in 0.550 s without overshoot. With 30 A no controller could do it faster than in 0.489 s.

[core/pi.c](core/pi.c) has every controller in double precision and in 32 bit integers. In a run with a start, a load step and a change of direction the speeds of the two versions differ by at most 0.01 rad/s. On an ATmega328P at 16 MHz one step of the current controller takes 863 clock cycles, 54 us, so it fits into the 100 us period of the bridge. I measured this in the simulator simavr with [tools/avr_cycles.py](tools/avr_cycles.py), not on a board.

## When one gain is wrong

![Three motors side by side: gains of the speed controller too small, from the formula, too large](docs/assets/gain_speed.webp)

All three motors start to 100 rad/s and get a load of 15 N m after 0.4 s. With gains 20 times too small the speed swings for a long time and falls to 94 rad/s under the load. With the formula it falls to 98 and comes back. With gains 5 times too large the current swings between 2 and 30 A under the load (standard deviation 7.2 A).

The gain margin says that the loop starts to shake when its gains are 2.73 times larger. In the simulation with real switching it happens at 2.47. `drivelab gains` prints these numbers. The films for the integral and for the position controller are in [docs/details.md](docs/details.md#three-wrong-gains).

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
| this repository | the first position loop, tuned on ten turns, passed the target by 31 % on a move of 0.7 degree, because the current needs 7 ms to go from 22 A to -26 A | half the gain, tests with seven distances from 0.7 degree to 25 turns |
| this repository | `margins` always took the gains from the formula, also for a drive with other gains | it takes the gains of the drive, `tests/test_wrong_gains.py` |
| this repository | the first reading of the old pictures missed the current of 0 A, the line is darker there | lower threshold, brightness as weight in `tools/read_scope.py` |

## Run it

A C compiler is needed.

```bash
git clone https://github.com/hapole0n/motor-control-labs
cd motor-control-labs
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[test]"
drivelab start
drivelab tune --fpwm 20000 --divide 5
drivelab position --turns 3
drivelab brake
drivelab gains
pytest
```

In Python:

```python
from drivelab import Config, run, tune

c = Config(mode="speed", fpwm=20_000)
r = run(c.with_(gains=tune(c).dict()), 1.0, ref=100, load=lambda t: 10.0 * (t > 0.5))
print(r.w[-1], r.i.max())
```

[notebooks/cascade.ipynb](notebooks/cascade.ipynb) goes through the whole drive with plots. It needs `pip install -e ".[plots]" jupyter`.

## Structure

```text
core/        drive.c: motor, bridge and loops, pi.c: controllers in both versions
src/drivelab motor, drive (binding), tune, experiments, ode, circuits, command line
firmware/    measurement of the controllers on an ATmega328P
coursework/  MATLAB code from the reports, unchanged
data/        curves read from the old scope pictures (docs/simulink)
tests/       60 tests: energy balance, algebra, bridge, margins, limits, integers, braking, old reports
tools/       reading of the pictures, clock cycles, films (films.py) and charts (make_assets.py)
docs/        details of the tuning, pictures, films
```

## Limits

- Simulation only. No real motor was connected.
- The motor is a preset from the Simulink library: constant parameters, no saturation of the iron, no heating.
- The supply is ideal and takes the braking energy back. A real one needs a braking resistor or a battery.
- With an encoder of 1000 lines and no filter the current swings between -5 and 20 A (standard deviation 3.5 A). With a filter of 2 ms it stays between 6 and 9 A (standard deviation 0.7 A), but then a load step costs 2.8 rad/s instead of 1.3. The tables above use ideal sensors.

## About

Laboratories of the course Modelling and Simulation of Real-Time Systems, Lublin University of Technology, autumn 2024. The simulation in C, the cascade and the tests were written in December 2026.

The reports are from October to December 2024, their dates are in [coursework/README.md](coursework/README.md). The files were put into git in December 2026, and all commits carry the day on which they were made.

Oleh Kropyva, mail@kropyva.com
