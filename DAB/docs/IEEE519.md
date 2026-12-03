# IEEE 519 assessment: 10 kVA non-isolated block with STATCOM

Numbers come from `tools/ieee519.py`. They are frequency-domain estimates from
the circuit values, not a time-domain simulation and not a measurement.
Compliance can only be shown by measurement at the installed point of common
coupling. I am quoting the limits from memory of IEEE 519; check them against
the current edition before relying on them.

> **Revision F update (interleaved power stage).** With two interleaved phases
> the port capacitors are smaller: 12.2 uF total on the 277 V port (including
> the STATCOM filter capacitor) and 11.6 uF on the 120 V port. Re-running
> `tools/ieee519.py` with these values gives:
>
> * **277 V port:** the resonance with the supply is still inside the 2nd to
>   50th range for weak supplies, so the **10 ohm + 4.7 uF damper stays**
>   (2.4 W). No-load amplification of background distortion is about 7 times
>   at Isc/IL = 20, falling to about 2 times at 35 % load.
> * **120 V port:** the resonance is now above the 50th harmonic for every
>   supply stiffness examined, and a small damper makes it slightly worse, so
>   the **2.2 ohm + 10 uF damper is removed**.
>
> Damper loss falls from 2.9 W to 2.4 W. Where the sections below quote the
> revision E capacitor and damper values, this note takes precedence. The
> STATCOM control requirements are unchanged.

## 1. What IEEE 519 asks for

IEEE 519 is a recommended practice applied **at the point of common coupling
(PCC)** between a user and the supply, not an equipment standard. It limits:

* **Voltage distortion** at the PCC, for 1 kV and below: 5 % for any single
  harmonic and 8 % total (THD).
* **Current distortion** drawn by the user, as a percentage of the maximum
  demand current I_L, up to the 50th harmonic. The limits depend on how stiff
  the supply is (short-circuit current over load current):

| Isc / I_L | h < 11 | 11-16 | 17-22 | 23-34 | 35-50 | TDD |
|---|---|---|---|---|---|---|
| under 20 | 4.0 % | 2.0 % | 1.5 % | 0.6 % | 0.3 % | 5.0 % |
| 20-50 | 7.0 % | 3.5 % | 2.5 % | 1.0 % | 0.5 % | 8.0 % |
| 50-100 | 10.0 % | 4.5 % | 4.0 % | 1.5 % | 0.7 % | 12.0 % |
| 100-1000 | 12.0 % | 5.5 % | 5.0 % | 2.0 % | 1.0 % | 15.0 % |
| over 1000 | 15.0 % | 7.0 % | 6.0 % | 2.5 % | 1.4 % | 20.0 % |

Even harmonics are held to a quarter of these. For this block I_L is 36.1 A at
the 277 V port. I have designed against the strictest row, since the supply
stiffness at an installation is not known in advance.

Because the limits apply to the user's whole load, a block that merely passes
its load's harmonics through is not automatically compliant; nor is it
automatically at fault. What the block can be held to is: add very little of
its own, do not amplify what is already there, and help where it can.

The switching frequency (50-110 kHz) is far above the 50th harmonic (3 kHz)
and is outside IEEE 519. It is an emissions matter, covered by FCC Part 15.

## 2. Result in brief

| Question | Finding | Action taken |
|---|---|---|
| Does the chopper add harmonic current? | Negligible at unity power factor; under 0.5 % of I_L per harmonic at 0.6 power factor | None needed |
| Does the STATCOM add harmonic current? | Yes if left uncorrected: 5.9 % third harmonic, over the 4 % limit | Control requirements set (section 3) |
| Do the port capacitors resonate with the supply? | **Yes, inside the harmonic range for most supplies**; up to 29 times amplification of background harmonics at no load | Dampers added to both ports; active damping required (section 4) |
| Voltage distortion on the load side with a distorting load | About 2 %, against about 14 % for a 4 % impedance iron transformer | None needed; this is a benefit |
| Can it reduce load harmonics at the PCC? | Yes, the STATCOM can act as an active filter within its 28.9 A rating | Function added to the STATCOM specification (section 5) |

## 3. Harmonic current the block itself adds

Against the strictest limits (Isc/I_L under 20), as a percentage of I_L:

