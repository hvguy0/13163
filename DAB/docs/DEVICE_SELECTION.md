# Choosing the SiC switch: market survey and comparison (December 2026)

Produced by `tools/device_select.py`. Every candidate goes through the same
loss, thermal and cost model as the revision G design (`chopper_doe.py`,
32 uH per phase), for every number of devices per switch group, with the
STATCOM bridge sized from the same part. Revision G itself is unchanged; this
is the basis for the next revision.

![Cost against device count](img/device_select.png)

## Answer

| Question | Answer |
|---|---|
| Is there a better price point than the C3M0040120K? | **Yes.** Newer parts cost roughly half as much per unit of conductance: about 150 to 190 $.mohm against about 300 |
| Can the device count drop a lot for a small change in price? | **Yes, and the price goes down, not up.** 60 devices can become 40, 28 or 20 while the block gets cheaper by the model |
| Recommended | **Infineon IMZA120R012M2H, 2 per switch group and 1 per STATCOM switch: 20 devices** instead of 60, switches $314 against $447, predicted 99.21 % at 35 % load |
| Lower-risk alternative | **Wolfspeed C4MS025120K, 4 per group and 2 per STATCOM switch: 40 devices**, switches $244, 99.19 % |
| Lowest cost found | Sichain S1M040120H at about $2.35 (one-third of the present part's price), 60 devices, or S1M014120H with 32. No independent reliability data; treat as a second source to qualify, not a first choice |

## How to read the numbers

* **Prices are snapshots, not quotes.** They come from search-result views of
  distributor pages at the largest price break visible (usually 450 to 1000
  pieces), mostly undated. I could not open distributor pages. Get quotes
  before committing.
* **Electrical data quality is marked per part.** D = read from the
  manufacturer's datasheet (Wolfspeed and the three Infineon parts below);
  S = a search snippet of a datasheet or listing; E = my estimate by scaling
  from a similar part. The five letters are on-resistance, temperature
  ratio, thermal resistance, output capacitance, price.
* **The present design is re-priced** at the survey's $7.45 for the
  C3M0040120K (DigiKey, 510 pieces); the earlier documents used $6.50. Block
  cost here also includes the STATCOM switches and $1 per device for its gate
  parts and board area, so totals differ from `DESIGN_DOE.md`. Compare rows
  with each other, not with that document.
* **Selection rule:** at least 99.15 % at 35 % load (the margin the present
  design holds over 99.06 %), junction no hotter than 125 C at the end of the
  20 kW peak, and pulsed-current rating at least three times the fair share
  at that peak (room for unequal sharing).

## Cheapest design for each part

| Part | Maker | mohm | Per group + per STATCOM switch | Devices | 35 % / 100 % | Each | Switches | Block against present | Data |
|---|---|---|---|---|---|---|---|---|---|
| S1M014120H | Sichain | 17 @15 V | 3 + 2 | 32 | 99.18 / 98.64 | $6.06 | $194 | -$315 | S,E,E,E,S |
| S1M040120H | Sichain | 40 | 6 + 3 | 60 | 99.17 / 98.55 | $2.35 | $141 | -$306 | S,E,E,E,S |
| IMZA120R026M2H | Infineon | 25 | 4 + 2 | 40 | 99.20 / 98.57 | $6.10 | $244 | -$247 | D,D,D,D,S |
| **C4MS025120K** | Wolfspeed | 25 | 4 + 2 | 40 | 99.19 / 98.62 | $6.11 | $244 | **-$247** | D,D,D,D,S |
| SCT015W120G3-4AG | ST | 15 | 2 + 1 | 20 | 99.15 / 98.54 | $14.85 | $297 | -$238 | S,E,E,E,S |
| NTH4L030N120M3S | onsemi | 29 | 4 + 2 | 40 | 99.15 / 98.53 | $6.43 | $257 | -$234 | S,E,E,E,S |
| **IMZA120R012M2H** | Infineon | 12 | 2 + 1 | **20** | 99.21 / 98.60 | $15.70 | $314 | **-$221** | D,D,D,D,S |
| S1M032120H | Sichain | 32 | 5 + 3 | 52 | 99.18 / 98.59 | $4.81 | $250 | -$214 | S,E,E,E,S |
| C4MS047120K | Wolfspeed | 47 | 7 + 3 | 68 | 99.18 / 98.57 | $3.21 | $218 | -$211 | D,D,D,D,S |
| IMZA120R017M2H | Infineon | 17 | 3 + 2 | 32 | 99.23 / 98.64 | $10.43 | $334 | -$175 | D,D,D,D,S |
| SCT020W120G3-4AG | ST | 18.5 | 3 + 2 | 32 | 99.22 / 98.66 | $10.52 | $337 | -$172 | S,E,E,E,S |
| IMZA120R022M2H | Infineon | 22 | 4 + 2 | 40 | 99.23 / 98.65 | $7.98 | $319 | -$172 | S,E,S,E,S |
| NTH4L022N120M3S | onsemi | 22 | 3 + 2 | 32 | 99.15 / 98.52 | $11.07 | $354 | -$154 | S,E,S,E,S |
| C4MS036120K | Wolfspeed | 36 | 5 + 3 | 52 | 99.16 / 98.53 | $6.04 | $314 | -$151 | D,D,D,D,S |
| C3M0032120K | Wolfspeed | 32 | 5 + 3 | 52 | 99.17 / 98.59 | $6.65 | $346 | -$119 | D,D,D,E,S |
| C3M0021120K | Wolfspeed | 21 | 3 + 2 | 32 | 99.17 / 98.55 | $12.50 | $400 | -$109 | D,D,D,E,S |
| NSF040120L4A1 | Nexperia | 40 | 6 + 3 | 60 | 99.18 / 98.61 | $5.75 | $345 | -$102 | S,E,S,E,S |
| C3M0016120K | Wolfspeed | 16 | 3 + 1 | 28 | 99.20 / 98.69 | $15.69 | $439 | -$78 | D,D,D,D,S |
| NTH4L014N120M3P | onsemi | 14 | 3 + 1 | 28 | 99.18 / 98.70 | $18.42 | $516 | -$2 | S,E,E,E,S |
| C3M0040120K (present) | Wolfspeed | 40 | 6 + 3 | 60 | 99.17 / 98.59 | $7.45 | $447 | 0 | D,D,D,D,S |

All 1200 V, TO-247-4. The full table with every device count is in
`results_device_select.json`. Makers surveyed and not listed were either not
competitive on the prices found (Rohm 4th generation, Microchip, Navitas,
Toshiba, Alpha and Omega, Diodes, SemiQ, Vishay, 1200 V JFET cascodes) or
could not be priced (BASiC, Bosch).

The saving is larger than the switch price difference alone because every
device removed also removes its assembly, gate parts and board area.

## The three realistic choices

| | Infineon IMZA120R012M2H | Wolfspeed C4MS025120K | Wolfspeed C3M0016120K |
|---|---|---|---|
| Devices (chopper + STATCOM) | **16 + 4 = 20** | 32 + 8 = 40 | 24 + 4 = 28 |
| On-resistance 25 C, typ / max | 12 / 16 mohm at 18 V | 25 / 33 mohm at 18 V | 16 / 22 mohm at 15 V |
| Hot | 25 mohm at 150 C (2.1 times) | 47 mohm at 175 C (1.9 times) | 29 mohm at 175 C (1.8 times) |
| Threshold | 3.5 / 4.2 / 5.1 V | 2.0 / 2.6 / 3.9 V | 1.8 / 2.5 / 3.6 V |
| Gate drive | +18 V, 0 to -5 V | +18 V, 0 to -5 V | +15 / -4 V (as now) |
| Gate charge per group | 248 nC | 500 nC | 669 nC (present design: 594 nC) |
| Junction to case | 0.31 K/W max | 0.41 K/W | 0.23 K/W |
| Pulsed rating / fair share at 20 kW | 455 A / 74 A | 274 A / 37 A | 321 A / 49 A |
| Short-circuit rating | 2 us stated | none stated | none stated |
| Predicted 35 % / 100 % | 99.21 / 98.60 % | 99.19 / 98.62 % | 99.20 / 98.69 % |
| Junction at 20 kW peak | 103 C | 92 C | 91 C |
| Price snapshot | $15.70 (DigiKey 510; 82 in stock) | $6.11 (DigiKey 510, none in stock; about 14,000 at Richardson) | $15.69 (Richardson 450) |
| Switch cost | $314 | $244 | $439 |
| Block against present | -$221 | -$247 | -$78 |

Why I recommend the Infineon part, two per group:

* **A third of the devices.** 20 TO-247s instead of 60 is the single largest
  simplification available: fewer leads to form and solder, a much smaller
  heatsink face, and a much smaller power board.
* **It mostly removes the gate-timing problem** analysed in `GATE_TIMING.md`.
  Two devices sit side by side, so the gate bus is a few centimetres, and
  the pair needs about 250 nC, well within the driver's 10 A without a
  booster. The threshold is higher (3.5 V minimum against 1.8 V), which
  gives more margin against false turn-on, and its spread is proportionally
  narrower.
* **It has a stated short-circuit withstand time**, so the desaturation
  protection has something to be designed against.
* Cost is lower than today by the model, though $26 above the 40-device
  Wolfspeed option.

What it costs or risks:

* **Heat is concentrated.** Each device dissipates about three times what a
  present device does, and the junction at the end of the 20 kW peak is 103 C
  against 88 C. That is inside the 125 C limit, but the insulating pad under
  each device now matters more.
* **No sharing redundancy to speak of.** With two per group, a 30 % mismatch
  is a 30 % overload of one device; the threefold pulsed margin covers it.
* **On-resistance doubles when hot** (included in the model).
* **+18 V gate drive is needed** for the rated resistance (15 mohm typical at
  15 V). The isolated supplies change from +15 / -5 V to +18 V with 0 to
  -4 V.
* **Price and stock are a snapshot**: 82 pieces at DigiKey at $15.70 for 510.
  If the quoted price is above about $27, the 40-device Wolfspeed option
  becomes cheaper for the block.

If you would rather stay with Wolfspeed, the C4MS025120K at four per group is
the best value with fully datasheet-checked numbers and the lowest switch
cost of the three; it is a 2026 part with little distributor stock yet. The
C3M0016120K at three per group keeps today's gate voltages and is in the
same proven family as the present part, at close to today's cost.

Because all three are TO-247-4 with the same pin order (to be confirmed per
datasheet), a board laid out for one can take a second source of similar
resistance. The Sichain parts fit the same footprint and are stocked by
JLCPCB, which makes them an inexpensive thing to try on a prototype, but I
found no independent data on their gate-oxide life or threshold stability,
and US import duty on Chinese semiconductors is reported at 50 %.

## Lower-voltage parts: attractive on paper, not usable as the design stands

650 V and 750 V parts are much cheaper per unit of conductance, and a single
5.9 or 7 mohm device per group would bring the block to 12 devices:

| Part | Devices | 35 % | Block against present |
|---|---|---|---|
| Wolfspeed C3M0015065K (650 V, 15 mohm), 2 per group | 20 | 99.18 % | -$351 |
| onsemi NTH4L023N065M3S (650 V, 23 mohm), 3 per group | 32 | 99.18 % | -$330 |
| Infineon IMZA65R007M2H (650 V, 7 mohm), 1 per group | 12 | 99.21 % | -$300 |
| onsemi UJ4SC075006K4S (750 V cascode, 5.9 mohm), 1 per group | 12 | 99.26 % | -$116 |

I do not recommend them here. The 277 V port peaks at 392 V and is protected
by a 320 V varistor, which lets a surge reach roughly 850 V or more (my
recollection of that varistor class, not a calculated coordination). A 650 V
or 750 V switch would be in avalanche during a line surge; 1200 V parts ride
through. The STATCOM link runs up to 570 V, which also rules out 650 V there.
Using them would need a second, tighter clamp stage on the high-voltage port
designed and proven first. The cascode parts additionally need snubbers when
paralleled, and their supply is thin since the product line changed hands.

## What changes in the design if the recommendation is adopted

* 16 chopper devices and 4 STATCOM devices; the heatsink face and power board
  shrink accordingly (to be laid out; not estimated here).
* Gate supplies +18 V / -3 or -4 V. The gate network keeps the ideas from the
  Tesla review that still matter with two devices: separate turn-on and
  turn-off resistors per device, the gate track over its own return plane,
  matched pairs, and the lowered desaturation threshold. **The booster stage
  becomes optional**: two devices need about 7 A peak, inside the driver's
  rating. I would keep the footprint for it and fit it only if testing shows
  a need.
* With drivers needing to reach only two adjacent devices, whether they stay
  on the plug-in card or return to the power board should be re-decided
  during layout; the timing argument for either is now weak.
* Inductors, filters, protection and control are unchanged. Light-load
  efficiency improves slightly because gate-drive power falls by more than
  half.

## Not done

* No quotes; prices are snapshots as described.
* Switching loss uses the same simple model for every part; only output
  capacitance and gate charge differ between parts. Parts with estimated
  capacitance (marked E) could move by a few tenths of a watt at 35 % load.
* No check of TO-247-4 pin order across makers.
* Surge coordination on the high-voltage port is not calculated, for 1200 V
  parts either.
