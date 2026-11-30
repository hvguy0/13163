#!/usr/bin/env python3
"""
Detail sheets for the 10 kVA non-isolated unit with STATCOM:
  sheet 3  gate-driver cell (repeated 12 times)
  sheet 4  controller
  sheet 5  auxiliary power and power tree
  sheet 6  protection hardware
Sheets 1 and 2 (power stages) come from draw_noniso_schematic.py and
draw_statcom_schematic.py.

Part numbers are CANDIDATES chosen from memory.  Pin names are functional;
pin numbers, footprints and values must be taken from the current datasheets
when the design is captured in an EDA tool.

Run:  pip install schemdraw matplotlib && python3 draw_full_schematic.py
"""
import os

import schemdraw
import schemdraw.elements as elm
from schemdraw import flow

from flatten_png import flatten

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "img")
FS = 8


def chip(d, x, y, w, ref, part, left, right, pitch=0.7, stub=1.0, title_h=1.1):
    """Box with pin names inside and net names outside.  (x, y) is the top-left corner.
    left / right: lists of (pin_name, net_name).  Returns {pin_name: (x, y) of stub end}."""
    n = max(len(left), len(right))
    h = title_h + n * pitch + 0.3
    d.add(flow.Box(w=w, h=h).at((x, y - h / 2)).anchor("W"))
    d.add(elm.Label().at((x + w / 2, y - 0.35)).label(ref, fontsize=FS + 1))
    d.add(elm.Label().at((x + w / 2, y - 0.75)).label(part, fontsize=FS - 1, color="tab:blue"))
    pos = {}
    for side, pins in (("L", left), ("R", right)):
        for k, (pin, net) in enumerate(pins):
            yy = y - title_h - k * pitch - 0.2
            if side == "L":
                d.add(elm.Line().at((x, yy)).to((x - stub, yy)).linewidth(1))
                d.add(elm.Label().at((x + 0.12, yy)).label(pin, fontsize=FS - 1, halign="left"))
                if net:
                    d.add(elm.Label().at((x - stub - 0.1, yy)).label(net, fontsize=FS - 1, halign="right", color="darkgreen"))
                pos[pin] = (x - stub, yy)
            else:
                d.add(elm.Line().at((x + w, yy)).to((x + w + stub, yy)).linewidth(1))
                d.add(elm.Label().at((x + w - 0.12, yy)).label(pin, fontsize=FS - 1, halign="right"))
                if net:
                    d.add(elm.Label().at((x + w + stub + 0.1, yy)).label(net, fontsize=FS - 1, halign="left", color="darkgreen"))
                pos[pin] = (x + w + stub, yy)
    pos["_bottom"] = y - h
    return pos


def note(d, x, y, text, size=FS, color="black", halign="left"):
    d.add(elm.Label().at((x, y)).label(text, fontsize=size, halign=halign, color=color))


def block(d, x, y, w, h, text, size=FS):
    d.add(flow.Box(w=w, h=h).at((x, y - h / 2)).anchor("W").label(text, fontsize=size))


def new(fmt):
    schemdraw.use("matplotlib" if fmt == "png" else "svg")
    d = schemdraw.Drawing(show=False)
    d.config(unit=2, fontsize=FS, lw=1.4, bgcolor="white")
    return d


def save(d, name, fmt):
    p = os.path.join(OUT, f"{name}.{fmt}")
    if fmt == "png":
        d.save(p, dpi=150)
        flatten(p)
    else:
        d.save(p)


