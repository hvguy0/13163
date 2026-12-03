#!/usr/bin/env python3
"""Renders board views to PNG:  python3 pcb_render.py [outdir]   (needs kicad-cli and cairosvg)"""
import os, subprocess, sys
import cairosvg
HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "sst10kva", "sst10kva.kicad_pcb")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "docs", "img")
VIEWS = {"pcb_top": "F.Cu,F.SilkS,Edge.Cuts,Dwgs.User", "pcb_L2": "In1.Cu,Edge.Cuts", "pcb_L3": "In2.Cu,Edge.Cuts", "pcb_L4": "In3.Cu,Edge.Cuts",
         "pcb_L5": "In4.Cu,Edge.Cuts", "pcb_bottom": "B.Cu,Edge.Cuts"}
for name, layers in VIEWS.items():
    svg = os.path.join(OUT, name + ".svg")
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "-o", svg, "-l", layers, "--page-size-mode", "2", "--exclude-drawing-sheet", PCB], check=True, capture_output=True)
    cairosvg.svg2png(url=svg, write_to=os.path.join(OUT, name + ".png"), output_width=2200 if name == "pcb_top" else 1100, background_color="white")
    os.remove(svg)
print("rendered", ", ".join(VIEWS))
