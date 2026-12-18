#!/bin/bash
# Scaffold a video project (a "video-src" folder) and mine the session into it.
#   new_project.sh <video-src dir> <session-id | transcript.jsonl>
# e.g. new_project.sh ~/Downloads/myapp-video/video-src <session-uuid>
# SKIP_SETUP=1 skips installing Playwright and the numpy venv.
# Re-running never overwrites files you already edited (engine scripts are refreshed only with FORCE=1).
set -e
[ $# -lt 2 ] && { sed -n 2,5p "$0"; exit 1; }
SK=$(cd "$(dirname "$0")/.." && pwd); V=$1; SESSION=$2
mkdir -p "$V"/{hfsrc,rec/frames,snaps,vo/tr,vo/sec,vo/qa,hf/assets/clips,user-shots}
cp_new() { if [ ! -e "$2" ] || [ -n "$FORCE" -a "$3" = engine ]; then cp "$1" "$2"; echo "  + ${2#$V/}"; fi; }
# engine (same for every video)
cp_new "$SK/scripts/story.py"        "$V/hfsrc/story.py" engine
cp_new "$SK/scripts/build.py"        "$V/hfsrc/build.py" engine
cp_new "$SK/scripts/tts_list.py"     "$V/hfsrc/tts_list.py" engine
cp_new "$SK/assets/template.src.html" "$V/hfsrc/template.src.html" engine
cp_new "$SK/scripts/rec.js"          "$V/rec/rec.js" engine
cp_new "$SK/scripts/snapcheck.js"    "$V/rec/snapcheck.js" engine
cp_new "$SK/scripts/conv.sh"         "$V/conv.sh" engine
cp_new "$SK/scripts/render.py"       "$V/render.py" engine
for f in assemble.py qa.py qa.sh grab.py transcribe.sh; do cp_new "$SK/scripts/$f" "$V/vo/$f" engine; done
# project-specific starters (edit these)
cp_new "$SK/assets/project.json"     "$V/project.json"
cp_new "$SK/assets/script.json"      "$V/hfsrc/script.json"
cp_new "$SK/assets/direction.py"     "$V/hfsrc/direction.py"
cp_new "$SK/assets/terminal.py"      "$V/hfsrc/terminal.py"
cp_new "$SK/assets/codepanel.js"     "$V/hfsrc/codepanel.js"
cp_new "$SK/assets/diagrams.js"      "$V/hfsrc/diagrams.js"
cp_new "$SK/assets/clips.js"         "$V/rec/clips.js"
for f in hyperframes.json meta.json package.json; do cp_new "$SK/assets/hf/$f" "$V/hf/$f"; done
chmod +x "$V/conv.sh" "$V/vo/qa.sh" "$V/vo/transcribe.sh"
# mine the transcript
python3 "$SK/scripts/mine_session.py" "$SESSION" "$V" | tail -3
# Playwright for rec.js / snapcheck.js (shared, installed once)
PW=$HOME/.cache/session-to-yt-video/pw
if [ -z "$SKIP_SETUP" ] && [ ! -d "$PW/node_modules/playwright" ]; then
  echo "installing playwright 1.66.0 into $PW"
  export PATH=$HOME/.nvm/versions/node/v24.13.0/bin:$PATH
  mkdir -p "$PW" && (cd "$PW" && npm init -y >/dev/null && npm i playwright@1.66.0 >/dev/null && npx playwright install chromium)
fi
VENV=$HOME/.cache/session-to-yt-video/venv
[ -n "$SKIP_SETUP" ] || [ -x $VENV/bin/python ] || { echo "creating $VENV (numpy)"; python3 -m venv $VENV && $VENV/bin/pip install -q numpy || echo "!! venv/numpy install failed: python3 -m venv $VENV && $VENV/bin/pip install numpy"; }
echo "project ready: $V   next: read $V/prompts.md, fill project.json, write hfsrc/script.json"
