"""Manufacturer part numbers for the parts list.  Checked against the JLCPCB/LCSC catalogue and distributor listings by
../tools/parts_check.py (results in ../docs/parts_stock.csv and ../docs/PARTS.md).

BY_VALUE: (value, footprint name) -> (part number, manufacturer), for parts the schematic generator gives no number.
REPLACE:  number written in the generator -> (orderable number, manufacturer), where the generator's number was a family or incomplete.
A number in brackets is not a catalogue part (custom magnetics, hardware).
"""
Y, S = "YAGEO", "Samsung Electro-Mechanics"
R06 = lambda code: (f"RC0603FR-07{code}L", Y)
BY_VALUE = {
    # ceramic capacitors
    ("1n", "C_0603_1608Metric"): ("CL10B102KB8NNNC", S), ("100n", "C_0603_1608Metric"): ("CL10B104KB8NNNC", S), ("10n", "C_0603_1608Metric"): ("CL10B103KB8NNNC", S),
    ("22p", "C_0603_1608Metric"): ("CL10C220JB8NNNC", S), ("18p", "C_0603_1608Metric"): ("CL10C180JB8NNNC", S), ("1u", "C_0603_1608Metric"): ("CL10A105KB8NNNC", S),
    ("2.2u", "C_0603_1608Metric"): ("CL10A225KO8NNNC", S), ("4.7n", "C_0603_1608Metric"): ("CL10B472KB8NNNC", S),
    ("10u 35V", "C_1206_3216Metric"): ("CL31A106KBHNNNE", S), ("10u 25V", "C_1206_3216Metric"): ("CL31A106KAHNNNE", S), ("10u", "C_1206_3216Metric"): ("CL31A106KAHNNNE", S),
    ("4.7u 25V", "C_1206_3216Metric"): ("CL31A475KBHNNNE", S), ("4.7u 35V", "C_1206_3216Metric"): ("CL31A475KBHNNNE", S), ("22u", "C_1206_3216Metric"): ("CL31A226KAHNNNE", S),
    ("4.7n Y2", "C_Disc_D10.5mm_W5.0mm_P10.00mm"): ("CD45-E2GA472M-NKA", "TDK"),
    ("1u X2 305Vac", "C_Rect_L31.5mm_W13.0mm_P27.50mm_MKS4"): ("B32924C3105M000", "TDK"),
    ("470u 25V", "CP_Radial_D10.0mm_P5.00mm"): ("25ZLH470MEFC10X12.5", "Rubycon"),
    # diodes, LEDs
    ("20V", "D_SOD-123"): ("BZT52C20", "TWGMC"), ("5V1", "D_SOD-123"): ("BZT52C5V1", "MDD"), ("10 V", "D_SOD-123"): ("BZT52C10", "MDD"),
    ("1N4148W", "D_SOD-123"): ("1N4148W-7-F", "Diodes Incorporated"), ("TVS 24 V", "D_SOD-323"): ("SD24C", "MDD"), ("1N5408", "D_DO-201AD_P15.24mm_Horizontal"): ("1N5408", "MDD"),
    ("SMBJ15A", "D_SMB"): ("SMBJ15A", "MDD"), ("1N4007", "D_SMA"): ("M7", "MDD"),
    ("ECRUN", "LED_0603_1608Metric"): ("XL-1608UGC-04", "XINGLIGHT"), ("ECL0", "LED_0603_1608Metric"): ("XL-1608UGC-04", "XINGLIGHT"), ("ECL1", "LED_0603_1608Metric"): ("XL-1608UGC-04", "XINGLIGHT"),
    ("RUN", "LED_0603_1608Metric"): ("XL-1608UGC-04", "XINGLIGHT"), ("ECERR", "LED_0603_1608Metric"): ("XL-1608SURC-06", "XINGLIGHT"), ("FAULT", "LED_0603_1608Metric"): ("XL-1608SURC-06", "XINGLIGHT"),
    ("COMM", "LED_0603_1608Metric"): ("XL-1608UYC-06", "XINGLIGHT"),
    # inductive, connectors
    ("600R@100MHz", "L_0805_2012Metric"): ("BLM21PG601SN1D", "Murata"), ("10 uH 3 A", "L_12x12mm_H8mm"): ("SRR1260-100M", "Bourns"),
    ("PinSocket_2x03_P2.54mm_Vertical",): ("PM254-2-03-Z-8.5", "HCTL"), ("PinSocket_2x06_P2.54mm_Vertical",): ("PM254-2-06-Z-8.5", "HCTL"), ("PinSocket_2x13_P2.54mm_Vertical",): ("PM254-2-13-Z-8.5", "HCTL"),
    ("PinHeader_2x03_P2.54mm_Horizontal",): ("PZ254-2-03-W-8.5", "HCTL"), ("PinHeader_2x06_P2.54mm_Horizontal",): ("PZ254-2-06-W-8.5", "HCTL"), ("PinHeader_2x13_P2.54mm_Horizontal",): ("PZ254-2-13-W-8.5", "HCTL"),
    ("PinHeader_1x04_P2.54mm_Vertical",): ("PZ254V-11-04P", "XFCN"), ("PinHeader_1x02_P2.54mm_Vertical",): ("PZ254V-11-02P", "XFCN"), ("PinHeader_2x07_P2.54mm_Vertical",): ("PZ254V-12-14P", "XFCN"),
    ("Term_M6",): ("(M6 bolt through a plated pad)", ""), ("PulseXfmr_6",): ("(custom, to winding specification)", ""),
    # transistors, small ICs, crystals
    ("BSS138", "SOT-23"): ("BSS138", "CJ (Changjing)"), ("IRLML2060", "SOT-23"): ("IRLML2060TRPBF", "Infineon"), ("TPS3839 3.08V", "SOT-23"): ("TPS3839G33DBZR", "Texas Instruments"),
    ("LP5907-3.3", "SOT-23-5"): ("LP5907MFX-3.3/NOPB", "Texas Instruments"), ("TL431", "SOT-23"): ("TL431AIDBZR", "Texas Instruments"), ("LMV7219", "SOT-23-5"): ("LMV7219M5X/NOPB", "Texas Instruments"),
    ("PCF8563T", "SOIC-8_3.9x4.9mm_P1.27mm"): ("PCF8563T/5,518", "NXP"), ("20 MHz", "Crystal_SMD_HC49-SD"): ("X49SM20MSD2SC", "YXC"),
    ("32.768 kHz", "Crystal_SMD_3215-2Pin_3.2x1.5mm"): ("Q13FC13500004", "Seiko Epson"),
    # resistors
    ("1k", "R_0603_1608Metric"): R06("1K"), ("10k", "R_0603_1608Metric"): R06("10K"), ("10k 1%", "R_0603_1608Metric"): R06("10K"), ("100R", "R_0603_1608Metric"): R06("100R"),
    ("33R", "R_0603_1608Metric"): R06("33R"), ("2k2", "R_0603_1608Metric"): R06("2K2"), ("49R9 1%", "R_0603_1608Metric"): R06("49R9"), ("4k87 1%", "R_0603_1608Metric"): R06("4K87"),
    ("100k", "R_0603_1608Metric"): R06("100K"), ("100k 1%", "R_0603_1608Metric"): R06("100K"), ("13k3 1%", "R_0603_1608Metric"): R06("13K3"), ("22k1 1%", "R_0603_1608Metric"): R06("22K1"),
    ("23k2 1%", "R_0603_1608Metric"): R06("23K2"), ("10k 0.1%", "R_0603_1608Metric"): ("RT0603BRD0710KL", Y),
    ("1k", "R_0805_2012Metric"): ("RC0805FR-071KL", Y), ("1R8", "R_0805_2012Metric"): ("RK73H2ATTD1R80F", "KOA Speer"), ("0R47", "R_0805_2012Metric"): ("RL0805FR-070R47L", Y),
    ("60R4", "R_0805_2012Metric"): ("RC0805FR-0760R4L", Y), ("100R", "R_0805_2012Metric"): ("RC0805FR-07100RL", Y), ("0R", "R_0805_2012Metric"): ("RC0805JR-070RL", Y),
    ("0R bond", "R_0805_2012Metric"): ("RC0805JR-070RL", Y), ("2k0 0.1%", "R_0805_2012Metric"): ("RT0805BRD072KL", Y),
    ("499k", "R_1206_3216Metric"): ("RC1206FR-07499KL", Y), ("1k", "R_1206_3216Metric"): ("RC1206FR-071KL", Y), ("220k", "R_1206_3216Metric"): ("RC1206FR-07220KL", Y), ("1M", "R_1206_3216Metric"): ("RC1206FR-071ML", Y),
    ("150k 2W", "R_2512_6332Metric"): ("3522150KFT", "TE Connectivity"), ("100k 2W", "R_2512_6332Metric"): ("3522100KFT", "TE Connectivity"), ("220k 1W", "R_2512_6332Metric"): ("RC2512FK-07220KL", Y),
    ("10R 5W", "R_Axial_Power_L25.0mm_W6.4mm_P30.48mm"): ("AC05000001009JAC00", "Vishay"), ("2R2 5W", "R_Axial_Power_L25.0mm_W6.4mm_P30.48mm"): ("AC05000002208JAC00", "Vishay"),
    ("47R 5W", "R_Axial_Power_L25.0mm_W6.4mm_P30.48mm"): ("AC05000004709JAC00", "Vishay"), ("47R 50W pulse", ""): ("HSA5047RJ", "TE Connectivity"),
}
REPLACE = {
    "B32924 series": ("B32924C3225M000", "TDK"), "B32926 series": ("B32926C3475M000", "TDK"), "B32778 series": ("C4AQIEW6100A3BJ", "KEMET"),
    "FKP1 series": ("SNMPO134707D3GKS00", "WIMA"), "G9KA family": ("G9KA-1A DC12", "Omron"), "VS-70TPS12PBF": ("VS-70TPS12-M3", "Vishay"),
    "KLKD001": ("KLKD001.T", "Littelfuse"), "TMS320F28P650DK9PTP": ("F28P650DK9PTP", "Texas Instruments"),
    "NXFT15XH103FA2B": ("NCP18XH103F03RB", "Murata"),            # the old number is a leaded sensor; the footprint is 0603
    "TLP291": ("TLP291(GB-TP,SE", "Toshiba"), "DP83848CVV": ("DP83848CVVX/NOPB", "Texas Instruments"), "24LC256-I/SN": ("24LC256T-I/SN", "Microchip"),
    "BZT52C2V7": ("BZT52C2V7-7-F", "Diodes Incorporated"), "IMZA120R012M2H": ("IMZA120R012M2HXKSA1", "Infineon"),
}


def resolve(value, fp, mpn, mfr):
    name = (fp or "").split(":")[-1]
    if mpn == "C4AF series":
        return ("C4AFABW4220T3FK", "KEMET") if value.startswith("2.2u") else ("C4AF7BW4470T3FK", "KEMET")
    if mpn in REPLACE:
        return REPLACE[mpn]
    if mpn:
        return mpn, mfr
    for key in ((value, name), (name,)):
        if key in BY_VALUE:
            return BY_VALUE[key]
    if not fp:
        return "(chassis part: custom or hardware)", mfr
    return mpn, mfr
