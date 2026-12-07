"""Build a native-pixel before/after edge proof from the V1 and V2 layer stacks."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from export_cubism_layers import compose, font, read_layers
from PIL import Image, ImageDraw
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_pydeps"))
import cv2


DETAILS = (
    ("发丝和面部", (921, 60, 1178, 231)),
    ("手臂和枪械", (1003, 176, 1305, 369)),
    ("裙摆和大腿", (618, 197, 978, 429)),
    ("鞋与短袜", (997, 657, 1170, 906)),
)

CUTOUT_ROWS = (
    (
        ("画面左腿", ("calf_left", "thigh_left"), "leg_left"),
        ("画面右腿", ("calf_right", "thigh_right"), "leg_right"),
    ),
    (
        ("近侧手臂", ("arm_upper_near", "arm_fore_near"), "arm_near"),
        ("远侧手臂", ("arm_upper_far", "arm_fore_far"), "arm_far"),
    ),
)


def panel(surface, art, position, size, color):
    fill = Image.new("RGB", size, color)
    left = (size[0] - art.width) // 2
    top = (size[1] - art.height) // 2
    fill.paste(art, (left, top), art)
    surface.paste(fill, position)


def contact_sheet(path, old, new):
    left, gap = 30, 12
    column_width = max(bbox[2] - bbox[0] for _, bbox in DETAILS)
    width = 2 * left + 4 * column_width + 3 * gap
    height = 187 + sum(53 + bbox[3] - bbox[1] for _, bbox in DETAILS)
    canvas = Image.new("RGB", (width, height), "#161d28")
    draw = ImageDraw.Draw(canvas)
    draw.text((left, 24), "透明边缘对照", fill="#f7f3ef", font=font(40, bold=True))
    draw.text(
        (left, 83),
        "所有区域均以原始像素尺寸显示，分别在深色和浅色底上查看。",
        fill="#b6c4d5",
        font=font(20),
    )
    panel_info = (
        ("第一版 · 深色底", old, "#263344"),
        ("第二版 · 深色底", new, "#263344"),
        ("第一版 · 浅色底", old, "#eef0f1"),
        ("第二版 · 浅色底", new, "#eef0f1"),
    )
    for column, (title, _, _) in enumerate(panel_info):
        col_x = left + column * (column_width + gap)
        accent = "#f3bc9f" if column in {1, 3} else "#a8b6ca"
        draw.text((col_x, 132), title, fill=accent, font=font(20, bold=True))
    row_y = 176
    for title, bbox in DETAILS:
        row_height = bbox[3] - bbox[1]
        draw.text((left, row_y), title, fill="#f7f3ef", font=font(19))
        row_y += 29
        for column, (_, art, color) in enumerate(panel_info):
            col_x = left + column * (column_width + gap)
            panel(canvas, art.crop(bbox), (col_x, row_y), (column_width, row_height), color)
        row_y += row_height + 24
    canvas.save(path)


def matte_stats(image, source):
    data = np.asarray(image, dtype=np.int16)
    rgb = data[:, :, :3]
    alpha = data[:, :, 3]
    source_green_advantage = source[:, :, 1] - np.maximum(source[:, :, 0], source[:, :, 2])
    definite_green_background = (source_green_advantage >= 160) & (source[:, :, 1] >= 170)
    definite_foreground = source_green_advantage <= 30
    translucent = (alpha >= 8) & (alpha <= 247)
    green_advantage = rgb[:, :, 1] - np.maximum(rgb[:, :, 0], rgb[:, :, 2])
    semi = alpha >= 128
    opaque_foreground = definite_foreground & (alpha >= 250)
    alpha_overlapping_source_foreground = semi & definite_foreground
    return {
        "definite_source_foreground_px": int(definite_foreground.sum()),
        "alpha_ge_128_on_definite_source_foreground_px": int(alpha_overlapping_source_foreground.sum()),
        "definite_source_bg_alpha_ge_128_px": int((definite_green_background & semi).sum()),
        "definite_source_bg_alpha_ge_8_px": int((definite_green_background & (alpha >= 8)).sum()),
        "translucent_green_tint_gt_8_px": int((translucent & (green_advantage > 8)).sum()),
        "alpha_ge_250_foreground_mean_abs_rgb_error": round(
            float(np.abs(rgb - source)[opaque_foreground].mean()), 4
        ) if opaque_foreground.any() else None,
    }


def isolated_layers(size, layers, ids):
    found_layers = [layer for layer in layers if layer[0]["id"] in ids]
    if len(found_layers) != len(ids):
        raise ValueError(f"Missing isolated layer in {ids}")
    return compose(size, found_layers)


def part_stats(image):
    mask = (np.asarray(image.getchannel("A")) >= 128).astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    areas = stats[1:count, cv2.CC_STAT_AREA]
    return {
        "alpha_ge_128_px": int(areas.sum()),
        "components": len(areas),
        "components_at_most_12_px": int((areas <= 12).sum()),
        "largest_component_percent_of_mask": round(100 * int(areas.max()) / int(areas.sum()), 3),
    }


def limb_sheet(path, size, old_layers, new_layers):
    rows = []
    for row in CUTOUT_ROWS:
        comparisons = []
        for title, old_ids, new_id in row:
            old = isolated_layers(size, old_layers, old_ids)
            new = isolated_layers(size, new_layers, (new_id,))
            old_bounds, new_bounds = old.getbbox(), new.getbbox()
            crop = (
                min(old_bounds[0], new_bounds[0]),
                min(old_bounds[1], new_bounds[1]),
                max(old_bounds[2], new_bounds[2]),
                max(old_bounds[3], new_bounds[3]),
            )
            comparisons.append((title, old.crop(crop), new.crop(crop)))
        rows.append(comparisons)
    column_width = max(320, max(old.width for row in rows for _, old, _ in row) + 20)
    row_heights = [max(old.height for _, old, _ in row) + 22 for row in rows]
    width = 80 + 4 * column_width + 46
    height = 154 + sum(height + 102 for height in row_heights)
    canvas = Image.new("RGB", (width, height), "#161d28")
    draw = ImageDraw.Draw(canvas)
    draw.text((40, 23), "四肢部件对照", fill="#f7f3ef", font=font(40, bold=True))
    draw.text(
        (40, 83), "原始像素尺寸，透明区域以深色底显示。",
        fill="#b6c4d5", font=font(20)
    )
    top = 140
    for row, row_height in zip(rows, row_heights, strict=True):
        for index, (title, old, new) in enumerate(row):
            left = 40 + index * (2 * column_width + 34)
            draw.text((left, top), title, fill="#f7f3ef", font=font(23, bold=True))
            draw.text((left, top + 38), "第一版 · 旧分片原位叠合", fill="#b6c4d5", font=font(19))
            draw.text(
                (left + column_width + 12, top + 38), "第二版 · 一张连续贴图",
                fill="#f3bc9f", font=font(19)
            )
            panel(canvas, old, (left, top + 70), (column_width, row_height), "#263344")
            panel(
                canvas, new, (left + column_width + 12, top + 70),
                (column_width, row_height), "#263344"
            )
        top += row_height + 102
    canvas.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("v1", type=Path)
    parser.add_argument("v2", type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--sheet", required=True, type=Path)
    parser.add_argument("--limbs-sheet", type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    old_size, old_layers = read_layers(args.v1)
    new_size, new_layers = read_layers(args.v2)
    with Image.open(args.reference) as source_image:
        source = np.asarray(source_image.convert("RGB"), dtype=np.int16)
    if old_size != new_size or new_size != (source.shape[1], source.shape[0]):
        raise ValueError("Both layer stacks and the original must share the source canvas")
    before = compose(old_size, old_layers)
    after = compose(new_size, new_layers)
    contact_sheet(args.sheet, before, after)
    if args.limbs_sheet:
        limb_sheet(args.limbs_sheet, new_size, old_layers, new_layers)
    report = {
        "canvas": list(new_size),
        "source_green_bg_criterion": "green >= 170 and green exceeds both red and blue by at least 160",
        "source_foreground_criterion": "green exceeds the maximum of red, blue by at most 30",
        "translucent_green_tint_criterion": "8 <= alpha <= 247 and green exceeds red and blue by more than 8",
        "whole_canvas": {"v1": matte_stats(before, source), "v2": matte_stats(after, source)},
        "regions": [],
    }
    for title, bbox in DETAILS:
        x0, y0, x1, y1 = bbox
        source_crop = source[y0:y1, x0:x1]
        report["regions"].append({
            "name": title,
            "bbox": bbox,
            "v1": matte_stats(before.crop(bbox), source_crop),
            "v2": matte_stats(after.crop(bbox), source_crop),
        })
    if args.limbs_sheet:
        report["isolated_limbs"] = [{
            "id": new_id,
            "name": title,
            "v1": part_stats(isolated_layers(new_size, old_layers, old_ids)),
            "v2": part_stats(isolated_layers(new_size, new_layers, (new_id,))),
        } for row in CUTOUT_ROWS for title, old_ids, new_id in row]
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
