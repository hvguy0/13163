# Non-isolated block: current design (revision G, interleaved)

Bidirectional AC chopper, 120 V to 277 V or 230 V, 10 kW continuous, 20 kW for
10 s, designed for at least 99.06 % efficiency at 35 % load, with no port
contactors. Numbers come from `tools/chopper_doe.py`. It is a paper design:
device data, resistances and standby power are estimates, and at this
efficiency level a few watts decide the result. Section 5 says how much each
assumption is worth. `CERTIFICATION.md` covers what the 99.06 % figure applies
to and the certification path.

## 1. What the target means

Transformer standards define efficiency as output over output plus losses, at
35 % of rated load:

    3.5 kW out, 99.06 %  ->  at most 33.2 W of total loss, including standby

The cost-optimised chopper from `DESIGN_COST.md` manages about 98.4 % at that
point, roughly 57 W. Half of that was a flat 25 W allowance for control and
auxiliaries, which was harmless at 10 kW and is fatal here.

## 2. What changed from the cost-optimised chopper

1. **Soft switching at light load.** Each phase inductor is sized so that
   below about 40 % load its ripple current is larger than its load current.
   The current then reverses every switching cycle and the switches turn on at
   zero voltage. The controller raises the frequency above 50 kHz as load
   falls (60 kHz at 35 % load, about 105 kHz at 10 %) and returns to 50 kHz,
   hard-switched, above about half load. The frequency never goes below
   50 kHz.
2. **Two interleaved phases (revision F).** The power stage is split into two
   identical phases switching 180 degrees apart, each with its own inductor
   and current sensor. What
   interleaving buys: the ripple current in the port capacitors falls sharply
   (output 2.9 A rms at full load), so capacitor loss drops from 2.2 W to
   0.4 W at 35 % load, the low-voltage port capacitance can be halved, and the
   120 V port no longer needs a resonance damper. Each inductor is smaller
   and the two together use less ferrite than the single one did.
3. **Every milliohm is counted.** Fuses, both windings of both EMI chokes,
   busbars and capacitor ESR are in the model with explicit resistance
   targets.
4. **Standby is budgeted item by item** and held to 4.0 W: 2.1 W for
   controller, sensing and communications with the Ethernet controller
   powered down whenever no link is in use, 0.85 W for the seven isolated
   gate supplies, 1.0 W of auxiliary-supply loss. Fans stay off below 80 W of
   dissipation.
5. **No port contactors.** The low-side over-voltage protection is duplicated
   instead: two crowbar devices, each with its own hardware trip.
6. **Lighter inductors, paid for with more silicon (revision G).** Each
   switch group has six devices, not five (48 in the chopper). The lower
   conduction loss is spent on a smaller inductor: three stacked E65/32/27
   ferrite sets per phase, 1.5 kg, against 3.3 kg on two E100/60/28 sets in
   revision F. Predicted efficiency and cost are unchanged to within the
   accuracy of the model; inductor weight falls from 6.6 kg to 3.0 kg for the
   pair. `INTERLEAVING.md` has the comparison, including why two phases were
   kept.
7. **Bipolar gate drive kept** (+15 V / -5 V), with adaptive dead time. The
   model now includes the body-diode conduction loss during dead time.

## 3. Selected design

| Item | Value |
|---|---|
| Topology | Two-phase interleaved bidirectional AC chopper; see `../kicad/` |
| Switches | 8 groups of 6 x 1200 V 40 mohm SiC TO-247-4 (48 devices), one driver per group |
| Inductors | 2 x 32 uH, each on 3 stacked E65/32/27 ferrite sets, 10 turns of 16 mm^2 litz, 6.3 mm total gap, 3.2 mohm, 1.5 kg (model values; a winding design is still to be done) |
| Switching frequency | 50 kHz minimum per phase, raised automatically at light load |
| Standby | 4.0 W |
| Path resistance targets | 2.5 mohm total on the 120 V side, 5.5 mohm on the high side |
| Protection | Fuse and MOV on each port, two independent crowbars on the 120 V side, desaturation detection on every driver, neutral-loss detection |

| | 120 V to 277 V | 120 V to 230 V |
|---|---|---|
| **Efficiency at 35 % load** | **99.16 %** (29.6 W, 60 kHz) | **99.19 %** (28.7 W, 50 kHz) |
| Efficiency at 100 % load | 98.58 % (144 W) | 98.62 % (140 W) |
| 20 kW for 10 s | 461 W, junction 89 C | 461 W, junction 88 C |

These figures include 2.4 W for the high-voltage port resonance damper (see
`IEEE519.md`). Margin to 99.06 % is about 3.6 W. The single-phase revision E
gave 99.13 %.

![Efficiency against load and loss breakdown](img/doe_efficiency.png)

Efficiency against load, 120 V to 277 V:

| Load | 10 % | 20 % | 35 % | 50 % | 75 % | 100 % |
|---|---|---|---|---|---|---|
| Efficiency | 98.4 % | 99.0 % | 99.16 % | 98.9 % | 98.7 % | 98.58 % |
| Loss | 17 W | 20 W | 30 W | 55 W | 98 W | 144 W |

The step down between 35 % and 50 % is where soft switching is lost.

## 4. Where the 29.6 W goes (35 % load, 120 V to 277 V)

