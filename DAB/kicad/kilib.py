"""Minimal reader for KiCad 7 symbol libraries: returns flattened symbol definitions and pin tables."""
import copy
import os

import sexpdata
from sexpdata import Symbol

LIBDIR = "/usr/share/kicad/symbols"
_cache = {}


def _load(lib):
    if lib not in _cache:
        path = lib if lib.endswith(".kicad_sym") else os.path.join(LIBDIR, lib + ".kicad_sym")
        data = sexpdata.loads(open(path).read())
        _cache[lib] = {e[1]: e for e in data[1:] if isinstance(e, list) and e and e[0] == Symbol("symbol")}
    return _cache[lib]


def key(e):
    return e[0].value() if isinstance(e, list) and e and isinstance(e[0], Symbol) else None


def get_symbol(lib, name):
    """Flattened copy of a library symbol (resolves 'extends')."""
    syms = _load(lib)
    s = copy.deepcopy(syms[name])
    ext = next((e for e in s if key(e) == "extends"), None)
    if ext:
        base = get_symbol(lib, ext[1])
        props = {e[1]: e for e in s if key(e) == "property"}
        out = [Symbol("symbol"), name]
        for e in base[2:]:
            k = key(e)
            if k == "property":
                out.append(props.pop(e[1], e))
            elif k == "symbol":
                e = copy.deepcopy(e)
                e[1] = name + e[1][len(base[1]):]
                out.append(e)
            else:
                out.append(e)
        out.extend(props.values())
        s = out
    return s


def pins(sym):
    """List of dicts: unit, name, number, x, y, angle (connection point in symbol coordinates, y up)."""
    res = []
    for e in sym:
        if key(e) == "symbol":
            unit = int(e[1].rsplit("_", 2)[1])
            for p in e:
                if key(p) == "pin":
                    at = next(x for x in p if key(x) == "at")
                    nm = next(x for x in p if key(x) == "name")[1]
                    num = next(x for x in p if key(x) == "number")[1]
                    res.append(dict(unit=unit, name=str(nm), number=str(num), x=float(at[1]), y=float(at[2]),
                                    angle=int(at[3]) if len(at) > 3 else 0, etype=p[1].value()))
    return res


def prop(sym, name):
    for e in sym:
        if key(e) == "property" and e[1] == name:
            return e[2]
    return ""


if __name__ == "__main__":
    import sys
    for spec in sys.argv[1:]:
        lib, name = spec.split(":")
        s = get_symbol(lib, name)
        ps = pins(s)
        print(f"{spec}  fp={prop(s, 'Footprint')}")
        print("   " + "  ".join(f"{p['number']}={p['name']}" + (f"(u{p['unit']})" if p['unit'] > 1 else "") for p in sorted(ps, key=lambda p: (p['unit'], str(p['number']).zfill(3)))))
