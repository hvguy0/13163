# PCBs: first-pass layout (revision G, two boards)

| Board | File | Generator |
|---|---|---|
| Power board | `sst10kva/sst10kva.kicad_pcb` | `pcb_main.py` |
| Plug-in control and gate-drive card | `sst10kva/sst10kva_card.kicad_pcb` | `pcb_card.py` |

Both are generated from the checked schematic netlist and share their
geometry with the mechanical model through `pcb_geom.py`.

**Both boards are placed, have their planes and isolation keep-outs, and have
had one autorouter run. Neither is finished: 151 of 577 connections are open
on the power board and 264 of 937 on the card. No design-rule check has been
run. Not ready for fabrication.**

![Power board, top](../docs/img/pcb_top.png)

![Plug-in card, top](../docs/img/card_top.png)

Magenta outlines are the keep-outs the router has to respect.

## What changed from revision F

| | Revision F | Revision G |
|---|---|---|
| Boards | One, 359 x 383 mm | Power board 312 x 354 mm, plus a 283 x 70 mm card standing on it |
| Power board area | 1,375 cm2 | 1,105 cm2 (20 % less) |
| Power devices | 52 TO-247-4 | 60 TO-247-4 (six per switch group) |
| Heatsink face | 300 x 250 mm | 300 x 200 mm |
| Parts on the power board | 710 | 413 (364 moved to the card) |
| Isolation rules known to the router | None | Keep-outs on every layer at each barrier |

The power board did not shrink further because what is left on it is mostly
large: 60 devices, film capacitors, bolted terminals, fuses and surge parts.

## What is on which board

**Card (4 layers, 1.6 mm):** microcontroller, EtherCAT PHYs and RJ45s, CAN,
memory, logic supplies, all twelve gate drivers with their gate networks, and
the seven isolated gate supplies. The isolation barrier between SELV and the
gate-drive domains is on the card.

**Power board (6 layers, 2.0 mm, 2 oz):** switches with their individual gate
and Kelvin-source resistors, desaturation diodes, temperature sensors, port
filters and capacitors, STATCOM DC link, surge and crowbar parts, current
sensors, isolated voltage amplifiers, the 12 V supply and the relay.

**Other candidates for a daughter board, and why they stayed:** the film
capacitors and port filters carry full current and would need high-current
board-to-board joints; the DC-link capacitors need a low-inductance
connection to the bridge. The voltage-sense amplifiers and crowbar trip
circuits are small and sit across the isolation barrier where they are. The
card as built takes the gate-drive, isolated-supply and logic sections, which
were the three that saved real area.

**Connectors:** eight pairs of two-row 2.54 mm socket (power board) and
right-angle header (card), listed in `sst10kva/connectors.json`. One pair per
isolated gate-drive domain carries gate, return, desaturation sense and
temperature for that domain only, so no connector has two isolation domains
in it. The eighth, 26-pin, carries SELV: 12 V, 3.3 V analogue, ground, the
sensor signals and the crowbar status lines.

## How isolation is enforced in routing

Tests with Freerouting 1.9.0 showed that a clearance value on a net class is
honoured, but any net with a pad inside the clearance then cannot be routed,
and clearances between specific pairs of classes had no visible effect. So
the boards do not rely on clearance numbers. Instead:

1. **Every isolating part straddles a drawn barrier.** Gate drivers and
   isolated supplies on the card, and optocouplers, isolation amplifiers,
   Hall sensors, Y capacitors, the 12 V supply and the relay on the power
   board, are placed by rule with the barrier under their bodies.
2. **The barrier is a keep-out on every copper layer** (no tracks, vias or
   planes), exported to the router: 160 keep-out shapes on the card, 372 on
   the power board. The router cannot cross it; the only copper paths across
   are through the bodies of the isolating parts.
3. **On the card** a moat separates each gate-drive domain from the next, and
   each domain has its own return plane under its driver.
4. **On the power board** the only SELV copper is an island round the card's
   SELV socket, closed on all four sides. Each gate-drive domain's tracks are
   fenced into the band of device rows that domain serves, with an opening
   only at its own socket.
5. **`pcb_check.py` measures the result** from the routed copper, not from the
   rules.

Measured after routing (copper to copper, any layer):

| Gap | Card | Power board |
|---|---|---|
| SELV to anything else | 6.23 mm | 4.33 mm (see note) |
| SELV to anything else, across one isolating part | 5.92 mm | 4.90 mm (see note) |
| One gate-drive domain to another | 6.79 mm | 4.45 mm |

