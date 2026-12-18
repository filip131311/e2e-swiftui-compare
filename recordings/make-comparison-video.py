#!/usr/bin/env python3
"""Compose the five recorded runs into one side-by-side comparison video.

Reads clips.json (written by prepare-clips.py): one entry per tool with the trimmed
clip, its label, the wall-clock seconds of the tool's command and whether it passed.
All clips start together; each stops when its tool finished and holds its last frame.
A finished phone turns green / amber by finishing order; a failed run turns red.
Playback starts at 2x and gets faster every time a tool finishes (SPEEDS), with the
current speed shown on screen; the timers always show real seconds.

Usage: python3 make-comparison-video.py [-o out.mp4] [--duration N]
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
FFMPEG = "/opt/miniconda3/bin/ffmpeg"  # needs the drawtext filter (Homebrew's build lacks it)
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

SWM_NAVY = (0x00, 0x1A, 0x72)
SWM_NAVY_DEEP = (0x0A, 0x11, 0x33)
SWM_BLUE = (0x38, 0xAC, 0xDD)

WHITE = (0xFF, 0xFF, 0xFF)
RANK_COLOURS = [(0x2E, 0xCC, 0x71), (0x9B, 0xD6, 0x4A), (0xF0, 0xC2, 0x2E), (0xF0, 0x8A, 0x2E), (0xE0, 0x6A, 0x3A)]
SOFT = (0xB9, 0xC6, 0xEA)
SPEED = (0xFF, 0xD2, 0x3F)
ORDINALS = ["1st", "2nd", "3rd", "4th", "5th"]
FAILED = (0xE3, 0x45, 0x3B)

# --- canvas / layout -----------------------------------------------------------
CANVAS_W, CANVAS_H = 1920, 1080
PHONE_H = 660
PHONE_W = 304  # 1206:2622 device aspect, rounded to an even number
GAP = 60
PHONE_Y = 222
NAME_Y = 150
NAME_SIZE = 44
TIMER_Y = 912
TIMER_SIZE = 54
RANK_Y = 980
RANK_SIZE = 30
TITLE = "Which e2e testing framework is fastest?"
TITLE_Y = 26
TITLE_SIZE = 50
SUBTITLE = "One user flow in a real Mastodon iOS app, scripted in each framework"
SUBTITLE_Y = 92
SUBTITLE_SIZE = 27
SPEED_SIZE = 46
# Playback speed until the 1st, 2nd, ... tool has finished.
SPEEDS = [2, 3, 4, 6, 16]

BEZEL_GAP = 5
STROKE = 7
RADIUS_SCREEN = 34
PAD = 22

FPS = 30
TAIL = 3.0

CLIPS = json.loads((HERE / "clips.json").read_text())
_rank = 0
for _c in sorted(CLIPS, key=lambda c: c["dur"]):
    if _c["passed"]:
        _c["done"] = RANK_COLOURS[min(_rank, len(RANK_COLOURS) - 1)]
        _c["final"] = f"{_c['dur']:.1f}s"
        _c["rank"] = ORDINALS[min(_rank, len(ORDINALS) - 1)]
        _rank += 1
    else:
        _c["done"] = FAILED
        _c["final"] = _c.get("fail_text", "FAILED")
        _c["rank"] = ""

ROW_W = len(CLIPS) * PHONE_W + (len(CLIPS) - 1) * GAP
ROW_X = (CANVAS_W - ROW_W) // 2


def phone_x(i: int) -> int:
    return ROW_X + i * (PHONE_W + GAP)


def hexs(rgb) -> str:
    return "0x%02X%02X%02X" % rgb


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def make_background() -> Image.Image:
    """Deep-navy field with a soft Software Mansion blue glow behind the phones.

    The glow sits in the middle band only: the timers and labels sit on the dark
    navy top and bottom, where white (and the finish colours) stay legible.
    """
    base = Image.new("RGB", (CANVAS_W, CANVAS_H))
    px = base.load()
    for y in range(CANVAS_H):
        t = y / (CANVAS_H - 1)
        # deep navy -> brand navy -> deep navy, brightest across the middle
        top = lerp(SWM_NAVY_DEEP, SWM_NAVY, min(1.0, t / 0.55))
        row = lerp(top, SWM_NAVY_DEEP, max(0.0, (t - 0.55) / 0.45) ** 1.4)
        for x in range(CANVAS_W):
            px[x, y] = row

    # radial blue glow, centred on the row of phones
    glow = Image.new("L", (CANVAS_W, CANVAS_H), 0)
    d = ImageDraw.Draw(glow)
    cx, cy = CANVAS_W // 2, PHONE_Y + PHONE_H // 2
    rx, ry = int(CANVAS_W * 0.52), int(CANVAS_H * 0.42)
    steps = 60
    for i in range(steps, 0, -1):
        t = i / steps
        d.ellipse(
            [cx - rx * t, cy - ry * t, cx + rx * t, cy + ry * t],
            fill=int(120 * (1 - t) ** 1.6),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    base = Image.composite(Image.new("RGB", base.size, SWM_BLUE), base, glow)

    # gentle vignette so the edges settle down
    vig = Image.new("L", (CANVAS_W, CANVAS_H), 0)
    dv = ImageDraw.Draw(vig)
    for i in range(40):
        t = i / 40
        dv.rectangle(
            [CANVAS_W * 0.5 * t, CANVAS_H * 0.5 * t, CANVAS_W * (1 - 0.5 * t), CANVAS_H * (1 - 0.5 * t)],
            outline=int(70 * (1 - t)),
            width=max(1, CANVAS_W // 80),
        )
    vig = vig.filter(ImageFilter.GaussianBlur(60))
    return Image.composite(Image.new("RGB", base.size, SWM_NAVY_DEEP), base, vig)


def make_frame(bg: Image.Image, i: int, colour) -> Image.Image:
    """One phone's iPhone-shaped frame, as an overlay drawn on top of the video.

    The interior (a rounded rectangle the size of the screen) is transparent so the
    video shows through with rounded corners; everything outside it is filled with
    the background pixels from that exact spot, which is what hides the video's
    square corners. The stroke is drawn on top.
    """
    x, y = phone_x(i), PHONE_Y
    box = (x - PAD, y - PAD, x + PHONE_W + PAD, y + PHONE_H + PAD)
    img = bg.crop(box).convert("RGBA")

    mask = Image.new("L", img.size, 255)
    ImageDraw.Draw(mask).rounded_rectangle(
        [PAD, PAD, PAD + PHONE_W - 1, PAD + PHONE_H - 1], radius=RADIUS_SCREEN, fill=0
    )
    img.putalpha(mask)

    inset = PAD - BEZEL_GAP - STROKE // 2
    ImageDraw.Draw(img).rounded_rectangle(
        [inset, inset, img.size[0] - 1 - inset, img.size[1] - 1 - inset],
        radius=RADIUS_SCREEN + BEZEL_GAP + STROKE // 2,
        outline=colour + (255,),
        width=STROKE,
    )
    return img


def build_assets() -> None:
    ASSETS.mkdir(exist_ok=True)
    bg = make_background()
    bg.save(ASSETS / "bg.png")
    for i, c in enumerate(CLIPS):
        make_frame(bg, i, WHITE).save(ASSETS / f"frame{i}_running.png")
        make_frame(bg, i, c["done"]).save(ASSETS / f"frame{i}_done.png")


def esc(s: str) -> str:
    """Escape a drawtext/enable value for use inside a filtergraph."""
    return s.replace("\\", "\\\\").replace(":", r"\:").replace(",", r"\,").replace("'", r"\'")


def build_filter(total: float) -> str:
    n = len(CLIPS)
    parts = []
    for i, c in enumerate(CLIPS):
        parts.append(
            f"[{i}:v]scale={PHONE_W}:{PHONE_H},"
            f"tpad=stop_mode=clone:stop_duration={total - c['dur']:.3f},setpts=PTS-STARTPTS[p{i}]"
        )

    last = "bg"
    # The looped stills never end on their own, so the output length is set with -t
    # on the command line; fps=30 matches the source recordings.
    parts.append(f"[{n}:v]scale={CANVAS_W}:{CANVAS_H},setsar=1,fps={FPS},setpts=PTS-STARTPTS[bg]")
    for i in range(n):
        parts.append(f"[{last}][p{i}]overlay=x={phone_x(i)}:y={PHONE_Y}[v{i}]")
        last = f"v{i}"
    for i, c in enumerate(CLIPS):
        fx, fy = phone_x(i) - PAD, PHONE_Y - PAD
        cond = esc(f"gte(t,{c['dur']:.3f})")
        parts.append(f"[{last}][{n + 1 + 2 * i}:v]overlay=x={fx}:y={fy}[r{i}]")
        parts.append(f"[r{i}][{n + 2 + 2 * i}:v]overlay=x={fx}:y={fy}:enable='{cond}'[d{i}]")
        last = f"d{i}"

    draw = []
    for i, c in enumerate(CLIPS):
        cx = phone_x(i) + PHONE_W // 2
        d = c["dur"]
        ticking = r"%{eif:trunc(t):d}.%{eif:trunc(mod(t*10,10)):d}s"
        for text, colour, cond in (
            (ticking, WHITE, f"lt(t,{d:.3f})"),
            (c["final"], c["done"], f"gte(t,{d:.3f})"),
        ):
            draw.append(
                f"drawtext=fontfile={FONT}:fontsize={TIMER_SIZE}:fontcolor={hexs(colour)}:"
                f"x={cx}-text_w/2:y={TIMER_Y}:text='{esc(text)}':enable='{esc(cond)}'"
            )
        for colour, cond in ((WHITE, f"lt(t,{d:.3f})"), (c["done"], f"gte(t,{d:.3f})")):
            draw.append(
                f"drawtext=fontfile={FONT}:fontsize={NAME_SIZE}:fontcolor={hexs(colour)}:"
                f"x={cx}-text_w/2:y={NAME_Y}:text='{esc(c['label'])}':enable='{esc(cond)}'"
            )
        if c["rank"]:
            draw.append(
                f"drawtext=fontfile={FONT}:fontsize={RANK_SIZE}:fontcolor={hexs(c['done'])}:"
                f"x={cx}-text_w/2:y={RANK_Y}:text='{esc(c['rank'])}':enable='{esc(f'gte(t,{d:.3f})')}'"
            )

    draw.append(
        f"drawtext=fontfile={FONT}:fontsize={TITLE_SIZE}:fontcolor={hexs(WHITE)}:"
        f"x=(w-text_w)/2:y={TITLE_Y}:text='{esc(TITLE)}'"
    )
    draw.append(
        f"drawtext=fontfile={FONT}:fontsize={SUBTITLE_SIZE}:fontcolor={hexs(SOFT)}:"
        f"x=(w-text_w)/2:y={SUBTITLE_Y}:text='{esc(SUBTITLE)}'"
    )
    parts.append(f"[{last}]" + ",".join(draw) + "[real]")

    # Speed ramp: real time is cut at every finish, each later stretch plays twice as fast.
    cuts = [0.0] + sorted(c["dur"] for c in CLIPS) + [total]
    segs = []  # (real start, real end, speed)
    for k in range(len(cuts) - 1):
        speed = SPEEDS[min(k, len(SPEEDS) - 1)] if k < len(cuts) - 2 else 1  # the closing hold is real time
        if cuts[k + 1] > cuts[k]:
            segs.append((cuts[k], cuts[k + 1], speed))
    parts.append(f"[real]split={len(segs)}" + "".join(f"[s{k}]" for k in range(len(segs))))
    for k, (a, b, speed) in enumerate(segs):
        parts.append(f"[s{k}]trim=start={a:.3f}:end={b:.3f},setpts=(PTS-STARTPTS)/{speed},fps={FPS}[q{k}]")
    parts.append("".join(f"[q{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[fast]")
    badges, out_t = [], 0.0
    for a, b, speed in segs:
        length = (b - a) / speed
        if speed > 1:
            badges.append(
                f"drawtext=fontfile={FONT}:fontsize={SPEED_SIZE}:fontcolor={hexs(SPEED)}:"
                f"x=w-text_w-70:y=34:text='{esc(f'>> {speed}x speed')}':"
                f"enable='{esc(f'between(t,{out_t:.3f},{out_t + length:.3f})')}'"
            )
        out_t += length
    parts.append("[fast]" + ",".join(badges or ["null"]) + "[out]")
    build_filter.out_duration = out_t
    return ";".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=str(HERE / "comparison.mp4"))
    ap.add_argument("--duration", type=float, help="render only the first N seconds (preview)")
    args = ap.parse_args()

    build_assets()
    total = max(c["dur"] for c in CLIPS) + TAIL

    cmd = [FFMPEG, "-y", "-v", "error", "-stats"]
    for c in CLIPS:
        cmd += ["-i", str(HERE / c["file"])]
    cmd += ["-loop", "1", "-i", str(ASSETS / "bg.png")]
    for i in range(len(CLIPS)):
        cmd += ["-loop", "1", "-i", str(ASSETS / f"frame{i}_running.png")]
        cmd += ["-loop", "1", "-i", str(ASSETS / f"frame{i}_done.png")]
    cmd += ["-filter_complex", build_filter(total), "-map", "[out]"]
    cmd += ["-t", str(args.duration or build_filter.out_duration), "-r", str(FPS)]
    cmd += ["-c:v", "h264_videotoolbox", "-b:v", "14M", "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.out]

    print(f"canvas {CANVAS_W}x{CANVAS_H}, {total:.1f}s real -> {build_filter.out_duration:.1f}s video -> {args.out}")
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
