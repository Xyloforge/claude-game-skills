#!/usr/bin/env python3
"""Measure a reference game's sound and picture from a screen recording (see reference-analysis.md).

  ref_sound.py stems   <video> <out-dir>                  music and effects apart (Demucs): drums, bass, other, vocals
  ref_sound.py events  <video>                            every flash, cut and big visual change, with its time
  ref_sound.py spec    <wav-or-stems-dir> <out.png> --from S --to S [--marks "16.5:hit,18.4:BIG"]
                                                           spectrogram strips (one per stem) on one time grid
  ref_sound.py pitch   <wav> <out.png> --from S --to S [--band 100-1000] [--marks ...]
                                                           close-up of the tones with note lines: a beat that climbs
                                                           A, B, C ... or a glide shows here
  ref_sound.py measure <wav> --from S --to S [--band 120-260] [--json out.json]
                                                           hits (time, gap, loudness, main pitch) and quiet stretches

Run it with the Python that has the tools (reference-analysis.md, "Tools"): demucs, librosa, soundfile, pillow,
scenedetect. ffmpeg must be on the PATH.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def need(mod, pip):
    try:
        return __import__(mod)
    except ImportError:
        sys.exit(f"{mod} is missing: pip install {pip} (see reference-analysis.md)")


def ffmpeg(*args):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is missing")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def cmd_stems(a):
    torch = need("torch", "demucs")
    need("demucs", "demucs")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / "mix.wav"
    ffmpeg("-i", a.video, "-vn", "-ac", "2", "-ar", "44100", str(wav))
    dev = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    subprocess.run([sys.executable, "-m", "demucs", "-n", "htdemucs", "-d", dev, "-o", str(out / "sep"), str(wav)], check=True)
    stems = out / "sep" / "htdemucs" / "mix"
    for f in sorted(stems.glob("*.wav")):
        print(f)
    print("mix:", wav)


def cmd_events(a):
    sd = need("scenedetect", "scenedetect opencv-python-headless")
    from scenedetect.detectors import ContentDetector
    v = sd.open_video(a.video)
    sm = sd.SceneManager()
    sm.add_detector(ContentDetector(threshold=a.threshold, min_scene_len=3))
    sm.detect_scenes(v)
    times = [s[0].seconds for s in sm.get_scene_list()]
    print("visual changes (s):", " ".join(f"{t:.2f}" for t in times))


def load(path, start, end, sr=22050):
    librosa = need("librosa", "librosa")
    y, sr = librosa.load(str(path), sr=sr, mono=True, offset=start, duration=end - start)
    return y, sr


def parse_marks(s):
    out = []
    for part in (s or "").split(","):
        if ":" in part:
            t, n = part.split(":", 1)
            out.append((float(t), n.strip()))
    return out


def strip(y, sr, lo, hi, width, height, log_freq=True):
    import numpy as np
    librosa = need("librosa", "librosa")
    Image = need("PIL.Image", "pillow")
    S = np.abs(librosa.stft(y, n_fft=4096, hop_length=128))
    f = librosa.fft_frequencies(sr=sr, n_fft=4096)
    m = (f >= lo) & (f < hi)
    A = 20 * np.log10(S[m] + 1e-6)
    A = np.clip((A - A.max() + 70) / 70, 0, 1)
    if log_freq:
        fm = f[m]
        rows = np.geomspace(lo, hi, height)
        A = np.stack([A[min(len(fm) - 1, np.searchsorted(fm, r))] for r in rows])
    img = (A[::-1] * 255).astype("uint8")
    from PIL import Image as Im
    return Im.fromarray(img).resize((width, height)).convert("RGB")


def grid(d, x0, w, h_top, h_bot, start, end, marks):
    span = end - start
    step = 0.5 if span <= 8 else 1 if span <= 20 else 2
    t = step * round(start / step)
    while t <= end:
        x = x0 + (t - start) / span * w
        d.line([x, h_top, x, h_bot], fill=(70, 70, 70))
        d.text((x + 2, h_bot + 2), f"{t:g}s", fill="yellow")
        t += step
    for t, n in marks:
        x = x0 + (t - start) / span * w
        d.line([x, h_top, x, h_bot], fill=(0, 220, 255))
        d.text((x + 2, h_bot + 16), n, fill=(0, 220, 255))


def cmd_spec(a):
    from PIL import Image, ImageDraw
    src = Path(a.src)
    files = [src] if src.is_file() else [src / f"{n}.wav" for n in ("drums", "bass", "other", "vocals") if (src / f"{n}.wav").exists()]
    W, H = 2000, 220
    strips = [(f.stem, strip(*load(f, a.start, a.end), 40, 10000, W, H)) for f in files]
    out = Image.new("RGB", (W, H * len(strips) + 40), "black")
    d = ImageDraw.Draw(out)
    for i, (name, im) in enumerate(strips):
        out.paste(im, (0, i * H))
        d.text((6, i * H + 4), name.upper(), fill="white")
    grid(d, 0, W, 0, H * len(strips), a.start, a.end, parse_marks(a.marks))
    out.save(a.out)
    print(a.out)


NOTES = [("C", 0), ("D", 2), ("E", 4), ("F", 5), ("G", 7), ("A", 9), ("B", 11)]


def cmd_pitch(a):
    from PIL import ImageDraw
    import numpy as np
    lo, hi = (float(v) for v in a.band.split("-"))
    y, sr = load(a.src, a.start, a.end)
    W, H = 2000, 560
    im = strip(y, sr, lo, hi, W, H, log_freq=False)
    d = ImageDraw.Draw(im)
    for octave in range(1, 8):
        for name, semi in NOTES:
            hz = 440 * 2 ** ((octave - 4) + (semi - 9) / 12)
            if lo <= hz < hi:
                yy = H - (hz - lo) / (hi - lo) * H
                d.line([0, yy, W, yy], fill=(0, 70, 130))
                d.text((2, yy - 11), f"{name}{octave}", fill=(90, 170, 255))
    from PIL import Image
    out = Image.new("RGB", (W, H + 34), "black")
    out.paste(im, (0, 0))
    grid(ImageDraw.Draw(out), 0, W, 0, H, a.start, a.end, parse_marks(a.marks))
    out.save(a.out)
    print(a.out)


def cmd_measure(a):
    import numpy as np
    librosa = need("librosa", "librosa")
    y, sr = load(a.src, a.start, a.end, sr=44100)
    lo, hi = (float(v) for v in a.band.split("-"))
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=256))
    f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    band = S[(f >= lo) & (f < hi)]
    env = librosa.onset.onset_strength(S=librosa.amplitude_to_db(band), sr=sr, hop_length=256)
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=256, units="time", delta=a.delta, wait=4)
    T = librosa.frames_to_time(np.arange(S.shape[1]), sr=sr, hop_length=256)
    tonal = (f >= 250) & (f < 2000)
    hits = []
    for t in on:
        i = int(np.searchsorted(T, t + 0.02))
        col = S[tonal, i:i + 4].mean(1)
        hz = float(f[tonal][col.argmax()])
        lvl = float(20 * np.log10(np.sqrt((y[int(t * sr):int((t + 0.05) * sr)] ** 2).mean()) + 1e-9))
        hits.append({"t": round(a.start + float(t), 3), "db": round(lvl, 1), "hz": round(hz, 1), "note": librosa.hz_to_note(hz)})
    for k, h in enumerate(hits):
        h["gap"] = round(h["t"] - hits[k - 1]["t"], 3) if k else None
    win = int(0.02 * sr)
    rms = np.array([np.sqrt((y[i:i + win] ** 2).mean()) for i in range(0, len(y) - win, win)])
    quiet, run = [], None
    for k, v in enumerate(20 * np.log10(rms + 1e-9) < a.quiet):
        if v and run is None:
            run = k
        if not v and run is not None:
            if (k - run) * 0.02 >= 0.08:
                quiet.append([round(a.start + run * 0.02, 2), round((k - run) * 0.02, 2)])
            run = None
    print(f"hits in {lo:g}-{hi:g} Hz ({len(hits)}):")
    for h in hits:
        print(f"  {h['t']:7.3f}s  gap {h['gap'] if h['gap'] is not None else '-':>6}  {h['db']:6.1f} dB  {h['hz']:7.1f} Hz {h['note']}")
    gaps = [h["gap"] for h in hits[1:]]
    if gaps:
        print(f"gap median {np.median(gaps):.3f} s, min {min(gaps):.3f}, max {max(gaps):.3f}")
    print("quiet stretches (start, length) under", a.quiet, "dBFS:", quiet or "none")
    if a.json:
        Path(a.json).write_text(json.dumps({"hits": hits, "quiet": quiet}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stems"); s.add_argument("video"); s.add_argument("out")
    s = sub.add_parser("events"); s.add_argument("video"); s.add_argument("--threshold", type=float, default=18)
    for name in ("spec", "pitch", "measure"):
        s = sub.add_parser(name)
        s.add_argument("src")
        if name != "measure":
            s.add_argument("out")
        s.add_argument("--from", dest="start", type=float, required=True)
        s.add_argument("--to", dest="end", type=float, required=True)
        s.add_argument("--marks", default="")
        if name == "pitch":
            s.add_argument("--band", default="100-1000")
        if name == "measure":
            s.add_argument("--band", default="120-260")
            s.add_argument("--delta", type=float, default=0.25)
            s.add_argument("--quiet", type=float, default=-50.0)
            s.add_argument("--json", default=None)
    a = ap.parse_args()
    {"stems": cmd_stems, "events": cmd_events, "spec": cmd_spec, "pitch": cmd_pitch, "measure": cmd_measure}[a.cmd](a)


if __name__ == "__main__":
    main()
