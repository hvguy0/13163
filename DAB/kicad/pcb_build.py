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

import numpy as np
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
STANDOFF = [(x, y) for x in (8.0, 292.0) for y in (8.0, 133.0, 182.0, 242.0)] + [(150.0, 49.0), (150.0, 133.0), (150.0, 182.0)]
FX0, FY1 = -30.0, 400.0                    # drawing frame; the board outline is computed from the placement
BX0 = BY0 = BX1 = BY1 = None
OFFX, OFFY = 30.0, 30.0


def K(x, y):
    """Mechanical (x right, y up) to KiCad (y down) coordinates."""
    return pcbnew.VECTOR2I(MM(OFFX + x - FX0), MM(OFFY + FY1 - y))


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
CELL = 0.25          # occupancy grid pitch, mm (KiCad coordinates)
occ = np.zeros((int(560 / CELL), int(560 / CELL)), dtype=bool)   # [y, x]


class Obstacles(list):
    """Rectangles (x0, y0, x1, y1) in KiCad mm; every one added is also marked in the occupancy grid."""
    def mark(self, o):
        occ[max(0, int(np.floor(o[1] / CELL))):int(np.ceil(o[3] / CELL)), max(0, int(np.floor(o[0] / CELL))):int(np.ceil(o[2] / CELL))] = True

    def append(self, o):
        super().append(o)
        self.mark(o)

    def __setitem__(self, k, o):
        super().__setitem__(k, o)
        self.mark(o)


obstacles = Obstacles()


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


def subclusters(refs):
    """Groups of parts joined by small nets (connected components), largest part first inside each group."""
    rs = set(refs)
    adj = collections.defaultdict(set)
    for n, m in members.items():
        m = [r for r in set(m) if r in rs]
        if 1 < len(m) <= 6:
            for r in m:
                adj[r] |= set(m) - {r}
    seen, out = set(), []
    for s0 in refs:
        if s0 in seen:
            continue
        comp, queue = [], [s0]
        seen.add(s0)
        while queue:
            r = queue.pop()
            comp.append(r)
            for nb in adj[r] - seen:
                seen.add(nb)
                queue.append(nb)
        out.append(comp)
    return out


_area = {}


def area(ref):
    if ref not in _area:
        b = bbox(load(by_ref[ref]["footprint"]))
        _area[ref] = (b[2] - b[0]) * (b[3] - b[1])
    return _area[ref]


def pack(refs, x0, y0, x1, y1, gap=0.3, rots=None, first="top", side="left", groups=None, wx=1.0, wy=1.0):
    """Gap-filling placement inside a mechanical rectangle.

    Parts are taken one connected group at a time, largest part first.  The first part of a group goes to the first free spot in
    scan order (`first` edge, then `side`); every other part goes to the free spot nearest the group's centre, so groups stay
    tight and small parts fill the holes left beside large ones.  `gap` is the space left between footprint outlines.
    """
    a, b = K(x0, y1), K(x1, y0)
    gx0, gy0 = int(round(pcbnew.ToMM(a.x) / CELL)), int(round(pcbnew.ToMM(a.y) / CELL))
    gx1, gy1 = int(round(pcbnew.ToMM(b.x) / CELL)), int(round(pcbnew.ToMM(b.y) / CELL))
    overflow = []
    for comp in (groups if groups is not None else subclusters(refs)):
        comp = sorted(comp, key=lambda r: -area(r))
        cxs, cys = [], []
        for ref in comp:
            fp = add(ref, (rots or {}).get(ref, 0.0))
            bx0, by0, bx1, by1 = bbox(fp)
            w, h = int(np.ceil((bx1 - bx0 + gap) / CELL)), int(np.ceil((by1 - by0 + gap) / CELL))
            sub = occ[gy0:gy1, gx0:gx1]
            if sub.shape[0] < h or sub.shape[1] < w:
                overflow.append(ref)
                continue
            ii = np.zeros((sub.shape[0] + 1, sub.shape[1] + 1), dtype=np.int32)
            ii[1:, 1:] = np.cumsum(np.cumsum(sub, axis=0), axis=1)
            win = ii[h:, w:] - ii[:-h, w:] - ii[h:, :-w] + ii[:-h, :-w]
            free = win == 0
            if not free.any():
                overflow.append(ref)
                continue
            ys, xs = np.nonzero(free)
            if cxs:
                key = wx * np.abs(xs + w / 2 - np.mean(cxs)) + wy * np.abs(ys + h / 2 - np.mean(cys))
            else:
                py = ys if first in ("top", "left") else free.shape[0] - ys
                px = xs if side == "left" else free.shape[1] - xs
                key = (py * 100000.0 + px) if first in ("top", "bottom") else (px * 100000.0 + py)
            k = int(np.argmin(key))
            px0, py0 = float((gx0 + xs[k]) * CELL + gap / 2), float((gy0 + ys[k]) * CELL + gap / 2)
            fp.SetPosition(pcbnew.VECTOR2I(MM(px0 - bx0), MM(py0 - by0)))
            obstacles.append((px0 - gap / 2, py0 - gap / 2, px0 + (bx1 - bx0) + gap / 2, py0 + (by1 - by0) + gap / 2))
            cxs.append(xs[k] + w / 2)
            cys.append(ys[k] + h / 2)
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
    hole.count = getattr(hole, "count", 0) + 1
    fp.SetReference(f"{name}{hole.count}")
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
line(pcbnew.Dwgs_User, [(0, 0), (HS_W, 0), (HS_W, HS_L), (0, HS_L), (0, 0)], 0.2)
text(pcbnew.Dwgs_User, 2, HS_L + 1, "heatsink 300 x 250 below board", 1.5)
for row, y in ROW_Y.items():
    for x in CLAMP_X:
        hole(x, y - 2.0, 6.5, "H_CLAMP")           # access to the clamp-bar screws
    line(pcbnew.Dwgs_User, [(4, y - 7), (296, y - 7), (296, y + 3), (4, y + 3), (4, y - 7)], 0.1)
