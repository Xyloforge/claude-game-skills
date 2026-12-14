# Title and menu screens

Read this before building or restyling a title screen, mode select, setup, pause, results or any other screen outside
play. It extends section 9a of [SKILL.md](SKILL.md).

Most AI-built games have the same tell: the menu is a **web page laid over a game**. A dark rounded card with a thin
border, a small letter-spaced caption, a big plain-font title, a grey sentence and a mint call-to-action button. It
looks like a product landing page, and it could belong to any game. A finished game's menu belongs to that game: the
controls, the title and what moves behind them all come from its world.

## The target

**The controls themselves carry the theme.** Painted barn planks with nails on a farm brawler, parchment and brass in
an alchemy workshop, a screen-printed ticket on an underground fight poster, a broadcast lower-third on a sports
game. Cut the controls out of the screenshot and they still say which game they belong to.

There are two ways to get there; pick one per game and keep it on every menu screen:

- **Material plates.** Each main button is a plate made of a material from the world, with an icon and a short
  label. The primary action is the biggest and brightest plate, secondary actions are smaller, small utilities are
  icon tiles (with a short label under them when the icon alone could be mistaken).
- **A type-led list**, as in Skyrim or The Witcher 3: plain words in a display face from the world, separated and
  marked by an ornament from it (a carved rule, a wolf head, a rune), over a strong moving background. This only
  works when the typeface, the ornament and the background are all unmistakably the game's. It still has to pass
  the crop test below.

Flat graphic styling is fine when the source in the world is flat itself: a TV broadcast package, a printed poster,
a sci-fi terminal. Then the flatness is the theme.

## Never

- A dark or translucent rounded panel with a thin border as the only styling.
- A small letter-spaced caps caption above the title ("DRIVE CAMBODIA", "CAREER").
- The game's title set in the body font.
- Sentences on the menu: "Choose your mode", "Pause anytime with Esc or P", how-to-play paragraphs. Labels are one to
  three words. Teach controls in the first seconds of play and in the key strip (section 9e).
- A stack of identical buttons that differ only by fill colour.
- A static poster or painted picture as the whole background.

## Behind the menu: something that lives

The background is rendered by the game and moves. It does not have to be gameplay. Pick what shows the game best:

- **A hero object in a dark space.** An in-game item, emblem, weapon, trophy or the logo itself, floating or turning
  slowly in a dark room, cut by light, with smoke, dust, embers or snow drifting past. Skyrim's title is its dragon
  emblem in drifting smoke.
- **A beautiful scene from the game.** A chosen camera shot of the world that is not play: a vista, a quiet camp, the
  arena before the crowd arrives. Give it life: weather, idle characters, flickering light, a slow camera drift. The
  Witcher 3 opens on an animated scene from its world, and the scene changes with the expansion being played.
- **The game itself.** Live play, a bot match or an attract mode behind the controls: the fighters sparring in the
  cage, the cars lapping the track, the slime bouncing through the garden.

Whichever it is, the controls leave its focal point visible: never put the panel over the hero object, the fighter's
face or the vehicle. A 2D game can do the same with parallax layers, particles and idle animation. Only when the game
has nothing to render yet may a painted backdrop stand in, and it is listed as a stand-in.

## Mockup first, approved before building

1. **Write the menu plan in the spec, in a few lines:** the world material for the controls, plates or type-led, the
   background (which object, scene or live view, and what moves in it), and the menu's buttons in priority order.
2. **Capture the planned background** as the game renders it: a camera shot of the scene, the hero object lit in its
   dark space, or a frame of live play. If the game cannot render it yet, the image model paints a stand-in and the
   mockup says so.
3. **Make one mockup of the title screen per orientation the game supports** (portrait, landscape, or both), on that
   capture, by the first art route below that you can use.
4. **Show the mockup with the plan and ask plainly:** "Approve this menu direction, or tell me what to change." Build
   no menu screen until the answer is yes. Changes mean a new mockup, not a guess.

