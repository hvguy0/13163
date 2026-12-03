#!/usr/bin/env python3
"""Autoroute one board with Freerouting:  python3 pcb_route.py main|card path/to/freerouting.jar [passes] [--import-only]

Exports a Specctra DSN, sets track widths per net class, runs Freerouting, imports the session and refills the planes.
Isolation is not left to the router's clearance numbers: the boards carry keep-out areas (moats and fences, see pcb_lib.py) that the
DSN export passes on, so no track or via can cross an isolation barrier.  pcb_check.py measures the result afterwards.
Environment: XVFB=1 runs the router under xvfb-run (it needs a display), ROUTE_TIMEOUT is the time limit in seconds.
"""
import os
import re
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
which = sys.argv[1]
PCB = os.path.join(HERE, "sst10kva", "sst10kva.kicad_pcb" if which == "main" else "sst10kva_card.kicad_pcb")
jar = sys.argv[2]
passes = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3].isdigit() else "1"
work = os.path.join(os.path.dirname(jar), which)
os.makedirs(work, exist_ok=True)
dsn, ses = os.path.join(work, "sst.dsn"), os.path.join(work, "sst.ses")
RAIL = re.compile(r'^"?(\+12V|\+5V|\+3V3\w*|\+1V2|DGND|PE|(VDD|VEE)_\w+)"?$')
GATE = re.compile(r'^"?((GATE|OH|OL|COM)_\w+)"?$')

board = pcbnew.LoadBoard(PCB)
if "--import-only" not in sys.argv:
    for t in list(board.GetTracks()):
        board.Remove(t)
    assert pcbnew.ExportSpecctraDSN(board, dsn), "DSN export failed"
    txt = open(dsn).read()
    print("keep-outs passed to the router:", len(re.findall(r"\((?:keepout|via_keepout|wire_keepout) ", txt)), flush=True)
    a = txt.index("    (class kicad_default")
    b = txt.index("  (wiring")
    block = txt[a:b]
    names = re.findall(r'"[^"]*"|[^\s()]+', block[len("    (class kicad_default"):block.index("(circuit")])[1:]
    via = re.search(r"\(use_via ([^)]+)\)", block).group(1)
    groups = {"gate": [], "rail": [], "kicad_default": []}
    for n in names:
        groups["gate" if GATE.match(n) else "rail" if RAIL.match(n) else "kicad_default"].append(n)
    rules = {"gate": (700, 200.1), "rail": (400, 200.1), "kicad_default": (200, 200.1)}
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
    log = open(os.path.join(work, "route.log"), "w")
    try:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=int(os.environ.get("ROUTE_TIMEOUT", "3000")), cwd=work)
    except subprocess.TimeoutExpired:
        print("router stopped at the time limit")
assert os.path.exists(ses), "no session file written (see route.log)"


def import_ses(board, path):
    """Read wires and vias from a Specctra session file (pcbnew's own importer only works inside the editor)."""
    import re
    txt = open(path).read()
    unit = 1e-3 / float(re.search(r"\(resolution um (\d+)\)", txt).group(1))        # file units to mm
    layers = [board.GetLayerID(n) for n in (("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu") if board.GetCopperLayerCount() == 6 else ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"))]
    for t in list(board.GetTracks()):
        board.Remove(t)
    body = txt[txt.index("(network_out"):]
    for chunk in re.split(r"\(net ", body)[1:]:
        name = chunk.split(None, 1)[0].strip('"')
        net = board.FindNet(name)
        assert net, name
        for layer, width, pts in re.findall(r"\(path L(\d)\S* (\d+)([\s\d.-]+)\)", chunk):
            v = [float(x) * unit for x in pts.split()]
            xy = list(zip(v[0::2], v[1::2]))
            for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x0), pcbnew.FromMM(-y0)))
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(-y1)))
                t.SetWidth(pcbnew.FromMM(float(width) * unit))
                t.SetLayer(layers[int(layer) - 1])
                t.SetNet(net)
                board.Add(t)
        for dia, drill, x, y in re.findall(r'\(via "?Via\[0-\d\]_(\d+):(\d+)_um"? (-?[\d.]+) (-?[\d.]+)', chunk):
            t = pcbnew.PCB_VIA(board)
            t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(float(x) * unit), pcbnew.FromMM(-float(y) * unit)))
            t.SetWidth(pcbnew.FromMM(int(dia) / 1000))
            t.SetDrill(pcbnew.FromMM(int(drill) / 1000))
            t.SetLayerPair(layers[0], layers[-1])
            t.SetNet(net)
            board.Add(t)


import_ses(board, ses)
pcbnew.SaveBoard(PCB, board)
board = pcbnew.LoadBoard(PCB)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
pcbnew.SaveBoard(PCB, board)
tracks = list(board.GetTracks())
vias = sum(1 for t in tracks if t.Type() == pcbnew.PCB_VIA_T)
print(f"{which}: {len(tracks) - vias} track segments, {vias} vias, {board.GetConnectivity().GetUnconnectedCount(False)} connections still unrouted")
