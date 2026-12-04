# Executed inside build.py: the four wired pages.
G = lambda v: round(v / 2.54) * 2.54

# =====================================================================================
# 01  Main chopper: ports, filters, two interleaved phases with their gate drives
# =====================================================================================
p = sheet("01_main_chopper", "Main chopper: ports, filters, two interleaved phases, gate drives", "A0")
YT, YN = 50.8, 134.62
p.heading("High-voltage port 277 V / 230 V", 30, 30)
j1 = p.put("Connector:Screw_Terminal_01x02", "J", "HV PORT 100 A", 40.64, YT, 180, {1: "HV_L", 2: "N_HV"}, fp="", verify="terminal block rating TBD", text="above")
f1 = p.put("Device:Fuse", "F", "80 A class J", 63.5, YT, 90, {1: "HV_L", 2: "HV_F"}, fp="", mpn="LPJ-80SP", mfr="Eaton Bussmann", verify=CAND)
p.wire(j1.p(1), f1.p(1), label="HV_L")
p.wire(j1.p(2), (50.8, j1.p(2)[1]), (50.8, YN), (91.44, YN), label="N_HV", lab_seg=2)
shunt(p, "Device:Varistor", "RV", "320 Vac TMOV", 81.28, YT, YN, "HV_F", "N_HV", fp="", mpn="TMOV20RP320E", mfr="Littelfuse", verify=CAND, text="right")
l2 = p.put("Device:L_Coupled", "L", "CM choke 1 mH 90 A", 104.14, YT + 2.54, 0, {1: "HV_F", 2: "HV_CM", 3: "N_HV", 4: "N"}, fp="", verify="custom nanocrystalline choke; winding pin order to be defined")
p.wire(f1.p(2), l2.p(1), label="HV_F", lab_frac=0.3)
p.wire((91.44, YN), (91.44, l2.p(3)[1]), l2.p(3))
p.wire(l2.p(4), (116.84, l2.p(4)[1]), (116.84, YN))
shunt(p, "Device:C", "C", "2.2u X2 305Vac", 129.54, YT, YN, "HV_CM", "N", fp="", mpn="B32924 series", mfr="TDK", verify=CAND, text="right")
a_in, a_out = hall(p, 160.02, YT, "ACS772LCB-100B-PFF-T", "HV_CM", "VHV", "I_HV", 100)
p.wire(l2.p(2), a_in, label="HV_CM", lab_frac=0.2)
rdh = Rv(p, "10R 5W", 177.8, YT + 22.86, "VHV", "DMP_HV", fp="", text="right")
cdh = Cv(p, "4.7u X2 305Vac", 177.8, YT + 60.96, "DMP_HV", "N", fp="", mpn="B32926 series", mfr="TDK", verify=CAND, text="right")
p.wire((177.8, YT), rdh.p(1))
p.wire(rdh.p(2), cdh.p(1), label="DMP_HV")
p.wire(cdh.p(2), (177.8, YN))
for xx, val, mpn in ((208.28, "2.2u 400Vac film", "C4AF series"), (233.68, "2.2u 400Vac film", "C4AF series"), (259.08, "0.47u 1kV", "FKP1 series"), (281.94, "0.47u 1kV", "FKP1 series")):
    shunt(p, "Device:C", "C", val, xx, YT, YN, "VHV", "N", fp="", mpn=mpn, mfr="KEMET" if "C4AF" in mpn else "WIMA", verify=CAND, text="right")
r_a = Rv(p, "150k 2W", 304.8, YT + 22.86, "VHV", "DIS_HV", fp="")
r_b = Rv(p, "150k 2W", 304.8, YT + 60.96, "DIS_HV", "N", fp="")
p.wire((304.8, YT), r_a.p(1))
p.wire(r_a.p(2), r_b.p(1), label="DIS_HV")
p.wire(r_b.p(2), (304.8, YN))
p.remark("R/C damper on VHV limits resonance with the supply inductance (IEEE 519).", 150, YN + 8)

# two phases: each a column of four gate-drive cells (Q1 series-in, Q2 series-out, Q3 shunt-top, Q4 shunt-bottom)
OY0, CELL = G(165), G(132)
EXT = {"Q1": (22.86, 7.62), "Q2": (15.24, 7.62), "Q3": (15.24, 7.62), "Q4": (30.48, 7.62)}
YVL = G(OY0 + 4 * CELL + 28)
YNB = YVL + 83.82
phase = {}
tnum = 0
for ph, ox in (("A", 30.48), ("B", G(480))):
    pts = {}
    for k, (q, drain, src, sup) in enumerate((("Q1", "VHV", f"SRC_S{ph}", f"S{ph}"), ("Q2", f"SWN_{ph}", f"SRC_S{ph}", f"S{ph}"),
                                              ("Q3", f"SWN_{ph}", f"SRC_P{ph}", f"P{ph}"), ("Q4", "N", f"SRC_P{ph}", f"P{ph}"))):
        pts[q] = gate_cell(p, ox, OY0 + k * CELL, f"{q}{ph}", f"PWM_{q}{ph}", "DGND", sup, drain, src, 2, f"TEMP_{tnum}", *EXT[q])
        tnum += 1
    xr_ = pts["Q1"]["xR"]
    p.wire(pts["Q1"]["S"], pts["Q2"]["S"])                       # common source of the series switch
    p.wire(pts["Q2"]["D"], pts["Q3"]["D"])                       # switch node
    p.wire(pts["Q3"]["S"], pts["Q4"]["S"])                       # common source of the shunt switch
    p.wire((pts["Q1"]["D"][0], YT), pts["Q1"]["D"])              # VHV trunk from the top rail
    p.wire(pts["Q4"]["D"], (pts["Q4"]["D"][0], YNB))             # N trunk to the bottom rail
    ysw = pts["Q3"]["D"][1]
    lph = p.put("Device:L", "L", f"32 uH 150 A pk (L1{ph})", xr_ + 50.8, ysw, 90, {1: f"SWN_{ph}", 2: f"IL_S{ph}"}, fp="",
                verify="custom: 3x E65/32/27 N97 stacked, 10 t litz 16 mm2, gap about 6.3 mm in total, set for 32 uH (see docs/DESIGN.md of this revision)")
    p.wire(pts["Q3"]["D"], lph.p(1))
    h_in, h_out = hall(p, xr_ + 86.36, ysw, "ACS772ECB-200B-PFF-T", f"IL_S{ph}", "VLV", f"I_L{ph}", 200)
    p.wire(lph.p(2), h_in, label=f"IL_S{ph}", lab_frac=0.2)
    xo = xr_ + 111.76
    p.wire(h_out, (xo, ysw), (xo, YVL))
    phase[ph] = dict(xv=pts["Q1"]["D"][0], xn=pts["Q4"]["D"][0], xo=xo)
# top rail: VHV to both phase trunks; HV neutral joins the phase-A N trunk
p.wire(a_out, (phase["B"]["xv"], YT), label="VHV", lab_frac=0.05)
p.lab("VHV", (phase["B"]["xv"] + 12.7, YT), 0)
p.wire((phase["B"]["xv"], YT), (phase["B"]["xv"] + 12.7, YT))
p.wire((116.84, YN), (phase["A"]["xn"], YN), (phase["A"]["xn"], YNB), label="N", lab_frac=0.3)

# bottom: low-voltage rail, neutral rail, output filter and port
p.heading("Low-voltage port 120 V", phase["A"]["xo"] + 5, YVL - 12)
XE = phase["B"]["xo"]
x0 = phase["A"]["xo"]
for k, (val, mpn) in enumerate((("4.7u 300Vac film", "C4AF series"), ("4.7u 300Vac film", "C4AF series"))):
    shunt(p, "Device:C", "C", val, G(x0 + 40 + k * 30), YVL, YNB, "VLV", "N", fp="", mpn=mpn, mfr="KEMET", verify=CAND, text="right")
xdis = G(x0 + 110)
r_c = Rv(p, "150k 2W", xdis, YVL + 22.86, "VLV", "DIS_LV", fp="")
r_d = Rv(p, "150k 2W", xdis, YVL + 60.96, "DIS_LV", "N", fp="")
p.wire((xdis, YVL), r_c.p(1))
p.wire(r_c.p(2), r_d.p(1), label="DIS_LV")
p.wire(r_d.p(2), (xdis, YNB))
for xx in (G(x0 + 150), G(x0 + 170)):
    cy = Cv(p, "4.7n Y2", xx, YNB + 10.16, "N", "PE", fp="")
    p.wire((xx, YNB), cy.p(1))
    p.pwr("PE", cy.p(2), "gnd")
xl3 = G(XE + 35)
l3 = p.put("Device:L_Coupled", "L", "CM choke 1 mH 170 A", xl3, YVL + 2.54, 0, {1: "VLV", 2: "LV_CM", 3: "N", 4: "N_LV"}, fp="", verify="custom nanocrystalline choke; winding pin order to be defined")
p.wire((x0, YVL), l3.p(1), label="VLV", lab_frac=0.03)
p.lab("VLV", (G(x0 + 200), YVL), 90)
xnr = xl3 - 12.7
p.wire((phase["A"]["xn"], YNB), (xnr, YNB), (xnr, l3.p(3)[1]), l3.p(3), label="N", lab_frac=0.2)
p.lab("N", (G(x0 + 220), YNB), 270)
shunt(p, "Device:C", "C", "2.2u X2 305Vac", xl3 + 25.4, YVL, YNB, "LV_CM", "N_LV", fp="", mpn="B32924 series", mfr="TDK", verify=CAND, text="right")
shunt(p, "Device:Varistor", "RV", "150 Vac", xl3 + 48.26, YVL, YNB, "LV_CM", "N_LV", fp="", mpn="V150LA20AP", mfr="Littelfuse", verify=CAND, text="right")
f2 = p.put("Device:Fuse", "F", "150 A class J", xl3 + 71.12, YVL, 90, {1: "LV_CM", 2: "LV_L"}, fp="", mpn="LPJ-150SP", mfr="Eaton Bussmann", verify=CAND)
p.wire(l3.p(2), f2.p(1), label="LV_CM", lab_frac=0.1)
j2 = p.put("Connector:Screw_Terminal_01x02", "J", "LV PORT 200 A", xl3 + 99.06, YVL, 0, {1: "LV_L", 2: "N_LV"}, fp="", verify="terminal block rating TBD", text="above")
p.wire(f2.p(2), j2.p(1), label="LV_L")
p.wire(l3.p(4), (xl3 + 12.7, l3.p(4)[1]), (xl3 + 12.7, YNB), (xl3 + 88.9, YNB), (xl3 + 88.9, j2.p(2)[1]), j2.p(2), label="N_LV", lab_seg=2)
j3 = p.put("Connector:Screw_Terminal_01x01", "J", "PE stud", G(x0 + 250), YNB + 12.7, 180, {1: "PE"}, fp="", text="above")
p.wire(j3.p(1), (G(x0 + 250) + 15.24, YNB + 12.7))
p.pwr("PE", (G(x0 + 250) + 15.24, YNB + 12.7), "gnd", 90)
p.remark("Phase A and phase B switch 180 degrees apart.  Two paralleled IMZA120R012M2H per position, matched for threshold.  Each phase: series switch Q1/Q2 (common source SRC_S), shunt switch Q3/Q4 (common source SRC_P), inductor, current sensor.\n"
         "Neutral N runs straight through, interrupted only by the two common-mode choke windings.  No contactors: the upstream breaker is the disconnecting means.", 30, YNB + 30)

