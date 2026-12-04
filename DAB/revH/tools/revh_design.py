#!/usr/bin/env python3
"""Revision H: every design value recalculated for two IMZA120R012M2H per switch group (one per STATCOM switch).

Uses the same loss model as revision G (../../tools/chopper_doe.py) so the two revisions can be compared line by line, then adds
what is new in this revision: the thermal chain from enclosure air to junction, a cross-check of switching loss against the
datasheet switching energies, the gate network, the gate supplies and the desaturation protection.

Device values are from the Infineon datasheet, revision 1.20.  Anything marked EST is an estimate.
Run:  python3 revh_design.py      Writes ../docs/results.json
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import numpy as np

import chopper_doe as cd
import dab_cost as dc
import dab_design as dd
import device_select as ds

PART = "IMZA120R012M2H"
M, M_ST = 2, 1                       # devices per chopper group, per STATCOM switch
L_PH, STACKS, CORE = 32e-6, 3, "E65/32/27"
V_ON, V_OFF = 18.0, -2.5             # gate rails (MGJ2D121802SC, nominal)
# datasheet, revision 1.20
DS = dict(rds25_typ=12e-3, rds25_max=16e-3, rds150=25e-3, rds175=29e-3, vth=(3.5, 4.2, 5.1), rth_typ=0.24, rth_max=0.31, id_100c=91.0, idm=455.0,
          qg=124e-9, qgd=34e-9, ciss=4050e-12, rg_int=4.0, vgs_static=(-7.0, 23.0), vgs_rec_on=(15.0, 18.0), vgs_rec_off=(-5.0, 0.0), t_sc=2e-6,
          eon=(580e-6, 900e-6), eoff0=(370e-6, 530e-6), eoff5=(167e-6, 194e-6), e_ref=(800.0, 57.0), rg_test=2.3)
# gate network (per device, on the power board)
R_ON, R_OFF, R_KS, R_GS = 1.8, 1.8, 0.47, 10e3
R_DRV = (1.0, 0.4)                   # UCC21750 output stage, pull-up / pull-down (EST)
I_DRV_PK = 10.0                      # A, UCC21750 peak source and sink (datasheet headline value)
# desaturation
I_CHG, V_DESAT, R_DES, C_BLANK, V_Z, V_F, T_LEB = 0.5e-3, 9.0, 1e3, 22e-12, 2.7, 0.55, 0.2e-6


def run():
    dd.V_GATE_SWING = V_ON - V_OFF
    cd.STANDBY["isolated gate supplies (quiescent, 7 off)"] = 0.85
    base = ds.module(PART)
    dc.PRICE_1K = {base.rds25: ds.C[PART][10]}
    e = cd.evaluate(base, M, L_PH, STACKS, core=CORE)
    out = dict(part=PART, per_group=M, per_statcom_switch=M_ST, devices=8 * M + 4 * M_ST, inductor={k: (float(v) if not isinstance(v, str) else v) for k, v in e["ind"].items()},
               eta35=e["eta35"], points={})
    print(f"Revision H: {M} x {PART} per group, {M_ST} per STATCOM switch, {out['devices']} devices")
    ind = e["ind"]
    print(f"Phase inductor: {ind['l']*1e6:.0f} uH, {STACKS} x {CORE}, {ind['n']} turns, {ind['a_cu_mm2']:.0f} mm2, gap {ind['gap_mm']:.1f} mm total, "
          f"{ind['rdc']*1e3:.2f} mohm, {ind['i_pk']:.0f} A peak, {ind['mass']:.2f} kg each")
    for v, p in e["pts"].items():
        out["points"][v] = dict(f35=p["f35"], eta35=p["eta35"], f100=p["f100"], eta100=p["eta100"], tj_peak=p["tj_pk"],
                                loss35={k: float(x) for k, x in p["p35"].items()}, loss100={k: float(x) for k, x in p["p100"].items()},
                                loss_peak={k: float(x) for k, x in p["peak"].items()})
        print(f"\n{v} V : 120 V   35 % load: {p['f35']/1e3:.0f} kHz, {p['p35']['total']:.1f} W, {p['eta35']*100:.3f} %   "
              f"100 %: {p['f100']/1e3:.0f} kHz, {p['p100']['total']:.1f} W, {p['eta100']*100:.2f} %   20 kW peak: {p['peak']['total']:.0f} W, junction {p['tj_pk']:.0f} C")
        print(f"  {'loss, W':30s} {'35 %':>7s} {'100 %':>7s} {'20 kW':>7s}")
        for k in p["p35"]:
            if k not in ("total", "zvs_fraction", "cap_rms_in", "cap_rms_out"):
                print(f"  {k:30s} {p['p35'][k]:7.2f} {p['p100'].get(k, 0):7.2f} {p['peak'].get(k, 0):7.1f}")
        print(f"  capacitor ripple current at 100 %: HV side {p['p100']['cap_rms_in']:.1f} A rms, LV side {p['p100']['cap_rms_out']:.1f} A rms")
    print(f"\nWorst-ratio efficiency at 35 % load: {e['eta35']*100:.3f} %  (requirement {cd.TARGET*100:.2f} %, margin {(1/cd.TARGET - 1/e['eta35'])*3500:.1f} W)")

    # ---- thermal chain
    mod = base.par(M)
    pk = e["pts"]["277"]["peak"]
    duty = cd.V_LO / 277.0
    p_grp = (max(duty, 1 - duty) * pk["switch conduction"] / 2 + pk["switching"] + pk["body diode (dead time)"]) / cd.N_PH
    th = dict(air_c=dd.T_AMB, sink_continuous_c=dd.T_SINK_CONT, sink_peak_c=dd.T_SINK_CONT + dd.DT_SINK_PEAK, p_group_w=p_grp, p_device_w=p_grp / M,
              rth_jc=base.rth_jc, rth_pad=base.rth_cs, rise_k=p_grp * (mod.rth_jc + mod.rth_cs), tj_c=e["tj_pk"], sweep=[])
    print(f"\nThermal chain at the end of the 20 kW, 10 s peak (277 V, worst switch group)")
    print(f"  air inside the enclosure {th['air_c']:.0f} C -> heatsink {th['sink_continuous_c']:.0f} C before the peak -> {th['sink_peak_c']:.0f} C at its end (both rises are heatsink requirements)")
    print(f"  loss in the worst group {p_grp:.0f} W = {p_grp/M:.0f} W per device; junction to case {base.rth_jc} K/W (datasheet maximum), pad {base.rth_cs} K/W (EST)")
    print(f"  junction rise over the heatsink {th['rise_k']:.1f} K -> junction {th['tj_c']:.1f} C  (design limit {dd.TJ_LIMIT:.0f} C, rating 175 C)")
    sink0 = dd.T_SINK_CONT
    print("  enclosure air | junction, 2 per group | with ceramic pad (0.20 K/W, EST) | 3 per group")
    for air in (40.0, 50.0, 60.0, 70.0):
        dd.T_SINK_CONT = sink0 + air - dd.T_AMB
        t2 = cd.evaluate(base, 2, L_PH, STACKS, core=CORE)["tj_pk"]
        cer = dd.Module(base.name, base.rds25, base.tc, base.rth_jc, base.qoss400, base.qg, base.cost_sw, rth_cs=0.20)
        t2c = cd.evaluate(cer, 2, L_PH, STACKS, core=CORE)["tj_pk"]
        t3 = cd.evaluate(base, 3, L_PH, STACKS, core=CORE)["tj_pk"]
        th["sweep"].append(dict(air_c=air, tj_2=t2, tj_2_ceramic=t2c, tj_3=t3))
        print(f"     {air:4.0f} C     |      {t2:5.1f} C         |          {t2c:5.1f} C               |  {t3:5.1f} C")
    dd.T_SINK_CONT = sink0
    out["thermal"] = th

    # ---- heatsink requirement
    p100 = e["pts"]["277"]["p100"]
    st_loss, st_tj = ds.statcom(PART, M_ST)
    p_sink = p100["switch conduction"] + p100["switching"] + p100["body diode (dead time)"] + st_loss
    semis_pk = pk["switch conduction"] + pk["switching"] + pk["body diode (dead time)"] + st_loss
    c_th = (semis_pk - p_sink) * dd.T_PEAK / dd.DT_SINK_PEAK
    out["heatsink"] = dict(p_continuous_w=p_sink, rth_required=(dd.T_SINK_CONT - dd.T_AMB) / p_sink, p_peak_w=semis_pk, heat_capacity_j_per_k=c_th, aluminium_kg=c_th / 900)
    print(f"\nHeatsink: {p_sink:.0f} W continuous from the switches (chopper at 10 kW plus STATCOM at 8 kvar) -> {out['heatsink']['rth_required']:.3f} K/W to the air for a 15 K rise;")
    print(f"  {semis_pk:.0f} W during the peak -> {c_th:.0f} J/K to hold the extra rise to {dd.DT_SINK_PEAK:.0f} K = {c_th/900:.2f} kg of aluminium as a minimum")

    # ---- switching loss against the datasheet energies
    v_pk = math.sqrt(2) * 277
    i_avg = math.sqrt(2) * dd.P_CONT / cd.V_LO / cd.N_PH
    f = e["pts"]["277"]["f100"]
    rip = math.sqrt(2) * cd.V_LO * (1 - duty) / (f * L_PH)
    i_on, i_off = (i_avg - rip / 2) / M, (i_avg + rip / 2) / M                  # per device at the line peak
    v_ref, i_ref = DS["e_ref"]
    eoff = DS["eoff0"][0] + (DS["eoff5"][0] - DS["eoff0"][0]) * (-V_OFF / 5.0)
    # voltage and current both follow the line: the cycle average of their product is half the value at the peak
    e_dev = 0.5 * (DS["eon"][0] * max(i_on, 0) / i_ref + eoff * i_off / i_ref) * v_pk / v_ref
    p_ds = cd.N_PH * M * f * e_dev
    out["switching_check"] = dict(model_w=p100["switching"], datasheet_scaled_w=p_ds, i_on_per_device=i_on, i_off_per_device=i_off, f=f)
    print(f"\nSwitching loss at 100 % load, 277 V: loss model {p100['switching']:.1f} W; datasheet energies (25 C, {DS['rg_test']} ohm) scaled linearly in voltage and current: {p_ds:.1f} W")
    print(f"  (per device at the line peak: turn-on at {i_on:.0f} A, turn-off at {i_off:.0f} A, {f/1e3:.0f} kHz)")

    # ---- gate network
    swing = V_ON - V_OFF
    r_tot_on, r_tot_off = DS["rg_int"] + R_ON + R_KS, DS["rg_int"] + R_OFF + R_KS
    i_pk_on, i_pk_off = swing / (r_tot_on + R_DRV[0] * M), swing / (r_tot_off + R_DRV[1] * M)
    f_max = max(p["f35"] for p in e["pts"].values())
    p_gate = lambda f_: DS["qg"] * swing * f_ * (swing / V_ON)                   # QG is specified for 0/18 V; scaled to the full swing (EST)
    p_drv = M * p_gate(f_max)
    gate = dict(v_on=V_ON, v_off=V_OFF, r_on=R_ON, r_off=R_OFF, r_kelvin=R_KS, r_pull_down=R_GS, r_ext_total=R_ON + R_KS, datasheet_test_r=DS["rg_test"],
                i_peak_per_device=(i_pk_on, i_pk_off), i_peak_driver=(M * i_pk_on, M * i_pk_off), driver_limit=I_DRV_PK, f_max=f_max,
                p_gate_per_driver_w=p_drv, p_per_supply_w={})
    print(f"\nGate drive: +{V_ON:.0f} / {V_OFF} V.  Per device: {R_ON} ohm on, {R_OFF} ohm off, {R_KS} ohm in the Kelvin source return -> {R_ON + R_KS:.2f} ohm external"
          f" (datasheet switching data are at {DS['rg_test']} ohm)")
    print(f"  peak gate current per device {i_pk_on:.1f} A on, {i_pk_off:.1f} A off; from one driver {M*i_pk_on:.1f} / {M*i_pk_off:.1f} A (driver rated {I_DRV_PK:.0f} A): no booster stage needed")
    print(f"  gate power per driver at {f_max/1e3:.0f} kHz: {p_drv:.2f} W;  of that in each {R_ON} ohm resistor about {p_gate(f_max)*R_ON/r_tot_on/2*1e3:.0f} mW")
    for sup, n_drv, n_dev in (("SA, SB, PA, PB", 2, 2 * M), ("C, D", 1, M_ST), ("E", 2, 2 * M_ST)):
        p = n_dev * p_gate(f_max if n_drv == 2 and n_dev == 2 * M else 50e3) + n_drv * 0.12       # driver secondary quiescent about 6 mA at 20.5 V (EST)
        gate["p_per_supply_w"][sup] = p
        print(f"  supply {sup:15s}: {n_drv} driver(s), {n_dev} device(s): {p:.2f} W of 2 W")
    print(f"  static gate limits {DS['vgs_static'][0]:.0f} / +{DS['vgs_static'][1]:.0f} V; clamp 20 V + 5.1 V zeners at each group; threshold {DS['vth'][0]}-{DS['vth'][2]} V, so -2.5 V off leaves at least {DS['vth'][0]-1.0+2.5:.1f} V"
          " of margin when hot (threshold falls about 1 V by 175 C)")
    out["gate"] = gate

    # ---- desaturation protection
    v_trip = V_DESAT - I_CHG * R_DES - V_Z - 2 * V_F
    t_blank = C_BLANK * V_DESAT / I_CHG + T_LEB
    i_trip = [v_trip / r * M for r in (DS["rds25_typ"], DS["rds150"])]
    out["desat"] = dict(v_trip=v_trip, t_blank_s=t_blank, i_trip_group_cold=i_trip[0], i_trip_group_hot=i_trip[1], t_sc_rating_s=DS["t_sc"])
    print(f"\nDESAT: trips at about {v_trip:.1f} V drain-source ({V_DESAT} V threshold less 1 k x 0.5 mA, a {V_Z} V zener and two diodes)."
          f"  On the ohmic line that is {i_trip[1]:.0f} A per group hot, {i_trip[0]:.0f} A cold (peak working current 148 A).")
    print(f"  blanking {C_BLANK*1e12:.0f} pF: {t_blank*1e6:.2f} us to trip after turn-on into a short, plus driver delay and soft turn-off; the device is rated {DS['t_sc']*1e6:.0f} us at 15 V gate and 800 V."
          "  At +18 V the withstand time is shorter and not specified: to be proven on hardware.")

    # ---- STATCOM
    out["statcom"] = dict(loss_w=st_loss, tj_c=st_tj, i_rms=ds.ST_I, v_dc=ds.ST_VDC)
    print(f"\nSTATCOM bridge, {M_ST} device per switch: {st_loss:.0f} W at 8 kvar, 230 V ({ds.ST_I:.1f} A rms), junction {st_tj:.0f} C  (revision G with 3 x 40 mohm: {ds.statcom('C3M0040120K', 3)[0]:.0f} W)")

    # ---- current margins
    i_ph_pk = 148.0
    out["current"] = dict(per_device_peak_a=i_ph_pk / M, idm=DS["idm"], id_100c=DS["id_100c"], rms_per_device_peak_a=dd.I_PEAK / cd.N_PH / M)
    print(f"\nCurrent: {i_ph_pk/M:.0f} A peak per device at 20 kW with equal sharing ({DS['idm']:.0f} A pulsed rating, {DS['id_100c']:.0f} A continuous at 100 C case);"
          f" {dd.I_PEAK/cd.N_PH/M:.0f} A rms per device during the peak")
    out["cost"] = dict(block_1k=e["k1"] + 4 * M_ST * ds.C[PART][10] + (8 * M + 4 * M_ST) * ds.PER_DEV_EXTRA[1] + 4 * M_ST * 1.2, switches_1k=(8 * M + 4 * M_ST) * ds.C[PART][10], price_each=ds.C[PART][10])
    print(f"\nCost model at 1000 units: switches ${out['cost']['switches_1k']:.0f} ({out['devices']} x ${ds.C[PART][10]:.2f}), block ${out['cost']['block_1k']:.0f}")
    json.dump(out, open(os.path.join(HERE, "..", "docs", "results.json"), "w"), indent=1, default=float)
    return out


if __name__ == "__main__":
    run()
