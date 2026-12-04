# PCBs: first-pass layout (revision H, two boards)

| Board | File | Generator |
|---|---|---|
| Power board | `sst10kva/sst10kva.kicad_pcb` | `pcb_main.py` |
| Plug-in control and gate-drive card | `sst10kva/sst10kva_card.kicad_pcb` | `pcb_card.py` |

Both are generated from the checked schematic netlist and share their
geometry with the mechanical model through `pcb_geom.py`.

**Both boards are placed, have their planes and isolation keep-outs, have been
autorouted with the width and spacing rules below, and have been through
KiCad's design-rule check. Neither is finished: 148 of 586 connections are
open on the power board and 238 of 840 on the card. Not ready for
fabrication.**

![Power board, top](../docs/img/pcb_top.png)

![Plug-in card, top](../docs/img/card_top.png)

## Size

| | Revision G | Revision H, first layout | Revision H, now |
|---|---|---|---|
| Power board | 312 x 354 mm, 1,105 cm² | 276 x 321 mm, 886 cm² | 256 x 306 mm, 783 cm² |
| Wings beside the heatsink | | 66 mm | 56 mm |
| SELV island | | 110 x 56 mm, a third used | 144 x 41 mm, full width of the heatsink |
| Card | 283 x 70 mm, 4 layers | unchanged | unchanged |

What sets the size now:

- **Height, 306 mm:** 200 mm of heatsink (set by the card: seven isolated
  domains along its edge), the 41 mm island with its two 6 mm barriers, and
  one row of DC-link capacitors (57.5 mm tall).
- **Width, 256 mm:** the 144 mm heatsink and two wings. The wings cannot go
  below about 55 mm because the four DC-link capacitors stand side by side
  across the top, and because the 42 mm film capacitors lie across them.
- Parts in the wings are packed from the bottom of the island to the top of
  the heatsink with the rule spacing between them and nothing else.

To go smaller the parts have to change, not the placement: DC-link
capacitors on a second level or off the board, or the film capacitors on
edge. Neither is done here.

## Track widths

Rules are in `pcb_rules.py` and are used by the generators, the router and
the checker. Copper is 2 oz on the power board.

| Class | Nets | Width | Largest current | Basis |
|---|---|---|---|---|
| Load current | VHV, VLV, N, switch nodes, DC link, STATCOM, sensor links: 22 nets | planes only | up to 118 A rms | No load-current net is a track. Each SMD pad on one of these nets has a fixed 0.8 mm stub of at most 2 mm to a via into its plane. |
| Gate bus | GON_x, GOFF_x | 0.6 mm | 5.8 A for about 50 ns, 0.45 A rms | Widest track that passes between two card-socket pins with 0.2 mm each side. Carries about 2.6 A continuously. |
| Gate return | COM_x | 1.0 mm | same | |
| Gate, at the device | G, KS, GZ | 0.7 mm | 2.9 A peak, 0.3 A rms | |
| Isolated gate supply | VDD_x, VEE_x | 0.5 mm | 0.1 A | card only |
| 12 V, fans, earth | | 0.8 mm | 1.7 A | 20 W supply |
| Logic rails | 5 V, 3.3 V, 1.2 V, grounds | 0.5 mm | 1 A | mostly planes |
| Small high-voltage nets | dividers, bleeders, sense, snubber | 0.4 mm | 50 mA | |
| Signal | everything else | 0.2 mm | | |

Measured on the routed boards (`pcb_check.py`): every load-current net has
its plane. 8 segments on the power board and 16 on the card are narrower than
their class, all short neck-downs the router made at a pad (smallest 0.28 mm
on a 3.3 V and a ground pad on the card, 0.8 mm on gate returns). They need
widening by hand.

Not checked: current density in the planes. The planes are rectangles poured
by the script; where they neck between pads and holes has not been
calculated, and seven plane links are still open (below).

## Spacings

