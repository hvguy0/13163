#!/usr/bin/env python3
"""Looks up every manufacturer part number of the parts list in the JLCPCB parts catalogue (which mirrors LCSC stock).

    python3 parts_check.py            ->  ../docs/parts_stock.csv

For each number: whether the catalogue has exactly that number, the stock count at the time of the query, the LCSC code and the unit
price at 1 piece.  A part the catalogue does not carry is not thereby unavailable; those are listed for a manual check.
Only the part number is sent to the catalogue.
"""
import csv
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
# Distributor stock seen in web search results on 2026-12-04 (cached listing pages, not live queries), for parts LCSC does not stock.
DISTRIBUTOR = {
    "IMZA120R012M2HXKSA1": "DigiKey 82, element14 220",
    "UCC21750DWR": "DigiKey about 9,850, Mouser 4,428",
    "VS-70TPS12-M3": "stock not confirmed (replaces obsolete VS-70TPS12PBF, of which RS UK showed 404)",
    "ACS772LCB-100B-PFF-T": "DigiKey 1,290 to 1,483 on some regional pages, 2 on another",
    "F28P650DK9PTP": "DigiKey 181 to 261",
    "B32924C3225M000": "DigiKey 7,650 to 9,219",
    "B32926C3475M000": "RS UK 5 to 29; B32926M3475M000 DigiKey 955",
    "B32924C3105M000": "Anglia 3,828; not confirmed at DigiKey or Mouser",
    "C4AQIEW6100A3BJ": "DigiKey 152 to 156 (four-lead part, 65 mm tall: footprint to be redrawn)",
    "C4AFABW4220T3FK": "Avnet 38,376 (one listing); 42 x 20 mm body, footprint is 41.5 x 19",
    "C4AF7BW4470T3FK": "DigiKey 280; 42 x 20 mm body",
    "SNMPO134707D3GKS00": "Future 123; terminal style not confirmed - open",
    "K1100G": "Mouser 35 to 441 (two listings)",
    "V150LA20AP": "TTI 53,650",
    "KLKD001.T": "stock not confirmed; 10 x 38 mm body, the footprint drawn is for 6.3 x 32 - to be corrected",
    "LPJ-50SP": "Mouser 67, element14 9", "LPJ-80SP": "Master Electronics 12; DigiKey 0", "LPJ-150SP": "Mouser 3 (uncertain)",
    "G9KA-1A DC12": "DigiKey 71 to 144, Master 132, Arrow 12",
    "3522150KFT": "DigiKey 923",
}
norm = lambda s: "".join(c for c in s.upper() if c.isalnum())


def lookup(mpn):
    body = json.dumps({"keyword": mpn, "currentPage": 1, "pageSize": 25})
    for attempt in range(3):
        r = subprocess.run(["curl", "-s", "--max-time", "40", "-X", "POST", URL, "-H", "Content-Type: application/json", "-H", "User-Agent: Mozilla/5.0", "-d", body], capture_output=True, text=True)
        try:
            lst = (json.loads(r.stdout)["data"]["componentPageInfo"] or {}).get("list") or []
            break
        except Exception:
            time.sleep(3)
    else:
        return None
    exact = [c for c in lst if norm(c.get("componentModelEn") or "") == norm(mpn)]
    close = [c for c in lst if norm(c.get("componentModelEn") or "").startswith(norm(mpn))]
    pick = exact or close
    if not pick:
        return dict(found="no", n=len(lst), near="; ".join((c.get("componentModelEn") or "") for c in lst[:3]))
    c = max(pick, key=lambda c: c.get("stockCount") or 0)
    price = min((p["productPrice"] for p in c.get("componentPrices") or [] if p["startNumber"] <= 1), default=None)
    return dict(found="exact" if exact else "variant", model=c.get("componentModelEn"), brand=c.get("componentBrandEn"), stock=c.get("stockCount") or 0, lcsc=c.get("componentCode"),
                library=c.get("componentLibraryType"), price=price, package=c.get("componentSpecificationEn"), descr=(c.get("describe") or "")[:90])


def main():
    if len(sys.argv) > 1:                      # ad-hoc: python3 parts_check.py MPN [MPN ...]
        for m in sys.argv[1:]:
            print(m, "->", lookup(m))
        return
    rows = list(csv.DictReader(open(os.path.join(HERE, "..", "docs", "bom_full.csv"))))
    seen, out = {}, []
    for r in rows:
        mpn = r["mpn"].strip()
        if not mpn or mpn.startswith("("):
            out.append([r["board"], r["qty"], r["value"], mpn, r["manufacturer"], "no catalogue part (custom or hardware)", "", "", "", ""])
            continue
        if mpn not in seen:
            seen[mpn] = lookup(mpn)
            time.sleep(0.4)
        s = seen[mpn]
        if s is None:
            out.append([r["board"], r["qty"], r["value"], mpn, r["manufacturer"], "query failed", "", "", "", ""])
        elif s["found"] == "no":
            out.append([r["board"], r["qty"], r["value"], mpn, r["manufacturer"], "not in the JLCPCB catalogue", "", "", "", ""])
        else:
            need = int(r["qty"])
            state = ("in stock" if s["stock"] >= need else "listed, out of stock") + ("" if s["found"] == "exact" else f" (as {s['model']})")
            out.append([r["board"], r["qty"], r["value"], mpn, s["brand"], state, s["stock"], s["lcsc"], s["price"], s["package"]])
    with open(os.path.join(HERE, "..", "docs", "parts_stock.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["board", "qty", "value", "mpn", "manufacturer", "JLCPCB catalogue", "stock", "LCSC code", "price at 1, USD", "package", "other distributors (search results, 2026-12-04)"])
        w.writerows(o + [DISTRIBUTOR.get(o[3], "") if not o[5].startswith("in stock") else ""] for o in out)
    import collections
    print(collections.Counter(o[5].split(" (")[0] for o in out))


if __name__ == "__main__":
    main()
