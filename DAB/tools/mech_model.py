#!/usr/bin/env python3
"""Mechanical concept for the 10 kVA interleaved block: heatsink, 52 TO-247 devices, clamp bars, PCB, fans.

Writes  docs/mech/sst10kva_assembly.step   (3D model, one solid per part, millimetres)
        docs/img/mech_assembly.png         (rendered views)
        docs/img/mech_layout.png           (dimensioned top view of the device rows)
        docs/mech/heatsink_drill.csv       (tapped-hole positions for a machined or drilled extrusion)
Needs cadquery and matplotlib.  All dimensions are a first-pass concept, not a released drawing.
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "docs")
os.makedirs(os.path.join(DOCS, "mech"), exist_ok=True)

# ---------------------------------------------------------------- dimensions (mm)
HS_W, HS_L = 300.0, 250.0            # heatsink width (across fins) and length (along fins = airflow)
BASE_T, FIN_H = 10.0, 30.0           # 40 mm overall, the envelope of a Fischer SK 56 class profile
FIN_T, N_FIN = 2.0, 30
PAD_T = 0.25                         # insulating thermal pad under each row
TO_W, TO_L, TO_T = 15.9, 20.9, 5.0   # TO-247-4 body
PITCH = 22.0                         # device pitch along a row
ROW_Y = {"Q1": 28.0, "Q2": 70.0, "Q3": 112.0, "Q4": 154.0, "ST": 210.0}   # body centre of each row
X_A, X_B, X_ST = 26.0, 186.0, 29.0   # first device centre: phase A, phase B, STATCOM row
PCB_W, PCB_L, PCB_T = 320.0, 270.0, 2.0
PCB_Z = 12.0                         # underside of the board above the heatsink face
BAR_W, BAR_T = 10.0, 6.0             # clamp bar section
FAN, FAN_T = 80.0, 25.0

boxes = []                           # (name, colour, x0, y0, z0, dx, dy, dz)


def box(name, colour, x0, y0, z0, dx, dy, dz):
    boxes.append((name, colour, x0, y0, z0, dx, dy, dz))


# heatsink: mounting face at z = 0, fins downward
box("heatsink_base", "#b8bcc2", 0, 0, -BASE_T, HS_W, HS_L, BASE_T)
gap = (HS_W - N_FIN * FIN_T) / (N_FIN - 1)
for i in range(N_FIN):
    box(f"fin_{i+1}", "#a6abb2", i * (FIN_T + gap), 0, -BASE_T - FIN_H, FIN_T, HS_L, FIN_H)

devices, holes = [], []
for row, y in ROW_Y.items():
    groups = [("ST", X_ST, 12)] if row == "ST" else [(row + "A", X_A, 5), (row + "B", X_B, 5)]
    box(f"pad_{row}", "#e8a33d", 10, y - TO_L / 2 - 3, 0, HS_W - 20, TO_L + 6, PAD_T)
    for tag, x0, n in groups:
        for i in range(n):
            x = x0 + i * PITCH
            name = f"{tag}_{i+1}" if row != "ST" else f"Q{'ABCD'[i // 3]}_{i % 3 + 1}"
            devices.append((name, x, y))
            box(name, "#2b2b2b", x - TO_W / 2, y - TO_L / 2, PAD_T, TO_W, TO_L, TO_T)
            for k in range(4):       # leads rise from the +y edge of the body into the board
                box(f"{name}_lead{k+1}", "#c9a227", x - 4.6 + k * 2.54 + (0.9 if k else -0.9), y + TO_L / 2 + 3.0, PAD_T + 2.0, 1.2, 0.6, PCB_Z + PCB_T - 2.0)
    # one clamp bar per row, screwed down between devices
    box(f"clamp_{row}", "#6f7f93", 4, y - BAR_W / 2 - 2, PAD_T + TO_T, HS_W - 8, BAR_W, BAR_T)
    xs = [9.0, 150.0, 291.0]
    for x in xs:
        holes.append((f"clamp_{row}", x, y - 2.0, "M4 x 8 deep"))
for x in (8.0, HS_W - 8.0):
    for y in (8.0, 133.0, 182.0):
        holes.append(("pcb_standoff", x, y, "M3 x 6 deep"))
        box("standoff", "#d9d9d9", x - 3, y - 3, 0, 6, 6, PCB_Z)
for x, y in ((150.0, 49.0), (150.0, 133.0), (150.0, 182.0), (8.0, 242.0), (292.0, 242.0)):
    holes.append(("pcb_standoff", x, y, "M3 x 6 deep"))
    box("standoff", "#d9d9d9", x - 3, y - 3, 0, 6, 6, PCB_Z)

# board outline and tall parts come from the PCB generator when its output is present (kicad/pcb_build.py)
ENV = os.path.join(HERE, "..", "kicad", "sst10kva", "pcb_envelopes.csv")
PX0, PY0 = -(PCB_W - HS_W) / 2, -(PCB_L - HS_L) / 2
ZT = PCB_Z + PCB_T
top_parts = []
if os.path.exists(ENV):
    for row in csv.DictReader(open(ENV)):
        v = [float(row[k]) for k in ("x0_mm", "y0_mm", "dx_mm", "dy_mm", "height_mm")]
        if row["ref"] == "HOLE":
            continue
        if row["ref"] == "BOARD":
            PX0, PY0, PCB_W, PCB_L = v[0], v[1], v[2], v[3]
        else:
            top_parts.append((row["ref"], v))
box("pcb", "#1f7a3a", PX0, PY0, PCB_Z, PCB_W, PCB_L, PCB_T)
for ref, v in top_parts:
    colour = "#3d6fb5" if ref.startswith("C") else "#444444"
    box(f"top_{ref}", colour, v[0], v[1], ZT, v[2], v[3], v[4])
for k in range(2):
    box(f"fan_{k+1}", "#30343a", 35 + k * 150, -FAN_T - 4, -BASE_T - FIN_H - 10, FAN, FAN_T, FAN)

# ---------------------------------------------------------------- STEP
try:
    import cadquery as cq
    asm = cq.Assembly(name="sst10kva")
    for i, (name, colour, x0, y0, z0, dx, dy, dz) in enumerate(boxes):
        rgb = [int(colour[j:j + 2], 16) / 255 for j in (1, 3, 5)]
        asm.add(cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0)), name=f"{name}__{i}", color=cq.Color(*rgb))
    asm.save(os.path.join(DOCS, "mech", "sst10kva_assembly.step"))
    print("wrote STEP")
except ImportError:
    print("cadquery not installed: STEP skipped")

with open(os.path.join(DOCS, "mech", "heatsink_drill.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["purpose", "x_mm", "y_mm", "thread"])
    w.writerows(holes)
with open(os.path.join(DOCS, "mech", "device_positions.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["device", "x_mm", "y_mm (body centre, origin at heatsink corner)"])
    w.writerows(devices)


# ---------------------------------------------------------------- rendered views
def tiles(x0, y0, z0, dx, dy, dz, step=7.0):
    """Faces of a box cut into small patches so that matplotlib's per-polygon depth sort gives a correct picture."""
    import numpy as np
    out = []
    def grid(a0, da, b0, db, make, shade):
        na, nb = max(1, int(np.ceil(da / step))), max(1, int(np.ceil(db / step)))
        for i in range(na):
            for j in range(nb):
                a1, a2 = a0 + da * i / na, a0 + da * (i + 1) / na
                b1, b2 = b0 + db * j / nb, b0 + db * (j + 1) / nb
                out.append(([make(a1, b1), make(a2, b1), make(a2, b2), make(a1, b2)], shade))
    grid(x0, dx, y0, dy, lambda a, b: (a, b, z0 + dz), 1.0)
    grid(x0, dx, z0, dz, lambda a, b: (a, y0, b), 0.78)
    grid(y0, dy, z0, dz, lambda a, b: (x0 + dx, a, b), 0.62)
    return out


