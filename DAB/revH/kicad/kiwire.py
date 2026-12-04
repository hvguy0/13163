"""
Wired-schematic layer on top of kigen: explicit placement, drawn wires, power
symbols for rails, labels where a signal leaves a group, automatic junctions.

The intent (which net each pin belongs to) is still declared per part, so the
netlist KiCad extracts from the drawing can be compared with the intent.
"""
import math
import re

from sexpdata import Symbol

import kigen
import kilib
from kigen import q, uid

S = Symbol
FONT = "(effects (font (size 1.27 1.27))"


def r2(v):
    return round(v + 0.0, 2)


def xform(px, py, x, y, rot):
    """Symbol coordinates (y up) -> sheet coordinates, for KiCad's counter-clockwise rotation."""
    if rot == 0:
        return r2(x + px), r2(y - py)
    if rot == 90:
        return r2(x - py), r2(y - px)
    if rot == 180:
        return r2(x - px), r2(y + py)
    if rot == 270:
        return r2(x + py), r2(y + px)
    raise ValueError(rot)


def power_symbol(net, style):
    name = "PWR_" + re.sub(r"[^A-Za-z0-9]", "_", net) + "_" + style
    if name in kigen.CUSTOM:
        return name
    st = [S("stroke"), [S("width"), 0], [S("type"), S("default")]]
    fl = [S("fill"), [S("type"), S("none")]]

    def line(*pts):
        return [S("polyline"), [S("pts")] + [[S("xy"), a, b] for a, b in pts], st, fl]

    if style == "gnd":
        g = [line((0, 0), (0, -1.27)), line((-1.27, -1.27), (1.27, -1.27)), line((-0.76, -1.9), (0.76, -1.9)), line((-0.25, -2.54), (0.25, -2.54))]
        vy = -4.3
    else:
        g = [line((0, 0), (0, 1.9)), line((-1.27, 1.9), (1.27, 1.9))]
        vy = 3.4
    eff = [S("effects"), [S("font"), [S("size"), 1.27, 1.27]]]
    kigen.CUSTOM[name] = [
        S("symbol"), name, [S("power")], [S("pin_names"), [S("offset"), 0]], [S("in_bom"), S("yes")], [S("on_board"), S("yes")],
        [S("property"), "Reference", "#PWR", [S("at"), 0, 0, 0], eff + [S("hide")]],
        [S("property"), "Value", net, [S("at"), 0, vy, 0], eff],
        [S("property"), "Footprint", "", [S("at"), 0, 0, 0], eff + [S("hide")]],
        [S("property"), "Datasheet", "", [S("at"), 0, 0, 0], eff + [S("hide")]],
        [S("symbol"), name + "_0_1"] + g,
        [S("symbol"), name + "_1_1",
         [S("pin"), S("power_in"), S("line"), [S("at"), 0, 0, 90 if style == "up" else 270], [S("length"), 0], S("hide"),
          [S("name"), net, eff], [S("number"), "1", eff]]]]
    return name


class Part:
    def __init__(self, ref, x, y, rot, pins):
        self.ref, self.x, self.y, self.rot, self.pins = ref, x, y, rot, pins

    def pin(self, key):
        key = str(key)
        for p in self.pins:
            if p["number"] == key:
                return p
        for p in self.pins:
            if p["name"] == key:
                return p
        raise KeyError(f"{self.ref}: no pin {key}; have {[(p['number'], p['name']) for p in self.pins]}")

    def p(self, key):
        pp = self.pin(key)
        return xform(pp["x"], pp["y"], self.x, self.y, self.rot)

    def out(self, key, length):
        """Point `length` mm outward from the pin end, and the label angle that reads away from the body."""
        pp = self.pin(key)
        a = math.radians(pp["angle"] + self.rot)
        dx, dy = -round(math.cos(a)), round(math.sin(a))       # sheet y is down
        x, y = self.p(key)
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
        return (r2(x + dx * length), r2(y + dy * length)), ang


