#!/usr/bin/env python3
"""
IEEE 519 assessment of the 10 kVA non-isolated block with STATCOM.

Three questions:
  A. What harmonic current does the block itself add at the point of common coupling (PCC)?
  B. Do its filter capacitors resonate with the supply inductance inside the harmonic range (2nd-50th)?
  C. How much voltage distortion does it add on the load side when the load is non-linear?

Everything here is frequency-domain estimation from the circuit values in the design.
Nothing is a time-domain simulation or a measurement.   Run:  python3 ieee519.py
"""
import math

import numpy as np

F1 = 60.0
S = 10e3
V_HV, V_LV = 277.0, 120.0
I_L = S / V_HV                      # rated (maximum demand) current at the high-voltage PCC, A rms
H = np.arange(2, 51)
# Port capacitance, revision F (interleaved): HV = 2 x 2.2 uF + 2 x 0.47 uF + 2.2 uF X2 + 4.7 uF STATCOM filter; LV = 2 x 4.7 uF + 2.2 uF X2
C_HV, C_LV = 5.34e-6 + 2.2e-6 + 4.7e-6, 9.4e-6 + 2.2e-6

# IEEE 519 current limits for systems 120 V - 69 kV, as % of I_L (odd harmonics; even are 25 % of these).
LIMITS = {  # Isc/IL upper bound: (h<11, 11-16, 17-22, 23-34, 35-50, TDD)
    20: (4.0, 2.0, 1.5, 0.6, 0.3, 5.0), 50: (7.0, 3.5, 2.5, 1.0, 0.5, 8.0), 100: (10.0, 4.5, 4.0, 1.5, 0.7, 12.0),
    1000: (12.0, 5.5, 5.0, 2.0, 1.0, 15.0), 1e9: (15.0, 7.0, 6.0, 2.5, 1.4, 20.0)}


def limit(h, ratio):
    row = LIMITS[min(k for k in LIMITS if ratio < k)] if ratio < 1000 else (LIMITS[1e9] if ratio >= 1000 else None)
    band = 0 if h < 11 else 1 if h < 17 else 2 if h < 23 else 3 if h < 35 else 4
    return row[band] * (1.0 if h % 2 else 0.25), row[5]


def spectrum(x):
    """rms harmonic magnitudes of one period sampled uniformly: index h."""
    return np.abs(np.fft.rfft(x)) / len(x) * math.sqrt(2)


# ------------------------------------------------------------------ A. the block's own emission
def chopper_emission(pf, td=200e-9, fsw=50e3, v_window=10.0):
    """Voltage error of the chopper leg referred to the HV side, as harmonic current into the load.
    Dead time: error = td*fsw * v(t) * sign(v*i) when hard switched.  Zero-crossing window: leg not modulated while |v| < v_window."""
    n = 7200
    th = np.arange(n) * 2 * math.pi / n
    v = math.sqrt(2) * V_HV * np.sin(th)
    i = np.sin(th - math.acos(pf))
    err = td * fsw * v * np.sign(v * i)                        # dead-time error
    err = err - np.mean(err * np.sin(th)) * 2 * np.sin(th)     # fundamental part is only a gain error
    win = np.abs(v) < v_window
    err = err + np.where(win, -v * 0.5, 0.0)                   # half the voltage lost inside the window
    e = spectrum(err)
    z_load = V_HV / I_L                                        # rated load referred to HV; inductive loads only reduce the result
    return {h: e[h] / z_load / I_L * 100 for h in H}, float(np.sqrt(np.sum(e[2:51] ** 2)) / V_HV * 100)


def statcom_emission(q_frac=1.0, td=200e-9, fsw=50e3, vdc=520.0, dv=100.0, ff_error=0.05, f_bw=2000.0, resonant=(3, 5, 7), r_gain=10.0, dt_comp=1.0):
    """Residual harmonic current of the STATCOM: dead-time error and DC-link ripple, divided by the current-loop gain."""
    l4 = 130e-6
    n = 7200
    th = np.arange(n) * 2 * math.pi / n
    i = np.cos(th)                                              # reactive current, 90 degrees from the voltage
    e_dt = dt_comp * 2 * td * fsw * vdc * np.sign(i) * (1.0 if q_frac > 0 else 0.0)     # two legs; dt_comp = residual after dead-time compensation
    ripple = (dv / 2) * q_frac * np.sin(2 * th)                 # link ripple at twice line frequency
    e_rip = ff_error * ripple / vdc * math.sqrt(2) * V_HV * np.sin(th)
    e = spectrum(e_dt + e_rip)
    out = {}
    for h in H:
        loop = f_bw / (h * F1) * (r_gain if h in resonant else 1.0)
        out[h] = e[h] / (2 * math.pi * h * F1 * l4) / (1 + loop) / I_L * 100
    return out


