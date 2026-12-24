"""Inspect the actual RGBA sequence, not object bounds. Contact sheets retain every local frame."""

from pathlib import Path
from brand import *
from motion import clips, angle
import cv2, csv, sys, json, hashlib

root = Path(sys.argv[1])
out = C / "逐帧联络表"
out.mkdir(exist_ok=True)


def read(p):
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    assert a is not None and a.shape == (941, 1672, 4), p
    return a


def features(a):
    mask = a[:, :, 3] >= 128
    yy, xx = np.nonzero(mask)
    box = [int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1]
    feet = []
    for selector in (xx < 956, xx >= 956):
        y = int(yy[selector].max())
        feet.extend([round(float(np.median(xx[(yy >= y - 2) & selector])), 2), y])
    cnt, grp, stats, cen = cv2.connectedComponentsWithStats(np.uint8(~mask))
    holes = [list(map(int, b)) for b in stats[1:] if b[0] > 0 and b[1] > 0 and b[-1] >= 5]
    return box, feet, holes


orig = {v: read(P.parent / "Rev03/Review" / ("Amber_" + v + ".png")) for v in "LBR"}
g = {
    (r["action"], int(r["frame"])): r
    for r in csv.DictReader((C / "几何逐帧.csv").open(encoding="utf-8-sig"))
}
allrows = []
results = {}
holes = {}
junctions = {}
views = {"L": "左视", "B": "正背", "R": "右视"}


def thumb(a):
    crop = a[0:941, 446:1610]
    cp = cv2.resize(crop, (256, 207), interpolation=cv2.INTER_AREA)
    al = cp[:, :, 3:].astype("f") / 255.0
    return Image.fromarray(np.uint8(cp[:, :, 2::-1] * al + np.array((35, 43, 57)) * (1 - al)))


def difference(a, b):
    return int(np.count_nonzero((a[..., 3] >= 128) != (b[..., 3] >= 128)))


def foot_delta(a, b):
    return int(np.count_nonzero((a[816:, :, 3] >= 128) != (b[816:, :, 3] >= 128)))


for name, end in clips.items():
    if len(sys.argv) > 2 and name not in sys.argv[2:]:
        continue
    v = angle(name)
    ref = orig[v]
    prev = None
    turn = name.startswith("Turn")
    settle = name.startswith("Settle")
    item = results[name] = {}
    evidence = "逐帧联络表/" + name + ".jpg"
    cols = 6 if end < 50 else 8
    page = Image.new("RGB", (cols * 258, ((end + cols - 1) // cols) * 234 + 57), ink)
    dr = ImageDraw.Draw(page)
    txt(dr, 14, 27, "AMBER   /   " + name, 24, orange, "heavy")
    txt(dr, page.width - 16, 27, f"01 – {end:02}    /    24 fps", 18, mute, "mono", "rm")
    notes = (
        "换重心、头轴与袖口遮挡"
        if turn
        else "冲出回正、包体与发尾"
        if settle
        else "握持、肩肘及独立事件"
        if name.startswith("Fire")
        else "鞋底、呼吸与发束"
    )
    rows = []
    known = features(ref)[2]
    for f in range(1, end + 1):
        path = root / (name + f"_{f:03}.png")
        a = read(path)
        box, feet, voids = features(a)
        m = g[name, f]
        if f == 1:
            first = a
        pos = None
        if turn and f in (1, end):
            pos = ("LB" if v == "L" else "BR")[int(f == end)]
        if not turn and (f == 1 or (settle and f == end)):
            pos = v
        extra = [
            q for q in voids if not any(abs(q[0] - z[0]) < 27 and abs(q[1] - z[1]) < 25 for z in known)
        ]
        if extra:
            holes[name + "_" + str(f)] = extra
        anchor_error = "" if pos is None else int(np.max(cv2.absdiff(a, orig[pos])))
        if pos:
            item["anchor_" + str(f)] = (pos, anchor_error)
        if pos:
            assert anchor_error == 0, (name, f, pos, anchor_error)
        delta = difference(a, prev) if prev is not None else 0
        shoe = foot_delta(a, ref) if not turn else ""
        if not turn:
            assert shoe == 0, (name, f, shoe)
        row = [
            name,
            f,
            "R03",
            *feet,
            ",".join(map(str, box)),
            anchor_error,
            delta,
            shoe,
            m["step_L"],
            m["step_R"],
            m["fx"],
            m["flips"],
            m["uv_error"],
            m["bag_error_px"],
            m["grip_error_px"],
            len(voids),
            notes,
            "通过",
            evidence,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        ]
        rows.append(row)
        i = (f - 1) % cols * 258
        y = (f - 1) // cols * 234 + 57
        page.paste(thumb(a), (i, y))
        txt(dr, i + 7, y + 219, "F%02d" % f, 15, orange if pos or m["fx"] == "1" else paper, "mono")
        txt(
            dr,
            i + 249,
            y + 219,
            "FX" if m["fx"] == "1" else views[pos] if pos else "",
            14,
            teal,
            "b",
            "rm",
        )
        prev = a
    if not turn and not settle:
        rows[0][9] = difference(first, a)
        item["loop"] = {"last_to_first": rows[0][9], "near_end": rows[-1][9], "near_start": rows[1][9]}
    item["max_delta"] = max(q[9] for q in rows)
    item["max_delta_frame"] = max(rows, key=lambda q: q[9])[1]
    item["biggest_closed_void"] = max(
        [q[-1] for k, x in holes.items() if k.startswith(name + "_") for q in x] + [0]
    )
    if not turn:
        item["feet"] = rows[0][3:7]
    page.save(C / evidence, quality=92, subsampling=0)
    allrows.extend(rows)
    print(name, item, flush=True)
if len(sys.argv) == 2:
    assert len(allrows) == 327
    with (C / "实渲逐帧.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "动作",
                "本地帧",
                "对照版本",
                "左鞋X",
                "左鞋Y",
                "右鞋X",
                "右鞋Y",
                "含特效轮廓框",
                "锚点RGBA最大误差",
                "前帧轮廓变化面积_px",
                "锁脚区域变化面积_px",
                "换步L",
                "换步R",
                "事件",
                "翻面数量",
                "UV误差",
                "腰包联动误差_px",
                "持握误差_px",
                "闭合透明区数",
                "观察部位",
                "结论",
                "核对图",
                "渲染PNG_SHA256",
            ]
        )
        w.writerows(allrows)
    (C / "实渲汇总.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    (C / "透明区复核.json").write_text(json.dumps(holes, ensure_ascii=False, indent=1))
else:
    (root.parent / "scan.json").write_text(json.dumps(holes))
