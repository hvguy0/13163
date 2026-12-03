#!/usr/bin/env python3
"""First-pass PCB for the 10 kVA interleaved block:  python3 pcb_build.py   (needs KiCad 7's pcbnew module and footprint libraries)

Reads sst10kva/bom.csv and nets.txt (written by build.py), writes sst10kva/sst10kva.kicad_pcb:
board outline and holes matched to the heatsink model (tools/mech_model.py), all footprints placed, nets assigned, power planes poured.
Signal routing is done afterwards (pcb_route.py).  Coordinates below are "mechanical": origin at the heatsink corner, x right, y up, top view.
"""
import collections
import csv
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "sst10kva")
FPLIB = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM

# ---------------------------------------------------------------- geometry shared with tools/mech_model.py
HS_W, HS_L = 300.0, 250.0
PITCH = 22.0
ROW_Y = {"Q1": 28.0, "Q2": 70.0, "Q3": 112.0, "Q4": 154.0, "ST": 210.0}
X_A, X_B, X_ST = 26.0, 186.0, 29.0
LEAD = 20.9 / 2 + 3.3                      # lead row is this far beyond the body centre
CLAMP_X = (9.0, 150.0, 291.0)
STANDOFF = [(x, y) for x in (8.0, 292.0) for y in (8.0, 91.0, 182.0, 242.0)] + [(150.0, 49.0), (150.0, 133.0), (150.0, 182.0)]
BX0, BX1, BY0, BY1 = -14.0, 396.0, -60.0, 340.0   # board outline
OFFX, OFFY = 30.0, 30.0


def K(x, y):
    """Mechanical (x right, y up) to KiCad (y down) coordinates."""
    return pcbnew.VECTOR2I(MM(OFFX + x - BX0), MM(OFFY + BY1 - y))


# ---------------------------------------------------------------- inputs
parts = [p for p in csv.DictReader(open(os.path.join(PRJ, "bom.csv"))) if p["footprint"]]
netof = collections.defaultdict(dict)     # ref -> pad -> net
members = collections.defaultdict(list)   # net -> refs
for line in open(os.path.join(PRJ, "nets.txt")):
    name, nodes = line.rstrip("\n").split(": ", 1)
    for node in nodes.split():
        ref, pad = node.rsplit(".", 1)
        netof[ref][pad] = name
        members[name].append(ref)
by_ref = {p["reference"]: p for p in parts}
refnum = lambda r: int(re.search(r"(\d+)$", r).group(1))
prefix = lambda r: re.sub(r"\d+$", "", r)

board = pcbnew.BOARD()
board.SetCopperLayerCount(6)
ds = board.GetDesignSettings()
ds.SetBoardThickness(MM(2.0))
ds.m_TrackMinWidth = MM(0.15)
ds.m_MinClearance = MM(0.15)
ds.m_ViasMinSize = MM(0.5)
ds.m_MinThroughDrill = MM(0.3)
ds.m_CopperEdgeClearance = MM(0.5)
LAYER = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "In3": pcbnew.In3_Cu, "In4": pcbnew.In4_Cu, "B": pcbnew.B_Cu}
for name, lid in (("L1_top_signal", pcbnew.F_Cu), ("L2_reference", pcbnew.In1_Cu), ("L3_power", pcbnew.In2_Cu), ("L4_power", pcbnew.In3_Cu),
                  ("L5_power", pcbnew.In4_Cu), ("L6_bottom_power", pcbnew.B_Cu)):
    board.SetLayerName(lid, name)

nets = {}
for name in sorted(members):
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni

_cache = {}


def load(fpname):
    lib, name = fpname.split(":")
    path = os.path.join(PRJ, "sst.pretty") if lib == "SST" else os.path.join(FPLIB, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


placed = {}          # ref -> footprint
obstacles = []       # (x0, y0, x1, y1) in KiCad mm, absolute


def bbox(fp):
    b = fp.GetBoundingBox(False, False)
    return pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())


def add(ref, rot=0.0):
    p = by_ref[ref]
    fp = load(p["footprint"])
    fp.SetReference(ref)
    fp.SetValue(p["value"][:40])
    fp.Value().SetVisible(False)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.7), MM(0.7)))
    fp.Reference().SetTextThickness(MM(0.1))
    for pad in fp.Pads():
        n = netof[ref].get(pad.GetNumber())
        if n:
            pad.SetNet(nets[n])
    board.Add(fp)
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    if rot:
        fp.SetOrientationDegrees(rot)
    placed[ref] = fp
    return fp


