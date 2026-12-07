"""Measure the rendered hem against the guide and display the lift choreography."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "_pydeps"))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

review = root / "high_lift_review"
guide = np.array(json.loads((root / "high_lift_reference.json").read_text(encoding="utf8"))["curve"])
def frame(name):
    with Image.open(review / f"{name}.png") as source:
        return source.convert("RGBA")

alpha = np.asarray(frame("outer_only_16"))[:, :, 3]
points = []
for x in np.rint(np.linspace(guide[0, 0], guide[-1, 0], 23)).astype(int):
    expected = float(np.interp(x, guide[:, 0], guide[:, 1]))
    opaque_rows = np.flatnonzero(np.sum(alpha[:, x - 2:x + 3] >= 128, axis=1) >= 3)
    if opaque_rows.size:
        points.append((int(x), round(expected, 2), int(opaque_rows[-1])))
errors = np.array([abs(actual - expected) for _, expected, actual in points])
rest = np.asarray(frame("full_01"))
seam_matches = bool(np.array_equal(rest, np.asarray(frame("full_49"))))
sole_boxes = [(487, 861, 597, 904), (1067, 870, 1165, 904)]
stable = []
for x0, y0, x1, y1 in sole_boxes:
    stable.append(max(
        int(np.count_nonzero(np.any(
            np.asarray(frame(f"full_{n:02}"))[y0:y1, x0:x1] != rest[y0:y1, x0:x1], axis=2)))
        for n in (11, 16, 21, 32, 39, 49)
    ))
report = {
    "annotation_sample_count": len(points),
    "hem_mean_absolute_error_px": float(np.mean(errors)),
    "hem_maximum_absolute_error_px": float(np.max(errors)),
    "rendered_join_rgba_equal": seam_matches,
    "sole_render_changed_pixels": stable,
    "hem_probe_x_expected_actual": points,
}
assert len(points) == 23 and report["hem_mean_absolute_error_px"] < 10, report
assert seam_matches and stable == [0, 0], report
(root / "annotated_hem_v006.json").write_text(json.dumps(report, indent=2), encoding="utf8")
print({key: value for key, value in report.items() if key != "hem_probe_x_expected_actual"})

background = "#171d29"
crop = (610, 144, 996, 457)
panel_size = (386, 313)
board = Image.new("RGB", (1222, 445), background)
draw = ImageDraw.Draw(board)
windows_fonts = Path("C:/Windows/Fonts")
title = ImageFont.truetype(str(windows_fonts / "msyhbd.ttc"), 29)
label = ImageFont.truetype(str(windows_fonts / "msyh.ttc"), 18)
draw.text((22, 16), "裙摆高抬 · Blender 实渲验收", font=title, fill="#edf3ff")
draw.text((22, 390), f"绿色为参考标线  ·  红裙实渲边缘平均偏差 {np.mean(errors):.1f} px  ·  原始画幅 1672 × 941",
          font=label, fill="#c4cad6")
panels = [
    ("full_01", "第 1 帧  ·  基准"),
    ("full_16", "第 16 帧  ·  红外裙到顶"),
    ("full_21", "第 21 帧  ·  白衬裙跟上"),
]
for i, (filename, heading) in enumerate(panels):
    x0 = 22 + i * 397
    plate = Image.new("RGBA", panel_size, "#343c48")
    plate.alpha_composite(frame(filename).crop(crop))
    if i == 1:
        overlay = ImageDraw.Draw(plate, "RGBA")
        curve = [(round(x - crop[0]), round(y - crop[1])) for x, y in guide]
        overlay.line(curve, fill=(30, 231, 148, 200), width=2)
    board.paste(plate.convert("RGB"), (x0, 70))
    draw.text((x0 + 12, 343), heading, font=label, fill="#eef4ff", stroke_width=2, stroke_fill="#323945")
board.save(root / "high_lift_preview_v006.png", optimize=True)
