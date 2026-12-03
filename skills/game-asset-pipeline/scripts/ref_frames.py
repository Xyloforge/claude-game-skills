#!/usr/bin/env python3
"""Timestamped contact sheets of a reference video, to time what the eye sees.

    python3 ref_frames.py <video> <out-prefix> [--from S] [--to S] [--fps 2] [--width 320] [--cols 6] [--rows 4]

Writes <out-prefix>-0.png, -1.png ... : frames in reading order, each stamped with its time in the video (seconds).
Use --fps 2 for the whole clip (what happens when), then --fps 8 over one moment (flashes, punch-ins, text pops,
holds). Needs ffmpeg and Pillow.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Pillow is missing: pip install pillow")


def extract(video, start, end, fps, width, tmp):
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if start:
        cmd += ["-ss", str(start)]
    if end:
        cmd += ["-t", str(end - (start or 0))]
    cmd += ["-i", str(video), "-vf", f"fps={fps},scale={width}:-1", str(Path(tmp) / "f%05d.png")]
    subprocess.run(cmd, check=True)
    return sorted(Path(tmp).glob("f*.png"))


def sheets(frames, prefix, start, fps, cols, rows):
    per = cols * rows
    w, h = Image.open(frames[0]).size
    out = []
    for s in range(0, len(frames), per):
        chunk = frames[s:s + per]
        r = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * w, r * (h + 2)), "black")
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(chunk):
            x, y = (i % cols) * w, (i // cols) * (h + 2)
            sheet.paste(Image.open(f), (x, y))
            t = (start or 0) + (s + i) / fps
            d.rectangle([x, y, x + 58, y + 15], fill="black")
            d.text((x + 3, y + 2), f"{t:6.2f}s", fill="yellow")
        path = f"{prefix}-{s // per}.png"
        sheet.save(path)
        out.append(path)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("prefix")
    ap.add_argument("--from", dest="start", type=float, default=0.0)
    ap.add_argument("--to", dest="end", type=float, default=None)
    ap.add_argument("--fps", type=float, default=2.0)
    ap.add_argument("--width", type=int, default=320)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--rows", type=int, default=4)
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is missing")
    with tempfile.TemporaryDirectory() as tmp:
        frames = extract(a.video, a.start, a.end, a.fps, a.width, tmp)
        if not frames:
            sys.exit("no frames: check --from / --to")
        for p in sheets(frames, a.prefix, a.start, a.fps, a.cols, a.rows):
            print(p)


if __name__ == "__main__":
    main()
