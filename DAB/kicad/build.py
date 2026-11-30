#!/usr/bin/env python3
"""
Generates the KiCad 7 project for the 10 kVA non-isolated block with STATCOM.

    python3 build.py            -> writes ./sst10kva/  (project, root + 7 sheets, symbol library, BOM, netlist check)

Parts whose symbols come from KiCad's own libraries carry real pin numbers.
Parts in the project library "SST" are drawn here; their pin numbers are from
memory or are placeholders and are marked in the Verify field.
"""
import csv
import json
import os
import subprocess
import sys

import sexpdata

import kigen
from kigen import Sheet, custom_symbol

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sst10kva")
os.makedirs(OUT, exist_ok=True)
MEM = "pin numbers from memory - VERIFY against datasheet"
PLACE = "PLACEHOLDER pin numbers - map from datasheet / pin-mux tool"
CAND = "candidate part - verify ratings"
R0805 = "Resistor_SMD:R_0805_2012Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
TBD = ""

# ------------------------------------------------------------------ custom symbols
custom_symbol("UCC21750", "U",
              [(15, "VCC"), (9, "GND"), (10, "IN+"), (11, "IN-"), (12, "RDY"), (13, "~{FLT}"), (14, "~{RST}/EN"), (16, "APWM")],
              [(5, "VDD"), (4, "OUTH"), (6, "OUTL"), (7, "CLMPI"), (2, "DESAT"), (1, "AIN"), (3, "COM"), (8, "VEE")],
              MEM, fp="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm")
MCU_L = ["EPWM1A", "EPWM1B", "EPWM2A", "EPWM2B", "EPWM3A", "EPWM3B", "EPWM4A", "EPWM4B", "TZ1", "TZ2", "GPIO_DRV_EN", "GPIO_DRV_RDY",
         "ADC_I_L", "ADC_I_HV", "ADC_I_STAT", "ADC_V_HV", "ADC_V_LV", "ADC_V_DC", "ADC_V_NDET", "ADC_T_L1", "ADC_T_L4", "ADC_T_AMB",
         "VREFHI", "VREFLO", "X1", "X2", "~{XRS}"]
MCU_R = ["MCAN_TX", "MCAN_RX", "SPIA_SIMO", "SPIA_SOMI", "SPIA_CLK", "SPIA_STE", "GPIO_ETH_INT", "GPIO_ETH_RST", "ECAP1_TEMP",
         "GPIO_TMUX_S0", "GPIO_TMUX_S1", "GPIO_TMUX_S2", "GPIO_TMUX_S3", "I2CA_SDA", "I2CA_SCL", "GPIO_K3_ON", "GPIO_FAN_PWM",
         "ECAP2_FAN_TACH", "GPIO_CB_A_OK", "GPIO_CB_B_OK", "GPIO_RATIO_SEL", "GPIO_LED_RUN", "GPIO_LED_FAULT", "GPIO_LED_COMM",
         "SCIA_TX", "SCIA_RX", "TMS", "TCK", "TDI", "TDO", "VDDIO", "VDDA", "VSS", "VSSA"]
custom_symbol("TMS320F280039C_functional", "U", [(f"L{i+1}", n) for i, n in enumerate(MCU_L)],
              [(f"R{i+1}", n) for i, n in enumerate(MCU_R)], PLACE, width=45.72, fp="Package_QFP:LQFP-100_14x14mm_P0.5mm")
custom_symbol("Relay_SPST_power", "K", [("A1", "COIL+"), ("A2", "COIL-")], [("11", "COM"), ("14", "NO")], PLACE, width=20.32)

sheets = []


def sheet(fname, title, paper="A1"):
    sh = Sheet(fname, title, paper, page=str(len(sheets) + 2))
    sheets.append(sh)
    return sh


FET = dict(mpn="C3M0040120K", mfr="Wolfspeed", verify="symbol is C3M0075120K (same TO-247-4 pinout assumed) - " + CAND)


def hall(sh, value, ip_in, ip_out, out_net, rating):
    raw = out_net + "_RAW"
    sh.part("Sensor_Current:ACS770xCB-100B-PFF", "U", value, {1: "+3V3A", 2: "DGND", 3: raw, 4: ip_in, 5: ip_out},
            mpn=value, mfr="Allegro", verify=f"ACS772 {rating} A, 3.3 V version; symbol is ACS770 (same CB package assumed) - " + CAND)
    sh.R("1k", raw, out_net)
    sh.C("1n", out_net, "DGND")
    sh.C("100n", "+3V3A", "DGND")


