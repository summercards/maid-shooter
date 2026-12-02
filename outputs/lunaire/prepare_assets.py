from PIL import Image, ImageFilter
from collections import deque
from pathlib import Path
import base64
import json

root = Path(__file__).parent
src = root / "assets"
turnaround = src / "noelle-v2" / "Professional_2D_game_character_2026-09-17T10-37-15.png"

DIRECTIONS = [
    "down", "down_right", "right", "up_right",
    "up", "up_left", "left", "down_left",
]


def remove_white_background(image):
    image = image.convert("RGBA")
    width, height = image.size
    pixels = image.load()
    visited = bytearray(width * height)
    queue = deque()

    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))

    while queue:
        x, y = queue.popleft()
        index = y * width + x
        if visited[index]:
            continue
        visited[index] = 1
        r, g, b, _ = pixels[x, y]
        if min(r, g, b) < 228 or max(r, g, b) - min(r, g, b) > 24:
            continue
        # Preserve a little anti-aliased edge but make the paper background transparent.
        pixels[x, y] = (r, g, b, 0)
        if x > 0:
            queue.append((x - 1, y))
        if x + 1 < width:
            queue.append((x + 1, y))
        if y > 0:
            queue.append((x, y - 1))
        if y + 1 < height:
            queue.append((x, y + 1))

    # Contract the matte one source pixel to remove white paper fringes on dark floors.
    image.putalpha(image.getchannel("A").filter(ImageFilter.MinFilter(3)))
    return image


def normalize_character(cell):
    cell = remove_white_background(cell)
    alpha = cell.getchannel("A")
    bbox = alpha.getbbox()
    if bbox is None:
        return Image.new("RGBA", (220, 280), (0, 0, 0, 0))
    cropped = cell.crop(bbox)
    cropped.thumbnail((184, 252), Image.Resampling.LANCZOS)
    frame = Image.new("RGBA", (220, 280), (0, 0, 0, 0))
    x = (220 - cropped.width) // 2
    y = 264 - cropped.height
    frame.alpha_composite(cropped, (x, y))
    return frame


sheet = Image.open(turnaround).convert("RGBA")
cell_w = sheet.width // 4
cell_h = sheet.height // 2
frames = []
for row in range(2):
    for col in range(4):
        cell = sheet.crop((col * cell_w, row * cell_h, (col + 1) * cell_w, (row + 1) * cell_h))
        frames.append(normalize_character(cell))

# Correct the generated sheet: it repeated right-facing views in left slots.
# Use independently authored rear obliques; mirror only the symmetric side/front obliques.
correction = Image.open(src / "noelle-v2" / "Character_turnaround_correctio_2026-09-17T10-42-47.png").convert("RGBA")
cw, ch = correction.width // 2, correction.height // 2
corrected = [normalize_character(correction.crop((c*cw, r*ch, (c+1)*cw, (r+1)*ch))) for r in range(2) for c in range(2)]
frames[2] = corrected[0]
frames[3] = corrected[2]
frames[5] = corrected[3]
frames[6] = corrected[0].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
frames[7] = frames[1].transpose(Image.Transpose.FLIP_LEFT_RIGHT)

out_dir = src / "noelle-8dir"
out_dir.mkdir(parents=True, exist_ok=True)
atlas = Image.new("RGBA", (220 * 4, 280 * 2), (0, 0, 0, 0))
for index, (name, frame) in enumerate(zip(DIRECTIONS, frames)):
    frame.save(out_dir / f"noelle_{name}.png")
    atlas.alpha_composite(frame, ((index % 4) * 220, (index // 4) * 280))
atlas.save(out_dir / "noelle-8dir-atlas.png")

# Keep the side portrait and avatar on the canonical front-facing frame.
frames[0].save(src / "maid.png")
lobby = Image.open(src / "Create_a_production_quality_2D_2026-09-17T09-02-45.png").convert("RGB")
lobby.save(src / "lobby.jpg", quality=92)

assets = {}
for key, path in [("maid", src / "maid.png"), ("lobby", src / "lobby.jpg")]:
    data = path.read_bytes()
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    assets[key] = "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")
assets["directions"] = []
for name in DIRECTIONS:
    path = out_dir / f"noelle_{name}.png"
    assets["directions"].append("data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii"))
assets["directionNames"] = DIRECTIONS
(root / "assets.js").write_text("window.ART = " + json.dumps(assets, separators=(",", ":")) + ";", encoding="utf-8")
print("Prepared", len(frames), "true directions:", ", ".join(DIRECTIONS))
print("Atlas:", out_dir / "noelle-8dir-atlas.png", atlas.size)
