# Mechanical concept: heatsink, device mounting and PCB (revision F)

A first-pass concept for the interleaved 10 kVA block, produced by
`tools/mech_model.py`. It is a concept to review, not a released drawing: no
PCB layout exists, the thermal figures are hand estimates, and the stock
heatsink has not been checked against its datasheet.

* 3D model: `mech/sst10kva_assembly.step` (opens in any CAD tool, and in
  KiCad's 3D viewer workflow as a reference body)
* Tapped-hole table: `mech/heatsink_drill.csv`; device centres:
  `mech/device_positions.csv`

![Assembly](img/mech_assembly.png)

![Device rows, top view](img/mech_layout.png)

## 1. The arrangement

All 52 TO-247-4 devices (40 chopper, 12 STATCOM) lie flat on one heatsink
face, under the board, with their leads formed 90 degrees upward into the
board. Five straight rows, one clamp bar per row:

| Row | Devices | Notes |
|---|---|---|
| Q1 | 5 phase A + 5 phase B | Series switch, input side |
| Q2 | 5 + 5 | Series switch, switch-node side. Shares its source with Q1 |
| Q3 | 5 + 5 | Shunt switch, switch-node side. Shares its drain with Q2 |
| Q4 | 5 + 5 | Shunt switch, neutral side |
| STATCOM | 12 | QA, QB, QC, QD, three each |

Device pitch is 22 mm along a row and 42 mm between rows. Electrically
adjacent groups sit in adjacent rows, so each commutation loop (input
capacitor, Q1, Q2, Q3, Q4, neutral) is a short strip running across the rows,
repeated five times per phase. Each gate driver sits on the top of the board just beyond its own row of
leads, and the 50 mm gap between the two phases carries the isolated gate
supplies.

Why this arrangement, given 52 devices:

* **No screw through any device.** A spring or rigid clamp bar per row presses
  on the plastic bodies and is held by three M4 screws into the heatsink. That
  is 15 screws for 52 devices, even pressure, and no insulating bushings. The
  board has a 6 mm clearance hole over each clamp screw so they can be
  re-torqued with the board fitted.
* **One flat face, one machining set-up.** The heatsink needs 15 M4 and 11 M3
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
| Semiconductor loss, 10 kVA continuous | about 100 W chopper + 65 W STATCOM at full reactive output = 165 W | `chopper_doe.py`, `statcom_design.py` |
| At 35 % load | about 15 W | fans off |
| 20 kW for 10 s | about 400 W in the devices | absorbed by 3.2 kg of aluminium: under 2 K rise |
| Target sink-to-air resistance | 0.15 K/W or better with fans | 25 K sink rise at 165 W |
| Per device, continuous | 2.5 W (chopper), 5.4 W (STATCOM) | pad drop under 5 K |

**Recommended: 300 mm wide x 250 mm long x 40 mm high, base 10 mm, fins along
the 250 mm direction, two 80 mm fans in a shroud blowing along the fins.**
Fans run only above about 80 W of dissipation, as assumed in the efficiency
model.

Three ways to get it, in order of preference for a prototype:

1. **Stock extrusion, cut to length.** Fischer Elektronik SK 56 is a 300 mm
   wide, 40 mm high profile sold by length; distributor listings quote about
   0.3 K/W in free air for 150 mm, so a 250 mm piece with forced air should
   reach 0.1 to 0.15 K/W. Fischer profiles are listed by DigiKey and Mouser;
   I could not confirm stock or the base thickness from here. Check both.
2. **Narrower stock part, board re-pitched.** Fischer SK 530 300 AL (300 x 200
   x 84 mm, listed on DigiKey at 0.14 K/W forced air, shown as in stock in the
   listing I found). It needs the row spacing reduced from 42 mm to 37 mm,
   which is tight for creepage, and it is twice as tall.
3. **Machined from 300 x 250 x 40 mm plate** to the same model, if an
   extrusion cannot be had. Most expensive, no technical advantage.

I found no suitable large heatsink in the JLCPCB parts catalogue; treat the
heatsink as a part you supply, with JLCPCB building the board.

## 3. PCB guidance

| Item | Recommendation |
|---|---|
| Size | 410 x 400 mm in the first-pass layout (`../kicad/PCB.md`); the heatsink sits under the 300 x 250 mm power section |
| Thickness | **2.0 mm** |
| Layers | **6 layers, 2 oz (70 um) copper on all layers** |
| Power connections | Bolted or press-fit terminals at the board edge for both ports, both inductors and neutral |
| Magnetics | Both phase inductors (3.3 kg each), the STATCOM inductor and the two common-mode chokes mount to the chassis, not the board |

Reasoning:

* Each phase carries 42 A rms continuously (84 A for 10 s at peak). Four 2 oz
  layers in parallel with 30 mm pours carry that with a modest rise; the
  combined 83 A low-voltage node and the neutral leave the board at once
  through terminals to busbar, so no trace has to carry 83 A.
* Six layers allow the drain and source planes of each row to overlap on
  adjacent layers, which is what keeps the loop inductance low with five
  paralleled devices. Four layers would work electrically but leaves no room
  for the gate-drive and sensing routing under the rows.
* 2.0 mm rather than 1.6 mm for stiffness: the board is 410 mm long, is
  supported on 18 standoffs and carries film capacitors. Thicker than 2.0 mm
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
* Give each device its own Kelvin-source return and gate resistor at the
  device (as drawn in the schematic), and keep the five gate tracks of a
  group the same length to within a few millimetres.
* Put the NTC for each group on the board directly above the middle device of
  its row.
* Keep-out for the clamp bars: no components on the underside within the row
  footprints.

## 4. Not done

* The PCB is placed with power planes but not routed (`../kicad/PCB.md`); no
  creepage and clearance check, no loop-inductance extraction.
* No thermal simulation; the sink figure is a catalogue-style estimate.
* Clamp force, pad material and the isolation rating of the pad are not
  selected.
* Fan selection and the shroud are not designed.
* The enclosure, the inductor mounting and the busbars are not modelled.
