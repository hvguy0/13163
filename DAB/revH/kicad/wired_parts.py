"""Wired layout templates shared by the sheets of build_wired.py."""
import kigen
from kigen import custom_symbol

MEM = "pin numbers from memory - VERIFY against datasheet"
PLACE = "PLACEHOLDER pin numbers - map from datasheet / pin-mux tool"
CAND = "candidate part - verify ratings"
R0603, R0805, R1206, R2512 = ("Resistor_SMD:R_0603_1608Metric", "Resistor_SMD:R_0805_2012Metric",
                              "Resistor_SMD:R_1206_3216Metric", "Resistor_SMD:R_2512_6332Metric")
C0603, C1206 = "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_1206_3216Metric"
FET = dict(mpn="IMZA120R012M2H", mfr="Infineon", verify="symbol is C3M0075120K; datasheet pin order 1 drain, 2 source, 3 Kelvin source, 4 gate matches it - check the lead forming")
DEV = "IMZA120R012M2H"

custom_symbol("UCC21750", "U",
              [(15, "VCC"), (9, "GND"), (10, "IN+"), (11, "IN-"), (12, "RDY"), (13, "~{FLT}"), (14, "~{RST}/EN"), (16, "APWM")],
              [(1, "AIN"), (2, "DESAT"), (4, "OUTH"), (6, "OUTL"), (7, "CLMPI"), (5, "VDD"), (3, "COM"), (8, "VEE")],
              MEM, fp="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", pitch=10.16)


def Rh(sh, value, x, y, a, b, fp=R0603, **kw):
    """Horizontal resistor centred at (x, y): pin 1 left (net a), pin 2 right (net b)."""
    return sh.put("Device:R", "R", value, x, y, 90, {1: a, 2: b}, fp=fp, **kw)


def Rv(sh, value, x, y, a, b, fp=R0603, **kw):
    """Vertical resistor: pin 1 top (net a), pin 2 bottom (net b)."""
    return sh.put("Device:R", "R", value, x, y, 0, {1: a, 2: b}, fp=fp, **kw)


def Cv(sh, value, x, y, a, b, fp=C0603, **kw):
    return sh.put("Device:C", "C", value, x, y, 0, {1: a, 2: b}, fp=fp, **kw)


def Ch(sh, value, x, y, a, b, fp=C0603, **kw):
    return sh.put("Device:C", "C", value, x, y, 90, {1: a, 2: b}, fp=fp, **kw)


def decouple(sh, value, x, y, top, bot, fp=C0603, **kw):
    """Vertical capacitor with a rail symbol or label on each end."""
    c = Cv(sh, value, x, y, top, bot, fp=fp, **kw)
    sh.wire(c.p(1), (x, y - 6.35))
    sh.term(top, (x, y - 6.35), 90)
    sh.wire(c.p(2), (x, y + 6.35))
    sh.term(bot, (x, y + 6.35), 270)
    return c