for x, y in STANDOFF:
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

# switch-node terminals sit inside the switch-node plane, between the clamp bars; the other terminals are placed with their circuits
PRIMARY = {"VHV", "N", "VLV", "DCP", "DCN", "ST_A", "SWN_A", "SWN_B", "N_HV", "N_LV", "HV_L", "LV_L", "HV_F", "HV_CM", "LV_CM", "PE"}
TERM_FIXED = {"SWN_A": (6.0, 89.0), "SWN_B": (294.0, 89.0)}
term_cluster = {"HV_CM": "hv", "HV_F": "hv", "N_HV": "hv", "VHV": "hv", "N": "hv", "IL_SA": "lv", "IL_SB": "lv", "VLV": "lv", "LV_CM": "lv",
                "N_LV": "lv", "ST_F": "st", "ST_K": "st", "ST_L": "st", "PE": "aux"}
term_net = {}
for ref in cluster.pop("terminals"):
    net = netof[ref]["1"]
    term_net[ref] = net
    if net in TERM_FIXED:
        put_at(ref, *TERM_FIXED[net])
    else:
        cluster[term_cluster[net]].append(ref)

# isolated gate supplies in the gap between the two phases, beside the clamp-screw access holes
SUP_XY = {"SA": (125.5, 88, 144.5, 46), "SB": (155.5, 88, 174.5, 46), "PA": (125.5, 172, 144.5, 130), "PB": (155.5, 172, 174.5, 130),
          "C": (125.5, 228, 144.5, 186), "D": (155.5, 228, 174.5, 186)}
for dom, (x0, y1, x1, y0) in SUP_XY.items():
    refs = cluster.pop("sup_" + dom, [])
    pack(refs, x0, y0, x1, y1, rots={r: 90.0 for r in refs if prefix(r) == "PS"}, first="bottom", groups=[refs])
cluster["st"] += cluster.pop("sup_E", [])

# gate-drive cells on the top side, just beyond each row's leads (the device bodies are under the board)
for tag, (x0, n, y) in groups.items():
    refs = cluster.pop("cell_" + tag)
    yl = y + LEAD
    pack(refs, x0 - 10.5, yl + 6.3, x0 + (n - 1) * PITCH + 10.5, yl + 30.0, first="bottom", groups=[refs], wy=3.0)


def primary_first(refs):
    """Connected groups, those touching a primary-side net first, so they land next to the power area and SELV parts beyond them."""
    gs = subclusters(sorted(refs, key=lambda r: -area(r)))
    touch = lambda g: any(n in PRIMARY for r in g for n in netof[r].values())
    return sorted(gs, key=lambda g: (not touch(g), -max(area(r) for r in g)))


def extent(refs):
    bs = [bbox(placed[r]) for r in refs if r in placed]
    return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)


