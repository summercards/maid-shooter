#!/bin/bash
# Compare identical Three.js transforms, then stack the uncropped shots.
set -eu
d=live2d/Scenes/Frostline/Review
cmp "$d/03-original/timeline.json" "$d/02-assembly/timeline.json"
font="/System/Library/Fonts/STHeiti Medium.ttc"
out="releases/女仆射击-2.9-城市前后对比.mp4"
ffmpeg -v error -y -i "$d/03-original/drive.mp4" -i "$d/02-assembly/drive.mp4" \
  -filter_complex "[0:v]scale=1280:720:flags=lanczos,pad=1280:778:0:58:0x101921,drawtext=fontfile='$font':text='2.8     海滨旧景':fontcolor=0xFFD3BA:x=30:y=13:fontsize=30[a];[1:v]scale=1280:720:flags=lanczos,pad=1280:778:0:58:0x101921,drawtext=fontfile='$font':text='2.9     灰雾大道':fontcolor=0xBCE7F5:x=30:y=13:fontsize=30[b];[a][b]vstack,drawtext=fontfile='$font':text='三车道同机位对照':fontcolor=0xd0dbe4:x=w-30-tw:y=17:fontsize=23,drawtext=fontfile='$font':text='雨后街区     /     07 号检查站':fontcolor=0xd0dbe4:x=w-30-tw:y=795:fontsize=23[compare]" \
  -map "[compare]" -an -c:v libx264 -crf 16 -threads 3 -preset veryfast -pix_fmt yuv420p \
  -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart "$out"
ffmpeg -v error -i "$out" -xerror -nostats -progress pipe:1 -f null - | grep -x 'frame=288'
