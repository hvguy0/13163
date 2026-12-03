#!/usr/bin/env python3
"""Power board:  python3 pcb_main.py   ->  sst10kva/sst10kva.kicad_pcb   (run build.py and pcb_footprints.py first)

Carries the 60 TO-247 devices (bodies clamped to the heatsink under the board), their gate and Kelvin resistors, DESAT diodes, the port filters,
STATCOM DC link, protection, sensing front ends and the sockets for the plug-in card.  The only SELV copper on this board is a fenced island
around the card's SELV socket; every part that bridges SELV and the power circuit sits across the barrier that surrounds the island.
"""
import os

from pcb_geom import *

WHICH, N_CU, THICK, FX0, FY1 = "MAIN", 6, 2.0, -30.0, 400.0
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pcb_lib.py")).read())

# ---------------------------------------------------------------- heatsink reference, clamp-screw access holes, standoffs
line(pcbnew.Dwgs_User, [(0, 0), (HS_W, 0), (HS_W, HS_L), (0, HS_L), (0, 0)], 0.2)
text(pcbnew.Dwgs_User, 2, HS_L + 1, f"heatsink {HS_W:.0f} x {HS_L:.0f} below board", 1.5)
for row, y in ROW_Y.items():
    for x in CLAMP_X:
        hole(x, y - 2.0, 6.5, "H_CLAMP")
    line(pcbnew.Dwgs_User, [(4, y - 7), (296, y - 7), (296, y + 3), (4, y + 3), (4, y - 7)], 0.1)
for x, y in STANDOFF:
    hole(x, y, 3.2, "H_M3")

# ---------------------------------------------------------------- power devices: leads rise into the board, gate and Kelvin resistors beside them
groups = {}                                # tag -> (x_first, n, row_y)
for row, y in ROW_Y.items():
    for tag, x0, n in ([(t, x, 3) for t, x in ST_X.items()] if row == "ST" else [(row + "A", X_A, 6), (row + "B", X_B, 6)]):
        groups[tag] = (x0, n, y)
fet_of = {}
for ref, pads in netof.items():
    if by_ref[ref]["footprint"].endswith("TO-247-4_Vertical"):
        m = re.match(r"G_(Q\w+?)_(\d+)$", pads["4"])
        fet_of[(m.group(1), int(m.group(2)))] = ref
dev_xy = {}
for (tag, i), ref in sorted(fet_of.items()):
    x0, n, y = groups[tag]
    x, yl = x0 + (i - 1) * PITCH, y + LEAD
    dev_xy[ref] = (x, y)
    put_at(ref, x + 5.08, yl, rot=180.0)
    obstacles[-1] = (obstacles[-1][0] - 0.6, obstacles[-1][1] - 1.2, obstacles[-1][2] + 0.6, obstacles[-1][3] + 1.2)
    block_both(obstacles[-1])
    line(pcbnew.Dwgs_User, [(x - 7.95, y - 10.45), (x + 7.95, y - 10.45), (x + 7.95, y + 10.45), (x - 7.95, y + 10.45), (x - 7.95, y - 10.45)], 0.1)
    rg = next(r for r in members[f"G_{tag}_{i}"] if r != ref)
    rk = next(r for r in members[f"KS_{tag}_{i}"] if r != ref)
    put_at(rg, x - 5.08, yl + 3.6, rot=90.0, centre=True)
    put_at(rk, x - 2.3, yl + 3.6, rot=90.0, centre=True)

# ---------------------------------------------------------------- sockets for the card, down the gap between the phases
for name, (y0, rows) in SOCK.items():
    put_at(CONNECTORS[name][0], X_CARD, y0 + (rows - 1) * 2.54)       # pin 1 at the highest y, even row at X_CARD - 2.54
