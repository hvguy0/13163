# Gate-timing offsets: how large, and what they cost (revision G)

Produced by `tools/gate_timing.py`, using gate-path lengths read from the
boards by `kicad/pcb_gatelen.py`. It is a simulation of a simplified circuit,
not a measurement. Threshold range, internal gate resistance, input
capacitance and the 223 A pulsed-current rating are from the Wolfspeed
C3M0040120K datasheet (2023 issue); the charge-equivalent capacitances are my
reduction of its charge figures. Driver figures (30 ns part-to-part skew,
30 ns pulse-width distortion, both maximum) are from TI's UCC21750 datasheet.
Section 5 reviews the gate drive of Tesla's paralleled-discrete inverters and
what it offers this design.

![Summary](img/gate_timing.png)

## Short answers

| Question | Answer |
|---|---|
| Worst offset between paralleled devices in one group | **About 25 ns at turn-on** (one device at 1.8 V threshold next to five at 3.6 V, longest bus). 17 ns for parts from one lot. Layout alone: 3 to 9 ns |
| Worst offset between two groups that commutate | **About 90 ns** with everything at its limit in the bad direction; about 45 ns as a root-sum-square |
| Does anything break? | No device limit is exceeded in the model. The most loaded device sees about 76 A during an edge at 20 kW peak (fair share 25 A), against a pulsed rating of 223 A |
| Efficiency cost of the offsets themselves | 0.15 W at 35 % load if dead time is calibrated per unit, 0.7 W with a statistical margin, 1.4 W with a full worst-case margin (99.16 % becomes 99.12 %) |
| Most serious system effect | **DC on the output.** Up to 70 ns difference in on-time between the positive and negative half cycles gives up to 0.44 V DC on the 120 V port at 50 kHz (0.83 V at 95 kHz) unless the controller nulls it |
| Found on the way | **The gate network as drawn is too slow**, independent of any offset. It roughly doubles switching loss at full load and would cost about 7 W at 35 % load, which is more than the whole margin to 99.06 % |

## 1. Inside one group (six devices, one driver)

The driver is on the card. Its output crosses a connector and runs along the
row as a bus, with one 3.3 ohm gate resistor and one 1 ohm Kelvin-source
resistor per device. Path lengths, driver to device:

| Group | Nearest device | Farthest device |
|---|---|---|
| Q1A, Q3A | 64 mm | 164 mm |
| Q2A, Q4A | 109 mm | **209 mm** |
| Q1B, Q3B | 44 mm | 144 mm |
| Q2B, Q4B | 51 mm | 151 mm |
| STATCOM QB (longest of the four) | 154 mm | 194 mm |

The power-board part of each length is a right-angle distance from the socket
to the gate resistor, because the socket-to-bus links are not routed yet.
These are longer than the "about 135 mm" I quoted earlier; that figure was
wrong for the phase A groups, whose sockets sit on the far side of the card.

Offset between the first and the last device to start conducting, longest
group, hard turn-on:

| Devices in the group | Bus over its return plane | Bus with no adjacent return (as autorouted) |
|---|---|---|
| Identical (layout only) | 2.7 ns | 8.6 ns |
| One lot, threshold within 0.3 V (my assumption) | 11 ns | 17 ns |
| Worst corner: one at 1.8 V nearest the driver, five at 3.6 V | 17 ns | **24.5 ns** |

Threshold spread, not track length, is the larger contributor. The script
also reports offsets of 50 to 75 ns for unsorted parts; those are devices
with a high threshold that start conducting after the voltage edge is over
(or stop before it starts), which does no harm.

What it does to current sharing during an edge:

| | Fair share | Most loaded device, one lot | Most loaded device, worst corner |
|---|---|---|---|
| 10 kVA continuous (turn-off at 89 A per phase) | 15 A | 44 A | 57 A |
| 20 kW peak (turn-off at 148 A per phase) | 25 A | 60 A | 76 A |

* The device with the lowest threshold turns on first and off last, so it
  takes the largest share in both edges: 2 to 4.5 times the average
  switching energy.
* With unsorted parts that device would run about 14 K hotter than its
  neighbours at full load **with the gate network as drawn** (16 W of
  switching loss in one device against 4.6 W average). With the faster gate
  network of section 4 the difference shrinks in proportion to the switching
  loss.
