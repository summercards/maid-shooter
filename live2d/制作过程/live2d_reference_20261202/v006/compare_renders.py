"""Compare the native-pixel skirt crop in matching old and new Blender render samples."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(WORK / "v002"))
from edge_proof import panel
from export_cubism_layers import font
from PIL import Image, ImageDraw
import cv2
import numpy as np


CROP = (575, 132, 997, 444)
FRAME_BLOCKS = ((3, 4, 5), (6, 7, 8))


def frame_crop(source, number):
    paths = sorted(source.glob(f"frame_{number:02d}.png"))
    if not paths:
        paths = sorted(source.glob(f"frame_{number:03d}.png"))
    if len(paths) != 1:
        raise FileNotFoundError(f"Expected a single render sample {number} in {source}")
    with Image.open(paths[0]) as frame:
        if frame.width < CROP[2] or frame.height < CROP[3]:
            raise ValueError(f"Frame image is smaller than the native crop {CROP}")
        return frame.convert("RGBA").crop(CROP)


def measure_holes(alpha):
    holes = (alpha < 128).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(holes, connectivity=8)
    exterior = set(np.concatenate((labels[0], labels[-1], labels[:, 0], labels[:, -1])))
    return [{
        "bbox_xywh": [CROP[0] + int(x), CROP[1] + int(y), int(w), int(h)],
        "pixels": int(area),
    } for index, (x, y, w, h, area) in enumerate(stats[:count])
        if index > 0 and index not in exterior and area >= 2]


def measurements(old, new):
    before = np.asarray(old, dtype=np.int16)
    after = np.asarray(new, dtype=np.int16)
    old_alpha, new_alpha = before[:, :, 3], after[:, :, 3]
    old_mask, new_mask = old_alpha >= 128, new_alpha >= 128
    thresholds = {
        "v5_enclosed_alpha_gaps": measure_holes(old_alpha),
        "v6_enclosed_alpha_gaps": measure_holes(new_alpha),
        "silhouette_iou_alpha_ge_128": round(float((old_mask & new_mask).sum() / (old_mask | new_mask).sum()), 6),
        "pixels_changed_rgba": int(np.any(before != after, axis=2).sum()),
    }
    return thresholds


def write_sheet(path, images):
    margin = 30
    crop_width, crop_height = CROP[2] - CROP[0], CROP[3] - CROP[1]
    gap = 12
    canvas_width = 2 * margin + len(FRAME_BLOCKS[0]) * crop_width + (len(FRAME_BLOCKS[0]) - 1) * gap
    header = 125
    row_height = crop_height + 39
    block_height = 2 * row_height + 21
    sheet = Image.new("RGB", (canvas_width, header + 2 * block_height + 12), "#161d28")
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 20), "裙摆动态接缝对照", fill="#f7f3ef", font=font(37, bold=True))
    draw.text(
        (margin, 74), "同一画布坐标，按 Blender 出图原始像素显示。",
        fill="#b6c4d5", font=font(19),
    )
    for block_index, numbers in enumerate(FRAME_BLOCKS):
        block_top = header + block_index * block_height
        for column, number in enumerate(numbers):
            col_left = margin + column * (crop_width + gap)
            for row, (title, tag_color) in enumerate((("第五版", "#b6c4d5"), ("第六版", "#f3bc9f"))):
                row_top = block_top + row * row_height
                draw.text(
                    (col_left, row_top), f"{title} · 样本 {number:02d}",
                    fill=tag_color, font=font(18),
                )
                panel(
                    sheet, images[number][row], (col_left, row_top + 29),
                    (crop_width, crop_height), "#344254",
                )
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("v5", type=Path)
    parser.add_argument("v6", type=Path)
    parser.add_argument("--sheet", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    images = {number: (frame_crop(args.v5, number), frame_crop(args.v6, number))
              for numbers in FRAME_BLOCKS for number in numbers}
    write_sheet(args.sheet, images)
    report = {"crop_ltrb": CROP, "samples": {number: measurements(*pair) for number, pair in images.items()}}
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
