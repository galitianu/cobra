"""Grab the CoBra screen from OBS over its WebSocket server (OBS already has camera access).

    uv run python obs/grab.py [name]            # one PNG into captures/screen/
    uv run python obs/grab.py --list            # list scenes and inputs
    uv run python obs/grab.py --burst 20 0.5    # 20 frames, 0.5 s apart
    uv run python obs/grab.py --record 70       # OBS records 70 s; prints the video path (border codes)

Needs OBS running with WebSocket enabled (port 4455) and a Video Capture Device input
showing the capture stick. Password is read from ../.env.obs (OBS_PASSWORD); never printed.
"""
import base64
import sys
import time
from pathlib import Path

import obsws_python as obs
from dotenv import dotenv_values

PROJECT = Path(__file__).resolve().parents[2]
OUT = PROJECT / "captures" / "screen"


def password() -> str:
    pw = dotenv_values(PROJECT / ".env.obs").get("OBS_PASSWORD")
    if not pw:
        sys.exit("OBS_PASSWORD not found in .env.obs")
    return pw


def client():
    return obs.ReqClient(host="localhost", port=4455, password=password(), timeout=5)


def capture_input(c):
    """Name of the first video-capture input (falls back to the current program scene)."""
    for i in c.get_input_list().inputs:
        if "capture" in i["inputKind"] or "av_capture" in i["inputKind"]:
            return i["inputName"]
    return c.get_current_program_scene().current_program_scene_name


def shot(c, source, path, width=None, tries=10):
    for k in range(tries):  # OBS returns 702 when the stick momentarily has no frame
        try:
            r = c.get_source_screenshot(source, "png", width, None, -1)
            break
        except obs.error.OBSSDKRequestError:
            if k == tries - 1:
                raise
            time.sleep(0.2)
    data = r.image_data.split(",", 1)[1]
    path.write_bytes(base64.b64decode(data))
    return path


def record(c, seconds):
    c.start_record()
    time.sleep(seconds)
    out = c.stop_record().output_path
    return out


def main():
    c = client()
    args = sys.argv[1:]
    if args[:1] == ["--list"]:
        print("scenes:", [s["sceneName"] for s in c.get_scene_list().scenes])
        for i in c.get_input_list().inputs:
            print("input:", i["inputName"], "|", i["inputKind"])
        return
    if args[:1] == ["--record"]:
        print(record(c, float(args[1])))
        return
    src = capture_input(c)
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    if args[:1] == ["--burst"]:
        n, gap = int(args[1]), float(args[2])
        d = OUT / f"burst_{stamp}"
        d.mkdir()
        for k in range(n):
            shot(c, src, d / f"{k:04d}.png")
            time.sleep(gap)
        print(d)
    else:
        name = args[0] if args else "obs"
        print(shot(c, src, OUT / f"{stamp}_{name}.png"))


if __name__ == "__main__":
    main()
