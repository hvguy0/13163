# Gate timing, revision H

Same method as `../../docs/GATE_TIMING.md`, rerun for two IMZA120R012M2H per
group with the new gate network (`../tools/gate_timing_h.py`, results in
`results_gate_timing.json`). The simulation is a simplified model of the gate
loop with estimated capacitances; it has not been checked against a
measurement.

## Gate path

Each driver's two outputs cross the card connector as a turn-on bus and a
turn-off bus. Every device has its own 1.8 Ω resistor from each bus, a 0.47 Ω
Kelvin-source resistor and a 10 kΩ pull-down, all at its leads.

Path from driver to the farthest device, from the routed boards
(`../kicad/sst10kva/gate_lengths.json`): 33 mm shortest, 138 mm longest
(group Q2A). Revision G was about 210 mm. All 24 buses are connected in
KiCad's check; for 6 of them the length script could not follow the copper
end to end and uses a straight-line estimate. The bus tracks are 0.6 mm wide
on the power board, with neck-downs to 0.25 mm in places
(`../kicad/PCB.md`).

The phase-A groups have the longer paths. The card has one row of connectors
along its edge, so the connectors of the two phases alternate and each one
sits nearer to one of the two rows it serves.

## Inside a group of two

| Pair | Turn-on spread | Turn-off spread | Peak current in one device at 20 kW |
|---|---|---|---|
| Identical parts | 0.6 ns | 0.1 ns | 78 A (even share 74 A) |
| Same lot, ±0.3 V threshold | 6 ns | 8 ns | 118 A |
| Unmatched, anywhere in the datasheet range | 29 ns | 10 ns | 133 A |
| Worst corner, 3.5 V with 5.1 V | 22 ns | 5 ns | 112 A |

Layout contributes under 1 ns. Threshold spread is the whole story, and the
Infineon range (3.5 to 5.1 V) is as wide as the Wolfspeed one was. With an
unmatched pair, one device can carry nearly all the current during an edge:
133 A against a 455 A pulsed rating, so it is survivable, but that device
takes most of the switching loss. Matching the two devices of each pair for
threshold is therefore still required. With 10 pairs it is a small job.

## Between groups that commutate with each other

| Contribution | Turn-on | Turn-off |
|---|---|---|
| Controller edge placement | 5 ns | 5 ns |
| Driver propagation, part to part (datasheet maximum) | 30 ns | 30 ns |
| Gate-path length, worst pair | 2 ns | 2 ns |
| Group threshold, 3.5 V against 5.1 V | 4 ns | 7 ns |
| Isolated supply voltage, ±7 % | 2 ns | 2 ns |
| Slower device inside the group | 22 ns | 5 ns |
| **Worst case, all adverse** | **65 ns** | **50 ns** |
| Root-sum-square | 38 ns | 32 ns |

Revision G: 91 ns worst case, 44 ns root-sum-square. The driver is now the
largest term by a wide margin and it has not changed. The term for the slower
device inside the group falls to about 6 ns with matched pairs.

## Switching speed against the loss model

| Switching loss | 100 % load | 35 % load |
|---|---|---|
| Loss model used for the efficiency figures | 19.2 W | 2.3 W |
| Gate-loop simulation, 1.8 Ω turn-off | 24.3 W | 5.1 W |
| Gate-loop simulation, 1.0 Ω turn-off | 22.3 W | 3.8 W |
| Datasheet energies scaled linearly | 17.5 W | not meaningful at these currents |

In revision G the network as drawn simulated at 46 W and 8.5 W, more than
twice the model. Here the two are within about 25 % at full load. At 35 % load
the simulation is 2.8 W above the model. If the simulation is right, the
efficiency at 35 % load is 99.13 % instead of 99.21 %, which still meets
99.06 % with 2.5 W to spare. Fitting 1.0 Ω turn-off resistors recovers 1.3 W
of that; because turn-on and turn-off resistors are now separate parts, it is
a value change only. I have left 1.8 Ω in the parts list because it matches
the datasheet test condition and the right value should come from a
double-pulse test.

## Unchanged from revision G

The two half cycles are still switched by different driver pairs, so the
on-times can differ by up to 70 ns: up to 0.44 V DC on the 120 V port at
50 kHz (0.52 V at 60 kHz) without correction. The DC-nulling loop described
in `DESIGN.md` is required.
