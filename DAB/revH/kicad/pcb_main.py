#!/usr/bin/env python3
"""Power board:  python3 pcb_main.py   ->  sst10kva/sst10kva.kicad_pcb   (run build.py and pcb_footprints.py first)

Revision H.  Carries the 20 TO-247 devices (bodies clamped to the heatsink under the board), each with its own turn-on, turn-off, pull-down and Kelvin resistor, DESAT diodes, the port filters,
STATCOM DC link, protection, sensing front ends and the sockets for the plug-in card.  The only SELV copper on this board is a fenced island
around the card's SELV socket; every part that bridges SELV and the power circuit sits across the barrier that surrounds the island.
"""
import os

from pcb_geom import *

WHICH, N_CU, THICK, FX0, FY1 = "MAIN", 6, 2.0, -100.0, 400.0
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pcb_lib.py")).read())

# ---------------------------------------------------------------- heatsink reference, clamp-screw access holes, standoffs
line(pcbnew.Dwgs_User, [(0, 0), (HS_W, 0), (HS_W, HS_L), (0, HS_L), (0, 0)], 0.2)
text(pcbnew.Dwgs_User, 2, HS_L + 1, f"heatsink {HS_W:.0f} x {HS_L:.0f} below board", 1.5)
for row, y in ROW_Y.items():
    for x in CLAMP_X:
        hole(x, y - 2.0, 6.5, "H_CLAMP")
    line(pcbnew.Dwgs_User, [(4, y - 7), (HS_W - 4, y - 7), (HS_W - 4, y + 3), (4, y + 3), (4, y - 7)], 0.1)
for x, y in STANDOFF:
    hole(x, y, 3.2, "H_M3")

# ---------------------------------------------------------------- power devices: leads rise into the board, gate and Kelvin resistors beside them
groups = {}                                # tag -> (x_first, n, row_y)
for row, y in ROW_Y.items():
    for tag, x0, n in ([(t, x, N_ST) for t, x in ST_X.items()] if row == "ST" else [(row + "A", X_A, N_GRP), (row + "B", X_B, N_GRP)]):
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
    on_net = lambda r, pre: any(n.startswith(pre) for n in netof[r].values())
    gm = [r for r in members[f"G_{tag}_{i}"] if r != ref]
    ron, rof = next(r for r in gm if on_net(r, "GON_")), next(r for r in gm if on_net(r, "GOFF_"))
    rgs = next(r for r in gm if r not in (ron, rof))
    rk = next(r for r in members[f"KS_{tag}_{i}"] if r != ref)
    for r_, dx_ in ((ron, -8.3), (rof, -5.08), (rk, -1.9)):       # side by side just beyond the leads; the device-side pad faces its lead
        put_at(r_, x + dx_, yl + 4.2, rot=90.0, centre=True)
        near = min(placed[r_].Pads(), key=lambda p_: abs(FRAME_K(0, pcbnew.ToMM(p_.GetPosition().y))[1] - yl))
        if not near.GetNetname().startswith(("G_", "KS_")):
            placed[r_].SetOrientationDegrees(270.0)
    put_at(rgs, x - 9.6, yl - 3.4, rot=90.0, centre=True)         # pull-down on the body side of the leads, clear of the bus pads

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
BX0, BX1 = -COL_W, HS_W + COL_W
XM = X_CARD - 4.0
WL, WR = -2.0, HS_W + 2.0                                      # inner edges of the two wings
# DESAT zener and diodes, gate clamp and NTC of each switch position: on the top side over its own row of bodies
for tag, (x0, n, y) in groups.items():
    refs = cluster.pop("cell_" + tag)
    pack(refs, x0 - 9.5, y - 8.5, x0 + (n - 1) * PITCH + 9.5, y + 10.0, first="bottom", groups=[refs], wy=3.0)
