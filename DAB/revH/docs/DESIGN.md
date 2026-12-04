# Revision H: design values

Twenty Infineon IMZA120R012M2H replace the sixty Wolfspeed C3M0040120K of
revision G: two per chopper switch group, one per STATCOM switch. Everything
here is recalculated with the same loss model as revision G
(`../../tools/chopper_doe.py`), so the two can be compared line by line.
Numbers come from `../tools/revh_design.py` and are stored in `results.json`.

**This is a paper design. Nothing has been built or measured.** Device values
are from the Infineon datasheet, revision 1.20. Values marked "estimate" are
mine.

## Result

| | Revision G | Revision H |
|---|---|---|
| Switches | 60 x C3M0040120K | 20 x IMZA120R012M2H |
| Efficiency at 35 % load, worse ratio | 99.16 % | 99.21 % |
| Efficiency at 100 % load | 98.58 % | 98.60 % |
| Junction at the end of the 20 kW peak, 50 °C enclosure air | 88 °C | 103 °C |
| Gate rails | +15 V / -5 V | +18 V / -2.5 V |
| Phase inductor | 32 µH, 3 x E65/32/27 | unchanged |
| Switching frequency | 50 kHz, rising to 60 kHz at light load | unchanged |
| Heatsink mounting face | 300 x 200 mm | 144 x 200 mm |
| Power board | 312 x 354 mm | 256 x 306 mm |
| Switch cost at 1000 units (survey prices) | $447 | $314 |

The requirement is 99.06 % at 35 % load; revision H has 5.3 W of margin on a
33.2 W allowance.

## Losses

277 V : 120 V, the worse of the two ratios.

| Loss, W | 35 % load, 60 kHz | 100 % load, 50 kHz | 20 kW peak |
|---|---|---|---|
| Switch conduction | 9.3 | 67.0 | 286 |
| Switching | 2.3 | 19.2 | 37 |
| Body diode in dead time | 0.6 | 1.2 | 2.4 |
| Gate drive | 1.4 | 1.2 | 1.2 |
| Inductor copper | 3.4 | 14.0 | 47 |
| Inductor core | 1.2 | 1.5 | 1.5 |
| Capacitor ESR | 0.4 | 1.0 | 2.8 |
| Fuses, EMI chokes, bus | 3.0 | 24.5 | 98 |
| Damping networks | 2.4 | 2.4 | 2.4 |
| Standby | 4.0 | 4.0 | 4.0 |
| Fans | 0 | 6.0 | 6.0 |
| **Total** | **27.9** | **142.0** | **489** |
| **Efficiency** | **99.21 %** | **98.60 %** | |

At 230 V : 120 V the figures are 27.3 W (99.23 %) and 138.4 W (98.64 %).

Check on the switching loss: the datasheet switching energies (580 µJ on,
about 270 µJ off at -2.5 V, at 800 V, 57 A and 2.3 Ω), scaled linearly to the
working voltage and current, give 17.5 W at full load. The loss model gives
19.2 W. The two agree within 10 %.

Still not in the standby figure, as in revision G: about 1 W more whenever an
EtherCAT link is active.

## Junction temperature

The 103 °C is at 50 °C air inside the enclosure. The chain, for the worst
switch group at the end of the 10 s, 20 kW peak:

| Step | Value | Basis |
|---|---|---|
| Air inside the enclosure | 50 °C | assumption |
| Heatsink before the peak | 65 °C | requirement on the heatsink: 15 K rise at full load |
| Heatsink at the end of the peak | 80 °C | requirement on the heatsink: 15 K more in 10 s |
| Loss in the worst group | 60 W, 30 W per device | loss model |
| Junction to case | 0.31 K/W per device | datasheet maximum |
| Insulating pad | 0.45 K/W per device | estimate |
| Junction rise over the heatsink | 23 K | |
| **Junction** | **103 °C** | design limit 125 °C, rating 175 °C |

What other enclosure temperatures do to it, with the alternatives:

| Enclosure air | Two per group (as drawn) | Two per group, ceramic insulator (0.20 K/W, estimate) | Three per group |
|---|---|---|---|
| 40 °C | 92 °C | 84 °C | 81 °C |
| 50 °C | 103 °C | 95 °C | 92 °C |
| 60 °C | 114 °C | 106 °C | 102 °C |
| 70 °C | 125 °C | 116 °C | 112 °C |

The board has no footprints for a third device per group. If the enclosure is
going to run above about 60 °C, the ceramic insulator is the change that
needs no new layout.

What the heatsink has to do: remove 176 W continuously (chopper at 10 kW plus
STATCOM at 8 kvar) with 15 K of rise, which is 0.085 K/W to the air, and hold
at least 159 J/K of heat capacity for the peak. See `MECHANICAL.md`; the
thermal resistance of the heatsink shown there is an estimate and is the
least certain number in this chain.

## Gate drive