| Between | Rule | Basis | Enforced by |
|---|---|---|---|
| Two different power nodes, or a gate-drive domain and a power node other than its own source, outer layers | 2.5 mm | IPC-2221B table 6-1, 301 to 500 V, uncoated external | keep-outs round every drain lead, power pad, terminal and plane via; 2.5 mm plane clearance |
| Same, inner layers | 0.5 mm (planes poured with 1.5 mm) | same table, internal, is 0.25 mm | plane clearance |
| Mid-point of the two DESAT diodes | 1.25 mm | same table, 151 to 300 V | keep-out |
| SELV to anything else | 6 mm | drawn barrier on every layer | moat; isolating parts sit across it |
| Tracks inside one potential group | 0.2 mm | fabrication | router |
| Track to board edge | 0.7 mm | fabrication | keep-out frame |

Measured from the routed copper (`pcb_check.py`):

| Gap | Card | Power board |
|---|---|---|
| SELV to anything else | 5.96 mm | 6 mm or more, except protective earth (note 1) |
| SELV to anything else, across one isolating part | 5.92 mm | 4.90 mm (note 2) |
| One gate-drive domain to another | 6.80 mm | more than 9 mm |
| Power node to another power node or to a foreign gate domain, top layer | | none under 2.5 mm |
| Same, inner layers | | none under 0.5 mm |

The card's 5.96 mm is measured by sampling the plane edge every 0.3 mm; the
drawn barrier is 6.0 mm.

Note 1: R210 is the 1 kΩ link from protective earth to the reference of the
earth-referenced voltage amplifier, one 1206 part with 1.8 mm between its own
pads, and the earth track leaving it passes 1.96 mm from its other pad. That
is a deliberate connection, not a barrier. The next smallest is 4.35 mm from
that earth pad to a surge-circuit node. The checker classes protective earth
with SELV; earth to a mains-side node needs basic insulation only. Whether a
single resistor is acceptable there is a question for the safety review.

Note 2: 4.90 mm is the pad-to-pad distance of the TLP291 optocouplers that
report crowbar state. The part is rated for reinforced insulation at 5 mm
creepage; the footprint needs its pads pulled out by 0.1 mm or a wider
package chosen.

Four small two-terminal parts connect two different power nodes and have
1.0 mm or more between their own pads; the part, not the layout, sets that
gap. They are listed by `pcb_check.py main`.

These are copper distances in the board plane against IPC-2221B functional
spacing, not a creepage and clearance assessment against UL or IEC.

## KiCad design-rule check

`pcb_drc.py` writes the net classes and the spacing rules into the project
and runs KiCad's own check. Reports: `sst10kva/sst10kva_drc.rpt` and
`sst10kva/sst10kva_card_drc.rpt`.

| Finding | Power board | Card | |
|---|---|---|---|
| Clearance | 0 | 5 | card: router tracks against a pad, to be moved by hand |
| Unconnected | 148 | 238 | the open routing, below |
| Courtyard overlap | 72 | 0 | gate resistors and DESAT parts placed on purpose over the TO-247 courtyards, between the leads and under the bent leads |
| Dangling via | 3 | 0 | router leftovers |
| Hole clearance, solder-mask bridge, edge clearance of copper | 0 | 0 | |
| Silkscreen, text height, library mismatch | several hundred | several hundred | cosmetic: reference text over pads, footprints edited by the generator |

## Layout

- **Over the heatsink (144 x 200 mm, centre):** five device rows, two devices
  per phase per row, the card's sockets down the middle. At each device's
  leads: turn-on, turn-off and Kelvin-source resistors side by side, the
  pull-down on the body side. The DESAT diodes of each switch sit in line
  below the drain lead they sense, so the high-voltage end of that chain is
  2 mm long.
- **Left wing (56 mm):** high-voltage port, input capacitors, damper, leaded
  STATCOM parts.