# =====================================================================================
# 02  STATCOM
# =====================================================================================
s2 = sheet("02_statcom", "STATCOM: AC branch, bridge with gate drives, DC link", "A1")
YT, YN = 60.96, 139.7
s2.heading("AC branch (taps VHV at the main chopper input capacitors)", 25, 30)
s2.lab("VHV", (30.48, YT), 180)
f3 = s2.put("Device:Fuse", "F", "50 A class J", 45.72, YT, 90, {1: "VHV", 2: "ST_F"}, fp="", mpn="LPJ-50SP", mfr="Eaton Bussmann", verify=CAND)
s2.wire((30.48, YT), f3.p(1))
k3 = s2.put("SST:Relay_SPST_power", "K", "50 A 277 Vac, 12 V coil", 88.9, YT + 2.54, 0, {"11": "ST_F", "14": "ST_K", "A1": "+12V", "A2": "K3_COIL"},
            fp="", mpn="G9KA family", mfr="Omron", verify=CAND + "; " + PLACE)
s2.wire(f3.p(2), k3.p("11"), label="ST_F", lab_frac=0.15)
s2.end(k3, "A1", "+12V", 5.08)
s2.end(k3, "A2", "K3_COIL", 5.08)
r1 = Rh(s2, "47R 50W pulse", 88.9, YT - 22.86, "ST_F", "ST_K", fp="")
s2.wire((63.5, YT), (63.5, YT - 22.86), r1.p(1))
s2.wire(r1.p(2), (119.38, YT - 22.86), (119.38, YT))
shunt(s2, "Device:C", "C", "4.7u X2 305Vac", 134.62, YT, YN, "ST_K", "N", fp="", mpn="B32926 series", mfr="TDK", verify=CAND, text="right")
rd = Rv(s2, "2R2 5W", 160.02, YT + 20.32, "ST_K", "ST_DAMP", fp="")
cd = Cv(s2, "1u X2 305Vac", 160.02, YT + 55.88, "ST_DAMP", "N", fp="")
s2.wire((160.02, YT), rd.p(1))
s2.wire(rd.p(2), cd.p(1), label="ST_DAMP")
s2.wire(cd.p(2), (160.02, YN))
c_in, c_out = hall(s2, 187.96, YT, "ACS772LCB-050B-PFF-T", "ST_K", "ST_H", "I_STAT", 50)
s2.wire(k3.p("14"), c_in, label="ST_K", lab_frac=0.75)
l4 = s2.put("Device:L", "L", "130 uH 54 A pk (L4)", 226.06, YT, 90, {1: "ST_H", 2: "ST_A"}, fp="", verify="custom: 2x E65/32/27 N87, 22 t litz")
s2.wire(c_out, l4.p(1), label="ST_H", lab_frac=0.3)
c_out = l4.p(2)
s2.lab("N", (30.48, YN), 180)
s2.wire((30.48, YN), (160.02, YN), label="N", lab_frac=0.3)

OY0 = G(165)
SEXT = {"QA": (22.86, 7.62), "QB": (7.62, 30.48), "QC": (22.86, 7.62), "QD": (7.62, 30.48)}
sp = {}
for k, (name, pwm, inm, drain, src, sup) in enumerate((("QA", "PWM_QA", "PWM_QB", "DCP", "ST_A", "C"), ("QB", "PWM_QB", "PWM_QA", "ST_A", "DCN", "E"),
                                                      ("QC", "PWM_QC", "PWM_QD", "DCP", "N", "D"), ("QD", "PWM_QD", "PWM_QC", "N", "DCN", "E"))):
    sp[name] = gate_cell(s2, 30.48, OY0 + k * CELL, name, pwm, inm, sup, drain, src, 1, f"TEMP_{tnum}", *SEXT[name])
    tnum += 1
s2.wire(sp["QA"]["S"], sp["QB"]["D"])                            # leg A midpoint
s2.wire(c_out, (sp["QA"]["S"][0], YT), sp["QA"]["S"], label="ST_A", lab_frac=0.2)
s2.wire(sp["QC"]["S"], sp["QD"]["D"])                            # leg B midpoint = N
xnn = sp["QC"]["S"][0]
ynn = (sp["QC"]["S"][1] + sp["QD"]["D"][1]) / 2
s2.wire((xnn, G(ynn)), (xnn + 5.08, G(ynn)))
s2.lab("N", (xnn + 5.08, G(ynn)), 0)
s2.wire(sp["QA"]["D"], sp["QC"]["D"])                            # DC+
s2.wire(sp["QB"]["S"], sp["QD"]["S"])                            # DC-
XD = sp["QA"]["xR"]
YP, YM = sp["QA"]["D"][1], sp["QD"]["S"][1]
s2.heading("DC link 400 uF film, 520 V mean", XD + 60, YP - 12)
s2.wire(sp["QA"]["D"], (XD + 190, YP), label="DCP", lab_frac=0.3)
s2.wire(sp["QD"]["S"], (XD + 190, YM), label="DCN", lab_frac=0.3)
s2.lab("DCP", (XD + 190, YP), 0)
s2.lab("DCN", (XD + 190, YM), 0)
for k in range(4):
    shunt(s2, "Device:C", "C", "100u 800V film", G(XD + 60 + k * 28), YP, YM, "DCP", "DCN", fp="", mpn="B32778 series", mfr="TDK", verify=CAND, text="right")
xb_ = G(XD + 175)
prev_pt, prev_net = (xb_, YP), "DCP"
step = (YM - YP - 30) / 4
for k in range(4):
    nxt = "DCN" if k == 3 else f"BLEED{k+1}"
    rb = Rv(s2, "100k 2W", xb_, G(YP + 20 + k * step), prev_net, nxt, fp="")
    s2.wire(prev_pt, rb.p(1), **({"label": prev_net} if k else {}))
    prev_pt, prev_net = rb.p(2), nxt
s2.wire(prev_pt, (xb_, YM))

rl = kiwire.Shifted(s2, G(60), 0)
rl.heading("Pre-charge relay driver", 300, 30)
q20 = rl.put("Transistor_FET:BSS138", "Q", "BSS138", 360.68, 86.36, 0, {1: "K3_GATE", 2: "DGND", 3: "K3_COIL"}, text="right")
rg20 = Rh(rl, "100R", 335.28, 86.36, "K3_ON", "K3_GATE")
rl.lab("K3_ON", (322.58, 86.36), 180)
rl.wire((322.58, 86.36), rg20.p(1))
rl.wire(rg20.p(2), q20.p("G"), label="K3_GATE", lab_frac=0.1)
rpd = Rv(rl, "10k", 347.98, 96.52, "K3_GATE", "DGND", text="left")
rl.wire((347.98, 86.36), rpd.p(1))
rl.pwr("DGND", rpd.p(2), "gnd")
rl.wire(q20.p("S"), (q20.p("S")[0], 101.6))
rl.pwr("DGND", (q20.p("S")[0], 101.6), "gnd")
xd = q20.p("D")[0]
dfw = rl.put("Device:D", "D", "1N4148W", xd, 66.04, 270, {1: "+12V", 2: "K3_COIL"}, fp="Diode_SMD:D_SOD-123", text="right")
rl.wire(q20.p("D"), dfw.p(2))
rl.wire(dfw.p(1), (xd, 58.42))
rl.pwr("+12V", (xd, 58.42), "up")
rl.wire((xd, 76.2), (378.46, 76.2))
rl.lab("K3_COIL", (378.46, 76.2), 0)


# =====================================================================================
# 03  Controller, communications, sensing
# =====================================================================================
kigen.CUR_BOARD = "CARD"
c = sheet("03_control", "Controller (F28P650DK), EtherCAT, CAN and sensing (SELV, referenced to PE) - on the plug-in card unless marked", "A0")
G = lambda v: round(v / 2.54) * 2.54


def pull(sh, x, y, net, rail, value="10k"):
    """Pull-up or pull-down: net label on the left, resistor to a rail symbol."""
    up = rail != "DGND"
    r = Rv(sh, value, x, y - 7.62 if up else y + 7.62, rail if up else net, net if up else rail, text="right")
    sh.lab(net, (x - 7.62, y), 180)
    sh.wire((x - 7.62, y), (x, y), r.p(2) if up else r.p(1))
    sh.pwr(rail, r.p(1) if up else r.p(2), "up" if up else "gnd")


def led(sh, x, y, net, name, value="1k"):
    mid = f"{net}_A" if not net.startswith("ETH") else {"ETH_LED_LINK": "ETH_LL", "ETH_LED_ACT": "ETH_LA"}[net]
    sh.lab(net, (x, y), 180)
    r = Rh(sh, value, x + 8.89, y, net, mid)
    d = sh.put("Device:LED", "D", name, x + 24.13, y, 180, {2: mid, 1: "DGND"}, fp="LED_SMD:LED_0603_1608Metric")
    sh.wire((x, y), r.p(1))
    sh.wire(r.p(2), d.p(2), label=mid, lab_frac=0.0)
    sh.wire(d.p(1), (x + 33.02, y))
    sh.pwr("DGND", (x + 33.02, y), "gnd", 90)


