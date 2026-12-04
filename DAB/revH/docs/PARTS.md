# Revision H: part numbers and stock

Every line of the parts list (`bom_full.csv`, 177 lines, 685 parts) now
carries an orderable manufacturer part number, or is marked as a custom or
hardware item. Each number was looked up on 2026-12-04:

- in the JLCPCB assembly catalogue, which mirrors LCSC stock, by
  `../tools/parts_check.py` (live query, result in `parts_stock.csv`);
- for parts LCSC does not stock, in distributor listings found by web search.
  Those quantities are from cached listing pages, not live queries, and
  differ between regional sites.

Stock changes daily. This is a snapshot, not a purchasing check.

| | Lines | |
|---|---|---|
| In stock at JLCPCB/LCSC in the quantity needed | 131 | all passives, small semiconductors, most ICs, connectors |
| Not stocked there; stock seen at another distributor | 16 | table below |
| Real part number, stock not confirmed anywhere | 4 | table below |
| Custom or hardware, no catalogue number | 26 | 17 bolted terminals, 3 chassis terminals, 5 wound parts, 1 pulse transformer type |

## Parts not in stock at JLCPCB/LCSC

| Part | Qty | Number | JLCPCB | Elsewhere |
|---|---|---|---|---|
| 2.2u X2 305Vac | 2 | `B32924C3225M000` | listed, out of stock | DigiKey 7,650 to 9,219 |
| 4.7u X2 305Vac | 2 | `B32926C3475M000` | listed, out of stock | RS UK 5 to 29; B32926M3475M000 DigiKey 955 |
| 2.2u 400Vac film | 2 | `C4AFABW4220T3FK` | listed, out of stock | Avnet 38,376 (one listing); 42 x 20 mm body, footprint is 41.5 x 19 |
| 0.47u 1kV | 2 | `SNMPO134707D3GKS00` | listed, out of stock | Future 123; terminal style not confirmed - open |
| 4.7u 300Vac film | 2 | `C4AF7BW4470T3FK` | listed, out of stock | DigiKey 280; 42 x 20 mm body |
| 1u X2 305Vac | 1 | `B32924C3105M000` | not in the JLCPCB catalogue | Anglia 3,828; not confirmed at DigiKey or Mouser |
| 100u 800V film | 4 | `C4AQIEW6100A3BJ` | listed, out of stock | DigiKey 152 to 156 (four-lead part, 65 mm tall: footprint to be redrawn) |
| SIDAC 110 V | 2 | `K1100G` | listed, out of stock | Mouser 35 to 441 (two listings) |
| 80 A class J | 1 | `LPJ-80SP` | not in the JLCPCB catalogue | Master Electronics 12; DigiKey 0 |
| 150 A class J | 1 | `LPJ-150SP` | not in the JLCPCB catalogue | Mouser 3 (uncertain) |
| 50 A class J | 1 | `LPJ-50SP` | not in the JLCPCB catalogue | Mouser 67, element14 9 |
| 1 A 600 V | 2 | `KLKD001.T` | listed, out of stock | stock not confirmed; 10 x 38 mm body, the footprint drawn is for 6.3 x 32 - to be corrected |
| 50 A 277 Vac, 12 V coil | 1 | `G9KA-1A DC12` | not in the JLCPCB catalogue | DigiKey 71 to 144, Master 132, Arrow 12 |
| IMZA120R012M2H | 20 | `IMZA120R012M2HXKSA1` | listed, out of stock | DigiKey 82, element14 220 |
| 150k 2W | 4 | `3522150KFT` | listed, out of stock | DigiKey 923 |
| 150 Vac | 1 | `V150LA20AP` | listed, out of stock | TTI 53,650 |
| 70 A 1200 V | 4 | `VS-70TPS12-M3` | not in the JLCPCB catalogue | stock not confirmed (replaces obsolete VS-70TPS12PBF, of which RS UK showed 404) |
| ACS772LCB-100B-PFF-T | 1 | `ACS772LCB-100B-PFF-T` | listed, out of stock | DigiKey 1,290 to 1,483 on some regional pages, 2 on another |
| UCC21750DWR | 12 | `UCC21750DWR` | listed, out of stock | DigiKey about 9,850, Mouser 4,428 |
| TMS320F28P650DK9PTP | 1 | `F28P650DK9PTP` | listed, out of stock | DigiKey 181 to 261 |

