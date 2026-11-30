#!/usr/bin/env python3
"""
Sizing of the shunt STATCOM that gives the non-isolated block power-factor
correction: 8 kvar, lagging or leading, connected on the high-voltage port.

A single-phase reactive compensator exchanges energy with the line at twice
line frequency.  That energy (Q / omega) has to be stored in the DC link, which
is what sizes the capacitor.  Film is used instead of electrolytic, and the
link is allowed to ripple by about +/-10 %.

All loss coefficients and prices are EST.   Run:  python3 statcom_design.py
"""
import math

W = 2 * math.pi * 60
Q = 8e3
F_SW = 50e3
V_DC, DV = 520.0, 100.0            # mean link voltage, allowed peak-to-peak ripple at full Q
R40_WARM = 40e-3 * 1.3
E_REF = 0.45e-3                    # J per switching cycle at 400 V / 50 A (EST)
M = 3                              # devices per switch position


def point(v_line, q):
    i = q / v_line
    c_dc = q / W / (V_DC * DV)
    cond = 2 * R40_WARM / M * i * i                       # two positions conduct at any instant
    sw = 2 * F_SW * E_REF * (V_DC / 400) * (0.9 * i / 50) + 4 * M * F_SW * 30e-6 * 0.4 * (V_DC / 400) ** 1.5 * 0.5
    ind = 0.12 * i * i / 100 + 3.0                        # 12 mohm winding + core
    other = 2.0 + 3.0                                     # capacitor ESR, drivers and sensing while active
    tot = cond + sw + ind + other
    return dict(i=i, c_dc=c_dc, cond=cond, sw=sw, ind=ind, other=other, tot=tot,
                tj=65 + 15 + (cond / 4 + sw / 4) / M * (0.46 + 0.45) + 0)


def main():
    print(f"STATCOM rating {Q/1e3:.0f} kvar, DC link {V_DC:.0f} V +/-{DV/2:.0f} V, {F_SW/1e3:.0f} kHz unipolar, {M} x 40 mohm per position ({4*M} devices)\n")
    print(f"Energy exchanged at twice line frequency: Q/omega = {Q/W:.1f} J")
    print(f"DC-link capacitance for {DV:.0f} V peak-to-peak: {Q/W/(V_DC*DV)*1e6:.0f} uF film  (120 Hz ripple current {Q/V_DC/math.sqrt(2)*math.sqrt(2):.0f} A peak, {Q/V_DC/math.sqrt(2):.0f} A rms)")
    l = V_DC / (8 * F_SW * 10.0)
    i_pk = math.sqrt(2) * Q / 230 + 5
    n = math.ceil(l * i_pk / (0.30 * 2 * 535e-6))
    print(f"Coupling inductor for 10 A peak-to-peak ripple: {l*1e6:.0f} uH; on 2 stacked E65/32/27: {n} turns, 0.30 T at {i_pk:.0f} A")
    print("\nline V | current | conduction | switching | inductor | other | total      | junction")
    for v in (277.0, 230.0):
        for frac in (1.0, 0.5, 0.25):
            p = point(v, Q * frac)
            print(f" {v:.0f}   | {p['i']:5.1f} A | {p['cond']:6.1f} W   | {p['sw']:5.1f} W   | {p['ind']:4.1f} W   | {p['other']:3.1f} W | "
                  f"{p['tot']:5.1f} W ({p['tot']/(Q*frac)*100:.2f} % of {Q*frac/1e3:.0f} kvar) | {p['tj']:.0f} C")
    items = {  # (proto, 1k)
        "SiC switches (12)": (12 * 12.0, 12 * 6.5), "Gate drives (4) and supplies": (110, 48),
        "DC-link film capacitors (400 uF, 700 V class)": (120, 52), "Coupling inductor": (70, 30),
        "Filter capacitor and damping": (20, 8), "Pre-charge relay and resistor, fuse": (45, 18),
        "Sensing (DC voltage, inductor current)": (40, 15), "PCB area, heatsink share, assembly": (150, 62),
    }
    print("\nAdded cost                                        proto      1k")
    for k, (a, b) in items.items():
        print(f"  {k:46s} ${a:5.0f}   ${b:5.0f}")
    tp, tk = sum(v[0] for v in items.values()), sum(v[1] for v in items.values())
    print(f"  {'TOTAL':46s} ${tp:5.0f}   ${tk:5.0f}")
    print(f"\nBlock with STATCOM: about ${1297 + tk:.0f} at 1000 units (block alone $1297)")
    print("\nDerating of the block with load power factor (10 kVA through-rating, source corrected to unity):")
    print("load PF | real power available | reactive power to correct | within 8 kvar?")
    for pf in (1.0, 0.95, 0.9, 0.8, 0.7, 0.6, 0.5):
        q = 10 * math.sqrt(1 - pf * pf)
        print(f"  {pf:.2f}  | {10*pf:5.1f} kW             | {q:4.1f} kvar                 | {'yes' if q <= 8.0001 else 'no: source sees %.2f' % (10*pf / math.hypot(10*pf, q - 8))}")


if __name__ == "__main__":
    main()
