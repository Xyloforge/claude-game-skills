# Music guide (Suno)

The user makes the music in a generator such as Suno from prompts Claude writes. Claude then sets the loop and the mix.

## Writing the prompt: pick the option by scenario

| Scenario | Option |
| --- | --- |
| A stage, area, boss, menu, ending or cutscene: the mood of one place or moment is the point | **A. Vibe prompt** |
| The one loop under a long repeated core loop (a simulator, idle, collect-and-upgrade, farming, crafting or clicker game that players leave running for an hour): the music has to work hard without being noticed | **B. Designed prompt** |
| Unsure | Write A; offer B as the alternative |

### Option A: vibe prompt

**Don't list instruments.** For mood tracks, instrument lists were rejected ("just define the vibe and bpm and what we're doing, what it's for"). The generator chooses the instruments.

Describe only:
1. **What the game is and what the player is doing** at that moment (exploring a burning village, fighting a boss in a cathedral, fishing on a calm morning pier, a shop between tides).
2. **The vibe and theme** (dark gothic, cozy, tense, triumphant, eerie, melancholy, heroic, playful).
3. **The pace:** fast or slow, driving or laid-back, and a **bpm**.
4. **Its job:** "instrumental, seamless loop, background music for a game", and for a boss theme "epic boss battle theme, strong opening first bar".

Template:

```
Instrumental background music for a <genre> game: <what the player is doing, where>.
<vibe and theme words>, <fast / slow / steady>, <N> bpm.
<what it must make the player feel>. Instrumental, no vocals, seamless loop.
```

Example: "Instrumental background music for a gothic action game: a lone witch hunter fights through a burning village at night under a red moon. Dark, relentless, heroic, fast with forward momentum, 120 bpm. Should make the player feel hunted but unstoppable. Instrumental, no vocals, seamless loop."

### Option B: designed prompt (long-session loops)

Here the user asked for the opposite of A: a prompt built from how players respond to music over a long session, with the instruments, structure and exclusions spelled out. Every choice in it has a reason:

- **Medium energy that never builds or drops.** For long play, a middle level of arousal works best: high energy tires players within minutes, calm music lets them drift off. Level energy also leaves the peaks to the game: its reward moments are the climaxes, and a drop landing elsewhere blurs them.
- **A clear steady beat, no words.** Rhythmically clear, non-lyrical music is the kind predicted to keep players engaged late in a session; words compete with reading the screen.
- **The bpm of the core action.** Pick the tempo from the main repeated action (one every 0.5 s = 120 bpm, every 0.4 s = 150 bpm) so the action lands on the beat; actions in time with the music feel smoother.
- **A short motif that comes and goes.** A 3-5 note tune gives the game a sound players recognise (familiarity breeds liking). It plays in about half the sections; the others are groove or breather sections that rest the ear and delay loop fatigue.
- **The scale of the game's reward sounds.** If the chimes and coins are pitched (often a major pentatonic), ask for the same scale so every reward sounds in tune with the music.
- **Timbres that fit the theme and leave room.** Name a few instruments that carry the setting (wooden and plucked for outdoors, bells and toys for rewards), a soft round bass and a clear middle, so the game's thumps and mid-range reward sounds are never masked.
- **No intro, no outro.** Starts already playing, stops on a downbeat: it loops forever, and the first second of the game sounds alive.

Suno Custom mode has three boxes; give all three, plus a single-box version (under about 900 characters) and a short fallback (under 200) for versions with a small box:

```
STYLE: Instrumental, <theme> groove for a <genre> game, <N> BPM, <scale>, <3-5 mood words>,
<lead instrument> lead playing a short catchy <3-5>-note motif, <2-4 supporting instruments>,
soft round bass, steady soft kick, clean airy mix with room in the middle,
medium energy that never builds or drops, loopable, seamless loop

LYRICS (structure, instrumental):
[Instrumental]
[Intro: 2 bars, already playing, no fade-in]
[Theme A: the motif, with an answer]
[Groove B: motif rests, rhythm carries it]
[Theme A2: motif one step higher, doubled]
[Breather C: half the instruments drop out, beat kept]
[Theme A] [Groove B] [Theme A2] [Breather C]
[End: stop on the downbeat, no outro, no fade]

EXCLUDE: vocals, voice, choir, humming, lyrics, EDM drop, dubstep, heavy bass, distorted guitar,
<moods that would clash>, trailer, vinyl crackle
```

Sliders, where the version has them: Weirdness low (about 30%), Style Influence high (about 70%).

Tell the user how to pick between the versions they make: play each for 2 minutes of the core loop at real volume and keep the one they **notice least but would miss if it stopped**; a track that grabs attention every loop annoys by minute 10. Tie-break: the one where the core action feels most on the beat.

### Where the prompts go

Give one prompt per track: each stage, each boss, night and day variants, menus, shop, ending. Put them in `~/Downloads/<game>-music-prompts.md`, with the file name to save each result under.

## Looping

Suno songs are full songs with an intro and an outro, so looping the whole file cuts badly at the end. Loop a section the song itself repeats:

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/find_loop.py "<song>.mp3" --preview seam.wav
```

- It lists the three most likely repeat periods with the loop body for each. The top pick is not always the full section; a long verse can score a shorter phrase first.
- Listen to `seam.wav` (6 s before the jump, then 6 s after it) and use the candidate whose seam is inaudible.
- Play the intro once, then whenever playback passes the loop end, jump back by the period.
- Cut the runtime file about 2 s after the loop end. Encode stereo 96 kb/s.
- Stream long music through a media element, not a decoded buffer: 3 minutes decoded holds about 60 MB.
- Record the loop points, similarity, source bytes and runtime bytes in AUDIO.md.

## Mixing in game

- Duck the music for pause, menus and cinematics (about 35%), and for big catches or achievements; resume from the same position.
- Fade out at the end of a run, and pause it while the game is in the background (a hidden tab, a paused app).
- **Boss entrance:** the stage music fades to silence, sound builds the scene (gates, heartbeat, bell, candles, organ), and the boss theme cuts in from its first bar exactly with the title card. After a death the theme starts at once, and the stage music returns at the checkpoint.
- Each time of day or area that changes the mood gets its own track (a morning tide and a night tide).
