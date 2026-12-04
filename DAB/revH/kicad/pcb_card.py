#!/usr/bin/env python3
"""Plug-in control and gate-drive card:  python3 pcb_card.py   ->  sst10kva/sst10kva_card.kicad_pcb

The card stands on the power board.  Along its lower edge sits one two-row header per isolated gate-drive domain; the gate drivers and the
isolated supplies straddle a barrier 26 to 31 mm above that edge; everything above the barrier, and the whole end with the SELV header, is SELV.
Card coordinates: u along the card (u = y of the power board + 50), v up from the lower edge.
"""
import os

from pcb_geom import *

WHICH, N_CU, THICK, FX0, FY1 = "CARD", 4, CARD_T, 0.0, CARD_H
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pcb_lib.py")).read())

L, H = CARD_L, CARD_H
for u in (8.0, L / 2 + 4, L - 8.0):
    hole(u, H - 5.0, 3.2, "H_M3")              # bracket holes along the top edge

# ---- headers on the lower edge: pins point down into the sockets of the power board
for name, (y0, rows) in SOCK.items():
    ref = CONNECTORS[name][1]
    fp = add(ref)
    best = None
    for rot in (0.0, 90.0, 180.0, 270.0):
        fp.SetOrientationDegrees(rot)
        b = bbox(fp)
        down = (b[1] + b[3]) / 2 - np.mean([pcbnew.ToMM(p.GetPosition().y) for p in fp.Pads()])     # pins overhang the pads toward the edge
        if best is None or down > best[0]:
            best = (down, rot)
    fp.SetOrientationDegrees(best[1])
    u1 = y0 + (rows - 1) * 2.54 - CARD_U0      # pin 1 mates with the socket pin of highest y
    pad1 = next(p for p in fp.Pads() if p.GetNumber() == "1")
    d = K(u1, 4.0) - pad1.GetPosition()
    fp.SetPosition(fp.GetPosition() + d)
    pad3 = next(p for p in fp.Pads() if p.GetNumber() == "3")
    assert pad3.GetPosition().x < pad1.GetPosition().x, "header pin order does not run toward lower u"
    b = bbox(fp)
    o = (b[0] - 0.3, b[1] - 0.3, b[2] + 0.3, min(b[3], OFFY + H) + 0.3)
    obstacles.append(o)
    block_both(o)
    where[ref] = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)

# ---- barrier with the drivers and isolated supplies across it; moats between the domains
todo = [r for r in by_ref if r not in placed]
items_front, items_back = [], []
for dom, (a, b_) in REGION.items():
    drv = sorted((r for r in todo if prefix(r) == "U" and dom in groups_of(r) and "SELV" in groups_of(r)), key=refnum)
    sup = [r for r in todo if prefix(r) == "PS" and dom in groups_of(r)]
    assert 1 <= len(drv) <= 2 and len(sup) == 1, (dom, drv, sup)
    items_front.append((drv[0], a + 1.0))
    if len(drv) == 2:
        items_back.append((drv[1], a + 1.0))
    items_front.append((sup[0], a + 13.5))
lo_v, hi_v = V_BARRIER - W_BARRIER / 2, V_BARRIER + W_BARRIER / 2
barrier("h", +1, V_BARRIER, SELV_COL, L, items_front, width=W_BARRIER)
use_side(True)
for ref, ts in items_back:
    straddle(ref, "h", +1, V_BARRIER, ts)
use_side(False)
edges = [SELV_COL] + [v for ab in REGION.values() for v in ab] + [L]
for a, b_ in zip(edges[0::2], edges[1::2]):
    rule_area(a, 0.0, b_, lo_v)                 # between domains (and between the SELV end and the first domain)

# ---- parts of each domain below the barrier, front first, then back
iso = lambda r: groups_of(r) - {"SELV"}
for dom, (a, b_) in REGION.items():
    refs = [r for r in by_ref if r not in placed and iso(r) == {dom}]
    left = pack(refs, a + 0.4, 6.8, b_ - 0.4, lo_v - 0.3, first="top", groups=[refs], quiet=True)
    if left:
        use_side(True)
        left = pack(left, a + 0.4, 0.8, b_ - 0.4, lo_v - 0.3, first="top", groups=[left])
        use_side(False)
    assert not left, (dom, left)
    zone(f"COM_{dom}", "In1", a + 0.4, 0.5, b_ - 0.4, lo_v - 0.4, clearance=0.4)

# ---- SELV: above the barrier and in the end column
selv = [r for r in by_ref if r not in placed]
assert all(not iso(r) for r in selv), [r for r in selv if iso(r)][:5]
gs = sorted(subclusters(sorted(selv, key=lambda r: -area(r))), key=lambda g: -max(area(r) for r in g))
left = pack(selv, 0.5, hi_v + 0.4, L - 0.5, H - 0.5, first="left", groups=gs, wx=3.0, quiet=True)
if left:
    left = pack(left, 0.5, 6.8, SELV_COL - 0.4, hi_v + 0.4, first="left", groups=[left], quiet=True)
if left:
    use_side(True)
    left = pack(left, 0.5, hi_v + 0.4, L - 0.5, H - 0.5, first="left", groups=[left])
    use_side(False)
assert not left, left
for net, layer in (("DGND", "In1"), ("+3V3", "In2")):
    zone(net, layer, 0.5, hi_v + 0.3, L - 0.5, H - 0.5, clearance=0.3)
    zone(net, layer, 0.5, 0.5, SELV_COL - 0.3, hi_v + 0.3, clearance=0.3)
text(pcbnew.F_SilkS, SELV_COL + 2, V_BARRIER - 0.8, "ISOLATION BARRIER - SELV above, gate-drive domains below", 1.2)
json.dump(RULE_AREAS, open(os.path.join(PRJ, "card_rule_areas.json"), "w"))
finish(os.path.join(PRJ, "sst10kva_card.kicad_pcb"), "SST10KVA rev H  PLUG-IN CONTROL AND GATE-DRIVE CARD  FIRST-PASS LAYOUT - NOT FOR FABRICATION", 0.0, 0.0, L, H)
