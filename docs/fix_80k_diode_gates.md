# Fix: replace the 80K-mod diode-AND gates with real logic gates

## Why

The "16+64 KB / 80K" memory modification (Hardware Manual Fig. A1.15, p.54; local render `references/cobrasov/HWM_p54_80K_mod_diode_gates.png`, not committed) builds four AND functions from **1N4148 diodes plus a 1 kΩ pull-up**. A diode AND can only pull its output down to *driver low + diode drop* (~0.8–1.0 V). That's at or above the TTL/DRAM V<sub>IL</sub> limit (0.8 V). Only the resistor pulls the output back up, so recovery is slow (R × C).

Measured on this board (2026-11-30):

| Diode gate (Fig. A1.15) | Inputs | Output → | Measured |
|---|---|---|---|
| **CAS 64K** | U52/11 (NAND of /CS1 and the LO6/O6 term), /CS0, /CS2, /CS3 | CAS of the 4164 bank (CAS3 net, U43–U50 pin 15) | **low 0.8–1.0 V, recovery ~0.8 µs (τ ≈ 0.4 µs)** → U43 (bit 7) fails; the DRAM keeps driving DOUT into the next cycle (bus contention, crashes) |
| **DS1 8212** | CS1, LO6, O6 | U76 pin 13 (8212 DS2) | low ~0.8 V |
| NCS1 node | U52/6, CS1, /VMA, U52/8 | U55 pins 9/10 (NAND → NCS1 → U02/1, video-RAM select for the prioritiser) | not measured yet |
| AV13 | LO6, O5 | U39 pin 6 (video address A13) | not measured yet |

cobrasov's builders hit the same problem and replaced the diode gates with 7411 gates (REV02, LDT blog).

## The fix

Add a real AND gate per function and drive the same output node. **The existing diodes and pull-ups can stay.** With identical logic, the diodes are never forward-biased against the gate. The pull-up just adds ~5 mA of sink current when the output is low, which is fine for LS/HCT.

| Function | Gate | Inputs (connect to the same signals as the diode cathodes) | Output |
|---|---|---|---|
| CAS 64K | ½ **74HCT21** / 74LS21 (4-input AND) | U52/11, /CS0, /CS2, /CS3 | → **100 Ω** (owner has these; 33 Ω is the cobrasov value) → CAS3 node |
| NCS1 node | ½ 74HCT21 / 74LS21 | U52/6, CS1, /VMA, U52/8 | → U55 pins 9/10 node |
| DS1 8212 | ⅓ **74HCT11** / 74LS11 (3-input AND) | CS1, LO6, O6 | → U76 pin 13 |
| AV13 | ¼ **74HCT08** / 74LS08 | LO6, O5 | → U39 pin 6 |

The HCT parts are preferred: TTL-compatible inputs, and rail-to-rail outputs that sink and source several mA. Mount each chip piggyback or on a small strip board, powered from +5 V / GND nearby with a 100 nF decoupling capacitor (the owner has 104 ceramics).

## Order of work

1. Measure the two remaining nodes (U55 pins 9/10, U39 pin 6) for the 0.8 V low signature.
2. **CAS 64K first.** It's the proven failure (bit 7 and the crashes). Re-run RAMLOOP (white border expected), then RAMFIRST.
3. Then DS1 8212 and NCS1 (video-RAM reads; re-run VRAMLOOP and RAMTEST), then AV13.
4. Then the FIX0 boot ROM.

## Parts

74HCT21 ×1 (or 74LS21), 74HCT11 ×1 (or 74LS11), 74HCT08 ×1 (or 74LS08), 14-pin DIP sockets ×3, a small strip board, thin wire, 100 nF capacitors, 100 Ω resistors (owner has).
