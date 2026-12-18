#!/usr/bin/env python3
"""Trim the raw simulator recordings to each tool's timed window and write clips.json.

run.sh --record starts `simctl io recordVideo`, waits for its "Recording started" line
(the video's t=0), then runs the tool and writes raw/<tool>.meta: "<tool> <seconds>
<exit code> <offset>", where offset is how far into the video the tool's command began.
Each raw/<tool>.mov is cut to [offset, offset + seconds] at a constant 30 fps as
<tool>.mp4, which is also a full-resolution clip for posting on its own. simctl writes
no frames while the screen is still, so a clip can end early; the compositor holds its
last frame.
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
FFMPEG = "/opt/homebrew/bin/ffmpeg"

LABELS = {
    "argent": "Argent 0.39.0",
    "e2e": "e2e.com 0.26.1",
    "appium": "Appium 4.1.0",
    "maestro": "Maestro 2.8.0",
    "detox": "Detox 20.51.4",
}
ORDER = ["argent", "e2e", "appium", "detox", "maestro"]
FAIL_TEXT = {"detox": "APP CRASHED"}
# Clip time at which the tool's own teardown leaves the app (test already finished).
HOLD_FROM = {"e2e": 26.0}
# Seconds (clip time) during which the Trending timeline is visible in the current raw
# recordings. Measured per recording; update or empty this after re-recording.
FEED_ON_SCREEN = {
    "argent": (11.4, 13.15),
    "e2e": (16.6, 17.95),
    "appium": (13.8, 16.2),
    "detox": (14.4, 16.7),
    "maestro": (22.4, 31.1),
}

clips = []
for tool in ORDER:
    meta = RAW / f"{tool}.meta"
    if not meta.exists():
        print(f"skip {tool}: no recording")
        continue
    _, secs, rc, offset = meta.read_text().split()
    secs, passed, start = float(secs), rc == "0", float(offset)
    out = HERE / f"{tool}.mp4"
    raw = RAW / f"{tool}.mov"
    # simctl records at a variable frame rate: resample first, then trim on real timestamps
    vf = f"fps=30,trim=start={start:.3f}:duration={secs + 0.6:.3f},setpts=PTS-STARTPTS,scale=1206:2622"
    if tool in FEED_ON_SCREEN:
        # blur the live Trending timeline (third-party posts) while it is on screen
        a, b = FEED_ON_SCREEN[tool]
        vf += (f",split[base][feed];[feed]crop=1206:2110:0:330,boxblur=28:3[blur];"
               f"[base][blur]overlay=0:330:enable='between(t,{a - 0.7:.2f},{b + 0.2:.2f})'")
    if tool in HOLD_FROM:
        # the runner sends the phone to the home screen while it shuts down: keep showing the
        # app's last frame until the command exits
        hold = HOLD_FROM[tool]
        vf += f",trim=end={hold:.2f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={secs + 0.6 - hold:.2f}"
    subprocess.check_call(
        [FFMPEG, "-y", "-v", "error", "-i", str(raw), "-filter_complex", vf, "-c:v", "libx264", "-preset", "slow",
         "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(out)]
    )
    clip = {"file": out.name, "label": LABELS[tool], "dur": secs, "passed": passed}
    if not passed:
        clip["fail_text"] = FAIL_TEXT.get(tool, "FAILED")
    clips.append(clip)
    print(f"{tool}: {secs:.1f}s {'pass' if passed else 'FAIL'} -> {out.name}")

(HERE / "clips.json").write_text(json.dumps(clips, indent=2) + "\n")