# ------------------------------------------------------------------ B. resonance with the supply
def z_par(*zs):
    return 1 / sum(1 / z for z in zs)


def resonance(ratio, side, load_frac, damper):
    """Impedance seen by a harmonic current source at the port (ohms) and voltage amplification of
    background harmonics, versus harmonic order.  ratio = Isc/IL at that port."""
    v, c_main = (V_HV, C_HV) if side == "HV" else (V_LV, C_LV)
    i_l = S / v
    xs = v / (ratio * i_l)
    ls, rs = xs / (2 * math.pi * F1), xs / 5.0                  # X/R = 5
    res = {}
    for h in H:
        w = 2 * math.pi * F1 * h
        zs = rs * math.sqrt(h) + 1j * w * ls                    # skin effect on resistance
        zc = 1 / (1j * w * c_main)
        br = [zc]
        if damper:
            rd, cd = damper
            br.append(rd + 1 / (1j * w * cd))
        if load_frac > 0:
            br.append(v / (load_frac * i_l) + 0j)               # resistive load seen through the chopper
        zsh = z_par(*br)
        res[h] = (abs(z_par(zs, zsh)), abs(zsh / (zs + zsh)))   # driving-point impedance, background amplification
    return res, ls


def damper_loss(side, damper):
    v = V_HV if side == "HV" else V_LV
    rd, cd = damper
    i = v / abs(rd + 1 / (1j * 2 * math.pi * F1 * cd))
    return i * i * rd


