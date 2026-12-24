"""Rebuild the active V107 samples from the delivered FBXs.
Preserve the approved within-frame timing residual for the 24 fps baked curves.
"""

import bpy, sys, numpy as np, json, math, csv
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from attach_action import attach_action
from motion import clips

D = P / "Review/Car"
sched = json.load(open(P / "Source/Car/after_schedule.json"))


def opened(file):
    bpy.ops.wm.open_mainfile(filepath=str(file), use_scripts=False, load_ui=False)
    return bpy.context.scene


def curves(a):
    return a.layers[0].strips[0].channelbags[0].fcurves


def channels(a):
    return {(f.data_path, f.array_index): f for f in curves(a)}


baseline = opened(D / "V107_Amber.blend")
keys = list(channels(baseline["AmberRig"].animation_data.action))
assert len(keys) == 90
all_values = {}
for name, end in clips.items():
    s = opened(P / "Amber_Base.blend")
    a = attach_action(P / "Export" / (name + ".fbx"))
    r = s["CharacterRig"]
    wire = []
    for f in range(1, end + 1):
        s.frame_set(f)
        row = []
        for path, j in keys:
            if path == '["View"]':
                row.append(int(r["View"]))
                continue
            b = r.pose.bones[path.split('"')[1]]
            prop = path.split("].")[-1]
            if prop == "rotation_euler":
                v = b.matrix_basis.to_euler("XYZ")[j]
            else:
                v = getattr(b, prop)[j]
            row.append(v)
        wire.append(row)
    wire = np.array(wire)
    s = opened(P / "Animations" / (name + ".blend"))
    cs = channels(s["CharacterRig"].animation_data.action)

    def at(t):
        return np.array([cs[k].evaluate(t) if k in cs else 0.0 for k in keys])

    ref = np.array([at(t) for t in range(1, end + 1)])
    error = float(np.max(abs(wire - ref)))
    print(
        "WIRE",
        name,
        error,
        keys[np.unravel_index(np.abs(wire - ref).argmax(), wire.shape)[1]],
        flush=True,
    )
    assert error < 2e-5
    for i, (n, t) in enumerate(sched):
        if name != n:
            continue
        lo = math.floor(t) - 1
        hi = math.ceil(t) - 1
        u = t - int(t)
        # Add only the original interpolation residual, zero on all integer keys.
        residual = at(t) - ((1 - u) * ref[lo] + u * ref[hi])
        new = (1 - u) * wire[lo] + u * wire[hi] + residual
        new[keys.index(('["View"]', 0))] = round(new[keys.index(('["View"]', 0))])
        all_values[i] = new
new = np.asarray([all_values[j] for j in range(len(sched))])
assert new.shape == (1200, 90)
bpy.context.preferences.filepaths.save_version = 0
s = opened(D / "V107_Amber.blend")
rig = s["AmberRig"]
a = rig.animation_data.action
assert keys == list(channels(a))
before = np.zeros_like(new)
for j, fc in enumerate(curves(a)):
    pts = np.empty((1200, 2), dtype="f")
    fc.keyframe_points.foreach_get("co", pts.ravel())
    assert np.all(pts[:, 0] == np.arange(1, 1201))
    before[:, j] = pts[:, 1]
    pts[:, 1] = new[:, j]
    fc.keyframe_points.foreach_set("co", pts.ravel())
    fc.update()
delta = np.max(abs(before - new), axis=1)
print("SHOT", delta.max(), sched[delta.argmax()], flush=True)
assert delta.max() < 2e-5
with (D / "镜头动作来源.csv").open("w", encoding="utf-8-sig", newline="") as h:
    w = csv.writer(h)
    w.writerow(["镜头帧", "动作", "动作帧", "帧内插值补偿", "最大通道差"])
    for i, (n, t) in enumerate(sched):
        w.writerow([i + 1, n, t, int(t != int(t)), delta[i]])
a.name = "Amber • Stage03 • FBX playback"
s["FBX_return"] = "24 fps FBX samples + source subframe interpolation · R08 cab fields"
s["Amber_source"] = "Stage03"
s.name = "Amber • V107 • Stage03"
assert len(bpy.data.libraries) == 1 and bpy.data.libraries[0].filepath == "//../../Amber_Base.blend"
s.frame_set(1061)
bpy.ops.wm.save_as_mainfile(filepath=str(D / "V107_Amber.blend"), relative_remap=False, compress=True)
s.camera.data.dof.use_dof = False
s.use_preview_range = True
s.frame_preview_start = 1033
s.frame_preview_end = 1068
s.name = "Amber • Idle_Left • Stage03"
s.timeline_markers.new("开始承托", frame=1054)
s.timeline_markers.new("完全离顶", frame=1069)
bpy.ops.wm.save_as_mainfile(
    filepath=str(D / "Idle_Left_贴顶特写.blend"), relative_remap=False, compress=True
)
print("PASS", len(delta))