class WSheet(kigen.Sheet):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.segs, self.pinpts, self.npwr = [], [], 0
        self.ext = [0.0, 0.0]

    def _grow(self, x, y):
        self.ext[0], self.ext[1] = max(self.ext[0], x), max(self.ext[1], y)

    # ---- parts ----
    def put(self, lib_id, prefix, value, x, y, rot=0, nets=None, unit=1, ref=None, fp=None, mpn="", mfr="", verify="",
            text="auto", show_value=True, text_at=None):
        sym = kigen.get_symbol(lib_id)
        self.libs[lib_id] = sym
        allpins = kilib.pins(sym)
        units = {p["unit"] for p in allpins if p["unit"] > 0}
        pins = [p for p in allpins if p["unit"] in (0, unit)] if len(units) > 1 else allpins
        ref = ref or kigen.next_ref(prefix)
        fp = kilib.prop(sym, "Footprint") if fp is None else fp
        fp = kigen.default_fp(lib_id, value, fp)
        mpn, mfr = kigen.mpn_table.resolve(value, fp, mpn, mfr)
        nets = {str(k): v for k, v in (nets or {}).items()}
        part = Part(ref, x, y, rot, pins)
        pts = [xform(p["x"], p["y"], x, y, rot) for p in pins]
        for px_, py_ in pts:
            self._grow(px_ + 22, py_ + 10)
        xs, ys = [p[0] for p in pts] + [x], [p[1] for p in pts] + [y]
        pa = 90 if rot in (90, 270) else 0
        if not show_value and (not mpn or mpn == value):
            show_value = True
        horiz2 = (max(ys) - min(ys)) < 0.1
        if text == "auto":
            text = "right" if (max(xs) - min(xs)) < 0.1 else "above"
        vis = [("Reference", ref)] + ([("Value", value)] if show_value else []) + ([("MPN", mpn)] if mpn and mpn != value else [])
        n = len(vis)
        if text == "right":
            tx, ty, just = max(xs) + 2.8, y - 1.2 * (n - 1), " (justify left)"
        elif text == "left":
            tx, ty, just = min(xs) - 2.8, y - 1.2 * (n - 1), " (justify right)"
        elif text == "below":
            tx, ty, just = x, (y + 3.6 if horiz2 else max(ys) + 3.0), ""
        else:
            top = (y - 1.6) if horiz2 else min(ys)
            tx, ty, just = x, top - 1.9 - 2.4 * (n - 1), ""
        if rot == 90 and just:
            just = " (justify right)" if "left" in just else " (justify left)"
        if text_at is not None:
            tx, ty, just = x + text_at[0], y + text_at[1], " (justify left)"
        out = [f'(symbol (lib_id {q(lib_id)}) (at {x} {y} {rot}) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid {uid()})']
        shown = dict(vis)
        for k, (name, val) in enumerate(vis):
            out.append(f'  (property {q(name)} {q(val)} (at {r2(tx)} {r2(ty + k * 2.4)} {pa}) {FONT}{just}))')
        if "Value" not in shown:
            out.append(f'  (property "Value" {q(value)} (at {x} {y} {pa}) {FONT} hide))')
        if "MPN" not in shown:
            out.append(f'  (property "MPN" {q(mpn)} (at {x} {y} {pa}) {FONT} hide))')
        out.append(f'  (property "Footprint" {q(fp)} (at {x} {y} 0) {FONT} hide))')
        out.append(f'  (property "Datasheet" "" (at {x} {y} 0) {FONT} hide))')
        out.append(f'  (property "Manufacturer" {q(mfr)} (at {x} {y} 0) {FONT} hide))')
        out.append(f'  (property "Verify" {q(verify)} (at {x} {y} 0) {FONT} hide))')
        for p in pins:
            out.append(f'  (pin {q(p["number"])} (uuid {uid()}))')
        out.append(f'  (instances (project {q(kigen.PROJECT)} (path "/{kigen.ROOT_UUID}/{self.uuid}" (reference {q(ref)}) (unit {unit}))))\n)')
        self.items.append("\n".join(out))
        used, netmap = set(), {}
        for p, pt in zip(pins, pts):
            net = None
            if p["number"] in nets:
                net, _ = nets[p["number"]], used.add(p["number"])
            elif p["name"] not in ("~", "") and p["name"] in nets:
                net, _ = nets[p["name"]], used.add(p["name"])
            if net is None:
                self.items.append(f"(no_connect (at {pt[0]} {pt[1]}) (uuid {uid()}))")
            else:
                netmap[p["number"]] = net
                self.pinpts.append(pt)
        if set(nets) - used:
            raise KeyError(f"{ref} {lib_id}: no such pin(s) {sorted(set(nets) - used)}")
        kigen.BOARD_OF.setdefault(ref, kigen.CUR_BOARD)
        kigen.ALL_PARTS.append((self.fname, ref, value, lib_id, fp, mpn, mfr, verify, netmap))
        return part

    # ---- wiring ----
    def wire(self, *pts, vfirst=False, label=None, lab_seg=0, lab_frac=0.5):
        pts = [(r2(a), r2(b)) for a, b in pts]
        path = [pts[0]]
        for b in pts[1:]:
            a = path[-1]
            if abs(a[0] - b[0]) > 0.005 and abs(a[1] - b[1]) > 0.005:
                path.append((a[0], b[1]) if vfirst else (b[0], a[1]))
            path.append(b)
        segs = [(a, b) for a, b in zip(path, path[1:]) if a != b]
        for a, b in segs:
            self.segs.append((a, b))
            self._grow(max(a[0], b[0]) + 5, max(a[1], b[1]) + 5)
        if label and segs:
            a, b = segs[min(lab_seg, len(segs) - 1)]
            if abs(a[1] - b[1]) < 0.005:
                self.lab(label, (r2(a[0] + (b[0] - a[0]) * lab_frac), a[1]), 0, local=True)
            else:
                self.lab(label, (a[0], r2(a[1] + (b[1] - a[1]) * lab_frac)), 90, local=True)
        return path[-1]

    def lab(self, net, pt, ang=0, local=False):
        self._grow(pt[0] + (len(net) * 1.3 + 6 if ang == 0 else 4), pt[1] + (len(net) * 1.3 + 6 if ang == 270 else 4))
        just = "left" if ang in (0, 90) else "right"
        if local:
            self.items.append(f'(label {q(net)} (at {pt[0]} {pt[1]} {ang}) {FONT} (justify {just} bottom)) (uuid {uid()}))')
        else:
            self.items.append(f'(global_label {q(net)} (shape passive) (at {pt[0]} {pt[1]} {ang}) {FONT} (justify {just})) (uuid {uid()})\n'
                              f'  (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) {FONT} hide)))')
        self.pinpts.append(pt)

    def pwr(self, net, pt, style=None, rot=0):
        style = style or ("gnd" if net in ("DGND", "PE", "CAN_GND") or net.startswith("COM_") or net.endswith("_HG") or net in ("TB_M",) else "up")
        name = power_symbol(net, style)
        self.libs["SST:" + name] = kigen.CUSTOM[name]
        self.npwr += 1
        ref = f"#PWR{self.page}{self.npwr:03d}"
        off = {0: (0, 4.3), 90: (4.3, 0), 180: (0, -4.3), 270: (-4.3, 0)}[rot] if style == "gnd" else {0: (0, -3.4), 90: (-3.4, 0), 180: (0, 3.4), 270: (3.4, 0)}[rot]
        just = {(4.3, 0): " (justify left)", (-4.3, 0): " (justify right)", (3.4, 0): " (justify left)", (-3.4, 0): " (justify right)"}.get(off, "")
        self.items.append(
            f'(symbol (lib_id {q("SST:" + name)}) (at {pt[0]} {pt[1]} {rot}) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid()})\n'
            f'  (property "Reference" {q(ref)} (at {pt[0]} {pt[1]} 0) {FONT} hide))\n'
            f'  (property "Value" {q(net)} (at {r2(pt[0] + off[0])} {r2(pt[1] + off[1])} 0) {FONT}{just}))\n'
            f'  (property "Footprint" "" (at {pt[0]} {pt[1]} 0) {FONT} hide))\n'
            f'  (property "Datasheet" "" (at {pt[0]} {pt[1]} 0) {FONT} hide))\n'
            f'  (pin "1" (uuid {uid()}))\n'
            f'  (instances (project {q(kigen.PROJECT)} (path "/{kigen.ROOT_UUID}/{self.uuid}" (reference {q(ref)}) (unit 1))))\n)')
        self.pinpts.append(pt)

    def end(self, part, key, net, length=5.08, kind="auto"):
        """Terminate a pin with a short wire and a power symbol or a global label, pointing away from the body."""
        (pt, ang) = part.out(key, length)
        self.wire(part.p(key), pt)
        self.term(net, pt, ang, kind)
        return pt

    def fanout(self, part, nets, length=5.08, label_rails=False):
        """Terminate every listed pin (by name or number; a name may match several pins).  Vertical stubs on
        neighbouring pins are staggered so that rail symbols and labels do not overlap."""
        todo = []
        for pp in part.pins:
            net = nets.get(pp["number"], nets.get(pp["name"])) if not isinstance(next(iter(nets)), int) else nets.get(pp["number"], nets.get(pp["name"]))
            if net is None:
                continue
            (pt, ang) = part.out(pp["number"], length)
            todo.append((ang, part.p(pp["number"]), pp["number"], net))
        seen = set()
        todo = [t for t in todo if not ((t[1], t[3]) in seen or seen.add((t[1], t[3])))]
        for ang in (0, 90, 180, 270):
            grp = sorted([t for t in todo if t[0] == ang], key=lambda t: (t[1][0], t[1][1]))
            for i, (a, p0, num, net) in enumerate(grp):
                ln = length + (7.62 if (a in (90, 270) and i % 2 == 1) else 0)
                (pt, _) = part.out(num, ln)
                self.wire(p0, pt)
                self.term(net, pt, a, kind="label" if (label_rails and (net in self.RAILS)) else "auto")

    RAILS = ("DGND", "PE", "+3V3", "+3V3A", "+5V", "+12V", "+3V3_ETH", "CAN_GND", "+1V2")

    def term(self, net, pt, ang, kind="auto"):
        """Power symbol for rails (oriented along `ang`), global label otherwise."""
        is_rail = net in self.RAILS or net.startswith("COM_")
        if kind == "local":
            self.lab(net, pt, ang, local=True)
            return
        if kind == "label" or (kind == "auto" and not is_rail):
            self.lab(net, pt, ang)
            return
        gnd = net in ("DGND", "PE", "CAN_GND") or net.startswith("COM_")
        if gnd:
            self.pwr(net, pt, "gnd", {270: 0, 0: 90, 90: 180, 180: 270}[ang])
        else:
            self.pwr(net, pt, "up", {90: 0, 180: 90, 270: 180, 0: 270}[ang])

    def heading(self, text, x, y, size=2.2):
        self._grow(x + len(text) * size * 0.75, y + 5)
        self.items.append(f'(text {q(text)} (at {x} {y} 0) (effects (font (size {size} {size}) bold) (justify left bottom)) (uuid {uid()}))')

    def remark(self, text, x, y, size=1.5):
        self._grow(x + max(len(t) for t in text.split("\n")) * size * 0.8, y + 6)
        self.items.append(f'(text {q(text)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid {uid()}))')

    # ---- junctions ----
    def fit_paper(self):
        w = max(297.0, math.ceil((self.ext[0] + 25) / 10) * 10)
        h = max(210.0, math.ceil((self.ext[1] + 55) / 10) * 10)
        self.paper = (w, h)

    def finish(self):
        """Split wires wherever a pin, label or another wire end touches them, emit them, and add junction dots."""
        pinset = set(self.pinpts)
        pts = pinset | {p for seg in self.segs for p in seg}

        def inside(p, a, b):
            if abs(a[0] - b[0]) < 0.005:
                return abs(p[0] - a[0]) < 0.005 and min(a[1], b[1]) + 0.005 < p[1] < max(a[1], b[1]) - 0.005
            return abs(p[1] - a[1]) < 0.005 and min(a[0], b[0]) + 0.005 < p[0] < max(a[0], b[0]) - 0.005

        final = []
        for a, b in self.segs:
            cuts = sorted([p for p in pts if inside(p, a, b)], key=lambda p: (abs(p[0] - a[0]) + abs(p[1] - a[1])))
            chain = [a] + cuts + [b]
            final += list(zip(chain, chain[1:]))
        final = list({(min(a, b), max(a, b)) for a, b in final})
        ends = {}
        for a, b in final:
            ends[a] = ends.get(a, 0) + 1
            ends[b] = ends.get(b, 0) + 1
            self.items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid {uid()}))')
        for p, n in sorted(ends.items()):
            if n + (1 if p in pinset else 0) >= 3:
                self.items.append(f"(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid {uid()}))")
        self.segs = final