# ------------------------------------------------------------------ sheet: main power stage
p1 = sheet("01_power_main", "Main power stage (AC chopper)", "A1")
p1.group("High-voltage port (277 V or 230 V): terminals, fuse, surge, EMI filter, current sense")
p1.part("Connector:Screw_Terminal_01x02", "J", "HV PORT 100A", {1: "HV_L", 2: "N_HV"}, fp=TBD, verify="terminal block rating TBD")
p1.part("Device:Fuse", "F", "80A class J", {1: "HV_L", 2: "HV_F"}, fp=TBD, mpn="LPJ-80SP", mfr="Eaton Bussmann", verify=CAND)
p1.part("Device:Varistor", "RV", "320Vac thermally protected", {1: "HV_F", 2: "N_HV"}, fp=TBD, mpn="TMOV20RP320E", mfr="Littelfuse", verify=CAND)
p1.part("Device:L_Coupled", "L", "CM choke 1mH 90A", {1: "HV_F", 2: "HV_CM", 3: "N_HV", 4: "N"}, fp=TBD, verify="custom nanocrystalline choke; winding pin order to be defined")
p1.C("2.2u X2 305Vac", "HV_CM", "N", fp=TBD, mpn="B32924 series", mfr="TDK", verify=CAND)
hall(p1, "ACS772LCB-100B-PFF-T", "HV_CM", "VHV", "I_HV", 100)
p1.C("10u 400Vac film", "VHV", "N", fp=TBD, mpn="C4AF series", mfr="KEMET", verify=CAND)
p1.C("0.47u 1kV", "VHV", "N", fp=TBD, mpn="FKP1 series", mfr="WIMA", verify=CAND)
p1.C("0.47u 1kV", "VHV", "N", fp=TBD, mpn="FKP1 series", mfr="WIMA", verify=CAND)
p1.R("150k 2W", "VHV", "DIS_HV", fp=TBD)
p1.R("150k 2W", "DIS_HV", "N", fp=TBD)
p1.group("Switch node: snubbers, chopper inductor, inductor current sense (MOSFETs are on the gate-drive sheet)")
p1.R("10R 5W", "VHV", "SNB_S", fp=TBD)
p1.C("2.2n 1kV", "SNB_S", "SW", fp=TBD)
p1.R("10R 5W", "SW", "SNB_P", fp=TBD)
p1.C("2.2n 1kV", "SNB_P", "N", fp=TBD)
p1.part("Device:L", "L", "16uH 296Apk (L1)", {1: "SW", 2: "IL_S"}, fp=TBD, verify="custom: 3x E100/60/28 N97, 8 t 80 mm2 litz, 11 mm total gap")
hall(p1, "ACS772ECB-200B-PFF-T", "IL_S", "VLV", "I_L", 200)
p1.group("Low-voltage port (120 V): output capacitor, EMI filter, surge, fuse, terminals")
p1.C("10u 300Vac film", "VLV", "N", fp=TBD, mpn="C4AF series", mfr="KEMET", verify=CAND)
p1.C("10u 300Vac film", "VLV", "N", fp=TBD, mpn="C4AF series", mfr="KEMET", verify=CAND)
p1.R("150k 2W", "VLV", "DIS_LV", fp=TBD)
p1.R("150k 2W", "DIS_LV", "N", fp=TBD)
p1.part("Device:L_Coupled", "L", "CM choke 1mH 170A", {1: "VLV", 2: "LV_CM", 3: "N", 4: "N_LV"}, fp=TBD, verify="custom nanocrystalline choke; winding pin order to be defined")
p1.C("2.2u X2 305Vac", "LV_CM", "N_LV", fp=TBD, mpn="B32924 series", mfr="TDK", verify=CAND)
p1.part("Device:Varistor", "RV", "150Vac", {1: "LV_CM", 2: "N_LV"}, fp=TBD, mpn="V150LA20AP", mfr="Littelfuse", verify=CAND)
p1.part("Device:Fuse", "F", "150A class J", {1: "LV_CM", 2: "LV_L"}, fp=TBD, mpn="LPJ-150SP", mfr="Eaton Bussmann", verify=CAND)
p1.part("Connector:Screw_Terminal_01x02", "J", "LV PORT 200A", {1: "LV_L", 2: "N_LV"}, fp=TBD, verify="terminal block rating TBD")
p1.group("Earth: chassis terminal and Y capacitors")
p1.part("Connector:Screw_Terminal_01x01", "J", "PE", {1: "PE"}, fp=TBD)
p1.C("4.7n Y2", "N", "PE", fp=TBD)
p1.C("4.7n Y2", "N", "PE", fp=TBD)
p1.note("Q1/Q2 = series bidirectional switch (drains VHV and SW, common source SRC_A).  Q3/Q4 = shunt switch (drains SW and N, common source SRC_B).\n"
        "Neutral N runs straight through, interrupted only by the two common-mode choke windings.")

# ------------------------------------------------------------------ sheet: STATCOM power stage
p2 = sheet("02_power_statcom", "STATCOM power stage", "A2")
p2.group("Branch fuse, pre-charge, filter, coupling inductor, current sense")
p2.part("Device:Fuse", "F", "50A class J", {1: "VHV", 2: "ST_F"}, fp=TBD, mpn="LPJ-50SP", mfr="Eaton Bussmann", verify=CAND)
p2.part("SST:Relay_SPST_power", "K", "50A 277Vac 12V coil (K3)", {"A1": "+12V", "A2": "K3_COIL", "11": "ST_F", "14": "ST_K"}, fp=TBD, mpn="G9KA family", mfr="Omron", verify=CAND + "; " + PLACE)
p2.D("1N4148W", "K3_COIL", "+12V", fp="Diode_SMD:D_SOD-123")
p2.part("Transistor_FET:BSS138", "Q", "BSS138", {1: "K3_GATE", 2: "DGND", 3: "K3_COIL"})
p2.R("100R", "K3_ON", "K3_GATE")
p2.R("10k", "K3_GATE", "DGND")
p2.R("47R 50W pulse", "ST_F", "ST_K", fp=TBD)
p2.C("4.7u X2 305Vac", "ST_K", "N", fp=TBD, mpn="B32926 series", mfr="TDK", verify=CAND)
p2.R("2R2 5W", "ST_K", "ST_DAMP", fp=TBD)
p2.C("1u X2 305Vac", "ST_DAMP", "N", fp=TBD)
p2.part("Device:L", "L", "130uH 54Apk (L4)", {1: "ST_K", 2: "ST_L"}, fp=TBD, verify="custom: 2x E65/32/27 N87, 22 t litz")
hall(p2, "ACS772LCB-050B-PFF-T", "ST_L", "ST_A", "I_STAT", 50)
p2.group("DC link: 400 uF film, bleed resistors (bridge MOSFETs are on the gate-drive sheet; leg B midpoint is N)")
for _ in range(4):
    p2.C("100u 800V film", "DCP", "DCN", fp=TBD, mpn="B32778 series", mfr="TDK", verify=CAND)
prev = "DCP"
for k in range(4):
    nxt = "DCN" if k == 3 else f"BLEED{k+1}"
    p2.R("100k 2W", prev, nxt, fp=TBD)
    prev = nxt