FRAME_K = lambda kx, ky: (kx - OFFX + FX0, FY1 - (ky - OFFY))     # KiCad mm -> mechanical mm
hv, lv, st = cluster.pop("hv"), cluster.pop("lv"), cluster.pop("st")
pack(hv, 0, -90, 172, 13, first="top", side="left", wy=6.0)     # "top" of the KiCad view = nearest the heatsink edge here
pack(lv, 172, -90, 300, 13, first="top", side="right", wy=6.0)
pack(st, 0, 261, 300, 380, first="bottom", side="left", wy=8.0)
BY0 = min(FRAME_K(0, extent(hv + lv)[3])[1], -2.0) - 1.5
BY1 = FRAME_K(0, extent(st)[1])[1] + 1.5
BX0 = -2.0
right = cluster.pop("aux") + cluster.pop("control")
pack(right, 302, BY0 + 1.5, 480, BY1 - 1.5, first="left", side="left", groups=primary_first(right), wx=10.0)
BX1 = FRAME_K(extent(right)[2], 0)[0] + 1.5
selv_groups = [g for g in primary_first(right) if not any(n in PRIMARY for r in g for n in netof[r].values())]
X_SELV = FRAME_K(min(bbox(placed[r])[0] for g in selv_groups for r in g), 0)[0]
assert not cluster, list(cluster)

# outline and the remaining support holes, each put in the free spot nearest its corner
line(pcbnew.Edge_Cuts, [(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1), (BX0, BY0)], 0.1)
extra_holes = []
for tx, ty in ((BX0 + 5, BY0 + 5), (BX1 - 5, BY0 + 5), (BX1 - 5, BY1 - 5), (BX0 + 5, BY1 - 5), (150.0, BY0 + 5), (150.0, BY1 - 5), (BX1 - 5, (BY0 + BY1) / 2), ((300 + BX1) / 2, (BY0 + BY1) / 2)):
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
for ref, net in term_net.items():
    b = bbox(placed[ref])
    cx, cy = FRAME_K((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    text(pcbnew.F_SilkS, cx - 7, cy + 9.6, net, 1.1)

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
zone("VLV", "In2", 150.0, BY0 + 1, 300.0, 12.0)
zone("ST_A", "In2", 16.0, YL["ST"] - 4, 150.0, YL["ST"] + 4)
zone("ST_A", "In2", 16.0, YL["ST"] - 4, 60.0, BY1 - 1)
zone("DCP", "In3", 14.0, YL["ST"] - 4, 300.0, BY1 - 1)
zone("DCN", "In4", 14.0, YL["ST"] - 4, 300.0, BY1 - 1)
zone("DGND", "In1", X_SELV - 1.0, BY0 + 1, BX1 - 1, BY1 - 1, clearance=0.3)
# high-current links that have no plane of their own: a pour on layer 2 spanning the pads of each
for k, net in enumerate(("HV_CM", "IL_SA", "IL_SB", "ST_F", "ST_K", "ST_L")):
    pts = [FRAME_K(pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)) for fp in placed.values() for pad in fp.Pads() if pad.GetNetname() == net]
    if len(pts) > 1:
        xs_, ys_ = [p_[0] for p_ in pts], [p_[1] for p_ in pts]
        zone(net, "In1", max(BX0 + 1, min(xs_) - 6), max(BY0 + 1, min(ys_) - 6), min(BX1 - 1, max(xs_) + 6), min(BY1 - 1, max(ys_) + 6), prio=k + 1)

text(pcbnew.Dwgs_User, BX0 + 2, BY0 - 4, "SST10KVA rev F  FIRST-PASS LAYOUT - NOT FOR FABRICATION", 2.0)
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
    w.writerow(["BOARD", round(BX0, 2), round(BY0, 2), round(BX1 - BX0, 2), round(BY1 - BY0, 2), 2.0])
    for hx, hy in extra_holes:
        w.writerow(["HOLE", hx, hy, 0, 0, 0])
    for fp in board.GetFootprints():
        for key, hgt in TALL:
            if key in fp.GetFPID().GetUniStringLibItemName():
                b = bbox(fp)
                w.writerow([fp.GetReference(), round(b[0] - OFFX + FX0, 2), round(FY1 - (b[3] - OFFY), 2), round(b[2] - b[0], 2), round(b[3] - b[1], 2), hgt])
board.BuildConnectivity()
print("connections still to route (ratsnest):", board.GetConnectivity().GetUnconnectedCount(False))
unconnected = sum(1 for fp in board.GetFootprints() for pad in fp.Pads() if pad.GetNetname() == "" and pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH)
print(f"{len(placed)} footprints placed on a {BX1 - BX0:.0f} x {BY1 - BY0:.0f} mm board, {len(nets)} nets, {len(board.Zones())} zones, {unconnected} pads without a net")
