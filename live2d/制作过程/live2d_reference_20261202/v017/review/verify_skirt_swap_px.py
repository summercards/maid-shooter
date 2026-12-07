"""Compare the v017 four-skirt replacement against the captured v016 scene."""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

root = Path(__file__).resolve().parents[2]
revision = root / "v017"
before = revision / "renders_original"
after = revision / "renders_candidate"
keys = ("skirt_front", "skirt_back", "skirt_lace", "skirt_lace_back")
poses = (1, 4, 6, 9)
out = Path(__file__).resolve().parent
report = {"thresholds": {"major_pixel_delta_8bit": 7, "alpha_opaque_threshold": 128,
                         "atlas_keep_other_slots_exact": True,
                         "visible_layer_minimum_px_any_review_frame": 50,
                         "anchor_mask_iou_review_threshold": 0.90,
                         "screen_solo_mask_iou_review_threshold": 0.82,
                         "minimum_tile_change_visible_fraction": 0.12},
          "atlas": {}, "renders": {}, "warnings": [], "errors": []}
warnings = report["warnings"]
errors = report["errors"]

def image(path):
    return np.asarray(Image.open(path).convert("RGBA"))

def premult(rgba):
    p = rgba.astype(np.float32)
    p[..., :3] *= p[..., 3:4] / 255.0
    return p

def difference(a, b):
    return np.max(np.abs(premult(a) - premult(b)), axis=-1)

def metric_masks(a, b):
    a = a[..., 3] >= 128
    b = b[..., 3] >= 128
    union = (a | b).sum()
    return {"alpha_iou": round(float((a & b).sum() / max(1, union)), 6),
            "opaque_before": int(a.sum()), "opaque_after": int(b.sum())}

def islands(mask):
    tags, n = ndimage.label(mask)
    return sorted((int(x) for x in np.bincount(tags.ravel())[1:]), reverse=True)

def bbox(mask):
    yy, xx = np.where(mask)
    return [int(xx.min()), int(yy.min()), int(xx.max() + 1), int(yy.max() + 1)] if len(xx) else None

layout = json.loads((root / "v016/live2d_reference_atlas_v016.json").read_text("utf8"))
old_atlas = image(root / "v016/live2d_reference_atlas_v016.png")
new_atlas = image(revision / "live2d_reference_atlas_v017.png")
if old_atlas.shape != (1024, 1024, 4) or new_atlas.shape != old_atlas.shape:
    raise ValueError("Atlas dimensional identity failed")
atlas_domain = np.zeros(old_atlas.shape[:2], bool)
slot_change = (old_atlas != new_atlas).any(axis=-1)
guard = layout["guard_each_px"]
for key in keys:
    tile = layout["rectangles"][key]
    l, t, r, b = tile["allocation"]
    if atlas_domain[t:b, l:r].any():
        errors.append(f"{key} overlaps another skirt allocation")
    atlas_domain[t:b, l:r] = True
    alpha = new_atlas[t:b, l:r, 3]
    blank_guard = not any(arr.any() for arr in (alpha[:guard], alpha[-guard:], alpha[:, :guard], alpha[:, -guard:]))
    if not blank_guard:
        errors.append(f"{key} uses alpha inside its {guard}px transparent gutter")
    l, t, r, b = tile["rect"]
    old = old_atlas[t:b, l:r]
    new = new_atlas[t:b, l:r]
    mask = new[..., 3] >= 128
    values = metric_masks(old, new)
    delta = difference(old, new)
    count = int(((delta > 7) & ((old[..., 3] >= 128) | mask)).sum())
    ratio = count / max(1, max(values["opaque_before"], values["opaque_after"]))
    if ratio < report["thresholds"]["minimum_tile_change_visible_fraction"]:
        errors.append(f"{key} visible texture change only {ratio:.1%}")
    comps = islands(mask)
    if sum(comps[1:]) > max(4, 0.001 * sum(comps)):
        errors.append(f"{key} has {sum(comps[1:])} detached opaque pixels")
    alpha = new[..., 3]
    transparent_islands = ndimage.label(alpha >= 8)[0]
    connected_to_opaque = np.unique(transparent_islands[mask])
    fringe = (alpha >= 8) & ~np.isin(transparent_islands, connected_to_opaque)
    if int(fringe.sum()) > 4:
        errors.append(f"{key} has {int(fringe.sum())} detached nontrivial-alpha fringe pixels")
    unknown_holes = int((ndimage.binary_fill_holes(mask) & ~mask).sum())
    report["atlas"][key] = {**values, "bbox_before": bbox(old[..., 3] >= 128), "bbox_after": bbox(mask),
                            "disconnected_opaque_islands": comps[1:], "gutter_alpha_zero": blank_guard,
                            "detached_translucent_texels": int(fringe.sum()), "interior_transparent_pixels": unknown_holes,
                            "visible_changed_fraction": round(ratio, 4)}
outside = int((slot_change & ~atlas_domain).sum())
report["atlas"]["non_skirt_changed_texels"] = outside
if outside:
    errors.append(f"{outside} atlas texels changed outside the four permitted allocations")

