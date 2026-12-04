#!/usr/bin/env python3
"""Lists the open connections of a board by net class, from KiCad's own report:  python3 pcb_open.py main|card   (run pcb_drc.py first)"""
import collections
import os
import re
import sys

from pcb_iso import iso_group
from pcb_rules import POWER, net_class

HERE = os.path.dirname(os.path.abspath(__file__))
which = sys.argv[1] if len(sys.argv) > 1 else "main"
t = open(os.path.join(HERE, "sst10kva", ("sst10kva" if which == "main" else "sst10kva_card") + "_drc.rpt")).read()
nets, cls, where = collections.Counter(), collections.Counter(), collections.defaultdict(list)
for a, b in re.findall(r"\[unconnected_items\][^\n]*\n[^\n]*\n([^\n]*)\n([^\n]*)\n", t):
    n = re.search(r"\[([^\]]+)\]", a + b).group(1)
    nets[n] += 1
    cls[net_class(n, iso_group(n))[0]] += 1
    where[n].append(" -- ".join(re.sub(r"\s+", " ", re.sub(r"@\(([\d.]+) mm, ([\d.]+) mm\): ", lambda m: f"({float(m.group(1)):.0f},{float(m.group(2)):.0f}) ", s.strip()))[:60] for s in (a, b)))
print(f"{which}: {sum(nets.values())} open connections;  by class: {dict(cls.most_common())}")
print("by net:", ", ".join(f"{n} {c}" for n, c in nets.most_common(60)))
if "-v" in sys.argv:
    for n in nets:
        if POWER.match(n):
            print(n)
            for s in where[n]:
                print("    ", s)
