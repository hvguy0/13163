#!/usr/bin/env python3
"""Closes the connections the autorouter left open, one at a time, with the spacing rules of pcb_rules.py applied net by net.

    python3 pcb_patch.py main|card [net-regex] [--dry] [--rip]

How it works.  The copper of every net is grouped into clusters that are already joined (pads, tracks, vias, plane islands).  For each
net with more than one cluster the smallest cluster is routed to any other cluster of that net with a grid search (0.1 mm grid, all
layers, through vias, any-angle tracks after straightening).  The grid only guides the search: every new track and via is then
checked exactly against the copper round it, and cells that fail are ruled out and the search repeated.  Clearances, net by net:

    different isolation group (SELV, power circuit, each gate-drive domain)     6.0 mm; next to an isolating part the track itself
                                                                                 connects to, that part's own pad spacing (4.8 mm at most)
    a power node against any other net, outer layer                             2.5 mm to tracks, vias and planes; to pads 2.5 mm,
                                                                                 falling back to 1.25 and 1.0 mm where a part's own
                                                                                 pad spacing leaves no other way (reported as level)
    a power node against any other net, inner layer                             0.5 mm
    the fixed stub and via on the other pad of a part the net connects to       0.2 mm (the part sets that spacing)
    everything else                                                             0.2 mm (card: 0.15 mm)
    protective-earth clamp screws 1.5 mm from the head, standoffs 2.5 mm, board edge 0.7 mm

Widths follow the net class, with narrower fall-backs that are reported.  Load-current links are laid as the widest track that fits,
from 8 mm down, without vias, and are not attempted over more than 40 mm: such a link needs a plane (see pcb_links.py).
Planes of other nets in the same isolation group may be crossed at a cost (the plane is re-poured round the track).  As the last
resort (level 2) a small net may cross an inner power plane, and its vias may pass through an outer power plane; both are reported
and both can cut a plane, which the count printed at the end then shows as a new open connection.
--rip: where nothing else works, tracks of other small nets that are in the way are taken up and laid again; the step is undone as
a whole if any of them cannot be re-laid.  Environment: PATCH_PCB works on another file, PATCH_BUDGET multiplies the search time.
The fences drawn for the autorouter are removed.  Writes the board back (and <board>.part every ten minutes), re-pours the planes
and prints what is left.  Results per connection: sst10kva/<board>_patch.json.
"""
import collections
import heapq
import json
import math
import os
import re
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import pcbnew

from pcb_iso import iso_group
from pcb_rules import HV_GAP, INNER_GAP, MID_GAP, POWER, ROUTER_CLEARANCE, SELV_GAP, net_class

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
which = args[0] if args else "main"
ONLY = re.compile(args[1]) if len(args) > 1 else None
DRY = "--dry" in sys.argv
PCB = os.environ.get("PATCH_PCB") or os.path.join(HERE, "sst10kva", ("sst10kva" if which == "main" else "sst10kva_card") + ".kicad_pcb")
G, SAFE = 0.1, 0.05         # grid; margin used on the grid.  The grid only guides the search: every new track is then checked exactly (exact())
PAD_LADDER = (HV_GAP, MID_GAP, 1.0)
WIDTHS = {"power_node": (8.0, 5.0, 3.0, 2.0, 1.2, 0.8), "gate_return": (1.0, 0.8, 0.6, 0.4), "gate_bus": (0.6, 0.4, 0.25), "gate_local": (0.7, 0.5, 0.4, 0.25), "gate_supply": (0.5, 0.3, 0.2),
          "selv_12v": (0.8, 0.5, 0.3, 0.2), "selv_rail": (0.5, 0.3, 0.2), "hv_small": (0.4, 0.3, 0.2), "signal": (0.2,)}
MARGINS = (5.0, 12.0, 25.0, 50.0) if which == "main" else (4.0, 10.0, 22.0, 45.0)
BUDGET = float(os.environ.get("PATCH_BUDGET", "1"))      # multiplies the time allowed per connection
SOFT = 6.0 if which == "main" else 12.0
VIA_SMALL, DRILL = 0.6, {1.0: 0.5, 0.6: 0.3, 0.5: 0.3}
if which == "card":                        # finer signal rules on the card, see pcb_rules.py
    from pcb_rules import CARD_CLEARANCE, CARD_SIGNAL, CARD_VIA
    ROUTER_CLEARANCE, VIA_SMALL = CARD_CLEARANCE, CARD_VIA[0]
    WIDTHS = dict(WIDTHS, signal=(CARD_SIGNAL,), selv_rail=(0.5, 0.3, 0.2, 0.15), gate_supply=(0.5, 0.3, 0.2, 0.15), selv_12v=(0.8, 0.5, 0.3, 0.2, 0.15))
VIA_COST, MAXPOP = 50.0, int(7000000 * BUDGET)

board = pcbnew.LoadBoard(PCB)
CU = list(board.GetEnabledLayers().CuStack())
NL = len(CU)
LIDX = {lid: i for i, lid in enumerate(CU)}
ALL = tuple(range(NL))
bb = board.GetBoardEdgesBoundingBox()
EDGE = (bb.GetLeft() / 1e6, bb.GetTop() / 1e6, bb.GetRight() / 1e6, bb.GetBottom() / 1e6)
GRP = {}


def grp(n):
    if n not in GRP:
        GRP[n] = iso_group(n)
    return GRP[n]


class It:
    __slots__ = ("kind", "net", "layers", "bbox", "geom", "ref", "obj", "c", "cl", "pts", "lock")

    def __init__(self, kind, net, layers, geom, ref="", obj=None, c=0.0):
        self.kind, self.net, self.layers, self.geom, self.ref, self.obj, self.c, self.cl, self.pts, self.lock = kind, net, tuple(layers), geom, ref, obj, c, -1, None, False
        g = geom
        if g[0] == "poly":
            p = g[1]
            self.bbox = (p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max())
        elif g[0] == "seg":
            r = g[5] / 2
            self.bbox = (min(g[1], g[3]) - r, min(g[2], g[4]) - r, max(g[1], g[3]) + r, max(g[2], g[4]) + r)
        else:
            self.bbox = (g[1] - g[3], g[2] - g[3], g[1] + g[3], g[2] + g[3])