| Item | 35 % load | 100 % load |
|---|---|---|
| Switch conduction | 9.6 W | 65.7 W |
| Standby | 4.0 W | 4.0 W |
| Gate drive | 3.4 W | 2.8 W |
| Inductor copper | 3.4 W | 14.0 W |
| Fuses, EMI chokes, busbars | 3.0 W | 24.5 W |
| Harmonic damping network | 2.4 W | 2.4 W |
| Switching | 1.7 W | 20.8 W |
| Inductor core | 1.2 W | 1.5 W |
| Body diode during dead time | 0.6 W | 1.2 W |
| Capacitor ESR | 0.4 W | 1.0 W |
| Fans | 0 | 6.0 W |
| **Total** | **29.6 W** | **143.9 W** |

Against revision F the switches lose 2 W less at 35 % load and the smaller
inductor loses 1.7 W more (its winding window is a quarter of the size, so
its copper loss is nearly four times higher).

## 5. How firm the result is

Each line changes one assumption and shows the 35 % efficiency that results:

| If this turns out worse | Efficiency at 35 % load |
|---|---|
| As designed | 99.16 % |
| Standby 3 W higher | 99.08 % |
| On-resistance 20 % higher | 99.10 % |
| Switching loss doubled | 99.11 % |
| Path resistance 50 % higher | 99.12 % |
| Inductor loss 50 % higher | 99.10 % |

Every single case now stays above 99.06 %; all five together would not.
**Switching speed:** `GATE_TIMING.md` shows that the gate resistors as drawn
switch far more slowly than this model assumes, which would cost about 7 W at
35 % load. Lower resistor values and a gate bus routed over its return are
needed for the figures here to hold; the schematic has not been changed yet.

**Not yet in the model:** the standby budget of 4.0 W was drawn up for the
earlier controller with its Ethernet port powered down. Revision G uses the
TMS320F28P650DK with two EtherCAT ports, and an EtherCAT link cannot be idled
while the unit is on the bus. My estimate is 0.8 to 1.2 W more (two PHYs and a
larger processor), which would put the 35 % point at about 99.13 %. This is an
estimate from typical figures, not from the datasheets.

99.06 % still has to be proven on hardware, with standby power and the
passive path as the items to watch.

## 6. Cost

| Item | Prototype | 1000 units |
|---|---|---|
| SiC switches | $576 | $312 |
| Gate drives | $144 | $72 |
| Inductors (2 phases) | $174 | $73 |
| Two extra isolated gate supplies | $30 | $14 |
| Heatsink and fans | $84 | $37 |
| Port capacitors, snubber | $60 | $25 |
| Fuses, surge protection | $150 | $55 |
| Redundant low-side crowbar | $210 | $65 |
| EMI filters (2 ports) | $380 | $160 |
| Sensing, control, aux supply | $550 | $190 |
| PCBs, busbars, enclosure | $400 | $180 |
| Assembly and test | $420 | $168 |
| **Total** | **$3,178** | **$1,350** |

Manufactured cost (parts, assembly, test); not a selling price, and it does
not include the STATCOM. Interleaving adds about $53 at volume over revision
E ($1,297), almost all of it the second inductor. The heatsink line predates
the mechanical concept in `MECHANICAL.md` and is probably low by $30 to $60.
The inductor price is scaled from ferrite and copper weight, not quoted. The
plug-in card, its eight connector pairs and the EtherCAT parts are not
priced separately; expect $40 to $70 more at volume.

| Configuration | Continuous / peak | 1000-unit cost |
|---|---|---|
| One block | 10 / 20 kW | $1,350 |
| Three-phase bank | 30 / 60 kW | $4,050 |
| Three-phase, 5 in parallel | 150 / 300 kW | $20,250 |

## 7. Behaviour that differs from a transformer

* **No output without control power.** The MOSFETs are normally off, so the
  block is dead until its auxiliary supply starts. The supply draws from
  either port.
* **Off is not isolated.** With the switches off, the output is still coupled
  to the input through capacitance. The upstream disconnect is the isolation
  means, as with a transformer.
* **Fault current is limited** to about 167 A on the 120 V side, twice rated
  current. Downstream protection must be chosen for that.
* **Emissions.** The switching frequency moves between 50 and about 110 kHz
  with load, so the EMI filter must cover that range. With two phases the
  ripple seen at the ports is at twice the switching frequency.

## 8. Isolated block

Not redesigned. It has eight devices in the current path, a transformer and
two unfolders; its best 35 % point so far is well under 99 %, and I do not
expect it to reach 99.06 % without a different topology. Its documents
(`DESIGN.md`, `DESIGN_20KW.md`, `DESIGN_COST.md`) still show port contactors;
the same reasoning for removing them applies.

## 9. Open items

1. Regulatory applicability of the 99.06 % figure: see `CERTIFICATION.md`.
2. Replace estimated device data with datasheet values, especially output
   charge and turn-off energy, which set the soft-switching boundary.
3. Zero-voltage switching holds over 75 % of the line cycle at 277 V (six
   devices have more output capacitance to discharge than five); near the
   voltage zero crossing the energy is too small. The model accounts for the
   residual loss but it has not been simulated at circuit level.
4. Variable-frequency control, zero-crossing commutation and current sharing
   among six paralleled devices and between the two phases are not simulated.
5. The inductor's ripple-current loss uses an assumed AC resistance factor of
   3; with a 6 mm gap in a small window, fringing loss needs a proper design,
   and the smaller inductor makes this the least certain loss in the table.
6. Crowbar and fuse coordination is not calculated.
