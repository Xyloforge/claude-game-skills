# Sound effects guide

**The more realistic, the better.** Real recorded foley from several free libraries, layered, trimmed and mixed. Synth beeps, placeholder sounds and one sample reused for unrelated actions read as unfinished.

## Everything gets a sound, including the UI and HUD

Make a sound list as part of the feature, before building it, and source all of it in the same turn. Reuse a file only when it genuinely fits (a whoosh for a whoosh). In the report, list which sounds are new and which are reused.

**Gameplay:** every attack (light, heavy, charged), every impact by material (flesh, armor, wood, stone, water), parry or clash, dodge, jump and land, footsteps by surface, hurt, death, body fall, pickups, ammo and reload, an empty click, every enemy's tell, attack and pain (rate-limited), every boss move, environment hazards, doors, gates, bells, breakables.

**UI and HUD (the part AIs skip):**
- **Buttons:** hover tick, click or press, back or cancel, a denied click (can't afford, locked).
- **Menus:** open and close (a paper rustle, wood, stone or metal to match the game's material), tab switch, page turn or swipe, slider tick, toggle on and off.
- **Economy:** coin gain (small and big variants), coin count-up ticks, purchase, upgrade level-up, equip.
- **Progress:** star pop (one per star, rising pitch), rank up, new record, NEW discovery card, level complete, quota met, streak.
- **Alerts:** a notification or toast, the timer's warning pulse in the last seconds, low health heartbeat, a boss bar appearing, a title card hit, loading done, a game over sting.
- **Collection:** a journal opening, an item reveal, a rarity reveal that sounds bigger at each tier.

Every UI sound pairs with an animation of the same moment: a button pressing in, a panel opening with an overshoot, a counter bumping, a star popping with sparkles. Sound and motion are built together.

## Where sounds may come from: free, no credit

A game page with ads is commercial use, and a credit line is easy to forget. Use only sounds that are **free for commercial use with no credit required**:

| Site | Licence | Tool | Notes |
| --- | --- | --- | --- |
| Pixabay | Pixabay Content License | `px` | Large. Many items by "freesound_community" are Freesound re-uploads, so it overlaps with Freesound. Flags AI-generated items. |
| Freesound | **CC0 only** | `fs` | The deepest foley library (many recordists take 20 to 30 variations of one action). The search is filtered to CC0 and each download re-checks the sound's own page. Gives the 128 kb/s preview without an account (enough after processing); originals need a free login. |
| Mixkit | Mixkit Sound Effects Free License | `mk` | Small, clean, well-produced. Its pages mix in paid Envato items; the tool drops those. Phrase searches often miss, so it also tries each word's tag page. |
| Kenney | CC0 | `kenney` | Game packs (impact, interface, UI, RPG, sci-fi, casino, digital). Simple and dry, good for UI. Downloads a whole pack. |
| Sonniss GDC Game Audio Bundle | Royalty-free, no credit | by hand | Studio-quality libraries, tens of GB a year, behind a bot check: the user downloads a bundle once, then pick from it on disk. |
| OpenGameArt | **CC0 only** | by hand | Mixed quality; check each item's licence. |
| Own recordings or synthesis | Yours | | A phone recording of the real thing in a quiet room often beats every library for one specific sound (an egg crack, a coin on a table). |

**Never:** anything CC-BY or NC (needs credit or bans commercial use), ZapSplat's free tier (needs credit), BBC Sound Effects (personal use only). Royalty-free still means the site keeps the copyright: using a sound in a game is allowed, reselling the raw file as a sound pack is not.

**Mix your sources.** A game built only from one library sounds like every other game built from it. Search every site for each sound and pick across them.

## Finding sounds

```sh
node ${CLAUDE_SKILL_DIR}/scripts/free_sfx.mjs search <raw-dir> "egg crack" "shell snap" "eggshell"
node ${CLAUDE_SKILL_DIR}/scripts/free_sfx.mjs search <raw-dir> --sites fs,mk "coin drop"
node ${CLAUDE_SKILL_DIR}/scripts/free_sfx.mjs search <raw-dir> --pages 3 --skip <game>/AUDIO.md "coin drop"
node ${CLAUDE_SKILL_DIR}/scripts/free_sfx.mjs get <raw-dir> crack1=fs:244746 crack2=px:362042 pop=mk:3192
node ${CLAUDE_SKILL_DIR}/scripts/free_sfx.mjs kenney <raw-dir>                 # list the audio packs
node ${CLAUDE_SKILL_DIR}/scripts/free_sfx.mjs kenney <raw-dir> impact-sounds   # download and unpack one
```

- `search` saves the results per site and prints `site:id`, length, title and author, and flags AI-generated items. **Avoid AI-generated items.**
- `--pages 3` reads three result pages per site (about 50 from Pixabay and 45 from Freesound per phrase, against 20 and 15). Page 1 alone keeps landing on the same popular sounds, which is how games end up sounding alike.
- `--skip <game>/AUDIO.md` (repeatable, a file or folder) leaves out every sound the game already uses, read from the page links AUDIO.md records, `site:id` tokens or the tool's own source files. A new feature then never reuses a sound by accident; reuse stays a deliberate choice.
- `get` downloads by `site:id` inside a browser session and saves `<name>-source.json` (site, licence, title, author, page URL, SHA-256) for AUDIO.md.
- A Kenney pack lands in `<raw-dir>/kenney-<pack>/` with a `source.json`; copy the chosen files into `<raw-dir>` as `<key>.ogg` for the processing step.
- Keep raw downloads outside the game folder; only processed files ship.

**Choosing:** search 2 to 4 phrasings per sound on every site. Prefer short, dry, close recordings; a sound pack's single hits beat a long montage. Take 2 or 3 variants for anything that repeats (swings, hits, footsteps, coins); a recordist's numbered series on Freesound ("crack1" to "crack26") is ideal for that. Read titles critically: "cinematic" and "epic" are often over-produced.

**Why plain downloaders fail (and what not to do):** Pixabay and others sit behind bot protection. curl, wget, Python requests, Node fetch, and Playwright's bundled Chromium (it announces "HeadlessChrome") get a 403 or a verification page. What works: installed Chrome (`channel: "chrome"`) with a normal Chrome user-agent, reading the results the page itself shows, fetching each file from inside that page, pausing about 2 s between requests, and keeping batches to a few dozen.

Never solve CAPTCHAs or guess file URLs. If a site shows a verification page, skip it (the tool reports which) or, if the sandbox has no real internet, ask the user to download the chosen sounds by hand into a folder such as `~/Downloads/<game>-sfx/`, then run only the processing step, which needs no network.

## Processing

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/process_sfx.py <raw-dir> <game>/audio spec.json
```

Per sound in `spec.json`: `max` seconds kept, `fade` out, `peak` dBFS (impacts -1 to -2, swings -3, UI -4 to -6, loops and ambience -6 to -8), optional `start`, `lowpass` / `highpass`, `loop`. Defaults: lead silence trimmed below -50 dBFS, mono 44.1 kHz, MP3 64 kb/s (long ambience 40 to 96 kb/s). It prints the byte table for AUDIO.md.

Shape the sound to the moment: low-pass a can so it lands dull and waterlogged, cut the rumble off a chest, keep a splash under 650 ms so it matches the visible spray.

## Playback rules (in the game's audio code)

- Layer samples per event and pick one at random with slight pitch jitter, so repeats never sound identical.
- Rate-limit voices globally. Pain cries only on heavy blows; light hits and probes are silent.
- Separate buses and sliders for SFX and music, saved apart from the save file.
- Pause everything when the game pauses or goes to the background (a hidden tab, a minimized window, a paused app); cancel pending cues.
- Unlock audio on the first tap (silent buffer for iOS). Loading sound never blocks the start; until a file decodes, play nothing or a quiet synth stand-in.
- Ambience beds per area and time of day (fire crackle, wind, sea, crickets), with occasional one-shots spaced out (distant gulls).

## AUDIO.md record

A source table (runtime file, site, licence, title, author, ID or page linked, original bytes, runtime bytes), the processing settings, the total reduction, what was reused, and the music section ([music-guide.md](music-guide.md)).
