#!/usr/bin/env python3
"""
Power-factor correction options for the non-isolated block.

The AC chopper, like a transformer, has no energy storage: whatever reactive
power the load draws appears at the source.  Correcting power factor therefore
needs an added shunt element that supplies reactive power.  This script sizes
three ways of doing that, for correcting a load of 0.8 and 0.6 power factor to
unity as seen by the source.

All component prices, volumes and loss coefficients are EST.

Run:  python3 pfc_options.py
"""
import math

W = 2 * math.pi * 60
V_HV, V_LV = 277.0, 120.0
S_RATED = 10e3
R40 = 40e-3 * 1.3            # ohm per 40 mohm device, warm
P1K_DEV, PROTO_DEV = 6.5, 12.0
CAP_USD_UF = (0.35, 0.15)    # 440 Vac film, USD per uF (proto, 1k)
CAP_ML_UF = 5.0              # mL per uF at 440 Vac rating
CAP_W_KVAR = 0.5             # capacitor loss


def devices_for(i_rms, groups, max_w=12.0):
    """Smallest devices-per-group keeping each device under max_w of conduction loss."""
    m = 1
    while R40 * (i_rms / m) ** 2 > max_w:
        m += 1
    return m, groups * m


def option_rows(q, v, side):
    i = q / v
    c_uf = q / (v * v * W) * 1e6
    rows = []
    # A. binary-switched capacitor steps (4 steps), triac switched at voltage zero, detuning reactors
    cost = (c_uf * CAP_USD_UF[0] + 4 * 45 + 120, c_uf * CAP_USD_UF[1] + 4 * 22 + 45)
    rows.append(dict(name="A. Switched capacitor steps (4 binary)", side=side, c_uf=c_uf, i=i, dev=0,
                     loss=q / 1e3 * CAP_W_KVAR + 0.012 * i * 100 + 4, cost=cost, vol=c_uf * CAP_ML_UF / 1e3 + 0.6,
                     note=f"steps of {q/15/1e3:.2f} kvar, lagging loads only"))
    # B. chopper-controlled capacitor: one AC-chopper cell (4 groups) between the line and a fixed capacitor
    m, n = devices_for(i, 4)
    cond = 2 * R40 / m * i * i
    sw = 0.32 * 50e3 * 0.45e-3 * (math.sqrt(2) * v / 400) * (math.sqrt(2) * i / 50)
    ind = (60, 20) if i < 40 else (120, 45)
    cost = (n * PROTO_DEV + 4 * 18 + c_uf * CAP_USD_UF[0] + ind[0] + 150, n * P1K_DEV + 4 * 9 + c_uf * CAP_USD_UF[1] + ind[1] + 85)
    rows.append(dict(name="B. Chopper-controlled capacitor", side=side, c_uf=c_uf, i=i, dev=n,
                     loss=cond + sw + q / 1e3 * CAP_W_KVAR + 3 + 2, cost=cost, vol=c_uf * CAP_ML_UF / 1e3 + 0.9,
                     note="continuous 0 to full, lagging loads only"))
    # C. STATCOM: full bridge + DC link, here with film or electrolytic storage for the 2f ripple
    vdc = 1.62 * v
    c_dc = q / (W * vdc * 0.1 * vdc) * 1e6
    m, n = devices_for(i, 4)
    cond = 2 * R40 / m * i * i
    sw = 0.64 * 50e3 * 0.45e-3 * (vdc / 400) * (math.sqrt(2) * i / 50)
    cost = (n * PROTO_DEV + 4 * 18 + c_dc * 0.06 + 90 + 220, n * P1K_DEV + 4 * 9 + c_dc * 0.025 + 40 + 120)
    rows.append(dict(name="C. STATCOM (inverter + DC link)", side=side, c_uf=c_dc, i=i, dev=n,
                     loss=cond + sw + 6 + 5 + 3, cost=cost, vol=c_dc * 1.2 / 1e3 + 1.5,
                     note=f"lagging and leading, harmonics; {vdc:.0f} V DC link, electrolytic"))
    return rows


def main():
    print("Reactive power to be supplied\n")
    print("load power factor | load 10 kVA: P, Q        | load 10 kW: S, Q")
    for pf in (0.8, 0.6):
        s = math.sqrt(1 - pf * pf)
        print(f"      {pf:.1f}         | {10*pf:.0f} kW, {10*s:.1f} kvar        | {10/pf:.1f} kVA, {10*s/pf:.1f} kvar")
    for pf in (0.8, 0.6):
        q = S_RATED * math.sqrt(1 - pf * pf)
        print(f"\n=== Correcting a 10 kVA load at {pf} power factor: {q/1e3:.0f} kvar ===")
        print("option                                  | side  | capacitor | current | devices | loss at full Q | cost proto / 1k | volume | notes")
        for v, side in ((V_HV, "277 V"), (V_LV, "120 V")):
            for r in option_rows(q, v, side):
                print(f"{r['name']:39s} | {r['side']} | {r['c_uf']:6.0f} uF | {r['i']:5.0f} A | {r['dev']:4d}    | {r['loss']:5.0f} W ({r['loss']/q*100:.2f} %) | "
                      f"${r['cost'][0]:5.0f} / ${r['cost'][1]:4.0f}  | {r['vol']:4.1f} L | {r['note']}")
    # effect on the main chopper (loss figures from chopper_doe.py, 120 <-> 277 V)
    print("\n=== Effect on the block, 10 kVA load at 0.6 power factor (6 kW real) ===")
    full, at60 = 149.0, 70.0          # W: main chopper at 83 A, and at 50 A (interpolated)
    b_hv = option_rows(8e3, V_HV, "277 V")[1]["loss"]
    b_lv = option_rows(8e3, V_LV, "120 V")[1]["loss"]
    for name, loss, src in (("no correction", full, "0.60"),
                            ("option B on the 277 V side", full + b_hv, "1.00"),
                            ("option B on the 120 V side (load side)", at60 + b_lv, "1.00")):
        print(f"  {name:40s} total loss {loss:4.0f} W, efficiency {100*6000/(6000+loss):.2f} %, source power factor {src}")


if __name__ == "__main__":
    main()