| Harmonic | Limit | Chopper, PF 1 | Chopper, PF 0.6 | STATCOM at 8 kvar, basic control | STATCOM, no harmonic control |
|---|---|---|---|---|---|
| 3 | 4.0 | 0.00 | 0.41 | 0.64 | **5.89** |
| 5 | 4.0 | 0.00 | 0.27 | 0.31 | 2.76 |
| 7 | 4.0 | 0.00 | 0.14 | 0.22 | 1.87 |
| 9 | 4.0 | 0.00 | 0.10 | 1.39 | 1.39 |
| 11 | 2.0 | 0.00 | 0.10 | 1.09 | 1.09 |
| 13 | 2.0 | 0.01 | 0.08 | 0.88 | 0.88 |
| 17 | 1.5 | 0.01 | 0.07 | 0.62 | 0.62 |
| 23 | 0.6 | 0.01 | 0.05 | 0.41 | 0.41 |
| 35 | 0.3 | 0.01 | 0.02 | 0.22 | 0.22 |
| 49 | 0.3 | 0.02 | 0.02 | 0.13 | 0.13 |

* **The chopper is clean.** At unity power factor its own contribution is
  effectively zero, because its dead-time error is proportional to the
  voltage and only changes the gain. With a reactive load the error changes
  sign at the current zero crossing and produces a small low-order content.
  Its voltage distortion contribution is 0.05 % at unity power factor and
  0.56 % at 0.6.
* **The STATCOM is the source to control.** It switches against a 520 V DC
  link, so its dead time (200 ns) is a 10 V square-wave error, and the link's
  twice-line-frequency ripple would modulate a third harmonic into the output.
  Left alone that gives a 7.2 % total, over the limit. With a 2 kHz current
  loop and resonant controllers at the 3rd, 5th and 7th it is 2.65 %, inside
  the 5 % total but with only 1.3 times margin at the 23rd and 35th.
* **Required of the STATCOM control**, which brings the total to an estimated
  0.73 % with at least 4.7 times margin on every harmonic:
  1. dead-time compensation cancelling at least 75 % of the error;
  2. resonant (or repetitive) controllers through the 13th harmonic;
  3. measured DC-link voltage fed forward into the modulator, so link ripple
     does not reach the output;
  4. current-loop bandwidth of at least 2 kHz.

These are firmware requirements on hardware already in the design.

## 4. Resonance with the supply

This is the finding that changed the hardware. Each port has film capacitors
across it (17.9 uF on the high-voltage port, 22.2 uF on the low-voltage port).
With the supply's inductance they form a resonant circuit, and for realistic
supplies the resonance lands inside the 2nd to 50th range:

| Supply stiffness Isc/I_L | HV port resonance | LV port resonance |
|---|---|---|
| 20 | 20th harmonic | 41st |
| 50 | 31st | above the 50th |
| 100 | 44th | above the 50th |
| 300 | above the 50th | above the 50th |

At resonance a small harmonic voltage already on the supply is magnified
across the capacitors, and a harmonic current from the load sees a high
impedance. The load itself damps it, so the problem is at light load:

| HV port damper | Loss | Amplification at no load / 35 % / 100 % load (Isc/I_L = 20) |
|---|---|---|
| Original (2.2 ohm + 1 uF, on the STATCOM branch only) | about 0 | 20.8 / 2.6 / 1.1 |
| **10 ohm + 4.7 uF (added)** | **2.4 W** | **8.5 / 2.5 / 1.2** |
| 6.8 ohm + 18 uF | 24 W | 3.2 / 1.9 / 1.2 |

| LV port damper | Loss | Amplification at no load / 35 % / 100 % load (Isc/I_L = 20) |
|---|---|---|
| None (original) | 0 | 29.3 / 1.4 / 1.0 |
| **2.2 ohm + 10 uF (added)** | **0.5 W** | **8.6 / 1.5 / 1.0** |
| 1.5 ohm + 22 uF | 1.5 W | 4.9 / 1.5 / 1.0 |

**What I changed.** A 10 ohm + 4.7 uF damper across the high-voltage port and
a 2.2 ohm + 10 uF damper across the low-voltage port are now in the schematic
(`kicad/sst10kva/01_power_main`). They cut the no-load amplification from
20-29 times to under 9 times for 2.9 W.

**Why not more.** A damper strong enough to bring amplification to 3 times
costs 24 W on the high-voltage port. The whole block is allowed 33 W at 35 %
load to meet the 99.06 % efficiency target, so that is not available.

**What is still required.** Under 9 times is not enough on its own: a 0.5 %
background harmonic at the resonant frequency would become about 4 % across
the port, close to the 5 % individual limit. The remainder has to come from
control, which costs no power:

