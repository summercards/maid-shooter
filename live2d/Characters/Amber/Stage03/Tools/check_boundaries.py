"""Audit the contact and release boundaries after FBX playback."""

from pathlib import Path
import sys, bpy, json, csv, numpy as np

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from cab import co, rim, pixels, local

s = bpy.context.scene
assert s["Amber_source"] == "Stage03"
print("MOTION BLUR", s.render.use_motion_blur, "camera", s.camera.name, flush=True)
raw, body, roof = s["AmberRaw"], s["AmberBody"], s["AmberRoof"]
mat = roof.data.materials[0].node_tree
w = rim(raw.data)
info = {int(f): v for f, v in json.load(open(P / "Source/Car/solve.json")).items()}
slope = {row[0]: row[1] for row in json.load(open(P / "Source/Car/receiver.json"))}


def channels(o):
    return list(o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves)


def at(curves):
    return np.array([[fc.evaluate(f) for f in range(1, 1201)] for fc in curves])


fields = [fc for fc in channels(body) if fc.data_path.startswith('modifiers["Cab.')]
assert len(fields) == 13
material = channels(mat)
before = at(fields + material)


def read(f, t):
    s.frame_set(f, subframe=float(t))
    g = bpy.context.evaluated_depsgraph_get()
    k = slope[f] * (1 - t) + slope[f + 1] * t
    floor = info[f][0] * (1 - t) + info[f + 1][0] * t

    def edge(mesh):
        q = w @ pixels(co(mesh.evaluated_get(g).data))
        return float(np.max((q[:, 1] - k * (q[:, 0] - 1150))[18:65])) - floor

    anchor = local(1150, 362.5)
    bone = s["AmberRig"].evaluated_get(g).pose.bones["Chest"]
    down = -500 * (bone.matrix @ bone.bone.matrix_local.inverted() @ anchor - anchor).z
    return edge(raw), edge(body), down


table = list(csv.reader((P / "Review/Car/帧间接触.csv").open(encoding="utf-8-sig")))[1:]
rows = []
assert len(table) == 33
for row in table:
    f = int(row[0])
    t = float(row[1])
    mode = row[2]
    r = t * 0.5 if mode == "初触" else 0.5 * (1.0 + t)
    a, b, d = read(f, r)
    free, actual, down = read(f, t)
    assert (
        a < 0 and abs(a - b) < 0.001 and abs(free) < 0.012 and abs(free - actual) < 0.001 and down > 0
    ), (f, a, b, free, actual, down)
    rows.append([f, t, mode, down, free, actual, abs(a - b)])
with (P / "Review/Car/回挂帧间接触.csv").open("w", encoding="utf-8-sig", newline="") as h:
    w = csv.writer(h)
    w.writerow(["起点", "偏移", "类型", "胸廓下移px", "自由下缘差px", "显示下缘差px", "悬空侧变化px"])
    w.writerows(rows)
print("PASS", len(rows), max(abs(q[5]) for q in rows))
