#!/usr/bin/env python3
"""Wired, review-style KiCad project.   python3 build.py"""
import csv
import re
import json
import os
import sys

import sexpdata

import kigen
import kiwire
from kiwire import WSheet
import wired_parts as wp
from wired_parts import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sst10kva")
os.makedirs(OUT, exist_ok=True)
sheets = []


def sheet(fname, title, paper="A1"):
    sh = WSheet(fname, title, paper, page=str(len(sheets) + 2))
    sheets.append(sh)
    return sh


exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wired_sheets.py")).read()) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wired_sheets.py")) else None

# ---------------------------------------------------------------- board terminals for off-board parts
# Parts with no footprint (port terminals, class J fuses, inductors, common-mode chokes, pre-charge resistor) are chassis-mounted.
# Every net that joins such a part to something on the board gets one bolted board terminal.
_off = {p[1] for p in kigen.ALL_PARTS if not p[4]}
_pins = {}
for q_ in kigen.ALL_PARTS:
    for pin, net in q_[8].items():
        _pins.setdefault(net, set()).add(q_[1])
TERMINAL_NETS = sorted(n for n, refs in _pins.items() if refs & _off and refs - _off)
_home = {}
for p_ in kigen.ALL_PARTS:
    for pin, net in p_[8].items():
        _home.setdefault(net, {}).setdefault(p_[0], 0)
        _home[net][p_[0]] += 1
_anchor = {"01_main_chopper": (p, YNB + 50), "02_statcom": (s2, G(165) + 4 * CELL + 25), "04_aux_protection": (ap, G(700))}
_count = {}
for sh_, y0_ in _anchor.values():
    sh_.heading("BOARD TERMINALS (M6 bolted) to chassis-mounted parts: fuses, inductors, common-mode chokes, port terminals, pre-charge resistor", 30, y0_, 2.6)
    sh_.remark("Chassis-mounted parts have no footprint.  Nets that exist only between chassis-mounted parts (for example port terminal to fuse) are chassis wiring.", 30, y0_ + 8)
for net in TERMINAL_NETS:
    fname = max(_home[net], key=_home[net].get)
    sh_, y0_ = _anchor.get(fname, _anchor["04_aux_protection"])
    k = _count.setdefault(fname, 0)
    _count[fname] += 1
    t = sh_.put("Connector:Screw_Terminal_01x01", "J", f"TB {net}", G(45 + (k % 8) * 60), G(y0_ + 28 + (k // 8) * 20), 180, {1: net}, fp="SST:Term_M6",
                verify="bolted M6 terminal; a press-fit power element is the alternative", text="above")
    sh_.end(t, 1, net, 5.08, "label")
print("board terminals:", " ".join(TERMINAL_NETS))
print("chassis-mounted:", " ".join(sorted(_off)))

# ---------------------------------------------------------------- write files
sheets.sort(key=lambda s: s.fname)
for k, sh in enumerate(sheets):
    sh.page = str(k + 2)
root = kigen.Sheet(kigen.PROJECT, "10 kVA non-isolated block with STATCOM - sheet index", "A3", page="1")
root.uuid = kigen.ROOT_UUID
root.items.append('(text "DRAFT FOR ENGINEERING REVIEW - NOT VERIFIED - NOT FOR MANUFACTURE.\\nPart numbers are candidates.  Symbols in library SST have unverified or placeholder pin numbers (see each part\'s Verify field)." '
                  f'(at 30 40 0) (effects (font (size 2 2)) (justify left bottom)) (uuid {kigen.uid()}))')
for f in os.listdir(OUT):
    if f.endswith(".kicad_sch"):
        os.remove(os.path.join(OUT, f))
for sh in sheets:
    sh.finish()
    sh.fit_paper()
    open(os.path.join(OUT, sh.fname + ".kicad_sch"), "w").write(sh.text())
open(os.path.join(OUT, kigen.PROJECT + ".kicad_sch"), "w").write(root.text(root_sheets=sheets))
open(os.path.join(OUT, "sst.kicad_sym"), "w").write(
    "(kicad_symbol_lib (version 20220914) (generator sst_gen)\n" + "\n".join("  " + sexpdata.dumps(s) for s in kigen.CUSTOM.values()) + "\n)\n")
open(os.path.join(OUT, "sym-lib-table"), "w").write('(sym_lib_table\n  (lib (name "SST")(type "KiCad")(uri "${KIPRJMOD}/sst.kicad_sym")(options "")(descr "Project symbols - unverified pin numbers"))\n)\n')
json.dump({"meta": {"filename": kigen.PROJECT + ".kicad_pro", "version": 1}, "sheets": [], "text_variables": {}},
          open(os.path.join(OUT, kigen.PROJECT + ".kicad_pro"), "w"), indent=2)
parts, nets = {}, {}
for fname, ref, value, lib_id, fp, mpn, mfr, verify, netmap in kigen.ALL_PARTS:
    parts.setdefault(ref, (fname, ref, value, lib_id, fp, mpn, mfr, verify))
    for pin, net in netmap.items():
        nets.setdefault(net, []).append(f"{ref}.{pin}")
with open(os.path.join(OUT, "bom.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["sheet", "reference", "value", "symbol", "footprint", "mpn", "manufacturer", "verify"])
    w.writerows(sorted(parts.values(), key=lambda r: (r[0], r[1])))
groups = {}
for fname, ref, value, lib_id, fp, mpn, mfr, verify in parts.values():
    groups.setdefault((value, mpn, mfr, fp, verify), []).append(ref)
nat = lambda r: (re.sub(r"\d+$", "", r), int(re.search(r"(\d+)$", r).group(1)) if re.search(r"(\d+)$", r) else 0)
rows = sorted(((sorted(refs, key=nat), k) for k, refs in groups.items()), key=lambda r: nat(r[0][0]))
for path in (os.path.join(OUT, "bom_grouped.csv"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "bom_full.csv")):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["qty", "references", "value", "mpn (candidate, unverified)", "manufacturer", "footprint", "note"])
        for refs, (value, mpn, mfr, fp, verify) in rows:
            w.writerow([len(refs), " ".join(refs), value, mpn, mfr, fp, verify])
print(f"{len(rows)} BOM lines")
with open(os.path.join(OUT, "nets.txt"), "w") as fh:
    for n in sorted(nets):
        fh.write(f"{n}: {' '.join(nets[n])}\n")
print(f"{len(sheets)} sheets, {len(parts)} components, {len(nets)} nets, {sum(len(v) for v in nets.values())} pin connections")