def draw(ax, show_pcb, elev, azim, title):
    from matplotlib.colors import to_rgb
    polys, cols = [], []
    for name, colour, *b in boxes:
        top = name == "pcb" or name.startswith("top_")
        if (top and not show_pcb) or name.startswith("fan"):
            continue
        for poly, shade in tiles(*b):
            polys.append(poly)
            cols.append(tuple(c * shade for c in to_rgb(colour)))
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=cols, linewidth=0.3))
    ax.set_xlim(-20, 400); ax.set_ylim(-65, 355); ax.set_zlim(-210, 210)
    ax.set_box_aspect((420, 420, 420))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title, fontsize=10)


fig = plt.figure(figsize=(15, 7), facecolor="white")
draw(fig.add_subplot(1, 2, 1, projection="3d"), False, 48, -60, "Devices clamped to the heatsink (board removed)")
draw(fig.add_subplot(1, 2, 2, projection="3d"), True, 30, -60, "Board fitted over the device leads")
fig.subplots_adjust(left=0, right=1, top=0.95, bottom=0, wspace=0)
fig.savefig(os.path.join(DOCS, "img", "mech_assembly.png"), dpi=170, facecolor="white")

fig, ax = plt.subplots(figsize=(13, 11), facecolor="white")
ax.add_patch(plt.Rectangle((PX0, PY0), PCB_W, PCB_L, fc="#e6f2e8", ec="#1f7a3a", lw=1.5))
ax.add_patch(plt.Rectangle((0, 0), HS_W, HS_L, fc="none", ec="#555", lw=1.5, ls="--"))
for row, y in ROW_Y.items():
    ax.add_patch(plt.Rectangle((4, y - BAR_W / 2 - 2), HS_W - 8, BAR_W, fc="#c5cfdb", ec="#6f7f93", lw=0.6))
