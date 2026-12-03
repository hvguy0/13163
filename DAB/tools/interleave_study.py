#!/usr/bin/env python3
"""How many interleaved phases?  Sweeps 1 to 10 phases of the non-isolated chopper through the loss model of chopper_doe.py.

For each phase count it sizes a ferrite inductor per phase on a standard E-core set, keeps the zero-voltage-switching condition at
35 % load, and reports efficiency, peak-load junction temperature, part counts, port ripple and estimated cost.
Core data, prices and catalogue inductor figures are estimates or search-result values, not checked against datasheets.

Run:  python3 interleave_study.py        (about two minutes)
"""
import json
import math
import os

import numpy as np

import chopper_doe as cd
import dab_cost as dc
import dab_design as dd

# standard ferrite E-core sets: Ae m2, Ve m3, winding window m2, mean turn m, core depth m   (EST from memory of the catalogues)
CORES = {
    "E42/21/20": (234e-6, 22.7e-6, 256e-6, 0.100, 0.020),
    "E55/28/25": (420e-6, 52.0e-6, 386e-6, 0.125, 0.025),
    "E65/32/27": (535e-6, 78.7e-6, 537e-6, 0.150, 0.027),
    "E71/33/32": (683e-6, 102e-6, 570e-6, 0.165, 0.032),
    "E80/38/20": (392e-6, 72.3e-6, 1110e-6, 0.155, 0.020),
    "E100/60/28": (738e-6, 202e-6, 2136e-6, 0.182, 0.0275),
}
GATE_SUPPLY_Q = 0.85 / 7           # W quiescent per isolated gate supply
MAX_PWM = 36                       # TMS320F28P65x: 18 ePWM modules


def inductor(l, n_ph, core, stacks):
    ae, ve, win, mlt, depth = CORES[core]
    ae, ve, mlt = ae * stacks, ve * stacks, mlt + 2 * depth * (stacks - 1)
    i_pk = math.sqrt(2) * dd.I_PEAK / n_ph + math.sqrt(2) * cd.V_LO * (1 - cd.V_LO / max(cd.RATIOS)) / (cd.F_MIN * l) / 2
    n = math.ceil(l * i_pk / (cd.B_MAX * ae))
    a_cu = cd.K_CU * win / n
    rdc = dd.rho_cu(60.0) * n * mlt / a_cu
    return dict(l=l, core=core, stacks=stacks, n=n, ae=ae, ve=ve, rdc=rdc, i_pk=i_pk, a_cu_mm2=a_cu * 1e6,
                mass=ve * 4850 + n * mlt * a_cu * 8960, energy_mJ=0.5 * l * i_pk ** 2 * 1e3,
                j_cont=(dd.P_CONT / cd.V_LO / n_ph) / (a_cu * 1e6))


def evaluate(n_ph, m, ind, base=dc.D40):
    cd.N_PH = n_ph
    cd.STANDBY["isolated gate supplies (quiescent, 7 off)"] = GATE_SUPPLY_Q * (2 * n_ph + 3)
    mod = base.par(m)
    res = dict(n_ph=n_ph, m=m, ind=ind, devices=4 * n_ph * m, pts={})
    for v_hi in cd.RATIOS:
        f35, p35 = cd.best_f(mod, m, ind, cd.LOAD_FRAC * dd.P_CONT, v_hi, 50.0)
        f100, p100 = cd.best_f(mod, m, ind, dd.P_CONT, v_hi, 80.0)
        tj = 100.0
        for _ in range(8):
            pk = cd.losses(mod, m, ind, cd.V_LO * dd.I_PEAK, v_hi, cd.F_MIN, tj)
            duty = cd.V_LO / v_hi
            p_grp = (max(duty, 1 - duty) * pk["switch conduction"] / 2 + pk["switching"] + pk["body diode (dead time)"]) / n_ph
            tj = min(dd.T_SINK_CONT + dd.DT_SINK_PEAK + p_grp * (mod.rth_jc + mod.rth_cs), 400.0)
        res["pts"][int(v_hi)] = dict(f35=f35, p35=p35, eta35=3500 / (3500 + p35["total"]), p100=p100, eta100=dd.P_CONT / (dd.P_CONT + p100["total"]), tj=tj)
    res["eta35"] = min(p["eta35"] for p in res["pts"].values())
    res["eta100"] = min(p["eta100"] for p in res["pts"].values())
    res["tj"] = max(p["tj"] for p in res["pts"].values())
    # cost at 1000 units: everything that changes with the phase count (EST)
    _, dev1k = dc.dev_price(mod)
    drv = 9.0 if m >= 3 else 6.0                       # a smaller driver is enough for one or two devices
    res["cost"] = dict(switches=4 * n_ph * m * dev1k, drivers=4 * n_ph * drv, gate_supplies=2 * n_ph * 7.0, current_sensors=n_ph * 5.0,
                       inductors=n_ph * (12 + 16 * ind["mass"]))
    res["var_cost"] = sum(res["cost"].values())
    return res


