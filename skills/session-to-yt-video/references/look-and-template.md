# The look, and how the template works

`hfsrc/template.src.html` is one HyperFrames composition (1920×1080, 30 fps). `build.py` fills it with
`window.DATA` (all timing), the `<video>` clip elements, `codepanel.js` and `diagrams.js`. One JS function
`render(t)` draws every frame from DATA. A paused GSAP 3.15 timeline drives it:
`window.__timelines['main']`, `onUpdate → render(S.t)`; the root is
`<div id="root" data-composition-id="main" data-start="0" data-duration="TOTAL" data-width="1920" data-height="1080">`.
Clips: `<video class="clip" data-start data-duration data-media-start data-track-index muted playsinline>`;
narration: `<audio class="clip" src="assets/narration.wav" data-track-index="3">` (render.py re-muxes it anyway).
`render(t)` must be a pure function of t: no Math.random, Date or state that depends on the frame order
(render.py renders each scene separately with `--start/--end`, and snapshot seeks to arbitrary times). Seeded `rng(seed)` is fine.
Fonts: Lato, IBM Plex Mono and Archivo Black are not installed locally; HyperFrames loads them at render time.

## Layout
- Warm brown wall (radial gradients + noise) behind everything.
- **Stage** y 0–872: the worlds below. **Band** y 872–1080: the mascot (fixed x 40, never moves with the
  sentence) + the full-sentence karaoke subtitle at x 300, 38 px Lato bold: spoken words solid, the current word
  on an orange highlight, the rest dim. Nothing in the band ever covers the visuals.
- **Hero** (P lines, start and end): the mascot grows to big on the left (x 90, y 250, 34 px per pixel) and the
  sentence is shown big (66 px Archivo Black) at x 820, word by word with karaoke; words in project.json `acc`
  turn orange once spoken. Hero fades in/out over 1 s.

## Worlds and camera
- **Desk** (T W A Q): the Claude Code terminal on the left (36,28 690×820) and a browser on the right
  (750,28 1134×820) playing the app clip. Camera poses: `W` whole desk (s 1), `A` app close-up (s 1.05, terminal
  fades out), `T` terminal close-up (s 1.45). `focus` zooms the A pose onto a project.json region (scale clamped
  1.05–1.9). Camera moves ease over 1.1 s.
- **Paper** (D lines): an off-white paper sheet wipes in from the right with an orange edge; diagrams draw on a
  1920×1080 canvas shown at scale 0.8; `D:code` shows the code panel (lines marked in sync with narration).
  The band subtitle switches to dark-on-paper.
- **Screen** (S lines): a full-width browser (1800×820) slides up for reports, demos and docs.

## Terminal (one continuous Claude Code session)
- Header box with the pixel Claude, "Claude Code <version>", model, cwd; footer input box + "⏵⏵ auto mode on".
- History grows upward, never resets between prompts (the user asked for one continuous session).
- Prompt typing follows "knots": the text before a highlighted part types in a quick burst, the highlighted
  part is typed while it is narrated. While something is highlighted the rest of the prompt dims to 50 %.
- After sending: tool lines `⏺ Name(arg)` (max 7 + "… +N more tool uses"), `⎿ Wrote N lines to file` for
  Write, a spinner `✻ Thinking… (12s · ↓ 1.2k tokens · esc to interrupt)`, then the reply (markdown **bold** and
  `code`). `hlr` highlights part of the reply.
- `Q` lines: optional tool lines, the AskUserQuestion box (question + options), then the user's answer typed.

## Mascot (SVG pixel Claude, 10×6 body in #D77757)
Moods: `talk` (hop + squash on every word onset), `type` (laptop, fast arms), `wizard` (purple hat, wand with
gold sparkles: the AI is working), `think` (eyes up + growing thought cloud), `sigh` (sinks, sweat drop),
`laugh` (happy eyes, shakes), `excited` (jumps, arms up), `celebrate` (party hat, big jumps, arms waving; pair
with `fx: confetti`), `proud` (happy eyes, a bit bigger), `wave` (waving arm; first and last line), `watch`
(eyes on the stage; silent beats). It blinks and breathes always. Celebration/laugh/sigh/excited are timed
(2.6 / 2.0 / 2.4 / 1.8 s) and then fall back to the line's mood.

## Confetti
`confetti`: 170 pieces, 40 % shot up from the mascot, the rest falling from the top, 3.6 s.
`confetti-big`: 300 pieces. Deterministic per event time.

## Colours and type
Terminal `#141414`, accent `#D77757` (Claude orange), paper `#EFEBE3`, ink `#1B1916`, grey `#8A8379`, paper accent
`#D4603A`. Lato (UI, subtitle), IBM Plex Mono (terminal, code), Archivo Black (hero, diagram headings).

## Adding things
- A diagram: write `function dName(lt, k0, t)` in `hfsrc/diagrams.js`, add it to `DIA`, use `v: "D:name"`.
  Use `L[k0+1].start` to reveal a second idea on the next line. `assets/diagrams.js` has the
  paper helpers (text, heading, label, cyc) and one example (a value lerp bar).
- A focus region: grab a frame of the clip (`ffmpeg -ss 3 -i hf/assets/clips/X.mp4 -frames:v 1 /tmp/f.png`),
  measure the box in its 1280×880 pixels, add it to project.json `focus`.
- The code panel: put the starter file in `starter-code.js.txt`, set project.json `code.blocks` (line ranges)
  and `code.hl` (`{"0": [lines marked on the first D:code line], "1": [...]}`).

## What NOT to add (the user called these "AI-like" and "unpolished")
Grid backgrounds, badges, pill chips, numbered chapter labels, corner brand labels, dimmed-screenshot title cards,
basic cards, rolling 6-word live captions, a speech bubble with an arrow to the mascot, a fresh terminal per
prompt, prompts cut with "…".
