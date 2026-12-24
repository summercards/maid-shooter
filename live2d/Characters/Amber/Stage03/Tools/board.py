"""High-resolution pose sheet, peak error inspection and light response checks."""

from brand import *
import csv, sys, cv2
from pathlib import Path

root = Path(sys.argv[1])
cv2.setNumThreads(1)
q = D / "Art"
sheet = gradient(5220, 2070, (18, 24, 35), (37, 47, 62))
g = ImageDraw.Draw(sheet)
for i, (v, x) in enumerate(zip("LBR", [1052, 960, 908])):
    im = load(q / f"Amber_{v}_2x.png")
    assert im.size == (3344, 1882)
    region = im.crop((x * 2 - 845, 0, x * 2 + 845, 1882))
    ox = i * 1740 + 25
    put(sheet, region, ox, 141)
    txt(g, ox + 44, 89, labels[v], 47, paper, "heavy")
    txt(g, ox + 1647, 89, "AMBER    /    0" + str(i + 1), 33, orange, "mono", "rm")
    g.line((ox + 30, 156, ox + 1660, 156), line, 3)
sheet.save(q / "Amber_三姿高清.png")
sheet.resize((1740, 690), Image.Resampling.LANCZOS).save(
    D / "Amber_三姿预览.jpg", quality=97, subsampling=0
)


def table(n):
    return list(csv.reader((C / (n + ".csv")).open(encoding="utf-8-sig")))[1:]


pix = table("逐帧画面对照")
result = {}
for metric, col in [("帧均差", 4), ("单点差", 5), ("轮廓差", 3)]:
    row = max(pix, key=lambda r: float(r[col]))
    name = row[0]
    f = int(row[1])
    result[metric] = row
    aa, bb = [
        np.asarray(load(root / mode / (name + "_%03d.png" % f)), dtype=float) for mode in ("src", "ret")
    ]
    delta = abs(aa[:, :, :3] * aa[:, :, 3:] - bb[:, :, :3] * bb[:, :, 3:]) / 255
    y, x = np.unravel_index(delta.max(2).argmax(), delta.shape[:2])
    if col == 3:
        y, x = np.where((aa[:, :, 3] > 127) != (bb[:, :, 3] > 127))
        x = int(x[0])
        y = int(y[0])
    im = gradient(1500, 630, (22, 30, 42), (32, 41, 52))
    d = ImageDraw.Draw(im)
    txt(d, 30, 54, metric + "最大帧   /   " + name, 30, paper, "b")
    txt(d, 1466, 54, f"F {f:03d}   /   X {x}   Y {y}", 25, mute, "mono", "rm")
    for k, z in enumerate([aa, bb, np.minimum(delta * 16, 255)]):
        tile = (
            Image.fromarray(z.astype("uint8"))
            .crop((x - 72, y - 72, x + 72, y + 72))
            .resize((432, 432), Image.Resampling.NEAREST)
        )
        put(im, tile, 35 + 490 * k, 103)
        txt(d, 35 + 490 * k, 582, ["源动作", "FBX 回挂", "预乘色差 ×16"][k], 26, teal, "b")
    im.save(D / "Frames" / ("复核_" + metric + ".png"))
response = np.array([r[3:] for r in table("光照响应")], dtype=float)
assert response.shape == (720, 4) and np.max(response[:, 1]) == 0
result["lighting"] = {
    "paired_frames": 720,
    "alpha_xor": int(response[:, 1].max()),
    "rgb_mae_range": [float(response[:, 2].min()), float(response[:, 2].max())],
}
result["turns"] = {}
for v in "LBR":
    pairs = []
    for u, f in enumerate([16, 46, 76, 106]):
        on, off = [
            np.asarray(load(root / "lights" / f"{v}_{m}_{f:03}.png")).astype(float) for m in ["on", "off"]
        ]
        assert np.array_equal(on[:, :, 3], off[:, :, 3])
        pairs.append((on[:, :, :3] - off[:, :, :3]).mean(2)[on[:, :, 3] > 250])
    xy = [np.corrcoef(pairs[i], pairs[i + 1])[0, 1] for i in [0, 2]]
    result["turns"][v] = xy
    assert max(xy) < -0.35, (v, xy)
(C / "峰值与灯向.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
print("PASS", result)
