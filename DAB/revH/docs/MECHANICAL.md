# Mechanical concept: heatsink, device mounting and PCB (revision H)

Produced by `../tools/mech_model.py` from the same geometry file the board
generators use (`../kicad/pcb_geom.py`). It is a concept to review, not a
released drawing. The thermal resistance of the heatsink is a hand estimate
and no stock profile has been chosen.

* 3D model: `mech/sst10kva_assembly.step`
* Tapped holes: `mech/heatsink_drill.csv`; device centres: `mech/device_positions.csv`

![Assembly](img/mech_assembly.png)

![Device rows, top view](img/mech_layout.png)

## What changed from revision G

| | Revision G | Revision H |
|---|---|---|
| Devices on the heatsink | 60 | 20 |
| Mounting face | 300 x 200 mm | 144 x 200 mm |
| Fins (concept) | 30 fins, 30 mm tall | 22 fins, 50 mm tall |
| Heatsink mass (concept) | about 2.6 kg | about 2.0 kg |
| Clamp screws | 15 x M4 | 15 x M4 |
| Power board | 312 x 354 mm, 1,105 cm² | 256 x 306 mm, 783 cm² |
| Plug-in card | 283 x 70 mm | unchanged |

## Arrangement

The rows are the same five as before, each now two devices per phase:

| Row | Devices | |
|---|---|---|
| Q1 | 2 phase A + 2 phase B | series switch, input side |
| Q2 | 2 + 2 | series switch, switch-node side |
| Q3 | 2 + 2 | shunt switch, switch-node side |
| Q4 | 2 + 2 | shunt switch, neutral side |
| STATCOM | 4 | QB, QA, QC, QD, one each |

Pitch is 20 mm along a row and 34 mm between rows, as before. The card still
stands on edge between the two phases. Each row keeps one clamp bar with
three M4 screws and one strip of insulating pad.

The length of the heatsink did not shrink. It is set by the card: seven
isolated gate-drive domains each need about 30 mm of card edge, and the
sockets sit in line with the rows they serve. The width went from 300 to
144 mm.

The board is wider than the heatsink. The filter capacitors, surge parts,
terminals and protection circuits sit on two 56 mm wings beside it, the DC
link capacitors above it and the SELV island (144 x 41 mm) below it. Parts with leads
through the board are kept off the heatsink area.

## Heatsink

Requirement from `DESIGN.md`: 176 W continuous with a 15 K rise over the
enclosure air, which is 0.085 K/W, and at least 159 J/K of heat capacity.

Concept: 144 x 200 mm base 10 mm thick, 22 fins of 2 x 50 mm, two 80 mm fans
blowing along the fins.

- Heat capacity: about 2.0 kg of aluminium is about 1,770 J/K, eleven times
  the requirement. The 15 K rise allowed during the 10 s peak is therefore
  generous: averaged over the whole mass the rise would be about 1.5 K. The
  metal directly under the devices will rise more than the average, so the
  real figure lies between the two and has not been calculated.
- Thermal resistance: fin area about 0.44 m². With a forced-air coefficient
  of 40 W/m²K and 85 % fin efficiency (both estimates) that gives about
  0.07 K/W, plus about 0.015 K/W for the air warming along the fins. About
  0.08 K/W against 0.085 K/W required. **There is no margin in this estimate,
  and it has not been checked against a real profile or fan curve.** A taller
  fin, a third fan or a ducted flow would each add margin.

Because the mass is far above what the peak needs, part of the 15 K peak
allowance can be given to the steady rise instead if the fans fall short. The
junction table in `DESIGN.md` shows the effect of each 10 K.

## Not designed

Card guide or bracket, fan mounting and duct, enclosure, busbars or cables to
the chassis-mounted fuses, inductors and chokes, and the fixing of the
inductors themselves (two of 1.5 kg and one smaller).
