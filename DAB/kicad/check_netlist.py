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
got = {}
for k, v in kicad.items():
    if not k.startswith("unconnected-"):
        got[frozenset(v)] = k.split("/")[-1]
intent = {frozenset(v): k for k, v in want.items()}
wrong = [(n, v) for v, n in intent.items() if v not in got]
named = sum(1 for v, n in intent.items() if got.get(v) == n)
print(f"KiCad read {len(comps)} components, {len(got)} nets, {len(unconn)} pins marked unconnected")
print(f"intended nets: {len(intent)};  realised exactly: {len(intent) - len(wrong)};  wrong or missing: {len(wrong)};  carrying the intended name: {named}")
pin_net = {p: n for n, v in kicad.items() for p in v}
for n, v in sorted(wrong)[:int(os.environ.get("SHOW", "14"))]:
    groups = {}
    for p in sorted(v):
        groups.setdefault(pin_net.get(p, "?"), []).append(p)
    print("  WRONG", n, {k.split("/")[-1][:28]: (g if len(g) < 5 else g[:4] + ["..."]) for k, g in groups.items()})
sys.exit(1 if wrong else 0)
