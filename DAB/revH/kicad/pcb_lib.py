"""Shared PCB-generation helpers.  Executed (not imported) by pcb_main.py and pcb_card.py after they define
WHICH ("MAIN" or "CARD"), N_CU, THICK, FX0 and FY1.  Coordinates are "mechanical": x right, y up, millimetres."""
import collections
import csv
import json
import os
import re
import sys

import numpy as np
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "sst10kva")
from pcb_rules import HV_GAP_OUTER
FPLIB = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM
OFFX, OFFY = 30.0, 30.0


def K(x, y):
    """Mechanical (x right, y up) to KiCad (y down) coordinates."""
    return pcbnew.VECTOR2I(MM(OFFX + x - FX0), MM(OFFY + FY1 - y))


FRAME_K = lambda kx, ky: (kx - OFFX + FX0, FY1 - (ky - OFFY))     # KiCad mm -> mechanical mm

# ---------------------------------------------------------------- inputs: only the parts of this board
parts = [p for p in csv.DictReader(open(os.path.join(PRJ, "bom.csv"))) if p["footprint"] and p["board"] == WHICH]
by_ref = {p["reference"]: p for p in parts}
netof = collections.defaultdict(dict)     # ref -> pad -> net
members = collections.defaultdict(list)   # net -> refs on this board
for line in open(os.path.join(PRJ, "nets.txt")):
    name, nodes = line.rstrip("\n").split(": ", 1)
    for node in nodes.split():
        ref, pad = node.rsplit(".", 1)
        if ref in by_ref:
            netof[ref][pad] = name
            members[name].append(ref)
CONNECTORS = json.load(open(os.path.join(PRJ, "connectors.json")))
refnum = lambda r: int(re.search(r"(\d+)$", r).group(1))
prefix = lambda r: re.sub(r"\d+$", "", r)

from pcb_iso import iso_group, TAGDOM, SUPDOM


def groups_of(ref):
    return {iso_group(n) for n in netof[ref].values()}


board = pcbnew.BOARD()
board.SetCopperLayerCount(N_CU)
ds = board.GetDesignSettings()
ds.SetBoardThickness(MM(THICK))
ds.m_TrackMinWidth = MM(0.15)
ds.m_MinClearance = MM(0.15)
ds.m_ViasMinSize = MM(0.5)
ds.m_MinThroughDrill = MM(0.3)
ds.m_CopperEdgeClearance = MM(0.5)
if N_CU == 6:
    LAYER = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "In3": pcbnew.In3_Cu, "In4": pcbnew.In4_Cu, "B": pcbnew.B_Cu}
    LNAME = ("L1_top_signal", "L2_reference", "L3_power", "L4_power", "L5_power", "L6_bottom_power")
    if WHICH == "CARD":                 # L4 and L5 are signal layers: the two outer layers alone do not carry the controller's fan-out
        LNAME = ("L1_top_signal", "L2_ground", "L3_power", "L4_signal", "L5_signal", "L6_bottom_signal")
else:
    LAYER = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
    LNAME = ("L1_top_signal", "L2_ground", "L3_power", "L4_bottom_signal")
for name, lid in zip(LNAME, LAYER.values()):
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
where = {}           # ref -> centre of its outline, KiCad mm, once positioned
CELL = 0.25          # occupancy grid pitch, mm (KiCad coordinates)
occ = np.zeros((int(560 / CELL), int(560 / CELL)), dtype=bool)   # [y, x], front side
occ_other = np.zeros_like(occ)                                    # back side
BACK = False


def use_side(back):
    """Following placements go on the back (True) or the front (False) of the board."""
    global occ, occ_other, BACK
    if back != BACK:
        occ, occ_other, BACK = occ_other, occ, back


def block_both(o):
    """Through-hole parts occupy both sides."""
    obstacles.mark(o)
    occ_other[max(0, int(np.floor(o[1] / CELL))):int(np.ceil(o[3] / CELL)), max(0, int(np.floor(o[0] / CELL))):int(np.ceil(o[2] / CELL))] = True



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
    if BACK:
        fp.Flip(fp.GetPosition(), False)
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
    b = bbox(fp)
    where[ref] = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    if block:
        o = (b[0] - 0.3, b[1] - 0.3, b[2] + 0.3, b[3] + 0.3)
        obstacles.append(o)
        if any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for pad in fp.Pads()):
            block_both(o)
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


GAP_OF = lambda ref, gap: gap     # the board script may widen the space around particular parts
_area = {}


def area(ref):
    if ref not in _area:
        b = bbox(load(by_ref[ref]["footprint"]))
        _area[ref] = (b[2] - b[0]) * (b[3] - b[1])
    return _area[ref]