Changes taken from the review of the paralleled-discrete traction inverter
(`../../docs/GATE_TIMING.md`, section 6):

| Idea | What revision H does |
|---|---|
| Separate turn-on and turn-off paths with a resistor per device | Done. The driver's two outputs leave the card as two buses (`GON_x`, `GOFF_x`). Each device has its own 1.8 Ω turn-on and 1.8 Ω turn-off resistor at its gate lead. Nothing is shared. |
| Kelvin-source resistor per device | 0.47 Ω each. With the gate resistor this makes 2.27 Ω external, the value the datasheet switching data are taken at. |
| Gate pull-down at the device | 10 kΩ per device on the power board, so a gate is held off with the card unplugged. |
| Gate bus over its return | Written into the layout rules (`../kicad/PCB.md`). The autorouted tracks do not yet do this. |
| Matched devices | Each pair to be matched for threshold; the datasheet range is 3.5 to 5.1 V. See `GATE_TIMING.md` for what unmatched pairs cost. |
| Zener in the desaturation sense path | 2.7 V zener in series with the two sense diodes. |
| Desaturation hold-off transistor | Not added: the UCC21750 holds its DESAT pin low while the output is off. |
| Regulated isolated supplies | Not done. The supplies are the same unregulated family as revision G in the +18 V / -2.5 V version. Still open. |
| Booster stage beside the devices | Not needed with two devices: one driver supplies 5.0 A at turn-on and 5.8 A at turn-off against a 10 A rating. |
| Miller clamp | The clamp pin is tied to the turn-off bus. With a negative off rail it is not relied on. |

Values:

| | Value | Note |
|---|---|---|
| Gate rails | +18 V / -2.5 V | Infineon recommends 15 to 18 V on and -5 to 0 V off. Static limits are -7 and +23 V. |
| Isolated supply | MGJ2D121802SC, 2 W | Part number confirmed (12 V in, +18 V / -2.5 V, 80 mA each). Loads: 0.93 W (domains SA, SB, PA, PB), 0.26 W (C, D), 0.53 W (E). |
| Gate clamp | 20 V + 5.1 V zeners per group | on the power board at the devices |
| Peak gate current | 2.5 A on, 2.9 A off per device | |
| Gate power | 0.35 W per driver at 60 kHz | about 25 mW in each 1.8 Ω resistor |
| Off-state margin | at least 5 V below threshold when hot | threshold falls about 1 V by 175 °C |

## Desaturation protection

- Trips at about 4.7 V drain to source. On the resistive line that is 376 A
  per group hot and 783 A cold; the peak working current is 148 A per group.
  The cold figure is high. A 3.3 V zener would bring it to about 680 A; the
  zener's knee at 0.5 mA is soft, so the level needs setting on the bench.
- Blanking capacitor 22 pF: about 0.6 µs from turn-on into a short to the
  trip, plus the driver's reaction and soft turn-off.
- The device is rated for 2 µs of short circuit at 15 V gate and 800 V. At
  +18 V the withstand time is shorter and Infineon does not state it. The bus
  here is 400 V at most, which helps. **This has to be proven on hardware
  before the block is run at power.**

## STATCOM

One device per switch. 89 W at 8 kvar and 230 V (34.8 A), junction 97 °C.
Revision G with three 40 mΩ devices per switch lost 88 W. DC link, inductor
and control are unchanged.

## Current margins

74 A peak per device at 20 kW with equal sharing, against a 455 A pulsed
rating and 91 A continuous at 100 °C case. 42 A rms per device during the
peak.

## Control changes

Carried over from the gate-timing study and now part of the control
description:

- **DC-nulling loop.** The two half cycles are switched by different driver
  pairs, whose pulse widths can differ by up to 70 ns. Uncorrected that puts
  up to 0.44 V DC on the 120 V port at 50 kHz, enough to saturate a magnetic
  load. A slow integrator on the measured DC component of the 120 V port
  voltage trims the duty of one half cycle against the other. Bandwidth about
  1 Hz. The existing voltage sensor on that port is used; its offset has to
  be calibrated at start-up with the block idle.
- **Dead time** is calibrated per unit at test, then held adaptive as before.

## Unchanged from revision G

Topology, interleaving, inductors, capacitors, filters, surge parts, crowbars,
sensing, controller, communication, card outline and connector scheme. The
1200 V rating stays because the 320 Vac varistor on the high-voltage port
lets surges reach about 850 V.

## Open items specific to this revision

1. Short-circuit withstand at +18 V (above).
2. MGJ2D121802SC regulation and its output at light load (the part number is confirmed, see `PARTS.md`).
3. Heatsink thermal resistance against the 0.085 K/W requirement.
4. Threshold matching of pairs: procedure and limits.
5. Lead forming and pin order of the TO-247-4 against the Infineon drawing
   (the datasheet pin order, drain, source, Kelvin source, gate, matches the
   footprint used).
6. Price is one distributor's 510-piece figure from the survey, not a quote.
