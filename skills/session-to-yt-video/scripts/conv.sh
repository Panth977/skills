#!/bin/bash
# rec/frames/<name> jpg sequences -> hf/assets/clips/<name>.mp4 (+ .len seconds, .cnt frames) when new or changed
D=$(cd "$(dirname "$0")" && pwd); SRC=${SRC:-$D/rec/frames}; OUT=$D/hf/assets/clips
mkdir -p $OUT
for d in $SRC/*/; do n=$(basename $d); o=$OUT/$n.mp4
  cnt=$(ls $d | wc -l | tr -d ' '); [ "$cnt" -lt 30 ] && continue
  if [ ! -f $o ] || [ $d -nt $o ] || [ "$(cat $OUT/$n.cnt 2>/dev/null)" != "$cnt" ]; then
    ffmpeg -loglevel error -y -framerate 30 -i $d/%05d.jpg -c:v libx264 -preset veryfast -crf 18 -g 15 -pix_fmt yuv420p -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" $o && echo "$cnt" > $OUT/$n.cnt && python3 -c "print($cnt/30)" > $OUT/$n.len && echo "conv $n $cnt"
  fi
done