def pack(refs, x0, y0, x1, y1, gap=0.3, rots=None, first="top", side="left", groups=None, wx=1.0, wy=1.0, quiet=False):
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
        # start beside already-placed parts that share a small net with this group (keeps a circuit next to its isolator or connector)
        near = {m for r in comp for n in netof[r].values() if len(set(members[n])) <= 8 for m in members[n] if m in where}
        for m in near:
            cxs.append(where[m][0] / CELL - gx0)
            cys.append(where[m][1] / CELL - gy0)
        for ref in comp:
            fp = add(ref, (rots or {}).get(ref, 0.0))
            bx0, by0, bx1, by1 = bbox(fp)
            g = GAP_OF(ref, gap)
            w, h = int(np.ceil((bx1 - bx0 + g) / CELL)), int(np.ceil((by1 - by0 + g) / CELL))
            sub = occ[gy0:gy1, gx0:gx1]
            if sub.shape[0] < h or sub.shape[1] < w:
                overflow.append(ref)
                board.Remove(fp)
                del placed[ref]
                continue
            ii = np.zeros((sub.shape[0] + 1, sub.shape[1] + 1), dtype=np.int32)
            ii[1:, 1:] = np.cumsum(np.cumsum(sub, axis=0), axis=1)
            win = ii[h:, w:] - ii[:-h, w:] - ii[h:, :-w] + ii[:-h, :-w]
            free = win == 0
            if not free.any():
                overflow.append(ref)
                board.Remove(fp)
                del placed[ref]
                continue
            ys, xs = np.nonzero(free)
            if cxs:
                key = wx * np.abs(xs + w / 2 - np.mean(cxs)) + wy * np.abs(ys + h / 2 - np.mean(cys))
            else:
                py = ys if first in ("top", "left") else free.shape[0] - ys
                px = xs if side == "left" else free.shape[1] - xs
                key = (py * 100000.0 + px) if first in ("top", "bottom") else (px * 100000.0 + py)
            k = int(np.argmin(key))
            px0, py0 = float((gx0 + xs[k]) * CELL + g / 2), float((gy0 + ys[k]) * CELL + g / 2)
            fp.SetPosition(pcbnew.VECTOR2I(MM(px0 - bx0), MM(py0 - by0)))
            obstacles.append((px0 - g / 2, py0 - g / 2, px0 + (bx1 - bx0) + g / 2, py0 + (by1 - by0) + g / 2))
            if any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for pad in fp.Pads()):
                block_both(obstacles[-1])
            cxs.append(xs[k] + w / 2)
            cys.append(ys[k] + h / 2)
            where[ref] = (px0 + (bx1 - bx0) / 2, py0 + (by1 - by0) / 2)
    if overflow and not quiet:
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
    block_both(obstacles[-1])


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


def extent(refs):
    bs = [bbox(placed[r]) for r in refs if r in placed]
    return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)