def main():
    rows = []
    for n_ph in (1, 2, 3, 4, 5, 6, 8, 10):
        ms = [m for m in range(1, 13) if 28 <= 4 * n_ph * m <= 52]
        for l1 in (12e-6, 14e-6, 16e-6, 18e-6, 20e-6):     # inductance of all phases in parallel; per phase it is n_ph times this
            l = l1 * n_ph
            cands = []
            for core in CORES:
                for stacks in (1, 2, 3):
                    ind = inductor(l, n_ph, core, stacks)
                    if ind["j_cont"] <= 4.5 and ind["n"] >= 3:      # A/mm2 at rated current, and a sensible turn count
                        cands.append(ind)
            cands.sort(key=lambda i: i["mass"])
            for ind in cands[:7]:
                for m in ms:
                    r = evaluate(n_ph, m, ind)
                    if r["tj"] <= dd.TJ_LIMIT:
                        rows.append(r)
        print(f"  swept {n_ph} phase(s)", flush=True)

    print("\n=== A. Cheapest design per phase count that reaches 99.15 % at 35 % load (or the most efficient one if none does) ===")
    hdr = "phases | per group | devices | drivers | gate supplies | PWM | L per phase | core set          | each kg | total kg | Ipk/phase | eta 35 % | eta 100 % | Tj 20 kW | ripple in/out A rms | var. cost"
    print(hdr)
    pick = {}
    for n_ph in sorted({r["n_ph"] for r in rows}):
        sel = [r for r in rows if r["n_ph"] == n_ph]
        ok = [r for r in sel if r["eta35"] >= 0.9915]
        r = min(ok, key=lambda r: r["var_cost"]) if ok else max(sel, key=lambda r: r["eta35"])
        pick[n_ph] = r
        i, p = r["ind"], r["pts"][277]["p100"]
        print(f"{n_ph:6d} | {r['m']:9d} | {r['devices']:7d} | {4*n_ph:7d} | {2*n_ph+3:13d} | {4*n_ph+4:3d} | {i['l']*1e6:8.0f} uH | {i['stacks']}x {i['core']:14s} | "
              f"{i['mass']:7.2f} | {n_ph*i['mass']:8.2f} | {i['i_pk']:7.0f} A | {r['eta35']*100:7.3f}  | {r['eta100']*100:8.2f}  | {r['tj']:6.0f} C | "
              f"{p['cap_rms_in']:8.1f} / {p['cap_rms_out']:4.1f}    | ${r['var_cost']:6.0f}")

    print("\n=== B. Loss at 35 % load (277 V) by item, W ===")
    keys = ["switch conduction", "switching", "body diode (dead time)", "gate drive", "inductor copper", "inductor core", "capacitor ESR",
            "fuses, EMI chokes, bus", "harmonic damping networks", "standby", "total"]
    print(f"{'':28s}" + "".join(f"{n:>8d}" for n in pick))
    for k in keys:
        print(f"{k:28s}" + "".join(f"{pick[n]['pts'][277]['p35'][k]:8.1f}" for n in pick))

    print("\n=== D. Could a catalogue inductor do it?  Energy each phase inductor must store at the 20 kW peak ===")
    cat = {"Coilcraft AGP4233-104 (ferrite, 100 uH, about 7 A sat)": 0.5 * 100e-6 * 6.9 ** 2 * 1e3,
           "Vishay IHDM-1107BB (powdered iron, 12 uH, 61 A sat)": 0.5 * 12e-6 * 61 ** 2 * 1e3}
    for k, v in cat.items():
        print(f"  {k}: stores about {v:.1f} mJ")
    for n_ph, r in pick.items():
        i = r["ind"]
        print(f"  {n_ph:2d} phases: {i['l']*1e6:4.0f} uH at {i['i_pk']:4.0f} A -> {i['energy_mJ']:5.0f} mJ each, {n_ph*i['energy_mJ']:5.0f} mJ in total")

    out = {str(n): dict(m=r["m"], devices=r["devices"], l_uH=r["ind"]["l"] * 1e6, core=f"{r['ind']['stacks']}x {r['ind']['core']}", mass_each=r["ind"]["mass"],
                        turns=r["ind"]["n"], i_pk=r["ind"]["i_pk"], eta35=r["eta35"], eta100=r["eta100"], tj=r["tj"], var_cost=r["var_cost"], cost=r["cost"],
                        loss35=r["pts"][277]["p35"]) for n, r in pick.items()}
    json.dump(out, open(os.path.join(dd.OUT, "results_interleave.json"), "w"), indent=1, default=float)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ns = list(pick)
    fig, ax = plt.subplots(1, 4, figsize=(17, 4.2))
    ax[0].plot(ns, [pick[n]["eta35"] * 100 for n in ns], "o-")
    ax[0].axhline(99.06, color="C3", ls="--", lw=1)
    ax[0].set_title("Efficiency at 35 % load, %")
    ax[1].bar([str(n) for n in ns], [pick[n]["ind"]["mass"] for n in ns])
    ax[1].set_title("Mass of each inductor, kg")
    ax[2].plot(ns, [pick[n]["pts"][277]["p100"]["cap_rms_in"] for n in ns], "o-", label="input capacitors")
    ax[2].plot(ns, [pick[n]["pts"][277]["p100"]["cap_rms_out"] for n in ns], "s-", label="output capacitors")
    ax[2].set_title("Capacitor ripple current at full load, A rms")
    ax[2].legend(fontsize=8)
    ax[3].plot(ns, [pick[n]["var_cost"] for n in ns], "o-")
    ax[3].set_title("Phase-dependent cost at 1000 units, $")
    for a in ax:
        a.set_xlabel("interleaved phases")
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(dd.OUT, "img", "interleave_study.png"), dpi=130, facecolor="white")


if __name__ == "__main__":
    main()