c.heading("Microcontroller (functional symbol: pin numbers are placeholders until the pin-mux is fixed)", 330, 30)
mcu_nets = {"EPWM1A": "PWM_Q1A_M", "EPWM1B": "PWM_Q3A_M", "EPWM2A": "PWM_Q2A_M", "EPWM2B": "PWM_Q4A_M",
            "EPWM3A": "PWM_Q1B_M", "EPWM3B": "PWM_Q3B_M", "EPWM4A": "PWM_Q2B_M", "EPWM4B": "PWM_Q4B_M",
            "EPWM5A": "PWM_QA_M", "EPWM5B": "PWM_QB_M", "EPWM6A": "PWM_QC_M", "EPWM6B": "PWM_QD_M",
            "TZ1": "DRV_FLT_N", "TZ2": "OV_TRIP_N", "GPIO_DRV_EN": "DRV_EN", "GPIO_DRV_RDY": "DRV_RDY",
            "ADC_I_LA": "I_LA", "ADC_I_LB": "I_LB", "ADC_I_HV": "I_HV", "ADC_I_STAT": "I_STAT", "ADC_V_HV": "V_HV", "ADC_V_LV": "V_LV", "ADC_V_DC": "V_DC",
            "ADC_V_NDET": "V_NDET", "ADC_T_L1": "T_L1", "ADC_T_L4": "T_L4", "ADC_T_AMB": "T_AMB", "VREFHI": "REF_3V0", "VREFLO": "DGND",
            "X1": "XTAL1", "X2": "XTAL2", "~{XRS}": "RESET_N", "MCAN_TX": "CAN_TXD", "MCAN_RX": "CAN_RXD",
            "ECAP1_TEMP": "TEMP_MUX", "GPIO_TMUX_S0": "TMUX_S0", "GPIO_TMUX_S1": "TMUX_S1", "GPIO_TMUX_S2": "TMUX_S2", "GPIO_TMUX_S3": "TMUX_S3",
            "I2CA_SDA": "I2C_SDA", "I2CA_SCL": "I2C_SCL", "GPIO_K3_ON": "K3_ON", "GPIO_FAN_PWM": "FAN_PWM", "ECAP2_FAN_TACH": "FAN_TACH",
            "GPIO_CB_A_OK": "CROWBAR_A_OK", "GPIO_CB_B_OK": "CROWBAR_B_OK", "GPIO_RATIO_SEL": "RATIO_SEL", "GPIO_LED_RUN": "LED_RUN",
            "GPIO_LED_FAULT": "LED_FAULT", "GPIO_LED_COMM": "LED_COMM", "SCIA_TX": "UART_TX", "SCIA_RX": "UART_RX", "TMS": "JTAG_TMS",
            "TCK": "JTAG_TCK", "TDI": "JTAG_TDI", "TDO": "JTAG_TDO", "VDDIO": "+3V3", "VDDA": "+3V3A", "VDD": "+1V2", "VSS": "DGND", "VSSA": "DGND", "GPIO_PHY_PDN": "EC_PHY_PD_N",
            "ESC_MDIO_CLK": "EC_MDC", "ESC_MDIO_DATA": "EC_MDIO", "ESC_PHY_CLK": "EC_PHY_CLK", "ESC_PHY_RESETn": "EC_PHY_RST_N", "ESC_I2C_SDA": "EC_SDA", "ESC_I2C_SCL": "EC_SCL",
            "ESC_LED_RUN": "LED_ECRUN", "ESC_LED_ERR": "LED_ECERR", "ESC_LED_LINK0": "LED_ECL0", "ESC_LED_LINK1": "LED_ECL1"}
mcu_nets.update({f"ESC_P{k}_{n}": f"EC{k}_{n}" for k in (0, 1) for n in ESC_PORT})
mcu = c.put("SST:TMS320F28P650DK_functional", "U", "TMS320F28P650DK9PTP", G(400), G(200), 0, mcu_nets, mpn="TMS320F28P650DK9PTP", mfr="Texas Instruments",
            verify=PLACE + "; orderable code and 176-pin package to be confirmed; EtherCAT pins are fixed-function choices in the pin-mux", show_value=False)
for name, net in mcu_nets.items():
    c.end(mcu, name, net, 7.62)