# --------------------------------------------------------------------------
def sheet3(fmt):
    d = new(fmt)
    note(d, 0, 12.4, "Sheet 3: gate-driver cell.  One cell drives one set of paralleled MOSFETs.  12 cells: GD1a/b ... GD4a/b (main chopper), GDA ... GDD (STATCOM)", 11)
    p = chip(d, 6, 11, 4.6, "U_GDx", "UCC21750DWR (isolated driver, DESAT, 10 A)",
             [("VCC", "+3V3"), ("GND", "DGND"), ("IN+", "PWM_x  (from MCU)"), ("IN-", "PWM of opposite switch (interlock)"),
              ("RDY", "DRV_RDY  (wired-AND, 10k to +3V3)"), ("nFLT", "DRV_FLT_n  (wired-OR -> MCU trip zone)"),
              ("nRST/EN", "DRV_EN"), ("APWM", "TEMP_x  (-> 16:1 mux, sheet 4)")],
             [("VDD", ""), ("OUTH", ""), ("OUTL", ""), ("CLMPI", ""), ("DESAT", ""), ("COM", ""), ("AIN", ""), ("VEE", "")], pitch=1.2)
    note(d, 1.0, 0.2, "C: 100 nF + 1 uF at VCC-GND", FS - 1)
    # isolation barrier
    d.add(elm.Line().at((8.3, 11.6)).to((8.3, -0.2)).linestyle("--").color("red").linewidth(1))
    note(d, 8.4, 11.75, "reinforced isolation barrier", FS - 1, "red")
    xr = p["VDD"][0]
    # supply rails
    d.add(elm.Line().at(p["VDD"]).to((xr + 9.5, p["VDD"][1])))
    note(d, xr + 9.6, p["VDD"][1], "+15V_ISO", FS, "darkgreen")
    d.add(elm.Line().at(p["VEE"]).to((xr + 9.5, p["VEE"][1])))
    note(d, xr + 9.6, p["VEE"][1], "-3V_ISO", FS, "darkgreen")
    ycom = p["COM"][1]
    d.add(elm.Line().at(p["COM"]).to((xr + 9.5, ycom)))
    note(d, xr + 9.6, ycom, "SRC  (Kelvin source of the set = isolated-supply 0 V)", FS, "darkgreen")
    # gate network
    xg = xr + 3.2
    d.add(elm.ResistorIEC().at(p["OUTH"]).to((xg, p["OUTH"][1])).label("R_ON  2.2R 1W", fontsize=FS - 1))
    d.add(elm.ResistorIEC().at(p["OUTL"]).to((xg, p["OUTL"][1])).label("R_OFF  1.0R 1W", loc="bottom", fontsize=FS - 1))
    d.add(elm.Line().at((xg, p["OUTH"][1])).to((xg, p["CLMPI"][1])))
    d.add(elm.Line().at(p["CLMPI"]).to((xg, p["CLMPI"][1])))
    yg = p["OUTL"][1]
    d.add(elm.Dot().at((xg, yg)))
    d.add(elm.Line().at((xg, yg)).to((xg + 2.2, yg)))
    note(d, xg + 0.9, yg + 0.3, "GATE_BUS", FS - 1, "darkgreen")
    d.add(elm.ResistorIEC().at((xg + 2.2, yg)).to((xg + 4.4, yg)).label("R_G  3.3R\n+ bead, one per device", fontsize=FS - 1))
    q = d.add(elm.NFet(bulk=False).theta(0).reverse().anchor("gate").at((xg + 4.4, yg)).label("Q  C3M0040120K\nx5 (main) or x3 (STATCOM)", loc="right", ofst=(0.3, 0), fontsize=FS - 1))
    d.add(elm.Line().at(q.source).to((q.source[0], ycom)))
    d.add(elm.Dot().at((q.source[0], ycom)))
    note(d, q.drain[0] + 0.15, q.drain[1] + 0.25, "DRAIN", FS - 1, "darkgreen")
    # gate clamp
    xz = xg + 0.5
    d.add(elm.Dot().at((xz, yg)))
    d.add(elm.Zener().at((xz, yg)).to((xz, yg - 1.2)).reverse().label("18V", loc="bottom", fontsize=FS - 1))
    d.add(elm.Zener().at((xz, yg - 1.2)).to((xz, ycom)).label("6.2V", loc="bottom", fontsize=FS - 1))
    d.add(elm.Dot().at((xz, ycom)))
    # desat
    yd = p["DESAT"][1]
    d.add(elm.ResistorIEC().at(p["DESAT"]).to((xr + 1.7, yd)).label("1k", fontsize=FS - 1))
    d.add(elm.Diode().at((xr + 1.7, yd)).to((xr + 2.4, yd)).label("2 x STTH112", fontsize=FS - 1, ofst=0.25))
    d.add(elm.Diode().at((xr + 2.4, yd)).to((xr + 3.1, yd)))
    note(d, xr + 2.2, yd - 0.45, "to DRAIN", FS - 1, "darkgreen")
    d.add(elm.Dot().at((xr + 0.4, yd)))
    d.add(elm.Capacitor().at((xr + 0.4, yd)).to((xr + 0.4, ycom)).label("100pF", loc="bottom", fontsize=FS - 1))
    d.add(elm.Dot().at((xr + 0.4, ycom)))
    # NTC
    ya = p["AIN"][1]
    d.add(elm.Line().at(p["AIN"]).to((xr + 2.0, ya)))
    d.add(elm.ResistorIEC().at((xr + 2.0, ya)).to((xr + 2.0, ycom)).label("NTC 10k NXFT15XH103\n+ 10 nF", loc="bottom", fontsize=FS - 1))
    d.add(elm.Dot().at((xr + 2.0, ycom)))
    # isolated supply
    block(d, 13.5, -1.6, 6.4, 1.8, "PS_x  isolated DC-DC, 2 W, reinforced\nRECOM R12P21503D  (+12 V in, +15 V / -3 V out)\n10 uF + 100 nF on each output rail, at the driver", FS)
    note(d, 13.4, -1.6, "+12V  ", FS, "darkgreen", "right")
    note(d, 20.0, -1.1, "+15V_ISO", FS, "darkgreen")
    note(d, 20.0, -1.6, "SRC", FS, "darkgreen")
    note(d, 20.0, -2.1, "-3V_ISO", FS, "darkgreen")
    note(d, 0, -4.6, "Supply sharing (5 isolated supplies):  PS_A -> GD1a/b + GD2a/b (common source of Q1/Q2)     PS_B -> GD3a/b + GD4a/b (common source of Q3/Q4)\n"
                    "PS_C -> GDA (QA source = STATCOM leg A midpoint)     PS_D -> GDC (QC source = leg B midpoint)     PS_E -> GDB + GDD (DC- rail)", FS)
    note(d, 0, -5.8, "Each MOSFET has its own 3.3R gate resistor and ferrite bead; gate and Kelvin-source traces of a set are length-matched.  One NTC per set, on the heatsink at the middle device.", FS)
    save(d, "schematic_s3_gatedrive", fmt)


