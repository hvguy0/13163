# How many interleaved phases? (study, not yet adopted)

Question: would 3, 6 or more phases shrink the inductor enough to buy it from a catalogue, cut parts, or raise efficiency?

**Answer: no catalogue inductor fits at any phase count, and two phases remains the cheapest and most efficient choice.**
More phases make each inductor smaller, but the inductors together get heavier, and drivers, gate supplies and standby power grow with every phase.
The study did find one useful change inside the two-phase design: a lighter inductor (1.5 kg instead of 3.3 kg each) if 8 more switches are fitted.

Everything here is a model result from `tools/interleave_study.py` (it reuses the loss model of `tools/chopper_doe.py`).
Core dimensions, prices and catalogue figures are estimates or search-result values; nothing was checked against datasheets or hardware.

![phase-count study](img/interleave_study.png)

## Results

Each row is the cheapest design at that phase count that reaches 99.15 % at 35 % load; where none does, the most efficient one is shown.
Total switch count was allowed to range from 28 to 52.

| Phases | Switches per group | Chopper switches | Gate drivers | Isolated supplies | PWM outputs | Inductor, each | Core set, each | Mass each | Mass total | Efficiency at 35 % | Efficiency at 100 % | Junction at 20 kW | Capacitor ripple in / out | Phase-dependent cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 11 | 44 | 4 | 5 | 8 | 16 µH, 296 A peak | 3 × E100/60/28 | 4.6 kg | 4.6 kg | 99.15 % | 98.55 % | 90 °C | 44 / 25 A | $427 |
| **2** | 6 | 48 | 8 | 7 | 12 | 32 µH, 148 A | 3 × E65/32/27 | 1.5 kg | 3.0 kg | **99.16 %** | 98.58 % | 89 °C | 18 / 2.9 A | $495 |
| 3 | 4 | 48 | 12 | 9 | 16 | 48 µH, 99 A | 2 × E80/38/20 | 1.3 kg | 3.9 kg | 99.16 % | 98.58 % | 89 °C | 13 / 2.3 A | $575 |
| 4 | 3 | 48 | 16 | 11 | 20 | 64 µH, 74 A | 2 × E65/32/27 | 1.1 kg | 4.2 kg | 99.16 % | 98.59 % | 89 °C | 10 / 1.2 A | $648 |
| 5 | 2 | 40 | 20 | 13 | 24 | 80 µH, 59 A | 2 × E80/38/20 | 1.3 kg | 6.4 kg | 99.12 % | 98.51 % | 92 °C | 7 / 0.6 A | $638 |
| 6 | 2 | 48 | 24 | 15 | 28 | 96 µH, 49 A | 2 × E65/32/27 | 1.1 kg | 6.4 kg | 99.15 % | 98.62 % | 89 °C | 7 / 0.7 A | $744 |
| 8 | 1 | 32 | 32 | 19 | 36 | 144 µH, 36 A | 3 × E55/28/25 | 1.0 kg | 7.9 kg | 99.01 % | 98.34 % | 97 °C | 5 / 0.3 A | $775 |
| 10 | 1 | 40 | 40 | 23 | 44 | 160 µH, 30 A | 1 × E71/33/32 | 0.75 kg | 7.5 kg | 99.07 % | 98.49 % | 92 °C | 4 / 0.2 A | $930 |

Phase-dependent cost covers chopper switches, gate drivers, gate supplies, current sensors and inductors at 1,000 units (estimate). The compensator stage, filters and control are the same in every row.
The DOE 2029 level is 99.06 %; eight phases misses it and ten phases has no margin.

## Why more phases does not help much

- **The inductors must store the same energy in total, about 0.7 J at the 20 kW peak, whatever the phase count.**
  Soft switching at light load needs the ripple current in each phase to exceed that phase's load current, so the inductance per phase rises in step with the phase count while the current falls.