- **Right wing (56 mm):** 120 V port, protection and crowbar circuits.
- **Above the heatsink:** the four DC-link capacitors in one row.
- **Below the heatsink:** the SELV island with the card's SELV socket. Every
  part that bridges SELV and the power circuit sits across its barrier: one
  current sensor and an optocoupler on the left, the auxiliary supply on the
  right, the rest along the top with the two phase-current sensors at the
  right-hand end beside their terminals.

Parts with leads through the board are kept off the heatsink area.

## Layer plan

Power board, 6 layers, 2.0 mm, 2 oz: L1 components and gate routing; L2
SELV ground inside the island and the high-current links; L3 common-source
nodes, VLV (right wing), STATCOM leg; L4 switch nodes, VHV, DC+; L5 VHV,
neutral under the rows, DC-; L6 neutral.

Card, 4 layers, 1.6 mm: L1 components and signals; L2 ground above the
barrier and one return plane per gate-drive domain below it; L3 3.3 V; L4
signals.

## What is still open

Open connections after routing (`pcb_open.py`):

| Class | Power board | Card |
|---|---|---|
| Small high-voltage nets | 74 | |
| Load-current plane links | 21 | |
| Gate return | 20 | 42 with gate bus |
| Signal | 17 | 130 |
| Logic rails | 9 | 56 |
| Gate bus | 7 | |
| 12 V and gate supply | 0 | 10 |
| **Total** | **148 of 586** | **238 of 840** |

1. **Load-current links.** The script's rectangular planes do not reach
   every pad. Open: the neutral pins of T1 and T2, fuse F4 and R2 on VHV, one
   device source pin on N, and pieces of the planes for IL_SB, LV_CM, N_HV,
   ST_H, ST_K, VLV, DC+ and DC- that are not joined to each other. Each needs
   a pour shaped by hand. Until then the power path is not continuous.
2. **Gate buses.** Seven links are open on the power board (GON_Q2A,
   GOFF_Q2A, GON_Q3A, GOFF_QA, GON_Q4B) and the gate returns are open at 20
   socket pins, where the return plane on L2 does not reach the pin.
3. **Gate buses over their return.** The router laid each bus wherever it
   fitted. The rule for hand routing: turn-on and turn-off bus side by side
   directly above the domain's return on the next layer, and the two branches
   of a pair equal in length.
4. **Small high-voltage nets** (74): divider, bleeder and DESAT links that
   the keep-outs round the power pads left no channel for. This is the price
   of the 2.5 mm rule on a dense board; they need hand routing, some of them
   on inner layers.
5. **Card:** the controller fan-out and the SELV socket, as before.
6. **Footprints that no longer match the chosen parts** (`../docs/PARTS.md`):
   DC-link and film capacitors with four leads, the fuse clips, the thyristor
   package. Changing them will move parts.
7. Lead forming and pad pattern of the TO-247-4 against the Infineon package
   drawing; microcontroller footprint and pin-out; connector mating; loop
   inductance; fabricator limits for a 256 x 306 mm, 6-layer, 2 oz board
   (JLCPCB's standard limit for multilayer boards should be confirmed for
   this size).

## Regenerating

    python3 build.py && python3 check_netlist.py
    python3 pcb_footprints.py
    python3 pcb_main.py && python3 pcb_card.py       # need KiCad's pcbnew module
    XVFB=1 ROUTE_TIMEOUT=3300 python3 pcb_route.py main <freerouting.jar> 6     # about 16 minutes
    XVFB=1 python3 pcb_route.py card <freerouting.jar> 4
    python3 pcb_drc.py main && python3 pcb_drc.py card      # KiCad design-rule check
    python3 pcb_open.py main -v && python3 pcb_open.py card # open connections by class
    python3 pcb_check.py main && python3 pcb_check.py card  # widths and measured gaps (main takes minutes)
    python3 pcb_gatelen.py && python3 pcb_render.py

Running `pcb_main.py` or `pcb_card.py` again discards the routing in that
file. The router saves only at the end; if it is stopped early nothing is
kept.