class PartView:
    """A placed part seen in the local coordinates of a Shifted region."""
    def __init__(self, real, dx, dy):
        self.real, self.dx, self.dy = real, dx, dy
        self.ref, self.pins = real.ref, real.pins

    def pin(self, key):
        return self.real.pin(key)

    def p(self, key):
        x, y = self.real.p(key)
        return r2(x - self.dx), r2(y - self.dy)

    def out(self, key, length):
        (pt, ang) = self.real.out(key, length)
        return (r2(pt[0] - self.dx), r2(pt[1] - self.dy)), ang


class Shifted:
    """Lets layout code written for its own page be placed at an offset on a shared page."""
    def __init__(self, sh, dx, dy):
        self.sh, self.dx, self.dy = sh, dx, dy

    def _s(self, pt):
        return (r2(pt[0] + self.dx), r2(pt[1] + self.dy))

    def put(self, lib_id, prefix, value, x, y, rot=0, nets=None, **kw):
        return PartView(self.sh.put(lib_id, prefix, value, r2(x + self.dx), r2(y + self.dy), rot, nets, **kw), self.dx, self.dy)

    def wire(self, *pts, **kw):
        end = self.sh.wire(*[self._s(p) for p in pts], **kw)
        return (r2(end[0] - self.dx), r2(end[1] - self.dy))

    def lab(self, net, pt, ang=0, local=False):
        self.sh.lab(net, self._s(pt), ang, local)

    def pwr(self, net, pt, style=None, rot=0):
        self.sh.pwr(net, self._s(pt), style, rot)

    def term(self, net, pt, ang, kind="auto"):
        self.sh.term(net, self._s(pt), ang, kind)

    def end(self, part, key, net, length=5.08, kind="auto"):
        (pt, ang) = part.out(key, length)
        self.wire(part.p(key), pt)
        self.term(net, pt, ang, kind)
        return pt

    def fanout(self, part, nets, length=5.08, label_rails=False):
        self.sh.fanout(part.real, nets, length, label_rails)

    def heading(self, text, x, y, size=2.2):
        self.sh.heading(text, x + self.dx, y + self.dy, size)

    def remark(self, text, x, y, size=1.5):
        self.sh.remark(text, x + self.dx, y + self.dy, size)