# high-voltage side of the isolation amplifiers: beside the barrier, just outside the island
left_over = pack(cluster.pop("sense"), IX0 - RING, IY1 + RING + 0.5, IX1 + RING, 12.5, first="top", wy=4.0)
hv, lv, st, prot, selv = (cluster.pop(k) for k in ("hv", "lv", "st", "prot", "selv"))
gs = sorted(subclusters(sorted(selv, key=lambda r: -area(r))), key=lambda g: -max(area(r) for r in g))
assert not pack(selv, IX0 + 0.5, IY0 + 0.5, IX1 - 0.5, IY1 - 0.5, first="top", groups=gs)
obstacles.append(RESERVED)
assert not cluster, list(cluster)
print("cluster areas cm2:", {k: round(sum(area(r) for r in v) / 100) for k, v in (("hv", hv), ("lv", lv), ("st", st), ("prot", prot), ("sense left over", left_over))})
YW0, YW1 = IY0 - RING, YL["ST"] - 6.0                          # the wings are filled between these; STATCOM parts go above
over = pack(left_over + hv, BX0 + 1.5, YW0, WL, YW1, first="top", side="right", wy=6.0, quiet=True)
over += pack(lv, WR, YW0, BX1 - 1.5, YW1, first="top", side="left", wy=6.0, quiet=True)
over = pack(over + prot, WR, YW0, BX1 - 1.5, YW1, first="bottom", side="left", wy=6.0, quiet=True)
over = pack(over, BX0 + 1.5, YW0, WL, YW1, first="bottom", side="right", wy=6.0, quiet=True)
over = pack(over, BX0 + 1.5, YW0 - 200, BX1 - 1.5, YW0 - 1.0, first="top", side="left", wy=6.0)
assert not over, over
pack(st, BX0 + 1.5, HS_L + 1.0, BX1 - 1.5, HS_L + 200, first="bottom", side="left", wy=8.0, quiet=True)
left_st = [r for r in st if r not in placed]
assert not left_st, left_st
BY0 = min(FRAME_K(0, extent(hv + lv + prot)[3])[1], IY0 - RING) - 1.5
BY1 = max(FRAME_K(0, extent(st)[1])[1], CARD_U0 + CARD_L) + 1.5

# ---------------------------------------------------------------- fences: the signal nets of one gate-drive domain cannot leave its own area
XL0, XL1, XR0, XR1 = X_CARD - 12.0, X_CARD - 9.0, X_CARD + 5.5, X_CARD + 8.5     # walls of the centre channel
SEP = {"SA|PA": (YL["Q2"] + 9.3, YL["Q2"] + 12.3), "PA|ST": (YL["Q4"] + 9.3, YL["Q4"] + 12.3)}
for y0, y1 in SEP.values():
    rule_area(WL, y0, WR, y1, "fence")
opens_left, opens_right = ("SA", "PA", "C"), ("SB", "PB", "D")
FENCE_TOP = YL["ST"] + 9.5                                     # above this runs the corridor of domain E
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
xa, xb = (ST_X["QB"] + ST_X["QA"]) / 2 - 3.0, (ST_X["QC"] + ST_X["QD"]) / 2 - 3.0
rule_area(xa - 1.5, SEP["PA|ST"][1], xa + 1.5, FENCE_TOP + 3.0, "fence")      # QB | QA
rule_area(xb - 1.5, SEP["PA|ST"][1], xb + 1.5, FENCE_TOP + 3.0, "fence")      # QC | QD
rule_area(xa - 1.5, FENCE_TOP, XL1, FENCE_TOP + 3.0, "fence")
rule_area(XR0, FENCE_TOP, xb + 1.5, FENCE_TOP + 3.0, "fence")
# side walls: gate-drive tracks stay over the heatsink and out of the wings
rule_area(WL, 13.0, WL + 1.5, YL["Q4"] + 12.3, "fence")
rule_area(WR - 1.5, 13.0, WR, YL["Q4"] + 12.3, "fence")
rule_area(WL, 11.5, XL1, 13.0, "fence")
rule_area(XR0, 11.5, WR, 13.0, "fence")