def put_at(ref, x, y, rot=0.0, block=True, centre=False):
    """Place by footprint origin (or by bounding-box centre) at mechanical x, y."""
    fp = add(ref, rot)
    pos = K(x, y)
    if centre:
        b = bbox(fp)
        pos = pcbnew.VECTOR2I(pos.x - MM((b[0] + b[2]) / 2), pos.y - MM((b[1] + b[3]) / 2))
    fp.SetPosition(pos)
    if block:
        b = bbox(fp)
        obstacles.append((b[0] - 0.3, b[1] - 0.3, b[2] + 0.3, b[3] + 0.3))
    return fp


def keepout(x, y, r):
    k = K(x, y)
    obstacles.append((pcbnew.ToMM(k.x) - r, pcbnew.ToMM(k.y) - r, pcbnew.ToMM(k.x) + r, pcbnew.ToMM(k.y) + r))


def pack(refs, x0, y0, x1, y1, gap=0.7, rots=None, from_bottom=False):
    """Shelf-pack footprints into a mechanical rectangle, top-left first, stepping round obstacles."""
    a, b = K(x0, y1), K(x1, y0)
    rx0, ry0, rx1, ry1 = pcbnew.ToMM(a.x), pcbnew.ToMM(a.y), pcbnew.ToMM(b.x), pcbnew.ToMM(b.y)
    cx, cy, shelf = rx0, ry0, 0.0
    overflow = []
    for ref in refs:
        fp = add(ref, (rots or {}).get(ref, 0.0))
        bx0, by0, bx1, by1 = bbox(fp)
        w, h = bx1 - bx0, by1 - by0
        tries = 0
        while True:
            tries += 1
            if cx + w > rx1:
                cx, cy, shelf = rx0, cy + shelf + gap, 0.0
            if cy + h > ry1 or tries > 4000:
                overflow.append(ref)
                break
            py = ry1 - (cy - ry0) - h if from_bottom else cy      # from_bottom: first shelf at the low-y (mechanical) edge
            hit = [o for o in obstacles if cx < o[2] and cx + w > o[0] and py < o[3] and py + h > o[1]]
            if not hit:
                break
            cx = max(o[2] for o in hit) + gap
        py = ry1 - (cy - ry0) - h if from_bottom else cy
        fp.SetPosition(pcbnew.VECTOR2I(MM(cx - bx0), MM(py - by0)))
        obstacles.append((cx - 0.25, py - 0.25, cx + w + 0.25, py + h + 0.25))
        cx += w + gap
        shelf = max(shelf, h)
    if overflow:
        print(f"  OVERFLOW in region ({x0},{y0})-({x1},{y1}): {len(overflow)} parts, e.g. {overflow[:6]}")
    return overflow


def order(refs, seed=None):
    """Order parts so that those sharing small nets sit together (breadth-first from the largest part)."""
    refs = list(refs)
    rs = set(refs)
    adj = collections.defaultdict(set)
    for n, m in members.items():
        m = [r for r in set(m) if r in rs]
        if 1 < len(m) <= 6:
            for r in m:
                adj[r] |= set(m) - {r}
    pins = lambda r: len(netof[r])
    out, seen = [], set()
    todo = sorted(refs, key=lambda r: (-pins(r), prefix(r), refnum(r)))
    if seed:
        todo = [r for r in seed if r in rs] + todo
    for s in todo:
        if s in seen:
            continue
        queue = [s]
        seen.add(s)
        while queue:
            r = queue.pop(0)
            out.append(r)
            for nb in sorted(adj[r] - seen, key=lambda r: (-pins(r), prefix(r), refnum(r))):
                seen.add(nb)
                queue.append(nb)
    return out


def hole(x, y, dia, name):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(name)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    pad = pcbnew.PAD(fp)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(pcbnew.VECTOR2I(MM(dia), MM(dia)))
    pad.SetDrillSize(pcbnew.VECTOR2I(MM(dia), MM(dia)))
    pad.SetLayerSet(pad.UnplatedHoleMask())
    fp.Add(pad)
    board.Add(fp)
    fp.SetPosition(K(x, y))
    keepout(x, y, dia / 2 + 2.0)


