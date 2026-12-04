#!/usr/bin/env python3
"""Revision H: efficiency from no load to 100 % load in 1 % steps, both ratios, at two enclosure temperatures.

Same loss model as revh_design.py (../../tools/chopper_doe.py).  New here: the junction temperature is solved at every
point from the enclosure air temperature instead of being fixed (the headline figures use 50 C at 35 % load and 80 C at
100 % load).  Heatsink-to-air resistance: 0.085 K/W with the fans running (the requirement in docs/DESIGN.md) and
0.6 K/W in still air (EST); the model switches the fans on when the block dissipates more than 80 W.
Writes ../docs/results_efficiency.json, ../docs/efficiency_curve.csv and ../docs/img/efficiency_curve.png.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import chopper_doe as cd
import dab_design as dd
import device_select as ds

PART, M, L_PH, STACKS, CORE = "IMZA120R012M2H", 2, 32e-6, 3, "E65/32/27"
RTH_FAN, RTH_STILL = 0.085, 0.6       # K/W heatsink to enclosure air
AMBIENTS = (25.0, 50.0)


def point(mod, ind, frac, v_hi, t_air):
    """Loss breakdown with the junction temperature solved for this load and air temperature."""
    p_out = frac * dd.P_CONT
    tj = t_air + 10.0
    for _ in range(8):
        f, r = cd.best_f(mod, M, ind, p_out, v_hi, tj)
        semis = r["switch conduction"] + r["switching"] + r["body diode (dead time)"]
        sink = t_air + semis * (RTH_FAN if "fans" in r else RTH_STILL)
        tj_new = sink + semis / (4 * cd.N_PH) * (mod.rth_jc + mod.rth_cs)      # average over the eight switch groups
        if abs(tj_new - tj) < 0.2:
            break
        tj = tj_new
    return f, r, tj, sink


def main():
    dd.V_GATE_SWING = 20.5
    base = ds.module(PART)
    mod = base.par(M)
    ind = cd.inductor(L_PH, STACKS, CORE)
    rows, res = [], {}
    for v_hi in cd.RATIOS:
        for t_air in AMBIENTS:
            key = f"{v_hi:.0f}V_{t_air:.0f}C"
            res[key] = []
            for pct in range(0, 101):
                f, r, tj, sink = point(mod, ind, pct / 100, v_hi, t_air)
                p_out = pct / 100 * dd.P_CONT
                eta = p_out / (p_out + r["total"]) if pct else 0.0
                res[key].append(dict(load_pct=pct, p_out_w=p_out, loss_w=r["total"], efficiency=eta, f_khz=f / 1e3, tj_c=tj, sink_c=sink, fans="fans" in r,
                                     zvs_fraction=r["zvs_fraction"]))
                rows.append([f"{v_hi:.0f}", f"{t_air:.0f}", pct, f"{p_out:.0f}", f"{r['total']:.2f}", f"{eta*100:.3f}", f"{f/1e3:.0f}", f"{tj:.1f}", "on" if "fans" in r else "off"])
    json.dump(res, open(os.path.join(HERE, "..", "docs", "results_efficiency.json"), "w"), indent=1)
    with open(os.path.join(HERE, "..", "docs", "efficiency_curve.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["high-side voltage V", "enclosure air C", "load %", "output W", "loss W", "efficiency %", "switching frequency kHz", "junction C", "fans"])
        w.writerows(rows)

    fig, ax = plt.subplots(1, 2, figsize=(14, 5.6), facecolor="white", gridspec_kw=dict(width_ratios=[1.5, 1]))
    col = {"277V_25C": "#1f77b4", "277V_50C": "#d62728", "230V_25C": "#6baed6", "230V_50C": "#fc9272"}
    for key, pts in res.items():
        v, t = key.split("_")
        x = [p["load_pct"] for p in pts[1:]]
        ax[0].plot(x, [p["efficiency"] * 100 for p in pts[1:]], color=col[key], lw=1.8, label=f"{v[:-1]} V : 120 V, {t[:-1]} °C enclosure air")
        ax[1].plot([p["load_pct"] for p in pts], [p["loss_w"] for p in pts], color=col[key], lw=1.8)
    ax[0].axhline(cd.TARGET * 100, color="k", ls="--", lw=0.8)
    ax[0].plot([35], [cd.TARGET * 100], "kv", ms=7)
    ax[0].annotate("requirement: 99.06 % at 35 % load", (35, cd.TARGET * 100), textcoords="offset points", xytext=(8, -14), fontsize=8)
    ax[0].set_ylim(97.0, 99.5); ax[0].set_xlim(0, 100)
    ax[0].set_xlabel("load, % of 10 kW"); ax[0].set_ylabel("efficiency, %  (output / (output + loss))")
    ax[0].set_title("Predicted efficiency, 1 % steps (below 5 % load it falls off the scale; see the table)", fontsize=10)
    ax[0].grid(alpha=0.3); ax[0].legend(fontsize=8, loc="lower right")
    ax[1].set_xlabel("load, % of 10 kW"); ax[1].set_ylabel("total loss, W"); ax[1].set_xlim(0, 100); ax[1].grid(alpha=0.3)
    ax[1].set_title("Loss (the step is the fans switching on above 80 W)", fontsize=10)
    fig.text(0.5, 0.005, "Loss model, not a measurement.  Unity power factor, 60 Hz sine, nominal voltages, STATCOM idle, thermally settled.", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(os.path.join(HERE, "..", "docs", "img", "efficiency_curve.png"), dpi=160)

    print("load %  |" + "".join(f" {k:>12s}" for k in res))
    for pct in (0, 1, 2, 3, 5, 10, 15, 20, 25, 35, 50, 75, 100):
        print(f"{pct:6d}  |" + "".join(f" {res[k][pct]['efficiency']*100:7.3f}%{'*' if res[k][pct]['fans'] else ' '}   " for k in res))
    k = "277V_50C"
    print("no-load loss, W:", {key: round(v[0]["loss_w"], 2) for key, v in res.items()})
    pk = {key: max(v[1:], key=lambda p: p["efficiency"]) for key, v in res.items()}
    print("peak:", {key: (p["load_pct"], round(p["efficiency"] * 100, 3)) for key, p in pk.items()})
    print("at 35 %:", {key: (round(v[35]["efficiency"] * 100, 3), round(v[35]["tj_c"], 1), v[35]["f_khz"]) for key, v in res.items()})
    print("at 100 %:", {key: (round(v[100]["efficiency"] * 100, 3), round(v[100]["tj_c"], 1), round(v[100]["sink_c"], 1)) for key, v in res.items()})
    print("fans switch on at:", {key: next((p["load_pct"] for p in v if p["fans"]), None) for key, v in res.items()})


if __name__ == "__main__":
    main()