Note: the power-board check also reports 1.80 mm across R286 and 2.16 mm
beside it. R286 is the 1 kohm link from protective earth to the reference of
the earth-referenced voltage amplifier. Protective earth is classed as SELV
by the checker and that amplifier's reference is not, so the two ends of the
resistor are reported as a gap. It is one deliberate connection, not a
barrier, but the classification needs a decision from whoever does the safety
review.

What these numbers are not: they are copper-to-copper distances in the board
plane. They are not a creepage and clearance assessment against a standard.
The card barrier is 5.4 mm wide because that is what the pin spacing of the
isolated-supply module allows; whether that gives reinforced insulation at
the working voltage and pollution degree has not been established, and a slot
under the modules may be needed.

## Layer plan

Power board: L1 components and gate routing; L2 reference and high-current
links; L3 common-source nodes, VLV, STATCOM leg; L4 switch nodes, VHV, DC+;
L5 VHV, neutral, DC-; L6 neutral. All 2 oz.

Card: L1 components and signals; L2 ground (logic ground above the barrier, a
separate return plane per gate-drive domain below it); L3 3.3 V above the
barrier; L4 signals and the second driver of each two-driver domain.

## What has to happen before fabrication

1. **Finish the routing.** One Freerouting run each (card: 6 minutes routing,
   8 minutes clean-up; power board: about 20 minutes in total). 264 and 151
   connections remain. The card's SELV socket and much of the controller's
   fan-out are among them. More passes will close some; the dense area beside
   the microcontroller probably needs hand placement first.
2. **Gate-drive path length.** With the drivers on the card, each gate signal
   crosses a connector and runs along its row, up to about 210 mm to the
   farthest device (see `../docs/GATE_TIMING.md`, which also shows the gate
   resistors as drawn are too slow). The router laid the gate bus as a 0.7 mm track; it should
   be a wide trace directly over its return, and the six branches should be
   balanced. Ringing and current sharing must be checked on hardware or in
   simulation. If it is not acceptable, the fallback is to put the driver IC
   back on the power board at each row and keep only the supplies and logic
   on the card.
3. **Microcontroller footprint.** `MCU_HLQFP176_PROVISIONAL` has the right pad
   count and body size as far as I recall them, with signal names assigned in
   order. The real pin-out, package drawing and exposed-pad size must come
   from TI's datasheet. The same applies to the EtherCAT PHY choice and its
   strap resistors.
4. **Connector mating.** Row order and pin 1 position of the right-angle
   headers against the sockets, and the mated height (8.5 mm assumed), are
   not checked against connector drawings. The card has no mechanical
   retention.
5. **Card edge connectors.** The RJ45s and service connectors are placed by
   the packer inside the card, not at an accessible edge.
6. **Sense tracks in the edge channels.** The fences keep gate-drive tracks in
   their bands but do not stop DC-link and temperature sense tracks from
   using the board-edge channels. Review them.
7. **Empty area inside the SELV island** (roughly 120 x 56 mm, about a third
   used) could be recovered by hand.
8. **Design-rule check** in the KiCad editor, **creepage and clearance** rules
   for the chosen standard, slots where needed.
9. **High-current pours** need shaping and a current-density check;
   loop-inductance extraction; thermal check of the planes.
10. **Placeholder footprints** in `sst10kva/sst.pretty` (M6 terminal, DC-link
    capacitor, relay, microcontroller) and library footprints of roughly the
    right size for film capacitors, varistors and fuse holders.
11. **TO-247-4 pin order** and lead forming, against the device drawing.
12. **Fabricator limits**: 312 x 354 mm, 6 layers, 2 oz inner copper.

## Regenerating

    python3 build.py && python3 check_netlist.py     # schematics, netlist, parts lists, connectors
    python3 pcb_footprints.py                        # placeholder footprint library
    python3 pcb_main.py && python3 pcb_card.py       # both boards (need KiCad's pcbnew module)
    python3 pcb_route.py main <freerouting.jar> 2    # optional: autoroute (needs Java; XVFB=1 when headless)
    python3 pcb_route.py card <freerouting.jar> 2
    python3 pcb_check.py main && python3 pcb_check.py card   # measured isolation gaps
    python3 pcb_render.py                            # PNG views

Running `pcb_main.py` or `pcb_card.py` again discards the routing in that file.