def gate_cell(sh, ox, oy, tag, pwm, inm, sup, drain, source, n_dev, temp, d_ext, s_ext):
    """Gate driver, gate network and n_dev paralleled MOSFETs with a drain bus and a source bus.
    The buses run to x_R + d_ext and x_R + s_ext, where the caller wires them into the power circuit.
    Returns dict(D=(x, y) drain-bus end, S=(x, y) source-bus end, xR=right edge)."""
    vdd, com, vee = f"VDD_{sup}", f"COM_{sup}", f"VEE_{sup}"
    gon, gof = f"GON_{tag}", f"GOFF_{tag}"
    for n_ in (gon, gof, com, f"DESA_{tag}", f"AIN_{tag}"):
        kigen.NET_DOMAIN[n_] = sup
    kigen.CUR_BOARD = "CARD"            # driver, its supply decoupling and the gate network are on the plug-in card
    sh.heading(f"{tag}:  {pwm},  isolated supply {sup},  {n_dev} x {DEV}", ox, oy - 2, 2.0)
    ux, uy = ox + 71.12, oy + 50.8
    u = sh.put("SST:UCC21750", "U", "UCC21750DWR", ux, uy, 0,
               {15: "+3V3", 9: "DGND", 10: pwm, 11: inm, 12: "DRV_RDY", 13: "DRV_FLT_N", 14: "DRV_EN", 16: temp,
                5: vdd, 4: gon, 6: gof, 7: gof, 2: f"DES_{tag}", 1: f"AIN_{tag}", 3: com, 8: vee},
               mpn="UCC21750DWR", mfr="Texas Instruments", verify=MEM)
    # ---- primary side
    xl = u.p("VCC")[0]
    y0, y1 = u.p("VCC")[1], u.p("GND")[1]
    xc = xl - 27.94
    shunt(sh, "Device:C", "C", "100n", xc, y0, y1, "+3V3", "DGND", fp=C0603, text="left")
    sh.wire(u.p("VCC"), (xc, y0), (xc, y0 - 2.54))
    sh.pwr("+3V3", (xc, y0 - 2.54), "up")
    sh.wire(u.p("GND"), (xc, y1), (xc, y1 + 2.54))
    sh.pwr("DGND", (xc, y1 + 2.54), "gnd")
    for pin, net in (("IN+", pwm), ("IN-", inm), ("RDY", "DRV_RDY"), ("~{FLT}", "DRV_FLT_N"), ("~{RST}/EN", "DRV_EN"), ("APWM", temp)):
        sh.end(u, pin, net, 5.08)
    # ---- secondary side
    xr = u.p("AIN")[0]
    ya, yd_, yh, yl, yc, yv, ym, ye = (u.p(n)[1] for n in ("AIN", "DESAT", "OUTH", "OUTL", "CLMPI", "VDD", "COM", "VEE"))
    kigen.CUR_BOARD = "MAIN"
    nt = sh.put("Device:Thermistor_NTC", "RT", "10k NTC", xr + 12.7, ya, 90, {1: f"AIN_{tag}", 2: com}, fp="", mpn="NXFT15XH103FA2B",
                mfr="Murata", verify=CAND, show_value=False, text_at=(-9.0, -14.5))
    kigen.CUR_BOARD = "CARD"
    cn = Ch(sh, "10n", xr + 12.7, ya - 7.62, f"AIN_{tag}", com)
    sh.wire(u.p("AIN"), nt.p(1), label=f"AIN_{tag}", lab_frac=0.1)
    sh.wire((xr + 5.08, ya), (xr + 5.08, ya - 7.62), cn.p(1))
    sh.wire(cn.p(2), (xr + 19.05, ya - 7.62), (xr + 19.05, ya))
    sh.wire(nt.p(2), (xr + 27.94, ya))
    sh.pwr(com, (xr + 27.94, ya), "gnd", 90)
    r1 = Rh(sh, "1k", xr + 34.29, yd_, f"DES_{tag}", f"DESA_{tag}", fp=R0805)
    shunt(sh, "Device:C", "C", "22p", xr + 22.86, ya, yd_, com, f"DES_{tag}", fp=C0603, text="right")
    sh.wire(u.p("DESAT"), r1.p(1), label=f"DES_{tag}", lab_frac=0.05)
    kigen.CUR_BOARD = "MAIN"            # threshold zener and high-voltage DESAT diodes stay beside the switches
    dz = sh.put("Device:D_Zener", "D", "2V7", xr + 46.99, yd_, 0, {1: f"DESA_{tag}", 2: f"DESZ_{tag}"}, fp="Diode_SMD:D_SOD-123", mpn="BZT52C2V7", mfr="Diodes Inc.",
                verify="sets the trip level to about 5 V drain-source; knee is soft at 0.5 mA - check on the bench", show_value=True)
    d1 = sh.put("Device:D", "D", "STTH112", xr + 60.96, yd_, 180, {2: f"DESZ_{tag}", 1: f"DESB_{tag}"}, fp="Diode_SMD:D_SMA", mpn="STTH112A", mfr="STMicroelectronics", verify=CAND)
    d2 = sh.put("Device:D", "D", "STTH112", xr + 74.93, yd_, 180, {2: f"DESB_{tag}", 1: drain}, fp="Diode_SMD:D_SMA", mpn="STTH112A", mfr="STMicroelectronics", verify=CAND)
    sh.wire(r1.p(2), dz.p(1), label=f"DESA_{tag}", lab_frac=0.05)
    sh.wire(dz.p(2), d1.p(2), label=f"DESZ_{tag}", lab_frac=0.05)
    sh.wire(d1.p(1), d2.p(2), label=f"DESB_{tag}", lab_frac=0.05)
    kigen.CUR_BOARD = "CARD"
    # gate outputs: separate turn-on and turn-off buses leave the card; every device has its own resistors beside it on the power board
    xb = xr + 20.32
    xq0 = xr + 132.08
    pitch = 60.96
    x_last = xq0 + (n_dev - 1) * pitch
    sh.wire(u.p("OUTH"), (x_last - 33.02, yh), label=gon, lab_frac=0.12)
    sh.wire(u.p("OUTL"), (x_last - 38.1, yl), label=gof, lab_frac=0.12)
    sh.wire((xb, yl), (xb, yc), u.p("CLMPI"))
    kigen.CUR_BOARD = "MAIN"            # gate clamp at the switches
    xz = xr + 83.82
    z1 = sh.put("Device:D_Zener", "D", "20V", xz, yl + 6.35, 270, {1: gof, 2: f"GZ_{tag}"}, fp="Diode_SMD:D_SOD-123", text="right")
    z2 = sh.put("Device:D_Zener", "D", "5V1", xz, yl + 16.51, 90, {2: f"GZ_{tag}", 1: com}, fp="Diode_SMD:D_SOD-123", text="right")
    sh.wire((xz, yl), z1.p(1))
    sh.wire(z1.p(2), z2.p(2), label=f"GZ_{tag}")
    sh.pwr(com, z2.p(1), "gnd")
    kigen.CUR_BOARD = "CARD"
    # supply pins and decoupling
    xs = xr + 33.02
    sh.wire(u.p("VDD"), (xs, yv))
    sh.lab(vdd, (xs, yv), 0)
    sh.wire(u.p("COM"), (xs, ym))
    sh.pwr(com, (xs, ym), "gnd", 90)
    sh.wire(u.p("VEE"), (xs, ye))
    sh.lab(vee, (xs, ye), 0)
    shunt(sh, "Device:C", "C", "10u 35V", xr + 7.62, yv, ym, vdd, com, fp=C1206, text="right")
    shunt(sh, "Device:C", "C", "100n", xr + 20.32, yv, ym, vdd, com, fp=C0603, text="right")
    shunt(sh, "Device:C", "C", "10u 25V", xr + 7.62, ym, ye, com, vee, fp=C1206, text="right")
    shunt(sh, "Device:C", "C", "100n", xr + 20.32, ym, ye, com, vee, fp=C0603, text="right")
    kigen.CUR_BOARD = "MAIN"
    sh.remark("Card: driver, supply decoupling, DESAT filter.  Power board: switches, each with its own\n"
              "turn-on, turn-off, Kelvin and pull-down resistor; gate clamp, DESAT zener and diodes, NTC.\n"
              f"Crossing the connector of domain {sup}: {gon}, {gof}, {com}, DESA_{tag}, AIN_{tag}.", ox, oy + 92, 1.3)
    # MOSFETs between a drain bus and a source bus, each with its own turn-on, turn-off, pull-down and Kelvin-source resistor
    yq = yl + 45.72
    ybd, ybs = yq - 20.32, yq + 25.4
    x_r = x_last + 12.7
    for i in range(n_dev):
        xq = xq0 + i * pitch
        gi, ki = f"G_{tag}_{i+1}", f"KS_{tag}_{i+1}"
        qf = sh.put("Transistor_FET:C3M0075120K", "Q", DEV, xq, yq, 0, {1: drain, 2: source, 3: ki, 4: gi}, text_at=(7.0, -1.2), **FET)
        ron = Rh(sh, "1R8", xq - 24.13, yq - 7.62, gon, gi, fp=R0805)
        rof = Rh(sh, "1R8", xq - 24.13, yq, gof, gi, fp=R0805, text="below")
        sh.wire((xq - 33.02, yh), (xq - 33.02, yq - 7.62), ron.p(1))
        sh.wire((xq - 38.1, yl), (xq - 38.1, yq), rof.p(1))
        sh.wire(rof.p(2), qf.p("G"), label=gi, lab_frac=0.0)
        sh.wire(ron.p(2), (xq - 12.7, yq - 7.62), (xq - 12.7, yq))
        rgs = Rv(sh, "10k", xq - 17.78, yq + 8.89, gi, com, text="left")
        sh.wire((xq - 17.78, yq), rgs.p(1))
        sh.pwr(com, rgs.p(2), "gnd")
        rk = Rv(sh, "0R47", xq - 7.62, yq + 8.89, ki, com, fp=R0805, text_at=(1.6, -1.2))
        sh.wire(qf.p("DS"), (xq - 7.62, yq + 2.54), rk.p(1), label=ki, lab_seg=1, lab_frac=0.0)
        sh.pwr(com, rk.p(2), "gnd")
        pd, ps = qf.p("D"), qf.p("S")
        sh.wire(pd, (pd[0], ybd))
        sh.wire(ps, (ps[0], ybs))
    xd0 = xq0 + 2.54
    sh.wire((xd0, ybd), (x_r + d_ext, ybd), label=drain, lab_frac=0.02)
    sh.wire((xd0, ybs), (x_r + s_ext, ybs), label=source, lab_frac=0.02)
    # DESAT sense returns to the drain bus by label (same net, same page)
    sh.wire(d2.p(1), (xr + 82.55, yd_))
    sh.lab(drain, (xr + 82.55, yd_), 0, local=True)
    return dict(D=(x_r + d_ext, ybd), S=(x_r + s_ext, ybs), xR=x_r)