c.heading("PWM outputs: 33R series, 10k pull-down (drivers stay off during reset)", 25, 30)
for k, n in enumerate(("Q1A", "Q2A", "Q3A", "Q4A", "Q1B", "Q2B", "Q3B", "Q4B", "QA", "QB", "QC", "QD")):
    x, y = G(45 + (k % 3) * 88), G(48 + (k // 3) * 30)
    c.lab(f"PWM_{n}_M", (x, y), 180)
    r = Rh(c, "33R", x + 8.89, y, f"PWM_{n}_M", f"PWM_{n}")
    c.wire((x, y), r.p(1))
    c.wire(r.p(2), (x + 27.94, y))
    c.lab(f"PWM_{n}", (x + 27.94, y), 0)
    rp = Rv(c, "10k", x + 20.32, y + 7.62, f"PWM_{n}", "DGND", text="left")
    c.wire((x + 20.32, y), rp.p(1))
    c.pwr("DGND", rp.p(2), "gnd")

c.heading("Pull-ups and pull-downs", 25, 172)
for k, (net, rail, val) in enumerate((("DRV_FLT_N", "+3V3", "10k"), ("DRV_RDY", "+3V3", "10k"), ("OV_TRIP_N", "+3V3", "10k"), ("RESET_N", "+3V3", "10k"),
                                      ("CROWBAR_A_OK", "+3V3", "10k"), ("CROWBAR_B_OK", "+3V3", "10k"), ("FAN_TACH", "+3V3", "10k"), ("RATIO_SEL", "+3V3", "10k"),
                                      ("I2C_SDA", "+3V3", "2k2"), ("I2C_SCL", "+3V3", "2k2"), ("CAN_EN", "+3V3", "10k"), ("DRV_EN", "DGND", "10k"))):
    pull(c, G(55 + (k % 6) * 43), G(200 + (k // 6) * 38), net, rail, val)

c.heading("Clock, reset, reference", 25, 262)
y = G(285)
c.lab("XTAL1", (G(40), y), 180)
yx = c.put("Device:Crystal", "Y", "20 MHz", G(63), y, 0, {1: "XTAL1", 2: "XTAL2"}, fp="")
c.wire((G(40), y), yx.p(1))
c.wire(yx.p(2), (G(86), y))
c.lab("XTAL2", (G(86), y), 0)
for xx, net in ((G(48), "XTAL1"), (G(78), "XTAL2")):
    cc = Cv(c, "18p", xx, y + 7.62, net, "DGND", text="left")
    c.wire((xx, y), cc.p(1))
    c.pwr("DGND", cc.p(2), "gnd")
sv = c.put("Power_Supervisor:TPS3839DBZ", "U", "TPS3839 3.08V", G(150), y + 2.54, 0, {1: "DGND", 2: "RESET_N", 3: "+3V3"},
           verify="candidate supervisor (TPS3840 was the first choice; not in the KiCad library)", text="left")
c.end(sv, "VDD", "+3V3", 3.81)
c.end(sv, "GND", "DGND", 3.81)
c.end(sv, 2, "RESET_N", 7.62)
rf_ = c.put("Reference_Voltage:REF3030", "U", "REF3030", G(60), G(345), 0, {1: "+3V3A", 2: "REF_3V0", 3: "DGND"}, mpn="REF3030AIDBZR", mfr="Texas Instruments", verify=CAND, text="left")
c.end(rf_, "IN", "+3V3A", 3.81)
c.end(rf_, "GND", "DGND", 3.81)
yo = rf_.p("OUT")[1]
xo = rf_.p("OUT")[0]
c.wire(rf_.p("OUT"), (xo + 48.26, yo), label="REF_3V0", lab_frac=0.1)
c.lab("REF_3V0", (xo + 48.26, yo), 0)
cr = Cv(c, "1u", xo + 12.7, yo + 7.62, "REF_3V0", "DGND", text="left")
c.wire((xo + 12.7, yo), cr.p(1))
c.pwr("DGND", cr.p(2), "gnd")
rm1 = Rv(c, "10k", xo + 27.94, yo + 7.62, "REF_3V0", "VMID", text="left")
rm2 = Rv(c, "10k", xo + 27.94, yo + 25.4, "VMID", "DGND", text="left")
c.wire((xo + 27.94, yo), rm1.p(1))
c.wire(rm1.p(2), rm2.p(1))
c.pwr("DGND", rm2.p(2), "gnd")
ym = yo + 16.51
cm = Cv(c, "1u", xo + 40.64, ym + 7.62, "VMID", "DGND", text="right")
c.wire((xo + 27.94, ym), (xo + 53.34, ym), label="VMID", lab_frac=0.2)
c.wire((xo + 40.64, ym), cm.p(1))
c.pwr("DGND", cm.p(2), "gnd")
c.lab("VMID", (xo + 53.34, ym), 0)

c.heading("MCU supply decoupling", 25, 395)
for k in range(6):
    decouple(c, "100n", G(40 + k * 18), G(418), "+3V3", "DGND")
decouple(c, "10u", G(150), G(418), "+3V3", "DGND", fp=C1206)
decouple(c, "2.2u", G(170), G(418), "+3V3A", "DGND")
for k in range(4):
    decouple(c, "100n" if k else "10u", G(40 + k * 18), G(438), "+1V2", "DGND", **({} if k else {"fp": C1206}))
c.remark("+1V2 core rail: internal regulator assumed, external capacitors only - confirm in the datasheet.", 115, 440)

c.heading("Power-stage temperature multiplexer (12 gate-driver APWM signals)", 25, 455)
mux = {f"I{i}": f"TEMP_{i}" for i in range(12)}
mux.update({f"I{i}": "DGND" for i in range(12, 16)})
mux.update({"S0": "TMUX_S0", "S1": "TMUX_S1", "S2": "TMUX_S2", "S3": "TMUX_S3", "COM": "TEMP_MUX", "~{E}": "DGND", "VCC": "+3V3", "GND": "DGND"})
um = c.put("74xx:CD74HC4067M", "U", "CD74HC4067M", G(90), G(520), 0, mux, mpn="CD74HC4067M96", mfr="Texas Instruments", verify=CAND, show_value=False, text_at=(17.78, -27.94))
c.fanout(um, mux, 5.08)
decouple(c, "100n", G(160), G(520), "+3V3", "DGND")

# ------------------------------------------------------------------ CAN
c.heading("CAN FD, isolated", 560, 30)
can = {"VIO": "+3V3", "TXD": "CAN_TXD", "RXD": "CAN_RXD", "STB": "DGND", "GNDIO": "DGND", "EN/FLT": "CAN_EN", "VDD": "+5V", "GND1": "DGND",
       "GND2": "CAN_GND", "VISOOUT": "CAN_VISO", "VISOIN": "CAN_VISO", "VSIN": "CAN_VISO", "GISOIN": "CAN_GND", "CANL": "CANL", "CANH": "CANH"}
uc = c.put("Interface_CAN_LIN:ISOW1044", "U", "ISOW1044DFMR", G(640), G(80), 0, can, mpn="ISOW1044DFMR", mfr="Texas Instruments",
           verify="library symbol; pin functions as wired here from memory - VERIFY", show_value=False, text_at=(22.86, -17.78))
c.fanout(uc, can, 5.08)
decouple(c, "10u", G(720), G(60), "+5V", "DGND", fp=C1206)
decouple(c, "100n", G(738), G(60), "+3V3", "DGND")
decouple(c, "10u", G(756), G(60), "CAN_VISO", "CAN_GND", fp=C1206)
yt_ = G(125)
c.lab("CANH", (G(590), yt_), 180)
t1 = Rh(c, "60R4", G(590) + 8.89, yt_, "CANH", "CAN_TERM", fp=R0805)
t2 = Rh(c, "60R4", G(590) + 31.75, yt_, "CAN_TERM", "CAN_TJ", fp=R0805)
jp = c.put("Jumper:Jumper_2_Open", "JP", "CAN termination", G(590) + 53.34, yt_, 0, {1: "CAN_TJ", 2: "CANL"}, fp="")
c.wire((G(590), yt_), t1.p(1))
c.wire(t1.p(2), t2.p(1), label="CAN_TERM", lab_frac=0.0)
c.wire(t2.p(2), jp.p(1), label="CAN_TJ", lab_frac=0.0)
c.wire(jp.p(2), (G(590) + 66.04, yt_))
c.lab("CANL", (G(590) + 66.04, yt_), 0)
xm = G(590) + 20.32
ct = Cv(c, "4.7n", xm, yt_ + 7.62, "CAN_TERM", "CAN_GND", text="right")
c.wire((xm, yt_), ct.p(1))
c.pwr("CAN_GND", ct.p(2), "gnd")
for k, net in enumerate(("CANH", "CANL")):
    two(c, "Device:D_TVS", "D", "TVS 24 V", G(700 + k * 22), yt_ + 12.7, net, "CAN_GND", fp="Diode_SMD:D_SOD-323", text="right") if False else None
    tv_ = c.put("Device:D_TVS", "D", "TVS 24 V", G(700 + k * 24), yt_ + 12.7, 270, {1: net, 2: "CAN_GND"}, fp="Diode_SMD:D_SOD-323", text="right")
    c.wire(tv_.p(1), (tv_.p(1)[0], yt_ + 5.08))
    c.lab(net, (tv_.p(1)[0], yt_ + 5.08), 90)
    c.pwr("CAN_GND", tv_.p(2), "gnd")
jc = c.put("Connector_Generic:Conn_01x04", "J", "CAN", G(790), G(90), 180, {1: "CANH", 2: "CANL", 3: "CAN_GND", 4: "PE"}, fp="", text="above")
for pin, net in ((1, "CANH"), (2, "CANL"), (3, "CAN_GND"), (4, "PE")):
    c.end(jc, pin, net, 7.62, kind="label")

# ------------------------------------------------------------------ EtherCAT (two ports)
c.heading("EtherCAT: on-chip slave controller, two MII PHYs (in power-down whenever EtherCAT is not used)", 860, 185)
for k in (0, 1):
    yk = G(270 + k * 190)
    phy = {"TX_CLK": f"EC{k}_TX_CLK", "TX_EN": f"EC{k}_TX_ENA", "TXD_0": f"EC{k}_TX_D0", "TXD_1": f"EC{k}_TX_D1", "TXD_2": f"EC{k}_TX_D2", "TXD_3/SNI_MODE": f"EC{k}_TX_D3",
           "RX_CLK": f"EC{k}_RX_CLK", "RX_DV/MII_MODE": f"EC{k}_RX_DV", "RX_ER/MDIX_EN": f"EC{k}_RX_ERR", "RXD_0/PHY_AD1": f"EC{k}_RX_D0", "RXD_1/PHY_AD2": f"EC{k}_RX_D1",
           "RXD_2/PHY_AD3": f"EC{k}_RX_D2", "RXD_3/PHY_AD4": f"EC{k}_RX_D3", "MDIO": "EC_MDIO", "MDC": "EC_MDC", "~{RESET}": "EC_PHY_RST_N", "X1": "EC_PHY_CLK",
           "AN0/LED_LINK": f"EC{k}_LINK", "PWR_DOWN/INT": "EC_PHY_PD_N", "TD+": f"EC{k}_TXP", "TD-": f"EC{k}_TXN", "RD+": f"EC{k}_RXP", "RD-": f"EC{k}_RXN",
           "AVDD33": "+3V3_ETH", "IOVDD33": "+3V3_ETH", "AGND": "DGND", "DGND": "DGND", "IOGND": "DGND", "PFBIN1": f"EC{k}_PFB", "PFBIN2": f"EC{k}_PFB", "PFBOUT": f"EC{k}_PFB",
           "RBIAS": f"EC{k}_RBIAS"}
    up = c.put("Interface_Ethernet:DP83848C", "U", "DP83848C (candidate PHY)", G(930), yk, 0, phy, mpn="DP83848CVV", mfr="Texas Instruments",
               verify="candidate MII PHY; confirm against the EtherCAT PHY selection guide (DP83822 is the usual choice); address and mode strap resistors not drawn", show_value=False,
               text_at=(30.48, -45.72))
    c.fanout(up, phy, 7.62, label_rails=True)
    jr = c.put("Connector:RJ45_Hanrun_HR911105A_Horizontal", "J", f"EtherCAT {'IN' if k == 0 else 'OUT'} (RJ45 with magnetics)", G(1100), yk, 180,
               {"TD+": f"EC{k}_TXP", "TD-": f"EC{k}_TXN", "RD+": f"EC{k}_RXP", "RD-": f"EC{k}_RXN", "TCT": "+3V3_ETH", "RCT": "+3V3_ETH", "SH": "PE"},
               mpn="HR911105A", mfr="HanRun", verify="library symbol; LED pins unconnected", text="above", show_value=False)
    for name, net in (("TD+", f"EC{k}_TXP"), ("TD-", f"EC{k}_TXN"), ("RD+", f"EC{k}_RXP"), ("RD-", f"EC{k}_RXN"), ("TCT", "+3V3_ETH"), ("RCT", "+3V3_ETH"), ("SH", "PE")):
        c.end(jr, name, net, 7.62, kind="label")
    yp_ = yk + G(85)
    for j, net in enumerate((f"EC{k}_TXP", f"EC{k}_TXN", f"EC{k}_RXP", f"EC{k}_RXN")):
        two(c, "Device:R", "R", "49R9 1%", G(870 + j * 20), yp_, "+3V3_ETH", net, fp=R0603, text="right")
    two(c, "Device:R", "R", "4k87 1%", G(955), yp_, f"EC{k}_RBIAS", "DGND", fp=R0603, text="right")
    two(c, "Device:C", "C", "10u", G(980), yp_, f"EC{k}_PFB", "DGND", fp=C1206, text="right")
    two(c, "Device:C", "C", "100n", G(1000), yp_, f"EC{k}_PFB", "DGND", fp=C0603, text="right")
    for j in range(3):
        decouple(c, "100n", G(1025 + j * 16), yp_, "+3V3_ETH", "DGND")
yb_ = G(650)
fb = c.put("Device:FerriteBead", "FB", "600R@100MHz", G(875), yb_, 90, {1: "+3V3", 2: "+3V3_ETH"}, fp="Inductor_SMD:L_0805_2012Metric")
c.wire(fb.p(1), (fb.p(1)[0] - 5.08, yb_))
c.term("+3V3", (fb.p(1)[0] - 5.08, yb_), 180)
c.wire(fb.p(2), (fb.p(2)[0] + 5.08, yb_))
c.term("+3V3_ETH", (fb.p(2)[0] + 5.08, yb_), 0, kind="label")
decouple(c, "10u", G(905), yb_ + 2.54, "+3V3_ETH", "DGND", fp=C1206)
ee2 = c.put("Memory_EEPROM:24LC256", "U", "24LC256 (EtherCAT configuration)", G(960), yb_ + 20, 0,
            {"A0": "DGND", "A1": "DGND", "A2": "DGND", "GND": "DGND", "SDA": "EC_SDA", "SCL": "EC_SCL", "WP": "DGND", "VCC": "+3V3"},
            fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", mpn="24LC256-I/SN", mfr="Microchip", verify=CAND + "; size per the EtherCAT slave information file", show_value=False)
for name, net in (("A0", "DGND"), ("A1", "DGND"), ("A2", "DGND"), ("GND", "DGND"), ("SDA", "EC_SDA"), ("SCL", "EC_SCL"), ("WP", "DGND"), ("VCC", "+3V3")):
    c.end(ee2, name, net, 5.08)
for j, (net, rail, val) in enumerate((("EC_SDA", "+3V3", "2k2"), ("EC_SCL", "+3V3", "2k2"), ("EC_PHY_PD_N", "DGND", "10k"), ("EC_PHY_RST_N", "DGND", "10k"), ("EC0_LINK", "+3V3", "10k"), ("EC1_LINK", "+3V3", "10k"))):
    pull(c, G(1030 + j * 30), yb_ + 20, net, rail, val)
for j, n in enumerate(("ECRUN", "ECERR", "ECL0", "ECL1")):
    led(c, G(870 + (j % 2) * 60), yb_ + 55 + (j // 2) * 13, f"LED_{n}", n)

# ------------------------------------------------------------------ memory, clock, status, fans, service
c.heading("Memory, real-time clock", 560, 465)
ee = c.put("Memory_EEPROM:24LC256", "U", "24LC256", G(600), G(505), 0, {"A0": "DGND", "A1": "DGND", "A2": "DGND", "GND": "DGND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "WP": "DGND", "VCC": "+3V3"},
           fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", mpn="24LC256-I/SN", mfr="Microchip", verify=CAND, show_value=False)
for name, net in (("A0", "DGND"), ("A1", "DGND"), ("A2", "DGND"), ("GND", "DGND"), ("SDA", "I2C_SDA"), ("SCL", "I2C_SCL"), ("WP", "DGND"), ("VCC", "+3V3")):
    c.end(ee, name, net, 5.08)
rt_ = c.put("Timer_RTC:PCF8563T", "U", "PCF8563T", G(690), G(505), 0, {"OSCI": "RTC_XI", "OSCO": "RTC_XO", "VSS": "DGND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "VDD": "+3V3"},
            verify="candidate RTC (RV-3028 was the first choice; not in the KiCad library)")
for name, net in (("OSCI", "RTC_XI"), ("OSCO", "RTC_XO"), ("VSS", "DGND"), ("SDA", "I2C_SDA"), ("SCL", "I2C_SCL"), ("VDD", "+3V3")):
    c.end(rt_, name, net, 5.08)
yr_ = G(545)
c.lab("RTC_XI", (G(672), yr_), 180)
yr2 = c.put("Device:Crystal", "Y", "32.768 kHz", G(690), yr_, 0, {1: "RTC_XI", 2: "RTC_XO"}, fp="")
c.wire((G(672), yr_), yr2.p(1))
c.wire(yr2.p(2), (G(708), yr_))
c.lab("RTC_XO", (G(708), yr_), 0)
decouple(c, "100n", G(750), G(505), "+3V3", "DGND")

c.heading("Crowbar status (isolated, on the power board), fans, indicators, service connectors", 560, 590)
kigen.CUR_BOARD = "MAIN"                # optocouplers bridge the isolation barrier on the power board
for k, ab in enumerate("AB"):
    oc = c.put("Isolator:TLP291", "U", "TLP291", G(600 + k * 80), G(620), 0, {1: f"CB{ab}_MON_A", 2: f"CB{ab}_MON_K", 3: "DGND", 4: f"CROWBAR_{ab}_OK"}, mpn="TLP291", mfr="Toshiba",
               verify="pin roles assumed 1=anode 2=cathode 3=emitter 4=collector - VERIFY", show_value=False)
    for pin, net in ((1, f"CB{ab}_MON_A"), (2, f"CB{ab}_MON_K"), (3, "DGND"), (4, f"CROWBAR_{ab}_OK")):
        c.end(oc, pin, net, 5.08)
kigen.CUR_BOARD = "CARD"
xq_, yq_ = G(600), G(690)
qf_ = c.put("Transistor_FET:BSS138", "Q", "BSS138", xq_, yq_, 0, {1: "FAN_GATE", 2: "DGND", 3: "FAN_NEG"}, text="right")
rg_ = Rh(c, "100R", xq_ - 22.86, yq_, "FAN_PWM", "FAN_GATE")
c.lab("FAN_PWM", (xq_ - 35.56, yq_), 180)
c.wire((xq_ - 35.56, yq_), rg_.p(1))
c.wire(rg_.p(2), qf_.p("G"), label="FAN_GATE", lab_frac=0.1)
rpd_ = Rv(c, "10k", xq_ - 12.7, yq_ + 10.16, "FAN_GATE", "DGND", text="left")
c.wire((xq_ - 12.7, yq_), rpd_.p(1))
c.pwr("DGND", rpd_.p(2), "gnd")
c.end(qf_, "S", "DGND", 5.08)
c.end(qf_, "D", "FAN_NEG", 5.08)
for k in range(2):
    jf = c.put("Connector_Generic:Conn_01x04", "J", "FAN 12 V", G(680 + k * 50), yq_, 180, {1: "FAN_NEG", 2: "+12V", 3: "FAN_TACH", 4: "FAN_PWM"}, fp="", text="above")
    for pin, net in ((1, "FAN_NEG"), (2, "+12V"), (3, "FAN_TACH"), (4, "FAN_PWM")):
        c.end(jf, pin, net, 7.62, kind="label")
for k, n in enumerate(("RUN", "FAULT", "COMM")):
    led(c, G(600), G(735 + k * 13), f"LED_{n}", n)
yj_ = G(735)
c.lab("RATIO_SEL", (G(700), yj_), 180)
jp2 = c.put("Jumper:Jumper_2_Open", "JP", "RATIO 277/230", G(715), yj_, 0, {1: "RATIO_SEL", 2: "DGND"}, fp="")
c.wire((G(700), yj_), jp2.p(1))
c.wire(jp2.p(2), (G(730), yj_))
c.pwr("DGND", (G(730), yj_), "gnd", 90)
jt = c.put("Connector_Generic:Conn_02x07_Odd_Even", "J", "JTAG (XDS 14-pin)", G(1000), G(80), 0,
           {1: "JTAG_TMS", 2: "DGND", 3: "JTAG_TDI", 4: "DGND", 5: "+3V3", 7: "JTAG_TDO", 8: "DGND", 9: "JTAG_TCK", 10: "DGND", 11: "JTAG_TCK", 12: "DGND"},
           fp="", verify="header pin order from memory of the TI 14-pin JTAG header - VERIFY", text="above")
for pin, net in ((1, "JTAG_TMS"), (2, "DGND"), (3, "JTAG_TDI"), (4, "DGND"), (5, "+3V3"), (7, "JTAG_TDO"), (8, "DGND"), (9, "JTAG_TCK"), (10, "DGND"), (11, "JTAG_TCK"), (12, "DGND")):
    c.end(jt, pin, net, 7.62, kind="label")
ju = c.put("Connector_Generic:Conn_01x04", "J", "Service UART (isolated adapter only)", G(1000), G(150), 180, {1: "+3V3", 2: "UART_TX", 3: "UART_RX", 4: "DGND"}, fp="", text="above")
for pin, net in ((1, "+3V3"), (2, "UART_TX"), (3, "UART_RX"), (4, "DGND")):
    c.end(ju, pin, net, 7.62, kind="label")
c.remark("OV_TRIP_N: reserved trip-zone input for a hardware over-voltage signal; pulled up, not yet driven.\nEtherCAT: firmware holds both PHYs in power-down whenever the bus is not in use (each draws a few tenths of a watt).", 25, 600)

# ---- sensing, on the same page
sn = kiwire.Shifted(c, 0, G(790))
OPA = dict(mpn="OPA2376AIDR", mfr="Texas Instruments", verify="candidate op amp (OPA2365 was the first choice; not in the KiCad library)", fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")


def iso_amp(sh, ox, oy, tag, hi, lo, r_series, n_series, out, opref, unit):
    hg, hv1, hv2, ldo = f"{tag}_HG", f"{tag}_HV1", f"{tag}_HV2", f"{tag}_LDO"
    sh.heading(f"{out}: {hi} to {lo}, isolated (on the power board)", ox, oy - 4)
    x, y = ox + 150, oy + 38
    u = sh.put("Isolator_Analog:AMC3330", "U", "AMC3330DWER", x, y, 0,
               {6: f"{tag}_INP", 7: hg, 8: hg, 2: hg, 1: hv1, 3: hv1, 5: hv2, 16: "+3V3A", 12: "+3V3A", 15: "DGND", 9: "DGND", 13: ldo, 11: f"{tag}_OP", 10: f"{tag}_ON"},
               mpn="AMC3330DWER", mfr="Texas Instruments", verify="library symbol; supply-pin wiring from memory - VERIFY against datasheet", show_value=False)
    # divider chain into INP
    yi, yn_ = u.p("INP")[1], u.p("INN")[1]
    xs = x - 30.48
    x0 = xs - 10.16 - n_series * 15.24
    sh.lab(hi, (x0 - 6.35, yi), 180)
    prev = (x0 - 6.35, yi)
    pnet = hi
    for k in range(n_series):
        nxt = f"{tag}_INP" if k == n_series - 1 else f"{tag}_D{k+1}"
        r = Rh(sh, r_series, x0 + 3.81 + k * 15.24, yi, pnet, nxt, fp=R1206)
        sh.wire(prev, r.p(1), **({"label": pnet, "lab_frac": 0.0} if k else {}))
        prev, pnet = r.p(2), nxt
    sh.wire(prev, u.p("INP"), label=f"{tag}_INP", lab_frac=0.55)
    rsh = shunt(sh, "Device:R", "R", "2k0 0.1%", xs, yi, yn_, f"{tag}_INP", hg, fp=R0805, text="left")
    rlo = Rh(sh, "1k", xs - 17.78, yn_, lo, hg, fp=R1206, text="below")
    sh.wire(rlo.p(2), u.p("INN"), label=hg, lab_frac=0.75)
    sh.lab(lo, (xs - 29.21, yn_), 180)
    sh.wire((xs - 29.21, yn_), rlo.p(1))
    hgp = u.p("HGND")
    sh.wire(hgp, (hgp[0], hgp[1] + 5.08), (xs, hgp[1] + 5.08), (xs, yn_))
    sh.end(u, "DCDC_HGND", hg, 5.08, kind="local")
    sh.end(u, "DCDC_OUT", hv1, 5.08, kind="local")
    sh.end(u, "HLDO_IN", hv1, 5.08, kind="local")
    sh.end(u, "HLDO_OUT", hv2, 5.08, kind="local")
    for k, (a, b) in enumerate(((hv1, hg), (hv2, hg))):
        c = Cv(sh, "100n", x - 55.88 + k * 15.24, y - 15.24, a, b, text="right")
        sh.wire(c.p(1), (c.p(1)[0], y - 21.59))
        sh.lab(a, (c.p(1)[0], y - 21.59), 90, local=True)
        sh.wire(c.p(2), (c.p(2)[0], y - 8.89))
        sh.lab(b, (c.p(2)[0], y - 8.89), 270, local=True)
    # low side supplies
    sh.end(u, "VDD", "+3V3A", 3.81)
    sh.end(u, "DCDC_IN", "+3V3A", 7.62, kind="label")
    sh.end(u, "DCDC_GND", "DGND", 5.08)
    sh.end(u, "GND", "DGND", 3.81)
    sh.end(u, "LDO_OUT", ldo, 5.08, kind="local")
    decouple(sh, "100n", x + 43.18, y - 19.05, ldo, "DGND", text="right")
    decouple(sh, "1u", x + 58.42, y - 19.05, "+3V3A", "DGND", text="right")
    # difference stage
    yp, ym = u.p("OUTP")[1], u.p("OUTN")[1]
    rp_ = Rh(sh, "10k 0.1%", x + 30.48, yp, f"{tag}_OP", f"{tag}_P")
    rm_ = Rh(sh, "10k 0.1%", x + 30.48, ym, f"{tag}_ON", f"{tag}_M", text="below")
    sh.wire(u.p("OUTP"), rp_.p(1), label=f"{tag}_OP", lab_frac=0.1)
    sh.wire(u.p("OUTN"), rm_.p(1), label=f"{tag}_ON", lab_frac=0.1)
    xn = x + 40.64
    oxp = x + 60.96
    pins = ({3: f"{tag}_P", 2: f"{tag}_M", 1: out} if unit == 1 else {5: f"{tag}_P", 6: f"{tag}_M", 7: out})
    op = sh.put("Amplifier_Operational:OPA2376xxD", "U", "OPA2376", oxp, yp + 2.54, 0, pins, unit=unit, ref=opref, text="above", **OPA)
    pp, pm, po = (op.p(3), op.p(2), op.p(1)) if unit == 1 else (op.p(5), op.p(6), op.p(7))
    sh.wire(rp_.p(2), pp, label=f"{tag}_P", lab_frac=0.45)
    rv = Rv(sh, "10k 0.1%", xn, yp - 8.89, "VMID", f"{tag}_P", text="left")
    sh.wire((xn, yp), rv.p(2))
    sh.wire(rv.p(1), (xn, yp - 17.78))
    sh.lab("VMID", (xn, yp - 17.78), 90)
    sh.wire(rm_.p(2), (oxp - 12.7, ym), (oxp - 12.7, pm[1]), pm, label=f"{tag}_M", lab_frac=0.3)
    shunt(sh, "Device:C", "C", "1n", xn + 5.08, yp, ym, f"{tag}_P", f"{tag}_M", fp=C0603, text="right")
    yf = ym + 10.16
    rf = Rh(sh, "10k 0.1%", oxp, yf, f"{tag}_M", out, text="below")
    sh.wire((xn, ym), (xn, yf), rf.p(1))
    xo = oxp + 15.24
    sh.wire(rf.p(2), (xo, yf), (xo, po[1]))
    sh.wire(po, (xo + 7.62, po[1]))
    sh.lab(out, (xo + 7.62, po[1]), 0)
    return op.ref


kigen.CUR_BOARD = "MAIN"                # isolation amplifiers and their dividers are on the power board, beside the card connector
chans = [("VSH", "VHV", "N", "499k", 4, "V_HV"), ("VSL", "VLV", "N", "220k", 4, "V_LV"), ("VSD", "DCP", "DCN", "499k", 6, "V_DC"), ("VSN", "N", "PE", "1M", 2, "V_NDET")]
opref = None
for k, ch in enumerate(chans):
    if k % 2 == 0:
        opref = None
    opref = iso_amp(sn, 25 + (k % 2) * 400, 35 + (k // 2) * 105, *ch, opref, 1 + k % 2)
    if k % 2 == 1:
        pw = sn.put("Amplifier_Operational:OPA2376xxD", "U", "OPA2376", 420, 85 + (k // 2) * 105, 0, {4: "DGND", 8: "+3V3A"}, unit=3, ref=opref, text="right", **OPA)
        sn.end(pw, 8, "+3V3A", 3.81)
        sn.end(pw, 4, "DGND", 3.81)
        decouple(sn, "100n", 440, 85 + (k // 2) * 105, "+3V3A", "DGND", text="right")
kigen.CUR_BOARD = "CARD"
sn.heading("Magnetics and ambient temperature (NTC dividers)", 25, 255)
for k, n in enumerate(("T_L1", "T_L4", "T_AMB")):
    x = 50 + k * 60
    x = round(x / 2.54) * 2.54
    rt = Rv(sn, "10k 1%", x, 281.94, "+3V3A", n)
    nt = sn.put("Device:Thermistor_NTC", "RT", "10k NTC", x, 304.8, 0, {1: n, 2: "DGND"}, fp="", mpn="NXFT15XH103FA2B", mfr="Murata", verify=CAND, text="left")
    sn.pwr("+3V3A", rt.p(1), "up")
    sn.wire(rt.p(2), nt.p(1))
    sn.pwr("DGND", nt.p(2), "gnd")
    cf = Cv(sn, "100n", x + 15.24, 304.8, n, "DGND")
    sn.wire((x, 293.37), (x + 15.24, 293.37), cf.p(1))
    sn.pwr("DGND", cf.p(2), "gnd")
    sn.wire((x + 15.24, 293.37), (x + 25.4, 293.37))
    sn.lab(n, (x + 25.4, 293.37), 0)


# =====================================================================================
# 04  Auxiliary power and protection
# =====================================================================================
kigen.CUR_BOARD = "MAIN"
ap = sheet("04_aux_protection", "Auxiliary power, rails and protection hardware", "A1")
ax = ap
ax.heading("Three-input rectifier: the supply starts from whichever port is live", 25, 35)
YP, YM = 60.96, 137.16
ins = (("VHV", 81.28, "AUX_H"), ("VLV", 99.06, "AUX_L"), ("N", 116.84, "N"))
for k, (src, yy, net) in enumerate(ins):
    xcol = 106.68 + k * 20.32
    ax.lab(src, (35.56, yy), 180)
    if src != "N":
        fz = ax.put("Device:Fuse", "F", "1 A 600 V", 55.88, yy, 90, {1: src, 2: net}, fp="", mpn="KLKD001", mfr="Littelfuse", verify=CAND)
        ax.wire((35.56, yy), fz.p(1))
        ax.wire(fz.p(2), (xcol, yy), label=net, lab_frac=0.2)
    else:
        ax.wire((35.56, yy), (xcol, yy))
    dt = ax.put("Diode:1N5408", "D", "1N5408", xcol, 71.12, 270, {1: "AUX_P", 2: net}, fp="Diode_THT:D_DO-201AD_P15.24mm_Horizontal", text="right")
    db = ax.put("Diode:1N5408", "D", "1N5408", xcol, 127.0, 270, {1: net, 2: "AUX_M"}, fp="Diode_THT:D_DO-201AD_P15.24mm_Horizontal", text="right")
    ax.wire((xcol, YP), dt.p(1))
    ax.wire(dt.p(2), (xcol, yy), db.p(1))
    ax.wire(db.p(2), (xcol, YM))
ps1 = ax.put("Converter_ACDC:IRM-20-12", "PS", "IRM-20-12", 203.2, 99.06, 0, {"AC/L": "AUX_P", "AC/N": "AUX_M", "+Vo": "+12V", "-Vo": "DGND"},
             mpn="IRM-20-12", mfr="Mean Well", verify="library symbol; fed with rectified DC - confirm DC input range and no-load loss", show_value=False)
ax.wire((106.68, YP), (185.42, YP), (185.42, ps1.p("AC/L")[1]), ps1.p("AC/L"), label="AUX_P", lab_frac=0.6)
ax.wire((106.68, YM), (185.42, YM), (185.42, ps1.p("AC/N")[1]), ps1.p("AC/N"), label="AUX_M", lab_frac=0.6)
shunt(ax, "Device:Varistor", "RV", "320 Vac", 170.18, YP, YM, "AUX_P", "AUX_M", fp="", mpn="V320LA20AP", mfr="Littelfuse", verify=CAND, text="right")
yo, yg = ps1.p("+Vo")[1], ps1.p("-Vo")[1]
ax.wire(ps1.p("+Vo"), (264.16, yo), label="+12V", lab_frac=0.1)
ax.wire((228.6, yo), (228.6, yo - 5.08))
ax.pwr("+12V", (228.6, yo - 5.08), "up")
cb_ = ax.put("Device:C_Polarized", "C", "470u 25V", 241.3, yo + 12.7, 0, {1: "+12V", 2: "DGND"}, fp="", text="right")
tv = ax.put("Device:D_TVS", "D", "SMBJ15A", 264.16, yo + 12.7, 270, {1: "+12V", 2: "DGND"}, fp="Diode_SMD:D_SMB", text="right")
ax.wire((241.3, yo), cb_.p(1))
ax.wire((264.16, yo), tv.p(1))
YG = yo + 25.4
ax.wire(cb_.p(2), (241.3, YG))
ax.wire(tv.p(2), (264.16, YG))
ax.wire(ps1.p("-Vo"), (223.52, yg), (223.52, YG), (279.4, YG))
ax.pwr("DGND", (223.52, YG), "gnd")
rbond = Rh(ax, "0R bond", 289.56, YG, "DGND", "PE", fp=R0805)
ax.wire((279.4, YG), rbond.p(1))
ax.wire(rbond.p(2), (299.72, YG))
ax.pwr("PE", (299.72, YG), "gnd", 90)
ax.remark("Reinforced isolation: PS1 (line to SELV) and PS2-PS8 (SELV to each gate-drive domain).", 25, 155)

kigen.CUR_BOARD = "CARD"
ax.heading("Isolated gate-drive supplies: +18 V / -2.5 V, 2 W each, one per switching source node (on the plug-in card)", 25, 185)
for k, (sup, what) in enumerate((("SA", "Q1A, Q2A"), ("PA", "Q3A, Q4A"), ("SB", "Q1B, Q2B"), ("PB", "Q3B, Q4B"), ("C", "QA"), ("D", "QC"), ("E", "QB, QD"))):
    x, y = 66.04 + k * 109.22, 215.9
    m = ax.put("Converter_DCDC:MGJ2D121505SC", "PS", "MGJ2D121802SC", x, y, 0, {1: "+12V", 2: "DGND", 7: f"VDD_{sup}", 6: f"COM_{sup}", 5: f"VEE_{sup}"},
               mpn="MGJ2D121802SC", mfr="Murata", verify=f"symbol of MGJ2D121505SC (same case assumed); +18 V / -2.5 V version, part number and regulation to be checked; supplies drivers of {what}", show_value=False)
    ax.remark(f"drivers of {what}", x - 12, y + 18)
    xi = x - 27.94
    ax.wire(m.p(1), (xi, m.p(1)[1]), (xi, m.p(1)[1] - 5.08))
    ax.pwr("+12V", (xi, m.p(1)[1] - 5.08), "up")
    ax.wire(m.p(2), (xi, m.p(2)[1]), (xi, m.p(2)[1] + 5.08))
    ax.pwr("DGND", (xi, m.p(2)[1] + 5.08), "gnd")
    shunt(ax, "Device:C", "C", "4.7u 25V", x - 20.32, m.p(1)[1], m.p(2)[1], "+12V", "DGND", fp=C1206, text="left")
    xo_ = x + 40.64
    for pin, net in ((7, f"VDD_{sup}"), (5, f"VEE_{sup}")):
        ax.wire(m.p(pin), (xo_, m.p(pin)[1]))
        ax.lab(net, (xo_, m.p(pin)[1]), 0)
    ax.wire(m.p(6), (xo_, m.p(6)[1]))
    ax.pwr(f"COM_{sup}", (xo_, m.p(6)[1]), "gnd", 90)
    shunt(ax, "Device:C", "C", "4.7u 35V", x + 22.86, m.p(7)[1], m.p(6)[1], f"VDD_{sup}", f"COM_{sup}", fp=C1206, text="right")
    shunt(ax, "Device:C", "C", "4.7u 25V", x + 33.02, m.p(6)[1], m.p(5)[1], f"COM_{sup}", f"VEE_{sup}", fp=C1206, text="right")

ax.heading("Logic rails (on the plug-in card)", 25, 275)
for k, (rail, rtop, rbot, sw) in enumerate((("+5V", "100k 1%", "13k3 1%", "A"), ("+3V3", "100k 1%", "22k1 1%", "B"))):
    x, y = 91.44 + k * 215.9, 325.12
    u = ax.put("Regulator_Switching:TPS54202DDC", "U", "TPS54202", x, y, 0, {"GND": "DGND", "SW": f"SW_{sw}", "VIN": "+12V", "FB": f"FB_{sw}", "EN": f"EN_{sw}", "BOOT": f"BOOT_{sw}"},
               mpn="TPS54202DDCR", mfr="Texas Instruments", verify="library symbol; feedback divider assumes 0.596 V reference - VERIFY")
    yv, ye = u.p("VIN")[1], u.p("EN")[1]
    xi = x - 38.1
    ax.wire(u.p("VIN"), (xi, yv), (xi, yv - 5.08))
    ax.pwr("+12V", (xi, yv - 5.08), "up")
    ci = Cv(ax, "10u 25V", xi, yv + 10.16, "+12V", "DGND", fp=C1206, text="left")
    ax.wire((xi, yv), ci.p(1))
    ax.pwr("DGND", ci.p(2), "gnd")
    ren = Rh(ax, "100k", x - 24.13, ye + 7.62, "+12V", f"EN_{sw}", text="below")
    ax.wire((x - 30.48, yv), (x - 30.48, ye + 7.62), ren.p(1))
    ax.wire(ren.p(2), (x - 15.24, ye + 7.62), (x - 15.24, ye), u.p("EN"), label=f"EN_{sw}", lab_seg=2)
    ax.end(u, "GND", "DGND", 3.81)
    ysw, yb, yfb = u.p("SW")[1], u.p("BOOT")[1], u.p("FB")[1]
    cbt = Ch(ax, "100n", x + 22.86, yb - 7.62, f"BOOT_{sw}", f"SW_{sw}")
    ax.wire(u.p("BOOT"), (x + 15.24, yb), (x + 15.24, yb - 7.62), cbt.p(1), label=f"BOOT_{sw}", lab_seg=2, lab_frac=0.0)
    lo = ax.put("Device:L", "L", "10 uH 3 A", x + 43.18, ysw, 90, {1: f"SW_{sw}", 2: rail}, fp="")
    ax.wire(u.p("SW"), lo.p(1), label=f"SW_{sw}", lab_frac=0.3)
    ax.wire(cbt.p(2), (x + 33.02, yb - 7.62), (x + 33.02, ysw))
    xo_ = x + 58.42
    ax.wire(lo.p(2), (xo_ + 30.48, ysw))
    ax.wire((xo_ + 30.48, ysw), (xo_ + 30.48, ysw - 5.08))
    ax.pwr(rail, (xo_ + 30.48, ysw - 5.08), "up")
    r1_ = Rv(ax, rtop, xo_, ysw + 10.16, rail, f"FB_{sw}")
    r2_ = Rv(ax, rbot, xo_, ysw + 27.94, f"FB_{sw}", "DGND")
    ax.wire((xo_, ysw), r1_.p(1))
    ax.wire(r1_.p(2), r2_.p(1))
    ax.pwr("DGND", r2_.p(2), "gnd")
    yfbn = ysw + 19.05
    ax.wire((xo_, yfbn), (x + 17.78, yfbn), (x + 17.78, yfb), u.p("FB"), label=f"FB_{sw}", lab_frac=0.4)
    for j in range(2):
        co = Cv(ax, "22u", xo_ + 12.7 + j * 12.7, ysw + 10.16, rail, "DGND", fp=C1206)
        ax.wire((co.p(1)[0], ysw), co.p(1))
        ax.pwr("DGND", co.p(2), "gnd")
ld = ax.put("Regulator_Linear:LP5907MFX-3.3", "U", "LP5907-3.3", 530.86, 325.12, 0, {"IN": "+5V", "GND": "DGND", "EN": "+5V", "OUT": "+3V3A"}, verify="candidate LDO for the analog rail")
xi = 510.54
ax.wire(ld.p("IN"), (xi, ld.p("IN")[1]), (xi, ld.p("IN")[1] - 5.08))
ax.pwr("+5V", (xi, ld.p("IN")[1] - 5.08), "up")
ax.wire(ld.p("EN"), (518.16, ld.p("EN")[1]), (518.16, ld.p("IN")[1]))
ci = Cv(ax, "1u", xi, ld.p("IN")[1] + 10.16, "+5V", "DGND", text="left")
ax.wire((xi, ld.p("IN")[1]), ci.p(1))
ax.pwr("DGND", ci.p(2), "gnd")
ax.end(ld, "GND", "DGND", 3.81)
xo_ = 553.72
ax.wire(ld.p("OUT"), (xo_, ld.p("OUT")[1]), (xo_, ld.p("OUT")[1] - 5.08))
ax.pwr("+3V3A", (xo_, ld.p("OUT")[1] - 5.08), "up")
co = Cv(ax, "1u", xo_, ld.p("OUT")[1] + 10.16, "+3V3A", "DGND")
ax.wire((xo_, ld.p("OUT")[1]), co.p(1))
ax.pwr("DGND", co.p(2), "gnd")

kigen.CUR_BOARD = "MAIN"
pr = kiwire.Shifted(ap, 0, G(400))
pr.heading("PROTECTION HARDWARE ON THE 120 V PORT - unvalidated first-pass circuits", 25, 22, 2.6)
SCR = dict(fp="Package_TO_SOT_THT:TO-247-3_Vertical", mpn="VS-70TPS12PBF", mfr="Vishay", verify=CAND + "; pin order K-A-G assumed - VERIFY")
YT, YN = 76.2, 195.58
pr.lab("VLV", (25.4, YT), 180)
pr.lab("N", (25.4, YN), 180)
pr.wire((25.4, YT), (760.0 - 0.48, YT), label="VLV", lab_frac=0.02)
pr.wire((25.4, YN), (760.0 - 0.48, YN), label="N", lab_frac=0.02)


def scr_pair(x, g1, g2):
    """Antiparallel SCRs between the two rails.  Returns gate pin points."""
    a = pr.put("Device:Q_SCR_KAG", "TH", "70 A 1200 V", x, 135.89, 0, {"A": "VLV", "K": "N", "G": g1}, text="left", **SCR)
    b = pr.put("Device:Q_SCR_KAG", "TH", "70 A 1200 V", x + 35.56, 135.89, 180, {"A": "N", "K": "VLV", "G": g2}, text="right", **SCR)
    pr.wire((x, YT), a.p("A"))
    pr.wire(a.p("K"), (x, YN))
    pr.wire((x + 35.56, YT), b.p("K"))
    pr.wire(b.p("A"), (x + 35.56, YN))
    return a.p("G"), b.p("G")


def gate_net(tr, sec_hi, sec_lo, gpt, gnet, snet, kref_y, kx, left):
    """Secondary winding -> series diode -> gate, with 100R gate-cathode; return winding end to the SCR cathode rail."""
    xg = gpt[0]
    yy = tr.p(sec_hi)[1]
    xd = tr.p(sec_hi)[0] + 12.7
    d = pr.put("Device:D", "D", "1N4007", xd, yy, 180, {2: snet, 1: gnet}, fp="Diode_SMD:D_SMA")
    pr.wire(tr.p(sec_hi), d.p(2), label=snet, lab_frac=0.1)
    return d


pr.heading("Crowbar A: passive SIDAC trip", 25, 40)
g1, g2 = scr_pair(205.74, "G_TH1", "G_TH2")
sd1 = pr.put("Device:DIAC", "D", "SIDAC 110 V", 53.34, 104.14, 180, {2: "VLV", 1: "TA_1"}, fp="", mpn="K1100G", mfr="Littelfuse", verify=CAND + "; symbol is a DIAC")
sd2 = pr.put("Device:DIAC", "D", "SIDAC 110 V", 73.66, 104.14, 180, {2: "TA_1", 1: "TA_2"}, fp="", mpn="K1100G", mfr="Littelfuse", verify=CAND + "; symbol is a DIAC")
rta = Rh(pr, "47R 5W", 93.98, 104.14, "TA_2", "TA_P", fp="")
ta = pr.put("Device:Transformer_1P_2S", "T", "pulse 1:1:1 reinforced", 127.0, 109.22, 0, {"AA": "TA_P", "AB": "N", "SA": "TA_S1", "SB": "N", "SC": "TA_S2", "SD": "VLV"}, fp="", verify="custom part", text="below")
pr.wire((40.64, YT), (40.64, 104.14), sd1.p(2))
pr.wire(sd1.p(1), sd2.p(2), label="TA_1", lab_frac=0.0)
pr.wire(sd2.p(1), rta.p(1), label="TA_2", lab_frac=0.0)
pr.wire(rta.p(2), ta.p("AA"), label="TA_P", lab_frac=0.2)
pr.wire(ta.p("AB"), (111.76, ta.p("AB")[1]), (111.76, YN))


def secondaries(tr, tag, ga, gb, n1, n2, s1, s2, xa):
    """Winding SA-SB drives the SCR whose cathode is N; winding SC-SD drives the SCR whose cathode is VLV."""
    ysa, ysb, ysc, ysd = (tr.p(k)[1] for k in ("SA", "SB", "SC", "SD"))
    xs = tr.p("SA")[0]
    d1 = pr.put("Device:D", "D", "1N4007", xs + 15.24, ysa, 180, {2: s1, 1: n1}, fp="Diode_SMD:D_SMA")
    pr.wire(tr.p("SA"), d1.p(2), label=s1, lab_frac=0.1)
    xr_ = xs + 30.48
    ra = Rv(pr, "100R", xr_, ysa + 11.43, n1, "N", fp=R0805, text="right")
    pr.wire(d1.p(1), (xr_, ysa), ra.p(1))
    pr.wire(ra.p(2), (xr_, YN))
    pr.wire((xr_, ysa), (xa - 12.7, ysa), (xa - 12.7, ga[1]), ga, label=n1, lab_frac=0.3)
    pr.wire(tr.p("SB"), (xs + 5.08, ysb), (xs + 5.08, YN))
    y2 = 86.36
    d2 = pr.put("Device:D", "D", "1N4007", xs + 20.32, y2, 180, {2: s2, 1: n2}, fp="Diode_SMD:D_SMA")
    pr.wire(tr.p("SC"), (xs + 7.62, ysc), (xs + 7.62, y2), d2.p(2), label=s2, lab_seg=2, lab_frac=0.0)
    xg2 = gb[0] + 12.7
    rb_ = Rv(pr, "100R", xg2, 111.76, "VLV", n2, fp=R0805, text="right")
    pr.wire((xg2, YT), (xg2 + 6.35, YT + 5.08), vfirst=True)
    pr.wire((xg2 + 6.35, YT + 5.08), (xg2 + 6.35, 104.14), (xg2, 104.14), rb_.p(1))
    pr.wire(d2.p(1), (xg2 - 6.35, y2), (xg2 - 6.35, 124.46), (xg2, 124.46))
    pr.wire(rb_.p(2), (xg2, gb[1]), gb, label=n2, lab_seg=0, lab_frac=0.5)
    pr.wire(tr.p("SD"), (xs + 2.54, ysd), (xs + 2.54, 210.82), (xg2 + 12.7, 210.82), (xg2 + 12.7, YT))


# secondaries of trip A
ysa = ta.p("SA")[1]
secondaries(ta, "A", g1, g2, "G_TH1", "G_TH2", "TA_S1", "TA_S2", 205.74)

pr.heading("Crowbar B: self-powered comparator trip", 300, 40)
XB = 300.0
g3, g4 = scr_pair(690.88, "G_TH3", "G_TH4")
# bridge
YBP, YBM = 96.52, 172.72
for k, src_y in enumerate((YT, YN)):
    xcol = 320.04 + k * 17.78
    src = "VLV" if k == 0 else "N"
    dt = pr.put("Device:D", "D", "1N4007", xcol, 110.49, 270, {1: "TB_P", 2: src}, fp="Diode_SMD:D_SMA", text="right")
    db = pr.put("Device:D", "D", "1N4007", xcol, 158.75, 270, {1: src, 2: "TB_M"}, fp="Diode_SMD:D_SMA", text="right")
    pr.wire((xcol, YBP), dt.p(1))
    pr.wire(dt.p(2), db.p(1))
    pr.wire(db.p(2), (xcol, YBM))
    ymid = 134.62
    pr.wire((xcol, ymid), (xcol - 7.62, ymid), (xcol - 7.62, src_y))
pr.wire((320.04, YBP), (421.64, YBP), label="TB_P", lab_frac=0.3)
pr.wire((320.04, YBM), (601.98, YBM), label="TB_M", lab_frac=0.1)
ra1 = Rh(pr, "100k 2W", 434.34, YBP, "TB_P", "TB_R1", fp="")
ra2 = Rh(pr, "100k 2W", 454.66, YBP, "TB_R1", "TB_VR", fp="")
pr.wire((421.64, YBP), ra1.p(1))
pr.wire(ra1.p(2), ra2.p(1), label="TB_R1", lab_frac=0.0)
pr.wire(ra2.p(2), (601.98, YBP), label="TB_VR", lab_frac=0.05)
zr = pr.put("Device:D_Zener", "D", "10 V", 469.9, 134.62, 270, {1: "TB_VR", 2: "TB_M"}, fp="Diode_SMD:D_SOD-123", text="right")
pr.wire((469.9, YBP), zr.p(1))
pr.wire(zr.p(2), (469.9, YBM))
shunt(pr, "Device:C", "C", "10u 25V", 485.14, YBP, YBM, "TB_VR", "TB_M", fp=C1206, text="right")
# sense divider from TB_P
rd1 = Rv(pr, "1M", 360.68, 110.49, "TB_P", "TB_D1", fp=R1206)
rd2 = Rv(pr, "1M", 360.68, 127.0, "TB_D1", "TB_SENSE", fp=R1206)
rd3 = Rv(pr, "23k2 1%", 360.68, 152.4, "TB_SENSE", "TB_M")
pr.wire((360.68, YBP), rd1.p(1))
pr.wire(rd1.p(2), rd2.p(1), label="TB_D1")
pr.wire(rd2.p(2), rd3.p(1))
pr.wire(rd3.p(2), (360.68, YBM))
ysn = 139.7
shunt(pr, "Device:C", "C", "1n", 381.0, ysn, YBM, "TB_SENSE", "TB_M", fp=C0603, text="right")
# reference
rr = Rv(pr, "10k", 505.46, 110.49, "TB_VR", "TB_REF")
tl = pr.put("Reference_Voltage:TL431DBZ", "U", "TL431", 505.46, 152.4, 90, {"K": "TB_REF", "REF": "TB_REF", "A": "TB_M"}, verify="2.495 V reference; threshold about 215 V peak with the divider shown", text="right")
pr.wire((505.46, YBP), rr.p(1))
pr.wire(rr.p(2), tl.p("K"))
pr.wire(tl.p("A"), (505.46, YBM))
yrf = 127.0
pr.wire((505.46, yrf), (497.84, yrf), (497.84, tl.p("REF")[1]), tl.p("REF"))
# comparator
cmp_ = pr.put("Comparator:LMV7219M5", "U", "LMV7219", 538.48, 137.16, 0, {"V+": "TB_VR", "V-": "TB_M", "+": "TB_SENSE", "-": "TB_REF", 1: "TB_OUT"},
               verify="candidate comparator (TLV3011 was the first choice; not in the KiCad library); supply range to be checked against the 10 V rail", text="right")
pr.wire(cmp_.p("V+"), (cmp_.p("V+")[0], YBP))
pr.wire(cmp_.p("V-"), (cmp_.p("V-")[0], YBM))
pr.wire((360.68, ysn), (381.0, ysn))
pr.wire((381.0, ysn), (393.7, ysn), (393.7, 180.34), (523.24, 180.34), (523.24, cmp_.p("+")[1]), cmp_.p("+"), label="TB_SENSE", lab_seg=2, lab_frac=0.5)
pr.wire((505.46, yrf), (518.16, yrf), (518.16, cmp_.p("-")[1]), cmp_.p("-"), label="TB_REF", lab_frac=0.5)
qd = pr.put("Transistor_FET:IRLML2060", "Q", "IRLML2060", 566.42, 137.16, 0, {1: "TB_OUT", 2: "TB_M", 3: "TB_DRV"}, verify=CAND, text="right")
pr.wire(cmp_.p(1), qd.p("G"), label="TB_OUT", lab_frac=0.2)
pr.wire(qd.p("S"), (qd.p("S")[0], YBM))
tb = pr.put("Device:Transformer_1P_2S", "T", "pulse 1:1:1 reinforced", 612.14, 109.22, 0, {"AA": "TB_VR", "AB": "TB_DRV", "SA": "TB_S1", "SB": "N", "SC": "TB_S2", "SD": "VLV"}, fp="", verify="custom part", text="below")
pr.wire((601.98 - 5.08, YBP), (596.9, tb.p("AA")[1]), tb.p("AA"), vfirst=True)
pr.wire(qd.p("D"), (qd.p("D")[0], tb.p("AB")[1]), tb.p("AB"), label="TB_DRV", lab_seg=1, lab_frac=0.3)
pr.wire((596.9, YBP), (601.98, YBP))
secondaries(tb, "B", g3, g4, "G_TH3", "G_TH4", "TB_S1", "TB_S2", 690.88)

pr.heading("Status to the controller (optocoupler LEDs are on the control page)", 25, 230)
ma1 = Rh(pr, "220k 1W", 60.96, 254.0, "VLV", "CBA_R", fp="")
ma2 = Rh(pr, "220k 1W", 81.28, 254.0, "CBA_R", "CBA_MON_A", fp="")
pr.lab("VLV", (48.26, 254.0), 180)
pr.wire((48.26, 254.0), ma1.p(1))
pr.wire(ma1.p(2), ma2.p(1), label="CBA_R", lab_frac=0.0)
pr.wire(ma2.p(2), (104.14, 254.0))
pr.lab("CBA_MON_A", (104.14, 254.0), 0)
dm = pr.put("Device:D", "D", "1N4148W", 93.98, 266.7, 270, {1: "CBA_MON_A", 2: "CBA_MON_K"}, fp="Diode_SMD:D_SOD-123", text="right")
pr.wire((93.98, 254.0), dm.p(1))
rk0 = Rh(pr, "0R", 73.66, 279.4, "N", "CBA_MON_K", fp=R0805, text="below")
pr.wire(dm.p(2), (93.98, 279.4), rk0.p(2))
pr.wire((93.98, 279.4), (104.14, 279.4))
pr.lab("CBA_MON_K", (104.14, 279.4), 0)
pr.lab("N", (60.96, 279.4), 180)
pr.wire((60.96, 279.4), rk0.p(1))
mb1 = Rh(pr, "10k", 200.66, 254.0, "TB_VR", "CBB_MON_A")
pr.lab("TB_VR", (187.96, 254.0), 180)
pr.wire((187.96, 254.0), mb1.p(1))
pr.wire(mb1.p(2), (213.36, 254.0))
pr.lab("CBB_MON_A", (213.36, 254.0), 0)
mb2 = Rh(pr, "0R", 200.66, 279.4, "TB_M", "CBB_MON_K", fp=R0805)
pr.lab("TB_M", (187.96, 279.4), 180)
pr.wire((187.96, 279.4), mb2.p(1))
pr.wire(mb2.p(2), (213.36, 279.4))
pr.lab("CBB_MON_K", (213.36, 279.4), 0)
pr.remark("These two trip circuits are a first-pass capture of the intended behaviour.  They are safety functions: design, simulate and test them before use.\n"
          "Fuse coordination (TH1-TH4 against F1 80 A and F2 150 A let-through energy) has not been calculated.", 25, 310)
