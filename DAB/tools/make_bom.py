#!/usr/bin/env python3
"""Writes docs/bom_full.csv for the 10 kVA non-isolated unit with STATCOM.
Part numbers are candidates from memory; the 'verified' column records what has
actually been checked (nothing against a datasheet so far)."""
import csv
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "bom_full.csv")
V = "no - candidate from memory"
P = "price anchored to distributor listing; ratings not checked"
C = "custom part - specification only"
rows = [
    # sheet, refs, qty, description, value, manufacturer, candidate MPN, status
    (1, "Q1-Q4 (4 groups x 10)", 40, "SiC MOSFET 1200 V 40 mohm TO-247-4", "", "Wolfspeed", "C3M0040120K", P),
    (2, "QA-QD (4 positions x 3)", 12, "SiC MOSFET 1200 V 40 mohm TO-247-4", "", "Wolfspeed", "C3M0040120K", P),
    (1, "L1", 1, "Chopper inductor, 3 stacked E100/60/28 N97, 8 t of 80 mm2 litz, 11 mm total gap", "16 uH, 296 A pk", "TDK cores", "B66371 series core sets (x3)", C),
    (2, "L4", 1, "STATCOM inductor, 2 stacked E65/32/27 N87, 22 t litz", "130 uH, 54 A pk", "TDK cores", "B66387 series core sets (x2)", C),
    (1, "L2, L3", 2, "Common-mode choke, nanocrystalline, 2 windings", "about 1 mH, 90 A / 170 A pk, <1 mohm per winding", "", "", C),
    (1, "C1", 1, "AC film capacitor, high ripple current", "10 uF, 400 Vac class", "KEMET", "C4AF series", V),
    (1, "C1b", 2, "Film snubber capacitor at the switches", "0.47 uF 1 kV", "WIMA", "FKP1 series", V),
    (1, "C2", 2, "AC film capacitor", "10 uF, 300 Vac class (2 in parallel)", "KEMET", "C4AF series", V),
    (1, "C3, C4", 2, "X2 safety capacitor", "2.2 uF 305 Vac", "TDK", "B32924 series", V),
    (2, "C5", 1, "X2 safety capacitor + 2R2/1 uF damping branch", "4.7 uF 305 Vac", "TDK", "B32926 series", V),
    (2, "C6", 4, "DC-link film capacitor", "100 uF 700-800 V", "TDK", "B32778 series", V),
    (1, "RV1", 1, "Thermally protected MOV", "320 Vac", "Littelfuse", "TMOV20RP320E", V),
    (1, "RV2", 1, "MOV", "150 Vac", "Littelfuse", "V150LA20AP", V),
    (5, "RV3", 1, "MOV, aux supply input", "320 Vac", "Littelfuse", "V320LA20AP", V),
    (1, "F1", 1, "Class J time-delay fuse + holder", "80 A 600 V", "Eaton Bussmann", "LPJ-80SP", V),
    (1, "F2", 1, "Class J time-delay fuse + holder", "150 A 600 V", "Eaton Bussmann", "LPJ-150SP", V),
    (2, "F3", 1, "Class J time-delay fuse + holder", "50 A 600 V", "Eaton Bussmann", "LPJ-50SP", V),
    (5, "F4, F5", 2, "Midget fuse + holder", "1 A 600 V", "Littelfuse", "KLKD001", V),
    (2, "K3", 1, "Power relay, 12 V coil", "50 A 277 Vac", "Omron", "G9KA family", V),
    (2, "R1", 1, "Pre-charge resistor, pulse rated wirewound", "47R 50 W", "", "", V),
    (3, "U_GD1a-4b, U_GDA-D", 12, "Isolated gate driver with DESAT and isolated analog channel", "", "Texas Instruments", "UCC21750DWR", V),
    (3, "PS_A-PS_E", 5, "Isolated DC-DC 2 W, +15 V / -3 V, reinforced", "12 V in", "RECOM", "R12P21503D", V),
    (3, "R_ON", 12, "Gate turn-on resistor", "2.2R 1 W", "", "", ""),
    (3, "R_OFF", 12, "Gate turn-off resistor", "1.0R 1 W", "", "", ""),
    (3, "R_G", 52, "Per-device gate resistor + ferrite bead", "3.3R 0.5 W", "", "", ""),
    (3, "D_DESAT", 24, "Ultrafast HV diode", "1200 V 1 A", "STMicroelectronics", "STTH112", V),
    (3, "DZ", 24, "Gate clamp zener pair", "18 V and 6.2 V", "", "BZX84 series", V),
    (3, "RT1-RT12", 12, "NTC thermistor, lead type", "10k B3380", "Murata", "NXFT15XH103FA2B", V),
    (4, "U1", 1, "Microcontroller, C2000, 100-pin", "", "Texas Instruments", "TMS320F280039CPZ", V),
    (4, "U10-U12, U16", 4, "Isolated amplifier with integrated DC-DC, reinforced", "+/-1 V input", "Texas Instruments", "AMC3330DWER", V),
    (4, "U13", 1, "Hall current sensor, 100 A bidirectional, 3.3 V", "", "Allegro", "ACS772LCB-100B-PFF-T", V),
    (4, "U14", 1, "Hall current sensor, 200 A bidirectional, 3.3 V", "", "Allegro", "ACS772ECB-200B-PFF-T", V),
    (4, "U15", 1, "Hall current sensor, 50 A bidirectional, 3.3 V", "", "Allegro", "ACS772LCB-050B-PFF-T", V),
    (4, "U17, U18", 2, "Dual op amp, RRIO, for ADC drive", "", "Texas Instruments", "OPA2365AIDR", V),
    (4, "U19", 1, "Voltage reference", "3.0 V", "Texas Instruments", "REF3030AIDBZR", V),
    (4, "U20", 1, "Isolated CAN FD transceiver with integrated DC-DC", "", "Texas Instruments", "ISOW1044DFMR", V),
    (4, "U21", 1, "Ethernet controller, SPI", "", "WIZnet", "W5500", V),
    (4, "J2", 1, "RJ45 with integrated magnetics", "", "HanRun", "HR911105A", V),
    (4, "U22", 1, "16:1 analog/digital multiplexer", "", "Texas Instruments", "CD74HC4067M96", V),
    (4, "U23", 1, "I2C EEPROM", "256 kbit", "Microchip", "24LC256-I/SN", V),
    (4, "U26", 1, "Real-time clock", "", "Micro Crystal", "RV-3028-C7", V),
    (4, "U27", 1, "Reset supervisor", "3.3 V", "Texas Instruments", "TPS3840 series", V),
    (4, "U24, U25", 2, "Optocoupler", "", "Toshiba", "TLP291", V),
    (4, "Q20, Q21", 2, "N-MOSFET, logic level", "50 V", "onsemi", "BSS138", V),
    (4, "Y1, Y2", 2, "Crystal", "20 MHz, 25 MHz", "", "", ""),
    (5, "PS1", 1, "AC-DC module, 30 W, 12 V, 85-305 Vac", "", "Mean Well", "IRM-30-12", V),
    (5, "D1-D6", 6, "Rectifier diode", "1000 V 3 A", "", "1N5408", V),
    (5, "U30", 1, "Buck regulator 12 V to 5 V", "2 A", "Texas Instruments", "TPS54202DDCR", V),
    (5, "U31, U32", 2, "LDO 3.3 V", "300 mA", "Texas Instruments", "TPS7A2033PDBVR", V),
    (5, "D30", 1, "TVS on +12 V", "15 V", "", "SMBJ15A", V),
    (5, "FAN1, FAN2", 2, "Fan 60 mm 12 V, PWM + tach", "", "", "", ""),
    (6, "TH1-TH4", 4, "SCR, crowbar", "1200 V 70 A", "Vishay", "VS-70TPS12PBF", V),
    (6, "SD1, SD2", 2, "SIDAC, trip A", "about 110 V each", "Littelfuse", "K1100G", V),
    (6, "T1, T2", 2, "Gate pulse transformer 1:1:1, reinforced", "", "", "", C),
    (6, "U40", 1, "Comparator with reference, trip B", "", "Texas Instruments", "TLV3011AIDBVR", V),
    (6, "Q40", 1, "N-MOSFET, trip B pulse driver", "30 V", "Infineon", "IRLML2803", V),
    (6, "R_DIS", 8, "Discharge resistors", "150k 2 W, 47k 3 W", "", "", ""),
    (0, "HS1", 1, "Heatsink, extruded aluminium, about 2.5 kg, insulating pads for 52 TO-247", "", "", "", C),
    (0, "PCB1-PCB3", 3, "Power board (4-layer, 3 oz), STATCOM board, controller board", "", "", "", C),
]
with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["sheet", "reference", "qty", "description", "value", "manufacturer", "candidate_part_number", "verified"])
    w.writerows(rows)
print(f"{len(rows)} lines, {sum(r[2] for r in rows)} parts (excluding small passives not itemised) -> {OUT}")