* **Active damping in the chopper.** The controller adds a small duty-cycle
  correction proportional to the harmonic content of the port voltage, which
  makes the block look resistive at those frequencies. Target: amplification
  under 3 times at any load. This is a known technique but is **not designed
  or simulated here**, and it needs a load to dissipate into.
* **Resistive behaviour in the STATCOM** at harmonic frequencies whenever it
  is running.
* **Commissioning check.** Measure the port impedance or the no-load voltage
  spectrum at each site. If the supply is weak and already distorted near the
  resonant order, fit the larger damper and accept the efficiency loss there.

**Effect on efficiency.** The dampers add 2.9 W at all loads. With the
hardware as drawn (10 devices per group), efficiency at 35 % load falls from
99.21 % to **99.13 %** at the 277 V setting and 99.14 % at 230 V. The margin
to 99.06 % is now about 2.4 W, and three of the five single-assumption
sensitivity cases no longer clear it. Restoring the 99.20 % aim needs 16
devices per group, about $185 more per block at volume.

## 5. Distorting loads

**Voltage on the load side.** The block's series impedance is only its 16 uH
inductor plus filter leakage, about 22 uH in all. A rectifier-type load
drawing harmonic currents of 1/h of rated current up to the 25th adds about
**2.0 % voltage THD** on the 120 V side. The same load on an iron transformer
of 4 % impedance would add about 14 %. This is a genuine advantage of the
electronic block.

**Current at the PCC.** The chopper passes the load's harmonic currents
through to the source unchanged, as a transformer does. If the load alone
exceeds the limits, so will the PCC, unless the STATCOM cancels them. It
measures the source current already (sensor CS1), so it can supply the
harmonic part as well as the reactive part, within its 28.9 A rating:

| Load | STATCOM current needed | Within 28.9 A? |
|---|---|---|
| PF 1.0, 30 % current THD | 10.8 A | Yes |
| PF 0.8, 30 % current THD | 24.2 A | Yes |
| PF 0.8, 60 % current THD | 30.6 A | No, 6 % over |
| PF 0.6, 30 % current THD | 30.8 A | No, 7 % over |

When both demands exceed the rating the controller must prioritise; harmonic
cancellation first is the IEEE 519 choice. Useful cancellation reaches about
the 25th harmonic with a 2 kHz loop and resonant controllers; above that the
passive filter does the work.

Running the STATCOM as a filter costs its losses (about 25-75 W), so it does
not run at the 35 % unity-power-factor efficiency test point.

## 6. Design changes made for IEEE 519

| Change | Where | Status |
|---|---|---|
| 10 ohm + 4.7 uF damper across the HV port | KiCad sheet 01, R and C on VHV | Drawn, netlist verified |
| 2.2 ohm + 10 uF damper across the LV port | KiCad sheet 01, R and C on VLV | Drawn, netlist verified |
| 2.9 W damper loss in the efficiency model | `tools/chopper_doe.py` | Done |
| STATCOM: dead-time compensation, resonant control to the 13th, DC-link feed-forward, 2 kHz loop | Firmware requirement | Specified, not implemented |
| STATCOM: active-filter mode with harmonic priority | Firmware requirement | Specified, not implemented |
| Chopper: active damping of the port resonance | Firmware requirement | Specified, **not designed** |
| Harmonic metering to the 50th on both ports (THD, TDD, individual harmonics) | Telemetry | Specified; the existing sensors and ADC are adequate |

## 7. How compliance would be shown

1. Measure the block's own current spectrum into a linear load at 25, 50 and
   100 % load, at unity and 0.6 power factor, on a supply of known impedance,
   with instruments to IEC 61000-4-7. Compare with section 3.
2. Measure port impedance against frequency, or the no-load voltage
   amplification, with and without active damping. Compare with section 4.
3. Repeat with a standard rectifier load, with the STATCOM off and on.
4. At the installation, measure voltage THD and current TDD at the PCC over
   the periods the standard specifies (it uses statistical limits over a day
   and a week, not a single reading).

## 8. Open items

1. The limit tables are from memory; confirm against IEEE 519-2022.
2. Active damping is the largest unresolved item. Without it, compliance at
   light load on a weak, already-distorted supply is not assured.
3. All emission figures are estimates from simple loop-gain models. A
   switched simulation of the STATCOM with its real controller is needed.
4. The resonance figures assume a purely inductive supply with X/R of 5 and a
   resistive load. Capacitor banks elsewhere on the site, or several blocks in
   parallel, change the resonant frequency: five blocks in parallel put five
   times the capacitance on the bus and move the resonance down by a factor
   of about 2.2.
5. Interharmonics and distortion above the 50th harmonic are not assessed.
