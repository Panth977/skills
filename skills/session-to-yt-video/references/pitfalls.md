# Pitfalls: don't X, because Y

## Audio
- **Don't cut a take at aligned word times.** Whisper/difflib times are sometimes wrong or out of order; cuts
  there split words ("…did with / the wind") and replayed audio. assemble.py only splits at `hold` lines, inside
  a real waveform silence (10 ms RMS 38 dB under the take's 95th percentile, ≥ 0.12 s). If it exits with
  "no silence between X and Y", move the hold to a sentence end or add a pause/ellipsis to the text and re-take.
- **Don't re-call ElevenLabs to "retry".** Every call starts and bills a new generation. One call per scene,
  `generations_count: 1`; if it is still running, keep polling `creative_get_flow_run_status`.
- **Don't generate one take for the whole video, nor one per line.** Per scene: a rework re-voices one scene;
  per-line takes lose the natural flow between sentences.
- **Don't loudnorm the whole narration.** Dynamic normalisation pumps; one static gain per section to -16 LUFS.
- **Don't run assemble.py / qa.py with system python3**: no numpy. Use `~/.cache/session-to-yt-video/venv/bin/python`.
- **grab.py never overwrites an mp3.** Delete `vo/NN_<id>.mp3` (and `vo/tr/NN_<id>.json`) before grabbing a re-take.
- Some status results carry no word timings; that's fine, whisper (`transcribe.sh`) is the source of word times.
- qa.py "diffs" like `750ms` vs `sevenhundredfifty milliseconds`, `webgl2` vs `webgl two`, a misheard name
  (a product name heard as a common word) are whisper spelling, not audio bugs. Real bugs: a phrase twice, words missing, a long gap
  that is not a hold.

## Video
- **Only one root composition per HyperFrames project dir**: keep templates, build scripts and sources in `hfsrc/`,
  only `index.html` + `assets/` in `hf/`.
- **Pin `hyperframes@0.10.41`** (`npx hyperframes` now resolves 0.10.42) and put node 24 first on PATH:
  `export PATH=$HOME/.nvm/versions/node/v24.13.0/bin:$PATH`.
- **Don't render the whole video for a fix.** render.py renders only scenes whose sections.json key changed,
  then joins with `-c copy`. A template/codepanel/diagrams/project.json change re-renders every scene (expected).
- Every scene is padded to whole frames in the audio step; render.py warns "frame count off" if a section came
  out wrong. Don't hand-edit timeline.json.
- `lint` reports `composition_file_too_large` (warning, fine) and `audio_src_not_found` until assemble.py has
  copied `narration.wav` into `hf/assets/`.
- Snapshot frames live in `hf/.hyperframes/artifacts/snapshots/<id>/frame-NN-at-Xs.png` (NN counts the frames
  you asked for, from 00) plus a contact sheet. Look at them before rendering.
- A headless Playwright page that loads index.html and seeks the timeline crashed in testing; use
  `hyperframes snapshot` to look at frames, not your own browser harness.

## Clips and app state
- **Don't show the final app while the story is at prompt 5.** Rebuild the code per prompt (snapshots.py) and
  serve it with route interception; never check out or edit the user's project.
- **Don't record "a minute of the app doing things".** One action per clip (step / zoom / pan / jump / play),
  repeated for ~18 s, so each line can show exactly what it says.
- **Never write API keys anywhere** (scripts, project.json, logs, the URL bar text). Pass `APP_KEY=…` only on the
  command line at record time; the fake URL bar text comes from project.json `urls` without keys.
- Bash-made files are not in Claude Code's file history (snapshots.py lists them as "untracked"). Hand-write them
  per snapshot or copy the current file only if it did not change later.
- If a clip shows an app bug that the session never had (a capture artifact vs a real bug), check it in the real
  app first. If it is real, fix it with the user's OK, apply the same fix to every snapshot copy, and re-record.
- Don't start another dev server for recording if the app is already served; ask/check first.
- Recorder Chromium: rec.js prefers the macOS Chromium build `~/Library/Caches/ms-playwright/chromium-1254/…` when present,
  with GPU flags (`--use-angle=metal` etc.) for WebGL/canvas apps; set `CHROME=` to override. Playwright 1.66's own default build may not be installed.

## Story
- Don't compress many prompts into one scene, don't use chapter cards, don't narrate in third person, don't tell
  what the AI did line by line: the user's thinking is the story (see story-writing.md).
- Every highlight (`hl`, `hlr`) must be an exact substring of the shown prompt/reply; build.py stops with
  "highlight … not found" otherwise. Prompts keep the user's typos, so copy the substring from prompts.json.
- Cue words must be spoken words of that line (after story.py splits); build.py stops with "cue word … not found".

## Delivery
- Deliver the mp4 as a local file: `open <mp4>` and give the `file://` path. Don't publish it (e.g. as an
  artifact) or upload it anywhere unless asked.