The mockup is the target for the controls, the title and the layout. The shipped background is still the live one
from the plan, never the mockup image.

## Getting the art

Make the mockup, then the parts: the logo, the button plates or ornaments, a panel frame if one is needed, and the
icons. Use the first route you can:

| Route | When | How |
| --- | --- | --- |
| A. Claude generates | Claude can run an image generator from its tools (a CLI such as Codex, an image API) | Claude writes the prompts, generates the mockup, then a UI kit sheet and the logo, and cuts them into parts. |
| B. The person pastes the prompts | No generator in Claude's tools, but the person can use any image model in a browser (ChatGPT, Gemini, Copilot and others; free tiers are enough) | Claude writes every prompt into one file. The person pastes each one, attaching the background capture where the prompt says so, and saves the PNGs into the folder Claude names. Claude cuts, encodes and wires them in. About three images: mockup, UI kit sheet, logo. |
| C. No image model | Nobody can generate images | Claude draws the material in code: wood grain and paper texture from gradients and noise (an SVG `feTurbulence` filter, a shader, a noise texture), bevels from layered strokes, rivets, stitches, hand-drawn vector icons. The mockup is a static page or scene over the background capture, screenshotted at each supported size. Free CC0 packs (Kenney's UI packs, for one) are fine too, with the source recorded in `ART.md`. |

Route C still passes every rule in this file. Having no image model is never a reason to ship a plain card.

Prompt templates. Fill the brackets from the menu plan:

- **Mockup:** "[Portrait 9:16 / Landscape 16:9] title screen mockup for [genre] game set in [world]. Use the attached
  image as the background, unchanged [or: background is (the hero object / scene) in (lighting), with (smoke, rain,
  dust)]. Menu controls made of [material]. Game logo '[title]' as custom display lettering. One large [primary verb]
  button, [two] smaller buttons, small icon buttons with one-word labels under them. The [focal point] stays visible
  and is not covered by the menu. No other text. Polished commercial game UI, readable at phone size."
- **UI kit sheet:** "Game UI kit sprite sheet in the style of [material] for [world]. Transparent background (or flat
  solid #FF00FF if transparency is not possible). Items spaced well apart, front view, no perspective, lighting from
  top-left, NO text: one wide primary button plate, one narrower secondary plate, one square icon tile, one panel
  frame with decorated corners, icons for [play, settings, sound, ...]."
- **Logo:** "Game logo lettering that reads exactly '[title]', [style from the world], on a transparent background
  (or flat solid #FF00FF), centred, no other text."

Cutting, frames that stretch (9-slice), encoding and the `ART.md` record are in the `game-asset-pipeline` skill
(`art-prompts.md`, `ui-frames.md`). Without it: a frame that stretches is drawn as 9 slices from one image, or with
CSS `border-image` in a browser.

## Building it

- **Labels, numbers and states stay live text** in a bundled display font, never baked into images: only the logo
  may have words in the art. Check the longest supported translation, and use a font that covers every supported
  script (Khmer, Thai, Arabic, CJK) for those languages, even if the Latin title font does not.
- **Buttons react** on hover, focus and press (lift, sink, a squash), each with its own sound (section 9c), and the
  focus mark is visible on any background (section 9d).
- **One hero action** per menu screen, the brightest and biggest thing in the controls (section 9a).
- **Load the menu first** so it shows within a second or two (section 13).

## Menu check (before saying done)

1. Screenshot the title screen and every other menu screen at each supported orientation, at desktop and phone
   sizes, in every supported language.
2. **Crop test:** crop to the controls only, without the background. If they could belong to any game, fail.
3. **Mockup test:** put the title screen next to the approved mockup. If it drifted back toward a plain card, fail.
4. **Life test:** the background moves and is rendered by the game, not a still image; its focal point is not under
   the controls.
5. **Thumbnail test:** at thumbnail size the primary action is the first thing the eye finds.
6. Nothing from the "Never" list appears. Report the screenshots next to the mockup.
