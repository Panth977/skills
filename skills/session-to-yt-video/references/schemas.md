# File formats

Contents: project layout · prompts.json · script.json · direction.py · story.json · terminal.py ·
project.json · rec/clips.js · vo files · timeline.json · sections.json

## Project layout (made by scripts/new_project.sh)

```
video-src/
  project.json  prompts.json  prompts.md  session.json   starter-code.js.txt (optional code panel)
  snaps/<name>/…            code state after a prompt (snapshots.py) + <name>.png (snapcheck.js)
  user-shots/               images the user pasted (paths are in prompts.json "images")
  hfsrc/ script.json  direction.py  story.py → story.json  terminal.py  codepanel.js  diagrams.js
         template.src.html  build.py  tts_list.py → tts_prompts.txt
  rec/   rec.js  clips.js  snapcheck.js  frames/<clip>/00000.jpg…
  conv.sh                    rec/frames → hf/assets/clips/<clip>.mp4 + .len + .cnt
  vo/    NN_<scene>.mp3  tr/NN_<scene>.json  assemble.py  transcribe.sh  qa.sh  qa.py  grab.py
         sec/NN_<scene>.wav|.json  qa/NN_<scene>.json  narration.wav  timeline.json
  hf/    index.html  sections.json  hyperframes.json  meta.json  package.json
         assets/clips/*.mp4  assets/narration.wav  renders/sec/NN_<scene>.mp4(+.key)
  render.py                  → project.json "out" (the mp4)
```
`hf/` must hold exactly one root composition (`index.html`); keep every source file in `hfsrc/`.
NN is the scene's index in script.json (00, 01, …). Inserting a scene renumbers the later ones: rename their
mp3/tr files to match (or append new scenes at the end of a section you have not voiced yet).

## prompts.json (mine_session.py)
```json
[{"ts": "2026-12-13T05:28:22.127Z", "uuid": "…", "prompt": "first of all i want to remove that completely …",
  "images": ["/private/tmp/…/images/1.png"],
  "tools": [{"n": "Read", "a": "src/api/todos.js"}, {"n": "Write", "a": "src/components/FilterBar.jsx", "lines": 120},
            {"n": "Bash", "a": "Run the unit tests"}, {"n": "Update", "a": "src/App.jsx"}],
  "reply": "The filter bar is in place and the tests pass. …"}]
```
Index N in this list is what a scene's `"p": N` refers to.

## hfsrc/script.json (you write it: the spoken words)
```json
[{"id": "p2", "p": 2, "lines": [
   {"v": "T", "t": "So I wrote the prompt that set the architecture for the whole day."},
   {"v": "W", "t": "[warmly] It read the list component first, then wrote the filter."},
   {"v": "A", "hold": 3.0}]}]
```
- `id` unique, short (`open`, `problem`, `p0`, `p2b`, `prob_search`, `review`, `outro`). `p` = prompts.json index
  (or a string key from terminal.py PROMPTS) for scenes that show a prompt being typed.
- line: `v` (view, below) + `t` (spoken, with ElevenLabs tags) or `hold` (seconds of silence).
- `v`: `T` terminal close-up · `W` terminal + app (AI working) · `A` app close-up · `Q` AskUserQuestion beat ·
  `D:<diagram>` paper diagram (`D:code` = code panel) · `P:<anything>` hero sentence with big mascot ·
  `S:<clip>` full-screen browser clip. `A:<clip>` is shorthand for `{"v": "A", "clip": "<clip>"}`.
- Visual props may sit on script lines too, but keep them in direction.py so the script stays the audio source.

## hfsrc/direction.py (you write it: what each line shows)
`DIR = {scene id: [entry per script line]}`, entry = dict or list of parts. Props:

