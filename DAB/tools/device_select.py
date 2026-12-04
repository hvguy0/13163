#!/usr/bin/env python3
"""Which SiC switch for the 10 kVA block?  Every candidate from the December 2026 market survey is put through the
same loss, thermal and cost model as the present design (chopper_doe.py, 32 uH on 3 x E65/32/27 per phase), for every
number of devices per switch group, and the STATCOM bridge is sized with the same part.

Data quality is recorded per part in SRC:  D = read from the manufacturer's datasheet,  S = search-result snippet of a
datasheet or distributor table (not opened),  E = my estimate by scaling from a similar part.
Prices are distributor snapshots at the largest visible break (usually 450-1000 pieces), not quotes.
Writes docs/results_device_select.json and docs/img/device_select.png.   Run:  python3 device_select.py
"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import dab_design as dd
import dab_cost as dc
import chopper_doe as cd

HERE = os.path.dirname(os.path.abspath(__file__))
# name: (maker, volts, rds25 mohm at the drive voltage given, drive V, hot/cold ratio, at C, rth_jc, Co(tr)-equivalent pF 0-800 V,
#        Qg nC, IDM A, price USD, price source, data quality "rds,ratio,rth,coss,price", note)
C = {
 "C3M0040120K":      ("Wolfspeed", 1200, 40, 15, 1.70, 175, 0.46, 197, 99, 223, 7.45, "DigiKey 510", "D,D,D,D,S", "present part"),
 "C3M0032120K":      ("Wolfspeed", 1200, 32, 15, 1.80, 175, 0.44, 250, 118, 264, 6.65, "DigiKey 510", "D,D,D,E,S", ""),
 "C3M0021120K":      ("Wolfspeed", 1200, 21, 15, 1.81, 175, 0.32, 350, 162, 200, 12.50, "DigiKey 510", "D,D,D,E,S", ""),
 "C3M0016120K":      ("Wolfspeed", 1200, 16, 15, 1.81, 175, 0.23, 404, 223, 321, 15.69, "Richardson 450", "D,D,D,D,S", ""),
 "C4MS025120K":      ("Wolfspeed", 1200, 25, 18, 1.88, 175, 0.41, 238, 125, 274, 6.11, "DigiKey 510", "D,D,D,D,S", "Gen 4, new in 2026"),
 "C4MS036120K":      ("Wolfspeed", 1200, 36, 18, 1.88, 175, 0.55, 173, 88, 193, 6.04, "DigiKey 510", "D,D,D,D,S", "Gen 4"),
 "C4MS047120K":      ("Wolfspeed", 1200, 47, 18, 1.88, 175, 0.62, 136, 68, 147, 3.21, "DigiKey 510", "D,D,D,D,S", "Gen 4"),
 "C4MS065120K":      ("Wolfspeed", 1200, 65, 18, 1.88, 175, 0.82, 108, 51, 105, 3.00, "Richardson 2.73 unverified", "D,D,D,D,S", "Gen 4; price doubtful"),
 "IMZA120R012M2H":   ("Infineon", 1200, 12, 18, 2.08, 150, 0.31, 344, 124, 455, 15.70, "DigiKey 510", "D,D,D,D,S", "CoolSiC G2; threshold 3.5-5.1 V; 2 us short-circuit rating"),
 "IMZA120R017M2H":   ("Infineon", 1200, 17, 18, 2.06, 150, 0.39, 245, 89, 345, 10.43, "DigiKey 510", "D,D,D,D,S", "CoolSiC G2"),
 "IMZA120R022M2H":   ("Infineon", 1200, 22, 18, 2.06, 150, 0.46, 190, 71, 170, 7.98, "DigiKey 120", "S,E,S,E,S", "CoolSiC G2"),
 "IMZA120R026M2H":   ("Infineon", 1200, 25, 18, 2.08, 150, 0.52, 166, 60, 245, 6.10, "DigiKey AT, EUR 5.58 @510", "D,D,D,D,S", "CoolSiC G2; no USD price found"),
 "IMZA120R034M2H":   ("Infineon", 1200, 34, 18, 2.06, 150, 0.61, 122, 45, 130, 5.82, "DigiKey 510", "S,E,S,E,S", "CoolSiC G2"),
 "IMZA120R040M2H":   ("Infineon", 1200, 40, 18, 2.06, 150, 0.69, 105, 39, 110, 5.60, "DigiKey SG, SGD 7.55 @510", "S,S,S,E,S", "CoolSiC G2; no USD price found"),
 "NTH4L014N120M3P":  ("onsemi", 1200, 14, 18, 1.90, 175, 0.22, 500, 329, 407, 18.42, "DigiKey 450", "S,E,E,E,S", "51-75 week lead time quoted"),
 "NTH4L022N120M3S":  ("onsemi", 1200, 22, 18, 1.90, 175, 0.43, 280, 137, 275, 11.07, "DigiKey 510", "S,E,S,E,S", "DigiKey out of stock"),
 "NTH4L030N120M3S":  ("onsemi", 1200, 29, 18, 1.90, 175, 0.50, 200, 107, 193, 6.43, "Avnet 480", "S,E,E,E,S", "not priced at DigiKey or Mouser"),
 "NTH4L040N120M3S":  ("onsemi", 1200, 40, 18, 1.90, 175, 0.60, 150, 75, 140, 8.04, "DigiKey 510", "S,E,E,E,S", ""),
 "SCT020W120G3-4AG": ("ST", 1200, 18.5, 18, 1.80, 175, 0.40, 270, 110, 281, 10.52, "Mouser 600", "S,E,E,E,S", "automotive grade"),
 "SCT015W120G3-4AG": ("ST", 1200, 15, 18, 1.80, 175, 0.30, 330, 167, 404, 14.85, "DigiKey 510", "S,E,E,E,S", "automotive grade"),
 "NSF040120L4A1":    ("Nexperia", 1200, 40, 15, 1.60, 175, 0.49, 190, 95, 160, 5.75, "Mouser reel", "S,E,S,E,S", "20 in stock at snapshot"),
 "S1M040120H":       ("Sichain", 1200, 40, 15, 1.80, 175, 0.42, 245, 76, 180, 2.35, "LCSC 990", "S,E,E,E,S", "Chinese maker; in stock at LCSC and JLCPCB; no independent reliability data"),
 "S1M032120H":       ("Sichain", 1200, 32, 15, 1.80, 175, 0.40, 275, 96, 200, 4.81, "LCSC, tier unknown", "S,E,E,E,S", "69 in stock"),
 "S1M014120H":       ("Sichain", 1200, 17, 15, 1.80, 175, 0.24, 500, 230, 350, 6.06, "LCSC, tier unknown", "S,E,E,E,S", "17 mohm at 15 V, 14 at 18 V; 237 in stock"),
 # lower voltage classes: usable in the chopper only with a different surge clamp (see the report)
 "C3M0015065K":      ("Wolfspeed", 650, 15, 15, 1.33, 175, 0.35, 420, 188, 418, 9.21, "DigiKey 510", "D,D,D,E,S", "650 V"),
 "NTH4L023N065M3S":  ("onsemi", 650, 23, 18, 1.50, 175, 0.50, 260, 80, 200, 5.57, "DigiKey 450 via aggregator", "S,E,E,E,S", "650 V"),
 "IMZA65R007M2H":    ("Infineon", 650, 7, 18, 1.70, 150, 0.25, 800, 170, 500, 21.08, "DigiKey 120", "S,E,E,E,S", "650 V"),
 "UJ4SC075006K4S":   ("onsemi (ex Qorvo)", 750, 5.9, 12, 1.90, 175, 0.21, 900, 164, 588, 36.40, "DigiKey 60 / Future 600", "S,E,E,E,S", "750 V JFET cascode; paralleling needs snubbers"),
}
ETA_AIM = 0.9915          # the margin the present design holds over the 99.06 % target
PER_DEV_EXTRA = (2.0, 1.0)  # USD per device (proto, 1k) on top of the model's assembly figure: two gate resistors, Kelvin resistor,
                          # pad, lead forming, 6.8 cm2 of six-layer board (EST)
L_PH, STACKS, CORE = 32e-6, 3, "E65/32/27"
# STATCOM bridge (statcom_design.py figures)
ST_VDC, ST_F, ST_I, ST_EREF = 520.0, 50e3, 8e3 / 230.0, 0.45e-3


def module(name):
    mk, v, r, vg, ratio, t_hot, rth, cotr, qg, idm, price, *_ = C[name]
    tc = (ratio - 1) / (t_hot - 25)
    qoss400 = cotr * 1e-12 * 800 / 2 ** 0.55
    return dd.Module(name, r * 1e-3, tc, rth, qoss400, qg * 1e-9, price * 1.9, rth_cs=0.45)


def statcom(name, m):
    mod = module(name)
    cond = 2 * mod.rds(100.0) / m * ST_I ** 2
    eoss = 0.4 * mod.qoss400 * 400 * (ST_VDC / 400) ** 1.55            # stored energy at the link voltage
    sw = 2 * ST_F * ST_EREF * (ST_VDC / 400) * (0.9 * ST_I / 50) + 4 * m * ST_F * eoss * 0.5
    tj = 65 + 15 + (cond / 4 + sw / 4) / m * (mod.rth_jc + 0.45)
    return cond + sw, tj


def run():
    rows = []
    for name in C:
        mk, v, r, vg, ratio, t_hot, rth, cotr, qg, idm, price, psrc, q, note = C[name]
        base = module(name)
        dc.PRICE_1K = {base.rds25: price}
        # STATCOM: fewest devices that stay under 125 C and lose no more than the present 3 x 40 mohm bridge + 10 %
        ref_loss = statcom("C3M0040120K", 3)[0]
        m_st = next(m for m in range(1, 9) if statcom(name, m)[1] <= 125 and statcom(name, m)[0] <= ref_loss * 1.10)
        for m in range(1, 11):
            if m * (40.0 / r) > 9.5 or m * (40.0 / r) < 2.5:
                continue
            e = cd.evaluate(base, m, L_PH, STACKS, core=CORE)
            n_ch, n_st = 8 * m, 4 * m_st
            k1 = e["k1"] + n_st * price + (n_ch + n_st) * PER_DEV_EXTRA[1] + n_st * 1.2
            i_dev_pk = 148.0 / m
            rows.append(dict(part=name, maker=mk, volts=v, rds=r, drive=vg, m=m, m_st=m_st, devices=n_ch + n_st, eta35=e["eta35"],
                             eta100=min(p["eta100"] for p in e["pts"].values()), tj_pk=e["tj_pk"], k1=k1, switches_k1=(n_ch + n_st) * price,
                             price=price, price_src=psrc, quality=q, note=note, i_dev_pk=i_dev_pk, idm=idm,
                             ok=bool(e["eta35"] >= ETA_AIM and e["tj_pk"] <= dd.TJ_LIMIT and i_dev_pk * 3.0 <= idm),
                             ok_target=bool(e["eta35"] >= cd.TARGET and e["tj_pk"] <= dd.TJ_LIMIT and i_dev_pk * 3.0 <= idm)))
    return rows


def main():
    rows = run()
    ref = next(r for r in rows if r["part"] == "C3M0040120K" and r["m"] == 6)
    print(f"Present design: 6 x C3M0040120K per group, {ref['devices']} devices, {ref['eta35']*100:.3f} % at 35 %, {ref['eta100']*100:.2f} % at 100 %, "
          f"switches ${ref['switches_k1']:.0f}, block ${ref['k1']:.0f} (with the survey price of ${ref['price']:.2f}; the earlier model used $6.50)\n")
    best = {}
    for r in rows:
        if r["ok"] and (r["part"] not in best or r["k1"] < best[r["part"]]["k1"]):
            best[r["part"]] = r
    print("Cheapest design per part that holds %.2f %% at 35 %% load, 125 C at the 20 kW peak, and keeps a threefold sharing margin on pulsed current" % (ETA_AIM * 100))
    print(f"{'part':18s} {'maker':10s} {'V':>5s} {'mohm':>5s} {'per grp':>7s} {'ST':>3s} {'devices':>7s} {'eta35':>7s} {'eta100':>7s} {'Tj pk':>6s} {'$ each':>7s} {'switch $':>8s} {'block $':>8s} {'vs now':>7s}  data")
    for r in sorted(best.values(), key=lambda r: r["k1"]):
        print(f"{r['part']:18s} {r['maker'][:10]:10s} {r['volts']:5d} {r['rds']:5.1f} {r['m']:7d} {r['m_st']:3d} {r['devices']:7d} {r['eta35']*100:7.3f} {r['eta100']*100:7.2f} {r['tj_pk']:6.0f} "
              f"{r['price']:7.2f} {r['switches_k1']:8.0f} {r['k1']:8.0f} {r['k1']-ref['k1']:+7.0f}  {r['quality']}")
    none = [p for p in C if p not in best]
    print("no design meets the aim within the sweep:", ", ".join(none) or "none")
    print("\nFewest devices per part (same conditions), and what it costs against the present design")
    few = {}
    for r in rows:
        if r["ok"] and (r["part"] not in few or r["devices"] < few[r["part"]]["devices"]):
            few[r["part"]] = r
    for r in sorted(few.values(), key=lambda r: (r["devices"], r["k1"]))[:14]:
        print(f"  {r['devices']:3d} devices  {r['m']} x {r['part']:18s} + {r['m_st']} per STATCOM switch   {r['eta35']*100:.3f} % / {r['eta100']*100:.2f} %   block ${r['k1']:.0f} ({r['k1']-ref['k1']:+.0f})   peak per device {r['i_dev_pk']:.0f} A of {r['idm']} A")
    json.dump(dict(reference=ref, cheapest=sorted(best.values(), key=lambda r: r["k1"]), fewest=sorted(few.values(), key=lambda r: r["devices"]), all=rows,
                   parts={k: dict(zip(("maker", "volts", "rds_mohm", "drive_v", "hot_ratio", "hot_at_c", "rth_jc", "cotr_pf", "qg_nc", "idm_a", "price", "price_src", "quality", "note"), v)) for k, v in C.items()}),
              open(os.path.join(HERE, "..", "docs", "results_device_select.json"), "w"), indent=1)

    fig, ax = plt.subplots(figsize=(11, 6.5), facecolor="white")
    col = {"Wolfspeed": "#4c78a8", "Infineon": "#f58518", "onsemi": "#54a24b", "ST": "#b279a2", "Nexperia": "#9d755d", "Sichain": "#e45756", "onsemi (ex Qorvo)": "#72b7b2"}
    for r in rows:
        if r["ok"]:
            ax.scatter(r["devices"], r["k1"], s=22, color=col[r["maker"]], alpha=0.35, marker="o" if r["volts"] == 1200 else "^")
    for r in best.values():
        ax.scatter(r["devices"], r["k1"], s=60, color=col[r["maker"]], edgecolor="k", marker="o" if r["volts"] == 1200 else "^", zorder=3)
        ax.annotate(f"{r['m']}x {r['part']}", (r["devices"], r["k1"]), textcoords="offset points", xytext=(5, 4), fontsize=6.5)
    ax.scatter(ref["devices"], ref["k1"], s=160, facecolor="none", edgecolor="k", lw=1.5, zorder=4)
    ax.annotate("present design", (ref["devices"], ref["k1"]), textcoords="offset points", xytext=(8, -12), fontsize=8)
    for mk, c_ in col.items():
        ax.scatter([], [], color=c_, label=mk)
    ax.scatter([], [], color="grey", marker="^", label="650 / 750 V (needs a different surge clamp)")
    ax.set_xlabel("TO-247 devices in the block (chopper + STATCOM)"); ax.set_ylabel("block cost at 1000 units, USD (model)")
    ax.set_title(f"Designs that hold {ETA_AIM*100:.2f} % at 35 % load; outlined = cheapest per part", fontsize=10)
    ax.legend(fontsize=7); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "..", "docs", "img", "device_select.png"), dpi=150)


if __name__ == "__main__":
    main()
