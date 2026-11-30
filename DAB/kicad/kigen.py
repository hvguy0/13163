"""
Small KiCad 7 schematic writer.

Every pin of every placed symbol gets a global label (or a no-connect flag), so
connectivity is carried entirely by net names; no wires are routed.  That makes
generated sheets electrically complete and easy to check, at the cost of
looking like "components with labels" instead of a hand-drawn schematic.
"""
import math
import uuid

import sexpdata
from sexpdata import Symbol

import kilib

NS = uuid.UUID("5a1d1c2e-0000-4000-8000-00000000d0ab")
_n = [0]
PAPER = {"A0": (1189, 841), "A1": (841, 594), "A2": (594, 420), "A3": (420, 297)}
PROJECT = "sst10kva"
ROOT_UUID = str(uuid.uuid5(NS, "root"))
REFS = {}
ALL_PARTS = []          # (sheet, ref, value, lib_id, footprint, mpn, mfr, verify, {pin: net})
CUSTOM = {}             # name -> s-expression for project-local symbols


def uid(tag=""):
    _n[0] += 1
    return str(uuid.uuid5(NS, f"{tag}{_n[0]}"))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def snap(v, g=2.54):
    return round(round(v / g) * g, 2)


def next_ref(prefix):
    REFS[prefix] = REFS.get(prefix, 0) + 1
    return f"{prefix}{REFS[prefix]}"


