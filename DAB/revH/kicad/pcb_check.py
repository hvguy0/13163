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

# ------------------------------------------------------------------ rules of pcb_rules.py: track widths, planes for power nodes, functional spacing
from pcb_rules import HV_GAP, INNER_GAP, POWER, net_class

narrow = collections.Counter()
count = collections.Counter()
for t in board.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T or not t.GetNetname():
        continue
    cls, w = net_class(t.GetNetname(), iso_group(t.GetNetname()))
    if which == "card" and cls == "signal":
        w = __import__("pcb_rules").CARD_SIGNAL
    count[cls] += 1
    if mm(t.GetWidth()) < min(w, 0.8 if t.IsLocked() else w) - 0.005:
        narrow[(cls, t.GetNetname(), round(mm(t.GetWidth()), 2))] += 1
print("\n=== track widths against pcb_rules.py ===")
for name, _, w, amps in __import__("pcb_rules").CLASSES:
    print(f"    {name:12s} rule {w:.1f} mm   {count[name]:5d} segments")
print("segments narrower than their class:", sum(narrow.values()), dict(list(narrow.items())[:8]) if narrow else "")
by_cls = collections.defaultdict(lambda: [0, 0.0, 99.0])
for (c_, n_, w_), k_ in narrow.items():
    by_cls[c_][0] += k_
    by_cls[c_][2] = min(by_cls[c_][2], w_)
print("    by class (segments, narrowest mm):", {c_: (v[0], v[2]) for c_, v in by_cls.items()})
zoned = {z.GetNetname() for z in board.Zones() if not z.GetIsRuleArea()}
power = sorted({p.GetNetname() for fp in board.GetFootprints() for p in fp.Pads() if POWER.match(p.GetNetname())})
print("power nodes on this board:", len(power), "  without a plane:", [n for n in power if n not in zoned])

if which == "main":
    src = collections.defaultdict(set)      # gate-drive domain -> its own source node(s)
    for fp in board.GetFootprints():
        pads = {p.GetNumber(): p.GetNetname() for p in fp.Pads()}
        if pads.get("4", "").startswith("G_Q"):
            src[iso_group(pads["4"])].add(pads["2"])

    def pot(net, g):
        """Potential group for the functional-spacing check: a power node, a gate-drive domain, or None (not checked)."""
        if POWER.match(net):
            return net
        return g if g not in ("SELV", "HV") else None

    outer = {board.GetLayerName(pcbnew.F_Cu), board.GetLayerName(pcbnew.B_Cu)}
    print(f"\n=== functional spacing between different power nodes, and between a gate-drive domain and a foreign power node ===")
    print(f"    rule: {HV_GAP} mm on outer layers, {INNER_GAP} mm on inner layers; pads of one and the same part are listed separately")
    for l, items in pts.items():
        lname = board.GetLayerName(l)
        lim = HV_GAP if lname in outer else INNER_GAP
        P = [pot(p[4], p[3]) for p in items]
        idx = [i for i, p_ in enumerate(P) if p_]
        xy = np.array([(items[i][0], items[i][1]) for i in idx])
        rad = np.array([items[i][2] for i in idx])
        tree = cKDTree(xy)
        bad, part = {}, {}
        for a_, b_ in tree.query_pairs(lim + 2 * float(rad.max())):
            i, j = idx[a_], idx[b_]
            if P[i] == P[j] or P[j] in src.get(P[i], ()) or P[i] in src.get(P[j], ()):
                continue
            gap = float(np.hypot(*(xy[a_] - xy[b_])) - rad[a_] - rad[b_])
            if gap >= lim - 0.05:
                continue
            A, B = items[i], items[j]
            same = A[5] == B[5] and A[5] not in ("via", "track", "plane")
            key = tuple(sorted(((A[4], A[5]), (B[4], B[5]))))
            d = part if same else bad
            if key not in d or gap < d[key][0]:
                d[key] = (round(gap, 2), round(A[0], 1), round(A[1], 1))
        print(f"  {lname}: {len(bad)} pairs under {lim} mm" + (f", smallest {min(v[0] for v in bad.values()):.2f} mm" if bad else "") + f";  across one part: {len(part)}" + (f", smallest {min(v[0] for v in part.values()):.2f} mm" if part else ""))
        for key, v in sorted(bad.items(), key=lambda kv: kv[1])[:6]:
            print(f"      {v[0]:5.2f} mm  {key[0][0]} ({key[0][1]})  to  {key[1][0]} ({key[1][1]})  at KiCad ({v[1]}, {v[2]})")
