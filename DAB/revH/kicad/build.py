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
    k = _count.setdefault(sh_.fname, 0)
    _count[sh_.fname] += 1
    t = sh_.put("Connector:Screw_Terminal_01x01", "J", f"TB {net}", G(45 + (k % 8) * 60), G(y0_ + 28 + (k // 8) * 20), 180, {1: net}, fp="SST:Term_M6",
                verify="bolted M6 terminal; a press-fit power element is the alternative", text="above")
    sh_.end(t, 1, net, 5.08, "label")
print("board terminals:", " ".join(TERMINAL_NETS))
print("chassis-mounted:", " ".join(sorted(_off)))

# ---------------------------------------------------------------- board-to-board connectors
# Every net with soldered parts on both boards crosses the card connector.  Nets of one isolated gate-drive domain share a connector of
# their own, so the spacing between connectors is the spacing between domains; everything else that crosses must be SELV.
kigen.CUR_BOARD = "MAIN"
_onb = {}
for q_ in kigen.ALL_PARTS:
    if q_[4]:
        for net in q_[8].values():
            _onb.setdefault(net, set()).add(kigen.BOARD_OF[q_[1]])
_cross = sorted(n for n, b in _onb.items() if len(b) > 1)
_dom = {}
for n in _cross:
    _dom.setdefault(kigen.NET_DOMAIN.get(n, "SELV"), []).append(n)
_HV = {"VHV", "VLV", "N", "DCP", "DCN", "ST_A", "SWN_A", "SWN_B", "SRC_SA", "SRC_SB", "SRC_PA", "SRC_PB", "HV_CM", "LV_CM"}
assert not (_HV & set(_cross)), f"power nets must not cross to the card: {_HV & set(_cross)}"
ic = sheet("05_interconnect", "Connectors between the power board and the plug-in control and gate-drive card", "A2")
ic.heading("SELV connector pair.  The gate-domain pairs are on pages 01 and 02 beside their cells.  Each pair is a 2.54 mm socket on the power board and a right-angle header on the card edge.  One pair per isolated domain; pairs are spaced 8 mm or more apart.", 25, 25, 2.2)
RAIL_PINS = {"+12V": 3, "DGND": 6, "+3V3": 2, "+3V3A": 2, "+5V": 2}
CONNECTORS = {}
_gd = {}
col = 0
for dom in sorted(_dom, key=lambda d: (d == "SELV", d)):
    nets_ = _dom[dom]
    if dom == "SELV":
        pins = [n for n in RAIL_PINS for _ in range(RAIL_PINS[n]) if n in nets_]
        sig = [n for n in nets_ if n not in RAIL_PINS]
        for k_, n in enumerate(sig):
            pins.append(n)
            if k_ % 6 == 5:
                pins.append("DGND")
    else:
        com = next(n for n in nets_ if n.startswith("COM_"))
        tags = sorted({n.split("_", 1)[1] for n in nets_ if n.startswith("GON_")})
        pins = []
        for k_, t_ in enumerate(tags):
            cell = [(f"AIN_{t_}", f"DESA_{t_}"), (f"GON_{t_}", com), (f"GOFF_{t_}", com)]      # each tuple is one row pair: turn-on and turn-off bus each beside the return
            pins += [n for pair in (cell if k_ % 2 == 0 else cell[::-1]) for n in pair]
        assert set(pins) == set(nets_), (dom, set(pins) ^ set(nets_))
    for part_no, k0 in enumerate(range(0, len(pins), 40)):
        chunk = pins[k0:k0 + 40]
        if len(chunk) % 2:
            chunk.append("DGND")
        nn = len(chunk)
        name = dom if part_no == 0 else f"{dom}{part_no + 1}"
        if dom == "SELV":
            sh_, x_, y_, kind_ = ic, G(70 + col * 170), G(80), "label"
            col += 1
            sh_.heading(f"SELV signals and supplies ({name})", x_ - 40, 42, 2.0)
        else:
            # gate-domain connectors are drawn on the page that holds their cells (those nets are local to the page)
            sh_, y0_ = _anchor[max(_home[chunk[0]], key=_home[chunk[0]].get)]
            k_ = _gd.setdefault(sh_.fname, 0)
            _gd[sh_.fname] += 1
            x_, y_, kind_ = G(70 + k_ * 170), G(y0_ + 115), "local"
            if k_ == 0:
                sh_.heading("CARD CONNECTORS of the gate-drive domains: socket on the power board, right-angle header on the card (one pair per isolated domain)", 30, y0_ + 80, 2.6)
            sh_.heading(f"Domain {name}", x_ - 40, y0_ + 90, 2.0)
        refs_ = []
        for side, dx_, fp_ in (("MAIN", 0, f"Connector_PinSocket_2.54mm:PinSocket_2x{nn // 2:02d}_P2.54mm_Vertical"), ("CARD", 85, f"Connector_PinHeader_2.54mm:PinHeader_2x{nn // 2:02d}_P2.54mm_Horizontal")):
            kigen.CUR_BOARD = side
            j_ = sh_.put(f"Connector_Generic:Conn_02x{nn // 2:02d}_Odd_Even", "J", f"{'socket, power board' if side == 'MAIN' else 'header, card'} {name}", x_ + dx_, y_, 0,
                         {i_ + 1: n for i_, n in enumerate(chunk)}, fp=fp_, verify="2.54 mm two-row candidate; pin order generated - check the mating row order, creepage and current", text="above")
            for i_, n in enumerate(chunk):
                sh_.end(j_, i_ + 1, n, 7.62, kind="auto" if n.startswith("COM_") else kind_)
            refs_.append(j_.ref)
        CONNECTORS[name] = refs_
kigen.CUR_BOARD = "MAIN"
print("crossing nets:", {d: len(v) for d, v in _dom.items()})
print("SELV crossing:", " ".join(_dom.get("SELV", [])))

# ---------------------------------------------------------------- write files
sheets.sort(key=lambda s: s.fname)
for k, sh in enumerate(sheets):
    sh.page = str(k + 2)
root = kigen.Sheet(kigen.PROJECT, "10 kVA non-isolated block with STATCOM - revision H - sheet index (power board and plug-in card)", "A3", page="1")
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
json.dump(CONNECTORS, open(os.path.join(OUT, "connectors.json"), "w"), indent=1)
json.dump({"meta": {"filename": kigen.PROJECT + ".kicad_pro", "version": 1}, "sheets": [], "text_variables": {}},
          open(os.path.join(OUT, kigen.PROJECT + ".kicad_pro"), "w"), indent=2)
parts, nets = {}, {}
for fname, ref, value, lib_id, fp, mpn, mfr, verify, netmap in kigen.ALL_PARTS:
    parts.setdefault(ref, (fname, ref, value, lib_id, fp, mpn, mfr, verify, kigen.BOARD_OF[ref] if fp else "CHASSIS"))
    for pin, net in netmap.items():
        nets.setdefault(net, []).append(f"{ref}.{pin}")
with open(os.path.join(OUT, "bom.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["sheet", "reference", "value", "symbol", "footprint", "mpn", "manufacturer", "verify", "board"])
    w.writerows(sorted(parts.values(), key=lambda r: (r[0], r[1])))
groups = {}
for fname, ref, value, lib_id, fp, mpn, mfr, verify, brd in parts.values():
    groups.setdefault((brd, value, mpn, mfr, fp, verify), []).append(ref)
nat = lambda r: (re.sub(r"\d+$", "", r), int(re.search(r"(\d+)$", r).group(1)) if re.search(r"(\d+)$", r) else 0)
rows = sorted(((sorted(refs, key=nat), k) for k, refs in groups.items()), key=lambda r: nat(r[0][0]))
for path in (os.path.join(OUT, "bom_grouped.csv"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "bom_full.csv")):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["board", "qty", "references", "value", "mpn (candidate, unverified)", "manufacturer", "footprint", "note"])
        for refs, (brd, value, mpn, mfr, fp, verify) in rows:
            w.writerow([brd, len(refs), " ".join(refs), value, mpn, mfr, fp, verify])
print(f"{len(rows)} BOM lines")
with open(os.path.join(OUT, "nets.txt"), "w") as fh:
    for n in sorted(nets):
        fh.write(f"{n}: {' '.join(nets[n])}\n")
print(f"{len(sheets)} sheets, {len(parts)} components, {len(nets)} nets, {sum(len(v) for v in nets.values())} pin connections")
