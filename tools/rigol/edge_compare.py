"""Compare two channels around each falling edge of a reference channel in an export_acquisition dump.

    uv run python rigol/edge_compare.py MANIFEST [--ref CHAN2] [--sig CHAN1]

For every falling edge of REF through 2.5 V: low plateau of both channels (median 80-250 ns after
the edge), time until each recovers above 2.5 V, and the SIG edge time relative to REF.
"""
import argparse
import json
from pathlib import Path

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("manifest")
p.add_argument("--ref", default="CHAN2")
p.add_argument("--sig", default="CHAN1")
p.add_argument("--max", type=int, default=12)
a = p.parse_args()
m = json.loads(Path(a.manifest).read_text())
base = Path(a.manifest).parent


def load(ch):
    c = m["channels"][ch]
    pr = c["preamble"]
    codes = np.fromfile(base / c["file"], np.uint8).astype(float)
    return (codes - pr["yorigin"] - pr["yreference"]) * pr["yincrement"], pr["xincrement"]


ref, dt = load(a.ref)
sig, _ = load(a.sig)
falls = np.where((ref[:-1] >= 2.5) & (ref[1:] < 2.5))[0]
# keep real pulses only: REF must go below 1.5 V within 100 ns (rejects ringing re-crossings)
falls = np.array([i for i in falls if ref[i:i + int(100e-9 / dt)].min() < 1.5])
print(f"{len(falls)} falling edges of {a.ref}; showing {min(len(falls), a.max)}")
print("edge#  ref_low  sig_low  ref_recover  sig_recover  sig_edge_vs_ref")
rows = []
for k, i in enumerate(falls[: a.max]):
    w0, w1 = i + int(80e-9 / dt), i + int(250e-9 / dt)
    rl, sl = np.median(ref[w0:w1]), np.median(sig[w0:w1])
    def recover(x):
        j = np.where(x[i + int(50e-9 / dt):] > 2.5)[0]
        return j[0] * dt + 50e-9 if j.size else float("nan")
    win = sig[max(0, i - int(1e-6 / dt)): i + int(1e-6 / dt)]
    sf = np.where((win[:-1] >= 2.5) & (win[1:] < 2.5))[0]
    se = (sf[np.argmin(abs(sf - int(1e-6 / dt)))] - int(1e-6 / dt)) * dt if sf.size else float("nan")
    rr, sr = recover(ref), recover(sig)
    rows.append((rl, sl, rr, sr, se))
    print(f"{k:4d}  {rl:6.2f} V  {sl:6.2f} V  {rr*1e9:8.0f} ns  {sr*1e9:8.0f} ns  {se*1e9:8.0f} ns")
r = np.array(rows)
print(f"median: ref_low {np.nanmedian(r[:,0]):.2f} V, sig_low {np.nanmedian(r[:,1]):.2f} V, "
      f"ref_recover {np.nanmedian(r[:,2])*1e9:.0f} ns, sig_recover {np.nanmedian(r[:,3])*1e9:.0f} ns, "
      f"sig edge vs ref {np.nanmedian(r[:,4])*1e9:.0f} ns")
