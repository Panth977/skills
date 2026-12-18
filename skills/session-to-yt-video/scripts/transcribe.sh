#!/bin/bash
# whisper word times for each scene take: vo/NN_<id>.mp3 -> vo/tr/NN_<id>.json (skips takes already done)
#   vo/transcribe.sh          all takes        vo/transcribe.sh '05_*'     one scene (after a re-take)
export PATH=$HOME/.nvm/versions/node/v24.13.0/bin:$PATH
cd "$(dirname "$0")"; mkdir -p tr
for m in ${1:-[0-9]*}.mp3; do [ -f "$m" ] || continue; n=$(basename $m .mp3); [ -f tr/$n.json ] && [ tr/$n.json -nt $m ] && continue
  rm -rf tr/tmp && mkdir -p tr/tmp && npx --yes hyperframes@0.10.41 transcribe $m --json -d tr/tmp >/dev/null 2>&1 && cp tr/tmp/transcript.json tr/$n.json && echo "tr $n"
done
rm -rf tr/tmp
