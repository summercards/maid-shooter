"""Compare decoded straight RGBA pixels, excluding PNG save times and Blender stamps."""

from pathlib import Path
import sys, cv2, csv, numpy as np

P = Path(__file__).resolve().parents[1]
root = Path(sys.argv[1])
rows = []
for a in sorted((root / "reverse").glob("*.png")):
    b = root / "final" / a.name
    diff = cv2.absdiff(cv2.imread(str(a), -1), cv2.imread(str(b), -1))
    assert diff.shape == (941, 1672, 4)
    name, f = a.stem.rsplit("_", 1)
    rows.append([name, int(f), int(diff.max()), int((diff.max(axis=-1) > 0).sum()), float(diff.mean())])
assert len(rows) == 110
print("paired", len(rows), "equal", sum(q[2] == 0 for q in rows), "max", max(rows, key=lambda q: q[3]))
with (P / "Review/Checks/转场反放.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["动作", "本地帧", "通道最大差", "不同像素数", "RGBA平均绝对差"])
    w.writerows(rows)
assert not any(q[2] for q in rows)
