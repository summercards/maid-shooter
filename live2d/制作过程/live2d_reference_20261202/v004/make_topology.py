"""Prepare one sparse, continuous contour and local bend points per painting layer."""
import argparse
import json
from math import ceil
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "_pydeps"))

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

STENCILS = {
    "leg_left": [((669, 535), (-0.42, 1.0), (-24, 0, 24)),
                 ((716, 330), (-0.22, 1.0), (0, 29))],
    "leg_right": [((957, 537), (0.46, 1.0), (-25, 0, 25)),
                  ((861, 354), (0.49, 1.0), (0, 29))],
    "sock_left": [((539, 813), (0.64, 1), (-16, 0, 15))],
    "sock_right": [((1099, 821), (0.64, 1), (-16, 0, 15))],
    "arm_near": [((1147, 341), (1, -0.17), (-14, 0, 14)),
                 ((1171, 292), (0.7, -0.72), (-7, 7)),
                 ((1057, 247), (1, 1), (-8, 9))],
    "arm_far": [((1117, 288), (1, 0.16), (-16, 0, 16)),
                ((1240, 265), (1, -0.2), (-10, 0, 8))],
    "skirt_front": [((795, 281), (0, 1), (-20, 4, 28)), ((690, 290), (-0.35, 1), (-25, 10)), ((906, 302), (0.40, 1), (-24, 10))],
    "skirt_lace": [((804, 267), (0, 1), (-22, 2, 23)), ((883, 342), (0.42, 1), (-19, 0)),
                 ((689, 284), (-0.4, 1), (-10, 16))],
    "skirt_back": [((789, 325), (0, 1), (-14, 19, 52))],
    "torso": [((939, 274), (1, -.16), (-26, 0, 26)), ((1011, 274), (1, -.1), (0,)),
              ((1011, 326), (0.25, 1), (-13, 0, 14))],
    "neck": [((1053, 210), (0.8, -0.6), (-9, 7))],
    "hair_front": [((1105, 149), (0.18, 1), (-17, 7, 31))],
    "hair_back": [((1040, 160), (-0.06, 1), (-18, 15, 32))],
    "skirt_bow": [((850, 195), (1, 0), (-30, -11, 11, 29))],
}
STENCILS.update({
    "thigh_left": STENCILS["leg_left"], "calf_left": STENCILS["leg_left"],
    "thigh_right": STENCILS["leg_right"], "calf_right": STENCILS["leg_right"],
    "arm_upper_near": STENCILS["arm_near"], "arm_fore_near": STENCILS["arm_near"],
    "arm_upper_far": STENCILS["arm_far"], "arm_fore_far": STENCILS["arm_far"],
})
RIGID = {"gun", "shoe_left", "shoe_right", "eye", "brow", "mouth", "face", "pelvis"}

def connect_islands(mask):
    # Wisps, eye highlights and ribbon loops may have transparent space between
    # them. A transparent bridge makes the editable ArtMesh a single object.
    assembled = mask.astype(np.uint8)
    count, labels, areas, _ = cv2.connectedComponentsWithStats(assembled, 8)
    if count <= 2:
        return assembled
    largest = 1 + int(np.argmax(areas[1:, cv2.CC_STAT_AREA]))
    attached = labels == largest
    unattached = set(range(1, count)) - {largest}
    while unattached:
        distances, nearest = ndimage.distance_transform_edt(~attached, return_indices=True)
        candidates = sorted(unattached)
        y, x = np.unravel_index(np.where(np.isin(labels, candidates), distances, np.inf).argmin(), labels.shape)
        item = int(labels[y, x])
        attached |= labels == item
        a = np.ascontiguousarray(attached, dtype=np.uint8)
        inner = (int(nearest[1, y, x]), int(nearest[0, y, x]))
        cv2.line(a, inner, (int(x), int(y)), 1, 5, cv2.LINE_8)
        attached = a != 0
        unattached.remove(item)
    return attached.astype(np.uint8)

