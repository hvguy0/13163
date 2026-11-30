#!/usr/bin/env python3
"""Wired, review-style KiCad project.   python3 build.py"""
import csv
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


# ---------------------------------------------------------------- gate drive sheets
t = 0
for fname, title, defs in (
        ("03_gatedrive_main_series", "Gate drive and MOSFETs: series switch Q1, Q2", (("Q1", "PWM_Q1", "VHV", "SRC_A", "A"), ("Q2", "PWM_Q2", "SW", "SRC_A", "A"))),
        ("04_gatedrive_main_shunt", "Gate drive and MOSFETs: shunt switch Q3, Q4", (("Q3", "PWM_Q3", "SW", "SRC_B", "B"), ("Q4", "PWM_Q4", "N", "SRC_B", "B")))):
    sh = sheet(fname, title, "A1")
    k = 0
    for name, pwm, drain, src, sup in defs:
        for s in "AB":
            gate_cell(sh, 30, 28 + k * 140, name + s, pwm, "DGND", sup, drain, src, 5, f"TEMP_{t}")
            t += 1
            k += 1
sh = sheet("05_gatedrive_statcom", "Gate drive and MOSFETs: STATCOM bridge QA-QD", "A1")
for k, (name, pwm, inm, drain, src, sup) in enumerate((("QA", "PWM_QA", "PWM_QB", "DCP", "ST_A", "C"), ("QB", "PWM_QB", "PWM_QA", "ST_A", "DCN", "E"),
                                                      ("QC", "PWM_QC", "PWM_QD", "DCP", "N", "D"), ("QD", "PWM_QD", "PWM_QC", "N", "DCN", "E"))):
    gate_cell(sh, 30, 28 + k * 140, name, pwm, inm, sup, drain, src, 3, f"TEMP_{t}")
    t += 1

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wired_sheets.py")).read()) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wired_sheets.py")) else None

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
with open(os.path.join(OUT, "nets.txt"), "w") as fh:
    for n in sorted(nets):
        fh.write(f"{n}: {' '.join(nets[n])}\n")
print(f"{len(sheets)} sheets, {len(parts)} components, {len(nets)} nets, {sum(len(v) for v in nets.values())} pin connections")