ITEMS = []


def chain_pts(ch):
    return np.array([(ch.CPoint(i).x / 1e6, ch.CPoint(i).y / 1e6) for i in range(ch.PointCount())])


def load_items():
    for fp in board.GetFootprints():
        ref, name = fp.GetReference(), str(fp.GetFPID().GetLibItemName()) + " " + fp.GetValue() + " " + fp.GetReference()
        for pad in fp.Pads():
            x, y = pad.GetPosition().x / 1e6, pad.GetPosition().y / 1e6
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or (pad.GetNetname() == "" and pad.GetDrillSize().x > 0 and ("H_M3" in name or "H_CLAMP" in name)):
                d = pad.GetDrillSize().x / 1e6
                if "H_CLAMP" in name:
                    ITEMS.append(It("hole", "", ALL, ("circ", x, y, 3.25), ref, c=1.5))
                elif "H_M3" in name:
                    ITEMS.append(It("hole", "", ALL, ("circ", x, y, 3.0), ref, c=HV_GAP))
                else:
                    ITEMS.append(It("hole", "", ALL, ("circ", x, y, d / 2), ref, c=0.3))
                continue
            ps = pad.GetEffectivePolygon()
            if ps.OutlineCount() == 0:
                continue
            ls = ALL if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else [LIDX[l] for l in CU if pad.IsOnLayer(l)]
            if ls:
                ITEMS.append(It("pad", pad.GetNetname(), ls, ("poly", chain_pts(ps.Outline(0))), ref, pad))
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            ITEMS.append(It("via", t.GetNetname(), ALL, ("circ", t.GetPosition().x / 1e6, t.GetPosition().y / 1e6, t.GetWidth() / 2e6), obj=t))
        else:
            ITEMS.append(It("track", t.GetNetname(), (LIDX[t.GetLayer()],), ("seg", t.GetStart().x / 1e6, t.GetStart().y / 1e6, t.GetEnd().x / 1e6, t.GetEnd().y / 1e6, t.GetWidth() / 1e6), obj=t))
        ITEMS[-1].lock = t.IsLocked()
    pads = [it for it in ITEMS if it.kind == "pad" and it.net]
    for it in ITEMS:                                        # the fixed stub and via on a power pad belong to that pad's part
        if it.lock and it.kind in ("track", "via"):
            best = (2.5, "")
            for p in pads:
                if p.net == it.net:
                    d = max(p.bbox[0] - it.bbox[2], it.bbox[0] - p.bbox[2], p.bbox[1] - it.bbox[3], it.bbox[1] - p.bbox[3], 0.0)
                    if d < best[0]:
                        best = (d, p.ref)
            it.ref = best[1]
    for z in board.Zones():
        if z.GetIsRuleArea():
            if z.GetZoneName() == "moat":
                ITEMS.append(It("moat", "", ALL, ("poly", chain_pts(z.Outline().Outline(0)))))
            continue
        for lid in CU:
            if z.IsOnLayer(lid) and z.HasFilledPolysForLayer(lid):
                ps = z.GetFilledPolysList(lid)
                for i in range(ps.OutlineCount()):
                    p = chain_pts(ps.Outline(i))
                    if len(p) >= 3:
                        ITEMS.append(It("zone", z.GetNetname(), (LIDX[lid],), ("poly", p)))


def inpoly(poly, pts):
    """Even-odd point-in-polygon (plane fills are stored with their holes joined to the outline by slits, which cancel under even-odd)."""
    pts = np.asarray(pts, float).reshape(-1, 2)
    x0, y0 = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    out = np.zeros(len(pts), bool)
    keep = y0 != y1
    x0, y0, x1, y1 = x0[keep], y0[keep], x1[keep], y1[keep]
    for k in range(0, len(pts), 256):
        px, py = pts[k:k + 256, 0][:, None], pts[k:k + 256, 1][:, None]
        cross = ((y0 <= py) != (y1 <= py)) & (px < x0 + (py - y0) * (x1 - x0) / (y1 - y0))
        out[k:k + 256] = cross.sum(1) % 2 == 1
    return out


def edge_gap(pa, pb):
    """Smallest distance from the vertices of outline pa to the edges of outline pb."""
    p = pa[::max(1, len(pa) // 300)]
    x0, y0 = pb[:, 0][None, :], pb[:, 1][None, :]
    dx, dy = np.roll(pb[:, 0], -1)[None, :] - x0, np.roll(pb[:, 1], -1)[None, :] - y0
    d2 = np.maximum(dx * dx + dy * dy, 1e-12)
    best = 1e9
    for k in range(0, len(p), 64):
        px, py = p[k:k + 64, 0][:, None], p[k:k + 64, 1][:, None]
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / d2, 0, 1)
        best = min(best, float(np.hypot(px - x0 - t * dx, py - y0 - t * dy).min()))
    return best


# ---------------------------------------------------------------- clusters of joined copper, per net
def seg_dist(px, py, g):
    x0, y0, x1, y1 = g[1:5]
    dx, dy = x1 - x0, y1 - y0
    d2 = dx * dx + dy * dy
    t = 0.0 if d2 == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / d2))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)


def probe(it):
    """Points that certainly lie on the item's copper."""
    g = it.geom
    if g[0] == "seg":
        return [(g[1], g[2]), (g[3], g[4]), ((g[1] + g[3]) / 2, (g[2] + g[4]) / 2)]
    if g[0] == "circ":
        return [(g[1], g[2])]
    x0, y0, x1, y1 = it.bbox
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * 0.3, (y1 - y0) * 0.3
    return [(cx, cy), (cx - rx, cy), (cx + rx, cy), (cx, cy - ry), (cx, cy + ry)]


