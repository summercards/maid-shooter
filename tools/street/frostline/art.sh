#!/bin/bash
# All original environment artwork comes from this one model.
set -eu
cd "$(dirname "$0")/../../../live2d/Scenes/Frostline"
model=gemini-nano-banana-3
cli="$HOME/.codex/skills/sofunny-image/scripts/sofunny-image.js"
key="${1:?Provide the name of an art pass}"
extra=()
case "$key" in
 concept) dest=Source/Frostline; prompt=Source/concept.txt; aspect=16:9 ;;
 Shops|Towers|Sky|Road|Props)
    dest="Art/$key"; prompt="Art/$key.txt"
    extra=(--input "$PWD/Source/Frostline.jpg" --input "$PWD/Source/Perspective.png")
    case "$key" in
     Shops) aspect=16:9 ;;
     Towers|Road) aspect=1:1 ;;
     Sky) aspect=4:1 ;;
     Props) aspect=16:9; extra+=(--background transparent) ;;
    esac ;;
 *) echo "Unknown art pass" >&2; exit 1 ;;
esac
if [ -f "$dest.jpg" ] || [ -f "$dest.png" ]; then echo "Already exists: $dest"; exit 0; fi
node "$cli" --model "$model" --prompt "$(cat "$prompt")" "${extra[@]}" --aspect-ratio "$aspect" --image-size 2K --thinking-level medium --output "$PWD/$dest.png" > "$dest.json"
