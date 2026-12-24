#!/bin/bash
# Reuse existing artwork. Does not request more images.
set -eu
d=live2d/Scenes/Frostline
f=tools/street/frostline
for name in Road Sky Shops Towers Props; do
    image="$d/Art/$name.jpg"
    if [ -f "$d/Art/$name.png" ]; then image="$d/Art/$name.png"; fi
    ffmpeg -v error -y -i "$image" -c:v libwebp -quality 91 -threads 3 "$d/Textures/$name.webp"
done
python3 "$f/build.py" --white
python3 "$f/build.py"
node "$f/pack.mjs" "$d/Assets/white.json" "$d/Review/white.glb"
node "$f/pack.mjs" "$d/Assets/city.json" public/street/frostline.glb
node tests/frost-check.mjs "$d/Review/supports.json"
