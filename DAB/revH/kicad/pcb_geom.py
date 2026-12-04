"""Geometry shared by the two board generators and the mechanical model (millimetres; origin at the heatsink corner, x right, y up)."""
HS_W, HS_L = 144.0, 200.0                     # heatsink mounting face
PITCH = 20.0                                  # TO-247 pitch along a row
ROW_Y = {"Q1": 24.0, "Q2": 58.0, "Q3": 92.0, "Q4": 126.0, "ST": 166.0}   # body centre of each row (the bodies are under the board)
X_A, X_B = 28.0, 96.0                         # first device of phase A and of phase B, two per group
N_GRP, N_ST = 2, 1                            # devices per chopper group and per STATCOM switch
ST_X = {"QB": 22.0, "QA": 48.0, "QC": 96.0, "QD": 122.0}                 # the single device of each STATCOM switch
LEAD = 20.9 / 2 + 3.3                         # lead row is this far beyond the body centre
CLAMP_X = (9.0, 70.0, 135.0)                 # clamp-bar screws
STANDOFF = [(8.0, 109.0), (136.0, 109.0), (8.0, 192.0), (136.0, 192.0), (63.0, 41.0), (63.0, 109.0), (63.0, 143.0)]
SWN_TERM = {"SWN_A": (8.0, 75.0), "SWN_B": (136.0, 75.0)}
# plug-in card: stands on the power board in the gap between the two phases, in the plane x = X_CARD - 4, running along y
X_CARD = 77.0                                 # odd-pin row of the card sockets (even row at X_CARD - 2.54)
CARD_U0 = -50.0                               # card coordinate u = y - CARD_U0
CARD_L, CARD_H, CARD_T = 283.0, 70.0, 1.6
CARD_Z = 8.5                                  # lower card edge above the power board (socket height)
SOCK = {"SELV": (-45.0, 13), "SA": (16.0, 6), "SB": (48.0, 6), "PA": (84.0, 6), "PB": (116.0, 6), "C": (152.0, 3), "D": (178.0, 3), "E": (208.0, 6)}   # lowest pin y, pin rows
REGION = {"SA": (64.0, 90.0), "SB": (96.0, 122.0), "PA": (132.0, 158.0), "PB": (164.0, 190.0), "C": (196.0, 220.0), "D": (226.0, 250.0), "E": (256.0, 282.0)}   # card u range of each domain
SELV_COL = 44.0                               # card: u below this is SELV over the full height
V_BARRIER, W_BARRIER = 28.7, 5.4              # card: centre line and width of the barrier between the gate-drive side (below) and SELV (above)
ISLAND = (0.0, -50.0, 144.0, -9.0)             # power board: SELV island x0, y0, x1, y1 (the card's SELV socket is inside it)
RING = 6.0                                    # width of the barrier around the island
COL_W = 56.0                                  # width of the board wings beside the heatsink, which carry the filters, capacitors and protection parts

import os as _os
if _os.environ.get("SST_TRY"):                # layout search only (see PCB.md); the values above are the chosen ones
    _v = [float(x) for x in _os.environ["SST_TRY"].split(",")]
    COL_W, ISLAND = _v[0], tuple(_v[1:5])
N_SIDE = 2 if ISLAND[3] - ISLAND[1] > 45.0 else 1   # current sensors on the island's left edge