* No runaway: 14 K lowers that device's threshold by about 50 mV, small
  against the spread that caused it.
* After each edge the currents settle to the split set by on-resistance
  within a few hundred nanoseconds, so conduction loss is not affected.
* At 35 % load the turn-on is at zero voltage, so turn-on offsets cost
  nothing there; turn-off offsets still concentrate the turn-off loss.
* Not modelled: the inductance between neighbouring devices (it slows the
  redistribution, so these peak currents are on the high side), and
  oscillation between paralleled devices.

## 2. Between two groups that commutate with each other

| Contribution | Turn-on | Turn-off |
|---|---|---|
| Driver propagation delay, part to part (datasheet maximum) | 30 ns | 30 ns |
| Slowest device inside the group (section 1) | 24.5 ns | 8 ns |
| Different gate-bus lengths in the worst pair (STATCOM QC and QD) | 15 ns | 15 ns |
| Group threshold, 1.8 V against 3.6 V | 11 ns | 11 ns |
| Controller edge placement without high-resolution mode (estimate) | 5 ns | 5 ns |
| Isolated supply voltage, plus or minus 7 % (estimate) | 5 ns | 1.4 ns |
| **All at their limits, all adverse** | **91 ns** | **71 ns** |
| Root-sum-square | 44 ns | 37 ns |

The chopper pairs that commutate (Q1 with Q3, Q2 with Q4, same phase) have
equal bus lengths by symmetry, so the 15 ns layout term applies only to the
STATCOM. Nominal delay from driver output to conduction is 50 to 61 ns at
turn-on and 97 to 112 ns at turn-off.

## 3. Impact on the system

**Dead time and efficiency.** The dead time has to cover the offset, or the
series and shunt switches conduct together across the 277 V port. Whatever
margin is added is spent in the body diode:

| Dead-time policy | Extra body-diode time | Efficiency at 35 % load |
|---|---|---|
| Loss model as it stands | 0 | 99.161 % |
| Delay of each driver channel measured at test and stored | 10 ns | 99.157 % (0.15 W) |
| Fixed margin, root-sum-square | 44 ns | 99.143 % (0.7 W) |
| Fixed margin, full worst case | 91 ns | 99.122 % (1.4 W) |

All three stay above 99.06 % on their own. The loss model's "adaptive dead
time" assumption (40 ns in the body diode) is only achievable with per-unit
calibration or closed-loop adjustment.

**DC on the output (the one that needs a design response).** In an AC chopper
a different pair of drivers sets the switching edges in each half cycle. If
their pulse-width errors differ, the conversion ratio differs slightly
between the positive and negative half cycles and the output has a DC
component. Worst case: 70 ns of on-time difference, which is 0.35 % of the
period at 50 kHz and 0.66 % at 95 kHz, giving **up to 0.44 V and 0.83 V DC on
the 120 V port**. Into a transformer or motor with 10 milliohm winding
resistance, 0.44 V would drive about 35 A DC and saturate it. The controller
must therefore measure and null the DC component of the output voltage (a
slow loop trimming the duty of one half cycle), and the voltage sensing must
have low enough offset to do it. This loop is not in the control description
yet.

**STATCOM.** 30 ns of pulse-width error is 0.78 V of average offset per leg
(520 V, 50 kHz), and each nanosecond of dead-time error is 26 mV. The current
loop removes both, provided the current sensor's own offset is trimmed. The
harmonic study (`IEEE519.md`) assumed 200 ns dead time with compensation; a
90 ns uncertainty in that dead time is within what the compensation and the
resonant controllers were assumed to handle, but it is not re-run here.

**Interleaving.** 91 ns between phase A and phase B is 1.6 degrees of the
switching period. About 3 % of one phase's switching-frequency ripple is then
not cancelled. Negligible for the capacitors and for the filter.

**Shoot-through.** Not a risk as long as the programmed dead time exceeds the
turn-off delay plus the offset: at least 112 + 91 = about 200 ns from command
to command without calibration, on the present gate network. The driver's
desaturation protection is the backstop.

## 4. Found on the way: the gate network is too slow