def custom_symbol(name, ref, left, right, verify, width=30.48, fp="", pitch=2.54):
    """Rectangular symbol.  left/right: lists of (number, pin_name).  Pins are passive."""
    S = Symbol
    n = max(len(left), len(right))
    h = (n + 1) * pitch
    top = snap(h / 2)
    body = [S("symbol"), f"{name}_0_1",
            [S("rectangle"), [S("start"), -width / 2, top], [S("end"), width / 2, top - h],
             [S("stroke"), [S("width"), 0.254], [S("type"), S("default")]], [S("fill"), [S("type"), S("background")]]]]
    pins = [S("symbol"), f"{name}_1_1"]
    for side, plist in (("L", left), ("R", right)):
        for k, (num, pname) in enumerate(plist):
            y = top - (k + 1) * pitch
            x = -width / 2 - 5.08 if side == "L" else width / 2 + 5.08
            pins.append([S("pin"), S("passive"), S("line"), [S("at"), x, y, 0 if side == "L" else 180], [S("length"), 5.08],
                         [S("name"), pname, [S("effects"), [S("font"), [S("size"), 1.27, 1.27]]]],
                         [S("number"), str(num), [S("effects"), [S("font"), [S("size"), 1.27, 1.27]]]]])

    def prop(k, v, y, hide=False):
        eff = [S("effects"), [S("font"), [S("size"), 1.27, 1.27]]]
        if hide:
            eff.append(S("hide"))
        return [S("property"), k, v, [S("at"), 0, y, 0], eff]

    sym = [S("symbol"), name, [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
           prop("Reference", ref, top + 2.54), prop("Value", name, top + 5.08), prop("Footprint", fp, 0, True),
           prop("Datasheet", "", 0, True), prop("ki_description", verify, 0, True), body, pins]
    CUSTOM[name] = sym
    return sym


def get_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib == "SST":
        return CUSTOM[name]
    return kilib.get_symbol(lib, name)


class Sheet:
    def __init__(self, fname, title, paper="A1", page=2):
        self.fname, self.title, self.paper, self.page = fname, title, paper, page
        self.uuid = str(uuid.uuid5(NS, "sheet" + fname))
        self.w, self.h = PAPER[paper]
        self.x, self.y, self.rowh = 25.0, 30.0, 0.0
        self.items, self.libs = [], {}

    # ---- layout ----
    def group(self, text):
        self.y += self.rowh + 14
        self.x, self.rowh = 25.0, 0.0
        self.items.append(f'(text {q(text)} (at 25 {self.y - 6:.2f} 0) (effects (font (size 2.2 2.2) bold) (justify left bottom)) (uuid {uid()}))')

    def note(self, text):
        self.y += self.rowh + 8
        self.x, self.rowh = 25.0, 0.0
        self.items.append(f'(text {q(text)} (at 25 {self.y:.2f} 0) (effects (font (size 1.6 1.6)) (justify left bottom)) (uuid {uid()}))')
        self.y += 4 * (text.count("\n") + 1)

    def _place(self, pins, textlen=0):
        xs = [p["x"] for p in pins] or [0]
        ys = [p["y"] for p in pins] or [0]
        horiz = any(p["angle"] in (0, 180) for p in pins)
        vert = any(p["angle"] in (90, 270) for p in pins)
        lx, ly = (30 if horiz else 8), (24 if vert else 8)
        w = (max(xs) - min(xs)) + 2 * lx
        if vert and not horiz:
            w += 5 + 1.05 * textlen          # reference and value sit to the right of the body
        h = (max(ys) - min(ys)) + 2 * ly + 6
        if self.x + w > self.w - 20:
            self.x = 25.0
            self.y += self.rowh + 4
            self.rowh = 0.0
        cx = snap(self.x + lx - min(xs))
        cy = snap(self.y + ly + 6 + max(ys))
        self.x += w + 3
        self.rowh = max(self.rowh, h)
        if self.y + h > self.h - 15:
            raise RuntimeError(f"sheet {self.fname} is full; use larger paper")
        return cx, cy, max(ys), (vert and not horiz)

    # ---- parts ----
    def part(self, lib_id, prefix, value, nets, fp=None, mpn="", mfr="", verify="", unit=1, ref=None):
        """nets: {pin_number_or_name: net}.  Pins not listed get a no-connect flag."""
        sym = get_symbol(lib_id)
        self.libs[lib_id] = sym
        allpins = kilib.pins(sym)
        units = {p["unit"] for p in allpins if p["unit"] > 0}
        pins = [p for p in allpins if p["unit"] in (0, unit)] if len(units) > 1 else allpins
        ref = ref or next_ref(prefix)
        cx, cy, ymax, side = self._place(pins, max(len(str(value)), len(ref)))
        if side:
            rpos, vpos, just = f"{cx + 3.6:.2f} {cy - 1.4:.2f}", f"{cx + 3.6:.2f} {cy + 1.4:.2f}", " (justify left)"
        else:
            rpos, vpos, just = f"{cx} {cy - ymax - 8:.2f}", f"{cx} {cy - ymax - 5.5:.2f}", ""
        fp = kilib.prop(sym, "Footprint") if fp is None else fp
        nets = {str(k): v for k, v in nets.items()}
        used, netmap = set(), {}
        out = [f'(symbol (lib_id {q(lib_id)}) (at {cx} {cy} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid {uid()})',
               f'  (property "Reference" {q(ref)} (at {rpos} 0) (effects (font (size 1.27 1.27)){just}))',
               f'  (property "Value" {q(value)} (at {vpos} 0) (effects (font (size 1.27 1.27)){just}))',
               f'  (property "Footprint" {q(fp)} (at {cx} {cy} 0) (effects (font (size 1.27 1.27)) hide))',
               f'  (property "Datasheet" "" (at {cx} {cy} 0) (effects (font (size 1.27 1.27)) hide))',
               f'  (property "MPN" {q(mpn)} (at {cx} {cy} 0) (effects (font (size 1.27 1.27)) hide))',
               f'  (property "Manufacturer" {q(mfr)} (at {cx} {cy} 0) (effects (font (size 1.27 1.27)) hide))',
               f'  (property "Verify" {q(verify)} (at {cx} {cy} 0) (effects (font (size 1.27 1.27)) hide))']
        for p in pins:
            out.append(f'  (pin {q(p["number"])} (uuid {uid()}))')
        out.append(f'  (instances (project {q(PROJECT)} (path "/{ROOT_UUID}/{self.uuid}" (reference {q(ref)}) (unit {unit}))))')
        out.append(")")
        self.items.append("\n".join(out))
        for p in pins:
            net = None
            if p["number"] in nets:
                net = nets[p["number"]]
                used.add(p["number"])
            elif p["name"] not in ("~", "") and p["name"] in nets:
                net = nets[p["name"]]
                used.add(p["name"])
            px, py = round(cx + p["x"], 2), round(cy - p["y"], 2)
            if net is None:
                self.items.append(f"(no_connect (at {px} {py}) (uuid {uid()}))")
                continue
            netmap[p["number"]] = net
            ang = (p["angle"] + 180) % 360
            just = "left" if ang in (0, 90) else "right"
            self.items.append(
                f'(global_label {q(net)} (shape passive) (at {px} {py} {ang}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid {uid()})\n'
                f'  (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)))')
        missing = set(nets) - used
        if missing:
            raise KeyError(f"{ref} {lib_id}: no such pin(s) {sorted(missing)}; have {[(p['number'], p['name']) for p in pins]}")
        ALL_PARTS.append((self.fname, ref, value, lib_id, fp, mpn, mfr, verify, netmap))
        return ref

    # ---- shorthands ----
    def R(self, value, a, b, fp="Resistor_SMD:R_0603_1608Metric", **kw):
        return self.part("Device:R", "R", value, {1: a, 2: b}, fp=fp, **kw)

    def C(self, value, a, b, fp="Capacitor_SMD:C_0603_1608Metric", **kw):
        return self.part("Device:C", "C", value, {1: a, 2: b}, fp=fp, **kw)

    def D(self, value, anode, cathode, fp="Diode_SMD:D_SMA", **kw):
        return self.part("Device:D", "D", value, {1: cathode, 2: anode}, fp=fp, **kw)

    def DZ(self, value, anode, cathode, fp="Diode_SMD:D_SOD-123", **kw):
        return self.part("Device:D_Zener", "D", value, {1: cathode, 2: anode}, fp=fp, **kw)

    # ---- output ----
    def text(self, root_sheets=None):
        libs = "\n".join("  " + sexpdata.dumps([Symbol("symbol"), lid] + [e for e in s[2:] if kilib.key(e) != "extends"])
                         for lid, s in sorted(self.libs.items()))
        out = [f'(kicad_sch (version 20230121) (generator sst_gen)', f'  (uuid {self.uuid})', (f'  (paper "User" {self.paper[0]} {self.paper[1]})' if isinstance(self.paper, tuple) else f'  (paper {q(self.paper)})'),
               f'  (title_block (title {q(self.title)}) (rev "E-draft") (company "10 kVA non-isolated block with STATCOM")',
               f'    (comment 1 "DRAFT FOR ENGINEERING REVIEW - NOT VERIFIED - NOT FOR MANUFACTURE") (comment 2 "Part numbers are candidates; see the Verify field of each part and README.md"))',
               f'  (lib_symbols\n{libs}\n  )']
        out += ["  " + it.replace("\n", "\n  ") for it in self.items]
        if root_sheets is not None:
            for k, sh in enumerate(root_sheets):
                x, y = 30 + (k % 4) * 65, 60 + (k // 4) * 45
                out.append(f'  (sheet (at {x} {y}) (size 55 30) (stroke (width 0.15) (type solid)) (fill (color 0 0 0 0)) (uuid {sh.uuid})\n'
                           f'    (property "Sheetname" {q(sh.title)} (at {x} {y - 1} 0) (effects (font (size 1.5 1.5)) (justify left bottom)))\n'
                           f'    (property "Sheetfile" {q(sh.fname + ".kicad_sch")} (at {x} {y + 32} 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
                           f'    (instances (project {q(PROJECT)} (path "/{ROOT_UUID}" (page {q(sh.page)})))))')
            out.append('  (sheet_instances (path "/" (page "1")))')
        out.append(")")
        return "\n".join(out) + "\n"