custom_symbol("Relay_SPST_power", "K", [("11", "COM"), ("A1", "COIL+")], [("14", "NO"), ("A2", "COIL-")], PLACE, width=20.32, pitch=7.62)
MCU_L = ["EPWM1A", "EPWM1B", "EPWM2A", "EPWM2B", "EPWM3A", "EPWM3B", "EPWM4A", "EPWM4B", "EPWM5A", "EPWM5B", "EPWM6A", "EPWM6B",
         "TZ1", "TZ2", "GPIO_DRV_EN", "GPIO_DRV_RDY", "ADC_I_LA", "ADC_I_LB", "ADC_I_HV", "ADC_I_STAT", "ADC_V_HV", "ADC_V_LV", "ADC_V_DC", "ADC_V_NDET", "ADC_T_L1", "ADC_T_L4", "ADC_T_AMB",
         "VREFHI", "VREFLO", "X1", "X2", "~{XRS}", "VDDIO", "VDDA", "VDD", "VSS", "VSSA",
         "MCAN_TX", "MCAN_RX", "ECAP1_TEMP", "GPIO_TMUX_S0", "GPIO_TMUX_S1", "GPIO_TMUX_S2", "GPIO_TMUX_S3", "I2CA_SDA", "I2CA_SCL", "GPIO_K3_ON", "GPIO_FAN_PWM",
         "ECAP2_FAN_TACH", "GPIO_CB_A_OK", "GPIO_CB_B_OK", "GPIO_RATIO_SEL", "GPIO_LED_RUN", "GPIO_LED_FAULT", "GPIO_LED_COMM",
         "SCIA_TX", "SCIA_RX", "TMS", "TCK", "TDI", "TDO", "GPIO_PHY_PDN"]
