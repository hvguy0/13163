# PCBs: first-pass layout (revision H, two boards)

| Board | File | Generator |
|---|---|---|
| Power board | `sst10kva/sst10kva.kicad_pcb` | `pcb_main.py` |
| Plug-in control and gate-drive card | `sst10kva/sst10kva_card.kicad_pcb` | `pcb_card.py` |

Both are generated from the checked schematic netlist and share their
geometry with the mechanical model through `pcb_geom.py`.

**Both boards are placed, have their planes and isolation keep-outs, and have
had one autorouter run. Neither is finished: 88 of 597 connections are open
on the power board and 253 of 841 on the card. No design-rule check has been
run. Not ready for fabrication.**

![Power board, top](../docs/img/pcb_top.png)

![Plug-in card, top](../docs/img/card_top.png)

Magenta outlines are the keep-outs the router has to respect.

## What changed from revision G

| | Revision G | Revision H |
|---|---|---|
| Power devices | 60 TO-247-4 | 20 TO-247-4 |
| Power board | 312 x 354 mm, 1,105 cm² | 276 x 321 mm, 886 cm² (20 % less) |
| Heatsink face | 300 x 200 mm | 144 x 200 mm |
| Parts on the power board | 413 | 369 |
| Parts on the card | 364 | 304 |
| Card | 283 x 70 mm, 4 layers | unchanged outline |
| Gate nets crossing each connector | one gate bus per switch | a turn-on and a turn-off bus per switch |
| Gate path, driver to farthest device | about 210 mm | 124 mm |

The board is 20 % smaller, not 67 % smaller, because most of its area was
never switches. The film capacitors, DC-link capacitors, terminals, fuses,
surge parts and the SELV island are the same as before. The board's height is
set by the card (283 mm), whose length is set by seven isolated domains.

## Layout

- **Over the heatsink (144 x 200 mm, centre):** five device rows, two devices
  per phase per row, the card's sockets down the middle. At each device's
  leads: turn-on, turn-off and Kelvin-source resistors side by side, the
  pull-down on the body side. Over each row: DESAT zener and diodes, gate
  clamp, temperature sensor.
- **Left wing (66 mm):** high-voltage port, input capacitors, damper.
- **Right wing (66 mm):** 120 V port, protection and crowbar circuits.
- **Above the heatsink:** STATCOM DC link.
- **Below the heatsink:** the SELV island with the card's SELV socket; every
  part that bridges SELV and the power circuit sits across its barrier.

Parts with leads through the board are kept off the heatsink area.

## Isolation

The method is the one from revision G: isolating parts straddle a drawn
barrier, the barrier is a keep-out on every copper layer that is exported to
the router (396 shapes on the power board, 160 on the card), gate-drive
tracks of each domain are fenced into the rows that domain serves, and
`pcb_check.py` measures the result from the routed copper. New in this
revision: fences along both sides of the heatsink area keep gate-drive tracks
out of the wings.

Measured after routing (copper to copper, any layer):

| Gap | Card | Power board |
|---|---|---|
| SELV to anything else | 6.23 mm | 3.89 mm (see note) |
| SELV to anything else, across one isolating part | 5.92 mm | 4.90 mm (see note) |
| One gate-drive domain to another | 7.10 mm | 7.18 mm |

Note: the checker also reports 1.80 mm and 2.16 mm at R210, the 1 kΩ link
from protective earth to the reference of the earth-referenced voltage
amplifier. That is one deliberate connection, not a barrier (the same item as
R286 in revision G). The 3.89 mm is a protective-earth via beside the VHV
plane on an inner layer. Protective earth is classed with SELV by the
checker; whether that spacing is acceptable is a question for the safety
review.

Not measured: the spacing between a gate-drive domain's tracks and
high-voltage nets other than its own reference node. The router's only rule
there is 0.2 mm. This applied to revision G as well and must be covered by
net-class clearances before the routing is finished.

These are copper distances in the board plane, not a creepage and clearance
assessment against a standard.

## Layer plan

Power board, 6 layers, 2.0 mm, 2 oz: L1 components and gate routing; L2
SELV ground inside the island and the high-current links; L3 common-source
nodes, VLV (right wing), STATCOM leg; L4 switch nodes, VHV, DC+; L5 VHV,
neutral under the rows, DC-; L6 neutral.

Card, 4 layers, 1.6 mm: L1 components and signals; L2 ground above the
barrier and one return plane per gate-drive domain below it; L3 3.3 V; L4
signals.

## Before fabrication

1. **Finish the routing.** On the power board 88 connections remain; two gate
   bus branches (GOFF_Q1A, GOFF_QA) are among them. On the card 253 remain,
   mostly the controller fan-out and the SELV socket, as in revision G; five
   gate-bus links on the card are open.
2. **Gate buses over their return.** The router laid each bus as a 0.7 mm
   track wherever it fitted. The rule for hand routing: turn-on and turn-off
   bus side by side, 1.5 mm or wider, directly above the domain's return on
   the next layer, and the two branches of a pair equal in length.
3. **Clearances between gate-drive domains and other high-voltage nets**
   (above).
4. **Lead forming and pad pattern** of the TO-247-4 against the Infineon
   package drawing. The resistor pads sit 0.5 mm from the lead pads.
5. **The SELV island** is 110 x 56 mm and about a third used; it and the
   wings have spare area that hand placement could recover.
6. Everything in revision G's list that is unchanged: microcontroller
   footprint and pin-out, connector mating and retention, card edge
   connectors, placeholder footprints, high-current pour shaping and current
   density, loop-inductance extraction, design-rule check, creepage rules,
   fabricator limits for a 276 x 321 mm, 6-layer, 2 oz board.

## Regenerating

    python3 build.py && python3 check_netlist.py
    python3 pcb_footprints.py
    python3 pcb_main.py && python3 pcb_card.py       # need KiCad's pcbnew module
    XVFB=1 python3 pcb_route.py main <freerouting.jar> 2
    XVFB=1 python3 pcb_route.py card <freerouting.jar> 2
    python3 pcb_check.py main && python3 pcb_check.py card
    python3 pcb_gatelen.py && python3 pcb_render.py

Running `pcb_main.py` or `pcb_card.py` again discards the routing in that file.
