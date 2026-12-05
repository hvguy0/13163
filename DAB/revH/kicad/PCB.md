# PCBs: first-pass layout (revision H, two boards)

| Board | File | Generator |
|---|---|---|
| Power board | `sst10kva/sst10kva.kicad_pcb` | `pcb_main.py` |
| Plug-in control and gate-drive card | `sst10kva/sst10kva_card.kicad_pcb` | `pcb_card.py` |

Both are generated from the checked schematic netlist and share their
geometry with the mechanical model through `pcb_geom.py`.

**Both boards are placed, have their planes and isolation keep-outs, have been
autorouted and then patched connection by connection with the width and
spacing rules below, and have been through KiCad's design-rule check with no
clearance error. Neither is finished: 9 connections are still open on the
power board (148 after autorouting) and 13 on the card (238), and several
load-current links are joined by copper that is too narrow for their current
(see "What is still open"). Not ready for fabrication.**

![Power board, top](../docs/img/pcb_top.png)

![Plug-in card, top](../docs/img/card_top.png)

## Size

| | Revision G | Revision H, first layout | Revision H, now |
|---|---|---|---|
| Power board | 312 x 354 mm, 1,105 cm² | 276 x 321 mm, 886 cm² | 256 x 306 mm, 783 cm² |
| Wings beside the heatsink | | 66 mm | 56 mm |
| SELV island | | 110 x 56 mm, a third used | 144 x 41 mm, full width of the heatsink |
| Card | 283 x 70 mm, 4 layers | unchanged | 283 x 70 mm, 6 layers |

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

On the card, signals are 0.15 mm with 0.15 mm spacing and 0.5/0.3 mm vias
(0.2 mm on the power board): the 0.5 mm-pitch controller could not be fanned
out at 0.2 mm.

Measured on the routed boards (`pcb_check.py`): every load-current net has
its plane. Where the class width did not fit, the patch router fell back to a
narrower one. Narrowest found:

| Class | Rule | Power board | Card |
|---|---|---|---|
| Gate bus | 0.6 mm | 0.25 mm (98 short segments) | 0.4 mm (29) |
| Gate return | 1.0 mm | 0.4 mm (35) | 0.4 mm (162) |
| Small high-voltage nets | 0.4 mm | 0.2 mm (1,511 segments, most of them 0.3 mm) | |
| 12 V | 0.8 mm | | 0.15 mm (532) |
| Logic rails | 0.5 mm | | 0.15 mm (236) |

Segment counts are high because the patch router lays tracks in many short
pieces. The gate-bus and supply neck-downs matter (peak gate current, supply
drop) and have not been evaluated; they need widening or re-laying by hand.

Not checked: current density in the planes. The planes are rectangles poured
by the script; where they neck between pads and holes has not been
calculated. About 3.5 m of the 11 m of track on the power board runs on the
plane layers L3 to L5 and cuts slots in those planes; the effect on plane
resistance and on return paths has not been evaluated.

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
| One gate-drive domain to another | 6.70 mm | 6.15 mm |
| Power node to another power node or to a foreign gate domain, top layer | | 6 places under 2.5 mm (note 3) |
| Same, inner layers L2 to L4 | | none under 0.5 mm |
| Same, L5 and L6 | | not measured by `pcb_check.py` (it ran out of memory); KiCad's check reports no clearance error there |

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

Note 3: where a net could not be completed with 2.5 mm to a neighbouring
part's pad, the patch router was allowed 1.25 mm and then 1.0 mm to pads
(never to planes or tracks). Result: the turn-off bus of Q2A passes a
switch-node pad of Q3 at 1.13 mm (via) and 1.31 mm (track), a DESAT track of
Q3B passes a pad of Q13 at 1.43 and 1.63 mm, and an LV_CM link passes C73 and
RV2 at 1.23 and 1.78 mm. These break the 2.5 mm rule and must be moved or
accepted in the insulation review.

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
| Clearance | 0 | 0 | |
| Unconnected | 9 | 13 | the open routing, below |
| Courtyard overlap | 72 | 0 | gate resistors and DESAT parts placed on purpose over the TO-247 courtyards, between the leads and under the bent leads |
| Dangling track end | 65 | 42 | stubs left where a track was taken up and laid again; to be cleaned |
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

Card, 6 layers, 1.6 mm: L1 components and signals; L2 ground above the
barrier and one return plane per gate-drive domain below it; L3 3.3 V; L4
and L5 signals; L6 signals. It was a 4-layer board; two signal layers could
not fan out the 176-pin controller.

In the strip between the device rows and the SELV island, `pcb_links.py`
moves two links of the start branch off L2, where three of them overlapped:
ST_H to L4 and ST_K to L3.

## How the routing was completed

1. Freerouting, as before (card: now on 6 layers, which alone took it from
   238 to 118 open).
2. `pcb_links.py` (power board, once): plane areas for ST_H and ST_K, and
   tracks taken up that cut the IL_SA plane or passed a leaded power pad at
   0.22 mm on an inner layer.
3. `pcb_patch.py`: routes each open connection by itself with the spacing
   that applies between that net and each neighbour, checks every new track
   exactly, and can take up and re-lay tracks that are in the way. Its
   fall-backs (narrower track, 1.25 or 1.0 mm to a pad, crossing a plane) are
   listed above and in `sst10kva/*_patch.json`.

## What is still open

