# Changelog

## 1.1.0, 2026-12-26

- Films in full resolution: the motor with its bridge and scope, the old controller against the cascade, 1.8 ms of the bridge, braking, three wrong gains. `tools/films.py` draws them from the simulation.
- `drivelab brake` and `drivelab gains`, both in `results.json`.
- `margins` takes the gains of the drive. Before, it always took the gains from the formula.
- `docs/details.md` with the derivation of the gains and a diagram that explains the phase margin. The first page is shorter.
- `results.json` also has the lowest and the highest current, not only the standard deviation, and the first position loop. The calculation time is processor time.
- 60 tests. New ones check the sign of both diodes of the bridge.

## 1.0.0, 2026-12-26

- DC motor, H bridge with two ways of switching and three controllers in cascade, simulated in C.
- Gains from the modulus optimum and the symmetrical optimum, stability margins with real delays.
- The controllers in 32 bit integers, clock cycles measured for an ATmega328P in simavr.
- Curves of the reports from 2024 read from their pictures and compared with the new model.
- Solvers of order 1, 2 and 4 with the exact answer, first order circuits, sine currents.
- 47 tests, notebook, figures made by a script.
