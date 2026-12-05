#!/usr/bin/env python3
"""One-off: turns the routed 4-layer card file into a 6-layer one in place (L4 and L5 added as signal layers).  pcb_card.py now
generates the card with 6 layers; this script only saved re-running the autorouter."""
import os, sys, pcbnew
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sst10kva", "sst10kva_card.kicad_pcb")
b = pcbnew.LoadBoard(p)
assert b.GetCopperLayerCount() == 4
b.SetCopperLayerCount(6)
ls = b.GetEnabledLayers()
for l in (pcbnew.In3_Cu, pcbnew.In4_Cu):
    ls.AddLayer(l)
b.SetEnabledLayers(ls)
b.SetVisibleLayers(ls)
for lid, name in ((pcbnew.In3_Cu, "L4_signal"), (pcbnew.In4_Cu, "L5_signal"), (pcbnew.B_Cu, "L6_bottom_signal")):
    b.SetLayerName(lid, name)
n = 0
for z in b.Zones():
    if z.GetIsRuleArea():
        s = z.GetLayerSet()
        s.AddLayer(pcbnew.In3_Cu)
        s.AddLayer(pcbnew.In4_Cu)
        z.SetLayerSet(s)
        n += 1
pcbnew.SaveBoard(p, b)
print("card: 6 copper layers;", n, "keep-outs extended to the new layers")
