#!/usr/bin/env python3
"""Autoroutes the first-pass board with Freerouting:  python3 pcb_route.py /path/to/freerouting.jar [passes]

Exports a Specctra DSN from sst10kva/sst10kva.kicad_pcb, rewrites its net classes (wider supply rails, extra clearance round the
high-voltage rails), runs Freerouting, imports the session and refills the planes.  `--import-only` skips the routing run.
The result is a routability check and a starting point, not a reviewed layout.
"""
import os
import re
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "sst10kva", "sst10kva.kicad_pcb")
jar = os.path.abspath(sys.argv[1])
passes = next((a for a in sys.argv[2:] if a.isdigit()), "6")
work = os.path.dirname(jar)
dsn, ses = os.path.join(work, "sst.dsn"), os.path.join(work, "sst.ses")

# clearance applies between a net of the class and anything else, so it can only be raised for nets that are never the
# reference of a gate-drive cell: the pure high-voltage rails and the port-side nets
HV = {"VHV", "DCP", "SWN_A", "SWN_B", "HV_CM", "HV_F", "N_HV", "HV_L", "DMP_HV", "DIS_HV", "ST_F", "ST_K", "ST_L", "ST_DAMP",
      "LV_CM", "N_LV", "LV_L", "DIS_LV", "IL_SA", "IL_SB", "BLEED1", "BLEED2", "BLEED3"}
RAIL = re.compile(r'^"?(\+12V|\+5V|\+3V3\w*|DGND|PE|(VDD|VEE|COM)_\w+)"?$')

board = pcbnew.LoadBoard(PCB)
if "--import-only" not in sys.argv:
    assert pcbnew.ExportSpecctraDSN(board, dsn), "DSN export failed"
    txt = open(dsn).read()
    a = txt.index("    (class kicad_default")
    b = txt.index("  (wiring")
    block = txt[a:b]
    names = re.findall(r'"[^"]*"|[^\s()]+', block[len("    (class kicad_default"):block.index("(circuit")])[1:]
    via = re.search(r"\(use_via ([^)]+)\)", block).group(1)
    groups = {"hv": [], "rail": [], "kicad_default": []}
    for n in names:
        bare = n.strip('"')
        groups["hv" if bare in HV else "rail" if RAIL.match(bare) else "kicad_default"].append(n)
    rules = {"hv": (600, 1500), "rail": (400, 200.1), "kicad_default": (200, 200.1)}
    out = ""
    for cls, members in groups.items():
        w, c = rules[cls]
        out += f'    (class {cls} "" {" ".join(members)}\n      (circuit\n        (use_via {via})\n      )\n      (rule\n        (width {w})\n        (clearance {c})\n      )\n    )\n'
    open(dsn, "w").write(txt[:a] + out + "  )\n" + txt[b:])
    print({k: len(v) for k, v in groups.items()}, flush=True)
    if os.path.exists(ses):
        os.remove(ses)
    cmd = ["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", passes, "-da"]
    if os.environ.get("XVFB"):
        cmd = ["xvfb-run", "-a"] + cmd
    print(" ".join(cmd), flush=True)
    log = open(os.path.join(work, "route.log"), "w")
    try:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=int(os.environ.get("ROUTE_TIMEOUT", "3000")))
    except subprocess.TimeoutExpired:
        print("router stopped at the time limit")
assert os.path.exists(ses), "no session file written (see route.log)"
assert pcbnew.ImportSpecctraSES(board, ses), "SES import failed"
pcbnew.SaveBoard(PCB, board)
board = pcbnew.LoadBoard(PCB)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
pcbnew.SaveBoard(PCB, board)
tracks = list(board.GetTracks())
vias = sum(1 for t in tracks if t.Type() == pcbnew.PCB_VIA_T)
print(f"{len(tracks) - vias} track segments, {vias} vias, {board.GetConnectivity().GetUnconnectedCount(False)} connections still unrouted")
