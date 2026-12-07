"""Show the isolated clothed hip plate and its registration beneath the skirt."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(WORK / "v002"))
from edge_proof import panel, part_stats
from export_cubism_layers import compose, font, read_layers
from PIL import Image, ImageDraw
import numpy as np


SEAM = (601, 146, 974, 438)


def write_sheet(path, isolated, before, after, support, support_title):
    left = 32
    column_w, gap = 375, 14
    width = 2 * left + 3 * column_w + 2 * gap
    part_h = max(isolated.height + 28, 258)
    seam_h = SEAM[3] - SEAM[1]
    seam_y = 217 + part_h
    height = seam_y + seam_h + 92
    sheet = Image.new("RGB", (width, height), "#161d28")
    draw = ImageDraw.Draw(sheet)
    draw.text((left, 21), "胯部底片与裙摆接缝", fill="#f7f3ef", font=font(38, bold=True))
    draw.text(
        (left, 79), "独立底片和接缝区域均按原画像素 1:1 显示。",
        fill="#b6c4d5", font=font(19),
    )

    second = left + column_w + gap
    third = second + column_w + gap
    draw.text((left, 130), "独立底片 · 深色底", fill="#f3bc9f", font=font(23, bold=True))
    draw.text((second, 130), "独立底片 · 浅色底", fill="#f3bc9f", font=font(23, bold=True))
    panel(sheet, isolated, (left, 168), (column_w, part_h), "#344254")
    panel(sheet, isolated, (second, 168), (column_w, part_h), "#eef0f1")
    draw.text((third, 207), "着装的胯部底片", fill="#f7f3ef", font=font(23, bold=True))
    draw.text((third, 251), "显示补绘后的完整轮廓与透明边缘。", fill="#b6c4d5", font=font(17))
    draw.text((third, 286), f"实际图层像素范围 {isolated.width} × {isolated.height}", fill="#b6c4d5", font=font(17))

    draw.text((left, seam_y), "上次版本 · 静态接缝", fill="#b6c4d5", font=font(21, bold=True))
    draw.text((second, seam_y), "新底片 · 静态接缝", fill="#f3bc9f", font=font(21, bold=True))
    panel(sheet, before, (left, seam_y + 38), (column_w, seam_h), "#344254")
    panel(sheet, after, (second, seam_y + 38), (column_w, seam_h), "#344254")
    draw.text((third, seam_y), support_title, fill="#f3bc9f", font=font(21, bold=True))
    panel(sheet, support, (third, seam_y + 38), (column_w, seam_h), "#344254")
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("revised", type=Path)
    parser.add_argument("--hip-id", required=True)
    parser.add_argument("--sheet", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--lift-frame", type=Path)
    args = parser.parse_args()

    old_size, old_layers = read_layers(args.baseline)
    size, layers = read_layers(args.revised)
    if old_size != size:
        raise ValueError("The revised model changed the source canvas")
    hip_layers = [(entry, image) for entry, image in layers if entry["id"] == args.hip_id]
    if len(hip_layers) != 1:
        raise ValueError(f"Expected one source layer named {args.hip_id}")
    hip_metadata, hip_image = hip_layers[0]
    art_bounds = hip_image.getchannel("A").getbbox()
    isolated = hip_image.crop(art_bounds)
    if isolated.width > 375:
        raise ValueError("The hip plate exceeds the proof panel width")
    before = compose(size, old_layers)
    after = compose(size, layers)
    before_crop, after_crop = before.crop(SEAM), after.crop(SEAM)
    contact_ids = {"leg_left", "leg_right", args.hip_id}
    support = compose(size, [(entry, image) for entry, image in layers if entry["id"] in contact_ids]).crop(SEAM)
    support_title = "新底片 · 双腿搭接"
    if args.lift_frame is not None:
        with Image.open(args.lift_frame) as animation:
            if animation.size != size:
                raise ValueError("The rendered lift sample changed the source canvas")
            support = animation.convert("RGBA").crop(SEAM)
        support_title = "新底片 · 提摆样本"
    write_sheet(args.sheet, isolated, before_crop, after_crop, support, support_title)

    p = np.asarray(before_crop, dtype=np.int16)
    q = np.asarray(after_crop, dtype=np.int16)
    old_high = p[:, :, 3] >= 128
    new_high = q[:, :, 3] >= 128
    before_ids = [layer["id"] for layer, _ in old_layers]
    after_ids = [layer["id"] for layer, _ in layers]
    hide_under_ids = {"leg_left", "leg_right", "skirt_front", "skirt_lace"}
    neighbors = {entry["id"]: entry["order"] for entry, _ in layers if entry["id"] in hide_under_ids}
    order = hip_metadata["order"]
    correct_projection_order = max(neighbors["leg_left"], neighbors["leg_right"]) < order < min(
        neighbors["skirt_front"], neighbors["skirt_lace"]
    )
    report = {
        "canvas": size,
        "hip_layer_id": args.hip_id,
        "hip_source_bbox": hip_metadata["bbox"],
        "hip_draw_order": order,
        "neighbor_draw_order": neighbors,
        "hip_above_legs_and_below_skirts": correct_projection_order,
        "draw_order_changed": before_ids != after_ids,
        "hip_alpha_connected_regions": part_stats(isolated),
        "baseline_layers": len(old_layers),
        "revised_layers": len(layers),
        "added_layer_ids": [part_id for part_id in after_ids if part_id not in before_ids],
        "removed_layer_ids": [part_id for part_id in before_ids if part_id not in after_ids],
        "seam_crop": SEAM,
        "seam_silhouette_iou": round(float((old_high & new_high).sum() / (old_high | new_high).sum()), 6),
        "seam_rgba_changed_pixels": int(np.any(p != q, axis=2).sum()),
        "lift_frame": str(args.lift_frame) if args.lift_frame is not None else None,
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