ESC_PORT = ["TX_ENA", "TX_CLK", "TX_D0", "TX_D1", "TX_D2", "TX_D3", "RX_DV", "RX_CLK", "RX_ERR", "RX_D0", "RX_D1", "RX_D2", "RX_D3", "LINK"]
MCU_R = [f"ESC_P{k}_{n}" for k in (0, 1) for n in ESC_PORT] + ["ESC_MDIO_CLK", "ESC_MDIO_DATA", "ESC_PHY_CLK", "ESC_PHY_RESETn", "ESC_I2C_SDA", "ESC_I2C_SCL",
                                                             "ESC_LED_RUN", "ESC_LED_ERR", "ESC_LED_LINK0", "ESC_LED_LINK1"]
custom_symbol("TMS320F28P650DK_functional", "U", [(f"L{i+1}", n) for i, n in enumerate(MCU_L)],
              [(f"R{i+1}", n) for i, n in enumerate(MCU_R)], PLACE, width=60.96, fp="SST:MCU_HLQFP176_PROVISIONAL", pitch=5.08)


def shunt(sh, lib, prefix, value, x, yt, yb, top, bot, **kw):
    """Vertical two-pin part between a top rail and a bottom rail, wired to both."""
    p = sh.put(lib, prefix, value, x, (yt + yb) / 2, 0, {1: top, 2: bot}, **kw)
    sh.wire((x, yt), p.p(1))
    sh.wire(p.p(2), (x, yb))
    return p