- **Each inductor shrinks, but the set grows.** Small cores use their volume less well, and to keep the copper loss down the model has to pick more core than the energy alone needs. Total mass goes from 3 kg at two phases to 6–8 kg at six to ten.
- **Efficiency is flat from one to four phases** (30 W of loss at 35 % load), then falls. Switch loss depends on total silicon, not on how it is divided. Each added phase costs about 0.24 W of standby in two more gate supplies, and core loss rises.
- **Parts count rises.** Every phase adds 4 gate drivers, 2 isolated supplies, a current sensor and an inductor. The switch count stays near 40–48 because the 20 kW peak and the conduction loss set it.
- **The harmonic benefit is real but mostly collected at two phases.** Output-capacitor ripple falls from 25 A (one phase) to 2.9 A (two) to 1.2 A (four). Beyond two phases the capacitors are already sized by the IEEE 519 filter, not by ripple heating, so the filter does not shrink further in this model. A smaller filter redesigned for four or more phases was not modelled.

## Catalogue inductors

| Part (search-result figures) | Type | Stores about | Needed per phase at 6 / 10 phases |
|---|---|---|---|
| Coilcraft AGP4233-104 (100 µH, about 7 A saturation) | ferrite | 2.4 mJ | 117 mJ / 70 mJ |
| Vishay IHDM-1107BB (12 µH, 61 A saturation) | powdered iron | 22 mJ | 117 mJ / 70 mJ |

The largest catalogue parts found are 3 to 50 times too small even at ten phases, and the powdered-iron types would run hot with ripple this large.
Reaching catalogue size would take roughly 30 or more phases, which fails on standby loss, cost and controller outputs.
The practical route to easy manufacture is a custom winding on catalogue cores and bobbins: E65 and E80 cores are stock items, and a contract winder builds to a one-page drawing.

## Robustness and manufacturing

- Fewer, paralleled switches per driver (two phases) need matched gate layout and current sharing. One or two switches per driver (five phases and up) avoid that, but quadruple the driver count and the number of isolation barriers.
- With four or more phases the unit could keep running at reduced power with one phase failed, if each phase had its own fuse. That is not in the present design.
- Turning phases off at light load does not help here: the 35 % point is already soft-switched and dominated by conduction, which gets worse with fewer phases on.
- Inductors of about 1 kg still need chassis mounting. None of the options becomes board-mounted.

## Controller: TMS320F28P650DK with EtherCAT

- The F28P65x family has 18 PWM modules, 36 outputs. The chopper needs 4 per phase plus 4 for the compensator: 12 at two phases, 20 at four, 36 at eight. Ten phases does not fit one device.
- The DK variants are listed with an EtherCAT slave controller. Search results show TMS320F28P650DK9 in 256-ball BGA and 176-pin HLQFP; the ordering table was not opened, so the exact orderable code needs checking.
- It suits two to six phases with room to spare, and would replace the provisional 100-pin controller on page 3. That means a new symbol, footprint and pin assignment.
- EtherCAT needs two Ethernet PHYs. They draw a few tenths of a watt, which matters at the 35 % point, so they should power down when the link is unused, as the Ethernet port does now.

## Recommendation

1. **Stay at two phases.** It is the cheapest option that meets the efficiency target and has the fewest parts. Three or four phases cost $80–150 more per unit and add 0.8–1.2 kg of inductor for no efficiency gain.
2. **Consider the lighter two-phase inductor**: 3 × E65/32/27 per phase (1.5 kg) with 6 switches per group instead of 2 × E100/60/28 (3.3 kg) with 5. Same modelled efficiency, 3.6 kg lighter, 8 more switches. This changes the board and heatsink layout.
3. **Adopt the F28P650DK controller** if EtherCAT is wanted; it is independent of the phase-count decision.
4. Four phases is the fallback if testing shows current sharing among six paralleled switches is a problem: 3 per group, 1.1 kg inductors.

## Sources

- [TI F28P65x datasheet SPRSP69](https://ti.com/lit/pdf/SPRSP69), [TI XF28P650DK9PTP part page](https://www.ti.com/product/TMS320F28P650DK/part-details/XF28P650DK9PTP)
- [Coilcraft AGP4233](https://www.coilcraft.com/en-us/products/power/shielded-inductors/high-current-flat-wire/agp-ver/agp4233/), [element14 AGP4233-104ME](https://my.element14.com/coilcraft/agp4233-104me/inductor-100uh-34a-20-radial/dp/2527009)
- [Vishay IHDM-1107BB](https://www.vishay.com/docs/34574/ihdm-1107bb-x0.pdf), [Mouser WE-HCF](https://www.mouser.co.uk/wurth-we-hcf-inductors)