for name, x, y in devices:
    ax.add_patch(plt.Rectangle((x - TO_W / 2, y - TO_L / 2), TO_W, TO_L, fc="none", ec="#222", lw=1.0))
    ax.plot([x - 3.8, x - 1.3, x + 1.3, x + 3.8], [y + TO_L / 2 + 3.3] * 4, ".", color="#b08a00", ms=3)
    ax.text(x, y - TO_L / 2 + 2.5, name, ha="center", va="bottom", fontsize=5)
for purpose, x, y, thread in holes:
    ax.plot(x, y, "x" if purpose.startswith("clamp") else "+", color="#c0392b", ms=7)
labels = {"Q1": "Q1: series switch, input side", "Q2": "Q2: series switch, switch-node side", "Q3": "Q3: shunt switch, switch-node side",
          "Q4": "Q4: shunt switch, neutral side", "ST": "STATCOM bridge QA QB QC QD"}
for row, y in ROW_Y.items():
    ax.text(HS_W + 14, y, labels[row], va="center", fontsize=8)
ax.text(81, 8, "phase A", ha="center", fontsize=9); ax.text(230, 8, "phase B", ha="center", fontsize=9)
ax.text(150, 91, "isolated\ngate supplies\n(board top)", ha="center", va="center", fontsize=7, color="#555")
ax.annotate("", (0, -16), (HS_W, -16), arrowprops=dict(arrowstyle="<->")); ax.text(HS_W / 2, -19, f"heatsink {HS_W:.0f}", ha="center", va="top", fontsize=8)
ax.annotate("", (-16, 0), (-16, HS_L), arrowprops=dict(arrowstyle="<->")); ax.text(-19, HS_L / 2, f"heatsink {HS_L:.0f} (fin and airflow direction)", ha="right", va="center", rotation=90, fontsize=8)
ax.text(PX0 + 3, PY0 + PCB_L - 3, f"PCB {PCB_W:.0f} x {PCB_L:.0f} x {PCB_T:.1f}", va="top", fontsize=8, color="#1f7a3a")
ax.text(0, HS_L + 14, "x = M4 clamp-bar screw    + = M3 board standoff    dots = device leads (rise into the board)    dimensions in mm", fontsize=8)
ax.set_xlim(-60, 540); ax.set_ylim(-75, 360); ax.set_aspect("equal"); ax.axis("off")
fig.savefig(os.path.join(DOCS, "img", "mech_layout.png"), dpi=160, facecolor="white", bbox_inches="tight")
print(f"{len(devices)} devices, {len(holes)} tapped holes, {len(boxes)} solids")