def hall(sh, x, yt, value, n_in, n_out, sig, rating):
    """Hall sensor sitting above a horizontal rail at yt; the rail is cut between IP+ and IP-."""
    raw = sig + "_RAW"
    u = sh.put("Sensor_Current:ACS770xCB-100B-PFF", "U", value, x, yt - 10.16, 90, {1: "+3V3A", 2: "DGND", 3: raw, 4: n_in, 5: n_out},
               mpn=value, mfr="Allegro", verify=f"ACS772 {rating} A, 3.3 V version; symbol is ACS770 (same CB package assumed) - " + CAND, text="right", show_value=False)
    sh.end(u, "VCC", "+3V3A", 5.08)
    sh.end(u, "GND", "DGND", 5.08)
    top = u.p("VIOUT")
    r = Rv(sh, "1k", top[0], top[1] - 8.89, sig, raw, text="left")
    sh.wire(top, r.p(2), label=raw)
    sh.wire(r.p(1), (top[0], top[1] - 17.78))
    sh.lab(sig, (top[0], top[1] - 17.78), 90)
    c = Ch(sh, "1n", top[0] + 8.89, top[1] - 12.7, sig, "DGND")
    sh.wire(r.p(1), c.p(1))
    sh.wire(c.p(2), (top[0] + 17.78, top[1] - 12.7))
    sh.pwr("DGND", (top[0] + 17.78, top[1] - 12.7), "gnd", 90)
    decouple(sh, "100n", x - 27.94, yt - 22.86, "+3V3A", "DGND", text="left")
    return u.p("IP+"), u.p("IP-")


def two(sh, lib, prefix, value, x, y, a, b, **kw):
    """Vertical two-pin support part terminated on each end by a rail symbol or a net label."""
    p = sh.put(lib, prefix, value, x, y, 0, {1: a, 2: b}, **kw)
    sh.wire(p.p(1), (x, y - 6.35))
    sh.term(a, (x, y - 6.35), 90)
    sh.wire(p.p(2), (x, y + 6.35))
    sh.term(b, (x, y + 6.35), 270)
    return p