def touches(a, b):
    if not set(a.layers) & set(b.layers):
        return False
    if a.bbox[0] > b.bbox[2] + 0.01 or b.bbox[0] > a.bbox[2] + 0.01 or a.bbox[1] > b.bbox[3] + 0.01 or b.bbox[1] > a.bbox[3] + 0.01:
        return False
    ka, kb = a.geom[0], b.geom[0]
    if ka == "poly" and kb == "poly":
        if a.kind == "pad" and b.kind == "pad":
            return True                                    # overlapping pads of one net
        if a.kind == "zone" and b.kind == "zone":            # two pours of one net: joined only where they overlap
            sa, sb = samples(a), samples(b)
            if inpoly(b.geom[1], sa[::max(1, len(sa) // 600)]).any() or inpoly(a.geom[1], sb[::max(1, len(sb) // 600)]).any():
                return True
            return edge_gap(a.geom[1], b.geom[1]) < 0.03 or edge_gap(b.geom[1], a.geom[1]) < 0.03      # abutting pours
        return bool(inpoly(b.geom[1], probe(a)).any() or inpoly(a.geom[1], probe(b)).any())
    if ka == "poly":
        a, b, ka, kb = b, a, kb, ka
    if kb == "poly":
        return bool(inpoly(b.geom[1], probe(a)).any())
    if ka == "circ" and kb == "circ":
        return math.hypot(a.geom[1] - b.geom[1], a.geom[2] - b.geom[2]) < a.geom[3] + b.geom[3] - 0.02
    if ka == "circ":
        a, b = b, a
    if b.geom[0] == "circ":
        return seg_dist(b.geom[1], b.geom[2], a.geom) < b.geom[3] + a.geom[5] / 2 - 0.02
    return any(seg_dist(x, y, b.geom) < b.geom[5] / 2 + 0.005 for x, y in ((a.geom[1], a.geom[2]), (a.geom[3], a.geom[4]))) or \
        any(seg_dist(x, y, a.geom) < a.geom[5] / 2 + 0.005 for x, y in ((b.geom[1], b.geom[2]), (b.geom[3], b.geom[4])))


def clusters_of(items):
    par = list(range(len(items)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    order = sorted(range(len(items)), key=lambda i: items[i].bbox[0])
    for ii, i in enumerate(order):
        a = items[i]
        for j in order[ii + 1:]:
            b = items[j]
            if b.bbox[0] > a.bbox[2] + 0.01:
                break
            if find(i) != find(j) and touches(a, b):
                par[find(i)] = find(j)
    out = collections.defaultdict(list)
    for i, it in enumerate(items):
        out[find(i)].append(it)
    return list(out.values())


def samples(it):
    if it.pts is None:
        g = it.geom
        if g[0] == "seg":
            n = max(2, int(math.hypot(g[3] - g[1], g[4] - g[2]) / 1.0) + 1)
            it.pts = np.column_stack([np.linspace(g[1], g[3], n), np.linspace(g[2], g[4], n)])
        elif g[0] == "circ":
            it.pts = np.array([[g[1], g[2]]])
        elif it.kind == "pad":
            it.pts = np.array(probe(it)[:1])
        else:
            x0, y0, x1, y1 = it.bbox
            st = 1.0 if (x1 - x0) * (y1 - y0) < 2500 else 2.0
            gx, gy = np.meshgrid(np.arange(x0 + st / 2, x1, st), np.arange(y0 + st / 2, y1, st))
            p = np.column_stack([gx.ravel(), gy.ravel()])
            p = p[inpoly(g[1], p)] if len(p) else p
            it.pts = np.vstack([p, g[1][::max(1, len(g[1]) // 200)]]) if it.kind != "zone" or not len(p) else p
    return it.pts


# ---------------------------------------------------------------- clearance between the net being routed and one obstacle
PART_GAP, PADS_OF = {}, {}


def pads_of(ref):
    if not PADS_OF:
        for it in ITEMS:
            if it.kind == "pad":
                PADS_OF.setdefault(it.ref, []).append(it)
    return PADS_OF.get(ref, ())


def part_gap(ref):
    """Smallest spacing between pads of different isolation groups on one part: a track from one of its pads need not keep more than the part itself does."""
    if ref not in PART_GAP:
        pads = [it for it in ITEMS if it.kind == "pad" and it.ref == ref and it.net]
        g = 99.0
        for i, a in enumerate(pads):
            for b in pads[i + 1:]:
                if grp(a.net) != grp(b.net):
                    g = min(g, max(a.bbox[0] - b.bbox[2], b.bbox[0] - a.bbox[2], a.bbox[1] - b.bbox[3], b.bbox[1] - a.bbox[3], 0.0))
        PART_GAP[ref] = g - 0.05
    return PART_GAP[ref]


def clr(rn, it, outer, level, myrefs):
    """Clearance in mm (hard obstacle), None (not an obstacle) or "soft" (plane that may be crossed and re-poured)."""
    k = it.kind
    if k == "moat":
        return 0.0
    if k == "hole":
        return it.c
    on = it.net
    if on == rn:
        return None
    if on == "":
        return ROUTER_CLEARANCE
    gr, go = grp(rn), grp(on)
    pr, po = bool(POWER.match(rn)), bool(POWER.match(on))
    if gr != go:
        if "SELV" in (gr, go) or (gr != "HV" and go != "HV"):
            if k == "pad" and it.ref in myrefs:
                return min(4.8, part_gap(it.ref))
            if k in ("track", "via") and myrefs:             # the first few mm of copper on the far pad of a part this net connects to: as the part itself
                for ref in myrefs:
                    for p in pads_of(ref):
                        if p.net == on and max(it.bbox[0] - p.bbox[2], p.bbox[0] - it.bbox[2], it.bbox[1] - p.bbox[3], p.bbox[1] - it.bbox[3]) < 0.3 and max(it.bbox[2] - it.bbox[0], it.bbox[3] - it.bbox[1]) < 4.0:
                            return min(4.8, part_gap(ref))
            return SELV_GAP
        if not (pr or po):
            return ROUTER_CLEARANCE
    elif not (pr or po):
        return "soft" if k == "zone" else ROUTER_CLEARANCE
    if k == "pad":
        if not outer:
            return INNER_GAP
        if it.ref in myrefs:
            return ROUTER_CLEARANCE
        return PAD_LADDER[min(level, 2)]
    if k == "zone":
        if outer:
            return "viasoft" if level >= 2 else HV_GAP      # level 2: a via may pass through an outer power plane (the pour opens round it); no track
        return "soft" if level >= 2 else INNER_GAP
    if it.lock and it.ref and it.ref in myrefs and outer:
        return ROUTER_CLEARANCE                              # the stub on the other pad of a part this net connects to: the part sets that spacing
    return HV_GAP if outer else INNER_GAP


class Win:
    """Raster of one window: per layer the distance (already reduced by the clearance that applies) to the nearest obstacle."""

    def __init__(self, rn, box, level, myrefs, rip=None):
        pad = SELV_GAP + 4.5
        self.x0, self.y0 = math.floor((box[0] - pad) / G) * G, math.floor((box[1] - pad) / G) * G
        self.W, self.H = int((box[2] - box[0] + 2 * pad) / G) + 2, int((box[3] - box[1] + 2 * pad) / G) + 2
        self.inner = (int(pad / G) - 20, int(pad / G) - 20, self.W - int(pad / G) + 20, self.H - int(pad / G) + 20)
        wx1, wy1 = self.x0 + self.W * G, self.y0 + self.H * G
        self.items = [it for it in ITEMS if it.bbox[0] < wx1 and it.bbox[2] > self.x0 and it.bbox[1] < wy1 and it.bbox[3] > self.y0]
        self.adj, self.soft, self.ripd, self.rippable, self.vadj = [], [], [], [], []
        for l in range(NL):
            outer = l in (0, NL - 1)
            imgs = {}
            for it in self.items:
                if l not in it.layers:
                    continue
                c = clr(rn, it, outer, level, myrefs)
                if c is None:
                    continue
                if rip is not None and c == ROUTER_CLEARANCE and it.kind in ("track", "via") and it.net and not it.lock and it.net not in rip and not POWER.match(it.net):
                    c = "rip"                                # may be taken up and routed again if nothing else works
                    if l == it.layers[0]:
                        self.rippable.append(it)
                if c == "viasoft":
                    c = -HV_GAP
                if c not in imgs:
                    imgs[c] = Image.new("L", (self.W, self.H), 0)
                self.draw(ImageDraw.Draw(imgs[c]), it, 1)
            adj = np.full((self.H, self.W), 99.0, np.float32)
            for c, im in imgs.items():
                if c in ("soft", "rip") or c < 0:
                    continue
                a = np.asarray(im, bool)
                if a.any():
                    np.minimum(adj, ndi.distance_transform_edt(~a).astype(np.float32) * G - c, out=adj)
            self.vadj.append(adj)
            if -HV_GAP in imgs and np.asarray(imgs[-HV_GAP], bool).any():
                adj = np.minimum(adj, ndi.distance_transform_edt(~np.asarray(imgs[-HV_GAP], bool)).astype(np.float32) * G - HV_GAP)
            self.adj.append(adj)
            ra = np.asarray(imgs["rip"], bool) if "rip" in imgs else None
            self.ripd.append(ndi.distance_transform_edt(~ra).astype(np.float32) * G - ROUTER_CLEARANCE if ra is not None and ra.any() else None)
            self.soft.append(np.asarray(imgs["soft"], bool) if "soft" in imgs else np.zeros((self.H, self.W), bool))
        # board edge and the window's own border
        xs, ys = self.x0 + np.arange(self.W) * G, self.y0 + np.arange(self.H) * G
        ex = np.minimum(xs - EDGE[0], EDGE[2] - xs)[None, :]
        ey = np.minimum(ys - EDGE[1], EDGE[3] - ys)[:, None]
        self.edge = (np.minimum(ex, ey) - 0.7).astype(np.float32)
        self.frame = np.ones((self.H, self.W), bool)
        i0, j0, i1, j1 = self.inner
        self.frame[max(j0, 0):j1, max(i0, 0):i1] = False
        self.extra = [np.zeros((self.H, self.W), bool) for _ in range(NL)]      # cells the exact check has ruled out

    def px(self, x, y):
        return (x - self.x0) / G, (y - self.y0) / G

    def draw(self, d, it, val):
        g = it.geom
        if g[0] == "poly":
            d.polygon([self.px(x, y) for x, y in g[1]], fill=val, outline=val)
        elif g[0] == "seg":
            a, b, r = self.px(g[1], g[2]), self.px(g[3], g[4]), g[5] / 2 / G
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            if ln > 1e-6:
                nx, ny = -(b[1] - a[1]) / ln * r, (b[0] - a[0]) / ln * r
                d.polygon([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], fill=val, outline=val)
            for c in (a, b):
                d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=val)
        else:
            c, r = self.px(g[1], g[2]), g[3] / G
            d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=val)

    def labels(self, groups):
        """Per layer an image with the group number (1..) of the routed net's own copper."""
        out = []
        for l in range(NL):
            im = Image.new("L", (self.W, self.H), 0)
            d = ImageDraw.Draw(im)
            for n, items in enumerate(groups):
                for it in items:
                    if l in it.layers and it.bbox[0] < self.x0 + self.W * G and it.bbox[2] > self.x0 and it.bbox[1] < self.y0 + self.H * G and it.bbox[3] > self.y0:
                        self.draw(d, it, n + 1)
            out.append(np.asarray(im).copy())
        return out


DIRS = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142))


def search(win, lab, w, vd, allow_via, own_pads, HEUR=2.0):
    """A* from group 1 to any other group.  Returns the list of (layer, ix, iy) or None."""
    H, W = win.H, win.W
    blocked, vblock = [], np.zeros((H, W), bool)
    half = w / 2 + SAFE
    for l in range(NL):
        b = (win.adj[l] < half) | (win.edge < w / 2) | win.frame | win.extra[l]
        for it in own_pads:                                  # a track may leave its own pad even where a neighbour's halo covers the pad
            if l in it.layers and min(it.bbox[2] - it.bbox[0], it.bbox[3] - it.bbox[1]) + 0.06 >= w:
                im = Image.new("L", (W, H), 0)
                dr = ImageDraw.Draw(im)
                win.draw(dr, it, 1)
                bx, by = it.bbox[2] - it.bbox[0], it.bbox[3] - it.bbox[1]
                if min(bx, by) < 0.45 and w <= 0.25:         # fine-pitch pin: the track may run 0.3 mm straight out of either end on the pin's axis
                    ex, ey = (0.3, 0.0) if bx > by else (0.0, 0.3)
                    cx, cy = (it.bbox[0] + it.bbox[2]) / 2, (it.bbox[1] + it.bbox[3]) / 2
                    hx, hy = (bx / 2 + ex, 0.051) if bx > by else (0.051, by / 2 + ey)
                    p0, p1 = win.px(cx - hx, cy - hy), win.px(cx + hx, cy + hy)
                    dr.rectangle([p0[0], p0[1], p1[0], p1[1]], fill=1)
                b &= ~np.asarray(im, bool)
        blocked.append(b)
        vblock |= (win.vadj[l] < vd / 2 + SAFE) | (win.edge < vd / 2)
    for it in win.items:                                     # no via in a pad
        if it.kind == "pad":
            im = Image.new("L", (W, H), 0)
            win.draw(ImageDraw.Draw(im), it, 1)
            vblock |= np.asarray(im, bool)
    vblock |= win.frame
    src = [(lab[l] == 1) & ~blocked[l] for l in range(NL)]
    tgt = [(lab[l] > 1) & ~blocked[l] for l in range(NL)]
    if not any(s.any() for s in src) or not any(t.any() for t in tgt):
        return None
    # quick reachability: label the free space per layer, join layers where a via fits
    par = {}

    def find(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    labs = []
    for l in range(NL):
        la, _ = ndi.label(~blocked[l])
        labs.append(la)
    if allow_via:
        vy, vx = np.nonzero(~vblock)
        if len(vy):
            st = np.stack([labs[l][vy, vx] for l in range(NL)], 1)
            for row in np.unique(st, axis=0):
                ids = [(l, int(v)) for l, v in enumerate(row) if v]
                for a in ids[1:]:
                    par[find(a)] = find(ids[0])
    sset = {find((l, int(v))) for l in range(NL) for v in np.unique(labs[l][src[l]])}
    tset = {find((l, int(v))) for l in range(NL) for v in np.unique(labs[l][tgt[l]])}
    if not sset & tset:
        return None
    anyt = np.zeros((H, W), bool)
    for t in tgt:
        anyt |= t
    hmap = ndi.distance_transform_edt(~anyt).astype(np.float32).ravel().tolist()
    bl = [b.ravel().tobytes() for b in blocked]
    rzone = [(win.ripd[l] < half) if win.ripd[l] is not None else np.zeros((H, W), bool) for l in range(NL)]
    sf = [(win.soft[l].astype(np.uint8) + 2 * rzone[l].astype(np.uint8)).ravel().tobytes() for l in range(NL)]
    tg = [t.ravel().tobytes() for t in tgt]
    vb = vblock.ravel().tobytes()
    HW = H * W
    INF = 1e18
    best, came, heap = [INF] * (NL * HW), {}, []
    for l in range(NL):
        s = src[l]
        core = ndi.binary_erosion(s, iterations=1)
        pick = core if core.any() else s
        pick = pick & ~ndi.binary_erosion(pick, border_value=1) if pick.sum() > 4000 else pick
        for i in np.flatnonzero(pick.ravel()).tolist():
            st = l * HW + i
            best[st] = 0.0
            heapq.heappush(heap, (HEUR * hmap[i], 0.0, st))
    pops, end = 0, None
    while heap:
        f, gc, st = heapq.heappop(heap)
        if best[st] < gc - 1e-6:
            continue
        pops += 1
        if pops > MAXPOP:
            return None
        l, i = divmod(st, HW)
        if tg[l][i]:
            end = st
            break
        y, x = divmod(i, W)
        bll, sfl = bl[l], sf[l]
        base = l * HW
        for d, (dx, dy, cost) in enumerate(DIRS):
            nx, ny = x + dx, y + dy
            if nx < 0 or ny < 0 or nx >= W or ny >= H:
                continue
            j = ny * W + nx
            if bll[j]:
                continue
            if d >= 4 and (bll[y * W + nx] or bll[ny * W + x]):
                continue
            sv = sfl[j]
            ng = gc + (cost if not sv else cost * (SOFT if sv == 1 else 14.0))
            ns = base + j
            if ng < best[ns] - 1e-6:
                best[ns] = ng
                came[ns] = st
                heapq.heappush(heap, (ng + HEUR * hmap[j], ng, ns))
        if allow_via and not vb[i]:
            for l2 in range(NL):
                if l2 != l and not bl[l2][i]:
                    ng = gc + VIA_COST
                    ns = l2 * HW + i
                    if ng < best[ns] - 1e-6:
                        best[ns] = ng
                        came[ns] = st
                        heapq.heappush(heap, (ng + HEUR * hmap[i], ng, ns))
    if end is None:
        return None
    path, st = [], end
    while True:
        l_, i_ = divmod(st, HW)
        path.append((l_, i_ % W, i_ // W))
        if st not in came:
            break
        st = came[st]
    path.reverse()
    # straighten: replace runs of cells by straight segments wherever the straight line is free (and crosses no more plane than before)
    def clear(l, a, b):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2) + 1
        xs = np.rint(np.linspace(a[0], b[0], n)).astype(int)
        ys = np.rint(np.linspace(a[1], b[1], n)).astype(int)
        xf, yf = np.floor(np.linspace(a[0], b[0], n)).astype(int), np.floor(np.linspace(a[1], b[1], n)).astype(int)
        bk = blocked[l]
        return not (bk[ys, xs].any() or bk[yf, xf].any() or bk[np.minimum(yf + 1, H - 1), np.minimum(xf + 1, W - 1)].any()
                    or bk[yf, np.minimum(xf + 1, W - 1)].any() or bk[np.minimum(yf + 1, H - 1), xf].any() or win.soft[l][ys, xs].any() or rzone[l][ys, xs].any())
    out, k = [path[0]], 0
    while k < len(path) - 1:
        l = path[k][0]
        if path[k + 1][0] != l:
            out.append(path[k + 1])
            k += 1
            continue
        e = k + 1
        while e < len(path) - 1 and path[e + 1][0] == l:
            e += 1
        lo, hi = k + 1, e                                   # farthest cell of this layer run that is in line of sight
        j = k + 1
        step = max(1, (e - k) // 2)
        cand = e
        while cand > k + 1 and not clear(l, path[k][1:], path[cand][1:]):
            cand = k + 1 + (cand - k - 1) * 2 // 3 if cand - k > 3 else cand - 1
        out.append(path[cand])
        k = cand
    return out


def pt_dist(pts, it):
    """Distance from each point to the copper of an item (0 inside)."""
    g = it.geom
    if g[0] == "circ":
        return np.maximum(np.hypot(pts[:, 0] - g[1], pts[:, 1] - g[2]) - g[3], 0.0)
    if g[0] == "seg":
        dx, dy = g[3] - g[1], g[4] - g[2]
        d2 = max(dx * dx + dy * dy, 1e-12)
        t = np.clip(((pts[:, 0] - g[1]) * dx + (pts[:, 1] - g[2]) * dy) / d2, 0, 1)
        return np.maximum(np.hypot(pts[:, 0] - g[1] - t * dx, pts[:, 1] - g[2] - t * dy) - g[5] / 2, 0.0)
    p = g[1]
    x0, y0 = p[:, 0][None, :], p[:, 1][None, :]
    dx, dy = np.roll(p[:, 0], -1)[None, :] - x0, np.roll(p[:, 1], -1)[None, :] - y0
    d2 = np.maximum(dx * dx + dy * dy, 1e-12)
    out = np.empty(len(pts))
    for k in range(0, len(pts), 128):
        px, py = pts[k:k + 128, 0][:, None], pts[k:k + 128, 1][:, None]
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / d2, 0, 1)
        out[k:k + 128] = np.hypot(px - x0 - t * dx, py - y0 - t * dy).min(1)
    out[inpoly(p, pts)] = 0.0
    return out


def exact(win, net, path, w, vd, level, myrefs, own_pads, ignore=()):
    """Exact clearance check of a path against every obstacle in the window.  Returns the grid cells (layer, ix, iy) that break a rule."""
    bad = []
    skip = {id(it) for it in ignore}
    for l in range(NL):
        pts, rad, pad_ok = [], [], []
        for (l1, ix, iy), (l2, jx, jy) in zip(path, path[1:]):
            if l1 != l2:
                pts.append(np.array([[win.x0 + ix * G, win.y0 + iy * G]]))          # a via is on every layer
                rad.append(np.array([vd / 2]))
                pad_ok.append(np.array([False]))
            elif l1 == l:
                n = int(max(abs(jx - ix), abs(jy - iy)) * 2) + 2
                pts.append(np.column_stack([win.x0 + np.linspace(ix, jx, n) * G, win.y0 + np.linspace(iy, jy, n) * G]))
                rad.append(np.full(n, w / 2))
                pad_ok.append(np.ones(n, bool))
        if not pts:
            continue
        pts, rad, pad_ok = np.vstack(pts), np.concatenate(rad), np.concatenate(pad_ok)
        exempt = np.zeros(len(pts), bool)                    # inside the net's own pad a track no wider than the pad adds no copper
        for it in own_pads:
            if l in it.layers and min(it.bbox[2] - it.bbox[0], it.bbox[3] - it.bbox[1]) + 0.06 >= w:
                exempt |= inpoly(it.geom[1], pts) & pad_ok
        outer = l in (0, NL - 1)
        x0, y0, x1, y1 = pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()
        viol = np.zeros(len(pts), bool)
        for it in win.items:
            if l not in it.layers or id(it) in skip:
                continue
            c = clr(net, it, outer, level, myrefs)
            if c is None or c == "soft":
                continue
            vs = c == "viasoft"
            if vs:
                c = HV_GAP
            m = c + rad.max()
            if it.bbox[0] > x1 + m or it.bbox[2] < x0 - m or it.bbox[1] > y1 + m or it.bbox[3] < y0 - m:
                continue
            v = pt_dist(pts, it) < c + rad + 0.002
            viol |= (v & pad_ok) if vs else v
        viol &= ~exempt
        ex = np.minimum(np.minimum(pts[:, 0] - EDGE[0], EDGE[2] - pts[:, 0]), np.minimum(pts[:, 1] - EDGE[1], EDGE[3] - pts[:, 1]))
        viol |= ex < 0.5 + rad
        for x, y in pts[viol]:
            bad.append((l, int(round((x - win.x0) / G)), int(round((y - win.y0) / G))))
    return bad


def find(win, lab, net, w, vd, allow_via, own_pads, heur, level, myrefs, rip=False):
    """Search, then check exactly; cells that fail are ruled out and the search repeated."""
    for _ in range(10):
        path = search(win, lab, w, vd, allow_via, own_pads, heur)
        if not path:
            return None, []
        ripped = conflicts(win, path, w, vd) if rip else []
        bad = exact(win, net, path, w, vd, level, myrefs, own_pads, ripped)
        if not bad:
            return path, ripped
        for l, ix, iy in bad:
            win.extra[l][max(iy - 1, 0):iy + 2, max(ix - 1, 0):ix + 2] = True
    return None, []


def conflicts(win, path, w, vd):
    """Tracks and vias of other nets that the new path comes too close to (only in a window built with rip)."""
    out = []
    pts = {l: [] for l in range(NL)}
    vias = []
    for (l, ix, iy), (l2, jx, jy) in zip(path, path[1:]):
        if l != l2:
            vias.append((win.x0 + ix * G, win.y0 + iy * G))
            continue
        n = int(max(abs(jx - ix), abs(jy - iy))) + 1
        pts[l].append(np.column_stack([win.x0 + np.linspace(ix, jx, n) * G, win.y0 + np.linspace(iy, jy, n) * G]))

    def dist(it, p):
        g = it.geom
        if g[0] == "circ":
            return np.hypot(p[:, 0] - g[1], p[:, 1] - g[2]) - g[3]
        dx, dy = g[3] - g[1], g[4] - g[2]
        d2 = max(dx * dx + dy * dy, 1e-12)
        t = np.clip(((p[:, 0] - g[1]) * dx + (p[:, 1] - g[2]) * dy) / d2, 0, 1)
        return np.hypot(p[:, 0] - g[1] - t * dx, p[:, 1] - g[2] - t * dy) - g[5] / 2
    for it in win.rippable:
        hit = False
        for l in it.layers:
            if pts[l] and (dist(it, np.vstack(pts[l])) < ROUTER_CLEARANCE + w / 2 + SAFE).any():
                hit = True
        if vias and (dist(it, np.array(vias)) < ROUTER_CLEARANCE + vd / 2 + SAFE).any():
            hit = True
        if hit:
            out.append(it)
    return out


def commit(win, path, net, w, vd):
    """Path cells to tracks and vias on the board and in ITEMS."""
    code = board.FindNet(net)
    new = []
    xy = lambda ix, iy: (round(win.x0 + ix * G, 4), round(win.y0 + iy * G, 4))
    length = 0.0
    for (l, ix, iy), (l2, jx, jy) in zip(path, path[1:]):
        if l2 != l:
            x, y = xy(ix, iy)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
            v.SetWidth(pcbnew.FromMM(vd))
            v.SetDrill(pcbnew.FromMM(DRILL[vd]))
            v.SetLayerPair(CU[0], CU[-1])
            v.SetNet(code)
            board.Add(v)
            new.append(It("via", net, ALL, ("circ", x, y, vd / 2), obj=v))
            continue
        (xa, ya), (xb, yb) = xy(ix, iy), xy(jx, jy)
        if (xa, ya) == (xb, yb):
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(xa), pcbnew.FromMM(ya)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(xb), pcbnew.FromMM(yb)))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(CU[l])
        t.SetNet(code)
        board.Add(t)
        new.append(It("track", net, (l,), ("seg", xa, ya, xb, yb, w), obj=t))
        length += math.hypot(xb - xa, yb - ya)
    ITEMS.extend(new)
    return new, length


def closest(a_items, others):
    pa = np.vstack([samples(it) for it in a_items])
    best = (1e9, None, None)
    for it in others:
        pb = samples(it)
        if it.bbox[0] - best[0] > pa[:, 0].max() or it.bbox[2] + best[0] < pa[:, 0].min() or it.bbox[1] - best[0] > pa[:, 1].max() or it.bbox[3] + best[0] < pa[:, 1].min():
            continue
        for chunk in range(0, len(pa), 2000):
            d = np.hypot(pa[chunk:chunk + 2000, None, 0] - pb[None, :, 0], pa[chunk:chunk + 2000, None, 1] - pb[None, :, 1])
            k = int(d.argmin())
            if d.flat[k] < best[0]:
                i, j = divmod(k, len(pb))
                best = (float(d.flat[k]), pa[chunk + i], pb[j])
    return best


def net_items(n):
    return [it for it in ITEMS if it.net == n and it.kind in ("pad", "track", "via", "zone")]


def undo(new, ripped):
    for it in new:
        board.Remove(it.obj)
        if it in ITEMS:
            ITEMS.remove(it)
    for it in ripped:
        board.Add(it.obj)
        ITEMS.append(it)


def route_net(net, cls, log, rip=None, sink=None):
    cname, _ = net_class(net, grp(net))
    power = cname == "power_node"
    widths = WIDTHS[cname]
    stuck, done = set(), 0
    while True:
        live = [c for c in cls if id(c) not in stuck]
        if len(cls) < 2 or not live:
            break
        a = min(live, key=lambda c: sum(len(samples(it)) for it in c))
        others = [it for c in cls if c is not a for it in c]
        dist, pa, pb = closest(a, others)
        if pa is None:
            stuck.add(id(a))
            continue
        myrefs = {it.ref for it in a + others if it.kind == "pad"}        # the parts this net connects to: their own pad spacing governs next to them
        own_pads = [it for it in a + others if it.kind == "pad"]
        tap = power and not any(it.kind == "zone" or (it.kind == "pad" and len(it.layers) > 1) for it in a)   # a small part hanging on a power node, not a load path
        wl = (0.8, 0.5) if tap else widths
        if power and not tap and dist > 40:
            stuck.add(id(a))
            log.append(dict(net=net, cls=cname, ok=False, at=[round(float(pa[0]), 1), round(float(pa[1]), 1)], gap=round(dist, 1), why="load-current link too long for a track"))
            print(f"   FAILED {net}: load-current pieces {dist:.0f} mm apart at ({pa[0]:.1f},{pa[1]:.1f})", flush=True)
            continue
        plan = [(lv, w) for w in wl for lv in (0, 1)] if (power and not tap) else [(lv, w) for lv in (0, 1, 2) for w in wl]
        ok = None
        cache = {}
        t0 = time.time()
        for lv, w in plan:
            vd = 1.0 if w >= 0.8 else VIA_SMALL
            for mg in (MARGINS + (32.0,) if dist > 40 else MARGINS):          # a long link may have to go round the island
                if time.time() - t0 > BUDGET * (150 if dist < 25 else 420):
                    break
                if dist > 40 and (MARGINS[1] < mg < 32.0 or mg > 32.0):
                    continue
                key = (lv, mg)
                if key not in cache:
                    box = (min(pa[0], pb[0]) - mg, min(pa[1], pb[1]) - mg, max(pa[0], pb[0]) + mg, max(pa[1], pb[1]) + mg)
                    if (box[2] - box[0]) * (box[3] - box[1]) > 160 * 160:
                        cache[key] = None
                    else:
                        win = Win(net, box, lv, myrefs)
                        cache[key] = (win, win.labels([a] + [c for c in cls if c is not a]))
                    if len(cache) > 2:
                        cache.pop(next(iter(cache)))
                if cache.get(key) is None:
                    continue
                win, lab = cache[key]
                path, _ = find(win, lab, net, w, vd, (not power) or tap or w <= 1.2, [it for it in own_pads if it in win.items], 2.0 if dist < 25 else 5.0, lv, myrefs)
                if path:
                    ok = (win, lab, path, w, vd, lv, mg)
                    break
            if ok:
                break
        ripped = []
        if not ok and rip is not None and (tap or not power):      # last resort: take up tracks of other nets that are in the way and route those again
            for lv, w in [(lv, w) for lv in (0, 1, 2) for w in wl]:
                vd = 1.0 if w >= 0.8 else VIA_SMALL
                for mg in MARGINS[:2]:
                    box = (min(pa[0], pb[0]) - mg, min(pa[1], pb[1]) - mg, max(pa[0], pb[0]) + mg, max(pa[1], pb[1]) + mg)
                    if (box[2] - box[0]) * (box[3] - box[1]) > 160 * 160:
                        continue
                    win = Win(net, box, lv, myrefs, rip=rip["done"])
                    lab = win.labels([a] + [c for c in cls if c is not a])
                    path, ripped = find(win, lab, net, w, vd, True, [it for it in own_pads if it in win.items], 2.0 if dist < 25 else 5.0, lv, myrefs, rip=True)
                    if path:
                        ok = (win, lab, path, w, vd, lv, mg)
                        break
                if ok:
                    break
            if ok and ripped:                                 # take the pieces up, lay the new track, lay the displaced nets again; undo all of it if any of them fails
                rnets = sorted({it.net for it in ripped})
                before = {n: len(clusters_of(net_items(n))) for n in rnets}
                for it in ripped:
                    board.Remove(it.obj)
                    ITEMS.remove(it)
                trial, _ = commit(ok[0], ok[2], net, ok[3], ok[4])
                sub = []
                good = True
                for n in rnets:
                    cn = clusters_of(net_items(n))
                    route_net(n, cn, [], None, sub)
                    if len(cn) > before[n]:
                        good = False
                        break
                undo(trial, [])
                if not good:
                    undo(sub, ripped)
                    ok, ripped = None, []
                else:
                    rip["count"] = rip.get("count", 0) + len(rnets)
        if not ok:
            stuck.add(id(a))
            log.append(dict(net=net, cls=cname, ok=False, at=[round(float(pa[0]), 1), round(float(pa[1]), 1)], gap=round(dist, 1)))
            print(f"   FAILED {net} at ({pa[0]:.1f},{pa[1]:.1f}), gap {dist:.1f} mm", flush=True)
            continue
        win, lab, path, w, vd, lv, mg = ok
        hit = int(lab[path[-1][0]][path[-1][2], path[-1][1]])
        b = [c for c in cls if c is not a][hit - 2]
        new, length = commit(win, path, net, w, vd)
        if sink is not None:
            sink.extend(new)
        nv = sum(1 for it in new if it.kind == "via")
        soft = sum(math.hypot(q[1] - p[1], q[2] - p[2]) for p, q in zip(path, path[1:]) if p[0] == q[0] and win.soft[p[0]][(p[2] + q[2]) // 2, (p[1] + q[1]) // 2]) * G
        for it in new:
            it.pts = None
        merged = a + b + new
        cls[:] = [c for c in cls if c is not a and c is not b] + [merged]
        done += 1
        log.append(dict(net=net, cls=cname, ok=True, tap=bool(tap), width=w, level=lv, length=round(length, 1), vias=nv, plane_crossed_mm=round(soft, 1), layers=sorted({p[0] for p in path}),
                        at=[round(float(pa[0]), 1), round(float(pa[1]), 1)]))
        if ripped:
            log[-1]["ripped"] = sorted({it.net for it in ripped})
        note = (" tap" if tap else "") + (f" (took up {len(ripped)} pieces of {', '.join(sorted({it.net for it in ripped}))})" if ripped else "") + ("" if w == wl[0] else f" width {w}") + ("" if lv == 0 else f" level {lv}") + (f" crosses {soft:.1f} mm of plane" if soft > 0.5 else "")
        print(f"   {net}: {length:.1f} mm, {nv} vias{note}", flush=True)
    return done


def main():
    load_items()
    by_net = collections.defaultdict(list)
    for it in ITEMS:
        if it.net and it.kind in ("pad", "track", "via", "zone"):
            by_net[it.net].append(it)
    todo, total = {}, 0
    for net, items in by_net.items():
        cl = clusters_of(items)
        if len(cl) > 1:
            todo[net] = cl
            total += len(cl) - 1
    board.BuildConnectivity()
    print(f"{which}: {total} open connections in {len(todo)} nets by this script's count; KiCad counts {board.GetConnectivity().GetUnconnectedCount(False)}", flush=True)
    if DRY:
        print(", ".join(f"{n} {len(c) - 1}" for n, c in sorted(todo.items(), key=lambda kv: -len(kv[1]))))
        return
    log, done, last_save = [], 0, [time.time()]
    rip = dict(done=set(), queue=set()) if "--rip" in sys.argv else None
    order = sorted(todo, key=lambda n: (POWER.match(n) is not None, len(todo[n])))
    for net in order:
        if ONLY and not ONLY.search(net):
            continue
        done += route_net(net, clusters_of(net_items(net)) if rip else todo[net], log, rip)
        if time.time() - last_save[0] > 600:                # keep what has been done if the run is stopped
            pcbnew.SaveBoard(PCB + ".part", board)
            last_save[0] = time.time()
    if not any(g.GetName() == "stitch" for g in board.Groups()):     # the fixed stubs and vias form a group so that the rule check can tell them apart
        grp_ = pcbnew.PCB_GROUP(board)
        grp_.SetName("stitch")
        board.Add(grp_)
        for t in board.GetTracks():
            if t.IsLocked():
                grp_.AddItem(t)
    for z in [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "fence"]:
        board.Remove(z)                     # autorouter aids; the clearances are applied directly here and checked by pcb_drc.py and pcb_check.py
    pcbnew.SaveBoard(PCB, board)
    lp = os.path.join(HERE, "sst10kva", which + "_patch.json")
    old = json.load(open(lp)) if os.path.exists(lp) else []
    json.dump(old + log, open(lp, "w"), indent=0)
    fill = "import sys, pcbnew\nb = pcbnew.LoadBoard(sys.argv[1])\npcbnew.ZONE_FILLER(b).Fill(b.Zones())\nb.BuildConnectivity()\npcbnew.SaveBoard(sys.argv[1], b)\nprint(b.GetConnectivity().GetUnconnectedCount(False))"
    left = subprocess.run([sys.executable, "-c", fill, PCB], capture_output=True, text=True).stdout.strip().splitlines()[-1:]
    print(f"{which}: {done} connections closed, {sum(1 for e in log if not e['ok'])} failed; after re-pouring the planes KiCad counts {left} open")


if __name__ == "__main__":
    main()
