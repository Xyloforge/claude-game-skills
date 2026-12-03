#!/usr/bin/env python3
"""Build a tap-along page so the user's ears label a reference recording (see reference-analysis.md).

    python3 ref_label.py <video> <out-dir> --from S --to S
        [--marks "16.5:hit,17.4:egg,18.4:BIG,21.5:pop"]          what the eye sees (from ref_frames / ref_sound events)
        [--kinds "beat:The steady beat,crack:A crack or knock,step:The level-up sound,other:Something else"]
        [--title "Help me hear the egg"] [--question "..."]...   (repeatable; generic questions by default)

Writes <out-dir>/index.html with the video, three filtered layers (low, middle, high), a spectrogram strip, the hits
it measured in each layer, and tap lanes. The video drives the clock while the user taps; taps are matched to the
nearest measured hit (users tap late and unevenly). Serve the folder over http (the project's dev server, or
`python3 -m http.server` inside it) and open index.html; the user presses "Copy everything" and pastes it back.
Needs ffmpeg, plus librosa and numpy for the measured hits.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = [
    "The sound that carries the build: where does it start, is it a thump or a note, and does it get faster, higher, or stay the same?",
    "The hits (cracks, knocks, clicks): what do they sound like, how many, and do they come in groups?",
    "The payoff: what plays at the big moment, and is anything silent just before it?",
    "Anything else in it that makes it feel good?",
]
BANDS = {"low": "lowpass=f=230,lowpass=f=230", "mid": "highpass=f=300,highpass=f=300,lowpass=f=1600,lowpass=f=1600",
         "high": "highpass=f=2500,highpass=f=2500"}


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def measured_hits(wav, t0):
    try:
        import librosa
        import numpy as np
    except ImportError:
        print("librosa missing: no measured hits on the page (pip install librosa)")
        return {}
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    out = {}
    for name, (lo, hi) in {"low thumps": (110, 260), "notes": (300, 1600), "clicks": (2500, 9000)}.items():
        S = np.abs(librosa.stft(y, n_fft=2048, hop_length=128))
        f = librosa.fft_frequencies(sr=sr, n_fft=2048)
        env = librosa.onset.onset_strength(S=librosa.amplitude_to_db(S[(f >= lo) & (f < hi)]), sr=sr, hop_length=128)
        on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=128, units="time", delta=0.3, wait=8)
        out[name] = [round(t0 + float(t), 3) for t in on]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--from", dest="start", type=float, required=True)
    ap.add_argument("--to", dest="end", type=float, required=True)
    ap.add_argument("--marks", default="")
    ap.add_argument("--kinds", default="beat:The steady beat,crack:A crack or knock,step:The level-up sound,other:Something else")
    ap.add_argument("--title", default="")
    ap.add_argument("--question", action="append")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is missing")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    video = out / ("ref" + Path(a.video).suffix.lower())
    shutil.copyfile(a.video, video)
    dur = a.end - a.start
    cut = ["-ss", str(a.start), "-t", str(dur), "-i", str(video), "-vn", "-ac", "1", "-ar", "44100"]
    ff(*cut, str(out / "clip_all.wav"))
    for name, chain in BANDS.items():
        ff(*cut, "-af", f"{chain},loudnorm=I=-18:TP=-1", "-b:a", "160k", str(out / f"clip_{name}.mp3"))
    ff(*cut, "-lavfi", "showspectrumpic=s=1800x260:legend=0:scale=log:fscale=log:start=60:stop=10000", str(out / "spec.png"))
    marks = [[float(t), n.strip()] for t, n in (p.split(":", 1) for p in a.marks.split(",") if ":" in p)]
    kinds = [[k.strip(), n.strip()] for k, n in (p.split(":", 1) for p in a.kinds.split(",") if ":" in p)]
    config = {"video": video.name, "t0": a.start, "dur": dur, "marks": marks, "kinds": kinds, "title": a.title,
              "questions": a.question or QUESTIONS, "guesses": measured_hits(out / "clip_all.wav", a.start)}
    page = (HERE / "ref_label.html").read_text().replace("/*CONFIG*/{}", json.dumps(config))
    (out / "index.html").write_text(page)
    (out / "clip_all.wav").unlink()
    print(out / "index.html")
    print("serve the folder over http and open index.html (file:// blocks loading the clips)")


if __name__ == "__main__":
    main()
