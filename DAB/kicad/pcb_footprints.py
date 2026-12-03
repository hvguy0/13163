#!/usr/bin/env python3
"""Writes the project footprint library sst10kva/sst.pretty.  Every footprint here is a PLACEHOLDER to be checked against the part drawing."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "sst10kva")
LIB = os.path.join(PRJ, "sst.pretty")
os.makedirs(LIB, exist_ok=True)
FONT = "(effects (font (size 1 1) (thickness 0.15)))"


def rect(layer, x0, y0, x1, y1, w=0.12):
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    return "".join(f'  (fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width {w}) (type solid)) (layer "{layer}"))\n' for a, b in zip(pts, pts[1:]))


def tht(num, x, y, pad, drill, shape="circle"):
    return f'  (pad "{num}" thru_hole {shape} (at {x} {y}) (size {pad} {pad}) (drill {drill}) (layers "*.Cu" "*.Mask"))\n'


def smd(num, x, y, w, h):
    return f'  (pad "{num}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))\n'


def write(name, body, bbox, attr="through_hole", descr=""):
    x0, y0, x1, y1 = bbox
    txt = (f'(footprint "{name}" (version 20221018) (generator sst_gen)\n  (layer "F.Cu")\n  (descr "PLACEHOLDER - {descr}")\n  (attr {attr})\n'
           f'  (fp_text reference "REF**" (at {(x0 + x1) / 2} {y0 - 1.2}) (layer "F.SilkS") {FONT})\n'
           f'  (fp_text value "{name}" (at {(x0 + x1) / 2} {y1 + 1.2}) (layer "F.Fab") {FONT})\n'
           + rect("F.CrtYd", x0, y0, x1, y1, 0.05) + rect("F.SilkS", x0 + 0.2, y0 + 0.2, x1 - 0.2, y1 - 0.2) + body + ")\n")
    open(os.path.join(LIB, name + ".kicad_mod"), "w").write(txt)


# bolted M6 terminal: 14 mm pad both sides, 6.6 mm hole (use with a serrated washer or a soldered power element)
write("Term_M6", tht(1, 0, 0, 14, 6.6), (-8, -8, 8, 8), descr="bolted M6 power terminal")
# DC-link film capacitor, 57.5 x 45 mm body, 52.5 mm lead pitch (B32778 class - check the exact case)
write("C_Film_57x45_P52.5", tht(1, 0, 0, 3.2, 1.4) + tht(2, 52.5, 0, 3.2, 1.4), (-3, -23, 55.5, 23), descr="film capacitor 57.5 x 45, pitch 52.5")
# pulse transformer, 6 pins, primary 1-2 on one side, secondaries 3-4 and 5-6 on the other, 12.5 mm between sides
write("PulseXfmr_6", "".join(tht(n, x, y, 1.8, 0.9) for n, x, y in ((1, 0, 0), (2, 0, 7.62), (3, 12.7, 0), (4, 12.7, 2.54), (5, 12.7, 5.08), (6, 12.7, 7.62))),
      (-2, -2, 14.7, 9.62), descr="gate pulse transformer, pin plan to be defined with the winder")
# power relay: contacts 11/14, coil A1/A2
write("Relay_4T", tht("A1", 0, 0, 2.6, 1.3) + tht("A2", 0, 10.16, 2.6, 1.3) + tht("11", 25.4, 0, 4.5, 2.2) + tht("14", 25.4, 10.16, 4.5, 2.2),
      (-4, -4, 31, 14.5), descr="50 A PCB power relay, pin positions to be taken from the chosen relay")

# microcontroller: LQFP-100 land pattern with PROVISIONAL pad names taken in order from the functional schematic symbol
sym = open(os.path.join(PRJ, "sst.kicad_sym")).read()
i = sym.index("TMS320F280039C_functional")
nums = re.findall(r'\[Symbol\("number"\), "([LR]\d+)"', sym[i:]) or re.findall(r'\(number "([LR]\d+)"', sym[i:])
nums = sorted(set(nums), key=lambda n: (n[0], int(n[1:])))
assert 0 < len(nums) <= 100, len(nums)
body = ""
for k in range(100):
    side, j = divmod(k, 25)
    off = -6.0 + j * 0.5
    x, y, w, h = {0: (-7.675, off, 1.475, 0.3), 1: (off, 7.675, 0.3, 1.475), 2: (7.675, -off, 1.475, 0.3), 3: (-off, -7.675, 0.3, 1.475)}[side]
    body += smd(nums[k] if k < len(nums) else f"NC{k+1}", x, y, w, h)
write("MCU_LQFP100_PROVISIONAL", body, (-8.7, -8.7, 8.7, 8.7), attr="smd", descr="LQFP-100 lands; pad NAMES are provisional, do not fabricate before the pin-mux is fixed")
open(os.path.join(PRJ, "fp-lib-table"), "w").write('(fp_lib_table\n  (lib (name "SST")(type "KiCad")(uri "${KIPRJMOD}/sst.pretty")(options "")(descr "Project footprints - placeholders"))\n)\n')
print(f"{len(os.listdir(LIB))} footprints, MCU pads named: {len(nums)}")