# ------------------------------------------------------------------ gate-drive cells
def gate_cell(sh, tag, pwm, inm, sup, drain, source, n_dev, temp):
    vdd, com, vee = f"VDD_{sup}", f"COM_{sup}", f"VEE_{sup}"
    sh.group(f"Cell {tag}: PWM {pwm}, isolated supply {sup}, {n_dev} MOSFETs, drain {drain}, source {source}")
    sh.part("SST:UCC21750", "U", "UCC21750DWR",
            {15: "+3V3", 9: "DGND", 10: pwm, 11: inm, 12: "DRV_RDY", 13: "DRV_FLT_N", 14: "DRV_EN", 16: temp,
             5: vdd, 4: f"OH_{tag}", 6: f"OL_{tag}", 7: f"GATE_{tag}", 2: f"DES_{tag}", 1: f"AIN_{tag}", 3: com, 8: vee},
            mpn="UCC21750DWR", mfr="Texas Instruments", verify=MEM)
    sh.C("100n", "+3V3", "DGND")
    sh.C("10u 25V", vdd, com, fp=C1206)
    sh.C("100n 25V", vdd, com)
    sh.C("10u 25V", com, vee, fp=C1206)
    sh.C("100n 25V", com, vee)
    sh.R("2R2 1W", f"OH_{tag}", f"GATE_{tag}", fp=R2512)
    sh.R("1R0 1W", f"OL_{tag}", f"GATE_{tag}", fp=R2512)
    sh.R("10k", f"GATE_{tag}", com)
    sh.DZ("18V", f"GZ_{tag}", f"GATE_{tag}")
    sh.DZ("6V2", f"GZ_{tag}", com)
    sh.R("1k", f"DES_{tag}", f"DESA_{tag}", fp=R0805)
    sh.D("STTH112", f"DESA_{tag}", f"DESB_{tag}", mpn="STTH112A", mfr="STMicroelectronics", verify=CAND)
    sh.D("STTH112", f"DESB_{tag}", drain, mpn="STTH112A", mfr="STMicroelectronics", verify=CAND)
    sh.C("100p", f"DES_{tag}", com)
    sh.part("Device:Thermistor_NTC", "RT", "10k NTC", {1: f"AIN_{tag}", 2: com}, fp=TBD, mpn="NXFT15XH103FA2B", mfr="Murata", verify=CAND)
    sh.C("10n", f"AIN_{tag}", com)
    for i in range(1, n_dev + 1):
        sh.part("Transistor_FET:C3M0075120K", "Q", "C3M0040120K", {1: drain, 2: source, 3: f"KS_{tag}_{i}", 4: f"G_{tag}_{i}"}, **FET)
        sh.R("3R3", f"GATE_{tag}", f"G_{tag}_{i}", fp=R0805)
        sh.R("1R0", f"KS_{tag}_{i}", com, fp=R0805)


g1 = sheet("03_gatedrive_main_series", "Gate drive and MOSFETs: series switch Q1, Q2", "A0")
g2 = sheet("04_gatedrive_main_shunt", "Gate drive and MOSFETs: shunt switch Q3, Q4", "A0")
t = 0
for sh, defs in ((g1, (("Q1", "PWM_Q1", "VHV", "SRC_A", "A"), ("Q2", "PWM_Q2", "SW", "SRC_A", "A"))),
                 (g2, (("Q3", "PWM_Q3", "SW", "SRC_B", "B"), ("Q4", "PWM_Q4", "N", "SRC_B", "B")))):
    for name, pwm, drain, src, sup in defs:
        for s in "AB":
            gate_cell(sh, name + s, pwm, "DGND", sup, drain, src, 5, f"TEMP_{t}")
            t += 1
    sh.note("IN- is tied to DGND on the main chopper: all four switch groups must be allowed on together in the zero-crossing window, so no hardware interlock.\n"
            "Each MOSFET has its own 3R3 gate resistor and 1R0 Kelvin-source resistor.  COM of the isolated supply is the Kelvin-source star point.")
g3 = sheet("05_gatedrive_statcom", "Gate drive and MOSFETs: STATCOM bridge QA-QD", "A0")
for name, pwm, inm, drain, src, sup in (("QA", "PWM_QA", "PWM_QB", "DCP", "ST_A", "C"), ("QB", "PWM_QB", "PWM_QA", "ST_A", "DCN", "E"),
                                        ("QC", "PWM_QC", "PWM_QD", "DCP", "N", "D"), ("QD", "PWM_QD", "PWM_QC", "N", "DCN", "E")):
    gate_cell(g3, name, pwm, inm, sup, drain, src, 3, f"TEMP_{t}")
    t += 1
g3.note("STATCOM legs use IN- as a hardware interlock against the opposite switch of the same leg.")