obstacles.append((pcbnew.ToMM(K(X_CARD - 7.0, 0).x), pcbnew.ToMM(K(0, CARD_U0 + CARD_L).y), pcbnew.ToMM(K(X_CARD + 3.0, 0).x), pcbnew.ToMM(K(0, HS_L + 0.5).y)))   # tall parts stay clear of the card
for net, (x, y) in SWN_TERM.items():
    put_at(next(r for r in members[net] if by_ref[r]["footprint"] == "SST:Term_M6"), x, y)

# ---------------------------------------------------------------- SELV island with its barrier; isolating parts sit across the barrier
IX0, IY0, IX1, IY1 = ISLAND
todo = [r for r in by_ref if r not in placed]
bridging = [r for r in todo if "SELV" in groups_of(r) and len(groups_of(r)) > 1]
net_has = lambda r, *ns: bool(set(netof[r].values()) & set(ns))
sensor = lambda r: by_ref[r]["footprint"].startswith("Sensor")
left = [r for r in bridging if sensor(r) and net_has(r, "HV_CM", "ST_K")]
right = [r for r in bridging if (sensor(r) and net_has(r, "IL_SA")) or by_ref[r]["footprint"].startswith("Converter_ACDC")]
last = [r for r in bridging if sensor(r) and net_has(r, "IL_SB")]
top = sorted((r for r in bridging if r not in left + right + last), key=lambda r: (not by_ref[r]["footprint"].startswith("SST:Relay"), by_ref[r]["footprint"], refnum(r))) + last
barrier("v", +1, IX0 - RING / 2, IY0, IY1, [(r, None) for r in left], width=RING)
barrier("v", -1, IX1 + RING / 2, IY0, IY1, [(r, None) for r in right], width=RING)
barrier("h", -1, IY1 + RING / 2, IX0 - RING, IX1 + RING, [(r, None) for r in top], width=RING)
rule_area(IX0 - RING, IY0 - RING, IX1 + RING, IY0)
for o in ((IX0 - RING, IY0 - RING, IX0, IY1 + RING), (IX1, IY0 - RING, IX1 + RING, IY1 + RING), (IX0 - RING, IY1, IX1 + RING, IY1 + RING), (IX0 - RING, IY0 - RING, IX1 + RING, IY0)):
    a, b = K(o[0], o[3]), K(o[2], o[1])
    obstacles.append((pcbnew.ToMM(a.x), pcbnew.ToMM(a.y), pcbnew.ToMM(b.x), pcbnew.ToMM(b.y)))
    block_both(obstacles[-1])
# the island interior is reserved for SELV parts
a, b = K(IX0, IY1), K(IX1, IY0)
RESERVED = (pcbnew.ToMM(a.x), pcbnew.ToMM(a.y), pcbnew.ToMM(b.x), pcbnew.ToMM(b.y))
print("across the barrier:", " ".join(left + right + top))

# ---------------------------------------------------------------- clusters
TAG = re.compile(r"_(Q[1-4][AB]|Q[A-D])(?:_|$)")
cluster = collections.defaultdict(list)
for ref in [r for r in by_ref if r not in placed]:
    p = by_ref[ref]
    sheet, ns, gs = p["sheet"], set(netof[ref].values()), groups_of(ref)
    tags = collections.Counter(m.group(1) for n in ns for m in [TAG.search(n)] if m and iso_group(n) != "SELV")
    if gs == {"SELV"}:
        cluster["selv"].append(ref)
    elif tags:
        cluster["cell_" + tags.most_common(1)[0][0]].append(ref)
    elif sheet == "03_control":
        cluster["sense"].append(ref)
    elif sheet == "02_statcom":
        cluster["hv" if ns & {"ST_F", "ST_K", "ST_H", "ST_DAMP"} else "st"].append(ref)
    elif sheet == "01_main_chopper":
        cluster["lv" if ns & {"VLV", "LV_CM", "N_LV", "LV_L", "DIS_LV", "IL_SA", "IL_SB"} else "hv"].append(ref)
    else:
        cluster["prot"].append(ref)

