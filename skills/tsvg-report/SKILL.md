---
name: tsvg-report
description: Report finished work (done, rework, progress, an explanation of a change) as a short narrated TSVG video (.tsvg.zip) instead of a wall of text, in the codebase-explainer look. Use when an agent reports to a person on a ticket, PR or chat, when asked for a "video report", "TSVG report" or "explain this change as a video", or when the user mentions TSVG. Three commands (tsvg new → edit → tsvg make); nothing is rendered or encoded.
---

# TSVG reports: video without rendering

A TSVG video is one XML file. A player draws it live, with a timeline, captions, chapters, options and sharp zoom, so there is **nothing to render or encode**. A report is a `.tsvg.zip` (it carries its own `index.html`: unzip and open it and it plays). Never render an mp4 for a report.

This is the report flow used by an unattended coding agent ("the orch") to report to a human: every report is 3–5 short beats that *show* the work, in the codebase-explainer look with TaskManager colours.

## One-time setup

```sh
command -v tsvg || npm install -g github:Panth977/tsvg     # the tsvg CLI (Node ≥ 20)
```
- `check`, `make` and `preview` drive the installed Google Chrome headless (through `playwright-core`). No Chrome? Set `TSVG_CHROME=/path/to/chromium`.
- Voices: `make` bakes narration with Kokoro (local, open source). It needs `ffmpeg` and a Python with `pip install kokoro-onnx soundfile`, plus `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the github.com/thewh1teagle/kokoro-onnx releases. Point at them with `TSVG_PYTHON=<venv>/bin/python` and `TSVG_KOKORO_DIR=<model dir>`.
- Kokoro not set up? `tsvg make x.tsvg --tts en=voca` bakes real clips with tiny-voca, the player's own in-browser voice, run in Chrome (no Python). Or `tsvg make x.tsvg --no-bake`: captions still show, timed at ~0.42 s per word. Don't download models without asking the user.

## The whole workflow (about a minute of tool time)

```sh
tsvg new /tmp/<KEY>-report                 # report template: codebase-explainer look in TaskManager colours (tsvg:tech, theme tm)
#   edit /tmp/<KEY>-report/<KEY>-report.tsvg: 3–5 beats (how it works → what changed → result → in short), real names
#   a screenshot? copy it in and use <tx:shot x y src="shot.png" w box="x y w h" mark="=cue('b2.1')"/>
tsvg check /tmp/<KEY>-report/<KEY>-report.tsvg     # compiler: errors with line numbers + "did you mean"; off-frame / overlapping text
tsvg make  /tmp/<KEY>-report/<KEY>-report.tsvg     # check → bake voices → check → contact sheets → pack .tsvg.zip
#   LOOK at the printed *.preview-*.png (one image shows every scene + its narration); fix and make again if needed
#   attach /tmp/<KEY>-report/<KEY>-report.tsvg.zip to the ticket / PR / message; keep the text message to 1–2 lines
```
`<KEY>` is the ticket or topic id (`ENG-42`, `pr-118`). TaskManager plays `.tsvg.zip` attachments inline; anywhere else, the zip's `index.html` plays it, or `tsvg pack x.tsvg --html x.html` makes one self-contained page.

## The look: show, don't list

A slideshow of bullet lists is a failed report. Each beat (`<tx:beat id="b1" stage="wide" kicker="KEY · TOPIC" say="… / … / …">`) is ONE picture that builds while the voice talks:

- **Write the narration first**, cut on `/` into 3–7-word chunks; chunk n of beat b1 is `cue('b1.n')`.
- **Each thing appears on the chunk that names it** (`at="=cue('b1.2')"`) and **lights up while it is said** (`hl="=tx:on(cue('b1.2'), cue('b1.3'))"`).
- **How it works:** `tx:tile` (`icon=` or `src=` logo, `label`, `sub` = the real file/service) + `tx:wire` (SVG path) + `tx:packet` (the request: `POST /login`).
- **What changed:** `tx:code` (`title` = file, `lines="a | b :: hl | c"`, `mark=cue`) or a real screenshot `tx:shot` (box ring + tag); `tx:label` with `tx`/`ty` to point at a part.
- **A number:** `tx:stat`. **End:** `tx:sum` (one sentence, `[key]($focus)`) + `tx:qs` (`done :: … | open :: …`): what was checked and what is still open. Never hide failures or unverified parts.
- Use the real names from the work: files, functions, endpoints, services, tables, numbers.
- Stage is 1920×1080 (`stage="wide"`, content y 40–880); reports are landscape only. Theme `tm` (or `tm-dark`).
- Every part and prop: `tsvg lib tech`. Icon names (Lucide): `tsvg icons <word>`. The template from `tsvg new` is a complete worked example; read its header comment.

Beat plan:

| Beat | Shows | Parts |
| --- | --- | --- |
| b1 How it works now | the request path, the changed part in focus | `tx:tile`, `tx:wire`, `tx:packet` |
| b2 What changed | the code that proves it, or a real screenshot | `tx:code` with `:: hl` rows, `tx:shot`, `tx:label` |
| b3 The result | one number, or before → after (skip if none) | `tx:stat` |
| b4 In short | one sentence + checked / still open | `tx:sum`, `tx:qs` |

## Rules that keep `make` green

- `make` stops on errors. Fix what `check` prints (file:line) and run it again.
- Warnings are bugs too: text running off the frame, overlapping text, a narration line longer than its scene.
- Read the preview PNGs with your image tool before posting. Don't render single frames one by one (`tsvg render file -t 12 -o f.png` only to inspect one moment).
- Scenes last as long as their `say` (`dur="auto"`); set `dur` only to force a length.
- Text: body `size` ≥ 34, headings 64–110; `maxw` wraps; `y` is the vertical centre of the block. `rich="1"` → `**bold** *italic* \`code\` ==highlight== [word]($accent)`.
- Layout without numbers: `<row>`, `<col>`, `<grid cols="3">` (`gap pad align justify`, `grow="1"`, `fill r shadow` = a card).
- Values: literal · `$token` (theme) · `@string` (current language) · `=expr` (each frame) · `"{expr}"` templates.
- Expression variables: `t T p W H portrait lang theme dur sdur`; functions `sin cos lerp clamp ease(k,'out') smooth fmt cue('b1.2')`.
- Use `speak="…"` on a `say` when the pronunciation must differ from the caption (e.g. "T. S. V. G.").

## More

- Other looks: `tsvg styles` lists 62 style templates; `tsvg new <dir> --style <id>`. The older scene library (`r:flow`, `r:diff`, …): `tsvg new <dir> --template report-scenes`.
- People editing by hand: `tsvg watch x.tsvg` (live preview) or `tsvg edit x.tsvg` (visual editor).
- Other commands: `info`, `captions` (WebVTT/SRT), `validate`, `unpack`, `bake`, `export` (mp4, only when someone asks for one).
- Spec, examples and gallery: https://github.com/Panth977/tsvg · https://panth977.github.io/tsvg/
