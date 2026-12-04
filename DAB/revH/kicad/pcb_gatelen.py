#!/usr/bin/env python3
"""Gate-path lengths from the routed boards: for every GON_x and GOFF_x net, the copper path length from the driver's gate
resistors on the card to the card header, and from the socket on the power board to each device's gate resistor.
Where a branch is not routed the straight (Manhattan) distance is used and flagged.  Writes sst10kva/gate_lengths.json."""
import heapq, json, os, re
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "sst10kva")
CONN = json.load(open(os.path.join(P, "connectors.json")))
SOCK = {v[0] for v in CONN.values()}; HEAD = {v[1] for v in CONN.values()}
mm = pcbnew.ToMM


def paths(board, net, src_refs):
    """Shortest copper length from any pad of src_refs on the net to every other pad on the net."""
    nodes, adj = {}, {}
    def nid(p):
        k = (round(mm(p.x), 2), round(mm(p.y), 2)); nodes.setdefault(k, len(nodes)); return nodes[k]
    def link(a, b, w):
        adj.setdefault(a, []).append((b, w)); adj.setdefault(b, []).append((a, w))
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.GetClass() == "PCB_VIA":
            nid(t.GetPosition())
        else:
            link(nid(t.GetStart()), nid(t.GetEnd()), mm(t.GetLength()))
    pads = [(fp.GetReference(), pad) for fp in board.GetFootprints() for pad in fp.Pads() if pad.GetNetname() == net]
    pnode = {}
    for ref, pad in pads:
        c = pad.GetPosition(); n = nid(c); pnode[(ref, pad.GetNumber())] = n
        bb = pad.GetBoundingBox()
        for k, i in list(nodes.items()):                     # track ends inside the pad join it
            if i != n and bb.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(k[0]), pcbnew.FromMM(k[1]))):
                link(n, i, ((k[0] - mm(c.x)) ** 2 + (k[1] - mm(c.y)) ** 2) ** 0.5)
    src = [n for (ref, _), n in pnode.items() if ref in src_refs]
    dist = {n: 0.0 for n in src}; pq = [(0.0, n) for n in src]
    while pq:
        d, n = heapq.heappop(pq)
        if d > dist.get(n, 1e9):
            continue
        for m_, w in adj.get(n, []):
            if d + w < dist.get(m_, 1e9):
                dist[m_] = d + w; heapq.heappush(pq, (d + w, m_))
    inv = {i: k for k, i in nodes.items()}
    sx, sy = inv[src[0]] if src else (0, 0)
    out = {}
    for (ref, num), n in pnode.items():
        if ref in src_refs:
            continue
        x, y = inv[n]
        out[ref] = dict(mm=round(dist[n], 1), routed=True) if n in dist else dict(mm=round(abs(x - sx) + abs(y - sy), 1), routed=False)
    return out


main = pcbnew.LoadBoard(os.path.join(P, "sst10kva.kicad_pcb"))
card = pcbnew.LoadBoard(os.path.join(P, "sst10kva_card.kicad_pcb"))
res = {}
for net in sorted({p.GetNetname() for fp in main.GetFootprints() for p in fp.Pads() if p.GetNetname().startswith(("GON_", "GOFF_"))}):
    m_ = {r: v for r, v in paths(main, net, SOCK).items() if r.startswith("R")}          # the per-device resistors
    c_ = {r: v for r, v in paths(card, net, HEAD).items() if r.startswith("U")}          # the driver
    res[net] = dict(card_mm=max((v["mm"] for v in c_.values()), default=None), card_routed=all(v["routed"] for v in c_.values()),
                    main=sorted(([v["mm"], v["routed"]] for v in m_.values())))
    print(net, "card", res[net]["card_mm"], res[net]["card_routed"], "main", res[net]["main"])
json.dump(res, open(os.path.join(P, "gate_lengths.json"), "w"), indent=1)
