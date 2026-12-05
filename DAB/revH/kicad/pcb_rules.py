"""Track-width and spacing rules for both boards.  Used by the generators, the router script and the checker.

Spacing.  Working voltage between two different power nodes, and between a gate-drive domain and any power node other than its own
source, is up to 400 V peak (277 V rms line, 450 V DC link at most).  IPC-2221B table 6-1: external conductors, uncoated, up to
3050 m, 301-500 V: 2.5 mm (column B2).  Internal layers, 301-500 V: 0.25 mm (column B1); 0.5 mm is used and the planes are poured
with 1.5 mm.  151-300 V external: 1.25 mm, used around the mid-point of the two DESAT diodes.  These are functional spacings inside
the power circuit.  The reinforced barrier to SELV is separate: a drawn moat at least 6 mm wide (pcb_lib.barrier).

Width.  2 oz copper (70 um).  IPC-2221 external, 10 K rise: 0.2 mm about 1.2 A, 0.5 mm about 2.3 A, 1.0 mm about 3.8 A,
1.5 mm about 5 A.  No net that carries load current is a track: every one of those is a plane (checked by pcb_check.py).
"""
import re

HV_GAP = 2.5          # mm, outer layers, between different power nodes and between a gate-drive domain and a foreign power node
MID_GAP = 1.25        # mm, outer layers, 151-300 V
HV_GAP_OUTER = 2.5    # mm, clearance of planes on outer layers to any other net
INNER_GAP = 0.5       # mm, inner layers, between different power nodes
SELV_GAP = 6.0        # mm, SELV to anything else, any layer (width of the drawn barrier)
ROUTER_CLEARANCE = 0.2  # mm, between tracks of one potential group
# The card carries a 176-pin controller at 0.5 mm pitch: signals there are 0.15 mm wide with 0.15 mm between them and 0.5 / 0.3 mm vias
# (JLCPCB standard multilayer capability is 0.09 mm track and gap, 0.3 mm via hole).  Supply, gate and isolation rules are unchanged.
CARD_CLEARANCE, CARD_SIGNAL, CARD_VIA = 0.15, 0.15, (0.5, 0.3)

# name, pattern, track width mm, largest continuous current expected A (0: signal)
CLASSES = (
    ("gate_bus", r"(GON|GOFF)_\w+", 0.6, 0.5),             # 5.8 A peak for about 50 ns; 0.45 A rms.  0.6 mm is the widest track that passes
                                                            # between two socket pins (2.54 mm pitch, 1.5 mm pads) with 0.2 mm each side
    ("gate_return", r"COM_\w+", 1.0, 0.5),
    ("gate_local", r"(G|KS|GZ)_Q\w+", 0.7, 0.3),
    ("gate_supply", r"(VDD|VEE)_\w+", 0.5, 0.1),
    ("selv_12v", r"\+12V\w*|FAN\w*|PE", 0.8, 1.7),          # supply 20 W
    ("selv_rail", r"\+5V\w*|\+3V3\w*|\+1V2\w*|DGND|AGND\w*", 0.5, 1.0),
    ("power_node", None, 0.8, 0.0),                         # never routed: planes, with a fixed stub of at most 2 mm to a via at each SMD pad
    ("hv_small", None, 0.4, 0.05),                          # dividers, bleeders, sense and snubber nodes inside the power circuit
    ("signal", r".*", 0.2, 0.05),
)
POWER = re.compile(r"^(VHV|VLV|N|N_HV|N_LV|HV_CM|HV_F|LV_CM|LV_L|DCP|DCN|ST_[AFKH]|SWN_[AB]|SRC_[SP][AB]|IL_S[AB])$")
_RX = [(n, re.compile("^(?:" + p + ")$") if p else None, w, i) for n, p, w, i in CLASSES]


def net_class(net, iso):
    """Class name and width for a net; iso is pcb_iso.iso_group(net)."""
    net = net.strip('"')
    if POWER.match(net):
        return "power_node", 0.8
    for name, rx, w, _ in _RX:
        if rx is not None and name != "signal" and rx.match(net):
            return name, w
    if iso == "HV":
        return "hv_small", 0.4
    return "signal", 0.2
