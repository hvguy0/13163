#!/usr/bin/env python3
"""Gate-timing offsets in the rev G block and what they cost.

Three kinds of offset are worked out:
  1. between the paralleled devices of one switch group (one driver, a gate bus along the row);
  2. between switch groups that commutate with each other (two drivers);
  3. between the two half cycles and between the two phases.
Device data marked EST are estimates or values recalled from the datasheet, not checked against it.
Gate-bus lengths come from kicad/sst10kva/gate_lengths.json (kicad/pcb_gatelen.py).
Writes docs/results_gate_timing.json and docs/img/gate_timing.png.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
GL = json.load(open(os.path.join(HERE, "..", "kicad", "sst10kva", "gate_lengths.json")))

# ---- device (C3M0040120K)
VTH_MIN, VTH_TYP, VTH_MAX = 1.8, 2.7, 3.6      # V at 25 C (Wolfspeed datasheet, 2023)
VTH_LOT = 0.3                                  # V, +/- spread assumed inside one production lot (EST)
VTH_TC = -3.3e-3                               # V/K (2.7 V at 25 C, 2.2 V at 175 C)
CISS, CGD, CDS = 2.9e-9, 60e-12, 150e-12       # F; Ciss from the datasheet; CGD and CDS are charge-equivalent values at about 400 V
                                               # (EST from Qgd = 28 nC at 800 V and Co(tr) = 197 pF)
RG_INT, RG_INT_TOL = 3.5, 0.20                 # ohm (datasheet), relative spread (EST)
CISS_TOL = 0.10                                # (EST)
GFS, I_GFS = 21.0, 33.0                        # S at A  -> square-law constant
KSQ = GFS ** 2 / (4 * I_GFS)
RDS = 0.040 * 1.3                              # ohm, hot
I_PULSE_LIMIT = 223.0                          # A, pulsed drain-current rating (datasheet)
RTH_JS = 0.46 + 0.45 + 0.3                     # K/W junction to sink including pad (EST)
# ---- drive
VON, VOFF = 15.0, -5.0
R_DRV_ON, R_DRV_OFF = 1.0, 0.4                 # ohm, driver output stage (EST)
R_ON, R_OFF = 2.2, 1.0                         # ohm, shared resistors on the card
R_G, R_K = 3.3, 1.0                            # ohm, per device on the power board
L_CONN = 8e-9                                  # H, header and socket, signal and return (EST)
L_PER_MM = {"over its return plane": 0.40e-9, "no adjacent return (as autorouted)": 0.90e-9}   # H/mm (EST)
# ---- driver and controller timing
T_SKEW_PP = 30e-9                              # s, UCC21750 part-to-part skew, maximum (datasheet)
T_PWD = 30e-9                                  # s, UCC21750 pulse-width distortion, maximum (datasheet)
T_PWM = 5e-9                                   # s, controller edge placement without the high-resolution mode (EST)
VDD_TOL = 0.07                                 # isolated supply, unregulated, +/- (EST)
V_PK, V_DC = 392.0, 520.0
# current of one phase at the top of the line cycle, (hard turn-on at the ripple valley, turn-off at the ripple peak)
I_FULL, I_PEAK = (29.0, 89.0), (88.0, 148.0)   # A: 10 kVA continuous, 20 kW peak, both at 50 kHz with 32 uH
L_PH, V_LO_PK = 32e-6, 170.0
DT = 4e-12


def ladder(net, lmm):
    d = sorted(x[0] for x in GL[net]["main"])
    seg = [GL[net]["card_mm"] * lmm + L_CONN + d[0] * lmm] + [(b - a) * lmm for a, b in zip(d, d[1:])]
    return np.array(seg), d


def switch(net, lmm, vth, rg, cgs, i0, vbus, on, vdd=VON, t_end=260e-9, rsh=None):
    """Hard-switched event of one group.  vth, rg, cgs: arrays (samples, devices), device 0 nearest the driver.
    Returns per device: time the channel starts (on) or stops (off) conducting, peak current, energy."""
    L, _ = ladder(net, lmm)
    S, N = vth.shape
    vd, rsh0 = (vdd, R_ON + R_DRV_ON) if on else (VOFF, R_OFF + R_DRV_OFF)
    rsh = rsh0 if rsh is None else rsh
    i = np.zeros((S, N)); vgs = np.full((S, N), VOFF if on else vdd)
    vds = np.full(S, vbus if on else i0 * RDS / N)
    tx = np.full((S, N), np.nan); ipk = np.zeros((S, N)); e = np.zeros((S, N))
    ct = cgs + CGD
    a = N * (CDS * 2 + CGD) - CGD ** 2 * (1 / ct).sum(1)
    for k in range(int(t_end / DT)):
        ig = i - np.concatenate([i[:, 1:], np.zeros((S, 1))], 1)
        vn = vgs + rg * ig
        vprev = np.concatenate([(vd - rsh * i[:, :1]), vn[:, :-1]], 1)
        ich = np.minimum(KSQ * np.clip(vgs - vth, 0, None) ** 2, np.clip(vds, 0, None)[:, None] / RDS)
        tot = ich.sum(1)
        dv = (i0 - tot + CGD * (ig / ct).sum(1)) / a
        dv = np.where((vds >= vbus) & (dv > 0), 0.0, dv)                 # the opposite switch clamps the node
        cond = vgs > vth
        t = k * DT
        tx = np.where(np.isnan(tx) & (cond if on else ~cond), t, tx)
        ipk = np.maximum(ipk, ich); e += ich * vds[:, None] * DT
        i += (vprev - vn) / L * DT
        vgs += (ig + CGD * dv[:, None]) / ct * DT
        vds = np.minimum(vds + dv * DT, vbus)
    return tx, ipk, e


def population(n, kind, rng, s=400):
    if kind == "nominal":
        return np.full((1, n), VTH_TYP), np.full((1, n), RG_INT + R_G + R_K), np.full((1, n), CISS - CGD)
    if kind == "lot":                      # one lot, random
        vth = VTH_TYP + rng.uniform(-VTH_LOT, VTH_LOT, (s, n))
    elif kind == "datasheet":              # unsorted parts anywhere in the datasheet range, random
        vth = rng.uniform(VTH_MIN, VTH_MAX, (s, n))
    else:                                  # adversarial corner: one device at the minimum, nearest the driver, the rest at the maximum
        vth = np.full((2, n), VTH_MAX); vth[0, 0] = VTH_MIN; vth[1, -1] = VTH_MIN
        s = 2
    rg = (RG_INT * (1 + rng.uniform(-RG_INT_TOL, RG_INT_TOL, (s, n))) + (R_G + R_K) * (1 + rng.uniform(-0.01, 0.01, (s, n))))
    cg = (CISS - CGD) * (1 + rng.uniform(-CISS_TOL, CISS_TOL, (s, n)))
    if kind == "corner":
        rg[:], cg[:] = RG_INT + R_G + R_K, CISS - CGD
        rg[0, 0] -= RG_INT * RG_INT_TOL; cg[0, 0] *= 1 - CISS_TOL
    return vth, rg, cg


def group_case(net, lname, kind, i0, vbus, rng):
    n = len(GL[net]["main"])
    vth, rg, cg = population(n, kind, rng)
    out = {}
    for on in (True, False):
        tx, ipk, e = switch(net, L_PER_MM[lname], vth, rg, cg, i0[0 if on else 1], vbus, on)
        spread = np.nanmax(tx, 1) - np.nanmin(tx, 1)
        w = int(np.argmax(ipk.max(1)))
        out["on" if on else "off"] = dict(spread_ns=float(spread.max() * 1e9), spread_typ_ns=float(np.median(spread) * 1e9),
                                         mean_delay_ns=float(np.nanmean(tx) * 1e9), ipk_max=float(ipk.max()), ipk_share=float(ipk.max() / (i0[0 if on else 1] / n)),
                                         e_ratio=float((e.max(1) / e.mean(1)).max()), e_mean_uj=float(e.mean() * 1e6), e_max_uj=float(e.max() * 1e6))
    return out


def architectures(rng):
    """The gate network as drawn against alternatives, including a local booster at each row with separate turn-on and
    turn-off resistors per device (the arrangement described for Tesla's paralleled-discrete inverters)."""
    GL["ROW"] = dict(card_mm=0.0, main=[[15 + 20 * k, True] for k in range(6)])     # booster at the row end
    long_net = max((k for k in GL if len(GL[k]["main"]) == 6 and k != "ROW"), key=lambda k: GL[k]["main"][-1][0])
    cases = [  # name, net, H/mm, shared R on, shared R off, per-device R on, per-device R off (external, including Kelvin resistor)
        ("As drawn: driver on card, shared 2.2 / 1.0 ohm, 3.3 + 1 ohm per device", long_net, 0.9e-9, 3.2, 1.4, 4.3, 4.3),
        ("Driver on card, lower values, bus over return plane", long_net, 0.4e-9, 2.0, 0.4, 2.0, 2.0),
        ("Booster at the row, bus over return plane, 10 ohm on / 4.7 ohm off per device", "ROW", 0.4e-9, 0.1, 0.1, 10.5, 5.2),
        ("Booster at the row, bus over return plane, 4.7 ohm on / 2.2 ohm off per device", "ROW", 0.4e-9, 0.1, 0.1, 5.2, 2.7),
        ("Booster at the row, bus over return plane, 2.2 ohm on / 1.0 ohm off per device", "ROW", 0.4e-9, 0.1, 0.1, 2.7, 1.5),
    ]
    out = []
    print("\nGate-network alternatives (switching loss over the line cycle; worst-corner sharing at 20 kW peak)")
    for name, net, lmm, rs_on, rs_off, rd_on, rd_off in cases:
        v, _, cg = population(6, "nominal", rng)
        sw = []
        for p_frac, f_sw in ((1.0, 50e3), (0.35, 60e3)):
            tot = 0.0; th = (np.arange(6) + 0.5) / 6 * np.pi / 2
            for t_ in th:
                s_ = np.sin(t_); vb = V_PK * s_; ia = 83.3 * np.sqrt(2) / 2 * p_frac * s_
                rip = V_LO_PK * s_ * (1 - V_LO_PK / V_PK) / (f_sw * L_PH)
                e = switch(net, lmm, v, v * 0 + RG_INT + rd_off, cg, ia + rip / 2, vb, False, t_end=200e-9, rsh=rs_off)[2].sum()
                if ia - rip / 2 > 0:
                    e += switch(net, lmm, v, v * 0 + RG_INT + rd_on, cg, ia - rip / 2, vb, True, t_end=200e-9, rsh=rs_on)[2].sum()
                tot += e / len(th)
            sw.append(2 * f_sw * tot)
        vc, rgc, cgc = population(6, "corner", rng); d_int = rgc - (RG_INT + R_G + R_K)
        on = switch(net, lmm, vc, RG_INT + rd_on + d_int, cgc, I_PEAK[0], V_PK, True, rsh=rs_on)
        off = switch(net, lmm, vc, RG_INT + rd_off + d_int, cgc, I_PEAK[1], V_PK, False, rsh=rs_off)
        vn, _, cn = population(6, "nominal", rng)
        lay = switch(net, lmm, vn, vn * 0 + RG_INT + rd_on, cn, I_PEAK[0], V_PK, True, rsh=rs_on)[0]
        ig_pk = (VON - VOFF) / (rs_on + (RG_INT + rd_on) / 6)
        row = dict(name=name, sw100_w=sw[0], sw35_w=sw[1], ipk_corner=float(max(on[1].max(), off[1].max())),
                   on_spread_corner_ns=float((np.nanmax(on[0], 1) - np.nanmin(on[0], 1)).max() * 1e9),
                   on_spread_layout_ns=float((np.nanmax(lay) - np.nanmin(lay)) * 1e9), on_delay_ns=float(np.nanmean(lay) * 1e9), gate_peak_a=ig_pk)
        out.append(row)
        print(f"  {name:76s} sw {sw[0]:5.1f} W / {sw[1]:4.1f} W | corner peak {row['ipk_corner']:5.1f} A | spread layout {row['on_spread_layout_ns']:4.1f} ns,"
              f" corner {row['on_spread_corner_ns']:4.1f} ns | delay {row['on_delay_ns']:4.0f} ns | peak gate current {ig_pk:4.1f} A")
    del GL["ROW"]
    return out


def main():
    rng = np.random.default_rng(1)
    res = {"lengths_mm": {k: [GL[k]["card_mm"]] + [x[0] for x in GL[k]["main"]] for k in GL}}
    worst_net = max((k for k in GL if len(GL[k]["main"]) == 6), key=lambda k: GL[k]["main"][-1][0])
    short_net = min((k for k in GL if len(GL[k]["main"]) == 6), key=lambda k: GL[k]["main"][-1][0])
    print(f"longest chopper gate bus: {worst_net} {res['lengths_mm'][worst_net]} mm;  shortest: {short_net} {res['lengths_mm'][short_net]}")

    # ---- 1. inside one group
    print("\n1. Offsets inside one group of six (one driver), group", worst_net)
    print(f"{'gate bus':36s} {'devices':10s} {'load':>6s} | {'on spread':>9s} {'off spread':>10s} | {'peak A':>7s} {'x fair':>6s} | {'E worst/mean':>12s}")
    rows = []
    for lname in L_PER_MM:
        for kind in ("nominal", "lot", "datasheet", "corner"):
            for i0 in (I_FULL, I_PEAK):
                r = group_case(worst_net, lname, kind, i0, V_PK, rng)
                rows.append(dict(bus=lname, devices=kind, i0=i0[1], **{f"{a}_{b}": r[a][b] for a in r for b in r[a]}))
                pk = max(r["on"]["ipk_max"], r["off"]["ipk_max"]); er = max(r["on"]["e_ratio"], r["off"]["e_ratio"])
                print(f"{lname:36s} {kind:10s} {i0[1]:5.0f}A | {r['on']['spread_ns']:7.1f}ns {r['off']['spread_ns']:8.1f}ns | {pk:7.1f} {pk/(i0[1]/6):6.2f} | {er:12.2f}")
    res["in_group"] = rows
    # STATCOM group of three, hard-switched every cycle at 520 V
    st_net = max((k for k in GL if len(GL[k]["main"]) == 3), key=lambda k: GL[k]["main"][-1][0])
    i_st = 36.0 * np.sqrt(2) * 1.2
    i_st = (i_st, i_st)
    st = {kind: group_case(st_net, "no adjacent return (as autorouted)", kind, i_st, V_DC, rng) for kind in ("lot", "datasheet", "corner")}
    res["statcom_group"] = dict(net=st_net, i0=i_st[0], **st)
    print(f"\nSTATCOM group {st_net} (3 devices, {i_st[0]:.0f} A, {V_DC:.0f} V): " + "; ".join(
        f"{k}: on {v['on']['spread_ns']:.1f} ns, off {v['off']['spread_ns']:.1f} ns, peak {max(v['on']['ipk_max'], v['off']['ipk_max']):.0f} A" for k, v in st.items()))

    # thermal consequence for the device that always switches first and last (datasheet-range population, full load, 50 kHz)
    r = [x for x in rows if x["devices"] == "datasheet" and x["i0"] == I_FULL[1] and "no adjacent" in x["bus"]][0]
    f = 50e3
    # voltage and current both follow the line, so the average over the cycle is about half the value at the line peak
    p_mean = (r["on_e_mean_uj"] + r["off_e_mean_uj"]) * 1e-6 * f * 0.5
    p_max = (r["on_e_max_uj"] + r["off_e_max_uj"]) * 1e-6 * f * 0.5
    res["thermal"] = dict(p_mean_w=p_mean, p_worst_w=p_max, extra_k=(p_max - p_mean) * RTH_JS, vth_shift_mv=(p_max - p_mean) * RTH_JS * VTH_TC * 1e3)
    print(f"switching loss per device at full load, hard-switched: mean {p_mean:.2f} W, worst device {p_max:.2f} W -> {res['thermal']['extra_k']:.1f} K hotter"
          f" (threshold moves {res['thermal']['vth_shift_mv']:.0f} mV, so no runaway)")

    # ---- cross-check of switching speed against the loss model (identical devices, whole line cycle)
    n = 6; v, rg, cg = population(n, "nominal", rng)
    chk = {}
    for label, p_frac, f_sw, model_w in (("100 % load", 1.0, 50e3, 20.8), ("35 % load", 0.35, 60e3, 1.7)):
        for lname, lmm in list(L_PER_MM.items()) + [("ideal: no bus inductance, 1 ohm total", None)]:
            tot = 0.0; th = (np.arange(6) + 0.5) / 6 * np.pi / 2
            for t_ in th:
                s_ = np.sin(t_); vb = V_PK * s_; ia = 83.3 * np.sqrt(2) / 2 * p_frac * s_
                rip = V_LO_PK * s_ * (1 - V_LO_PK / V_PK) / (f_sw * L_PH)
                args = (worst_net, lmm if lmm else 1e-11, v, rg if lmm else rg * 0 + 1.0, cg)
                if lmm is None:
                    globals().update(R_ON=0.0, R_DRV_ON=0.0, R_OFF=0.0, R_DRV_OFF=0.0, L_CONN=1e-10)
                e = switch(*args, ia + rip / 2, vb, False, t_end=200e-9)[2].sum()
                if ia - rip / 2 > 0:
                    e += switch(*args, ia - rip / 2, vb, True, t_end=200e-9)[2].sum()
                if lmm is None:
                    globals().update(R_ON=2.2, R_DRV_ON=1.0, R_OFF=1.0, R_DRV_OFF=0.4, L_CONN=8e-9)
                tot += e / len(th)
            chk[f"{label}, {lname}"] = dict(sim_w=2 * f_sw * tot, model_w=model_w)
            print(f"switching loss, {label:10s}, gate bus {lname:38s}: simulated {2*f_sw*tot:5.1f} W   loss model {model_w} W")
    res["switching_speed_check"] = chk
    arch = architectures(rng)

    # ---- 2. between groups
    print("\n2. Offsets between two groups that commutate with each other")
    nom = {}
    for net in GL:
        n = len(GL[net]["main"]); v, rg, cg = population(n, "nominal", rng)
        nom[net] = {}
        for lname, lmm in L_PER_MM.items():
            ton = switch(net, lmm, v, rg, cg, I_FULL[0], V_PK, True)[0].mean(); toff = switch(net, lmm, v, rg, cg, I_FULL[1], V_PK, False)[0].mean()
            nom[net][lname] = (ton * 1e9, toff * 1e9)
    lname = "no adjacent return (as autorouted)"
    chop = [k for k in GL if len(GL[k]["main"]) == 6]
    lay_on = max(nom[k][lname][0] for k in chop) - min(nom[k][lname][0] for k in chop)
    lay_off = max(nom[k][lname][1] for k in chop) - min(nom[k][lname][1] for k in chop)
    pairs = [("GATE_Q1A", "GATE_Q3A"), ("GATE_Q2A", "GATE_Q4A"), ("GATE_Q1B", "GATE_Q3B"), ("GATE_Q2B", "GATE_Q4B"), ("GATE_QA", "GATE_QB"), ("GATE_QC", "GATE_QD")]
    lay_pair = max(max(abs(nom[a][lname][0] - nom[b][lname][0]), abs(nom[a][lname][1] - nom[b][lname][1])) for a, b in pairs)
    lay_pair_name = max(pairs, key=lambda p: abs(nom[p[0]][lname][0] - nom[p[1]][lname][0]))
    # group-average threshold: two groups from different lots, each averaged over its devices
    n6 = 6; v, rg, cg = population(n6, "nominal", rng)
    def delay(vth_all, vdd, on):
        return float(np.nanmean(switch(worst_net, L_PER_MM[lname], np.full((1, n6), vth_all), rg, cg, I_FULL[0 if on else 1], V_PK, on, vdd=vdd)[0]) * 1e9)
    vth_on = abs(delay(VTH_MAX, VON, True) - delay(VTH_MIN, VON, True)); vth_off = abs(delay(VTH_MAX, VON, False) - delay(VTH_MIN, VON, False))
    vdd_on = abs(delay(VTH_TYP, VON * (1 - VDD_TOL), True) - delay(VTH_TYP, VON * (1 + VDD_TOL), True))
    vdd_off = abs(delay(VTH_TYP, VON * (1 - VDD_TOL), False) - delay(VTH_TYP, VON * (1 + VDD_TOL), False))
    in_grp = max(x["on_spread_ns"] for x in rows if x["devices"] == "corner")
    in_grp_off = max(x["off_spread_ns"] for x in rows if x["devices"] == "corner")
    budget = [("Controller edge placement", T_PWM * 1e9, T_PWM * 1e9),
              ("Driver propagation, part to part (datasheet maximum)", T_SKEW_PP * 1e9, T_SKEW_PP * 1e9),
              ("Gate-bus length, worst commutating pair (%s / %s)" % tuple(x[5:] for x in lay_pair_name), lay_pair, lay_pair),
              ("Group threshold, 1.8 V against 3.6 V", vth_on, vth_off),
              ("Isolated supply voltage, +/-%.0f %%" % (VDD_TOL * 100), vdd_on, vdd_off),
              ("Slowest device inside the group", in_grp, in_grp_off)]
    tot_on, tot_off = sum(b[1] for b in budget), sum(b[2] for b in budget)
    for name, a_, b_ in budget:
        print(f"   {name:58s} turn-on {a_:5.1f} ns   turn-off {b_:5.1f} ns")
    print(f"   {'WORST CASE, all at their limits and all adverse':58s} turn-on {tot_on:5.1f} ns   turn-off {tot_off:5.1f} ns")
    rss = (sum(b[1] ** 2 for b in budget) ** 0.5, sum(b[2] ** 2 for b in budget) ** 0.5)
    print(f"   {'root-sum-square (more likely)':58s} turn-on {rss[0]:5.1f} ns   turn-off {rss[1]:5.1f} ns")
    print(f"   nominal delays, driver output to channel: on {min(nom[k][lname][0] for k in chop):.0f}-{max(nom[k][lname][0] for k in chop):.0f} ns, "
          f"off {min(nom[k][lname][1] for k in chop):.0f}-{max(nom[k][lname][1] for k in chop):.0f} ns; across all chopper groups the layout alone spreads {lay_on:.1f} / {lay_off:.1f} ns")
    worst = max(tot_on, tot_off)
    res["architectures"] = arch
    res["between_groups"] = dict(budget=[dict(item=b[0], on_ns=b[1], off_ns=b[2]) for b in budget], worst_on_ns=tot_on, worst_off_ns=tot_off, rss_on_ns=rss[0], rss_off_ns=rss[1],
                                 nominal_delay_ns=nom)

    # ---- consequences
    print("\n3. What it costs")
    # (a) dead time: the loss model assumes 40 ns in the body diode per transition (adaptive dead time).
    import chopper_doe as cd
    import dab_cost as dc
    base = cd.evaluate(dc.D40, 6, 32e-6, 3, core="E65/32/27")
    def eff(extra):
        old = cd.T_BODY; cd.T_BODY = old + extra
        r_ = cd.evaluate(dc.D40, 6, 32e-6, 3, core="E65/32/27"); cd.T_BODY = old
        return r_["eta35"], r_
    e0 = base["eta35"]
    dead = {}
    for label, extra in (("calibrated per unit (residual 10 ns)", 10e-9), ("root-sum-square offset as fixed margin", max(rss) * 1e-9), ("worst-case offset as fixed margin", worst * 1e-9)):
        e1, _ = eff(extra)
        dead[label] = dict(extra_ns=extra * 1e9, eta35=e1, delta_pct=(e1 - e0) * 100, extra_w=(1 / e1 - 1 / e0) * 3500)
        print(f"   dead-time margin {label:42s}: +{extra*1e9:5.1f} ns in the body diode -> 35 % efficiency {e1*100:.3f} % ({(e1-e0)*100:+.3f} points, about {dead[label]['extra_w']:.2f} W)")
    res["dead_time"] = dict(eta35_base=e0, cases=dead)
    # (b) asymmetry between half cycles: a different pair of drivers sets the edges in each half cycle
    t_asym = 2 * T_PWD + 2 * T_PWM                # worst difference in effective on-time between the two half cycles
    out = {}
    for f_sw, name in ((50e3, "50 kHz"), (95e3, "95 kHz (light load)")):
        dd_ = t_asym * f_sw
        vdc_lv = 0.5 * (2 / np.pi) * V_PK * dd_      # mean of the 120 V port over a cycle when the two half cycles differ in ratio by dd_
        out[name] = dict(duty_diff=dd_, v_dc=vdc_lv)
        print(f"   half-cycle asymmetry at {name}: on-time differs by up to {t_asym*1e9:.0f} ns = {dd_*100:.2f} % of the period -> up to {vdc_lv:.2f} V DC on the 120 V port if not corrected")
    r_dc = 0.0025 + 0.010
    res["half_cycle"] = dict(t_asym_ns=t_asym * 1e9, cases=out, r_assumed=r_dc, i_dc_into_10mohm=out["50 kHz"]["v_dc"] / r_dc)
    print(f"   into a magnetic load of 10 mohm winding resistance plus the block's 2.5 mohm that is {out['50 kHz']['v_dc']/r_dc:.0f} A DC; the rated current is 83 A rms")
    # (c) STATCOM
    v_err = V_DC * T_PWD * 50e3
    res["statcom"] = dict(v_offset=v_err, v_deadtime_per_ns=V_DC * 50e3 * 1e-9)
    print(f"   STATCOM leg: {T_PWD*1e9:.0f} ns pulse-width error = {v_err:.2f} V average offset per leg; each ns of dead-time error = {V_DC*50e3*1e-9*1e3:.0f} mV")
    # (d) interleaving
    t_ph = worst * 1e-9
    resid = 2 * np.sin(np.pi * t_ph * 50e3)
    res["interleave"] = dict(t_ns=t_ph * 1e9, residual_fraction=resid)
    print(f"   phase A to phase B: {t_ph*1e9:.0f} ns out of a 20 us period = {t_ph*50e3*360:.2f} degrees; {resid*100:.1f} % of one phase's switching-frequency ripple is no longer cancelled")
    # (e) shoot-through margin
    res["minimum_dead_time_ns"] = dict(worst=worst, rss=max(rss))
    json.dump(res, open(os.path.join(HERE, "..", "docs", "results_gate_timing.json"), "w"), indent=1)

    # ---- figure
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6), facecolor="white")
    kinds = ["nominal", "lot", "datasheet", "corner"]; lab = ["identical parts\n(layout only)", "one lot\n(+/-0.3 V)", "unsorted,\ndatasheet range", "adversarial\ncorner"]
    for j, lname_ in enumerate(L_PER_MM):
        on = [max(x["on_spread_ns"] for x in rows if x["devices"] == k and x["bus"] == lname_) for k in kinds]
        off = [max(x["off_spread_ns"] for x in rows if x["devices"] == k and x["bus"] == lname_) for k in kinds]
        xs = np.arange(4) + (j - 0.5) * 0.4
        ax[0].bar(xs - 0.09, on, 0.18, color=["#4c78a8", "#9ecae9"][j], label=f"turn-on, bus {lname_}")
        ax[0].bar(xs + 0.09, off, 0.18, color=["#e45756", "#f4a6a5"][j], label=f"turn-off, bus {lname_}")
    ax[0].set_xticks(range(4)); ax[0].set_xticklabels(lab, fontsize=8); ax[0].set_ylabel("ns between first and last device"); ax[0].legend(fontsize=6.5)
    ax[0].set_title("Offset inside one group of six", fontsize=10)
    pk = [max(max(x["on_ipk_max"], x["off_ipk_max"]) for x in rows if x["devices"] == k and x["i0"] == I_PEAK[1]) for k in kinds]
    pk2 = [max(max(x["on_ipk_max"], x["off_ipk_max"]) for x in rows if x["devices"] == k and x["i0"] == I_FULL[1]) for k in kinds]
    ax[1].bar(np.arange(4) - 0.2, pk2, 0.4, color="#72b7b2", label=f"10 kVA continuous (turn-off at {I_FULL[1]:.0f} A per phase)")
    ax[1].bar(np.arange(4) + 0.2, pk, 0.4, color="#f58518", label=f"20 kW peak (turn-off at {I_PEAK[1]:.0f} A per phase)")
    ax[1].axhline(I_PEAK[1] / 6, color="#f58518", ls=":", lw=1); ax[1].axhline(I_FULL[1] / 6, color="#72b7b2", ls=":", lw=1)
    ax[1].axhline(I_PULSE_LIMIT, color="k", ls="--", lw=1); ax[1].text(3.4, I_PULSE_LIMIT - 8, "pulsed rating", ha="right", fontsize=7)
    ax[1].set_xticks(range(4)); ax[1].set_xticklabels(lab, fontsize=8); ax[1].set_ylabel("A in the most loaded device during a switching edge"); ax[1].legend(fontsize=7)
    ax[1].set_title("Peak current in one device (dotted: equal share)", fontsize=10)
    names = [b[0].split(",")[0].split("(")[0].strip() for b in budget]
    ax[2].barh(range(len(budget)), [max(b[1], b[2]) for b in budget], color="#54a24b")
    ax[2].set_yticks(range(len(budget))); ax[2].set_yticklabels(names, fontsize=7); ax[2].invert_yaxis(); ax[2].set_xlabel("ns")
    ax[2].set_title(f"Offset between two groups: worst case {worst:.0f} ns, RSS {max(rss):.0f} ns", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "..", "docs", "img", "gate_timing.png"), dpi=150)


if __name__ == "__main__":
    main()
