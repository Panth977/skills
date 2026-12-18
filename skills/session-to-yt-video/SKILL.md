---
name: session-to-yt-video
description: Turn a Claude Code session transcript (a session id or .jsonl) into a polished, narrated YouTube/social-media explainer mp4 told in first person by the user. It shows their real prompts typed in a Claude Code terminal next to the app changing, with a pixel Claude mascot and karaoke subtitles, an ElevenLabs voice, and HyperFrames rendering. Use whenever the user wants to make a video, YouTube video, reel, social post or "story" out of a Claude session, build or coding session, or transcript ("turn this session into a video", "make a yt video of what I built this week", "explainer video of my last session"), or wants to rework a scene of such a video. Not for quick status reports, and not for math/Manim-style animations.
---

# Claude session → YouTube explainer mp4

A proven pipeline: every script here has produced a finished video as is; don't redesign it, fill it.

**Tools:** HyperFrames 0.10.41 (always `npx --yes hyperframes@0.10.41`) on Node 22+ (the scripts prepend
`~/.nvm/versions/node/v24.13.0/bin` to PATH, the version it was proven on; harmless if you don't have it), ffmpeg,
the ElevenLabs MCP connector, Playwright 1.66, and a numpy python at `~/.cache/session-to-yt-video/venv/bin/python`
(new_project.sh installs Playwright and creates the venv).

**House style** (each rule came from real viewer feedback; read `references/story-writing.md` before writing):
first person as the user; one continuous story with no chapter cards, badges, pills or grids; the problem shown
in the app before the prompt; every line shows exactly what it says; silent beats; confetti at milestones;
app states true to the timeline; a warm, expressive voice; the mascot and subtitle in their own band; big mascot at the
start and end.

## 1. Scaffold + mine the transcript
```bash
S=~/.claude/skills/session-to-yt-video
$S/scripts/new_project.sh ~/Downloads/<name>-video/video-src <session-id or path.jsonl>
```
Creates the `video-src` layout (see `references/schemas.md`), copies the engine scripts and starter files, and
mines the transcript into `prompts.json`, `prompts.md` and `session.json`. Read `prompts.md` fully: it lists
each prompt with its tools and reply. Copy pasted images from `prompts.json` `images` into `user-shots/`.
Fill in `project.json`: title, `out` (mp4 path), and the terminal header from `session.json`.

## 2. Snapshots: the app as it was after each prompt
Pick the prompts after which the app looks different and gets shown. For each, rebuild the code:
```bash
python3 $S/scripts/snapshots.py <transcript.jsonl> prompts.json snaps <code dir prefix, e.g. src/components/> s01_list=3 s02_filter=5 …
```
This uses Claude Code's file history. It lists "untracked" files (made by Bash), which you hand-write per
snapshot. Check that every file passes `node --check`. Then, with the app running, run
`cd rec && APP_KEY=… node snapcheck.js '<app url>'` and look at the `snaps/*.png` screenshots. Never touch the
user's project: snapshots are served by Playwright route interception (`SNAP` in `rec/clips.js`).

## 3. Write the story: `hfsrc/script.json`
Write scenes, one per shown prompt (`"p": N`), plus narrative scenes (open, the starting problem, later problems, review, outro).
Lines are `{v, t}` (spoken text with ElevenLabs tags) or `{v, hold}` (silence). Follow
`references/story-writing.md`, which has the rules, the scene shape and good example lines. Show the script to
the user before voicing it, because voicing costs credits.

## 4. Per-line visual direction: `hfsrc/direction.py`
`DIR[scene] = [one entry per line]`. Each entry sets clip, camera focus, prompt highlight (`hl`), reply highlight
(`hlr`), mascot mood and confetti. It can also split a line at a word or cue a change on a word. The props are
in `references/schemas.md`, and examples are in the file. Then run `python3 hfsrc/story.py` (writes
`story.json` and asserts the spoken text is unchanged). Also fill in `hfsrc/terminal.py` (reply and tool
overrides, AskUserQuestion beat), `project.json` (`focus` regions, `urls`, `acc`, `code`) and
`hfsrc/diagrams.js` if you use `D:` lines.

## 5. Record one-action clips
Define clips in `rec/clips.js` (the starter shows the shape). Use one action per clip, repeated about 18 s,
named `<state>_<action>`, with `snap` set to the right snapshot. With the app served:
```bash
cd rec && APP_KEY=<only if the app needs a key; never written to a file> node rec.js [clip1,clip2]   # all if no filter
cd .. && ./conv.sh            # rec/frames → hf/assets/clips/*.mp4 + .len
```

## 6. Voice: one ElevenLabs take per scene
`python3 hfsrc/tts_list.py` prints each scene's exact prompt, its characters and its cost (about 0.5 credit per
character). It also writes `hfsrc/tts_prompts.txt`. Tell the user the total before you generate. For each scene, make
one call to `creative_generate_speech` with: prompt = the scene's text after `::` in `tts_prompts.txt`, copied exactly (grab.py matches on it), `model_id: "eleven_v4"`,
`voice_id`, and `generations_count: 1`. Suggested default voice: "Nandan - Storytelling" (`Jgks5NZgG14cyt5ujolm`), a warm, expressive male storytelling voice from the public ElevenLabs library; pick any other with `creative_list_voices` (search e.g. "warm storytelling", male/female, English) and use the same voice for every scene.
Reuse the `flow_id` from the first call for the rest. Never repeat a call to retry: every call bills.
Poll `creative_get_flow_run_status(flow_id, session_ids)` every `poll_after_seconds` until all are complete.
Then pass the status output to grab.py. If the result was persisted to a tool-results file, pass that path;
otherwise save the JSON to a file first. grab.py downloads `vo/NN_<id>.mp3`:
```bash
python3 vo/grab.py <status.json>…
vo/transcribe.sh             # whisper word times → vo/tr/NN_<id>.json
```

