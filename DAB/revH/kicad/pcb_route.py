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
from pcb_iso import iso_group
from pcb_rules import CLASSES, POWER, ROUTER_CLEARANCE, net_class

board = pcbnew.LoadBoard(PCB)
STITCH_AREAS = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "stitch"]     # listed now: Zones() is unreliable after tracks are removed
if "--import-only" not in sys.argv:
    for t in list(board.GetTracks()):
        board.Remove(t)
    assert pcbnew.ExportSpecctraDSN(board, dsn), "DSN export failed"
    txt = open(dsn).read()
    print("keep-outs passed to the router:", len(re.findall(r"\((?:keepout|via_keepout|wire_keepout) ", txt)), flush=True)
    a = txt.index("    (class ")                # the export writes one class per KiCad net class; all of them are replaced below
    b = txt.index("  (wiring")
    block = txt[a:b]
    names = []
    for cb in block.split("    (class ")[1:]:
        names += [t_ for t_ in re.findall(r'"[^"]*"|[^\s()]+', cb[:cb.index("(circuit")])[1:] if t_ != '""']
    via = re.search(r"\(use_via ([^)]+)\)", block).group(1)
    groups = {c[0]: [] for c in CLASSES}
    for n in names:
        groups[net_class(n, iso_group(n.strip('"')))[0]].append(n)
    groups["kicad_default"] = groups.pop("signal")
    rules = {(c[0] if c[0] != "signal" else "kicad_default"): (int(c[2] * 1000), ROUTER_CLEARANCE * 1000 + 0.1) for c in CLASSES}
    if which == "card":
        from pcb_rules import CARD_CLEARANCE, CARD_SIGNAL, CARD_VIA
        rules = {k: (w if k != "kicad_default" else int(CARD_SIGNAL * 1000), CARD_CLEARANCE * 1000 + 0.1) for k, (w, c) in rules.items()}
        d0 = re.search(r"Via\[0-\d\]_(\d+):(\d+)_um", via).group(1)
        new = re.sub(r"_\d+:\d+_um", f"_{int(CARD_VIA[0] * 1000)}:{int(CARD_VIA[1] * 1000)}_um", via)
        p0 = txt.index('(padstack "' + via)
        p1 = txt.index("(attach off)", p0)
        txt = (txt[:p0] + txt[p0:p1].replace(f" {d0})", f" {int(CARD_VIA[0] * 1000)})") + txt[p1:]).replace(via, new)
        block = block.replace(via, new)
        via = new
    groups = {k: v for k, v in groups.items() if v}
    out = ""
    for cls, members in groups.items():
        w, c = rules[cls]
        out += f'    (class {cls} "" {" ".join(members)}\n      (circuit\n        (use_via {via})\n      )\n      (rule\n        (width {w})\n        (clearance {c})\n      )\n    )\n'
    head = txt[:a]
    if which == "main":                     # power nodes are planes with fixed vias (pcb_main.py); the router does not touch them
        n0 = head.index("  (network")
        head = head[:n0] + re.sub(r'    \(net "?([^\s"]+)"?\n      \(pins [^)]*\)\n    \)\n', lambda m_: "" if POWER.match(m_.group(1)) else m_.group(0), head[n0:])
        groups.pop("power_node", None)
        out = ""
        for cls, members in groups.items():
            w, c = rules[cls]
            out += f'    (class {cls} "" {" ".join(members)}\n      (circuit\n        (use_via {via})\n      )\n      (rule\n        (width {w})\n        (clearance {c})\n      )\n    )\n'
    open(dsn, "w").write(head + out + "  )\n" + txt[b:])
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
stitch = os.path.join(HERE, "sst10kva", which + "_stitch.json")
if os.path.exists(stitch):                  # fixed tracks inside the keep-outs around drain potential (see pcb_main.py)
    import json
    for net, x0, y0, x1, y1, w in json.load(open(stitch)):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x0), pcbnew.FromMM(y0)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(board.FindNet(net))
        t.SetLocked(True)
        board.Add(t)
    for net, x, y in json.load(open(stitch.replace("_stitch", "_vias"))):
        t = pcbnew.PCB_VIA(board)
        t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        t.SetWidth(pcbnew.FromMM(1.0))
        t.SetDrill(pcbnew.FromMM(0.5))
        t.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        t.SetNet(board.FindNet(net))
        t.SetLocked(True)
        board.Add(t)
for z in STITCH_AREAS:
    board.Remove(z)                         # router-only keep-outs around the fixed tracks and vias
pcbnew.SaveBoard(PCB, board)
# refill the planes and report in a fresh process (reloading a board in the process that built it is unreliable in pcbnew 7)
FILL = """
import sys, pcbnew
board = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
pcbnew.SaveBoard(sys.argv[1], board)
tracks = list(board.GetTracks())
vias = sum(1 for t in tracks if t.Type() == pcbnew.PCB_VIA_T)
print(f"{sys.argv[2]}: {len(tracks) - vias} track segments, {vias} vias, {board.GetConnectivity().GetUnconnectedCount(False)} connections still unrouted")
"""
print(subprocess.run([sys.executable, "-c", FILL, PCB, which], capture_output=True, text=True).stdout.strip())
