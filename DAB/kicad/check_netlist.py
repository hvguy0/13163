#!/usr/bin/env python3
"""Compares the netlist KiCad exports from the generated project with the generator's intended nets (sst10kva/nets.txt)."""
import os
import subprocess
import sys
import tempfile

import sexpdata

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, "sst10kva")
net_file = os.path.join(tempfile.mkdtemp(), "sst.net")
subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", net_file, os.path.join(PRJ, "sst10kva.kicad_sch")], check=True, capture_output=True)
data = sexpdata.loads(open(net_file).read())
key = lambda e: e[0].value() if isinstance(e, list) and e and isinstance(e[0], sexpdata.Symbol) else None
sect = {key(e): e for e in data if isinstance(e, list)}
comps = [e for e in sect["components"][1:] if key(e) == "comp"]
kicad = {}
for n in sect["nets"][1:]:
    name = str(next(x[1] for x in n if key(x) == "name"))
    nodes = {f"{next(y[1] for y in x if key(y) == 'ref')}.{next(y[1] for y in x if key(y) == 'pin')}" for x in n if key(x) == "node"}
    kicad[name.lstrip("/")] = nodes
want = {}
for line in open(os.path.join(PRJ, "nets.txt")):
    name, nodes = line.rstrip("\n").split(": ", 1)
    want[name] = set(nodes.split())
unconn = {k: v for k, v in kicad.items() if k.startswith("unconnected-")}
named = {k: v for k, v in kicad.items() if not k.startswith("unconnected-")}
bad = [n for n in want if named.get(n) != want[n]]
extra = [n for n in named if n not in want]
print(f"KiCad read {len(comps)} components, {len(named)} named nets, {len(unconn)} deliberately unconnected pins")
print(f"intended nets: {len(want)};  nets that differ: {len(bad)};  unexpected nets: {len(extra)}")
for n in bad[:10]:
    print("  DIFF", n, "want", sorted(want[n])[:6], "kicad", sorted(named.get(n, []))[:6])
for n in extra[:10]:
    print("  EXTRA", n, sorted(named[n])[:6])
sys.exit(1 if bad or extra else 0)