# ---------------------------------------------------------------- remaining support holes, terminal labels
extra_holes = []
for tx, ty in ((BX0 + 5, BY0 + 5), (BX1 - 5, BY0 + 5), (BX1 - 5, BY1 - 5), (BX0 + 5, BY1 - 5), (X_CARD - 12, BY0 + 5), (WL - 4, 100.0), (WR + 4, 100.0), (X_CARD - 14, BY1 - 5)):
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
XA0, XA1, XB0, XB1 = X_A - 10.0, X_A + (N_GRP - 1) * PITCH + 10.0, X_B - 10.0, X_B + (N_GRP - 1) * PITCH + 10.0
for ph, x0, x1 in (("A", XA0, XA1), ("B", XB0, XB1)):
    zone(f"SRC_S{ph}", "In2", x0, YL["Q1"] - 4, x1, YL["Q2"] + 4)
    zone(f"SRC_P{ph}", "In2", x0, YL["Q3"] - 4, x1, YL["Q4"] + 4)
zone("SWN_A", "In3", 1.0, YL["Q2"] - 4, XA1, YL["Q3"] + 4)
zone("SWN_B", "In3", XB0, YL["Q2"] - 4, HS_W - 1.0, YL["Q3"] + 4)
ISL = (IX0 - RING - 1.0, IY0 - RING - 1.0, IX1 + RING + 1.0, IY1 + RING + 1.0)       # island with its barrier and 1 mm more


def around_island(net, layer, x0, y0, x1, y1):
    """Plane over a rectangle, leaving out the island."""
    zone(net, layer, x0, y0, min(x1, ISL[0]), y1)
    zone(net, layer, max(x0, ISL[2]), y0, x1, y1)
    zone(net, layer, x0, y0, x1, min(y1, ISL[1]))
    zone(net, layer, x0, max(y0, ISL[3]), x1, y1)


# VHV: left wing and the strip under the Q1 rows, on two layers.  VLV: right wing.  N: bottom layer under everything up to the Q4 rows.
for layer in ("In3", "In4"):
    around_island("VHV", layer, BX0 + 1, BY0 + 1, XM - 1.0, YL["Q1"] + 4)
    zone("VHV", layer, XM - 1.0, ISL[3], HS_W - 1.0, YL["Q1"] + 4)
    zone("VHV", layer, BX0 + 1, YL["Q1"] + 4, WL - 1.0, YW1)
around_island("VLV", "In2", XM + 1.0, BY0 + 1, BX1 - 1, 12.0)
zone("VLV", "In2", WR + 1.0, 12.0, BX1 - 1, YW1)
around_island("N", "B", BX0 + 1, BY0 + 1, BX1 - 1, YL["Q4"] + 4)
zone("N", "In4", XA0, YL["Q1"] + 8, XB1, YL["Q4"] + 4)
zone("N", "B", ST_X["QC"] - 10, YL["Q4"] + 4, ST_X["QD"] + 10, YL["ST"] + 4)
zone("ST_A", "In2", ST_X["QB"] - 10, YL["ST"] - 4, ST_X["QA"] + 10, YL["ST"] + 4)
zone("DCP", "In3", BX0 + 1, YL["ST"] - 4, BX1 - 1, BY1 - 1)
zone("DCN", "In4", BX0 + 1, YL["ST"] - 4, BX1 - 1, BY1 - 1)
zone("DGND", "In1", IX0 + 0.5, IY0 + 0.5, IX1 - 0.5, IY1 - 0.5, clearance=0.3)
for k, net in enumerate(("HV_CM", "IL_SA", "IL_SB", "ST_F", "ST_K", "ST_H", "ST_A", "LV_CM")):
    pts = [FRAME_K(pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)) for fp in placed.values() for pad in fp.Pads() if pad.GetNetname() == net]
    if len(pts) > 1:
        xs_, ys_ = [p_[0] for p_ in pts], [p_[1] for p_ in pts]
        zone(net, "In1", max(BX0 + 1, min(xs_) - 6), max(BY0 + 1, min(ys_) - 6), min(BX1 - 1, max(xs_) + 6), min(BY1 - 1, max(ys_) + 6), prio=k + 1)

json.dump(RULE_AREAS, open(os.path.join(PRJ, "main_rule_areas.json"), "w"))
b2 = finish(os.path.join(PRJ, "sst10kva.kicad_pcb"), "SST10KVA rev H  POWER BOARD  FIRST-PASS LAYOUT - NOT FOR FABRICATION", BX0, BY0, BX1, BY1)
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