## 7. Assemble + QA the audio
```bash
~/.cache/session-to-yt-video/venv/bin/python vo/assemble.py   # sec/*.wav, narration.wav (+ hf/assets), timeline.json
vo/qa.sh                                                       # whisper each section, diff against the script
```
assemble.py prints `match` per scene; above 0.9 is good. In qa.py output, spelling diffs are fine; repeats,
dropped words and long unplanned gaps are not (see `references/pitfalls.md`). Fix a bad take by changing that
scene's text and re-voicing only that scene.

## 8. Build, look, render
```bash
python3 hfsrc/build.py                      # hf/index.html + hf/sections.json
cd hf && npx --yes hyperframes@0.10.41 lint --json | grep -E '"(errorCount|message)"'
npx --yes hyperframes@0.10.41 snapshot --at 3,40,75,120     # then Read the contact sheet / frames
cd .. && python3 render.py                  # renders changed scenes only, joins, muxes → project.json "out"
```
Snapshot times should cover each scene's key moments: hero start, every new clip or focus, highlighted
prompt parts, confetti, the S: and D: worlds, and the outro. Find line start times in `vo/timeline.json`. Look
at the frames and check: does every line show what it says, are highlights on the right words, does the
mascot or band cover anything? Fix, rebuild, snapshot again, then render.
The look and the template internals are in `references/look-and-template.md`.

## 9. Deliver
`open "<out mp4>"` and give the user the `file://` path, the duration and the size. Deliver it as a local
file; don't publish or upload it anywhere unless asked. Say what you checked (snapshots, whisper QA) and what you
didn't (for example, whether you watched it end to end).

## Reworking one part (cheap: only the changed scenes)
- **Words of a scene change:** edit `script.json`, run `story.py`, and run `tts_list.py <id>`. Delete the old
  `vo/NN_<id>.mp3` and `vo/tr/NN_<id>.json`, generate one take, then run `grab.py` and `transcribe.sh 'NN_*'`.
  Then run `assemble.py`, `qa.sh 'NN_*'`, `build.py` and `render.py`. Only that scene is re-voiced, and only the
  scenes whose key changed are re-rendered.
- **Only visuals change** (direction.py, terminal.py, clips): run `story.py`, then `build.py`, then `render.py`.
  A change to the template, codepanel, diagrams or project.json re-renders every scene.
- **New or changed clip:** run `rec.js <clip>`, then `conv.sh`, `build.py` and `render.py`.
- `render.py <id> …` forces scenes; `render.py --join` only re-joins.

## References
- `references/story-writing.md`: the story rules, scene shape, good lines and ElevenLabs tags
- `references/schemas.md`: every file format (script, direction props, prompts, timeline, sections, clips)
- `references/look-and-template.md`: layout, worlds, camera, terminal, mascot moods, and adding diagrams or focus regions
- `references/pitfalls.md`: "don't X because Y" for audio, video, clips and delivery
