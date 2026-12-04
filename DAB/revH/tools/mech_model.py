#!/usr/bin/env python3
"""Mechanical concept for the 10 kVA interleaved block, revision H: heatsink, 20 TO-247 devices, clamp bars, power board,
vertical plug-in control and gate-drive card, fans.  Geometry comes from kicad/pcb_geom.py, which the board generators also use.

Writes  docs/mech/sst10kva_assembly.step   (3D model, one solid per part, millimetres)
        docs/img/mech_assembly.png         (rendered views)
        docs/img/mech_layout.png           (dimensioned top view of the device rows)
        docs/mech/heatsink_drill.csv       (tapped-hole positions for a machined or drilled extrusion)
Needs cadquery and matplotlib.  All dimensions are a first-pass concept, not a released drawing.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "docs")
os.makedirs(os.path.join(DOCS, "mech"), exist_ok=True)
sys.path.insert(0, os.path.join(HERE, "..", "kicad"))
import pcb_geom as G

# ---------------------------------------------------------------- dimensions (mm)
HS_W, HS_L = G.HS_W, G.HS_L            # heatsink width (across fins) and length (along fins = airflow)
BASE_T, FIN_H = 10.0, 50.0           # 60 mm overall; the narrower heatsink needs taller fins for the same thermal resistance (EST, see docs/MECHANICAL.md)
FIN_T, N_FIN = 2.0, 22
PAD_T = 0.25                         # insulating thermal pad under each row
TO_W, TO_L, TO_T = 15.9, 20.9, 5.0   # TO-247-4 body
PITCH = G.PITCH                       # device pitch along a row
ROW_Y = G.ROW_Y                       # body centre of each row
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
    groups = [(t, x, G.N_ST) for t, x in G.ST_X.items()] if row == "ST" else [(row + "A", G.X_A, G.N_GRP), (row + "B", G.X_B, G.N_GRP)]
    box(f"pad_{row}", "#e8a33d", 10, y - TO_L / 2 - 3, 0, HS_W - 20, TO_L + 6, PAD_T)
    for tag, x0, n in groups:
        for i in range(n):
            x = x0 + i * PITCH
            name = f"{tag}_{i+1}"
            devices.append((name, x, y))
            box(name, "#2b2b2b", x - TO_W / 2, y - TO_L / 2, PAD_T, TO_W, TO_L, TO_T)
            for k in range(4):       # leads rise from the +y edge of the body into the board
                box(f"{name}_lead{k+1}", "#c9a227", x - 4.6 + k * 2.54 + (0.9 if k else -0.9), y + TO_L / 2 + 3.0, PAD_T + 2.0, 1.2, 0.6, PCB_Z + PCB_T - 2.0)
    # one clamp bar per row, screwed down between devices
    box(f"clamp_{row}", "#6f7f93", 4, y - BAR_W / 2 - 2, PAD_T + TO_T, HS_W - 8, BAR_W, BAR_T)
    for x in G.CLAMP_X:
        holes.append((f"clamp_{row}", x, y - 2.0, "M4 x 8 deep"))
for x, y in G.STANDOFF:
    holes.append(("pcb_standoff", x, y, "M3 x 6 deep"))
    box("standoff", "#d9d9d9", x - 3, y - 3, 0, 6, 6, PCB_Z)

# board outline and tall parts come from the PCB generator when its output is present (kicad/pcb_main.py)
ENV = os.path.join(HERE, "..", "kicad", "sst10kva", "pcb_envelopes.csv")
PX0, PY0 = -(PCB_W - HS_W) / 2, -(PCB_L - HS_L) / 2
ZT = PCB_Z + PCB_T
top_parts = []
if os.path.exists(ENV):
    for row in csv.DictReader(open(ENV)):
        v = [float(row[k]) for k in ("x0_mm", "y0_mm", "dx_mm", "dy_mm", "height_mm")]
        if row["ref"] == "HOLE" or row["ref"].startswith("DEV_"):
            continue
        if row["ref"] == "BOARD":
            PX0, PY0, PCB_W, PCB_L = v[0], v[1], v[2], v[3]
        else:
            top_parts.append((row["ref"], v))
box("pcb", "#1f7a3a", PX0, PY0, PCB_Z, PCB_W, PCB_L, PCB_T)
for ref, v in top_parts:
    colour = "#3d6fb5" if ref.startswith("C") else "#444444"
    box(f"top_{ref}", colour, v[0], v[1], ZT, v[2], v[3], v[4])
# plug-in card: stands on edge in the gap between the two phases, component side facing phase A
box("card", "#1f7a3a", G.X_CARD - 4 - G.CARD_T / 2, G.CARD_U0, ZT + G.CARD_Z, G.CARD_T, G.CARD_L, G.CARD_H)
for dom, (y0, n) in G.SOCK.items():
    box(f"socket_{dom}", "#222222", G.X_CARD - 2.54 - 1.5, y0 - 1.3, ZT, 5.6, n * 2.54, G.CARD_Z)
for k in range(2):
    box(f"fan_{k+1}", "#30343a", HS_W / 2 - FAN + k * FAN, -FAN_T - 4, -BASE_T - FIN_H - 10, FAN, FAN_T, FAN)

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
        top = name == "pcb" or name.startswith(("top_", "card", "socket_"))
        if (top and not show_pcb) or name.startswith("fan"):
            continue
        for poly, shade in tiles(*b):
            polys.append(poly)
            cols.append(tuple(c * shade for c in to_rgb(colour)))
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=cols, linewidth=0.3))
    ax.set_xlim(-118, 262); ax.set_ylim(-105, 275); ax.set_zlim(-190, 190)
    ax.set_box_aspect((380, 380, 380))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title, fontsize=10)


fig = plt.figure(figsize=(15, 7), facecolor="white")
draw(fig.add_subplot(1, 2, 1, projection="3d"), False, 48, -60, "Devices clamped to the heatsink (board removed)")
draw(fig.add_subplot(1, 2, 2, projection="3d"), True, 30, -60, "Power board fitted over the leads, plug-in card standing between the phases")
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
    ax.text(PX0 + PCB_W + 6, y, labels[row], va="center", fontsize=8)
ax.text(G.X_A + 10, 5, "phase A", ha="center", fontsize=9); ax.text(G.X_B + 10, 5, "phase B", ha="center", fontsize=9)
ax.add_patch(plt.Rectangle((G.X_CARD - 4 - G.CARD_T / 2, G.CARD_U0), G.CARD_T, G.CARD_L, fc="#1f7a3a", ec="#1f7a3a"))
ax.text(G.X_CARD - 8, G.CARD_U0 + 20, "plug-in card (on edge)", rotation=90, fontsize=7, color="#1f7a3a", ha="right")
ax.annotate("", (0, -16), (HS_W, -16), arrowprops=dict(arrowstyle="<->")); ax.text(HS_W / 2, -19, f"heatsink {HS_W:.0f}", ha="center", va="top", fontsize=8)
ax.annotate("", (-16, 0), (-16, HS_L), arrowprops=dict(arrowstyle="<->")); ax.text(-19, HS_L / 2, f"heatsink {HS_L:.0f} (fin and airflow direction)", ha="right", va="center", rotation=90, fontsize=8)
ax.text(PX0 + 3, PY0 + PCB_L - 3, f"PCB {PCB_W:.0f} x {PCB_L:.0f} x {PCB_T:.1f}", va="top", fontsize=8, color="#1f7a3a")
ax.text(0, HS_L + 14, "x = M4 clamp-bar screw    + = M3 board standoff    dots = device leads (rise into the board)    dimensions in mm", fontsize=8)
ax.set_xlim(PX0 - 30, PX0 + PCB_W + 150); ax.set_ylim(PY0 - 10, PY0 + PCB_L + 25); ax.set_aspect("equal"); ax.axis("off")
fig.savefig(os.path.join(DOCS, "img", "mech_layout.png"), dpi=160, facecolor="white", bbox_inches="tight")
print(f"{len(devices)} devices, {len(holes)} tapped holes, {len(boxes)} solids")
