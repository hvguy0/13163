# Revision H: efficiency from no load to full load

Calculated by `../tools/efficiency_curve.py` in 1 % steps of the 10 kW rating.
All 101 points for each of the four cases are in `efficiency_curve.csv`.

**This is the output of a loss model. Nothing has been built or measured.**

![Efficiency and loss against load](img/efficiency_curve.png)

## Conditions the figures assume

| | |
|---|---|
| Method | Loss model of `../../tools/chopper_doe.py`, the same one behind the 99.21 % headline figure. Efficiency = output / (output + loss). |
| Direction and voltages | 277 V or 230 V in, 120 V out, at nominal voltage, 60 Hz sine. The model is symmetric, so the other direction gives the same figure. |
| Load | Resistive, unity power factor, steady. 100 % = 10 kW. |
| STATCOM | Idle (not switching). Its standby share is in the 4 W standby figure. |
| Temperature | Thermally settled at each point. Air inside the enclosure 25 °C or 50 °C. The junction temperature is solved at every point from the loss. |
| Heatsink | 0.085 K/W to the enclosure air with the fans running (the requirement, not a measured value); 0.6 K/W in still air (estimate). |
| Fans | Off until the block loses more than 80 W, then on, adding 6 W. That is the step near 70 to 80 % load. |
| Switching frequency | Chosen by the controller at each point for lowest loss: 50 kHz at high load, rising at light load to keep soft switching (see the table). |
| Dead time | Adaptive, 40 ns per transition in the body diode. |
| Devices | Datasheet values of IMZA120R012M2H (revision 1.20): on-resistance with its temperature dependence, +18 V / -2.5 V gate. Devices in a pair share equally. |
| Included | Switch conduction, switching, body-diode conduction, gate drive, inductor copper and core, capacitor ESR, fuses, both EMI chokes, bus resistance, damping networks, 4 W standby, fans. |
| Not included | About 1 W more when an EtherCAT link is active. Wiring outside the block. |

## Result

Efficiency in %. `*` = fans running. The last three columns are for 277 V, 50 °C.

| Load, % | 277 V, 25 °C | 277 V, 50 °C | 230 V, 25 °C | 230 V, 50 °C | Loss, W | Frequency, kHz | Junction, °C |
|---|---|---|---|---|---|---|---|
| 0 | 12.2 W | 12.3 W | 11.4 W | 11.5 W | 12.3 | 135 | 51 |
| 1 | 89.09 | 89.00 | 89.77 | 89.69 | 12.4 | 135 | 51 |
| 2 | 94.22 | 94.17 | 94.60 | 94.55 | 12.4 | 135 | 51 |
| 3 | 96.05 | 96.02 | 96.32 | 96.28 | 12.4 | 135 | 51 |
| 4 | 97.00 | 96.97 | 97.20 | 97.17 | 12.5 | 135 | 51 |
| 5 | 97.57 | 97.54 | 97.73 | 97.70 | 12.6 | 135 | 51 |
| 10 | 98.70 | 98.68 | 98.78 | 98.76 | 13.4 | 130 | 52 |
| 15 | 99.05 | 99.02 | 99.10 | 99.08 | 14.8 | 115 | 52 |
| 20 | 99.18 | 99.16 | 99.23 | 99.20 | 17.0 | 95 | 54 |
| 25 | 99.24 | 99.20 | 99.28 | 99.24 | 20.1 | 80 | 55 |
| 30 | 99.26 | 99.21 | 99.29 | 99.25 | 23.8 | 70 | 56 |
| 35 | 99.24 | 99.19 | 99.26 | 99.21 | 28.5 | 60 | 58 |
| 40 | 99.23 | 99.17 | 99.18 | 99.13 | 33.4 | 55 | 60 |
| 45 | 99.20 | 99.13 | 99.12 | 99.06 | 39.3 | 50 | 63 |
| 50 | 99.03 | 98.96 | 99.11 | 99.05 | 52.5 | 50 | 70 |
| 55 | 99.01 | 98.94 | 99.09 | 99.02 | 58.8 | 55 | 73 |
| 60 | 98.99 | 98.92 | 99.06 | 99.00 | 65.7 | 55 | 76 |
| 65 | 98.97 | 98.89 | 99.03 | 98.96 | 73.2 | 55 | 80 |
| 70 | 98.93 | 98.78 * | 99.00 | 98.92 | 86.7 | 50 | 57 |
| 75 | 98.83 * | 98.82 * | 98.96 | 98.81 * | 89.3 | 50 | 57 |
| 80 | 98.88 * | 98.80 * | 98.93 * | 98.85 * | 97.2 | 50 | 57 |
| 85 | 98.86 * | 98.77 * | 98.90 * | 98.82 * | 105.7 | 50 | 58 |
| 90 | 98.83 * | 98.74 * | 98.87 * | 98.78 * | 114.7 | 50 | 59 |
| 95 | 98.80 * | 98.71 * | 98.84 * | 98.75 * | 124.3 | 50 | 60 |
| 100 | 98.78 * | 98.67 * | 98.81 * | 98.71 * | 134.3 | 50 | 61 |

- No-load loss: 12.2 to 12.3 W at 277 V, 11.4 to 11.5 W at 230 V. Efficiency at no load is zero by definition.
- Peak: 99.26 % at 30 % load (277 V, 25 °C); 99.21 % at 28 % load (277 V, 50 °C).
- At 35 % load: 99.19 % in 50 °C air, 99.24 % in 25 °C air. Requirement 99.06 %.
- At 100 % load: 98.67 % in 50 °C air, 98.78 % in 25 °C air.

The 100 % figure here is higher than the 98.60 % in `DESIGN.md` because that
table fixes the junction at 80 °C, while this calculation solves it and finds
about 60 °C with the fans at the required 0.085 K/W.

## What the curve does not capture

- The small steps near 40 to 50 % load are where the model leaves soft
  switching and changes frequency; the kinks near 70 to 80 % are the fan
  threshold. A real controller needs hysteresis at both.
- The gate-network simulation (`GATE_TIMING.md`) gives more switching loss
  than this model: 5.1 W instead of 2.3 W at 35 % load, which would make that
  point 99.13 %. The other points have not been recalculated with it.
- Device values are the datasheet figures used by the selection table
  (`../../tools/device_select.py`), not a worst-case lot.
- Below about 5 % load the result is set by the standby and damping losses,
  which are budget figures.