def main():
    print(f"Rated current at the {V_HV:.0f} V PCC: I_L = {I_L:.1f} A.   Limits are % of I_L; even harmonics 25 % of odd.\n")
    print("=== IEEE 519 current limits, 120 V to 69 kV ===")
    print("Isc/IL     | h<11 | 11-16 | 17-22 | 23-34 | 35-50 | TDD")
    for k, name in ((20, "< 20"), (50, "20-50"), (100, "50-100"), (1000, "100-1000"), (1e9, "> 1000")):
        r = LIMITS[k]
        print(f"{name:10s} | {r[0]:4.1f} | {r[1]:5.1f} | {r[2]:5.1f} | {r[3]:5.1f} | {r[4]:5.1f} | {r[5]:4.1f}")
    print("Voltage limits at a PCC of 1 kV or less: 5 % individual harmonic, 8 % THD.\n")

    print("=== A. Harmonic current the block itself adds (worst assumed supply: Isc/IL < 20) ===")
    ch1, thd1 = chopper_emission(1.0)
    ch6, thd6 = chopper_emission(0.6)
    st = statcom_emission(1.0)
    st_no = statcom_emission(1.0, resonant=())
    print("h   | limit % | chopper PF 1 | chopper PF 0.6 | STATCOM 8 kvar | STATCOM, no resonant ctrl | total PF 0.6 | margin")
    worst = 1e9
    tdd = 0.0
    for h in (3, 5, 7, 9, 11, 13, 15, 17, 19, 23, 25, 29, 35, 41, 49):
        lim, _ = limit(h, 10)
        tot = math.hypot(ch6[h], st[h])
        worst = min(worst, lim / max(tot, 1e-9))
        print(f"{h:3d} | {lim:6.2f}  | {ch1[h]:10.3f}   | {ch6[h]:12.3f}   | {st[h]:12.3f}   | {st_no[h]:16.3f}          | {tot:10.3f}   | x{lim/max(tot,1e-9):.0f}")
    tdd = math.sqrt(sum(ch6[h] ** 2 + st[h] ** 2 for h in H))
    tdd_no = math.sqrt(sum(ch6[h] ** 2 + st_no[h] ** 2 for h in H))
    print(f"Own TDD at PF 0.6 with STATCOM at full output: {tdd:.2f} % (limit 5 %); without resonant controllers {tdd_no:.2f} %.  Smallest margin to an individual limit: x{worst:.1f}")
    st2 = statcom_emission(1.0, resonant=(3, 5, 7, 9, 11, 13), dt_comp=0.25)
    m2 = min(limit(h, 10)[0] / math.hypot(ch6[h], st2[h]) for h in H if h % 2)
    print(f"With dead-time compensation (75 % cancelled) and resonant controllers through the 13th: TDD {math.sqrt(sum(ch6[h]**2 + st2[h]**2 for h in H)):.2f} %, smallest margin x{m2:.1f}")
    print(f"Chopper voltage distortion added on the load side: {thd1:.2f} % at PF 1, {thd6:.2f} % at PF 0.6 (limit 8 % THD, 5 % individual)\n")

    print("=== B. Resonance of the port capacitors with the supply ===")
    options = {"HV": [("none", None), ("10R + 2.2 uF", (10.0, 2.2e-6)), ("10R + 4.7 uF (fitted)", (10.0, 4.7e-6))],
               "LV": [("none (fitted)", None), ("2R2 + 4.7 uF", (2.2, 4.7e-6)), ("2R2 + 10 uF", (2.2, 10e-6))]}
    for side in ("HV", "LV"):
        print(f"-- {side} port --")
        print("damper                | loss W | Isc/IL | resonance (order) | background amplification: no load / 35 % / 100 %")
        for name, dmp in options[side]:
            loss = damper_loss(side, dmp) if dmp else 0.0
            for ratio in (20, 50, 100, 300):
                amps = []
                for lf in (0.0, 0.35, 1.0):
                    r, ls = resonance(ratio, side, lf, dmp)
                    hpk = max(r, key=lambda h: r[h][1])
                    amps.append((r[hpk][1], hpk))
                c = (C_HV if side == "HV" else C_LV)
                f0 = 1 / (2 * math.pi * math.sqrt(ls * c)) / F1
                inr = "in range" if f0 <= 50 else "above 50th"
                print(f"{name:21s} | {loss:5.1f}  | {ratio:5d}  | {f0:5.1f} ({inr:10s}) | x{amps[0][0]:5.1f} at h{amps[0][1]:<2d} / x{amps[1][0]:4.1f} / x{amps[2][0]:4.1f}")
    print()

    print("=== C. Voltage distortion added on the 120 V side by a non-linear load ===")
    l1, lf_ = 16e-6, 6e-6           # chopper inductor and filter leakage, in series with the load current
    print("typical six-pulse-like single-phase rectifier load spectrum (I_h/I_1 = 1/h up to the 25th), rated current 83 A")
    v2 = 0.0
    for h in (3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25):
        ih = (S / V_LV) / h
        vh = ih * 2 * math.pi * F1 * h * (l1 + lf_)
        v2 += vh * vh
    print(f"  series inductance {(l1+lf_)*1e6:.0f} uH -> each harmonic drops {(S/V_LV)*2*math.pi*F1*(l1+lf_):.2f} V; total added THD {math.sqrt(v2)/V_LV*100:.2f} % of 120 V")
    z_pu = 0.04
    v2 = sum(((S / V_LV) / h * z_pu * (V_LV / (S / V_LV)) * h) ** 2 for h in (3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25))
    print(f"  for comparison, a 4 % impedance iron transformer with the same load: {math.sqrt(v2)/V_LV*100:.1f} %")

    print("\n=== D. STATCOM as an active filter: how much load harmonic current it can cancel ===")
    i_st = 8e3 / V_HV
    for pf, thd_load in ((1.0, 0.3), (0.8, 0.3), (0.8, 0.6), (0.6, 0.3)):
        i1 = I_L
        q = i1 * math.sqrt(1 - pf * pf)
        ih = i1 * thd_load
        need = math.hypot(q, ih)
        print(f"  load PF {pf:.1f}, current THD {thd_load*100:.0f} %: STATCOM needs {need:5.1f} A of its {i_st:.1f} A  ->  {'covered' if need <= i_st else 'exceeds rating by %.0f %%' % ((need/i_st-1)*100)}")


if __name__ == "__main__":
    main()
