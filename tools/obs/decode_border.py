"""Decode the CoBra border from a video: brightness timeline, runs, and diag03/diag04 fail reports.

    uv run python obs/decode_border.py VIDEO [--crop W:H:X:Y] [--fps 20]

Default crop is the left border strip of an OBS capture-card recording (720x480).
For phone videos pass --crop for a border region (after scaling to 640 px wide).
"""
import argparse
import subprocess
import sys

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("video")
p.add_argument("--crop", default="40:200:30:140", help="W:H:X:Y of a border-only region")
p.add_argument("--scale", type=int, default=0, help="scale width first (0 = native)")
p.add_argument("--fps", type=float, default=20)
a = p.parse_args()

w, h, _, _ = (int(v) for v in a.crop.split(":"))
vf = (f"scale={a.scale}:-1," if a.scale else "") + f"fps={a.fps},crop={a.crop},format=gray"
raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", a.video, "-vf", vf,
                      "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
n = len(raw) // (w * h)
if n == 0:
    sys.exit("no frames decoded")
b = np.median(np.frombuffer(raw[: n * w * h], np.uint8).reshape(n, -1), axis=1)
lo, hi = b.min(), b.max()
print(f"{n} frames, {n / a.fps:.1f} s, border brightness {lo:.0f}..{hi:.0f}")
if hi - lo < 40:
    print(f"border constant: {'BRIGHT' if lo > 128 else 'DARK'} (no flashing)")
    sys.exit(0)
s = b > (lo + hi) / 2
runs, i = [], 0
while i < n:
    j = i
    while j < n and s[j] == s[i]:
        j += 1
    runs.append(("W" if s[i] else "B", i / a.fps, (j - i) / a.fps))
    i = j
for c, t, d in runs:
    print(f"  {c} at {t:6.2f} s for {d:5.2f} s")

# diag03/diag04 fail report: >4 s black, N short whites (region), 16 bit flashes (long=1)
for k, (c, t, d) in enumerate(runs):
    if c == "B" and d > 4 and k + 1 < len(runs):
        r = runs[k + 1:]
        region = 0
        while r and r[0][0] == "W" and r[0][2] < 0.6:
            region += 1
            if len(r) > 1 and r[1][2] > 1.5:  # long gap after last region flash
                r = r[1:]
                break
            r = r[2:]
        bits = "".join("1" if d2 > 0.8 else "0" for c2, _, d2 in r if c2 == "W")[:16]
        if len(bits) == 16:
            print(f"FAIL REPORT at {t:.1f} s: region {region}, bad bits {int(bits[:8], 2):02X}h, address {int(bits[8:], 2):02X}xxh")
        else:
            print(f"partial report at {t:.1f} s: region {region}, bits so far {bits!r}")