# --------------------------------------------------------------------------
def sheet4(fmt):
    d = new(fmt)
    note(d, 0, 21.2, "Sheet 4: controller (SELV, referenced to protective earth).  Everything crossing to the power circuit is isolated.", 11)
    chip(d, 12, 20, 6.2, "U1", "TMS320F280039C (C2000, 120 MHz, HRPWM, CAN FD)",
         [("ePWM1A", "PWM_Q1"), ("ePWM1B", "PWM_Q3"), ("ePWM2A", "PWM_Q2"), ("ePWM2B", "PWM_Q4"),
          ("ePWM3A", "PWM_QA"), ("ePWM3B", "PWM_QB"), ("ePWM4A", "PWM_QC"), ("ePWM4B", "PWM_QD"),
          ("TZ1 (GPIO)", "DRV_FLT_n"), ("TZ2 (GPIO)", "OV_TRIP_n"), ("GPIO out", "DRV_EN"), ("GPIO in", "DRV_RDY"),
          ("ADC A / CMPSS", "I_L   (CS2)"), ("ADC B / CMPSS", "I_HV  (CS1)"), ("ADC C / CMPSS", "I_STAT (CS3)"),
          ("ADC A", "V_HV"), ("ADC B", "V_LV"), ("ADC C", "V_DC"), ("ADC A", "V_N_DET (neutral loss)"),
          ("ADC B", "T_L1, T_L4, T_AMB (NTC dividers)"), ("VREFHI", "REF_3V0")],
         [("MCAN TX/RX", "CAN_TXD, CAN_RXD"), ("SPI A", "ETH_MOSI/MISO/SCLK/CS_n"), ("GPIO", "ETH_INT_n, ETH_RST_n"),
          ("eCAP1", "TEMP_MUX_OUT"), ("GPIO x4", "TEMP_MUX_SEL[3:0]"), ("I2C A", "EEPROM, RTC"),
          ("GPIO out", "K3_ON"), ("GPIO out", "FAN_PWM"), ("eCAP2", "FAN_TACH"), ("GPIO in", "CROWBAR_A_OK, CROWBAR_B_OK"),
          ("GPIO in", "RATIO_SEL jumper (277/230)"), ("GPIO out", "DISCHARGE_ON"), ("GPIO out x3", "LED_RUN / FAULT / COMM"),
          ("JTAG", "TMS, TCK, TDI, TDO (XDS header)"), ("XRSn", "RESET_n (TPS3840 supervisor)"), ("X1/X2", "20 MHz crystal"),
          ("VDDIO, VDDA", "+3V3, +3V3A"), ("VDD", "internal 1.2 V regulator"), ("VSS", "DGND"), ("SCI A", "service UART (isolated header)")],
         pitch=0.72, stub=1.2)
    # sensing column (left)
    y = 20
    for ref, part, pins_l, pins_r in (
        ("U10", "AMC3330DWER (isolated amp, built-in DC-DC)", [("INP", "HV_L via 4 x 499k"), ("INN / HGND", "N via 1k"), ("Rshunt", "2.0k across INP-INN")], [("OUTP/OUTN", "-> OPA2365 diff amp -> V_HV"), ("VDD", "+3V3A"), ("DIAG", "(n.c. or GPIO)")]),
        ("U11", "AMC3330DWER", [("INP", "LV_L via 4 x 220k"), ("INN / HGND", "N via 1k"), ("Rshunt", "2.0k across INP-INN")], [("OUTP/OUTN", "-> diff amp -> V_LV"), ("VDD", "+3V3A"), ("DIAG", "")]),
        ("U12", "AMC3330DWER", [("INP", "DC+ via 6 x 499k"), ("INN / HGND", "DC- via 1k"), ("Rshunt", "2.0k across INP-INN")], [("OUTP/OUTN", "-> diff amp -> V_DC"), ("VDD", "+3V3A"), ("DIAG", "")]),
        ("U13", "ACS772LCB-100B (Hall, 100 A, 3.3 V)", [("IP+/IP-", "in series, HV line (CS1)")], [("VIOUT", "-> RC 1k/1nF -> I_HV"), ("VCC", "+3V3A")]),
        ("U14", "ACS772ECB-200B (Hall, 200 A)", [("IP+/IP-", "in series with L1 (CS2)")], [("VIOUT", "-> RC -> I_L"), ("VCC", "+3V3A")]),
        ("U15", "ACS772LCB-050B (Hall, 50 A)", [("IP+/IP-", "in series with L4 (CS3)")], [("VIOUT", "-> RC -> I_STAT"), ("VCC", "+3V3A")]),
    ):
        p = chip(d, -9.5, y, 5.4, ref, part, pins_l, pins_r, pitch=0.6, stub=0.8, title_h=1.0)
        y = p["_bottom"] - 0.5
    d.add(elm.Line().at((-6.8, 20.4)).to((-6.8, y + 0.3)).linestyle("--").color("red").linewidth(1))
    note(d, -6.7, 20.55, "reinforced isolation (inside each sensor IC)", FS - 1, "red")
    # comms column (right)
    y = 20
    for ref, part, pins_l, pins_r in (
        ("U20", "ISOW1044DFMR (isolated CAN FD + DC-DC)", [("TXD/RXD", "CAN_TXD, CAN_RXD"), ("VDD/VIO", "+5V / +3V3")], [("CANH/CANL", "J1 (120R + split term., TVS)"), ("GND2", "CAN_GND (field side)")]),
        ("U21", "W5500 (Ethernet MAC+PHY, SPI)", [("SPI", "ETH_MOSI/MISO/SCLK/CS_n"), ("INTn/RSTn", "ETH_INT_n, ETH_RST_n"), ("3V3", "+3V3")], [("TX+-/RX+-", "J2 RJ45 with magnetics (HR911105A)"), ("XTAL", "25 MHz")]),
        ("U22", "CD74HC4067 (16:1 mux)", [("I0..I11", "TEMP_x from 12 gate drivers"), ("S0..S3", "TEMP_MUX_SEL[3:0]")], [("COM", "TEMP_MUX_OUT")]),
        ("U23", "24LC256 EEPROM + RV-3028 RTC", [("SDA/SCL", "I2C A (2.2k pull-ups)")], [("", "calibration, event log time")]),
        ("Q20, Q21", "2 x BSS138 low-side drivers", [("gate", "K3_ON, FAN_PWM")], [("drain", "K3 coil (+12 V, flyback diode), fans")]),
        ("U24, U25", "2 x TLP291 optocoupler", [("LED", "crowbar monitor A, B (sheet 6)")], [("collector", "CROWBAR_A_OK, CROWBAR_B_OK")]),
    ):
        p = chip(d, 26.5, y, 5.4, ref, part, pins_l, pins_r, pitch=0.6, stub=0.8, title_h=1.0)
        y = p["_bottom"] - 0.5
    note(d, 5.0, 1.4, "Analog front end: each isolated-amplifier output goes through an OPA2365 difference stage (gain 1, 1.65 V offset, 10 kHz 2-pole filter) to the ADC.\n"
                       "Fast over-current: MCU internal comparators (CMPSS) on I_L, I_HV, I_STAT trip the PWM directly, without firmware.   REF_3V0: REF3030.\n"
                       "Decoupling: 100 nF at every supply pin, 10 uF per rail per IC group.   All PWM and fault lines: 33R series, 10k pull-down so drivers are off during reset.", FS)
    save(d, "schematic_s4_controller", fmt)