The loss model assumes a 15 ns voltage-current overlap at hard turn-on and a
turn-off fast enough that the device capacitance takes the current. With the
network as drawn, one 2.2 ohm (on) or 1 ohm (off) resistor on the card feeds
all six gates, each through 3.3 + 1 ohm and its internal resistance, over up
to 209 mm of bus. The simulation gives:

| Gate network | Switching loss, 100 % / 35 % load | Peak in one device, worst corner, 20 kW | Peak gate current the driver must supply |
|---|---|---|---|
| Loss model assumption | 20.8 W / 1.7 W | not modelled | not modelled |
| As drawn: driver on card, shared 2.2 / 1.0 ohm, 3.3 + 1 ohm per device | 46 W / 8.5 W | 76 A | 4.4 A |
| Driver on card, lower values (shared 1.0 / 0 ohm, 1.5 + 0.5 ohm per device), bus over its return plane | 27 W / 0.9 W | 79 A | 6.9 A |
| Booster at the row, no shared resistor, 10 ohm on / 4.7 ohm off per device | 26 W / 1.0 W | 82 A | 8.2 A |
| Booster at the row, 4.7 ohm on / 2.2 ohm off per device | 20 W / 0.1 W | 106 A | 12.9 A |
| Booster at the row, 2.2 ohm on / 1.0 ohm off per device | 18 W / 0.1 W | 117 A | 17.6 A |

As drawn, the 35 % point would be about 98.97 %, below the 99.06 % target.
With lower resistor values and the gate bus routed as a wide track directly
over its return, the model's 35 % assumption is met with the drivers still on
the card, but full-load switching loss stays about 6 W above the model
(98.58 % becomes roughly 98.5 %). Matching the model at full load as well
needs about 13 A of peak gate current, more than the UCC21750's 10 A rating
and more than a 200 mm bus will deliver cleanly. That is the case for a
booster at the row (section 5). The simulation is crude
(constant capacitances, a square-law device, no diode recovery, no
power-loop inductance), so treat the ratios as indicative; a SPICE run with
the manufacturer's model is the next step.

Faster edges make the sharing during the edge slightly worse (last column),
still well inside the 223 A pulsed rating.

## 5. Review: the gate drive of Tesla's paralleled-discrete inverters

Source: the Ohm Ninja teardown of the Model S/X small-drive-unit inverter
(six TO-247 IGBTs in parallel per switch), which also reports that the
Model 3/Y inverter (four SiC devices per switch) keeps the same gate-drive
concept. It is a reverse-engineered description by a third party, and the
part values are for IGBTs; the ideas transfer, the values do not.

| What the article describes | Applies here? | What it would change |
|---|---|---|
| **A discrete booster stage beside the devices.** A 2 A isolated driver IC feeds a pair of small power MOSFETs (one P, one N) with large ceramic capacitors next to them; the author estimates 12 A of gate current is needed for six devices | **Yes, and it resolves the main conflict in this design.** The isolated driver ICs and supplies can stay on the plug-in card; only a low-current drive signal crosses the connector | A booster cell (two small MOSFETs or a complementary transistor pair, about 20 uF of ceramic, a few resistors) on the power board at the end of each of the 12 rows. Each gate-domain connector gains two pins for the +15 V and -5 V rails |
| **Separate turn-on and turn-off buses, each with its own resistor per device** (10 ohm on, 30 ohm off there), no shared resistor | **Yes.** In the simulation the shared resistor is what makes the present network slow, and per-device resistors damp the bus | Two resistors per device instead of one shared pair plus one per device: 4.7 ohm on and 2.2 ohm off is the candidate (table in section 4). 60 more 0805 resistors |
| **Each bus runs directly over an emitter plane** on an inner layer, tied to the supply's 0 V point and to the ceramic capacitors at the booster, so the gate loop area is only the board thickness | **Yes.** Same conclusion as section 1, and it shows how to do it | A source-return plane on layer 2 under each row, connected to that domain's return at the booster. Turn-on bus on layer 1, turn-off bus on layer 3 or the bottom. A placement and plane rule in `pcb_main.py`, not left to the autorouter |
| **Devices likely binned** for sharing (by saturation voltage there) | **Yes**, by threshold here | As recommendation 3 below |
| **Regulated isolated supplies** (flyback with optocoupler feedback), one per high-side switch and one shared by all low-side switches | **Partly.** The domain sharing is already done here (7 supplies for 12 drivers). Regulation would remove the supply-tolerance term, which is only about 5 ns | Nothing now. Worth revisiting if the unregulated modules are replaced for isolation-spacing reasons (the card barrier is limited by their pin spacing) |
| **Active Miller clamp left unused** because the negative rail makes it unnecessary | **Yes.** With a booster the driver's clamp pin would sit on the wrong side of the booster anyway | Leave the clamp pin unused; rely on -5 V and the 2.2 ohm turn-off path |
| **Desaturation sensing with a series zener** to lower the trip level | **Yes.** The UCC21750 trips at 9 V; a SiC device at 9 V drain voltage is already far beyond its rated current | A zener of about 4 to 5 V in series with the sense diodes, value to be set from the short-circuit characteristic |
| **A small transistor holds the desaturation pin low while the switch is off**, to stop false trips from current through the sense diode's capacitance during voltage edges | **Probably.** Here the sense node crosses a connector and up to 200 mm of track, so it is more exposed than in the article. The UCC21750 may already discharge the pin internally when off; check the datasheet before adding parts | Put the sense resistor, blanking capacitor and clamp at the card end of the trace, and add the hold-off transistor only if the driver does not do it |
| **Conformal coating and silicone potting** on the gate-drive board | **Possibly**, as a way to meet creepage on the card's 5.4 mm barrier | A decision for the safety review, not a layout change |

