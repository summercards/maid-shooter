"""Bake per-layer tangent vectors using the three registered idle grids, in drawing pixels.
The calibrated shoulder surface crosses both UV seams. Occluded areas are solved per layer.
"""

from pathlib import Path
import numpy as np, cv2, csv, json
from scipy import ndimage as nd

P = Path(__file__).resolve().parents[1]
T = P / "Textures"
cv2.setNumThreads(1)
S = json.load(open(P / "Art/slots.json"))
pose = np.load(P / "Source/PoseGrid.npz")
normal = np.zeros((1024, 2048, 3), np.float32)
normal[:, :, 2] = 1
seen = np.zeros((1024, 2048), bool)
records = []
pages = [cv2.imread(str(T / f"Amber_{i}_Color.png"), -1) for i in [1, 2]]
ids = [cv2.imread(str(T / f"Amber_{i}_ID.png"), -1) for i in [1, 2]]


def blur(z, s):
    return cv2.GaussianBlur(z, (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def slopes(mask, rad):
    pad = np.pad(mask.astype("uint8"), 25)
    d = cv2.distanceTransform(pad, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - pad, cv2.DIST_L2, 5)
    z = blur(d, rad)
    height = rad * 1.8 * (1 - np.exp(-np.maximum(z + rad * 0.45, 0) / (rad * 1.8)))
    yy, xx = np.gradient(blur(height, rad * 0.46))
    return np.stack([-xx, yy], -1)[25:-25, 25:-25]


def ellipse(x, y, a, b, u, v):
    return np.stack([(x - a) / u, (b - y) / v], -1)


def mix(a, b, f):
    return a + (b - a) * f[..., None]


shoulders = {"L": (1196, 256, 64, 57), "B": (1059, 199, 46, 48), "R": (800, 231, 51, 51)}
head = {"L": (1191, 159, 117, 96), "B": (999, 111, 92, 83), "R": (874, 156, 105, 89)}
for t in S:
    n, k, v = t["name"], t["key"], t["view"]
    p = t["page"] - 1
    x, y, w, h = t["slot"]
    region = np.s_[y : y + h, x : x + w]
    col = pages[p][region]
    tile = ids[p][region]
    a = col[:, :, 3] > 95
    assert np.all(tile[:, :, :3][:, :, ::-1][a] == np.array(t["color"]) * 256)
    grid = pose[k]
    uu, vv = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    U = uu * (grid.shape[1] - 1)
    V = vv * (grid.shape[0] - 1)
    X, Y = [nd.map_coordinates(grid[:, :, i], [V, U], order=1) for i in range(2)]
    dx = np.gradient(X, axis=1)
    dy = np.gradient(Y, axis=1)
    assert dx.min() > 0 and np.gradient(Y, axis=0).min() > 0
    gray = cv2.cvtColor(col[:, :, :3], cv2.COLOR_BGR2GRAY).astype("f") / 255
    radius = min(13, max(2.2, 0.12 * min(w, h)))
    broad = slopes(a, radius)
    bevel = slopes(a, 2.1)
    relief = blur(gray, 1.6) - blur(gray, 5.8)
    ry, rx = np.gradient(relief)
    detail = np.stack([-rx, ry], -1)
    b = 0.71 * broad + 0.22 * bevel
    if n.startswith(("Hair", "Head")):
        form = ellipse(X, Y, *head[v])
        b = 0.64 * form + 0.30 * broad + 0.11 * bevel
        if n.startswith("Hair"):
            b += 1.9 * detail
        else:
            b *= 0.65
    if n.startswith(("Arm", "Sleeve", "Body")):
        sh = ellipse(X, Y, *shoulders[v])
        r = np.linalg.norm(sh, axis=2)
        q = np.clip((1.26 - r) / 0.47, 0, 1)
        q = q * q * (3 - 2 * q)
        if n == "Body":
            form = ellipse(
                X, Y, *{"L": (1148, 308, 75, 79), "R": (834, 297, 77, 78), "B": (978, 220, 138, 74)}[v]
            )
            b = 0.57 * broad + 0.32 * form + 0.07 * bevel
        b = mix(b, 0.81 * sh, q)
        if not n.startswith("Arm"):
            b += 0.95 * detail * (1 - q[..., None] * 0.92)
    if n == "Shorts":
        # Two broad curved panels and a continuous fabric edge.
        u = (uu - 0.5) * 2
        b = (
            0.43 * broad
            + 0.18 * bevel
            + 0.88 * detail
            + 0.51 * np.stack([u * 1.65 - 0.68 * np.tanh(u * 8), (0.52 - vv) * 1.65], -1)
        )
    if n.startswith("Leg"):
        # A smooth cross-section follows the long axis through the knee.
        x0 = np.argmax(a, 1)
        x1 = w - np.argmax(a[:, ::-1], 1)
        keep = np.flatnonzero(a.any(axis=1))
        smooth = lambda z: nd.gaussian_filter1d(np.interp(np.arange(h), keep, z[keep]), 7.0)
        mid = smooth(0.5 * (x0 + x1))
        radius = np.maximum(8, smooth(0.5 * (x1 - x0)))
        lateral = (
            (np.arange(w)[None, :] - mid[:, None])
            / radius[:, None]
            / np.hypot(1, np.gradient(mid)[:, None])
        )
        lateral = np.clip(lateral, -1.10, 1.10)
        b = 0.77 * np.stack([lateral, np.gradient(mid)[:, None] * lateral], axis=2) + 0.23 * broad
    if n.startswith(("Bag", "Flap", "Buckle", "Shoe", "Goggles", "Prop", "Clip", "Band", "Earring")):
        b = 0.34 * broad + 0.53 * bevel + 1.1 * detail
    # Express drawing-space slopes in the local UV tangent frame. +green is up.
    theta = np.arctan2(-dy, dx)
    co = np.cos(theta)
    si = np.sin(theta)
    a1 = b[:, :, 0] * co + b[:, :, 1] * si
    a2 = b[:, :, 1] * co - b[:, :, 0] * si
    taper = np.maximum(1, np.hypot(a1, a2) / 1.12)
    vec = np.stack([a1 / taper, a2 / taper, np.ones_like(a1)], -1)
    vec /= np.linalg.norm(vec, axis=-1, keepdims=True)
    pad = 2 + p
    mask = np.pad(a, pad)
    iy, ix = nd.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    data = vec[iy - pad, ix - pad]
    X0 = x + 1024 * p
    sl = np.s_[y - pad : y + h + pad, X0 - pad : X0 + w + pad]
    assert not seen[sl].any()
    seen[sl] = 1
    normal[sl] = data
    records.append(
        [
            k,
            "Idle_" + dict(L="Left", B="Back", R="Right")[v],
            1,
            p,
            X0,
            y,
            w,
            h,
            "AtlasUV",
            pad,
            round(float(vec[:, :, 2][a].min()), 5),
            int(a.sum()),
        ]
    )
enc = np.round((normal * 0.5 + 0.5) * 255).astype("uint8")
cv2.imwrite(str(T / "Amber_Normal.png"), enc[:, :, ::-1])
with (P / "Art/法线与部件UV.csv").open("w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(
        [
            "部件",
            "标定动作",
            "帧",
            "材质ID",
            "法线左",
            "上",
            "宽",
            "高",
            "UV",
            "扩边",
            "最小Nz",
            "采样像素",
        ]
    )
    wr.writerows(records)
coverage = np.load(P / "Source/Coverage.npy")
assert coverage.shape == (327, 83, 3)
cv2.imwrite(
    str(T / "Amber_Coverage.png"),
    np.clip(np.rint(65535 * coverage[:, :, ::-1]), 0, 65535).astype("uint16"),
)
# Encode the existing three solid material colours at texel centres.
palette = np.array([[1, 0.12, 0.005], [1, 0.56, 0.035], [1, 0.98, 0.76]])
im = np.clip(np.rint(255 * (1.055 * palette ** (1 / 2.4) - 0.055)), 0, 255).astype("uint8")
cv2.imwrite(
    str(T / "Amber_Flash.png"), np.broadcast_to(im[np.arange(256) * 3 // 256, ::-1], (128, 256, 3)).copy()
)
print("PASS", len(records), normal[:, :, 2].min(), coverage.shape)