def line(layer, pts, width=0.15):
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(K(*a))
        s.SetEnd(K(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(width))
        board.Add(s)


def text(layer, x, y, txt, size=1.5):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetPosition(K(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t)


# ---------------------------------------------------------------- outline, holes, heatsink reference
line(pcbnew.Edge_Cuts, [(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1), (BX0, BY0)], 0.1)
line(pcbnew.Dwgs_User, [(0, 0), (HS_W, 0), (HS_W, HS_L), (0, HS_L), (0, 0)], 0.2)
text(pcbnew.Dwgs_User, 2, HS_L + 1, "heatsink 300 x 250 below board", 1.5)
for row, y in ROW_Y.items():
    for x in CLAMP_X:
        hole(x, y - 2.0, 6.5, "H_CLAMP")           # access to the clamp-bar screws
    line(pcbnew.Dwgs_User, [(4, y - 7), (296, y - 7), (296, y + 3), (4, y + 3), (4, y - 7)], 0.1)
for x, y in STANDOFF + [(BX1 - 6, BY0 + 6), (BX1 - 6, BY1 - 6), (BX1 - 6, 130.0), (BX0 + 6, BY1 - 6), (BX0 + 6, BY0 + 6), (47.0, BY1 - 6), (150.0, BY0 + 6)]:
    hole(x, y, 3.2, "H_M3")

# ---------------------------------------------------------------- power devices on the heatsink rows
dev_xy = {}
groups = {}                                # tag -> (x_first, n, row_y)
for row, y in ROW_Y.items():
    for tag, x0, n in ([("QA", X_ST, 3), ("QB", X_ST + 3 * PITCH, 3), ("QC", X_ST + 6 * PITCH, 3), ("QD", X_ST + 9 * PITCH, 3)] if row == "ST"
                       else [(row + "A", X_A, 5), (row + "B", X_B, 5)]):
        groups[tag] = (x0, n, y)
fet_of = {}                                # (tag, i) -> ref
for ref, pads in netof.items():
    if ref in by_ref and by_ref[ref]["footprint"].endswith("TO-247-4_Vertical"):
        m = re.match(r"G_(Q\w+?)_(\d+)$", pads["4"])
        fet_of[(m.group(1), int(m.group(2)))] = ref
for (tag, i), ref in sorted(fet_of.items()):
    x0, n, y = groups[tag]
    x, yl = x0 + (i - 1) * PITCH, y + LEAD
    dev_xy[ref] = (x, yl)
    # leads rise into the board; seen from above with the tab on the heatsink, pin 1 (drain) is on the +x side
    put_at(ref, x + 5.08, yl, rot=180.0)
    obstacles[-1] = (obstacles[-1][0] - 0.6, obstacles[-1][1] - 1.2, obstacles[-1][2] + 0.6, obstacles[-1][3] + 1.2)
    line(pcbnew.Dwgs_User, [(x - 7.95, y - 10.45), (x + 7.95, y - 10.45), (x + 7.95, y + 10.45), (x - 7.95, y + 10.45), (x - 7.95, y - 10.45)], 0.1)
    # gate resistor and Kelvin-source resistor directly beside their leads
    rg = next(r for r in members[f"G_{tag}_{i}"] if r != ref)
    rk = next(r for r in members[f"KS_{tag}_{i}"] if r != ref)
    put_at(rg, x - 5.08, yl + 3.6, rot=90.0, centre=True)
    put_at(rk, x - 2.3, yl + 3.6, rot=90.0, centre=True)

def big_first(refs):
    """Large parts first so that they share shelves; order otherwise unchanged."""
    area = {}
    for r in refs:
        fp = load(by_ref[r]["footprint"])
        b = bbox(fp)
        area[r] = (b[2] - b[0]) * (b[3] - b[1])
    return sorted(refs, key=lambda r: -round(area[r] / 300.0))


# ---------------------------------------------------------------- clusters
TAG = re.compile(r"_(Q[1-4][AB]|Q[A-D])(?:_|$)")
SUPDOM = re.compile(r"^(?:VDD|VEE|COM)_(\w+)$")
cluster = collections.defaultdict(list)
todo = [p["reference"] for p in parts if p["reference"] not in placed]
tagged = {}
for ref in todo:
    sheet = by_ref[ref]["sheet"]
    if sheet in ("01_main_chopper", "02_statcom"):
        tags = collections.Counter(m.group(1) for n in netof[ref].values() for m in [TAG.search(n)] if m)
        if tags:
            tagged[ref] = tags.most_common(1)[0][0]
for ref in todo:
    p = by_ref[ref]
    sheet, ns = p["sheet"], set(netof[ref].values())
    doms = {m.group(1) for n in ns for m in [SUPDOM.match(n)] if m}
    if p["footprint"] == "SST:Term_M6":
        cluster["terminals"].append(ref)
    elif ref in tagged:
        cluster["cell_" + tagged[ref]].append(ref)
    elif sheet in ("01_main_chopper", "02_statcom") and doms:
        near = min((r for r in tagged if prefix(r) == prefix(ref)), key=lambda r: abs(refnum(r) - refnum(ref)))
        cluster["cell_" + tagged[near]].append(ref)
    elif sheet == "04_aux_protection" and doms:
        cluster["sup_" + sorted(doms)[0]].append(ref)
    elif sheet == "01_main_chopper":
        lv = ns & {"VLV", "LV_CM", "N_LV", "LV_L", "DIS_LV", "IL_SA", "IL_SB", "I_LA", "I_LB"}
        cluster["lv" if lv else "hv"].append(ref)
    elif sheet == "02_statcom":
        cluster["st"].append(ref)
    elif sheet == "03_control":
        cluster["control"].append(ref)
    else:
        cluster["aux"].append(ref)

# board terminals at fixed places on the edges
TERM_XY = {"SWN_A": (-4, 98), "SWN_B": (303, 98), "HV_CM": (-4, -50), "HV_F": (16, -50), "N_HV": (36, -50), "VHV": (60, -50), "N": (84, -50),
           "IL_SA": (206, -50), "IL_SB": (226, -50), "VLV": (250, -50), "LV_CM": (274, -50), "N_LV": (294, -50), "PE": (386, -50),
           "ST_F": (-4, 330), "ST_K": (16, 330), "ST_L": (36, 330)}
for ref in cluster.pop("terminals"):
    net = netof[ref]["1"]
    put_at(ref, *TERM_XY[net])
    text(pcbnew.F_SilkS, TERM_XY[net][0] - 7, TERM_XY[net][1] + (9.5 if TERM_XY[net][1] < 0 else -11), net, 1.2)

# isolated gate supplies in the gap between the two phases / beside the STATCOM row
SUP_XY = {"SA": (125.5, 88, 144.5, 46), "SB": (155.5, 88, 174.5, 46), "PA": (125.5, 172, 144.5, 130), "PB": (155.5, 172, 174.5, 130),
          "C": (125.5, 228, 144.5, 186), "D": (155.5, 228, 174.5, 186), "E": (-12, 318, 42, 262)}
for dom, (x0, y1, x1, y0) in SUP_XY.items():
    refs = cluster.pop("sup_" + dom, [])
    pack(order(refs, seed=[r for r in refs if prefix(r) == "PS"]), x0, y0, x1, y1, rots={r: 90.0 for r in refs if prefix(r) == "PS" and dom != "E"})

# gate-drive cells on the top side, between a row's leads and the next row's leads (the device bodies are under the board)
for tag, (x0, n, y) in groups.items():
    refs = cluster.pop("cell_" + tag)
    yl = y + LEAD
    drv = [r for r in refs if prefix(r) == "U"]
    pack(order(refs, seed=drv), x0 - 10.5, yl + 6.5, x0 + (n - 1) * PITCH + 10.5, yl + 36.0, from_bottom=True)

pack(big_first(order(cluster.pop("hv"))), -12, -40, 168, 12, gap=0.8)
pack(big_first(order(cluster.pop("lv"))), 172, -41, 313, 16, gap=0.8)
pack(big_first(order(cluster.pop("st"))), 52, 262, 312, 338, gap=0.8)
pack(big_first(order(cluster.pop("control"))), 330, 150, 394, 338, gap=0.8)
pack(big_first(order(cluster.pop("aux"))), 316, -40, 394, 146, gap=0.8)
assert not cluster, list(cluster)

# ---------------------------------------------------------------- power planes
def zone(net, layer, x0, y0, x1, y1, prio=0, clearance=1.5):
    z = pcbnew.ZONE(board)
    z.SetLayer(LAYER[layer])
    z.SetNet(nets[net])
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        k = K(x, y)
        o.Append(k.x, k.y)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
    return z


YL = {r: y + LEAD for r, y in ROW_Y.items()}
for ph, xa, xb in (("A", 13.0, 127.0), ("B", 173.0, 287.0)):
    zone(f"SRC_S{ph}", "In2", xa, YL["Q1"] - 4, xb, YL["Q2"] + 4)
    zone(f"SRC_P{ph}", "In2", xa, YL["Q3"] - 4, xb, YL["Q4"] + 4)
    if ph == "A":
        zone("SWN_A", "In3", BX0 + 1, YL["Q2"] - 4, xb, YL["Q3"] + 4)
    else:
        zone("SWN_B", "In3", xa, YL["Q2"] - 4, 311.0, YL["Q3"] + 4)
zone("VHV", "In4", BX0 + 1, BY0 + 1, 300.0, YL["Q1"] + 4)
zone("VHV", "In3", BX0 + 1, BY0 + 1, 300.0, YL["Q1"] + 4)
zone("N", "B", BX0 + 1, BY0 + 1, 300.0, YL["Q4"] + 4)
zone("N", "In4", 13.0, YL["Q1"] + 8, 287.0, YL["Q4"] + 4)
zone("N", "B", 150.0, YL["Q4"] + 4, 287.0, YL["ST"] + 4)
zone("VLV", "In2", 196.0, BY0 + 1, 300.0, 12.0)
zone("ST_A", "In2", 16.0, YL["ST"] - 4, 150.0, YL["ST"] + 4)
zone("ST_A", "In2", 16.0, YL["ST"] - 4, 60.0, BY1 - 1)
zone("DCP", "In3", 14.0, YL["ST"] - 4, 300.0, BY1 - 1)
zone("DCN", "In4", 14.0, YL["ST"] - 4, 300.0, BY1 - 1)
zone("DGND", "In1", 330.0, BY0 + 1, BX1 - 1, BY1 - 1, clearance=0.3)

text(pcbnew.F_SilkS, 314, BY1 - 4, "SST10KVA rev F  FIRST-PASS LAYOUT - NOT FOR FABRICATION", 1.6)
out = os.path.join(PRJ, "sst10kva.kicad_pcb")
pcbnew.SaveBoard(out, board)
print("saved unfilled board", flush=True)
if "--nofill" not in sys.argv:
    # fill in a fresh process-independent board object: filling the in-memory board built above crashes pcbnew 7
    board = pcbnew.LoadBoard(out)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(out, board)
# envelopes of the tall parts, in mechanical coordinates, for the 3D model (tools/mech_model.py)
TALL = (("C_Film", 56.0), ("C_Rect", 30.0), ("MGJ2", 11.0), ("IRM-20", 24.0), ("Allegro_CB", 15.0), ("Relay_4T", 30.0), ("CP_Radial", 16.0), ("SOIC-16W", 2.6), ("LQFP", 1.6))
with open(os.path.join(PRJ, "pcb_envelopes.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ref", "x0_mm", "y0_mm", "dx_mm", "dy_mm", "height_mm"])
    w.writerow(["BOARD", BX0, BY0, BX1 - BX0, BY1 - BY0, 2.0])
    for fp in board.GetFootprints():
        for key, hgt in TALL:
            if key in fp.GetFPID().GetUniStringLibItemName():
                b = bbox(fp)
                w.writerow([fp.GetReference(), round(b[0] - OFFX + BX0, 2), round(BY1 - (b[3] - OFFY), 2), round(b[2] - b[0], 2), round(b[3] - b[1], 2), hgt])
board.BuildConnectivity()
print("connections still to route (ratsnest):", board.GetConnectivity().GetUnconnectedCount(False))
unconnected = sum(1 for fp in board.GetFootprints() for pad in fp.Pads() if pad.GetNetname() == "" and pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH)
print(f"{len(placed)} footprints placed on a {BX1 - BX0:.0f} x {BY1 - BY0:.0f} mm board, {len(nets)} nets, {len(board.Zones())} zones, {unconnected} pads without a net")