# --------------------------------------------------------------------------
def sheet5(fmt):
    d = new(fmt)
    note(d, 0, 14.8, "Sheet 5: auxiliary power.  Starts from whichever port is live.  Reinforced isolation between power circuit and SELV rails.", 11)
    ys = (12.0, 10.6, 9.2)
    for yy, name in zip(ys, ("HV_L  (277/230 V)", "LV_L  (120 V)", "N")):
        d.add(elm.Dot(open=True).at((0, yy)).label(name, loc="left", fontsize=FS))
    d.add(elm.Fuse().at((0, ys[0])).to((2, ys[0])).label("F4  1 A 600 V", fontsize=FS - 1))
    d.add(elm.Fuse().at((0, ys[1])).to((2, ys[1])).label("F5  1 A 600 V", fontsize=FS - 1))
    d.add(elm.Line().at((0, ys[2])).to((2, ys[2])))
    yp, ym = 13.0, 8.2
    for k, yy in enumerate(ys):
        x = 2.6 + k * 1.3
        d.add(elm.Line().at((2, yy)).to((x, yy)))
        d.add(elm.Dot().at((x, yy)))
        d.add(elm.Diode().at((x, yy)).to((x, yp)))
        d.add(elm.Diode().at((x, ym)).to((x, yy)))
    note(d, 0, 7.2, "D1-D6: 1N5408, a 3-input bridge: whichever port has the higher voltage feeds the supply", FS - 1)
    d.add(elm.Line().at((2.6, yp)).to((7.2, yp)))
    d.add(elm.Line().at((2.6, ym)).to((7.2, ym)))
    d.add(elm.ResistorVarIEC().at((6.3, yp)).to((6.3, ym)))
    note(d, 5.6, 7.75, "RV3  V320LA20", FS - 1)
    block(d, 7.2, 13.0, 5.0, 4.8, "PS1\nMean Well IRM-30-12\n85-305 Vac / 120-430 Vdc in\n12 V, 2.5 A out\nreinforced isolation", FS)
    d.add(elm.Line().at((9.7, 13.8)).to((9.7, 7.6)).linestyle("--").color("red").linewidth(1))
    note(d, 9.8, 13.95, "reinforced isolation", FS - 1, "red")
    d.add(elm.Line().at((12.2, 11.6)).to((14.0, 11.6)))
    note(d, 12.4, 11.9, "+12V", FS, "darkgreen")
    d.add(elm.Line().at((12.2, 9.6)).to((14.0, 9.6)))
    note(d, 12.4, 9.25, "DGND (bonded to PE at one point)", FS, "darkgreen")
    d.add(elm.Line().at((14.0, 13.0)).to((14.0, 1.2)))
    loads = [
        (13.0, "U30  TPS54202 buck -> +5V (1 A)   ->  U31 TPS7A2033 LDO -> +3V3 (MCU, logic);   U32 TPS7A2033 + ferrite -> +3V3A (analog)"),
        (11.4, "PS_A  R12P21503D  -> +15V/-3V  gate drivers GD1a/b, GD2a/b   (ref: common source of Q1/Q2)"),
        (10.2, "PS_B  R12P21503D  -> +15V/-3V  gate drivers GD3a/b, GD4a/b   (ref: common source of Q3/Q4)"),
        (9.0, "PS_C  R12P21503D  -> +15V/-3V  gate driver GDA                (ref: STATCOM leg A midpoint)"),
        (7.8, "PS_D  R12P21503D  -> +15V/-3V  gate driver GDC                (ref: STATCOM leg B midpoint)"),
        (6.6, "PS_E  R12P21503D  -> +15V/-3V  gate drivers GDB, GDD          (ref: STATCOM DC-)"),
        (5.4, "K3 relay coil, 12 V (driven by Q20; energised only while the STATCOM is correcting)"),
        (4.2, "FAN1, FAN2: 60 mm 12 V PWM fans (driven by Q21; off below 80 W dissipation)"),
        (3.0, "U20 ISOW1044 5 V input (from +5V); U21 W5500 from +3V3"),
        (1.8, "D30 SMBJ15A TVS and 470 uF bulk on +12V; test points on every rail"),
    ]
    for yy, text in loads:
        d.add(elm.Dot().at((14.0, yy)))
        d.add(elm.Line().at((14.0, yy)).to((15.0, yy)))
        note(d, 15.2, yy, text, FS)
    for yy in (11.4, 10.2, 9.0, 7.8, 6.6):
        note(d, 29.5, yy, "(reinforced)", FS - 1, "red")
    note(d, 0, 0.2, "Budget at 35 % load: controller, sensing and comms 2.5 W; gate-supply quiescent 0.6 W; supply loss about 1 W.  Gate-drive power (2.7 W at 35 % load) is counted separately in the loss model.", FS)
    save(d, "schematic_s5_auxpower", fmt)


