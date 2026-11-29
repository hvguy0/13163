# Adding power-factor correction to the non-isolated block

An exploration, not yet a design. Numbers come from `tools/pfc_options.py` and
are sizing estimates: component prices, volumes and loss coefficients are mine,
and nothing here has been simulated.

## 1. Why it needs added hardware

The AC chopper has no energy storage, exactly like a transformer. Whatever
reactive power the load draws passes straight through and appears at the
source. Correcting power factor therefore means adding a shunt element that
supplies the reactive power locally. The block itself only has to carry the
current.

## 2. How much reactive power

| Load power factor | If the load is 10 kVA | If the load is 10 kW |
|---|---|---|
| 0.8 | 8 kW and 6 kvar | 12.5 kVA and 7.5 kvar |
| 0.6 | 6 kW and 8 kvar | 16.7 kVA and 13.3 kvar |

I have sized for the left-hand column: a 10 kVA load, corrected to unity as
seen by the source. Going from 0.8 to 0.6 raises the compensator from 6 to
8 kvar, a third more. **0.6 is not too much to ask**; it costs about $10 more
per block than 0.8 at volume.

The right-hand column is a different request. Delivering 10 kW of real power
to a 0.6 power-factor load means 139 A on the 120 V side, well above the 83 A
the block is built for. That needs either a larger block or the compensator
on the 120 V side (section 4).

## 3. Three ways to do it

Correcting a 10 kVA load at 0.6 power factor (8 kvar), compensator on the
277 V side:

| Option | Extra parts | Loss at full correction | Added cost, prototype / 1000 units | Added volume | Limits |
|---|---|---|---|---|---|
| A. Switched capacitor steps | 277 uF of AC film in four binary steps, each on a triac with a small detuning reactor | 43 W | $397 / $174 | 2.0 L | 0.53 kvar steps; lagging loads only; switching transients |
| **B. Chopper-controlled capacitor** | **277 uF of AC film behind one small AC-chopper cell (8 of the 40 mohm SiC parts)** | **58 W** | **$475 / $234** | **2.3 L** | **Lagging loads only** |
| C. STATCOM | Full-bridge inverter (8 SiC parts), 449 V DC link of about 1,050 uF | 71 W | $541 / $274 | 2.8 L | Electrolytic capacitors; a second converter to control |

For 0.8 (6 kvar) the same options cost $164, $224 and $268 at volume.

**Option B is the one I would pursue.** It is the same switch cell as the main
chopper at about a third of the current, run by the same controller, with no
DC link and no electrolytics. The cell sits between the line and a fixed
capacitor; varying its duty varies the effective capacitance smoothly from
zero to full, so there are no steps and it can be turned fully off.

Option A is the cheapest and worth keeping in mind if steps of half a kvar
are acceptable. Option C is the only one that also corrects leading loads and
cancels harmonics; choose it if those matter more than lifetime and loss.

## 4. Which side to put it on

A shunt compensator makes the source see unity power factor wherever it sits,
and whichever way power is flowing. The choice affects cost and how much
current the main chopper carries:

| Placement (option B, 8 kvar) | Capacitor | Compensator current | Devices | Added cost at 1000 units | Added volume |
|---|---|---|---|---|---|
| 277 V side | 277 uF | 29 A | 8 | $234 | 2.3 L |
| 120 V side | 1,474 uF | 67 A | 20 | $517 | 8.3 L |

At 120 V the capacitor is five times larger for the same reactive power, and
the cell carries more than twice the current. **The 277 V side is clearly the
better place**, with one consequence: when the reactive load is on the 120 V
side, the main chopper still carries the load's full current, reactive part
included. That is within its rating for a 10 kVA load, but it means the
block's rating is 10 kVA, not 10 kW at any power factor.

Putting it on the 120 V side would relieve the main chopper and allow 10 kW
into a 0.6 power-factor load, at about twice the cost and three and a half
times the volume.

## 5. Effect on the block

| Condition (10 kVA load at 0.6 power factor, 6 kW real) | Total loss | Efficiency | Source power factor |
|---|---|---|---|
| No correction | 149 W | 97.6 % | 0.60 |
| Option B on the 277 V side | 207 W | 96.7 % | 1.00 |
| Option B on the 120 V side | 177 W | 97.1 % | 1.00 |

* **Correcting costs about a point of block efficiency at this load.** The
  benefit is upstream: the source, feeder and any upstream transformer carry
  60 % of the current they otherwise would, so their loss falls by nearly two
  thirds.
* **The 99.06 % target is not affected.** Transformer efficiency is defined at
  unity-power-factor load. With nothing to correct the compensator is gated
  off and its capacitor is disconnected; it adds an estimated 0.3 W of standby.
* **Cost.** The block goes from about $1,297 to about $1,531 at 1000 units,
  18 % more, and from about 25 L to about 27 L.
* **Schematic.** One more chopper cell (series and shunt switch, small
  inductor), the capacitor bank with its discharge resistors, one more current
  sensor, and four more gate drivers on two more floating supplies.
* **Three-phase.** One compensator per block corrects each phase
  independently.
* **Parallel blocks.** Each can carry its own compensator, or one in the bank
  can do it for all, since a shunt compensator serves the whole bus.

## 6. What this does not do

* **Leading loads.** Options A and B only supply reactive power to lagging
  (inductive) loads such as motors. Leading loads need option C, or a reactor
  in place of the capacitor.
* **Harmonic distortion.** Power factor that is poor because of distorted
  current (rectifier loads) is not corrected by capacitors. Only option C
  addresses that.
* **Resonance.** A capacitor bank on the line can resonate with the supply
  inductance at a harmonic frequency. Option B can be controlled to damp this,
  and option A needs detuning reactors, but neither has been analysed here.

## 7. Open items

1. Confirm the rating intended: 10 kVA at any power factor, or 10 kW into a
   0.6 power-factor load.
2. Confirm whether leading loads or harmonic-rich loads need correcting.
3. The chopper-controlled capacitor is a published technique; I am describing
   it from general knowledge and have not simulated it with this block.
   Interaction with the main chopper's filter and with zero-crossing
   commutation needs checking.
4. Capacitors add a stored-energy hazard: discharge time after disconnection
   and capacitor safety ratings come into the certification scope.
