English | [Polski](details.pl.md)

# Gains, margins and the position loop

Back to the [first page](../README.md). The results of the simulation are in [results.json](../results.json).

## Gains from formulas

The new duty works one period of the bridge after the measurement, and the pulse sits in the middle of the period. Together this is a delay of 1.5 periods, T = 150 us.

- Current loop, modulus optimum: `kp = L / (2 T Vdc)`, and the zero of the controller cancels the time constant L/R of the winding. The open loop is then `exp(-s T) / (2 T s)`. It crosses 1 at `1 / (4 pi T)` = 531 Hz, where the delay costs half a radian, so the phase margin is 90 - 28.6 = 61.4 degrees for any motor.
- Speed loop, symmetrical optimum: `kp = J / (2 k Tw)`, `Ti = 4 Tw`, with Tw = 0.8 ms as the sum of the small delays and k as the torque per ampere.

![Gain and phase of the open current and speed loops with the margins marked](assets/bode.png)

The textbook gives the overshoot of both loops for a small step. The simulation with real switching is close to it:

| Small step | Simulated | Textbook |
|---|---:|---:|
| current | 3.7 % | 4.3 % |
| speed | 49.8 % | 43.4 % |
| speed, with a filter on the reference | 6.6 % | 8.1 % |

All runs of the cascade on the first page use the filter. After a load step of 10 N m the speed falls by 1.2 rad/s and is back within 0.2 rad/s after 9 ms.

## Three wrong gains

### Speed controller, both gains

![Gains 20 times too small, from the formula, 5 times too large](assets/gain_speed.webp)

A small gain answers late and weakly. A large one answers so strongly that the delay of the current loop is enough to make it shake.

![Gain and phase of the speed loop for the three gains, with the reserve marked](assets/wrong_gains.png)

The upper picture shows how strongly the loop answers an error that swings at a given frequency. The place where the curve crosses 0 dB decides. The lower picture says how late the answer comes there. At -180 degrees a correction arrives when the error has already changed its sign, so it makes the error larger. The formula puts the crossing near the highest point of the lower curve, where 34 degrees are left. With gains 20 times too small 13 degrees are left. With gains 5 times too large the answer is 59 degrees too late.

### Speed controller, only the integral

![No integral, integral from the formula, integral 10 times too large](assets/gain_integral.webp)

Without the integral the controller needs an error to ask for a current. Under 15 N m the speed stays 1.1 rad/s too low. The integral removes this error. When it is 10 times too large, the speed swings under the load, down to 92 rad/s, and the current jumps between braking and the limit of 30 A.

### Position controller

![Position gain 10 times too small, from the formula, 10 times too large](assets/gain_position.webp)

A move of 10 degrees, the pointer shows it five times wider. The small gain needs 0.50 s and the gain from the formula 0.05 s. The large one passes the target by 2.7 degrees and never comes to rest, because the current needs time to change its sign.

## Two or three transistors

![Path of the current in the bridge for both ways of switching](assets/bridge.gif)

The same duty of 0.30 at the same speed, slowed to 200 Hz so that it can be seen. With two transistors the pause runs through a diode, the current stops at zero and the motor coasts. With three transistors Q2 conducts during the pause, the current can turn round, and the motor brakes and returns energy to the supply.

## Position

![Ten turns of the shaft: angle, speed and current](assets/position.png)

Far from the target the position controller asks for the speed from which 70 % of the full torque can still stop the motor, and close to it for a speed proportional to the distance. Ten turns take 0.550 s without overshoot. With 30 A no controller could do it faster than in 0.489 s.
