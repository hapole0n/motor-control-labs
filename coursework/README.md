# Code and figures from the reports

The reports of this course are PDF files with my student number on the first page, so the files themselves are not here.
This folder has the MATLAB code copied out of them without changes, mistakes included. The Simulink models were not
kept. Their scope pictures are in [docs/simulink](../docs/simulink).

| Laboratory | Report from | Subject | Here |
|---|---|---|---|
| 1 | 22.10.2024 | matrices, pictures, plots | `lab1/` |
| 3 | 04.11.2024 | differential equations, `dsolve` and Simulink | `lab3/` |
| 4 | 11.11.2024 | first order circuits RC and RL | models only, compared in `tests/test_basics.py` with the closed formula |
| 5 | 16.11.2024 | DC motor with a separate field winding | scope pictures |
| 8 | 11.12.2024 | DC motor with an H bridge and speed control | scope pictures |

What is wrong in `lab1/currents.m`, found two years later:

- `2*pi*50e-6` has no frequency in it. For 10 uF at 50 Hz the current is 14 times larger than on my plot.
- The current of a capacitor leads the voltage, so the sign of `pi/2` is wrong.
- 230 V is the value that a meter shows. The amplitude is 325 V.

`lab1/image_operations.m` worked on a picture from a game, which is not mine and is not here.