| prop | value | effect |
|---|---|---|
| `v` | as above | overrides the script line's view |
| `clip` | clip name | desk browser plays this clip from the line's start (or the cue word) |
| `focus` | name in project.json `focus`, or `None` | camera zooms onto that app region (A pose) |
| `hl` | exact prompt substring | highlighted while narrated; typing is paced to reach it (T or Q lines) |
| `hlr` | exact reply substring | highlights the AI reply (reply is moved earlier so it is on screen) |
| `mood` | talk type wizard think sigh laugh excited celebrate proud wave watch | mascot mood |
| `fx` | `confetti` / `confetti-big` | celebration burst from the mascot + falling confetti |
| `cues` | `[["word", {props}], ["word#2", {…}]]` | apply props at that spoken word (in order) |
| `from` | word | (list parts only) where this part of the line starts |
| `insert_before` | `{"v": "T", "hold": 2.8, "hl": "…"}` | a silent beat line before this line |

Defaults: mood from v (T type, W wizard, Q think, hold watch, else talk); clip/focus persist until changed.
Cue/`from` words match the spoken word with punctuation stripped; `word#2` = second occurrence.

## hfsrc/story.json (story.py output; do not edit)
script.json with DIR merged and split lines expanded. Joined spoken text per scene must equal script.json's
(asserted). `' '.join(line['t'] …)` of a scene = the ElevenLabs prompt (tts_list.py prints it).

## hfsrc/terminal.py
`P` (prompts.json), `PROMPTS {key: text}`, `TOOLS {key: [tool…]}`, `REPLY {key: text}`, `REPLY_LEN {key: chars}`,
`ASK {before: [(name, arg)], question, options, selected, answer}`. See the comments in the file.

## project.json
`title`, `session`, `out` (mp4 path, `~` ok), `term {title, version, model, cwd, mode}` (terminal header; take
version/cwd from session.json, model as the user sees it, e.g. "Opus · Claude Max"), `focus {name: [x,y,w,h]}`
in 1280×880 clip pixels, `acc` (hero words turned orange once spoken), `urls [[clip or prefix, url text]]`,
`placeholder_clip`, `code {file, title, note, blocks, hl}`. Keys starting with `_` are comments.

## rec/clips.js
`module.exports = (lib) => ({CLIPS, prepare, SNAP})`. `lib` = `{sleep, drag, wheel, key, smoothScroll, until, size, KEY}`.
`CLIPS[name] = {url, snap?, zoom?, big?, page?, setup?(page), run(page)}`; `prepare(page, C)` = app ready +
hide panels + set the view; `SNAP = {glob, strip, type}` = which requests are served from `snaps/<snap>/`.
App clips are 1280×880 (shown at 1134 px wide on the desk), `big` clips 1800×780 (full-screen `S:` view).

## vo files
- `NN_<id>.mp3` one ElevenLabs take per scene. `tr/NN_<id>.json` whisper words `[{text, start, end, id}]`.
- `sec/NN_<id>.wav` the scene's audio, cut only at hold lines inside real silences, LEAD 0.35 s, TAIL 0.55 s,
  padded to whole 30 fps frames, static gain to -16 LUFS (peak ≤ 0.89). `sec/NN_<id>.json` its line/word times
  + a cache key (mp3 + transcript + scene text + assemble.py).

## vo/timeline.json
```json
{"total": 1025.666665, "fps": 30, "scenes": [{"id": "open", "start": 0.0, "end": 17.533333, "match": 0.97,
  "lines": [{"text": "This is the story …", "start": 0.39, "dur": 5.1, "words": [{"w": "This", "t0": 0.39, "t1": 0.52}]},
            {"text": "", "start": 14.2, "dur": 1.2, "words": []}]}]}
```
`match` = share of script words found in the whisper words; under ~0.9 means a bad take or a wrong transcript.

## hf/sections.json
`[{"i": 0, "id": "open", "start": 0.0, "end": 17.533333, "key": "a12cd710cb90a371"}]`. The key hashes everything
that can change the scene's pixels (lines, terminal events, captions, camera, moods, fx, clip runs + clip
mtimes, the template incl. codepanel/diagrams/config, and the terminal history before the scene).
render.py re-renders a scene only when its key changed.
