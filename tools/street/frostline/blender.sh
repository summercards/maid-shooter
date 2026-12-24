#!/bin/bash
# From the project root. In another installation set BLENDER to its binary.
set -eu
d=live2d/Scenes/Frostline
tool=tools/street/frostline
exe=${BLENDER:-$HOME/Applications/Blender.app/Contents/MacOS/Blender}
for name in white city; do
  "$exe" -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P "$tool/blend.py" -- "$d/Assets/$name.json"
done
node "$tool/camera.mjs" > "$d/Review/route.json"
check=$(mktemp -d)
trap 'rm -rf "$check"' EXIT
mkdir -p "$check/Review"
cp -R "$d/Assets" "$d/Textures" "$d/Frostline_Base.blend" "$check/"
cp "$d"/Review/*.blend "$d/Review/route.json" "$check/Review/"
"$exe" -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P "$tool/reopen.py" -- "$check"
