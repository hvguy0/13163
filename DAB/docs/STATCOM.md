# STATCOM option for the non-isolated block

Adds power-factor correction to the revision E non-isolated block. Sizing comes
from `tools/statcom_design.py`; the schematic is drawn by
`tools/draw_statcom_schematic.py`. It is a sizing-level design: losses and
prices are estimates and nothing has been simulated.

## 1. Rating

The block is rated **10 kVA**. Into a unity-power-factor load it delivers
10 kW; into a reactive load it derates with the power factor, because the main
chopper carries the load's full current either way. The STATCOM supplies up to
**8 kvar, lagging or leading**, so the source sees unity power factor down to a
load power factor of 0.6.

| Load power factor | Real power available | Reactive power corrected | Source sees |
|---|---|---|---|
| 1.00 | 10.0 kW | 0 | 1.00 |
| 0.95 | 9.5 kW | 3.1 kvar | 1.00 |
| 0.90 | 9.0 kW | 4.4 kvar | 1.00 |
| 0.80 | 8.0 kW | 6.0 kvar | 1.00 |
| 0.70 | 7.0 kW | 7.1 kvar | 1.00 |
| 0.60 | 6.0 kW | 8.0 kvar | 1.00 |
| 0.50 | 5.0 kW | 8.0 of 8.7 kvar | 0.99 |

Below 0.6 it supplies its 8 kvar and the source sees what is left. During the
10 s, 20 kVA surge it is still limited to 8 kvar, so a 0.6 power-factor surge
is only half corrected.

## 2. Schematic

![STATCOM schematic](img/schematic_statcom.png)

A vector copy is at `img/schematic_statcom.svg`.

It connects across the high-voltage port of the main block, between line and
neutral, at the node of capacitor C1. That point is after the block's EMI
filter, so one filter serves both, and after current sensor CS1, so CS1 reads
the corrected source current directly.

| Ref | Part | Value (preliminary) | Purpose |
|---|---|---|---|
| QA to QD | 3 x 1200 V 40 mohm SiC MOSFET each, 12 in total | Full bridge | Synthesises the compensating current |
| C6 | Film capacitors | 400 uF, 700 V class | DC link; stores the energy exchanged twice per line cycle |
| L4 | Gapped ferrite, 2 stacked E65/32/27, 22 turns | 130 uH, no saturation to 54 A | Coupling inductor; 10 A peak-to-peak ripple |
| C5 | X2 film with a damping network | 4.7 uF | Absorbs the 100 kHz ripple |
| K3, R1 | Relay with a resistor across it | 50 A relay | Pre-charges C6 through the bridge diodes, then bypasses; opens when no correction is needed |
| F3 | Fuse | 50 A | Clears a bridge or DC-link fault |
| R2 | Resistor string, switched | - | Discharges C6 after shutdown; DC voltage sensing |
| CS3 | Isolated current sensor | 60 A peak | Inner current loop |
| Gate drivers | 4, isolated, with desaturation detection | -4 / +15 V | One per switch position |

## 3. How it works

* **Why there is a DC link.** A single-phase reactive current exchanges energy
  with the line at twice line frequency: 21 J at 8 kvar. That has to be stored
  somewhere. Here it goes into C6, whose voltage swings between about 470 V
  and 570 V around a 520 V mean at full output.
* **Why film, not electrolytic.** Letting the link ripple by about 10 % each
  way brings the capacitance down to 400 uF, which is practical in film. That
  avoids the one component that would wear out long before the rest of a
  transformer-like product. The control has to tolerate the ripple, which is
  done by feeding the measured link voltage into the modulator.
* **Control.** A phase-locked loop tracks the line voltage. The controller
  takes the source current from CS1, extracts the part that is out of phase
  (and, if wanted, the low-order harmonics), and commands the bridge to supply
  exactly that. An outer loop draws a small in-phase current to hold the mean
  link voltage. It runs on the same controller as the main block.
