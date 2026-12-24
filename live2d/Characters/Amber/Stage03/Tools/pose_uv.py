"""Collect evaluated rest-pose registrations and emit the authored FBX clips."""

import bpy, sys, numpy as np, json, csv
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from motion import clips
from export_action import export_action
from cab import co

out = {}
coverage = []
parts = sorted([t["key"] for t in json.load(open(P / "Art/slots.json"))])
smap = {}
cal = []
for name, end in clips.items():
    bpy.ops.wm.open_mainfile(
        filepath=str(P / "Animations" / (name + ".blend")), load_ui=False, use_scripts=False
    )
    s = bpy.context.scene
    r = s["CharacterRig"]
    assert len(bpy.data.actions) == 1 and r.animation_data.action.name == name
    assert s.frame_start == 1 and s.frame_end == end and s.render.fps == 24
    export_action(P / "Export" / (name + ".fbx"))
    for f in range(1, end + 1):
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        row = []
        for key in parts:
            o = s.objects["AM_" + key].evaluated_get(dg)
            row.append([bool(len(o.data.vertices)), float(o.color[0]), float(o.color[3])])
            if f != 1 or not name.startswith("Idle") or not len(o.data.vertices):
                continue
            assert key not in out
            mesh = o.data
            pos = co(mesh)
            cam = s.camera.evaluated_get(dg)
            mat = np.asarray(
                cam.calc_matrix_camera(dg, x=1672, y=941) @ cam.matrix_world.inverted() @ o.matrix_world
            )
            h = np.c_[pos, np.ones(len(pos))] @ mat.T
            xy = (h[:, :2] / h[:, 3:]) * [836, -470.5] + [836, 470.5]
            uv = np.zeros((len(pos), 2))
            for l, t in zip(mesh.loops, mesh.uv_layers["AtlasUV"].data):
                uv[l.vertex_index] = t.uv[:]
            u, v = np.unique(uv[:, 0]), np.unique(uv[:, 1])
            assert len(u) * len(v) == len(xy)
            ids = np.lexsort((uv[:, 0], -uv[:, 1]))
            out[key] = xy[ids].reshape(len(v), len(u), 2).astype("f")
            cal.append(
                [
                    key,
                    name,
                    1,
                    *o["slot_rect"],
                    *np.round(xy.min(0), 3),
                    *np.round(xy.max(0), 3),
                    len(u),
                    len(v),
                ]
            )
        coverage.append(row)
        smap[len(coverage) - 1] = [name, f, int(r["View"]), r.pose.bones["Flash"].location.x]
assert len(out) == len(parts) == 83 and len(coverage) == 327
np.savez_compressed(P / "Source/PoseGrid.npz", **out)
np.save(P / "Source/Coverage.npy", np.array(coverage, dtype="f"))
(P / "Source/Timeline.json").write_text(json.dumps(dict(parts=parts, frames=smap), indent=1))
with (P / "Review/Checks/三姿投射.csv").open("w", encoding="utf-8-sig", newline="") as h:
    w = csv.writer(h)
    w.writerow(["格位", "姿态", "帧", "U", "V", "宽", "高", "左", "上", "右", "下", "列", "行"])
    w.writerows(cal)
print("PASS", len(cal), len(coverage))