YL = {r: y + LEAD for r, y in ROW_Y.items()}
# DESAT diodes and NTC of each switch position: on the top side over its own row of bodies
for tag, (x0, n, y) in groups.items():
    refs = cluster.pop("cell_" + tag)
    pack(refs, x0 - 8.0, y - 8.5, x0 + (n - 1) * PITCH + 8.0, y + 10.0, first="bottom", groups=[refs], wy=3.0)
# high-voltage side of the isolation amplifiers: beside the barrier, just outside the island
pack(cluster.pop("sense"), IX0 - RING, IY1 + RING + 0.5, IX1 + RING, 12.5, first="top", wy=4.0)
hv, lv, st, prot, selv = (cluster.pop(k) for k in ("hv", "lv", "st", "prot", "selv"))
gs = sorted(subclusters(sorted(selv, key=lambda r: -area(r))), key=lambda g: -max(area(r) for r in g))
assert not pack(selv, IX0 + 0.5, IY0 + 0.5, IX1 - 0.5, IY1 - 0.5, first="top", groups=gs)
obstacles.append(RESERVED)
assert not cluster, list(cluster)
BX0, BX1 = -6.0, HS_W + 6.0
XM = X_CARD - 4.0
pack(hv, BX0 + 1.5, -200, XM, 12.5, first="top", side="left", wy=6.0)
pack(lv, XM, -200, BX1 - 1.5, 12.5, first="top", side="right", wy=6.0)
pack(prot, XM, -200, BX1 - 1.5, 12.5, first="top", side="right", wy=6.0)
pack(st, BX0 + 1.5, HS_L + 1.0, BX1 - 1.5, HS_L + 200, first="bottom", side="left", wy=8.0)
BY0 = min(FRAME_K(0, extent(hv + lv + prot)[3])[1], IY0 - RING) - 1.5
BY1 = max(FRAME_K(0, extent(st)[1])[1], CARD_U0 + CARD_L) + 1.5

# ---------------------------------------------------------------- fences: the signal nets of one gate-drive domain cannot leave its own area
XL0, XL1, XR0, XR1 = X_CARD - 12.0, X_CARD - 9.0, X_CARD + 5.5, X_CARD + 8.5     # walls of the centre channel
SEP = {"SA|PA": (YL["Q2"] + 7.3, YL["Q2"] + 10.3), "PA|ST": (YL["Q4"] + 7.3, YL["Q4"] + 10.3)}
for y0, y1 in SEP.values():
    rule_area(0.0, y0, HS_W, y1, "fence")
opens_left, opens_right = ("SA", "PA", "C"), ("SB", "PB", "D")
FENCE_TOP = YL["ST"] + 6.8                                     # above this, beside the heatsink edge, runs the corridor of domain E
for wall, x0, x1, opens in (("L", XL0, XL1, opens_left), ("R", XR0, XR1, opens_right)):
    y = 13.0
    for name in opens:
        s0, rows = SOCK[name]
        rule_area(x0, y, x1, s0 - 2.0, "fence")
        y = s0 + (rows - 1) * 2.54 + 2.0
    rule_area(x0, y, x1, FENCE_TOP + 3.0, "fence")
for name in opens_left + opens_right:                          # caps across the channel below and above each socket
    s0, rows = SOCK[name]
    rule_area(XL0, s0 - 5.0, XR1, s0 - 2.0, "fence")
    rule_area(XL0, s0 + (rows - 1) * 2.54 + 2.0, XR1, s0 + (rows - 1) * 2.54 + 5.0, "fence")
