"""Register the user's red-outline viewport screenshot to the native V009 frame."""
import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
WORK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WORK / "_pydeps"))
from PIL import Image
import cv2
import numpy as np


SCREEN_BOXES = {
    "marked_region": [796, 254, 1047, 389],
    "upper_scallops": [852, 254, 1009, 310],
    "left_falling_return": [796, 290, 878, 389],
    "right_join": [1003, 263, 1047, 325],
}


def gray_image(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("L")).copy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marked", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    native_gray = gray_image(args.native)
    screen_gray = gray_image(args.marked)
    detector = cv2.SIFT_create(nfeatures=3500)
    source_keys, source_descriptors = detector.detectAndCompute(native_gray, None)
    screen_keys, screen_descriptors = detector.detectAndCompute(screen_gray, None)
    candidates = cv2.BFMatcher().knnMatch(source_descriptors, screen_descriptors, k=2)
    good = [first for first, second in candidates if first.distance < 0.75 * second.distance]
    native_points = np.float32([source_keys[m.queryIdx].pt for m in good])
    viewport_points = np.float32([screen_keys[m.trainIdx].pt for m in good])
    fit, inliers = cv2.estimateAffinePartial2D(
        native_points, viewport_points, method=cv2.RANSAC, ransacReprojThreshold=2.25,
    )
    if fit is None or int(inliers.sum()) < 25:
        raise ValueError("Insufficient correspondences for input screenshot registration")
    inverse = cv2.invertAffineTransform(fit)
    scale = float(np.linalg.norm(fit[:, 0]))
    if not .79 <= scale <= .88:
        raise ValueError(f"Viewport registration scale is inconsistent with the screenshot: {scale}")

    regions = []
    for name, (left, top, right, bottom) in SCREEN_BOXES.items():
        corners = np.float32([[(left, top), (right, top), (right, bottom), (left, bottom)]])
        mapped = cv2.transform(corners, inverse)[0]
        regions.append({
            "name": name,
            "box": [
                int(np.floor(mapped[:, 0].min())), int(np.floor(mapped[:, 1].min())),
                int(np.ceil(mapped[:, 0].max())), int(np.ceil(mapped[:, 1].max())),
            ],
        })
    predictions = cv2.transform(native_points[None], fit)[0]
    errors = np.linalg.norm(predictions - viewport_points, axis=1)[inliers.ravel().astype(bool)]
    data = {
        "annotation": str(args.marked),
        "calibration_frame": str(args.native),
        "selection_frame": 6,
        "native_to_screenshot": fit.tolist(),
        "fit_inliers": int(inliers.sum()),
        "median_fit_residual_px": float(np.median(errors)),
        "scale": scale,
        "regions": regions,
    }
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data))


if __name__ == "__main__":
    main()
