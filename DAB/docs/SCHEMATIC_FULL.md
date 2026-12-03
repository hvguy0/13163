# Full schematic set: 10 kVA non-isolated unit with STATCOM

> **Superseded.** These sheets show revision E (single phase). The current
> design is revision F, two interleaved phases: see `../kicad/` for the wired
> schematics and `bom_full.csv` (now generated from the KiCad project).

Six sheets, a bill of materials (`bom_full.csv`), the controller pin plan and
the isolation map.

## Read this first: what this is and is not

You asked for a 100 % manufacturable schematic with part numbers. **This is
not that, and I cannot honestly produce that from here.** What it is:

* A complete design-level schematic: every functional block, every IC, the
  power path, the isolation boundaries, the supplies, and the signal
  connections by net name, with a candidate part number for each significant
  part.
* **Every part number is a candidate chosen from memory.** I could not open a
  single datasheet from this environment. None of the ratings, pin functions,
  packages or availability have been checked. The BOM carries a "verified"
  column that says so line by line.
* **Pin numbers are deliberately not shown.** I will not invent them. Pins are
  named by function and must be mapped from the current datasheets.
* It is drawn by script, not captured in an EDA tool, so it has had no
  electrical-rule check and has no footprints or netlist export.
* Two circuits (the crowbar trip circuits on sheet 6) are specified by
  behaviour and parts, not drawn to component level. They are safety
  functions and should not be built from a description without being
  designed and tested.
* Small passives (decoupling, pull-ups, filter networks) are specified by
  rule on each sheet and are not all itemised in the BOM.

To become manufacturable it needs: capture in an EDA tool by an engineer with
the datasheets open, verification of each candidate part, simulation of the
power stage and control, design of the two trip circuits, the magnetics
drawings, layout, and a prototype. Section 6 lists that work.

## 1. Sheets

**Sheet 1: main power stage** (`tools/draw_noniso_schematic.py`). The STATCOM
(sheet 2) and the auxiliary supply (sheet 5) tap the high-voltage line at the
C1 node; the auxiliary supply also taps the low-voltage line.

![Sheet 1](img/schematic_noniso.png)

**Sheet 2: STATCOM power stage** (`tools/draw_statcom_schematic.py`).

![Sheet 2](img/schematic_statcom.png)

**Sheet 3: gate-driver cell**, repeated 12 times.

![Sheet 3](img/schematic_s3_gatedrive.png)

**Sheet 4: controller.**

![Sheet 4](img/schematic_s4_controller.png)

**Sheet 5: auxiliary power and power tree.**

![Sheet 5](img/schematic_s5_auxpower.png)

**Sheet 6: protection hardware.**

![Sheet 6](img/schematic_s6_protection.png)

Sheets 3 to 6 are drawn by `tools/draw_full_schematic.py`. Vector (SVG) copies
of all six are in `img/`.

## 2. Architecture decisions the sheets embody

* **The controller is on the safe side.** It is referenced to protective
  earth and touches nothing in the power circuit directly. That keeps the
  CAN, Ethernet and service connectors safe to touch and keeps the controller
  out of the high-voltage spacing rules.
* **Everything that crosses is isolated in a purchased, rated part**: gate
  drivers, isolated amplifiers for voltage, Hall sensors for current, the
  gate-supply converters and the auxiliary supply module. There is no
  discrete isolation to design or certify.
* **Five isolated gate supplies serve twelve drivers**, because devices that
  share a source can share a supply.
* **The auxiliary supply starts from either port** through a three-input
  rectifier, so the unit powers up whichever side is energised first.
* **Protection that matters works without the controller**: the two crowbars
  are self-powered from the line they protect, desaturation shutdown is
  inside each gate driver, and over-current trips use the microcontroller's
  analog comparators acting directly on the PWM outputs.

## 3. Isolation map

| Boundary | Part | Type |
|---|---|---|
| Power circuit to controller: gate signals | UCC21750 (x12) | Reinforced, in the driver |
| Power circuit to controller: gate power | R12P21503D (x5) | Reinforced DC-DC |
| Power circuit to controller: voltage sensing | AMC3330 (x4) | Reinforced, with built-in supply |
| Power circuit to controller: current sensing | ACS772 (x3) | Hall effect, through the package |
| Power circuit to controller: temperatures | UCC21750 analog channel | Through the same driver |
| Power circuit to controller: crowbar status | TLP291 (x2) | Optocoupler |
| Line to low-voltage rails | IRM-30-12 | Reinforced AC-DC module |
| Controller to CAN bus | ISOW1044 | Isolated transceiver with supply |
| Controller to Ethernet | RJ45 magnetics | Transformer |
| High-voltage port to low-voltage port | None | Non-isolated by design; shared neutral |

## 4. Controller pin plan (TMS320F280039C candidate)