xq = lambda t, k: ST_X[t] + k * PITCH
xa, xb = (xq("QB", 2) + xq("QA", 0)) / 2, (xq("QC", 2) + xq("QD", 0)) / 2
rule_area(xa - 1.5, SEP["PA|ST"][1], xa + 1.5, FENCE_TOP + 3.0, "fence")      # QB | QA
rule_area(xb - 1.5, SEP["PA|ST"][1], xb + 1.5, FENCE_TOP + 3.0, "fence")      # QC | QD
rule_area(xa - 1.5, FENCE_TOP, XL1, FENCE_TOP + 3.0, "fence")
rule_area(XR0, FENCE_TOP, xb + 1.5, FENCE_TOP + 3.0, "fence")

# ---------------------------------------------------------------- remaining support holes, terminal labels
extra_holes = []
for tx, ty in ((BX0 + 5, BY0 + 5), (BX1 - 5, BY0 + 5), (BX1 - 5, BY1 - 5), (BX0 + 5, BY1 - 5), (IX0 - 20, BY0 + 5), (IX1 + 20, BY0 + 5), (100.0, BY1 - 5), (220.0, BY1 - 5)):
    a, b = K(BX0 + 1, BY1 - 1), K(BX1 - 1, BY0 + 1)
    gx0, gy0, gx1, gy1 = (int(round(pcbnew.ToMM(v) / CELL)) for v in (a.x, a.y, b.x, b.y))
    n = int(7.0 / CELL)
    sub = occ[gy0:gy1, gx0:gx1]
    ii = np.zeros((sub.shape[0] + 1, sub.shape[1] + 1), dtype=np.int32)
    ii[1:, 1:] = np.cumsum(np.cumsum(sub, axis=0), axis=1)
    ys, xs = np.nonzero((ii[n:, n:] - ii[:-n, n:] - ii[n:, :-n] + ii[:-n, :-n]) == 0)
    t = K(tx, ty)
    k = int(np.argmin(np.abs((gx0 + xs + n / 2) * CELL - pcbnew.ToMM(t.x)) + np.abs((gy0 + ys + n / 2) * CELL - pcbnew.ToMM(t.y))))
    hx, hy = (float(v) for v in FRAME_K((gx0 + xs[k] + n / 2) * CELL, (gy0 + ys[k] + n / 2) * CELL))
    hole(hx, hy, 3.2, "H_M3")
    extra_holes.append((round(hx, 1), round(hy, 1)))