# ------------------------------------------------------------------ sheet: controller
c = sheet("06_controller", "Controller and communications", "A0")
sn = sheet("07_sensing", "Isolated voltage sensing and temperatures", "A0")
c.group("Microcontroller (functional symbol: pin numbers are placeholders)")
mcu = {"EPWM1A": "PWM_Q1_M", "EPWM1B": "PWM_Q3_M", "EPWM2A": "PWM_Q2_M", "EPWM2B": "PWM_Q4_M", "EPWM3A": "PWM_QA_M", "EPWM3B": "PWM_QB_M",
       "EPWM4A": "PWM_QC_M", "EPWM4B": "PWM_QD_M", "TZ1": "DRV_FLT_N", "TZ2": "OV_TRIP_N", "GPIO_DRV_EN": "DRV_EN", "GPIO_DRV_RDY": "DRV_RDY",
       "ADC_I_L": "I_L", "ADC_I_HV": "I_HV", "ADC_I_STAT": "I_STAT", "ADC_V_HV": "V_HV", "ADC_V_LV": "V_LV", "ADC_V_DC": "V_DC",
       "ADC_V_NDET": "V_NDET", "ADC_T_L1": "T_L1", "ADC_T_L4": "T_L4", "ADC_T_AMB": "T_AMB", "VREFHI": "REF_3V0", "VREFLO": "DGND",
       "X1": "XTAL1", "X2": "XTAL2", "~{XRS}": "RESET_N", "MCAN_TX": "CAN_TXD", "MCAN_RX": "CAN_RXD", "SPIA_SIMO": "ETH_MOSI",
       "SPIA_SOMI": "ETH_MISO", "SPIA_CLK": "ETH_SCLK", "SPIA_STE": "ETH_CS_N", "GPIO_ETH_INT": "ETH_INT_N", "GPIO_ETH_RST": "ETH_RST_N",
       "ECAP1_TEMP": "TEMP_MUX", "GPIO_TMUX_S0": "TMUX_S0", "GPIO_TMUX_S1": "TMUX_S1", "GPIO_TMUX_S2": "TMUX_S2", "GPIO_TMUX_S3": "TMUX_S3",
       "I2CA_SDA": "I2C_SDA", "I2CA_SCL": "I2C_SCL", "GPIO_K3_ON": "K3_ON", "GPIO_FAN_PWM": "FAN_PWM", "ECAP2_FAN_TACH": "FAN_TACH",
       "GPIO_CB_A_OK": "CROWBAR_A_OK", "GPIO_CB_B_OK": "CROWBAR_B_OK", "GPIO_RATIO_SEL": "RATIO_SEL", "GPIO_LED_RUN": "LED_RUN",
       "GPIO_LED_FAULT": "LED_FAULT", "GPIO_LED_COMM": "LED_COMM", "SCIA_TX": "UART_TX", "SCIA_RX": "UART_RX", "TMS": "JTAG_TMS",
       "TCK": "JTAG_TCK", "TDI": "JTAG_TDI", "TDO": "JTAG_TDO", "VDDIO": "+3V3", "VDDA": "+3V3A", "VSS": "DGND", "VSSA": "DGND"}
c.part("SST:TMS320F280039C_functional", "U", "TMS320F280039CPZ", mcu, mpn="TMS320F280039CPZ", mfr="Texas Instruments", verify=PLACE)
for _ in range(6):
    c.C("100n", "+3V3", "DGND")
c.C("10u", "+3V3", "DGND", fp=C1206)
c.C("2.2u", "+3V3A", "DGND")
c.part("Device:Crystal", "Y", "20MHz", {1: "XTAL1", 2: "XTAL2"}, fp=TBD)
c.C("18p", "XTAL1", "DGND")
c.C("18p", "XTAL2", "DGND")
c.part("Power_Supervisor:TPS3839DBZ", "U", "TPS3839 3.08V", {1: "DGND", 2: "RESET_N", 3: "+3V3"}, verify="candidate supervisor (TPS3840 was the first choice; not in the KiCad library)")
c.R("10k", "RESET_N", "+3V3")
c.part("Reference_Voltage:REF3030", "U", "REF3030", {1: "+3V3A", 2: "REF_3V0", 3: "DGND"}, mpn="REF3030AIDBZR", mfr="Texas Instruments", verify=CAND)
c.C("1u", "REF_3V0", "DGND")
c.R("10k", "REF_3V0", "VMID")
c.R("10k", "VMID", "DGND")
c.C("1u", "VMID", "DGND")
c.group("PWM outputs: 33R series and 10k pull-down so every driver is off during reset")
for n in ("Q1", "Q2", "Q3", "Q4", "QA", "QB", "QC", "QD"):
    c.R("33R", f"PWM_{n}_M", f"PWM_{n}")
    c.R("10k", f"PWM_{n}", "DGND")
c.R("10k", "DRV_FLT_N", "+3V3")
c.R("10k", "DRV_RDY", "+3V3")
c.R("10k", "DRV_EN", "DGND")
c.R("10k", "OV_TRIP_N", "+3V3")


def iso_amp(tag, hi, lo, r_series, n_series, out):
    """Isolated amplifier with resistive divider and a unity-gain difference stage into the ADC."""
    sn.group(f"Isolated voltage sense {out}: {hi} to {lo}")
    prev = hi
    for k in range(n_series):
        nxt = f"{tag}_INP" if k == n_series - 1 else f"{tag}_D{k+1}"
        sn.R(r_series, prev, nxt, fp="Resistor_SMD:R_1206_3216Metric")
        prev = nxt
    sn.R("2k0 0.1%", f"{tag}_INP", f"{tag}_HG", fp=R0805)
    sn.R("1k", lo, f"{tag}_HG", fp="Resistor_SMD:R_1206_3216Metric")
    sn.part("Isolator_Analog:AMC3330", "U", "AMC3330DWER",
           {6: f"{tag}_INP", 7: f"{tag}_HG", 8: f"{tag}_HG", 2: f"{tag}_HG", 1: f"{tag}_HV1", 3: f"{tag}_HV1", 5: f"{tag}_HV2",
            16: "+3V3A", 12: "+3V3A", 15: "DGND", 9: "DGND", 13: f"{tag}_LDO", 11: f"{tag}_OP", 10: f"{tag}_ON"},
           mpn="AMC3330DWER", mfr="Texas Instruments", verify="library symbol; supply-pin wiring from memory - VERIFY against datasheet")
    sn.C("100n", f"{tag}_HV1", f"{tag}_HG")
    sn.C("100n", f"{tag}_HV2", f"{tag}_HG")
    sn.C("100n", f"{tag}_LDO", "DGND")
    sn.C("1u", "+3V3A", "DGND")
    sn.R("10k 0.1%", f"{tag}_OP", f"{tag}_P")
    sn.R("10k 0.1%", f"{tag}_P", "VMID")
    sn.R("10k 0.1%", f"{tag}_ON", f"{tag}_M")
    sn.R("10k 0.1%", f"{tag}_M", out)
    sn.C("1n", f"{tag}_P", f"{tag}_M")