# --------------------------------------------------------------------------
def sheet6(fmt):
    d = new(fmt)
    note(d, 0, 12.6, "Sheet 6: protection hardware on the 120 V port.  Two independent crowbars; neither needs the controller or the auxiliary supply.", 11)
    yt, yn = 11.0, 2.0
    d.add(elm.Dot(open=True).at((0, yt)).label("LV_L", loc="left", fontsize=FS))
    d.add(elm.Dot(open=True).at((0, yn)).label("N", loc="left", fontsize=FS))
    d.add(elm.Line().at((0, yt)).to((30, yt)))
    d.add(elm.Line().at((0, yn)).to((30, yn)))
    for k, (x0, name, trig) in enumerate(((2.5, "Crowbar A", "SIDAC"), (16.5, "Crowbar B", "comparator"))):
        # antiparallel SCR pair
        d.add(elm.Dot().at((x0, yt)))
        s1 = d.add(elm.SCR().at((x0, yt)).to((x0, yn)).label(f"TH{2*k+1}\nVS-70TPS12", loc="top", fontsize=FS - 1))
        d.add(elm.Dot().at((x0, yn)))
        d.add(elm.Dot().at((x0 + 2.6, yn)))
        s2 = d.add(elm.SCR().at((x0 + 2.6, yn)).to((x0 + 2.6, yt)).label(f"TH{2*k+2}\nVS-70TPS12", loc="top", fontsize=FS - 1))
        d.add(elm.Dot().at((x0 + 2.6, yt)))
        note(d, x0 - 0.5, yt + 0.5, f"{name}: antiparallel SCR pair", FS)
        if trig == "SIDAC":
            block(d, x0 + 4.6, 9.6, 6.4, 5.4,
                  "Trip A (passive)\n\nFrom LV_L: 2 x K1100G SIDAC in series\n(about 220 V breakover) + 47R 5W\ninto a 1:1:1 pulse transformer\n(gate of TH1 and TH2, each with\n1N4007 and 100R gate-cathode)\n\nFires on either polarity when\n|v| exceeds about 220 V\n(120 V line crest is 170 V)", FS - 1)
        else:
            block(d, x0 + 4.6, 9.6, 6.4, 5.4,
                  "Trip B (active, self-powered)\n\nFrom LV_L: bridge + 10 V zener supply\n(2 x 100k 2W, 10 uF); divider into\nTLV3011 comparator with reference,\nthreshold 215 V peak, 20 us filter;\nIRLML2803 driving a 1:1:1 pulse\ntransformer to TH3 and TH4\n\nDifferent principle from trip A\non purpose", FS - 1)
        note(d, s1.gate[0] - 0.15, s1.gate[1] - 0.3, f"G{2*k+1}", FS - 1, "darkgreen", "right")
        note(d, s2.gate[0] + 0.15, s2.gate[1] + 0.3, f"G{2*k+2}", FS - 1, "darkgreen")
        note(d, x0 + 4.6, 3.6, f"outputs: G{2*k+1} / cathode of TH{2*k+1},  G{2*k+2} / cathode of TH{2*k+2}", FS - 1, "darkgreen")
        note(d, x0 - 0.5, 1.3, f"Monitor: 2 x 220k + TLP291 LED across the gate network -> CROWBAR_{'AB'[k]}_OK (sheet 4)", FS - 1)
    block(d, 0, -1.6, 14.5, 3.0,
          "Neutral-loss detector\n100k / 100k divider from HV_L and LV_L to N, and 1M from N to chassis (PE) through an\nisolated amplifier (4th AMC3330 channel, U16).  If N floats, the N-to-PE voltage rises and\nthe measured LV/HV ratio no longer equals the duty.  Either condition turns all switches off.", FS - 1)
    block(d, 15.5, -1.6, 14.5, 3.0,
          "Capacitor discharge\nC1, C2: 2 x 150k 2W across each (below 50 V in under 5 s at 20 uF).\nC6 (DC link): 4 x 47k 3W through an NCP-class depletion MOSFET that conducts when the\nauxiliary supply is absent (fail-safe), below 50 V in under 60 s.  Marked on the enclosure.", FS - 1)
    note(d, 0, -5.6, "Coordination to be calculated: each SCR pair must survive the let-through energy of F1 (80 A, class J) and of F2 (150 A) when the 120 V side is the source.\n"
                     "Surge: RV1 TMOV20RP320E on the HV port, RV2 V150LA20AP on the LV port (sheet 1).", FS)
    save(d, "schematic_s6_protection", fmt)


if __name__ == "__main__":
    for fmt in ("png", "svg"):
        sheet3(fmt)
        sheet4(fmt)
        sheet5(fmt)
        sheet6(fmt)