## In stock, but fewer than five times the quantity needed

| Part | Qty | Number | LCSC stock |
|---|---|---|---|
| 220k 1W | 2 | `RC2512FK-07220KL` | 2 |

## Numbers that were corrected

| Was | Now | Why |
|---|---|---|
| `NXFT15XH103FA2B` | `NCP18XH103F03RB` | The old number is a leaded sensor; the footprint is 0603. |
| `VS-70TPS12PBF` | `VS-70TPS12-M3` | The old number is obsolete. The replacement is in a "Super TO-247" case; check it against the footprint. |
| `TMS320F28P650DK9PTP` | `F28P650DK9PTP` | Distributors list it without the prefix. |
| "TPS3839 3.08 V" | `TPS3839G33DBZR` | G33 is the 3.08 V version (K33 is 2.93 V). |
| "B32924 / B32926 series" | `B32924C3225M000`, `B32926C3475M000`, `B32924C3105M000` | Full codes. |
| "B32778 series" 100 µF 800 V | KEMET `C4AQIEW6100A3BJ` | No stock or datasheet found for the TDK code. Same 57.5 x 45 mm body and 52.5 mm pitch, but four leads and 65 mm tall. |
| "C4AF series" | `C4AFABW4220T3FK` (2.2 µF, 500 Vac), `C4AF7BW4470T3FK` (4.7 µF, 350 Vac) | Versions that are stocked and not marked "not for new design". |
| "G9KA family" | `G9KA-1A DC12` | Full code. |
| `KLKD001` | `KLKD001.T` | Orderable pack code. |
| Generic values | Yageo, Samsung, KOA and similar numbers | See `../kicad/mpn_table.py`. Gate resistors are KOA `RK73H2ATTD1R80F` (0.25 W). |

## Open after this check

1. **0.47 µF 1 kV snubber capacitor.** Nothing with a confirmed footprint is
   in stock. `SNMPO134707D3GKS00` (WIMA, 123 at Future) is entered as a
   candidate; its terminal style is not confirmed.
2. **Footprints that no longer match the chosen part:** the DC-link
   capacitor (four leads), the two KEMET C4AF capacitors (42 x 20 mm, four
   leads; drawn 41.5 x 19 and 41.5 x 24 with two), the KLKD fuse (10 x 38 mm;
   the clips drawn are for 6.3 x 32), the thyristor case. These need
   redrawing before layout is final.
3. **LCSC lists `MGJ2D121802SC` under the brand YLPTEC** (53 in stock), a
   second-source part with the Murata number. Murata's own is at DigiKey
   (172 to 534). Decide which is acceptable.
4. **UCC21750DWR** is out at LCSC but in stock at DigiKey and Mouser. The
   automotive version `UCC21750QDWRQ1` is at LCSC (331).
5. **Long lead times** were shown for the SiC switch (69 weeks at one
   distributor once stock is gone), the relay (26 weeks) and the current
   sensors (16 to 24 weeks).
6. Stock for `VS-70TPS12-M3`, `KLKD001.T`, `B32924C3105M000` (at a major
   distributor), `LPJ-80SP` and `LPJ-150SP` was not confirmed.
7. Custom parts (inductors, chokes, pulse transformer) have no source yet.

## Sources

JLCPCB parts catalogue (queried by the script). Distributor listings:
DigiKey, Mouser, element14/Farnell, RS, Arrow, Future, Avnet, TTI, Master
Electronics, Anglia; manufacturer pages of Infineon, Vishay, Littelfuse,
Omron, KEMET/Yageo, TDK, WIMA.
