#!/usr/bin/env python3
"""Renders board views to PNG:  python3 pcb_render.py   (needs kicad-cli and cairosvg)"""
import os, subprocess, sys
import cairosvg
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "img")
MAIN = {"pcb_top": "F.Cu,F.SilkS,Edge.Cuts,Dwgs.User,Eco1.User", "pcb_L2": "In1.Cu,Edge.Cuts", "pcb_L3": "In2.Cu,Edge.Cuts", "pcb_L4": "In3.Cu,Edge.Cuts",
        "pcb_L5": "In4.Cu,Edge.Cuts", "pcb_bottom": "B.Cu,Edge.Cuts"}
CARD = {"card_top": "F.Cu,F.SilkS,Edge.Cuts,Dwgs.User,Eco1.User", "card_L2": "In1.Cu,Edge.Cuts", "card_L3": "In2.Cu,Edge.Cuts", "card_L4": "In3.Cu,Edge.Cuts", "card_L5": "In4.Cu,Edge.Cuts", "card_bottom": "B.Cu,B.SilkS,Edge.Cuts"}
for pcb, views in (("sst10kva.kicad_pcb", MAIN), ("sst10kva_card.kicad_pcb", CARD)):
    path = os.path.join(HERE, "sst10kva", pcb)
    if not os.path.exists(path) or (len(sys.argv) > 1 and sys.argv[1] not in pcb):
        continue
    for name, layers in views.items():
        svg = os.path.join(OUT, name + ".svg")
        subprocess.run(["kicad-cli", "pcb", "export", "svg", "-o", svg, "-l", layers, "--page-size-mode", "2", "--exclude-drawing-sheet", path], check=True, capture_output=True)
        cairosvg.svg2png(url=svg, write_to=os.path.join(OUT, name + ".png"), output_width=2400 if name.endswith("top") else 1400, background_color="white")
        os.remove(svg)
    print("rendered", ", ".join(views))
