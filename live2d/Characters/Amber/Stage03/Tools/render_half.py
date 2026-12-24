"""Render only the 36 missing half frames of the sharp shot, in memory."""

from pathlib import Path
import bpy, sys, numpy as np, csv, json

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from cab import rim, pixels, co, local

out = Path(sys.argv[sys.argv.index("--") + 1])
out.mkdir(exist_ok=True, parents=True)
s = bpy.context.scene
assert s["Amber_source"] == "Stage03" and not s.camera.data.dof.use_dof
assert s.render.frame_map_old == s.render.frame_map_new
s.render.image_settings.media_type = "IMAGE"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 15
s.render.filepath = str(out / "####.png")
s.render.use_file_extension = True
s.render.use_placeholder = False
s.render.use_overwrite = False
s.use_preview_range = False
s.render.frame_map_old = 1
s.render.frame_map_new = 2
s.frame_start = 2067
s.frame_end = 2137
s.frame_step = 2
sensors = {row[0]: row[1] for row in json.load(open(P / "Source/Car/receiver.json"))}
meta = json.load(open(P / "Source/Car/solve.json"))
w = rim(s["AmberRaw"].data)
rows = []
for f in range(1033, 1069):
    s.frame_set(2 * f + 1)
    assert abs(s.frame_current_final - f - 0.5) < 1e-4
    g = bpy.context.evaluated_depsgraph_get()
    a = co(s["AmberRaw"].evaluated_get(g).data)
    b = co(s["AmberBody"].evaluated_get(g).data)
    k = (sensors[f] + sensors[f + 1]) / 2
    floor = (meta[str(f)][0] + meta[str(f + 1)][0]) / 2

    def edge(v):
        q = w @ pixels(v)
        return (q[:, 1] - k * (q[:, 0] - 1150))[18:65].max()

    free = edge(a) - floor
    supported = edge(b) - floor
    peak = float(np.max(np.linalg.norm(a - b, axis=1)) * 500)
    if free <= 0:
        assert peak < 0.001, (f, peak, free)
    else:
        assert abs(supported) < 0.25, (f, free, supported)
    rows.append([f + 0.5, free, supported, peak])
with (P / "Review/Car/特写半帧接触.csv").open("w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["场景时间", "自由下缘相对支撑线px", "显示下缘相对支撑线px", "最大承托位移px"])
    wr.writerows(rows)
print("HALF", len(rows), max(abs(r[2]) for r in rows if r[1] > 0), flush=True)
s.frame_set(s.frame_start)
bpy.ops.render.render(animation=True)
assert all((out / f"{2 * f + 1}.png").exists() for f in range(1033, 1069))
