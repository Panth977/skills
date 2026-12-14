# Panth977 skills

Agent skills for Claude Code and every agent that reads `SKILL.md` (Codex, Cursor, Gemini CLI, …).

| Skill | What it does |
| --- | --- |
| [`tsvg-report`](skills/tsvg-report/SKILL.md) | Report finished work as a short narrated [TSVG](https://github.com/Panth977/tsvg) video (`.tsvg.zip`) in the codebase-explainer look: `tsvg new` → edit → `tsvg make`. Nothing is rendered or encoded; the player draws it live. |
| [`session-to-yt-video`](skills/session-to-yt-video/SKILL.md) | Turn a Claude Code session transcript into a narrated YouTube / social explainer mp4: your real prompts typed in a Claude Code terminal next to the app changing, a pixel Claude mascot with karaoke subtitles, an ElevenLabs voice, and a HyperFrames render built per scene, so a rework only redoes that scene. |

## Install

With [skills.sh](https://skills.sh) (any agent):

```sh
npx skills add Panth977/skills                              # every skill in this repo
npx skills add Panth977/skills --skill tsvg-report -g       # one skill, globally
npx skills add Panth977/skills -a claude-code -y            # Claude Code only, no prompts
npx skills add Panth977/skills --list                       # list what's here
npx skills update                                           # later: pull new versions
```

As a Claude Code plugin marketplace:

```
/plugin marketplace add Panth977/skills
/plugin install tsvg-report@panth-skills
/plugin marketplace update panth-skills
```

`tsvg-report` needs the `tsvg` CLI (Node ≥ 20 and Google Chrome):

```sh
npm install -g github:Panth977/tsvg
```

`session-to-yt-video` needs Node ≥ 22, ffmpeg, Python 3, Playwright (installed by its `new_project.sh`), [HyperFrames](https://www.npmjs.com/package/hyperframes) via `npx`, and the ElevenLabs MCP connector for the voice (it spends ElevenLabs credits, one take per scene).

For `tsvg-report`: narration is baked with Kokoro (local) when it is set up; otherwise `tsvg make x.tsvg --tts en=voca` uses the player's in-browser voice. See the skill for details.

## License

MIT
