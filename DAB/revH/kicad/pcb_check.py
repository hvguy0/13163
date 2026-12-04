#!/usr/bin/env python3
"""Measures the copper spacing actually achieved between isolation groups:  python3 pcb_check.py main|card

Samples every track, via, pad and filled plane, layer by layer, and reports the smallest gap between
  - SELV copper and anything that is not SELV,
  - two different floating gate-drive domains.
Pads of one and the same part (an isolator bridging the barrier) are reported separately: that distance is the part's own.
This is a geometric measurement on the board file, not a design-rule check and not a creepage assessment (slots, coating and
inner-layer rules are not considered).  Sampling pitch 0.25 mm, so figures are good to about 0.3 mm.
"""
import collections
import os
import sys

import numpy as np
import pcbnew
from scipy.spatial import cKDTree

from pcb_iso import iso_group

HERE = os.path.dirname(os.path.abspath(__file__))
which = sys.argv[1] if len(sys.argv) > 1 else "main"
board = pcbnew.LoadBoard(os.path.join(HERE, "sst10kva", "sst10kva.kicad_pcb" if which == "main" else "sst10kva_card.kicad_pcb"))
mm = pcbnew.ToMM
STEP = 0.25
pts = collections.defaultdict(list)       # layer -> (x, y, radius, group, net, owner)
layers = [l for l in board.GetEnabledLayers().CuStack()]


def seg(layer, x0, y0, x1, y1, r, net, owner):
    n = max(1, int(np.hypot(x1 - x0, y1 - y0) / STEP))
    g = iso_group(net)
    for k in range(n + 1):
        pts[layer].append((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, r, g, net, owner))


for t in board.GetTracks():
    net = t.GetNetname()
    if not net:
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        for l in layers:
            seg(l, mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth()) / 2, net, "via")
    else:
        seg(t.GetLayer(), mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()) / 2, net, "track")
for fp in board.GetFootprints():
    for pad in fp.Pads():
        net = pad.GetNetname()
        if not net:
            continue
        b = pad.GetBoundingBox()
        x0, y0, x1, y1 = mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())
        r = min(x1 - x0, y1 - y0) / 2
        for l in layers:
            if pad.IsOnLayer(l):
                seg(l, x0 + r, y0 + r, x1 - r, y1 - r, r, net, fp.GetReference())
for z in board.Zones():
    if z.GetIsRuleArea() or not z.GetNetname():
        continue
    for l in layers:
        if not z.IsOnLayer(l):
            continue
        poly = z.GetFilledPolysList(l)
        for i in range(poly.OutlineCount()):
            o = poly.Outline(i)
            n = o.PointCount()
            for k in range(n):
                a, b = o.CPoint(k), o.CPoint((k + 1) % n)
                seg(l, mm(a.x), mm(a.y), mm(b.x), mm(b.y), 0.0, z.GetNetname(), "plane")

worst = {"SELV to anything else": [], "SELV to anything else, across one part": [], "gate-drive domain to another domain": []}
for l, items in pts.items():
    xy = np.array([(p[0], p[1]) for p in items])
    rad = np.array([p[2] for p in items])
    grp = np.array([p[3] for p in items])
    for label, sel_a, sel_b in (("SELV", grp == "SELV", grp != "SELV"), ("DOM", (grp != "SELV") & (grp != "HV"), (grp != "SELV") & (grp != "HV"))):
        ia, ib = np.nonzero(sel_a)[0], np.nonzero(sel_b)[0]
        if not len(ia) or not len(ib):
            continue
        tree = cKDTree(xy[ib])
        for i in ia:
            for j in tree.query_ball_point(xy[i], 9.0 + rad[i]):
                j = ib[j]
                if label == "DOM" and grp[i] >= grp[j]:
                    continue
                gap = float(np.hypot(*(xy[i] - xy[j])) - rad[i] - rad[j])
                a, b = items[i], items[j]
                same = a[5] == b[5] and a[5] not in ("via", "track", "plane")
                key = "gate-drive domain to another domain" if label == "DOM" else "SELV to anything else, across one part" if same else "SELV to anything else"
                worst[key].append((round(gap, 2), a[4], a[5], b[4], b[5], board.GetLayerName(l), round(a[0], 1), round(a[1], 1)))
print(f"=== {which} board: smallest copper gaps between isolation groups (search radius 9 mm) ===")
for key, lst in worst.items():
    if not lst:
        print(f"{key}: nothing closer than 9 mm")
        continue
    lst.sort()
    seen, shown = set(), 0
    print(f"{key}: minimum {lst[0][0]:.2f} mm")
    for gap, n1, o1, n2, o2, layer, x, y in lst:
        k = (n1, n2, o1, o2)
        if k in seen:
            continue
        seen.add(k)
        print(f"    {gap:5.2f} mm  {n1} ({o1})  to  {n2} ({o2})  on {layer} at KiCad ({x}, {y})")
        shown += 1
        if shown == 6:
            break
