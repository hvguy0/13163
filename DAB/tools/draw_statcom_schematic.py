#!/usr/bin/env python3
"""
Draws the power-stage schematic of the shunt STATCOM added to the non-isolated
block for power-factor correction.

Run:  pip install schemdraw matplotlib && python3 draw_statcom_schematic.py
Writes docs/img/schematic_statcom.png and .svg
"""
import os

import schemdraw
import schemdraw.elements as elm
from schemdraw import flow

from flatten_png import flatten

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "img")
YP, YM, YA, YN = 11.0, 3.0, 7.0, 0.0     # DC+ rail, DC- rail, AC node height, neutral


def leg(d, x, name_hi, name_lo, gate_left):
    """One half-bridge leg between the DC rails; returns its midpoint."""
    hi = elm.NFet(bulk=False).theta(0)
    lo = elm.NFet(bulk=False).theta(0)
    if gate_left:
        hi, lo = hi.reverse(), lo.reverse()
    side = "left" if gate_left else "right"
    sgn = -1 if gate_left else 1
    hi = d.add(hi.anchor("drain").at((x, YP - 0.9)).label(f"{name_hi}  3x", loc=side, ofst=(sgn * 0.45, 0.8), fontsize=9))
    d.add(elm.Line().at((x, YP)).to(hi.drain))
    d.add(elm.Line().at(hi.source).to((x, YA)))
    lo = d.add(lo.anchor("drain").at((x, YA - 0.9)).label(f"{name_lo}  3x", loc=side, ofst=(sgn * 0.45, -0.8), fontsize=9))
    d.add(elm.Line().at((x, YA)).to(lo.drain))
    d.add(elm.Line().at(lo.source).to((x, YM)))
    d.add(elm.Dot().at((x, YP)))
    d.add(elm.Dot().at((x, YM)))
    d.add(elm.Dot().at((x, YA)))
    for q in (hi, lo):                      # body diodes
        o = -sgn * 0.9
        a, b = (q.source[0] + o, q.source[1]), (q.drain[0] + o, q.drain[1])
        d.add(elm.Line().at(q.source).to(a).color("gray").linewidth(1))
        d.add(elm.Line().at(q.drain).to(b).color("gray").linewidth(1))
        d.add(elm.Diode().at(a).to(b).color("gray").linewidth(1))
    return hi, lo


def draw(fmt):
    schemdraw.use("matplotlib" if fmt == "png" else "svg")
    d = schemdraw.Drawing(show=False)
    d.config(unit=2, fontsize=10, lw=1.6, bgcolor="white")

    # ---- connection to the main block ----
    d.add(elm.Dot(open=True).at((0, YA)).label("to main block\nHV line, at C1\n(after CS1)", loc="left", fontsize=9))
    d.add(elm.Dot(open=True).at((0, YN)).label("N", loc="left", fontsize=10))
    d.add(elm.Fuse().at((0, YA)).to((2, YA)).label("F3\n50 A", fontsize=9))
    d.add(elm.Dot().at((2, YA)))
    d.add(elm.Switch().at((2, YA)).to((4.4, YA)).label("K3  relay", loc="bottom", fontsize=9))
    d.add(elm.Line().at((2, YA)).to((2, YA + 1.3)))
    d.add(elm.ResistorIEC().at((2, YA + 1.3)).to((4.4, YA + 1.3)).label("R1  pre-charge", fontsize=9))
    d.add(elm.Line().at((4.4, YA + 1.3)).to((4.4, YA)))
    d.add(elm.Dot().at((4.4, YA)))
    d.add(elm.Line().at((4.4, YA)).to((6.2, YA)))
    d.add(elm.Dot().at((5.3, YA)))
    d.add(elm.Capacitor().at((5.3, YA)).to((5.3, YN)).label("C5\n4.7 uF X2\n+ damping", loc="bottom", fontsize=9))
    d.add(elm.Dot().at((5.3, YN)))
    d.add(elm.Inductor2(loops=4).at((6.2, YA)).to((9.2, YA)).label("L4  130 uH\ngapped ferrite", fontsize=9))
    d.add(elm.ResistorIEC().at((9.2, YA)).to((10.8, YA)).label("CS3", fontsize=9))
    xa, xc, xb = 12.6, 16.6, 21.4
    d.add(elm.Line().at((10.8, YA)).to((xa, YA)))

    # ---- full bridge ----
    qa, qb = leg(d, xa, "QA", "QB", gate_left=True)
    qc, qd = leg(d, xb, "QC", "QD", gate_left=False)
    d.add(elm.Line().at((xa, YP)).to((xb, YP)))
    d.add(elm.Line().at((xa, YM)).to((xb, YM)))
    d.add(elm.Label().at((xc, YP + 0.45)).label("DC+   520 V +/-50 V", fontsize=9))
    d.add(elm.Label().at((xc, YM - 0.45)).label("DC-", fontsize=9))

    # DC link between the legs
    d.add(elm.Dot().at((xc, YP)))
    d.add(elm.Capacitor().at((xc, YP)).to((xc, YM)).label("C6\n400 uF film\n700 V class", loc="bottom", fontsize=9))
    d.add(elm.Dot().at((xc, YM)))
    d.add(elm.Dot().at((xc - 1.6, YP)))
    d.add(elm.ResistorIEC().at((xc - 1.6, YP)).to((xc - 1.6, YM)).label("R2", loc="top", fontsize=9))
    d.add(elm.Dot().at((xc - 1.6, YM)))
    d.add(elm.Label().at((xc + 2.2, YM + 1.3)).label("R2: discharge and\nV_DC sense", fontsize=8))

    # neutral return to leg B midpoint
    xr = xb + 2.6
    d.add(elm.Line().at((xb, YA)).to((xr, YA)))
    d.add(elm.Line().at((xr, YA)).to((xr, YN)))
    d.add(elm.Line().at((0, YN)).to((xr, YN)))
    d.add(elm.Label().at((xr + 0.2, YA / 2)).label("neutral", fontsize=8, halign="left"))

    # gate drive and control
    d.add(flow.Box(w=13.0, h=1.3).at((xa - 2.2, YP + 2.2)).anchor("W").label(
        "4 isolated gate drivers with desaturation detection (QA, QB, QC, QD), 50 kHz unipolar PWM", fontsize=9))
    d.add(flow.Box(w=xr + 0.5, h=2.4).at((-0.5, YN - 2.4)).anchor("W").label(
        "Same controller as the main block:  PLL on line voltage; CS1 (source current) -> reactive and harmonic component -> current reference;\n"
        "inner current loop on CS3; outer loop holds mean V_DC; K3 open and bridge off when no correction is needed (zero standby)\n"
        "Protection: fuse F3, desaturation, DC over-voltage, pre-charge supervision.  Telemetry adds Q supplied, V_DC, STATCOM temperature", fontsize=9))
    d.add(elm.Label().at((xr / 2, YP + 4.0)).label(
        "STATCOM for the non-isolated block: 8 kvar lagging or leading, single-phase full bridge, film DC link, on the 277 V / 230 V port", fontsize=12))
    path = os.path.join(OUT, f"schematic_statcom.{fmt}")
    if fmt == "png":
        d.save(path, dpi=140)
        flatten(path)
    else:
        d.save(path)


if __name__ == "__main__":
    draw("png")
    draw("svg")