def find_outline(alpha):
    opaque = alpha > 0
    border = 12
    core = np.pad(opaque, border)
    short = min(alpha.shape)
    eps = max(1.1, min(3.2, short * 0.035))
    initial_margin = max(2, min(6, int(short * 0.042 + 2)))
    for margin in range(initial_margin, 11, 2):
        margin_shape = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * margin + 1, 2 * margin + 1))
        expanded = cv2.dilate(core.astype(np.uint8), margin_shape)
        expanded = cv2.morphologyEx(expanded, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        expanded = connect_islands(expanded)
        contours, _ = cv2.findContours(expanded, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        outline = max(contours, key=cv2.contourArea)
        for tolerance in (eps, eps * 0.68, eps * 0.43):
            polygon = cv2.approxPolyDP(outline, tolerance, True).reshape(-1, 2)
            covered = cv2.fillPoly(np.zeros_like(expanded), [polygon], 1)
            boundary = cv2.polylines(np.zeros_like(expanded), [polygon], True, 1, 3)
            if not (core & ((covered == 0) | (boundary != 0))).any():
                return polygon.astype(np.float64) - border + 0.5
    raise ValueError("No contour contains every nontransparent texel with safe margin")

def split_long_edges(polygon, max_length):
    dense = []
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        sections = max(1, ceil(float(np.linalg.norm(b - a)) / max_length))
        for i in range(sections):
            dense.append(tuple(a + (b - a) * (i / sections)))
    return dense

def add_bend_seeds(item, opaque, width, height, polygon):
    seeds = []
    foreground = cv2.distanceTransform(opaque.astype(np.uint8), cv2.DIST_L2, 3)
    left, top, *_ = item["bbox"]
    for ((x, y), axis, rows) in STENCILS.get(item["id"], ()):
        root = np.array((x - left, y - top), dtype=float)
        tangent = np.array(axis, dtype=float)
        tangent /= np.linalg.norm(tangent)
        across = np.array((-tangent[1], tangent[0]))
        for advance in rows:
            origin = root + tangent * advance
            t = np.arange(-95., 96., 2.)
            points = origin + t[:, None] * across
            cols, rr = np.floor(points[:, 0]).astype(int), np.floor(points[:, 1]).astype(int)
            valid = (cols >= 0) & (rr >= 0) & (cols < width) & (rr < height)
            valid[valid] &= foreground[rr[valid], cols[valid]] > 5
            intervals = np.split(np.flatnonzero(valid), np.where(np.diff(np.flatnonzero(valid)) > 1)[0] + 1)
            for span in intervals:
                if not len(span):
                    continue
                fractions = (0.20, 0.50, 0.80) if len(span) >= 14 else (0.50,)
                for fraction in fractions:
                    pos = points[span[round((len(span) - 1) * fraction)]]
                    if not any(np.linalg.norm(pos - old) < 9 for old in seeds):
                        seeds.append(pos)
    if item["id"] not in RIGID or not seeds:
        spacing = max(21, min(50, int(max(width, height) / 5)))
        candidates = []
        for r in range(0, height, spacing):
            for c in range(0, width, spacing):
                patch = foreground[r:r + spacing, c:c + spacing]
                rr, cc = np.unravel_index(patch.argmax(), patch.shape)
                distance = float(patch[rr, cc])
                if distance >= (5 if item["id"] not in RIGID else 8):
                    candidates.append((distance, np.array((c + cc + 0.5, r + rr + 0.5))))
        for _, pos in sorted(candidates, key=lambda pair: -pair[0]):
            radius = 30 if item["id"] not in RIGID else 64
            if not any(np.linalg.norm(pos - old) < radius for old in seeds):
                seeds.append(pos)
    cv_polygon = polygon.astype(np.float32)
    return [tuple(pos) for pos in seeds if cv2.pointPolygonTest(cv_polygon, pos, True) >= 3.5]

def build(manifest_path, output):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    parts = {}
    for item in manifest["layers"]:
        with Image.open(manifest_path.parent / item["file"]) as source:
            alpha = np.asarray(source.convert("RGBA"))[:,:,3]
        polygon = find_outline(alpha)
        height, width = alpha.shape
        edge_max = 47 if item["id"] in RIGID else 36
        outline = split_long_edges(polygon, edge_max)
        seeds = add_bend_seeds(item, alpha >= 56, width, height, polygon)
        parts[item["id"]] = {"outline": outline, "anchors": seeds}
        print(f"{item['id']}: {len(outline)} boundary, {len(seeds)} bend/control")
    output.write_text(json.dumps(parts, ensure_ascii=False, indent=2), encoding="utf-8")

parser = argparse.ArgumentParser()
parser.add_argument("manifest", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
build(args.manifest, args.output)

