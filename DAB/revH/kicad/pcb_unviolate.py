#!/usr/bin/env python3
"""Takes up the tracks KiCad's rule check reports for a clearance error, so pcb_patch.py can lay them again:

    python3 pcb_drc.py card && python3 pcb_unviolate.py card && python3 pcb_patch.py card

Of the two items of each error the track is removed (the shorter one if both are tracks); pads and vias stay."""
import os
import re
import sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
which = sys.argv[1]
stem = "sst10kva" if which == "main" else "sst10kva_card"
PCB = os.path.join(HERE, "sst10kva", stem + ".kicad_pcb")
rpt = open(os.path.join(HERE, "sst10kva", stem + "_drc.rpt")).read()
board = pcbnew.LoadBoard(PCB)
tracks = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and not t.IsLocked()]
n = 0
for blk in re.split(r"\n(?=\[)", rpt):
    if not blk.startswith(("[clearance]", "[hole_clearance]", "[shorting_items]", "[tracks_crossing]")):
        continue
    cand = []
    for x, y, net, layer, ln in re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\): Track \[([^\]]*)\] on (\S+), length ([\d.]+) mm", blk):
        p = pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
        for t in tracks:
            if t.GetNetname() == net and board.GetLayerName(t.GetLayer()) == layer and t.HitTest(p, pcbnew.FromMM(0.02)) and abs(pcbnew.ToMM(t.GetLength()) - float(ln)) < 0.01:
                cand.append((float(ln), t))
                break
    if cand:
        ln, t = min(cand, key=lambda c: c[0])
        print(f"  taken up: {t.GetNetname()} on {board.GetLayerName(t.GetLayer())}, {ln:.2f} mm")
        tracks.remove(t)
        board.Remove(t)
        n += 1
pcbnew.SaveBoard(PCB, board)
print(f"{which}: {n} tracks taken up")
