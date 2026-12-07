"""Author separate rear skirt plates registered to the original illustration."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sys

WORK = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(WORK / "v002"))
from edge_proof import panel
from export_cubism_layers import compose, font, read_layers
from PIL import Image, ImageDraw
import cv2
import numpy as np


ORIGINAL = WORK / "v006" / "final_layers" / "layers" / "layers.json"
PROOF_CROP = (614, 172, 979, 431)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rear_inner_texture(size, front, rear, occluding_alpha):
    """Register actual ivory folds onto the narrower rear fan with shadow shading."""
    height, width = size[1], size[0]
    y, x = np.mgrid[:height, :width].astype(np.float32)
    offset = x - 800
    # Opposite facing side of the pleated fan. The shorter rear rim is flatter
    # through the center and retains longer cloth and lighter edges on the right.
    source_x = 790 - offset / .895
    source_y = 188 + (y - 208 + .00046 * offset**2 - .14 * offset) / .78
    source_rgba = np.asarray(front, dtype=np.float32) / 255
    source_rgba[:, :, :3] *= source_rgba[:, :, 3:4]
    warped = cv2.remap(source_rgba, source_x, source_y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    alpha = np.clip(warped[:, :, 3], 0, 1)
    color = np.divide(warped[:, :, :3], np.maximum(alpha[:, :, None], 0.001))

    rear_mask = np.asarray(rear.getchannel("A"), dtype=np.float32) / 255
    # Stop above the source's burgundy center fall. It stays visible through the
    # thigh opening while the independent pale lining lies behind the body.
    allowed = (occluding_alpha >= 250) & (rear_mask > .55)
    distance = cv2.distanceTransform(allowed.astype(np.uint8), cv2.DIST_L2, 3)
    taper = np.clip(distance / 2.7, 0, 1)
    alpha *= taper
    _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha >= 8 / 255).astype(np.uint8), connectivity=8)
    main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    retain = cv2.dilate((labels == main).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    alpha *= retain
    # The far-facing lining reads darker beneath the red shell, while the raised
    # folds and scallops still share the original petticoat's ivory family.
    light = .77 + .09 * np.exp(-((x - 817) / 94) ** 2)
    color = np.clip(color * light[:, :, None] + np.array([.036, .029, .033]), 0, 1)
    plate = np.uint8(np.rint(np.dstack((color, alpha)) * 255))
    plate[plate[:, :, 3] == 0] = 0
    return Image.fromarray(plate, "RGBA")


def write_proof(path, rear, inner, rest, result):
    width, height = PROOF_CROP[2] - PROOF_CROP[0], PROOF_CROP[3] - PROOF_CROP[1]
    preview = Image.new("RGB", (2 * width + 78, 2 * height + 238), "#161d28")
    draw = ImageDraw.Draw(preview)
    draw.text((31, 21), "后摆与后侧里层", fill="#f7f3ef", font=font(33, bold=True))
    draw.text((31, 67), "独立面片和静态合成均按原画像素 1:1 显示。", fill="#b6c4d5", font=font(17))
    for index, (label, art) in enumerate((
        ("酒红后摆", rear), ("浅色后侧里层", inner),
        ("原静态合成", rest), ("新增后里层后", result),
    )):
        row, col = divmod(index, 2)
        x, y = 31 + col * (width + 16), 118 + row * (height + 52)
        draw.text((x, y), label, fill="#f3bc9f" if col else "#e4e9f2", font=font(21, bold=True))
        panel(preview, art.crop(PROOF_CROP), (x, y + 33), (width, height), "#344254")
    preview.save(path)


def visible_central_hem(red, occluding_alpha):
    red_alpha = np.asarray(red.getchannel("A"), dtype=np.float32) / 255
    visible = (red_alpha * (1 - occluding_alpha.astype(np.float32) / 255) >= .5)
    center = np.zeros_like(visible)
    center[321:431, 742:857] = True
    y, x = np.where(visible & center)
    return {
        "visible_bbox": [int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1],
        "visible_opaque_px": len(y),
        "suggested_root_pivot": [792, 332],
        "deform_region_polygon": [[772, 321], [803, 321], [811, 349], [832, 397],
                                  [839, 415], [746, 415], [756, 383]],
    }


def main():
    size, parts = read_layers(ORIGINAL)
    rear_entry, rear_image = next(part for part in parts if part[0]["id"] == "skirt_back")
    front_entry = next(part for part in parts if part[0]["id"] == "skirt_lace")
    red = compose(size, [(rear_entry, rear_image)])
    front = compose(size, [front_entry])
    top = [part for part in parts if part[0]["order"] > rear_entry["order"]]
    occluding_alpha = np.asarray(compose(size, top).getchannel("A"))
    inner = rear_inner_texture(size, front, red, occluding_alpha)
    inner_bbox = inner.getchannel("A").getbbox()
    if inner_bbox is None:
        raise ValueError("Rear lining has no printable pixels")
    rear_entry = {
        **rear_entry, "name": "裙摆｜酒红后摆", "file": "skirt_back.png",
    }
    inner_entry = {
        "id": "skirt_lace_back",
        "name": "裙摆｜浅色后里层",
        "group": "裙摆",
        "pivot": [800, 247],
        "order": 1,
        "file": "skirt_lace_back.png",
        "bbox": list(inner_bbox),
        "hidden_fill_px": int((np.asarray(inner.getchannel("A")) >= 128).sum()),
        "guide_hidden_px": 0,
        "visible_px": 0,
        "patch_px": 0,
        "substantial_alpha_components": 1,
    }
    inserted = [(rear_entry, rear_image), (inner_entry, inner.crop(inner_bbox)), *top]
    rest, result = compose(size, parts), compose(size, inserted)
    before = np.asarray(rest, dtype=np.int16)
    after = np.asarray(result, dtype=np.int16)
    rest_difference = np.abs(before - after)

    red_origin = ORIGINAL.parent / "01_skirt_back.png"
    red_output = OUTPUT / rear_entry["file"]
    shutil.copy2(red_origin, red_output)
    inner.crop(inner_bbox).save(OUTPUT / inner_entry["file"])
    bundle = {
        "canvas": list(size),
        "insert_after_id": "skirt_back",
        "existing_order_rule": "increment unrelated initial orders >=1 by one",
        "layers": [rear_entry, inner_entry],
        "audit": {
            "red_rear_png_byte_exact": digest(red_origin) == digest(red_output),
            "rear_lining_sha256": digest(OUTPUT / inner_entry["file"]),
            "original_red_rear_sha256": digest(red_output),
            "changed_rest_pixels": int(np.any(rest_difference != 0, axis=2).sum()),
            "rest_max_rgba_difference": int(rest_difference.max()),
            "rest_max_alpha_difference": int(rest_difference[:, :, 3].max()),
            "rest_silhouette_exact_alpha_128": bool(np.array_equal(before[:, :, 3] >= 128, after[:, :, 3] >= 128)),
        },
        "red_central_hem_rig_guide": visible_central_hem(red, occluding_alpha),
    }
    (OUTPUT / "rear_entries.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_proof(OUTPUT / "rear_layer_proof_1to1.png", red, inner, rest, result)
    print(json.dumps(bundle, ensure_ascii=True))


if __name__ == "__main__":
    main()