OPA = dict(mpn="OPA2376AIDR", mfr="Texas Instruments", verify="candidate op amp (OPA2365 was the first choice; not in the KiCad library)")
pairs = [("VSH", "VHV", "N", "499k", 4, "V_HV"), ("VSL", "VLV", "N", "220k", 4, "V_LV"),
         ("VSD", "DCP", "DCN", "499k", 6, "V_DC"), ("VSN", "N", "PE", "1M", 2, "V_NDET")]
for k in range(0, 4, 2):
    a, b = pairs[k], pairs[k + 1]
    iso_amp(*a)
    iso_amp(*b)
    ref = sn.part("Amplifier_Operational:OPA2376xxD", "U", "OPA2376", {1: a[5], 2: f"{a[0]}_M", 3: f"{a[0]}_P"}, unit=1, fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", **OPA)
    sn.part("Amplifier_Operational:OPA2376xxD", "U", "OPA2376", {7: b[5], 6: f"{b[0]}_M", 5: f"{b[0]}_P"}, unit=2, ref=ref, fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", **OPA)
    sn.part("Amplifier_Operational:OPA2376xxD", "U", "OPA2376", {4: "DGND", 8: "+3V3A"}, unit=3, ref=ref, fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", **OPA)
    sn.C("100n", "+3V3A", "DGND")
sn.group("Temperatures: magnetics and ambient (NTC dividers), power-stage multiplexer")
for n in ("T_L1", "T_L4", "T_AMB"):
    sn.R("10k 1%", "+3V3A", n)
    sn.part("Device:Thermistor_NTC", "RT", "10k NTC", {1: n, 2: "DGND"}, fp=TBD, mpn="NXFT15XH103FA2B", mfr="Murata", verify=CAND)
    sn.C("100n", n, "DGND")
mux = {f"I{i}": f"TEMP_{i}" for i in range(12)}
mux.update({f"I{i}": "DGND" for i in range(12, 16)})
mux.update({"S0": "TMUX_S0", "S1": "TMUX_S1", "S2": "TMUX_S2", "S3": "TMUX_S3", "COM": "TEMP_MUX", "~{E}": "DGND", "VCC": "+3V3", "GND": "DGND"})
sn.part("74xx:CD74HC4067M", "U", "CD74HC4067M", mux, mpn="CD74HC4067M96", mfr="Texas Instruments", verify=CAND)
sn.C("100n", "+3V3", "DGND")
c.group("CAN FD (isolated)")
c.part("Interface_CAN_LIN:ISOW1044", "U", "ISOW1044DFMR",
       {"VIO": "+3V3", "TXD": "CAN_TXD", "RXD": "CAN_RXD", "STB": "DGND", "GNDIO": "DGND", "EN/FLT": "CAN_EN", "VDD": "+5V", "GND1": "DGND",
        "GND2": "CAN_GND", "VISOOUT": "CAN_VISO", "VISOIN": "CAN_VISO", "VSIN": "CAN_VISO", "GISOIN": "CAN_GND", "CANL": "CANL", "CANH": "CANH"},
       mpn="ISOW1044DFMR", mfr="Texas Instruments", verify="library symbol; pin functions as wired here from memory - VERIFY")
c.R("10k", "CAN_EN", "+3V3")
c.C("10u", "+5V", "DGND", fp=C1206)
c.C("100n", "+3V3", "DGND")
c.C("10u", "CAN_VISO", "CAN_GND", fp=C1206)
c.R("60R4", "CANH", "CAN_TERM", fp=R0805)
c.R("60R4", "CAN_TERM", "CAN_TJ", fp=R0805)
c.part("Jumper:Jumper_2_Open", "JP", "CAN termination", {1: "CAN_TJ", 2: "CANL"}, fp=TBD)
c.C("4.7n", "CAN_TERM", "CAN_GND")
c.part("Device:D_TVS", "D", "CAN TVS 24V", {1: "CANH", 2: "CAN_GND"}, fp="Diode_SMD:D_SOD-323")
c.part("Device:D_TVS", "D", "CAN TVS 24V", {1: "CANL", 2: "CAN_GND"}, fp="Diode_SMD:D_SOD-323")
c.part("Connector_Generic:Conn_01x04", "J", "CAN", {1: "CANH", 2: "CANL", 3: "CAN_GND", 4: "PE"}, fp=TBD)
c.group("Ethernet")
eth = {"TXN": "ETH_TXN", "TXP": "ETH_TXP", "RXN": "ETH_RXN", "RXP": "ETH_RXP", "AVDD": "+3V3_ETH", "AGND": "DGND", "VDD": "+3V3", "GND": "DGND",
       "EXRES1": "ETH_EXRES", "TOCAP": "ETH_TOCAP", "1V2O": "ETH_1V2", "XI/CLKIN": "ETH_XI", "XO": "ETH_XO", "~{SCS}": "ETH_CS_N", "SCLK": "ETH_SCLK",
       "MISO": "ETH_MISO", "MOSI": "ETH_MOSI", "~{INT}": "ETH_INT_N", "~{RST}": "ETH_RST_N", "PMODE0": "+3V3", "PMODE1": "+3V3", "PMODE2": "+3V3",
       "RSVD": "DGND", "LINKLED": "ETH_LED_LINK", "ACTLED": "ETH_LED_ACT"}
c.part("Interface_Ethernet:W5500", "U", "W5500", eth, mpn="W5500", mfr="WIZnet", verify="library symbol; strap and reserved-pin wiring from memory - VERIFY against reference design")
c.part("Device:FerriteBead", "FB", "600R@100MHz", {1: "+3V3", 2: "+3V3_ETH"}, fp="Inductor_SMD:L_0805_2012Metric")
for _ in range(4):
    c.C("100n", "+3V3_ETH", "DGND")
c.C("10u", "+3V3_ETH", "DGND", fp=C1206)
c.R("12k4 1%", "ETH_EXRES", "DGND")
c.C("4.7u", "ETH_TOCAP", "DGND")
c.C("10n", "ETH_1V2", "DGND")
c.part("Device:Crystal", "Y", "25MHz", {1: "ETH_XI", 2: "ETH_XO"}, fp=TBD)
c.C("18p", "ETH_XI", "DGND")
c.C("18p", "ETH_XO", "DGND")
c.part("Connector:RJ45_Hanrun_HR911105A_Horizontal", "J", "RJ45 with magnetics",
       {"TD+": "ETH_TXP", "TD-": "ETH_TXN", "RD+": "ETH_RXP", "RD-": "ETH_RXN", "TCT": "ETH_CT", "RCT": "ETH_CT", "SH": "PE"},
       mpn="HR911105A", mfr="HanRun", verify="library symbol; LED pins left unconnected; termination network per WIZnet reference design to be added")
c.C("100n", "ETH_CT", "DGND")
c.R("330R", "ETH_LED_LINK", "ETH_LL")
c.part("Device:LED", "D", "LINK", {1: "DGND", 2: "ETH_LL"}, fp="LED_SMD:LED_0603_1608Metric")
c.R("330R", "ETH_LED_ACT", "ETH_LA")
c.part("Device:LED", "D", "ACT", {1: "DGND", 2: "ETH_LA"}, fp="LED_SMD:LED_0603_1608Metric")
c.group("Memory, clock, crowbar status, fans, indicators, service connectors")
c.part("Memory_EEPROM:24LC256", "U", "24LC256", {"A0": "DGND", "A1": "DGND", "A2": "DGND", "GND": "DGND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "WP": "DGND", "VCC": "+3V3"},
       fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", mpn="24LC256-I/SN", mfr="Microchip", verify=CAND)
c.part("Timer_RTC:PCF8563T", "U", "PCF8563T", {"OSCI": "RTC_XI", "OSCO": "RTC_XO", "VSS": "DGND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "VDD": "+3V3"},
       verify="candidate RTC (RV-3028 was the first choice; not in the KiCad library)")
c.part("Device:Crystal", "Y", "32.768kHz", {1: "RTC_XI", 2: "RTC_XO"}, fp=TBD)
c.R("2k2", "I2C_SDA", "+3V3")
c.R("2k2", "I2C_SCL", "+3V3")
c.C("100n", "+3V3", "DGND")
for ab in "AB":
    c.part("Isolator:TLP291", "U", "TLP291", {1: f"CB{ab}_MON_A", 2: f"CB{ab}_MON_K", 3: "DGND", 4: f"CROWBAR_{ab}_OK"}, mpn="TLP291", mfr="Toshiba",
           verify="pin roles assumed 1=anode 2=cathode 3=emitter 4=collector - VERIFY")
    c.R("10k", f"CROWBAR_{ab}_OK", "+3V3")
c.part("Transistor_FET:BSS138", "Q", "BSS138", {1: "FAN_GATE", 2: "DGND", 3: "FAN_NEG"})
c.R("100R", "FAN_PWM", "FAN_GATE")
c.R("10k", "FAN_GATE", "DGND")
for _ in range(2):
    c.part("Connector_Generic:Conn_01x04", "J", "FAN 12V", {1: "FAN_NEG", 2: "+12V", 3: "FAN_TACH", 4: "FAN_PWM"}, fp=TBD)
c.R("10k", "FAN_TACH", "+3V3")
for n in ("RUN", "FAULT", "COMM"):
    c.R("1k", f"LED_{n}", f"LED_{n}_A")
    c.part("Device:LED", "D", n, {1: "DGND", 2: f"LED_{n}_A"}, fp="LED_SMD:LED_0603_1608Metric")
c.part("Jumper:Jumper_2_Open", "JP", "RATIO 277/230", {1: "RATIO_SEL", 2: "DGND"}, fp=TBD)
c.R("10k", "RATIO_SEL", "+3V3")
c.part("Connector_Generic:Conn_02x07_Odd_Even", "J", "JTAG (XDS 14-pin)",
       {1: "JTAG_TMS", 2: "DGND", 3: "JTAG_TDI", 4: "DGND", 5: "+3V3", 7: "JTAG_TDO", 8: "DGND", 9: "JTAG_TCK", 10: "DGND", 11: "JTAG_TCK", 12: "DGND"},
       fp=TBD, verify="header pin order from memory of the TI 14-pin JTAG header - VERIFY")
c.part("Connector_Generic:Conn_01x04", "J", "Service UART (use an isolated adapter)", {1: "+3V3", 2: "UART_TX", 3: "UART_RX", 4: "DGND"}, fp=TBD)

# ------------------------------------------------------------------ sheet: auxiliary power
a = sheet("08_aux_power", "Auxiliary power and rails", "A1")
a.group("Three-input rectifier: the supply starts from whichever port is live")
a.part("Device:Fuse", "F", "1A 600V", {1: "VHV", 2: "AUX_H"}, fp=TBD, mpn="KLKD001", mfr="Littelfuse", verify=CAND)
a.part("Device:Fuse", "F", "1A 600V", {1: "VLV", 2: "AUX_L"}, fp=TBD, mpn="KLKD001", mfr="Littelfuse", verify=CAND)
for n in ("AUX_H", "AUX_L", "N"):
    a.part("Diode:1N5408", "D", "1N5408", {1: "AUX_P", 2: n}, fp="Diode_THT:D_DO-201AD_P15.24mm_Horizontal")
    a.part("Diode:1N5408", "D", "1N5408", {1: n, 2: "AUX_M"}, fp="Diode_THT:D_DO-201AD_P15.24mm_Horizontal")
a.part("Device:Varistor", "RV", "320Vac", {1: "AUX_P", 2: "AUX_M"}, fp=TBD, mpn="V320LA20AP", mfr="Littelfuse", verify=CAND)
a.group("Isolated 12 V supply (reinforced)")
a.part("Converter_ACDC:IRM-20-12", "PS", "IRM-20-12", {"AC/L": "AUX_P", "AC/N": "AUX_M", "+Vo": "+12V", "-Vo": "DGND"},
       mpn="IRM-20-12", mfr="Mean Well", verify="library symbol; fed with rectified DC - confirm DC input range and no-load loss")
a.part("Device:C_Polarized", "C", "470u 25V", {1: "+12V", 2: "DGND"}, fp=TBD)
a.part("Device:D_TVS", "D", "SMBJ15A", {1: "+12V", 2: "DGND"}, fp="Diode_SMD:D_SMB")
a.R("0R (single-point bond)", "DGND", "PE", fp=R0805)
a.group("Isolated gate-drive supplies (reinforced): +15 V / -5 V")
for sup, what in (("A", "Q1, Q2"), ("B", "Q3, Q4"), ("C", "QA"), ("D", "QC"), ("E", "QB, QD")):
    a.part("Converter_DCDC:MGJ2D121505SC", "PS", "MGJ2D121505SC", {1: "+12V", 2: "DGND", 7: f"VDD_{sup}", 6: f"COM_{sup}", 5: f"VEE_{sup}"},
           mpn="MGJ2D121505SC", mfr="Murata", verify=f"library symbol; supplies drivers of {what}; -5 V off-state to be confirmed against the MOSFET datasheet")
    a.C("4.7u 25V", "+12V", "DGND", fp=C1206)
    a.C("4.7u 25V", f"VDD_{sup}", f"COM_{sup}", fp=C1206)
    a.C("4.7u 25V", f"COM_{sup}", f"VEE_{sup}", fp=C1206)
a.group("Logic rails: +5 V and +3V3 (buck), +3V3A (LDO)")
for rail, rtop, rbot, sw in (("+5V", "100k", "13k3", "A"), ("+3V3", "100k", "22k1", "B")):
    a.part("Regulator_Switching:TPS54202DDC", "U", "TPS54202", {"GND": "DGND", "SW": f"SW_{sw}", "VIN": "+12V", "FB": f"FB_{sw}", "EN": f"EN_{sw}", "BOOT": f"BOOT_{sw}"},
           mpn="TPS54202DDCR", mfr="Texas Instruments", verify="library symbol; feedback divider assumes 0.596 V reference - VERIFY")
    a.R("100k", "+12V", f"EN_{sw}")
    a.C("100n", f"BOOT_{sw}", f"SW_{sw}")
    a.part("Device:L", "L", "10uH 3A", {1: f"SW_{sw}", 2: rail}, fp=TBD)
    a.R(rtop + " 1%", rail, f"FB_{sw}")
    a.R(rbot + " 1%", f"FB_{sw}", "DGND")
    a.C("10u 25V", "+12V", "DGND", fp=C1206)
    a.C("22u", rail, "DGND", fp=C1206)
    a.C("22u", rail, "DGND", fp=C1206)
a.part("Regulator_Linear:LP5907MFX-3.3", "U", "LP5907-3.3", {"IN": "+5V", "GND": "DGND", "EN": "+5V", "OUT": "+3V3A"}, verify="candidate LDO for the analog rail")
a.C("1u", "+5V", "DGND")
a.C("1u", "+3V3A", "DGND")

# ------------------------------------------------------------------ sheet: protection
pr = sheet("09_protection", "Protection hardware on the 120 V port (UNVALIDATED first-pass circuits)", "A1")
SCR = dict(fp="Package_TO_SOT_THT:TO-247-3_Vertical", mpn="VS-70TPS12PBF", mfr="Vishay", verify=CAND + "; pin order K-A-G assumed - VERIFY")
pr.group("Crowbar A: antiparallel SCR pair, passive SIDAC trip")
pr.part("Device:Q_SCR_KAG", "TH", "70A 1200V", {"A": "VLV", "K": "N", "G": "G_TH1"}, **SCR)
pr.part("Device:Q_SCR_KAG", "TH", "70A 1200V", {"A": "N", "K": "VLV", "G": "G_TH2"}, **SCR)
pr.part("Device:DIAC", "D", "SIDAC 110V", {1: "VLV", 2: "TA_1"}, fp=TBD, mpn="K1100G", mfr="Littelfuse", verify=CAND + "; symbol is a DIAC")
pr.part("Device:DIAC", "D", "SIDAC 110V", {1: "TA_1", 2: "TA_2"}, fp=TBD, mpn="K1100G", mfr="Littelfuse", verify=CAND + "; symbol is a DIAC")
pr.R("47R 5W", "TA_2", "TA_P", fp=TBD)
pr.part("Device:Transformer_1P_2S", "T", "pulse 1:1:1 reinforced", {"AA": "TA_P", "AB": "N", "SA": "TA_S1", "SB": "N", "SC": "TA_S2", "SD": "VLV"}, fp=TBD, verify="custom part")
pr.D("1N4007", "TA_S1", "G_TH1")
pr.R("100R", "G_TH1", "N", fp=R0805)
pr.D("1N4007", "TA_S2", "G_TH2")
pr.R("100R", "G_TH2", "VLV", fp=R0805)
pr.group("Crowbar B: antiparallel SCR pair, self-powered comparator trip")
pr.part("Device:Q_SCR_KAG", "TH", "70A 1200V", {"A": "VLV", "K": "N", "G": "G_TH3"}, **SCR)
pr.part("Device:Q_SCR_KAG", "TH", "70A 1200V", {"A": "N", "K": "VLV", "G": "G_TH4"}, **SCR)
for an, ca in (("VLV", "TB_P"), ("N", "TB_P"), ("TB_M", "VLV"), ("TB_M", "N")):
    pr.D("1N4007", an, ca)
pr.R("100k 2W", "TB_P", "TB_R1", fp=TBD)
pr.R("100k 2W", "TB_R1", "TB_VR", fp=TBD)
pr.DZ("10V", "TB_M", "TB_VR")
pr.C("10u 25V", "TB_VR", "TB_M", fp=C1206)
pr.R("1M", "TB_P", "TB_D1", fp="Resistor_SMD:R_1206_3216Metric")
pr.R("1M", "TB_D1", "TB_SENSE", fp="Resistor_SMD:R_1206_3216Metric")
pr.R("23k2 1%", "TB_SENSE", "TB_M")
pr.C("1n", "TB_SENSE", "TB_M")
pr.R("10k", "TB_VR", "TB_REF")
pr.part("Reference_Voltage:TL431DBZ", "U", "TL431", {"K": "TB_REF", "REF": "TB_REF", "A": "TB_M"}, verify="2.495 V reference; threshold about 215 V peak with the divider shown")
pr.part("Comparator:LMV7219M5", "U", "LMV7219", {"V+": "TB_VR", "V-": "TB_M", "+": "TB_SENSE", "-": "TB_REF", 1: "TB_OUT"},
        verify="candidate comparator (TLV3011 was the first choice; not in the KiCad library); supply range to be checked against the 10 V rail")
pr.part("Transistor_FET:IRLML2060", "Q", "IRLML2060", {1: "TB_OUT", 2: "TB_M", 3: "TB_DRV"}, verify=CAND)
pr.part("Device:Transformer_1P_2S", "T", "pulse 1:1:1 reinforced", {"AA": "TB_VR", "AB": "TB_DRV", "SA": "TB_S1", "SB": "N", "SC": "TB_S2", "SD": "VLV"}, fp=TBD, verify="custom part")
pr.D("1N4007", "TB_S1", "G_TH3")
pr.R("100R", "G_TH3", "N", fp=R0805)
pr.D("1N4007", "TB_S2", "G_TH4")
pr.R("100R", "G_TH4", "VLV", fp=R0805)
pr.group("Status to the controller (optocouplers are on the controller sheet)")
pr.R("220k 1W", "VLV", "CBA_R", fp=TBD)
pr.R("220k 1W", "CBA_R", "CBA_MON_A", fp=TBD)
pr.D("1N4148W", "CBA_MON_K", "CBA_MON_A", fp="Diode_SMD:D_SOD-123")
pr.R("0R", "CBA_MON_K", "N", fp=R0805)
pr.R("10k", "TB_VR", "CBB_MON_A")
pr.R("0R", "CBB_MON_K", "TB_M", fp=R0805)
pr.note("These two trip circuits are a first-pass capture of the intended behaviour.  They are safety functions: design, simulate and test them before use.\n"
        "Fuse coordination (TH1-TH4 against F1 80 A and F2 150 A let-through energy) has not been calculated.")

# ------------------------------------------------------------------ root sheet and files
root = Sheet(kigen.PROJECT, "10 kVA non-isolated block with STATCOM - sheet index", "A3", page="1")
root.uuid = kigen.ROOT_UUID
root.items.append('(text "GENERATED DRAFT.  Part numbers are candidates; symbols in library SST have unverified or placeholder pin numbers.\\nConnectivity is by global net label on every pin: there are no drawn wires.  See README.md in this folder." '
                  f'(at 30 40 0) (effects (font (size 2 2)) (justify left bottom)) (uuid {kigen.uid()}))')

for sh in sheets:
    open(os.path.join(OUT, sh.fname + ".kicad_sch"), "w").write(sh.text())
open(os.path.join(OUT, kigen.PROJECT + ".kicad_sch"), "w").write(root.text(root_sheets=sheets))
open(os.path.join(OUT, "sst.kicad_sym"), "w").write(
    "(kicad_symbol_lib (version 20220914) (generator sst_gen)\n" + "\n".join("  " + sexpdata.dumps(s) for s in kigen.CUSTOM.values()) + "\n)\n")
open(os.path.join(OUT, "sym-lib-table"), "w").write('(sym_lib_table\n  (lib (name "SST")(type "KiCad")(uri "${KIPRJMOD}/sst.kicad_sym")(options "")(descr "Project symbols - unverified pin numbers"))\n)\n')
json.dump({"meta": {"filename": kigen.PROJECT + ".kicad_pro", "version": 1}, "sheets": [], "text_variables": {}},
          open(os.path.join(OUT, kigen.PROJECT + ".kicad_pro"), "w"), indent=2)

# ------------------------------------------------------------------ BOM and connectivity report from the generator's own data
parts = {}
for fname, ref, value, lib_id, fp, mpn, mfr, verify, netmap in kigen.ALL_PARTS:
    parts.setdefault(ref, (fname, ref, value, lib_id, fp, mpn, mfr, verify))
with open(os.path.join(OUT, "bom.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["sheet", "reference", "value", "symbol", "footprint", "mpn", "manufacturer", "verify"])
    w.writerows(sorted(parts.values(), key=lambda r: (r[0], r[1])))
nets = {}
for fname, ref, value, lib_id, fp, mpn, mfr, verify, netmap in kigen.ALL_PARTS:
    for pin, net in netmap.items():
        nets.setdefault(net, []).append(f"{ref}.{pin}")
single = sorted(n for n, v in nets.items() if len(v) < 2)
with open(os.path.join(OUT, "nets.txt"), "w") as fh:
    for n in sorted(nets):
        fh.write(f"{n}: {' '.join(nets[n])}\n")
print(f"{len(sheets)} sheets, {len(parts)} components, {len(nets)} nets, {sum(len(v) for v in nets.values())} pin connections")
print("nets with a single connection:", single if single else "none")