def zone(net, layer, x0, y0, x1, y1, prio=0, clearance=1.5):
    if net not in nets:
        return None
    z = pcbnew.ZONE(board)
    z.SetLayer(LAYER[layer])
    z.SetNet(nets[net])
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        k = K(x, y)
        o.Append(k.x, k.y)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(max(clearance, HV_GAP_OUTER) if layer in ("F", "B") and WHICH == "MAIN" else clearance))
    z.SetMinThickness(MM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
    return z


RULE_AREAS = []          # (kind, x0, y0, x1, y1) in mechanical mm, for the isolation check and the drawings


def rule_area(x0, y0, x1, y1, kind="moat"):
    """Keep-out on every copper layer.  kind "moat": no tracks, vias or copper at all (isolation barrier).
    kind "fence": no tracks or vias, planes may cross (keeps the signal nets of one gate-drive domain inside its own area).
    kind "stitch": a fence for the router only, around a fixed track or via that pcb_route.py adds afterwards; removed once routed."""
    x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
    if x1 - x0 < 0.2 or y1 - y0 < 0.2:
        return
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for lid in LAYER.values():
        ls.AddLayer(lid)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowCopperPour(kind == "moat")
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetZoneName(kind)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        k = K(x, y)
        o.Append(k.x, k.y)
    board.Add(z)
    RULE_AREAS.append((kind, x0, y0, x1, y1))
    line(pcbnew.Eco1_User, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 0.12 if kind == "moat" else 0.06)   # not the Margin layer: KiCad clears copper from shapes on it


def pad_box(pad):
    """Pad bounding box in mechanical mm: (x0, y0, x1, y1)."""
    b = pad.GetBoundingBox()
    ax, ay = FRAME_K(pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()))
    bx, by = FRAME_K(pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


def straddle(ref, axis, sign, centre, t_start):
    """Place an isolating part across a barrier line.
    axis "h": the barrier runs along x at y = centre;  axis "v": it runs along y at x = centre.  sign +1: the SELV side is toward +y (or +x).
    The part is rotated so its SELV pads face the SELV side, centred on the line, and its outline starts at t_start along the barrier.
    Returns (t_end, lo, hi): where its outline ends, and the copper-free interval between its two pad groups across the barrier."""
    n_i = 1 if axis == "h" else 0            # index of the coordinate across the barrier
    fp = add(ref)
    best = None
    for rot in (0.0, 90.0, 180.0, 270.0):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(K(0, 0))
        selv, other = [], []
        for pad in fp.Pads():
            net = pad.GetNetname()
            if net:
                (selv if iso_group(net) == "SELV" else other).append(pad_box(pad))
        score = sign * (np.mean([(b[n_i] + b[n_i + 2]) / 2 for b in selv]) - np.mean([(b[n_i] + b[n_i + 2]) / 2 for b in other]))
        if best is None or score > best[0]:
            best = (score, rot)
    fp.SetOrientationDegrees(best[1])
    fp.SetPosition(K(0, 0))
    selv, other = [], []
    for pad in fp.Pads():
        net = pad.GetNetname()
        if net:
            (selv if iso_group(net) == "SELV" else other).append(pad_box(pad))
    if sign > 0:
        hi, lo = min(b[n_i] for b in selv), max(b[n_i + 2] for b in other)
    else:
        hi, lo = min(b[n_i] for b in other), max(b[n_i + 2] for b in selv)
    assert hi > lo, (ref, lo, hi)
    bb = bbox(fp)
    ax, ay = FRAME_K(bb[0], bb[1])
    bx, by = FRAME_K(bb[2], bb[3])
    t0 = min(ax, bx) if axis == "h" else min(ay, by)
    t1 = max(ax, bx) if axis == "h" else max(ay, by)
    shift_n = centre - (lo + hi) / 2
    shift_t = t_start - t0
    dx, dy = (shift_t, shift_n) if axis == "h" else (shift_n, shift_t)
    p0 = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(p0.x + MM(float(dx)), p0.y - MM(float(dy))))
    b = bbox(fp)
    o = (b[0] - 0.3, b[1] - 0.3, b[2] + 0.3, b[3] + 0.3)
    obstacles.append(o)
    if any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for pad in fp.Pads()):
        block_both(o)
    where[ref] = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    return t_start + (t1 - t0), lo + shift_n, hi + shift_n


def barrier(axis, sign, centre, t0, t1, items, width=6.0, spacing=1.5):
    """Isolation barrier from t0 to t1 with isolating parts set across it.  items: list of (ref, t_start or None).
    Draws the moat: full width between parts, and under each part the whole gap between its pad groups."""
    t = t0
    for ref, ts in items:
        ts = t + (spacing.get(ref, 1.5) if isinstance(spacing, dict) else spacing) if ts is None else ts
        te, lo, hi = straddle(ref, axis, sign, centre, ts)
        seg_moat(axis, centre - width / 2, centre + width / 2, t, ts)
        seg_moat(axis, min(lo + 0.25, centre - 0.5), max(hi - 0.25, centre + 0.5), ts, te)
        t = te
    seg_moat(axis, centre - width / 2, centre + width / 2, t, t1)
    return t


def seg_moat(axis, n0, n1, t0, t1):
    if axis == "h":
        rule_area(t0, n0, t1, n1)
    else:
        rule_area(n0, t0, n1, t1)


def finish(out, title, bx0, by0, bx1, by1, tall=()):
    """Outline, title, save, pour the planes, report."""
    line(pcbnew.Edge_Cuts, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1), (bx0, by0)], 0.1)
    for o in ((bx0, by0, bx1, by0 + 0.7), (bx0, by1 - 0.7, bx1, by1), (bx0, by0, bx0 + 0.7, by1), (bx1 - 0.7, by0, bx1, by1)):
        rule_area(*o, "fence")          # no track or via within 0.7 mm of the board edge
    text(pcbnew.Dwgs_User, bx0 + 2, by0 - 4, title, 2.0)
    pcbnew.SaveBoard(out, board)
    b2 = pcbnew.LoadBoard(out)          # filling the in-memory board crashes pcbnew 7; a reloaded one is fine
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(out, b2)
    b2.BuildConnectivity()
    nopad = sum(1 for fp in b2.GetFootprints() for pad in fp.Pads() if pad.GetNetname() == "" and pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH)
    print(f"{WHICH}: {len(placed)} footprints on a {bx1 - bx0:.0f} x {by1 - by0:.0f} mm board, {len(nets)} nets, {len(b2.Zones())} zones and keep-outs, "
          f"{b2.GetConnectivity().GetUnconnectedCount(False)} connections to route, {nopad} pads without a net")
    return b2
