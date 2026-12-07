"""Round the rear lining's far-left turned rim while preserving the resting silhouette."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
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
from scipy.interpolate import PchipInterpolator

SOURCE = WORK / "v007" / "source" / "layers.json"
REAR_ID = "skirt_lace_back"
PROOF_CROP = (643, 232, 735, 337)


def smoothstep(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def turned_rim(x, y):
    """Four shallow, round pleats whose leading edge curves into the thigh."""
    upper = PchipInterpolator(
        [653, 656, 662, 670, 678, 688, 700, 713, 728, 748],
        [299, 285, 274, 262, 251, 242, 231, 224, 219, 216],
    )(np.clip(x, 653, 748))
    lower = PchipInterpolator(
        [653, 656, 660, 665, 669, 674, 680, 686, 691, 697, 704, 711, 719, 728, 748],
        [299, 303, 307, 309, 309, 313, 316, 321, 316, 313, 306, 304, 298, 292, 291],
    )(np.clip(x, 653, 748))
    alpha = np.clip(np.minimum.reduce((x - 653.5, 747.5 - x, y - upper, lower - y)) + .5, 0, 1)
    across = np.clip((y - upper) / np.maximum(lower - upper, 1), 0, 1)
    phase = (x - 658) / 9 + .075 * (y - 287) + .10 * (across - .6) ** 2
    fold = np.cos(phase)
    lighting = (11 * fold + 8 * np.maximum(fold, 0) ** 3
                + 19 * np.exp(-((across - .885) / .10) ** 2) - 10 * across**4)
    diagonal_ribbon = np.exp(-(((x - 669) + .22 * (y - 282)) / 3.4)**2) * smoothstep(.2, .9, across)
    lighting += 12 * diagonal_ribbon
    woven = .50 * np.sin(.82 * x + .36 * y) * np.sin(1.04 * y)
    rgb = np.stack((172 + lighting, 161 + lighting, 174 + lighting), axis=-1) + woven[..., None]
    return np.clip(rgb, 0, 255) / 255, alpha, lower


def edit_plate(image, bbox, above):
    left, top, right, bottom = bbox
    y, x = np.mgrid[top:bottom, left:right].astype(np.float32)
    old = np.asarray(image, dtype=np.float32) / 255.0
    fill_rgb, fill_alpha, lower = turned_rim(x, y)
    coverage = above[top:bottom, left:right].astype(np.float32)
    gain = (1 - smoothstep(704, 734, x)) * smoothstep(239, 257, y) * smoothstep(247, 255, coverage)
    old_w = old[:, :, 3] * (1 - gain)
    new_w = fill_alpha * gain
    combined = old_w + new_w
    color = (old[:, :, :3] * old_w[:, :, None] + fill_rgb * new_w[:, :, None]) / np.maximum(
        combined[:, :, None], 0.0001
    )
    result = np.uint8(np.rint(np.clip(np.dstack((color, combined)), 0, 1) * 255))
    unaffected = gain == 0
    result[unaffected] = np.asarray(image)[unaffected]
    # Trim the original fork's fine tails where the upper coat is fully opaque.
    safe_tail = (coverage == 255) & (x < 690) & (y > lower + 1.0)
    result[safe_tail] = 0
    count, labels, stats, _ = cv2.connectedComponentsWithStats((result[:, :, 3] >= 8).astype(np.uint8), connectivity=8)
    dominant = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    for component in range(1, count):
        if component == dominant:
            continue
        isolated = labels == component
        if np.all(coverage[isolated] >= 250):
            result[isolated] = 0
    return Image.fromarray(result)


def proof(output, old, new):
    scale = 3
    w = (PROOF_CROP[2] - PROOF_CROP[0]) * scale
    h = (PROOF_CROP[3] - PROOF_CROP[1]) * scale
    board = Image.new("RGB", (2 * w + 75, h + 150), "#161d28")
    draw = ImageDraw.Draw(board)
    draw.text((26, 19), "后里层远侧卷边", fill="#f7f3ef", font=font(34, bold=True))
    draw.text((26, 68), "局部 3 倍放大。浅色里层按圆褶和折回边缘重绘。", fill="#b6c4d5", font=font(17))
    for index, (name, art) in enumerate((("原后里层", old), ("圆褶后里层", new))):
        x = 26 + index * (w + 20)
        draw.text((x, 105), name, font=font(21, bold=True), fill="#f3bc9f" if index else "#e4e9f2")
        sample = art.crop(PROOF_CROP).resize((w, h), Image.Resampling.NEAREST)
        panel(board, sample, (x, 134), (w, h), "#344254")
    board.save(output)


def opacity_stats(img):
    a = np.asarray(img.getchannel("A"))
    count, _, stats, _ = cv2.connectedComponentsWithStats((a >= 8).astype(np.uint8), connectivity=8)
    areas = stats[1:count, cv2.CC_STAT_AREA]
    return {"alpha_ge_8_components": len(areas), "main_component_px": int(areas.max())}


def main():
    size, parts = read_layers(SOURCE)
    entry, original = next(part for part in parts if part[0]["id"] == REAR_ID)
    above = compose(size, [part for part in parts if part[0]["order"] > entry["order"]])
    updated = edit_plate(original, entry["bbox"], np.asarray(above.getchannel("A")))
    before = compose(size, parts)
    after = compose(size, [(item, updated if item["id"] == REAR_ID else art) for item, art in parts])
    old = np.asarray(before, dtype=np.int16)
    new = np.asarray(after, dtype=np.int16)
    opaque_before = old[:, :, 3] >= 128
    opaque_after = new[:, :, 3] >= 128
    if not np.array_equal(opaque_before, opaque_after):
        raise ValueError("Visible rest silhouette changed")
    target = OUTPUT / "skirt_lace_back_v008.png"
    updated.save(target)
    report = {
        "replacement": {
            **entry, "file": target.name,
            "hidden_fill_px": int((np.asarray(updated.getchannel("A")) >= 128).sum()),
        },
        "same_source_rect": True,
        "source_skirt_back_recommendation": "retain byte-exact wine rear texture",
        "old_rear_lining": opacity_stats(original),
        "new_rear_lining": opacity_stats(updated),
        "source_rgba_changed_pixels": int(np.any(np.asarray(original) != np.asarray(updated), axis=2).sum()),
        "visible_rest_rgba_changed_pixels": int(np.any(old != new, axis=2).sum()),
        "visible_rest_max_channel_delta": int(np.abs(old - new).max()),
        "visible_rest_max_alpha_delta": int(np.abs(old[:, :, 3] - new[:, :, 3]).max()),
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    }
    (OUTPUT / "rear_rim_v008.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    proof(OUTPUT / "rear_rim_v008_3x.png", compose(size, [(entry, original)]), compose(size, [(entry, updated)]))
    print(json.dumps(report, ensure_ascii=True))


if __name__ == "__main__":
    main()