for ref in placed:
    if by_ref[ref]["footprint"] == "SST:Term_M6":
        b = bbox(placed[ref])
        cx, cy = FRAME_K((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        text(pcbnew.F_SilkS, cx - 7, cy + 9.6, netof[ref]["1"], 1.1)
text(pcbnew.F_SilkS, IX0 + 2, IY1 - 3, "SELV ISLAND", 1.5)

# ---------------------------------------------------------------- power planes (none enters the island or its barrier)
XA0, XA1, XB0, XB1 = X_A - 10.0, X_A + 5 * PITCH + 10.0, X_B - 10.0, X_B + 5 * PITCH + 10.0
for ph, x0, x1 in (("A", XA0, XA1), ("B", XB0, XB1)):
    zone(f"SRC_S{ph}", "In2", x0, YL["Q1"] - 4, x1, YL["Q2"] + 4)
    zone(f"SRC_P{ph}", "In2", x0, YL["Q3"] - 4, x1, YL["Q4"] + 4)
zone("SWN_A", "In3", BX0 + 1, YL["Q2"] - 4, XA1, YL["Q3"] + 4)
zone("SWN_B", "In3", XB0, YL["Q2"] - 4, BX1 - 1, YL["Q3"] + 4)
HVX1, LVX0 = IX0 - RING - 1.0, IX1 + RING + 1.0
for layer in ("In3", "In4"):
    zone("VHV", layer, BX0 + 1, BY0 + 1, HVX1, YL["Q1"] + 4)
    zone("VHV", layer, BX0 + 1, IY1 + RING + 1.0, BX1 - 1, YL["Q1"] + 4)
    zone("VHV", layer, BX0 + 1, BY0 + 1, XM - 1.0, IY0 - RING - 1.0)
zone("VLV", "In2", LVX0, BY0 + 1, BX1 - 1, 12.0)
zone("VLV", "In2", XM + 1.0, BY0 + 1, BX1 - 1, IY0 - RING - 1.0)
zone("VLV", "In2", X_CARD + 10.0, IY1 + RING + 1.0, BX1 - 1, 12.0)
zone("N", "B", BX0 + 1, BY0 + 1, HVX1, 0.0)
zone("N", "B", LVX0, BY0 + 1, BX1 - 1, 0.0)
zone("N", "B", BX0 + 1, BY0 + 1, BX1 - 1, IY0 - RING - 1.0)
zone("N", "B", BX0 + 1, IY1 + RING + 1.0, BX1 - 1, YL["Q4"] + 4)
zone("N", "In4", XA0, YL["Q1"] + 8, XB1, YL["Q4"] + 4)
zone("N", "B", XB0, YL["Q4"] + 4, XB1, YL["ST"] + 4)
zone("ST_A", "In2", ST_X["QB"] - 10, YL["ST"] - 4, ST_X["QA"] + 2 * PITCH + 10, YL["ST"] + 4)
zone("DCP", "In3", BX0 + 1, YL["ST"] - 4, BX1 - 1, BY1 - 1)
zone("DCN", "In4", BX0 + 1, YL["ST"] - 4, BX1 - 1, BY1 - 1)
zone("DGND", "In1", IX0 + 0.5, IY0 + 0.5, IX1 - 0.5, IY1 - 0.5, clearance=0.3)
for k, net in enumerate(("HV_CM", "IL_SA", "IL_SB", "ST_F", "ST_K", "ST_H", "ST_A", "LV_CM")):
    pts = [FRAME_K(pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)) for fp in placed.values() for pad in fp.Pads() if pad.GetNetname() == net]
    if len(pts) > 1:
        xs_, ys_ = [p_[0] for p_ in pts], [p_[1] for p_ in pts]
        zone(net, "In1", max(BX0 + 1, min(xs_) - 6), max(BY0 + 1, min(ys_) - 6), min(BX1 - 1, max(xs_) + 6), min(BY1 - 1, max(ys_) + 6), prio=k + 1)

json.dump(RULE_AREAS, open(os.path.join(PRJ, "main_rule_areas.json"), "w"))
b2 = finish(os.path.join(PRJ, "sst10kva.kicad_pcb"), "SST10KVA rev G  POWER BOARD  FIRST-PASS LAYOUT - NOT FOR FABRICATION", BX0, BY0, BX1, BY1)
# envelopes for the mechanical model
TALL = (("C_Film", 56.0), ("C_Rect", 30.0), ("IRM-20", 24.0), ("Allegro_CB", 15.0), ("Relay_4T", 30.0), ("CP_Radial", 16.0), ("PinSocket", 8.5), ("TO-247-3", 22.0))
with open(os.path.join(PRJ, "pcb_envelopes.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ref", "x0_mm", "y0_mm", "dx_mm", "dy_mm", "height_mm"])
    w.writerow(["BOARD", round(BX0, 2), round(BY0, 2), round(BX1 - BX0, 2), round(BY1 - BY0, 2), 2.0])
    for hx, hy in extra_holes:
        w.writerow(["HOLE", hx, hy, 0, 0, 0])
    for fp in b2.GetFootprints():
        for key, hgt in TALL:
            if key in fp.GetFPID().GetUniStringLibItemName():
                b = bbox(fp)
                w.writerow([fp.GetReference(), round(b[0] - OFFX + FX0, 2), round(FY1 - (b[3] - OFFY), 2), round(b[2] - b[0], 2), round(b[3] - b[1], 2), hgt])
    for (tag, i), ref in sorted(fet_of.items()):
        w.writerow([f"DEV_{tag}_{i}", dev_xy[ref][0], dev_xy[ref][1], 0, 0, 0])
