# Mechanical concept: heatsink, device mounting and PCB (revision G)

A first-pass concept for the interleaved 10 kVA block, produced by
`tools/mech_model.py`. It is a concept to review, not a released drawing: the
thermal figures are hand estimates and the stock heatsink has not been checked
against its datasheet. The geometry is shared with the board generators
through `kicad/pcb_geom.py`, so the model and the boards cannot drift apart.

* 3D model: `mech/sst10kva_assembly.step` (opens in any CAD tool, and in
  KiCad's 3D viewer workflow as a reference body)
* Tapped-hole table: `mech/heatsink_drill.csv`; device centres:
  `mech/device_positions.csv`

![Assembly](img/mech_assembly.png)

![Device rows, top view](img/mech_layout.png)

## 1. The arrangement

All 60 TO-247-4 devices (48 chopper, 12 STATCOM) lie flat on one heatsink
face, under the power board, with their leads formed 90 degrees upward into
the board. Five straight rows, one clamp bar per row:

| Row | Devices | Notes |
|---|---|---|
| Q1 | 6 phase A + 6 phase B | Series switch, input side |
| Q2 | 6 + 6 | Series switch, switch-node side. Shares its source with Q1 |
| Q3 | 6 + 6 | Shunt switch, switch-node side. Shares its drain with Q2 |
| Q4 | 6 + 6 | Shunt switch, neutral side |
| STATCOM | 12 | QB, QA, QC, QD, three each, in four separated groups |

Device pitch is 20 mm along a row and 34 mm between rows (revision F: 22 and
42 mm). That leaves 4 mm between bodies in a row and about 10 mm between one
row's leads and the next row's bodies. Electrically adjacent groups sit in
adjacent rows, so each commutation loop (input capacitor, Q1, Q2, Q3, Q4,
neutral) is a short strip running across the rows, repeated six times per
phase.

**The plug-in card.** A 283 x 70 mm, 4-layer card stands on edge in the 24 mm
gap between the two phases, perpendicular to the power board and parallel to
the airflow. It carries the microcontroller, communications, logic supplies,
all twelve gate drivers and their seven isolated supplies. It plugs into
eight two-row 2.54 mm sockets on the power board: one per isolated gate-drive
domain, each placed in line with the device rows it serves, and one 26-pin
SELV socket beyond the heatsink edge. The card overhangs the heatsink by
50 mm at the low-voltage end, where the controller sits. It needs a card
guide or a bracket at each end; none is designed.

Why this arrangement, given 60 devices:

* **No screw through any device.** A spring or rigid clamp bar per row presses
  on the plastic bodies and is held by three M4 screws into the heatsink. That
  is 15 screws for 60 devices, even pressure, and no insulating bushings. The
  board has a 6 mm clearance hole over each clamp screw so they can be
  re-torqued with the board fitted.
* **One flat face, one machining set-up.** The heatsink needs 15 M4 and 9 M3
  tapped holes and nothing else, so a stock extrusion can be used as cut.
* **Insulation by a strip per row.** The device tabs are at drain potential.
  Each row sits on one strip of insulating thermal pad (aluminium-oxide-filled
  silicone or polyimide-based, 0.2 to 0.3 mm, rated for the working voltage
  with reinforced margin since the heatsink is earthed). Ceramic tiles are the
  upgrade if the measured case-to-sink resistance is too high.
* **Assembly order that does not stress leads:** place pads and devices in a
  loose jig, fit clamp bars finger-tight, lower the board over the leads onto
  its standoffs, torque the clamps, then solder the leads from the top. The
  devices are never soldered before they are clamped.

## 2. Heatsink size

| Quantity | Value | Basis |
|---|---|---|
| Semiconductor loss, 10 kVA continuous | about 88 W chopper + 65 W STATCOM at full reactive output = 153 W | `chopper_doe.py`, `statcom_design.py` |
| At 35 % load | about 15 W | fans off |
| 20 kW for 10 s | about 400 W in the devices | absorbed by 2.6 kg of aluminium: about 2 K rise |
| Target sink-to-air resistance | 0.15 K/W or better with fans | 23 K sink rise at 153 W |
| Per device, continuous | 1.8 W (chopper), 5.4 W (STATCOM) | pad drop under 5 K |

**Mounting face: 300 mm wide x 200 mm long, fins along the 200 mm direction,
two 80 mm fans in a shroud blowing along the fins.** The face is 50 mm
shorter than in revision F because the gate drivers no longer sit between the
rows. Fans run only above about 80 W of dissipation, as assumed in the
efficiency model.

**The shorter sink has not been re-rated.** The model draws a 40 mm high
profile with a 10 mm base. A 200 mm length of that profile has 20 % less fin
area than the 250 mm piece assumed before, so the 0.15 K/W target is less
certain. Options:

1. **Fischer SK 530 300 AL** (300 x 200 x 84 mm; a distributor listing I found
   earlier quoted 0.14 K/W with forced air). Its face now matches this layout
   exactly, which it did not in revision F. It is 84 mm tall, not 40 mm.
   Stock, base thickness and the thermal figure need checking against the
   datasheet.
2. **Fischer SK 56 cut to 200 mm** (300 mm wide, 40 mm high). Lower, but
   probably nearer 0.18 K/W with the same fans; that gives about 28 K sink
   rise at 153 W, which is still workable for a 89 C peak junction estimate
   but leaves less margin.
3. **Machined plate** to the same model, if an extrusion cannot be had.

I found no suitable large heatsink in the JLCPCB parts catalogue; treat the
heatsink as a part you supply, with JLCPCB building the board.

## 3. PCB guidance

| Item | Recommendation |
|---|---|
| Power board | 312 x 354 mm, 2.0 mm, 6 layers, 2 oz copper on all layers (`../kicad/PCB.md`) |
| Plug-in card | 283 x 70 mm, 1.6 mm, 4 layers, 1 oz |
| Power connections | Bolted terminals for both ports, both inductors, the STATCOM inductor and neutral |
| Magnetics | Both phase inductors (1.5 kg each), the STATCOM inductor and the two common-mode chokes mount to the chassis, not the board |

Reasoning:

* Each phase carries 42 A rms continuously (84 A for 10 s at peak). Four 2 oz
  layers in parallel with 30 mm pours carry that with a modest rise; the
  combined 83 A low-voltage node and the neutral leave the board at once
  through terminals to busbar, so no trace has to carry 83 A.
* Six layers allow the drain and source planes of each row to overlap on
  adjacent layers, which is what keeps the loop inductance low with six
  paralleled devices. Four layers would work electrically but leaves no room
  for the gate-drive and sensing routing under the rows.
* 2.0 mm rather than 1.6 mm for stiffness: the board is 354 mm long, is
  supported on standoffs and carries film capacitors. Thicker than 2.0 mm
  is not needed.
* Ask JLCPCB to confirm 2 oz inner copper at this size and layer count before
  committing; it is a standard option but the limits change.

Layout rules that follow from the mounting:

* Leads enter the board 3.3 mm beyond the device body; keep 13.5 mm between
  the board underside and the heatsink (12 mm standoffs) for the bend radius.
* Drain-to-drain spacing between adjacent rows is at up to 392 V peak (277 V
  port) and up to 570 V on the STATCOM row. Slot the board between the drain
  and source/gate leads of each TO-247-4 if the creepage target for the chosen
  pollution degree is not met by pad spacing alone.
* The drivers are on the card, so each group's gate signal and its return
  cross a connector and then run along the row: up to about 210 mm to the
  farthest device (`GATE_TIMING.md`). Route them as a wide track directly over its return plane
  and check ringing on the first board; this is the main electrical cost of
  moving the drivers off the power board.
* Give each device its own Kelvin-source return and gate resistor at the
  device (as drawn in the schematic), and keep the six gate tracks of a
  group the same length to within a few millimetres.
* Put the NTC for each group on the board directly above the middle device of
  its row.
* Keep-out for the clamp bars: no components on the underside within the row
  footprints.

## 4. Not done

* Both boards are placed and partly autorouted, not finished
  (`../kicad/PCB.md`); no loop-inductance extraction.
* The card has no guide, bracket or retention, and the mating of the
  right-angle headers with the sockets (row order, mated height) is not
  checked against connector drawings.
* The card stands in the airflow shadow above the board, not in the fin
  channel; its own dissipation (about 6 W) relies on natural convection.
* No thermal simulation; the sink figure is a catalogue-style estimate.
* Clamp force, pad material and the isolation rating of the pad are not
  selected.
* Fan selection and the shroud are not designed.
* The enclosure, the inductor mounting and the busbars are not modelled.