| Function | Peripheral | Net | Goes to |
|---|---|---|---|
| Main chopper, positive half cycle | ePWM1 A/B, dead-time unit | PWM_Q1, PWM_Q3 | GD1a/b, GD3a/b |
| Main chopper, negative half cycle | ePWM2 A/B | PWM_Q2, PWM_Q4 | GD2a/b, GD4a/b |
| STATCOM leg A | ePWM3 A/B | PWM_QA, PWM_QB | GDA, GDB |
| STATCOM leg B | ePWM4 A/B | PWM_QC, PWM_QD | GDC, GDD |
| Driver fault | Trip zone 1 | DRV_FLT_n | All drivers, wired-OR |
| Over-voltage trip seen | Trip zone 2 | OV_TRIP_n | Crowbar monitors |
| Fast over-current | 3 analog comparators | I_L, I_HV, I_STAT | Trip PWM directly |
| Currents | ADC | I_L, I_HV, I_STAT | CS2, CS1, CS3 |
| Voltages | ADC | V_HV, V_LV, V_DC, V_N_DET | Isolated amplifiers |
| Temperatures, power stage | Capture input via 16:1 mux | TEMP_x | 12 gate drivers |
| Temperatures, magnetics and ambient | ADC | T_L1, T_L4, T_AMB | NTC dividers |
| CAN FD | MCAN | CAN_TXD, CAN_RXD | ISOW1044 |
| Ethernet | SPI | ETH_* | W5500 |
| Storage, clock | I2C | - | EEPROM, RTC |
| Relay, fans, discharge | GPIO, PWM, capture | K3_ON, FAN_PWM, FAN_TACH, DISCHARGE_ON | Drivers |
| Ratio select | GPIO | RATIO_SEL | Jumper (also settable over CAN/Ethernet) |

Pin-to-ball assignment must be done in the vendor's pin-mux tool; analog
channel choices in particular depend on the package.

Telemetry available from these signals: both port voltages, source and
inductor current, real and reactive power and energy in each direction,
reactive power supplied by the STATCOM, DC-link voltage, twelve power-stage
temperatures plus magnetics and ambient, switching frequency, state, and a
time-stamped fault log.

## 5. Bill of materials

`bom_full.csv` has 59 lines covering about 290 placed parts, excluding small
passives. Summary of the main items:

| Function | Qty | Candidate |
|---|---|---|
| SiC MOSFET 1200 V 40 mohm | 52 | Wolfspeed C3M0040120K |
| Isolated gate driver | 12 | TI UCC21750 |
| Isolated gate supply | 5 | RECOM R12P21503D |
| Microcontroller | 1 | TI TMS320F280039C |
| Isolated voltage sensing | 4 | TI AMC3330 |
| Hall current sensors | 3 | Allegro ACS772 (50, 100, 200 A) |
| Auxiliary supply | 1 | Mean Well IRM-30-12 |
| Isolated CAN FD | 1 | TI ISOW1044 |
| Ethernet | 1 | WIZnet W5500 |
| Crowbar SCRs | 4 | Vishay VS-70TPS12 |
| Fuses | 5 | Bussmann LPJ class J (80, 150, 50 A); 1 A midget x2 |
| Main inductor | 1 | Custom, 3 x E100/60/28 |
| STATCOM inductor | 1 | Custom, 2 x E65/32/27 |
| DC-link film | 4 x 100 uF | TDK B32778 series |

Known soft spots in these choices, from memory and worth checking first:

* The gate supply gives -3 V where the MOSFET's recommended off-state is
  about -4 V. It should be acceptable but needs confirming against the
  datasheet and against gate noise in the paralleled layout.
* The IRM-30-12 loss at a few watts of load may exceed the 1 W allowed for it
  in the efficiency budget.
* The 200 A Hall sensor carries 296 A peak in the surge; its linear range and
  overload behaviour must be checked, or a larger sensor chosen.
* The 70 A SCRs must be checked against the let-through energy of an 80 A and
  a 150 A class J fuse.
* One microcontroller runs both converters. That is feasible on paper but the
  timing budget at up to 110 kHz has not been worked out.

## 6. Work needed before this can be built

1. Capture all six sheets in an EDA tool from the datasheets; run rule checks.
2. Verify or replace every candidate part: ratings, package, lifecycle,
   second source.
3. Design and test the two crowbar trip circuits and their fuse coordination.
4. Simulate the power stage, the zero-crossing commutation, the
   variable-frequency control and the STATCOM loops.
5. Magnetics drawings for L1, L4, the two EMI chokes and the pulse
   transformers.
6. Insulation coordination and layout: spacings, 52 paralleled TO-247 devices
   with matched gate loops, thermal design.
7. Firmware.
8. Prototype, then the pre-compliance and certification steps in
   `CERTIFICATION.md`.
