#!/usr/bin/env python3
"""Gate-timing offsets for revision H: two IMZA120R012M2H per group, separate turn-on and turn-off resistors at each device.

Reuses the gate-bus simulation of ../../tools/gate_timing.py with the device, drive and layout of this revision.
Gate-path lengths come from ../kicad/sst10kva/gate_lengths.json (pcb_gatelen.py); branches that are not routed use
the straight-line estimate that file carries.  Values marked EST are estimates.
Writes ../docs/results_gate_timing.json.      Run:  python3 gate_timing_h.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import gate_timing as gt

GLH = json.load(open(os.path.join(HERE, "..", "kicad", "sst10kva", "gate_lengths.json")))
# ---- device: IMZA120R012M2H, datasheet revision 1.20
gt.VTH_MIN, gt.VTH_TYP, gt.VTH_MAX = 3.5, 4.2, 5.1
gt.VTH_LOT = 0.3                                  # V, +/- inside a matched pair bought as one lot (EST); pairs are to be matched tighter
gt.VTH_TC = -6.7e-3                               # V/K (4.2 V at 25 C, 3.2 V at 175 C)
gt.CISS, gt.CGD, gt.CDS = 4.05e-9, 70e-12, 260e-12   # Ciss datasheet; CGD, CDS charge-equivalent at about 400 V (EST from Qgd 34 nC, Co(tr) 344 pF)
gt.RG_INT = 4.0
gt.GFS, gt.I_GFS = 38.0, 57.0
gt.KSQ = gt.GFS ** 2 / (4 * gt.I_GFS)
gt.RDS = 0.019                                    # ohm at about 100 C
gt.I_PULSE_LIMIT = 455.0
gt.RTH_JS = 0.31 + 0.45
# ---- drive
gt.VON, gt.VOFF = 18.0, -2.5
gt.R_ON = gt.R_OFF = 0.0                          # nothing shared: the driver outputs go straight to the two buses
gt.R_G, gt.R_K = 1.8, 0.47                        # per device (turn-on and turn-off resistors are equal here)
LMM = gt.L_PER_MM["over its return plane"]        # the layout rule of this revision; the autorouted track does not yet follow it
N = 2


def nets():
    """One ladder per switch position, from the turn-on bus (the turn-off bus runs beside it)."""
    out = {}
    for net, v in GLH.items():
        if net.startswith("GON_"):
            out[net[4:]] = dict(card_mm=v["card_mm"] or 30.0, main=v["main"])
    return out


def main():
    rng = np.random.default_rng(1)
    gt.GL.clear(); gt.GL.update(nets())
    chop = [k for k in gt.GL if len(gt.GL[k]["main"]) == N]
    tot = {k: gt.GL[k]["card_mm"] + gt.GL[k]["main"][-1][0] for k in gt.GL}
    worst = max(chop, key=tot.get)
    res = dict(lengths_mm={k: [gt.GL[k]["card_mm"]] + [x[0] for x in gt.GL[k]["main"]] for k in gt.GL},
               unrouted=[k for k, v in GLH.items() if not v["card_routed"] or not all(x[1] for x in v["main"])])
    print(f"gate path, driver to farthest device: longest {worst} {tot[worst]:.0f} mm, shortest {min(tot.values()):.0f} mm (revision G: about 210 mm)")
    print(f"branches taken as straight-line estimates because they are not routed: {len(res['unrouted'])} of {len(GLH)} nets")

    print(f"\n1. Inside one group of two ({worst})")
    print(f"{'devices':10s} {'load':>6s} | {'on spread':>9s} {'off spread':>10s} | {'peak A':>7s} {'x fair':>6s}")
    rows = []
    for kind in ("nominal", "lot", "datasheet", "corner"):
        for i0 in (gt.I_FULL, gt.I_PEAK):
            vth, rg, cg = gt.population(N, kind, rng)
            r = {}
            for on in (True, False):
                tx, ipk, e = gt.switch(worst, LMM, vth, rg, cg, i0[0 if on else 1], gt.V_PK, on)
                sp = np.nanmax(tx, 1) - np.nanmin(tx, 1)
                r["on" if on else "off"] = dict(spread_ns=float(sp.max() * 1e9), ipk=float(ipk.max()), e_ratio=float((e.max(1) / e.mean(1)).max()))
            pk = max(r["on"]["ipk"], r["off"]["ipk"])
            rows.append(dict(devices=kind, i0=i0[1], on_ns=r["on"]["spread_ns"], off_ns=r["off"]["spread_ns"], ipk=pk, share=pk / (i0[1] / N)))
            print(f"{kind:10s} {i0[1]:5.0f}A | {r['on']['spread_ns']:7.1f}ns {r['off']['spread_ns']:8.1f}ns | {pk:7.1f} {pk/(i0[1]/N):6.2f}")
    res["in_group"] = rows

    # ---- switching loss over the line cycle with this gate network (identical devices)
    v, rg, cg = gt.population(N, "nominal", rng)
    model = json.load(open(os.path.join(HERE, "..", "docs", "results.json")))["points"]["277"]
    res["switching_check"] = dict(model_100_w=model["loss100"]["switching"], model_35_w=model["loss35"]["switching"], cases=[])
    print(f"\nswitching loss over the line cycle, simulated (loss model: {model['loss100']['switching']:.1f} W at 100 %, {model['loss35']['switching']:.1f} W at 35 %)")
    for r_off in (gt.R_G, 1.0):
        chk = {}
        for label, p_frac, f_sw in (("100", 1.0, 50e3), ("35", 0.35, 60e3)):
            t_ = 0.0; th = (np.arange(6) + 0.5) / 6 * np.pi / 2
            for a in th:
                s_ = np.sin(a); vb = gt.V_PK * s_; ia = 83.3 * np.sqrt(2) / 2 * p_frac * s_
                rip = gt.V_LO_PK * s_ * (1 - gt.V_LO_PK / gt.V_PK) / (f_sw * gt.L_PH)
                e = gt.switch(worst, LMM, v, rg - gt.R_G + r_off, cg, ia + rip / 2, vb, False, t_end=200e-9)[2].sum()
                if ia - rip / 2 > 0:
                    e += gt.switch(worst, LMM, v, rg, cg, ia - rip / 2, vb, True, t_end=200e-9)[2].sum()
                t_ += e / len(th)
            chk[label] = 2 * f_sw * t_
        res["switching_check"]["cases"].append(dict(r_off=r_off, sim_100_w=chk["100"], sim_35_w=chk["35"]))
        print(f"  turn-off resistor {r_off} ohm: {chk['100']:.1f} W at 100 %, {chk['35']:.1f} W at 35 %")

    # ---- between groups
    nom = {}
    for net in gt.GL:
        n = len(gt.GL[net]["main"]); v_, rg_, cg_ = gt.population(n, "nominal", rng)
        nom[net] = (float(gt.switch(net, LMM, v_, rg_, cg_, gt.I_FULL[0], gt.V_PK, True)[0].mean() * 1e9),
                    float(gt.switch(net, LMM, v_, rg_, cg_, gt.I_FULL[1], gt.V_PK, False)[0].mean() * 1e9))
    pairs = [("Q1A", "Q3A"), ("Q2A", "Q4A"), ("Q1B", "Q3B"), ("Q2B", "Q4B"), ("QA", "QB"), ("QC", "QD")]
    lay = max(max(abs(nom[a][0] - nom[b][0]), abs(nom[a][1] - nom[b][1])) for a, b in pairs)
    v_, rg_, cg_ = gt.population(N, "nominal", rng)
    def delay(vth_all, vdd, on):
        return float(np.nanmean(gt.switch(worst, LMM, np.full((1, N), vth_all), rg_, cg_, gt.I_FULL[0 if on else 1], gt.V_PK, on, vdd=vdd)[0]) * 1e9)
    vth_on = abs(delay(gt.VTH_MAX, gt.VON, True) - delay(gt.VTH_MIN, gt.VON, True)); vth_off = abs(delay(gt.VTH_MAX, gt.VON, False) - delay(gt.VTH_MIN, gt.VON, False))
    vdd_on = abs(delay(gt.VTH_TYP, gt.VON * (1 - gt.VDD_TOL), True) - delay(gt.VTH_TYP, gt.VON * (1 + gt.VDD_TOL), True))
    vdd_off = abs(delay(gt.VTH_TYP, gt.VON * (1 - gt.VDD_TOL), False) - delay(gt.VTH_TYP, gt.VON * (1 + gt.VDD_TOL), False))
    in_on = max(x["on_ns"] for x in rows if x["devices"] == "corner"); in_off = max(x["off_ns"] for x in rows if x["devices"] == "corner")
    budget = [("Controller edge placement", gt.T_PWM * 1e9, gt.T_PWM * 1e9), ("Driver propagation, part to part (datasheet maximum)", gt.T_SKEW_PP * 1e9, gt.T_SKEW_PP * 1e9),
              ("Gate-path length, worst commutating pair", lay, lay), (f"Group threshold, {gt.VTH_MIN} V against {gt.VTH_MAX} V", vth_on, vth_off),
              (f"Isolated supply voltage, +/-{gt.VDD_TOL*100:.0f} %", vdd_on, vdd_off), ("Slower device inside the group", in_on, in_off)]
    print("\n2. Between two groups that commutate with each other")
    for name, a, b in budget:
        print(f"   {name:55s} turn-on {a:5.1f} ns   turn-off {b:5.1f} ns")
    tot_on, tot_off = sum(b[1] for b in budget), sum(b[2] for b in budget)
    rss = (sum(b[1] ** 2 for b in budget) ** 0.5, sum(b[2] ** 2 for b in budget) ** 0.5)
    print(f"   {'WORST CASE, everything at its limit and adverse':55s} turn-on {tot_on:5.1f} ns   turn-off {tot_off:5.1f} ns   (revision G: 91 ns)")
    print(f"   {'root-sum-square':55s} turn-on {rss[0]:5.1f} ns   turn-off {rss[1]:5.1f} ns   (revision G: 44 ns)")
    res["between_groups"] = dict(budget=[dict(item=b[0], on_ns=b[1], off_ns=b[2]) for b in budget], worst_ns=max(tot_on, tot_off), rss_ns=max(rss), nominal_delay_ns=nom)

    # ---- half-cycle asymmetry: set by the drivers and the controller, so unchanged from revision G
    t_asym = 2 * gt.T_PWD + 2 * gt.T_PWM
    dc = {name: 0.5 * (2 / np.pi) * gt.V_PK * t_asym * f for f, name in ((50e3, "50 kHz"), (60e3, "60 kHz (35 % load)"))}
    res["half_cycle"] = dict(t_asym_ns=t_asym * 1e9, v_dc=dc)
    print(f"\n3. Half-cycle asymmetry up to {t_asym*1e9:.0f} ns (drivers and controller, as in revision G): up to " + ", ".join(f"{v:.2f} V DC at {k}" for k, v in dc.items())
          + " on the 120 V port without the DC-nulling loop")
    json.dump(res, open(os.path.join(HERE, "..", "docs", "results_gate_timing.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