* **Either direction, either sign.** Because it is a shunt element on the
  source-facing port, it corrects whichever way power is flowing, and it
  handles leading as well as lagging loads.
* **Harmonics.** Within its current rating it can also cancel low-order
  harmonic current from rectifier-type loads. I have not sized it for that.
* **When idle.** With a unity-power-factor load the bridge is off and K3 is
  open, so it draws nothing. The 99.06 % efficiency point is unaffected.

## 4. Loss while correcting

| Line voltage | Reactive power | Current | Loss | As a share of the reactive power |
|---|---|---|---|---|
| 277 V | 8 kvar | 28.9 A | 74 W | 0.92 % |
| 277 V | 4 kvar | 14.4 A | 36 W | 0.90 % |
| 277 V | 2 kvar | 7.2 A | 23 W | 1.14 % |
| 230 V | 8 kvar | 34.8 A | 93 W | 1.17 % |
| 230 V | 4 kvar | 17.4 A | 43 W | 1.06 % |

At 277 V and full output the split is 36 W switching, 29 W conduction, 4 W in
the inductor and 5 W for capacitor loss, drivers and sensing. The bridge is
hard switched against the full 520 V link, which is why switching dominates;
junction temperature stays near 85 C.

For a 10 kVA load at 0.6 power factor, the block alone loses about 149 W and
the STATCOM adds 74 W, so 6 kW is delivered at about 96.4 %. The gain is
upstream, where the feeder and source carry 60 % of the current.

## 5. Cost and size

| Item | Prototype | 1000 units |
|---|---|---|
| SiC switches (12) | $144 | $78 |
| Gate drives and supplies | $110 | $48 |
| DC-link film capacitors | $120 | $52 |
| Coupling inductor | $70 | $30 |
| Filter capacitor and damping | $20 | $8 |
| Pre-charge relay, resistor, fuse | $45 | $18 |
| Sensing | $40 | $15 |
| PCB area, heatsink share, assembly | $150 | $62 |
| **Added by the STATCOM** | **$699** | **$311** |

The block with STATCOM comes to about $1,608 at 1000 units against $1,297
without, 24 % more. I estimate about 3 L of added parts, most of it the film
capacitors and the inductor. This is a little more than the rough $274 quoted
in `PFC_OPTIONS.md`, mainly because the bridge needs three devices per
position, not two, to keep conduction loss down.

## 6. Compared with the chopper-controlled capacitor

| | STATCOM | Chopper-controlled capacitor |
|---|---|---|
| Lagging loads | Yes | Yes |
| Leading loads | Yes | No |
| Harmonic cancellation | Yes, within rating | No |
| Loss at 8 kvar, 277 V | 74 W | 58 W |
| Added cost at 1000 units | $311 | $234 |
| Risk of resonance with the supply | Low; it is a controlled current source | Present; a capacitor bank is on the line |
| Added parts | Second converter with DC link and pre-charge | One more chopper cell and a capacitor |

## 7. Consequences and open items

1. **It brings back one relay.** K3 is only for pre-charge and for
   disconnecting the idle STATCOM, it is not in the main power path, and it
   is closed only while correcting.
2. **Certification.** A DC link at up to 570 V adds a stored-energy hazard:
   discharge time, DC over-voltage protection and the behaviour of a failed
   bridge all come into scope.
3. **Emissions.** A hard-switched 50 kHz bridge is a second noise source
   behind the same EMI filter, which must be sized for both.
4. **Three-phase and parallel use.** One STATCOM per block corrects each phase
   independently. In a paralleled bank, not every block needs one, since a
   shunt compensator serves the whole bus.
5. **Not simulated:** the current loop, link-voltage control with large
   ripple, pre-charge, and interaction with the main chopper's filter and its
   variable switching frequency.
6. **Possible loss reduction:** switching one leg at line frequency instead of
   both at 50 kHz would roughly halve the switching loss. Not evaluated.