solo = {key: [] for key in keys}
right_region = np.s_[265:450, 875:993]
for f in poses:
    tag = f"{f:02d}"
    original = image(before / f"frame_{tag}.png")
    candidate = image(after / f"frame_{tag}.png")
    changed = difference(original, candidate) > 7
    other_objects = {}
    for key in ("skirt_edge", "leg_right"):
        a = image(before / f"{key}_{tag}.png")
        b = image(after / f"{key}_{tag}.png")
        changed_pixels = int((difference(a, b) > 7).sum())
        other_objects[key] = changed_pixels
        if changed_pixels > 12:
            errors.append(f"{key} solo changed in frame {f} on {changed_pixels} pixels")
    allow = np.zeros(original.shape[:2], bool)
    for key in keys:
        a = image(before / f"{key}_{tag}.png")
        b = image(after / f"{key}_{tag}.png")
        allow |= (a[..., 3] >= 3) | (b[..., 3] >= 3)
        values = metric_masks(a, b)
        values["bbox_before"] = bbox(a[..., 3] >= 128)
        values["bbox_after"] = bbox(b[..., 3] >= 128)
        if not values["bbox_before"] or not values["bbox_after"]:
            errors.append(f"{key} solo is invisible in frame {f}")
            continue
        l, t, r, bot = values["bbox_before"]
        width, height = r - l, bot - t
        cap = np.s_[t:t + max(6, round(height * .18)),
                    l + round(width * .22):r - round(width * .22)]
        values["waist_anchor_alpha_iou"] = metric_masks(a[cap], b[cap])["alpha_iou"]
        if values["alpha_iou"] < report["thresholds"]["screen_solo_mask_iou_review_threshold"]:
            warnings.append(f"{key} noticeably changes screen silhouette at frame {f}: {values['alpha_iou']:.4f}")
        top_iou = values["waist_anchor_alpha_iou"]
        if top_iou < report["thresholds"]["anchor_mask_iou_review_threshold"]:
            warnings.append(f"{key} waist cap requires visual check at frame {f}: {top_iou:.4f}")
        allowed_omit = image(after / f"without_{key}_{tag}.png")
        delta = difference(candidate, allowed_omit) > 7
        values["composite_contribution_px"] = int(delta.sum())
        values["right_trim_region_contribution_px"] = int(delta[right_region].sum())
        old_omit = before / f"without_{key}_{tag}.png"
        if old_omit.is_file():
            old_delta = difference(original, image(old_omit)) > 7
            values["old_composite_contribution_px"] = int(old_delta.sum())
            if old_delta.sum() > 100 and delta.sum() < .35 * old_delta.sum():
                warnings.append(f"{key} loses >65% of visible contribution at frame {f}")
        solo[key].append(values["composite_contribution_px"])
        report["renders"].setdefault(tag, {})[key] = values
    spill = int((changed & ~ndimage.binary_dilation(allow, iterations=2)).sum())
    if spill > 20:
        errors.append(f"Frame {f} has {spill} changed pixels outside the four rendered skirt silhouettes")
    report["renders"][tag]["outside_four_skirts_pixel_changes"] = spill
    report["renders"][tag]["other_solo_changes"] = other_objects

for key, counts in solo.items():
    if not counts or max(counts) < report["thresholds"]["visible_layer_minimum_px_any_review_frame"]:
        errors.append(f"{key} is effectively absent from all review poses")

start = image(after / "frame_01.png")
end = image(after / "frame_13.png")
report["cycle_endpoint_rgba_exact"] = bool(np.array_equal(start, end))
report["cycle_endpoint_material_changes"] = int((difference(start, end) > 7).sum())
if not report["cycle_endpoint_rgba_exact"]:
    warnings.append(f"Frame 1 and frame 13 differ at {report['cycle_endpoint_material_changes']} significant pixels")
(out / "review_metrics_v017.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")

font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 19)
title = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 27)
board = Image.new("RGB", (1392, 758), "#151c25")
draw = ImageDraw.Draw(board)
draw.text((16, 12), "Blender 裙层替换实渲 · 关键姿势与右缘", font=title, fill="white")

def pane(path, crop, dimensions):
    src = Image.open(path).convert("RGBA").crop(crop)
    src.thumbnail(dimensions, Image.Resampling.LANCZOS)
    result = Image.new("RGB", dimensions, "#37414f")
    result.paste(src, ((result.width - src.width)//2, (result.height - src.height)//2), src)
    return result

for i, f in enumerate(poses):
    x = 15 + 345 * i
    tag = f"{f:02d}"
    for j, (path, tag_name) in enumerate(((before, "原裙"), (after, "新裙"))):
        y = 57 + 350 * j
        file = path / f"frame_{tag}.png"
        draw.text((x, y), f"{tag_name} · 第 {f} 帧", font=font, fill="#dee9f6")
        board.paste(pane(file, (590, 135, 1012, 480), (325, 248)), (x, y + 31))
        board.paste(pane(file, (875, 265, 993, 450), (113, 118)), (x + 205, y + 217))
board.save(out / "review_v017.png", optimize=True)

print(json.dumps({"errors": errors, "warnings": warnings, "atlas_unchanged_outside_skirting": outside == 0,
                  "contribution_pixels_at_1_4_6_9": solo, "cycle_endpoint_rgba_exact": report["cycle_endpoint_rgba_exact"]},
                 indent=2, ensure_ascii=False))
if errors:
    raise SystemExit(1)

