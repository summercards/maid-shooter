"""Prepare a native-pixel isolated and assembled skirt comparison for V3."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(WORK / "v002"))
from edge_proof import isolated_layers, matte_stats, panel, part_stats
from export_cubism_layers import compose, font, read_layers
from PIL import Image, ImageDraw
import cv2
import numpy as np


SKIRT_PARTS = (
    ("外层褶裙", ("skirt_front",)),
    ("后片内衬", ("skirt_back",)),
    ("内层荷叶边", ("skirt_lace",)),
    ("右侧包边", ("skirt_edge",)),
    ("腰后蝴蝶结", ("skirt_bow",)),
)
SKIRT_IDS = tuple(ids[0] for _, ids in SKIRT_PARTS)
SKIRT_COMBINED = ("裙摆五层合成", SKIRT_IDS)


def pair_crops(old, new):
    old_bbox = old.getbbox()
    new_bbox = new.getbbox()
    same_region = (
        min(old_bbox[0], new_bbox[0]),
        min(old_bbox[1], new_bbox[1]),
        max(old_bbox[2], new_bbox[2]),
        max(old_bbox[3], new_bbox[3]),
    )
    return old.crop(same_region), new.crop(same_region)


def same_pixels(old_layers, new_layers):
    old_by_id = {entry["id"]: (entry, image) for entry, image in old_layers}
    new_by_id = {entry["id"]: (entry, image) for entry, image in new_layers}
    if old_by_id.keys() != new_by_id.keys():
        raise ValueError("The V3 source must retain the V2 layer IDs")
    return [
        part_id for part_id, (entry, image) in old_by_id.items()
        if entry["bbox"] == new_by_id[part_id][0]["bbox"]
        and image.tobytes() == new_by_id[part_id][1].tobytes()
    ]


def shape_change(before, after):
    old_alpha = np.asarray(before.getchannel("A"))
    new_alpha = np.asarray(after.getchannel("A"))
    old_solid = old_alpha >= 128
    new_solid = new_alpha >= 128
    changed_alpha = old_alpha != new_alpha
    return {
        "opaque_silhouette_iou": round(float((old_solid & new_solid).sum() / (old_solid | new_solid).sum()), 4),
        "alpha_changed_px": int(changed_alpha.sum()),
        "opaque_added_px": int((new_solid & ~old_solid).sum()),
        "opaque_removed_px": int((old_solid & ~new_solid).sum()),
        "v2": {**part_stats(before), "faint_edge_components": faint_edge_components(old_alpha)},
        "v3": {**part_stats(after), "faint_edge_components": faint_edge_components(new_alpha)},
    }


def faint_edge_components(alpha):
    results = {}
    for threshold in (8, 32):
        mask = (alpha >= threshold).astype(np.uint8)
        count, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        areas = stats[1:count, cv2.CC_STAT_AREA]
        results[f"alpha_ge_{threshold}"] = {
            "components": len(areas),
            "pixels_outside_main_component": int(areas.sum() - areas.max(initial=0)),
        }
    return results


def write_sheet(path, crops, before_label, after_label):
    rows = tuple((crops[index], crops[index + 1]) for index in range(0, len(crops), 2))
    col_width = max(old.width for _, old, _ in crops) + 28
    row_heights = [max(old.height for _, old, _ in row) + 28 for row in rows]
    margin = 38
    x_gap, pair_gap = 12, 28
    width = 2 * margin + 4 * col_width + 2 * x_gap + pair_gap
    height = 147 + sum(h + 101 for h in row_heights)
    sheet = Image.new("RGB", (width, height), "#161d28")
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 22), "裙摆拆件对照", fill="#f7f3ef", font=font(40, bold=True))
    draw.text(
        (margin, 83),
        "原始像素尺寸。每对图使用同一个原画坐标范围，深色区域显示透明边缘。",
        fill="#bcc8d5",
        font=font(20),
    )
    y = 135
    for row, row_height in zip(rows, row_heights, strict=True):
        for index, (title, old, new) in enumerate(row):
            left = margin + index * (2 * col_width + x_gap + pair_gap)
            new_left = left + col_width + x_gap
            draw.text((left, y), title, fill="#f7f3ef", font=font(24, bold=True))
            draw.text((left, y + 39), before_label, fill="#b6c4d5", font=font(18))
            draw.text((new_left, y + 39), after_label, fill="#f3bc9f", font=font(18))
            panel(sheet, old, (left, y + 68), (col_width, row_height), "#344254")
            panel(sheet, new, (new_left, y + 68), (col_width, row_height), "#344254")
        y += row_height + 101
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("v2", type=Path)
    parser.add_argument("v3", type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--sheet", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--before-label", default="第二版")
    parser.add_argument("--after-label", default="第三版")
    parser.add_argument("--before-version", default="v2")
    parser.add_argument("--after-version", default="v3")
    args = parser.parse_args()
    old_size, old_layers = read_layers(args.v2)
    size, new_layers = read_layers(args.v3)
    with Image.open(args.reference) as reference:
        source = np.asarray(reference.convert("RGB"), dtype=np.int16)
    if old_size != size or size != (source.shape[1], source.shape[0]):
        raise ValueError("The layer stacks must retain the original reference dimensions")

    old_stack, new_stack = compose(size, old_layers), compose(size, new_layers)
    unchanged = same_pixels(old_layers, new_layers)
    changes = {}
    crops = []
    for name, part_ids in (*SKIRT_PARTS, SKIRT_COMBINED):
        old = isolated_layers(size, old_layers, part_ids)
        new = isolated_layers(size, new_layers, part_ids)
        old_crop, new_crop = pair_crops(old, new)
        crops.append((name, old_crop, new_crop))
        part_key = part_ids[0] if len(part_ids) == 1 else "combined_skirt"
        shape = shape_change(old_crop, new_crop)
        baseline_stats = shape.pop("v2")
        revised_stats = shape.pop("v3")
        changes[part_key] = {
            "label": name,
            **shape,
            args.before_version: baseline_stats,
            args.after_version: revised_stats,
        }
    write_sheet(args.sheet, crops, args.before_label, args.after_label)

    report = {
        "canvas": list(size),
        "unchanged_part_ids": unchanged,
        "changed_non_skirt_ids": [
            entry["id"] for entry, _ in new_layers
            if entry["id"] not in SKIRT_IDS and entry["id"] not in unchanged
        ],
        "draw_order_unchanged": [entry["id"] for entry, _ in old_layers] == [
            entry["id"] for entry, _ in new_layers
        ],
        "garment_masks": changes,
        "aligned_reference_composite": {
            args.before_version: matte_stats(old_stack, source),
            args.after_version: matte_stats(new_stack, source),
        },
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