What the article does not address, and this design still needs: timing
between groups (section 2), the DC-offset effect of an AC chopper (section 3),
and Kelvin-source returns (IGBT packages there have three leads).

Effect on the numbers in this report if the booster and split resistors are
adopted with 4.7 / 2.2 ohm:

* switching loss matches the loss model (20 W at full load, 0.1 W at 35 %);
* offset inside a group from layout stays under 9 ns, and 17 ns at the
  worst threshold corner;
* the most loaded device at the worst corner sees about 106 A at 20 kW peak,
  against 223 A rated; threshold sorting brings that down;
* the booster adds its own delay, perhaps 10 to 20 ns with a few nanoseconds
  of spread (my estimate, not simulated), which per-channel calibration
  absorbs;
* cost: about 12 booster cells and 60 resistors, roughly $15 to $25 at
  volume (estimate), and about 12 x 15 x 10 mm of power-board area at the row
  ends, where there is free space beside the card sockets.

## 6. Recommendations

1. **Adopt the booster-at-the-row arrangement** with separate turn-on and
   turn-off buses and per-device resistors (about 4.7 and 2.2 ohm), and
   carry the gate rails across each domain connector. This supersedes the
   "lower the shared resistors" fix; that remains the minimum change if the
   booster is not wanted. Not changed in the schematic yet.
2. **Give each row a source-return plane under its gate buses** and place the
   buses by rule.
3. **Buy the switches threshold-sorted, or sort them**, so each group of six
   is within about 0.3 V.
4. **Calibrate each driver channel's delay at production test** and store it.
   It removes the 30 ns driver term, the layout term and the group-threshold
   term, which is most of the 91 ns.
5. **Add an output DC-nulling loop** to the control description, with a
   specification for voltage-sense offset.
6. **Add a zener to the desaturation sense path** and keep its filter parts
   at the driver end.
7. **Negative gate rail:** the datasheet's recommended operating gate voltage
   is -4 / +15 V (transient limit -8 V). The design uses -5 V. Either trim
   the rail to -4 V or confirm with Wolfspeed that -5 V is acceptable for
   threshold stability.

## 7. What this analysis does not cover

* The device model is simple (square-law channel, constant capacitances); the
  ranking of effects is robust, the absolute nanoseconds are not better than
  about plus or minus 30 %.
* Power-loop and common-source inductance, oscillation between paralleled
  devices, and Miller-induced turn-on of the opposite switch.
* Temperature gradients along a row (10 K moves the threshold by 33 mV, small
  against the part-to-part spread).
* Line zero-crossing commutation, where the error in detecting polarity is
  far larger than any of these offsets.
