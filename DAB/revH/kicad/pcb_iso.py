"""Which isolation group a net belongs to: SELV, HV (power circuit), or one of the floating gate-drive domains."""
import re

TAGDOM = {"Q1A": "SA", "Q2A": "SA", "Q3A": "PA", "Q4A": "PA", "Q1B": "SB", "Q2B": "SB", "Q3B": "PB", "Q4B": "PB", "QA": "C", "QC": "D", "QB": "E", "QD": "E"}
SUPDOM = re.compile(r"^(?:VDD|VEE|COM)_(\w+)$")
_DOMNET = re.compile(r"^(?:GON|GOFF|DES|DESA|DESZ|AIN|GZ|G|KS)_(Q[1-4][AB]|Q[A-D])(?:_\d+)?$")
_HVNET = re.compile(r"^(VHV|VLV|N|N_HV|N_LV|HV_\w+|LV_\w+|DCP|DCN|ST_\w+|SWN_[AB]|SRC_[SP][AB]|IL_S[AB]|AUX_[HLPM]|DMP_HV|DIS_\w+|BLEED\d|DESB_\w+|TA_\w+|TB_\w+"
                    r"|G_TH\d|CB[AB]_MON_[AK]|CBA_R|VS[HLDN]_(INP|HG|HV1|HV2|D\d))$")


def iso_group(net):
    """SELV, HV, or the name of a floating gate-drive domain."""
    m = SUPDOM.match(net)
    if m:
        return m.group(1)
    m = _DOMNET.match(net)
    if m:
        return TAGDOM[m.group(1)]
    return "HV" if _HVNET.match(net) else "SELV"