Open connections (`pcb_open.py`, same count as KiCad):

| | After autorouting | Now |
|---|---|---|
| Power board | 148 of 586 | 9 |
| Card | 238 of 840 | 13 |

**Power board, 9 open:**

- CBB_MON_A, CBB_MON_K: optocoupler U28 is on the left edge of the island and
  its resistors R239, R240 are in the right wing, 160 mm away with the island
  between. Needs U28 moved beside them (placement change).
- VSN_HG to R210, VSD_INP, VSD_P: pads boxed in by neighbouring tracks in the
  voltage-sense section.
- N at the sense resistors R180 and R207, VLV at R185, and one island of the
  neutral plane on L6: sense tracks and vias were allowed through these
  planes as a last resort and cut small pieces off. Sense connections only,
  no load current.

The voltage-sense section above the island is the cause of most of this: the
parts of its four channels are interleaved by the placer, on top of plane
layers. It should be re-placed channel by channel.

**Load-current links that are joined but not rated.** KiCad counts these as
connected. They are not acceptable as they are:

| Net | Current | How it is joined now |
|---|---|---|
| ST_H, sensor U12 to terminal J22 | 50 A branch | plane on L4 as far as terminals J21/J13, then a 3.0 mm track 36 mm long |
| IL_SA, sensor U6 to terminal J13 | phase A inductor current | L2 plane through the gap between the antipads of J21 and J13, about 3 mm or less (estimated from the pad positions, not measured) |
| IL_SB, sensor U11 to terminal J14 | phase B inductor current | L5 plane through the same gap, and a 1.2 mm track 4 mm long |
| SRC_PA, SRC_PB, SRC_SA, SWN_A | device group current | plane pieces joined by 5 mm tracks 13 to 23 mm long |
| N | | plane pieces joined by 2 and 3 mm tracks up to 9 mm long |
| DCP, LV_CM, N_HV, ST_K, VHV, VLV | | plane pieces joined by 8 mm tracks 5 to 37 mm long |

Tracks of 0.8 mm on these nets are taps to small parts (dividers, snubbers),
not load paths. The cause of the first three is the terminal block in the
right wing: J21/J22 above J13/J14 with the sensors to their left, so a plane
from the left reaches J22 and J14 only through the gap between J21 and J13.
The terminals need to be spread or re-ordered and those planes redrawn. That
moves parts and means routing the power board again.

**Card, 13 open:** DRV_EN (3), DRV_FLT_N (2), DRV_RDY, PWM_Q1B (2), EC0_TXN,
EC1_RBIAS, DES_QC at C94, and two ground pieces (one cut off by tracks
crossing the L2 plane). Nearly all are at the row of gate-driver pins at
y = 66.7 mm, where the drivers on top and bottom share pin positions, and at
the series resistors beside the controller. Several supply connections are
thin tracks of 25 to 30 mm (3.3 V, 12 V) rather than a pour; see the width
table.

**Both boards:**

1. **Gate buses over their return.** Each bus was laid wherever it fitted.
   The rule for hand routing: turn-on and turn-off bus side by side directly
   above the domain's return on the next layer, and the two branches of a
   pair equal in length. Not met.
2. The six top-layer spacings under 2.5 mm (note 3) and the narrow
   neck-downs in the width table.
3. Dangling track ends from re-laid tracks.
4. **Footprints that no longer match the chosen parts** (`../docs/PARTS.md`):
   DC-link and film capacitors with four leads, the fuse clips, the thyristor
   package. Changing them will move parts.
5. Lead forming and pad pattern of the TO-247-4 against the Infineon package
   drawing; microcontroller footprint and pin-out; connector mating; loop
   inductance; fabricator limits for a 256 x 306 mm, 6-layer, 2 oz board and
   for 0.15 mm tracks and 0.5/0.3 mm vias on the card.

## Regenerating

    python3 build.py && python3 check_netlist.py
    python3 pcb_footprints.py
    python3 pcb_main.py && python3 pcb_card.py       # need KiCad's pcbnew module
    XVFB=1 ROUTE_TIMEOUT=3300 python3 pcb_route.py main <freerouting.jar> 6     # about 16 minutes
    XVFB=1 ROUTE_TIMEOUT=3400 python3 pcb_route.py card <freerouting.jar> 4   # about 30 minutes
    python3 pcb_links.py                                    # power board: start-branch planes, once
    python3 pcb_patch.py main --rip && python3 pcb_patch.py card   # close what is left; hours; repeat
    python3 pcb_drc.py card && python3 pcb_unviolate.py card       # take up tracks with a clearance error, then patch again
    python3 pcb_drc.py main && python3 pcb_drc.py card      # KiCad design-rule check
    python3 pcb_open.py main -v && python3 pcb_open.py card # open connections by class
    python3 pcb_check.py main && python3 pcb_check.py card  # widths and measured gaps (main takes minutes)
    python3 pcb_gatelen.py && python3 pcb_render.py

Running `pcb_main.py` or `pcb_card.py` again discards the routing in that
file. Freerouting saves only at the end; if it is stopped early nothing is
kept (if its import step fails, `pcb_route.py <board> <jar> --import-only`
reads the session file it left). `pcb_patch.py` works on the board as it is,
so it can be run again and again; the results quoted here took several
passes, with and without `--rip`, and will not repeat exactly. `card6.py`
is the one-off conversion of the routed 4-layer card file to 6 layers.
