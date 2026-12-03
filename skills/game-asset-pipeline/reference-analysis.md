# Measuring a reference game

**Optional.** Use it when the user names a game whose feel they want (a reveal, a hit, a menu, a music cue), or when
the same moment has been rejected twice and you are still guessing. Offer it in one line: "If you can record the
reference with sound, I can measure its timing instead of guessing."

Words like "calm then faster", "crispy" or "1 2 ... 1 2" leave the tempo, spacing, pitch and levels open, and every
guess is another round of rejections. A 30-second recording answers all of them in numbers.

**Copy the feel and the numbers, never the assets.** Separated stems and clips of the reference are for measuring and
for an A/B in a lab only; they never ship, and they stay out of the game's files that get committed.

## 1. Ask for a recording

- A screen recording **with the game's sound**. QuickTime on a Mac records no game audio; OBS (free) does, with its
  system-audio source. On a phone, the built-in screen recorder with media sound on.
- 2 or 3 short clips per moment, and **like for like**: if our moment has variants (one step, three steps, the
  biggest), ask for the same variants. One clip of the smallest case cannot set the length of the biggest.
- Nothing else playing on the machine; game volume normal.

## 2. Tools

Install once, in their own environment (about 2 GB, because Demucs brings PyTorch; say so before installing):

```sh
python3 -m venv ~/.venvs/audio-analysis
~/.venvs/audio-analysis/bin/pip install demucs librosa soundfile pillow scenedetect opencv-python-headless
```

| Tool | What it answers |
| --- | --- |
| [Demucs](https://github.com/facebookresearch/demucs) | Splits the mix into drums, bass, other and vocals: the music comes away from the effects, so a beat or a crack can be measured on its own. Seconds per clip on a GPU (Apple `mps`, CUDA), slower on CPU. |
| [librosa](https://github.com/librosa/librosa) | Hits (onsets), the spacing between them, the pitch of each, quiet stretches. |
| [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) | Every flash, cut and big visual change, with its time. |
| FFmpeg | Frames, audio, filtered layers, spectrograms. |

The scripts below wrap them. Run them with the environment's Python (`~/.venvs/audio-analysis/bin/python`).

## 3. The picture: what happens when

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_sound.py events <video>                       # flashes and cuts, in seconds
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_frames.py <video> out/whole --fps 2           # the whole clip
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_frames.py <video> out/moment --from 16 --to 22.5 --fps 8 --cols 8 --rows 7
```

Read the sheets and write the visual timeline: when the moment starts, each step (text pop, number count-up, camera
punch-in, flash), how long each holds, when the payoff lands and how long it stays.

## 4. The sound: what plays when

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_sound.py stems <video> out/st          # out/st/sep/htdemucs/mix/*.wav
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_sound.py spec out/st/sep/htdemucs/mix out/spec.png --from 11 --to 23 --marks "11.6:shot,16.7:hit,21.5:pop"
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_sound.py pitch out/st/sep/htdemucs/mix/other.wav out/pitch.png --from 11.5 --to 22
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_sound.py measure out/st/sep/htdemucs/mix/other.wav --from 16.4 --to 21.6 --band 380-560
```

- **spec:** one strip per stem on one time grid. Where does the music stop and start? Which stem holds the beat, the
  cracks, the payoff?
- **pitch:** tones against note lines. A beat that climbs A, B, C ..., a glide, a held note all show here.
- **measure:** each hit's time, gap, loudness and main pitch in a band, the median gap, and the quiet stretches.
  Narrow the band to one sound (the beat's tone, the crack's click) to read just that sound.
- Check the sound against the picture on one obvious event (a flash with a hit). Screen recordings are usually in
  sync; if not, shift by the offset before comparing.

## 5. The user's ears

Measurement finds hits; only the user knows which one is "the du du du" they mean. Build a tap-along page:

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/ref_label.py <video> out/label --from 16.4 --to 22.6 --marks "16.7:hit,18.6:BIG,21.5:pop" --kinds "beat:The steady beat,crack:A crack or knock"
```

Serve the folder over http (the project's dev server, or `python3 -m http.server` in it) and give the user the link.
The video plays while they tap (they see what makes each sound); Low, Middle and High play one layer at a time; taps
are matched to the nearest measured hit, because people tap late and unevenly. They press "Copy everything" and paste
it back. Treat the raw tap times as rough (about 0.1 s).

## 6. Compare like for like

Log what our game actually plays (patch the audio engine's source start, or the engine's own sound log) and lay both
timelines side by side for the same variant: first hit, each step, the payoff, the length, the gaps, the silences.
Write the differences as numbers ("theirs: the payoff 4.1 s after the start, ours 5.5 s; their beat stays at 0.2 s,
ours speeds up").

## 7. Rebuild it in a lab, with an A/B

Make a lab preset timed on the measurements, with the game's real timings, and an A/B: the reference's stems
(comparison only) against ours, lined up on one event, at about one loudness. The user picks by ear; only the pick
goes into the game. Where the reference is silent on a case (a variant it does not show), say the timing is invented.

## What this has taught so far

- **The build is often in the pitch, not the tempo.** A steady beat whose note rises in one smooth line (no flat
  stretch, no skipped beat at a hit) reads as rising tension; a beat that only speeds up reads as panic.
- **The music cuts on the action** and the moment's own beat carries it; two tempos at once is noise.
- **Short, placed silences:** a 0.1 to 0.4 s hush right before the payoff, never a gap in the middle.
- **Hits in pairs on the beat**, the beat continuing under them, beat the drum roll.
- **Lengths scale per step:** a one-step moment runs about 4 s; each step adds about a second.
