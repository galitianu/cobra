# CAS3 fix (option A): drive the 4164 bank's CAS from a 7411

Status: **planned, not done.** Background: `docs/fix_80k_diode_gates.md`, journals 2026-11-30 and 2026-12-01.

## What we know (measured)

- CAS3 = /CAS of all eight 4164s (U43–U50 pin 15). It is low when **any** of these is low:
  - **/CS0** (U55 pin 6), via a diode → CAS low only 0.71 V (**bit 7 fails**), slow release;
  - /CS2 (U56 pin 7) and /CS3 (U56 pin 9), via diodes (same problem; only used in BASIC/CP/M configs);
  - **the 80K "RAM1" term**: daughterboard 7403 pin 3 (point A), open collector **wired straight onto CAS3**, so CAS low 0.09 V and everything works.
- Pull-up only (the reddish part beside U50), so ~0.9 µs to release.

## The new circuit

```
 /CS0  U55 pin 6 ──┐
 /CS2  U56 pin 7 ──┤ 7411 gate 1 (pins 1, 2, 13) ── pin 12 ──┐
 /CS3  U56 pin 9 ──┘                                         │
                                                             ├─ 7411 gate 2 (pins 3, 4, 5) ── pin 6 ── 100 Ω ── CAS3
 RAM1  7403 pin 3 (lifted off CAS3) ── + pull-up 1k–4k7 to +5 V ┘      (pin 5 to +5 V)
```

CAS3 = AND(/CS0, /CS2, /CS3, RAM1). The 7411 output has a proper TTL low (~0.1–0.2 V) and an active fast rise (~10–20 ns through 100 Ω into the 8 DRAM inputs).

- The **diodes and the reddish pull-up stay** on CAS3. With identical logic the diodes never conduct against the gate (a diode conducts only when its /CS is low, which is exactly when the gate is low too). Nothing to desolder there.
- **The one change to existing wiring:** the 7403 pin 3 connection to CAS3 must be **broken**, so that output feeds the 7411 instead of fighting it. **2026-12-01 (owner, continuity beeper): point A (7403 pin 3) has continuity to U43 pin 15 (CAS3 net), but not via a dedicated wire.** **Path found (owner): a yellow wire from daughterboard 7403 pin 3 to the pin-15 pad of the empty DRAM footprint**, a pad on the CAS3 net that links by trace to the 4164s' pin 15. **Break the link by unsoldering that wire at the empty-footprint pad.** The wire stays on 7403 pin 3 and its free end becomes the RAM1 input (7411 pin 4). Check afterwards: point A must no longer beep to U43 pin 15.

## 7411 pinout (top view, notch left)

| Pin | Use | Pin | Use |
|---|---|---|---|
| 1 | gate 1 in ← U55 pin 6 (/CS0) | 14 | **+5 V** |
| 2 | gate 1 in ← U56 pin 7 (/CS2) | 13 | gate 1 in ← U56 pin 9 (/CS3) |
| 3 | gate 2 in ← pin 12 (link) | 12 | gate 1 out → pin 3 |
| 4 | gate 2 in ← 7403 pin 3 (RAM1) + pull-up to +5 V | 11 | gate 3 (spare, for DS1 later): tie to +5 V |
| 5 | gate 2 in ← +5 V (pin 14) | 10 | gate 3 spare: +5 V |
| 6 | **gate 2 out → 100 Ω → CAS3** | 9 | gate 3 spare: +5 V |
| 7 | **GND** | 8 | gate 3 out: leave open |

## Mounting

Piggyback the 7411 on **U54** (the 7400 directly below U55, which has the same pin 7 = GND and pin 14 = +5 V). Solder only pins 7 and 14 onto U54's pins 7 and 14. Bend all other legs out horizontally. Add a 100 nF (104) across 7411 pins 7/14 if there is room.

## Steps (one change at a time, PSU off and DIN unplugged for all soldering)

1. ~~Find the path~~ Done: yellow wire, 7403 pin 3 → empty-footprint pin-15 pad (CAS3 net).
2. Logic-test the 7411 (both stash 7411s already PASS).
3. Fit the 7411 piggyback; wire pins 1, 2, 13, 3–12 link, 5–14, the spare inputs.
4. Unsolder that yellow wire **at the empty-footprint pad**. Beep-check that A is now isolated from U43 pin 15. Solder the wire's free end (extend if needed) to **7411 pin 4**. Pull-up 1k–4k7 from 7411 pin 4 to pin 14.
5. 100 Ω + wire from 7411 pin 6 to CAS3: **the now-free empty-footprint pin-15 pad** (convenient, on the CAS3 net) or U43 pin 15.
6. Inspect for bridges, power on, scope CAS3: expect a low ≤ 0.2 V and a fast rise.
7. RAMLOOP → expect a **white** border. RAM1LOOP → still white. Then RAMFIRST, then the FIX0 boot.

## Rollback

Remove the 100 Ω wire and restore the 7403 pin 3 → CAS3 link: back to the original circuit.
