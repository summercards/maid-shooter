"""Bake one tangent-space page from registered pose geometry, matching continuous forms across UV pieces."""

import csv
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d

P = Path(__file__).resolve().parents[1]
A = P.parent / "Art"
T = P / "Textures"
slots = json.loads((A / "slots.json").read_text())
piv = json.loads((A / "pivots.json").read_text())
pages = [cv2.imread(str(T / f"Rosalia_{n}_Color.png"), -1) for n in (1, 2)]
ids = [cv2.imread(str(T / f"Rosalia_{n}_ID.png"), -1) for n in (1, 2)]
atlas = np.zeros((1024, 2048, 3), "f")
atlas[:, :, 2] = 1
used = np.zeros((1024, 2048), bool)
table = []


def ellipse(x, y, center, w, h):
    return np.stack(((x - center[0]) / w, (center[1] - y) / h), axis=-1)


def slopes(alpha, radius):
    m = np.pad(alpha, 22).astype("uint8")
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(
        1 - m, cv2.DIST_L2, 5
    )
    z = np.maximum(0, gaussian_filter(d, radius * 0.45) + 2)
    height = radius * (1 - np.exp(-z / radius))
    gy, gx = np.gradient(gaussian_filter(height, 1.6))
    return np.stack((-gx, gy), axis=-1)[22:-22, 22:-22]


for t in slots:
    k = t["key"]
    name = t["name"]
    v = t["view"]
    p = t["page"] - 1
    u, vv, w, h = t["slot"]
    x0, y0, rw, rh = t["rect"]
    c = pages[p][vv : vv + h, u : u + w]
    m = c[:, :, 3] > 80
    idtile = ids[p][vv : vv + h, u : u + w, :3][:, :, ::-1] >> 8
    assert np.all(idtile[m] == t["id_rgb"])
    x, y = np.meshgrid(
        x0 + (np.arange(w) + 0.5) * rw / w, y0 + (np.arange(h) + 0.5) * rh / h
    )
    q = piv[v]
    bulk = slopes(m, min(15, max(2, min(w, h) * 0.10)))
    gray = cv2.cvtColor(c[:, :, :3], cv2.COLOR_BGR2GRAY).astype("f") / 255
    gy, gx = np.gradient(gaussian_filter(gray, 1.7) - gaussian_filter(gray, 5))
    detail = np.stack((-gx, gy), axis=-1)
    b = 0.43 * bulk + 0.68 * detail
    if name.startswith(("Head", "Hair")):
        head = ellipse(x, y, q["Head"], 96, 99)
        b = 0.36 * head + 0.45 * bulk + 0.95 * detail
        if name in ("Hair.Trail", "Hair.Curl"):
            b = 0.59 * bulk + 0.99 * detail
    if name in ("Bodice", "UpperArm", "Head") or name.startswith("Sleeve"):
        sh = ellipse(x, y, q["Shoulder"], 55 if v == "L" else 46, 50)
        blend = np.clip((1.26 - np.linalg.norm(sh, axis=2)) / 0.54, 0, 1)
        blend = blend**2 * (3 - 2 * blend)
        if name == "Bodice" and v != "B":
            b = 0.41 * ellipse(x, y, q["Bust"], 67, 73) + 0.39 * bulk + 0.4 * detail
        b = (1 - blend[:, :, None]) * b + 0.73 * sh * blend[:, :, None]
    if name.startswith("Leg"):
        rows = np.flatnonzero(m.any(1))
        left = np.argmax(m, 1)
        right = w - np.argmax(m[:, ::-1], 1)
        mid = gaussian_filter1d(
            np.interp(np.arange(h), rows, (left + right)[rows] * 0.5), 6
        )
        radius = np.maximum(
            5,
            gaussian_filter1d(
                np.interp(np.arange(h), rows, (right - left)[rows] * 0.5), 6
            ),
        )
        lateral = np.clip(
            (np.arange(w)[None, :] - mid[:, None]) / radius[:, None], -1, 1
        )
        b = (
            0.74 * np.stack((lateral, lateral * np.gradient(mid)[:, None]), axis=-1)
            + 0.15 * bulk
            + 0.2 * detail
        )
    if name.startswith("Skirt.Outer"):
        b = 0.25 * ellipse(x, y, q["Hem"], 130, 134) + 0.29 * bulk + 1.20 * detail
    b /= np.maximum(1, np.linalg.norm(b, axis=2, keepdims=True) / 1.12)
    n = np.dstack((b, np.ones_like(x)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    mask = np.pad(m, 3)
    iy, ix = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    sl = np.s_[vv - 3 : vv + h + 3, p * 1024 + u - 3 : p * 1024 + u + w + 3]
    assert not used[sl].any()
    used[sl] = True
    atlas[sl] = n[iy - 3, ix - 3]
    table.append(
        (
            k,
            "Idle_" + {"L": "Left", "R": "Right", "B": "Back"}[v],
            1,
            t["page"],
            u + p * 1024,
            vv,
            w,
            h,
            int(m.sum()),
            float(n[:, :, 2][m].min()),
        )
    )
cv2.imwrite(
    str(T / "Rosalia_Normal.png"),
    np.uint8(np.rint((atlas[:, :, ::-1] * 0.5 + 0.5) * 255)),
)
with (P / "Review/Checks/法线格位.csv").open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    wr = csv.writer(f)
    wr.writerow(
        [
            "格位",
            "标定动作",
            "帧",
            "彩页",
            "法线左",
            "上",
            "宽",
            "高",
            "采样像素",
            "最小切线Z",
        ]
    )
    wr.writerows(table)
print(len(table), "pieces, z range", atlas[:, :, 2].min(), atlas[:, :, 2].max())
