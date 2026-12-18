#!/bin/bash
# whisper every section wav and diff against the script: flags repeats, drops and cut words
#   vo/qa.sh            all sections        vo/qa.sh '05_*'     one scene
export PATH=$HOME/.nvm/versions/node/v24.13.0/bin:$PATH
cd "$(dirname "$0")"
for w in sec/${1:-*}.wav; do n=$(basename $w .wav); [ -f qa/$n.json ] && [ qa/$n.json -nt $w ] && continue
  rm -rf qa/tmp && mkdir -p qa/tmp && npx --yes hyperframes@0.10.41 transcribe $w --json -d qa/tmp >/dev/null 2>&1 && cp qa/tmp/transcript.json qa/$n.json
done
~/.cache/session-to-yt-video/venv/bin/python qa.py
