"""Independent cold-open verification. No frame handler, baked geometry or enabled script is required."""

import sys, bpy, hashlib, numpy as np, json, csv, math
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
C = P / "Review/Checks"
from motion import clips, angle
from projection import projection


def load(p):
    bpy.ops.wm.open_mainfile(filepath=str(p), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    return s, s["CharacterRig"]


def co(m):
    a = np.empty(3 * len(m.vertices), "f")
    m.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def uv(m):
    a = np.empty(2 * len(m.loops), "f")
    m.uv_layers["AtlasUV"].data.foreach_get("uv", a)
    return a


def triangles(m):
    a = np.empty(len(m.loops), "i")
    m.loops.foreach_get("vertex_index", a)
    return a.reshape(-1, 3)


def area(x, tri):
    p = x[tri][:, :, [0, 2]]
    a = p[:, 1] - p[:, 0]
    b = p[:, 2] - p[:, 0]
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


def norm(x):
    return float(np.max(np.linalg.norm(x, axis=-1))) * 500


def inventory(p):
    s, r = load(p)
    bones = {b.name: (b.parent.name if b.parent else "", np.array(b.matrix_local)) for b in r.data.bones}
    assert not bpy.data.actions and not bpy.data.libraries
    assert len([i for i in bpy.data.images if i.source == "FILE" and i.packed_file]) == 7
    data = {}
    wt = 0
    for o in s.objects:
        if not o.get("slot"):
            continue
        weights = [
            [
                (o.vertex_groups[g.group].name, g.weight)
                for g in v.groups
                if o.vertex_groups[g.group].name in bones
            ]
            for v in o.data.vertices
        ]
        wt = max(wt, max(abs(sum(w for _, w in group) - 1) for group in weights))
        data[o.name] = (co(o.data), triangles(o.data), uv(o.data), weights)
    return bones, data, wt


a, old, _ = inventory(P.parent / "Rev03/Amber_Base.blend")
b, new, we = inventory(P / "Amber_Base.blend")
assert set(old) == set(new) and len(old) == 83
for k in old:
    assert all(np.array_equal(old[k][i], new[k][i]) for i in range(3)) and old[k][-1] == new[k][-1], k
assert all(a[n][0] == b[n][0] and np.allclose(a[n][1], b[n][1], atol=1.0e-7) for n in a) and we < 1e-6
summary = {
    "master": {
        "approved_bones": len(a),
        "controllers": sorted(set(b) - set(a)),
        "original_parts": len(old),
        "unchanged_data": ["rest_matrices", "parents", "vertices", "triangles", "UV", "bone_weights"],
        "max_weight_error": we,
        "rig_actions": 0,
    },
    "clips": {},
}
del old


def geom(o, origin, side, t):
    v = o["view"]
    n = o["slot"][2:]
    to = "B" if v != "B" else side
    delta, step = projection(
        n, v, to, 953.04 + 500 * origin[:, 0].astype("d"), 889.245 - 500 * origin[:, 2].astype("d")
    )
    return origin + delta * (t if v != "B" else 1 - t)


def skin(x, pb):
    m = np.array(pb.matrix @ pb.bone.matrix_local.inverted())
    return x @ m[:3, :3].T + m[:3, 3]


def frame(s, r, name, f, metrics=True):
    s.frame_set(f)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    rig = r.evaluated_get(dg)
    pb = rig.pose.bones
    v = rig["View"]
    side = angle(name)
    k = int(side == "R")
    active = {}
    c = 0
    mini = 1
    flips = 0
    uvmax = 0.0
    shoe = grip = bags = 0.0
    fx = []
    step = [0.0, 0.0]
    length = max(abs(b.length - b.bone.length) for b in pb)
    anchor = not name.startswith("Turn") or f in (1, 55)
    for ob in s.objects:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(dg)
        m = ev.data
        if not m.vertices:
            continue
        x = co(m)
        active[ob.name] = (x, np.array(ev.matrix_world), np.array(ev.color))
        if not metrics:
            continue
        if ob.get("fx"):
            fx.append(ob["view"])
            continue
        c += 1
        view = ob["view"]
        n = ob["slot"][2:]
        prefix = "" if view == "L" else view + "."
        if anchor:
            assert "LBR".index(view) == v, (name, f, v, view)
        assert ev.data and ob.data.library and all(m.library for m in ob.data.materials)
        orig, idx, oldUV, _ = new[ob.name]
        rat = area(x, idx) / area(orig, idx)
        flips += int((rat <= 0).sum())
        mini = min(mini, float(rat.min()))
        uvmax = max(uvmax, float(np.max(np.abs(uv(m) - oldUV))))
        if n.startswith("Shoe"):
            leg = "LR".index(n[-1])
            pos = pb["Step." + n[-1]].location[k]
            step[leg] = round(float(pos), 6)
            if anchor or pos < 1e-7 or pos > 1 - 1e-7:
                shoe = max(shoe, norm(x - orig))
        if n.startswith(("Palm", "Prop", "Bag", "Flap", "Buckle")):
            ishand = n.startswith(("Palm", "Prop"))
            ctrl = "Grip" if ishand else "Bag." + n[-1]
            phase = "Turn.Arms" if ishand else "Turn.Hips"
            adjusted = orig if anchor else geom(ob, orig, side, pb[phase].location[k])
            err = norm(x - skin(adjusted, pb[prefix + ctrl]))
            if ishand:
                grip = max(grip, err)
            else:
                bags = max(bags, err)
    if not metrics:
        return active
    assert fx == ([side] if name.startswith("Fire") and f in (3, 4) else []), (name, f, fx)
    assert not flips and max(shoe, grip, bags) < 0.002 and length < 1.0e-5 and uvmax < 1.0e-7, (
        name,
        f,
        flips,
        shoe,
        grip,
        bags,
        length,
        uvmax,
    )
    if anchor:
        assert c == (30, 23, 30)[v]
    assert max(abs(x) for x in pb["Root"].location) < 1e-8
    return active, dict(
        action=name,
        frame=f,
        angle="LBR"[v],
        visible_parts=c,
        fx=int(bool(fx)),
        flips=flips,
        min_area_ratio=mini,
        uv_error=uvmax,
        shoe_locked_error_px=shoe,
        grip_error_px=grip,
        bag_error_px=bags,
        bone_length_error_BU=length,
        step_L=step[0],
        step_R=step[1],
        reverse_px="",
        reverse_alpha="",
    )


rows = []
for name, end in clips.items():
    s, r = load(P / "Animations" / (name + ".blend"))
    assert (
        len(bpy.data.libraries) == 1
        and bpy.data.libraries[0].filepath == "//../Amber_Base.blend"
        and Path(bpy.path.abspath(bpy.data.libraries[0].filepath)).resolve()
        == (P / "Amber_Base.blend").resolve()
    )
    assert r.override_library and r.data.library and s.camera.data.library
    assert (
        len(bpy.data.actions) == 1
        and r.animation_data.action.name == name
        and not r.animation_data.action.library
        and list(r.animation_data.action.frame_range) == [1, end]
    )
    assert (
        np.max(np.abs(np.array(r.matrix_world) - np.eye(4))) < 1.0e-7
        and s.render.fps == 24
        and s.render.fps_base == 1
        and s.frame_start == 1
        and s.frame_end == end
    )
    assert (
        s.render.resolution_x == 1672
        and s.render.resolution_y == 941
        and abs(s.camera.data.ortho_scale - 3.344) < 1e-6
    )
    for o in s.objects:
        if o.type != "MESH":
            continue
        assert o.override_library and o.data.library and o.parent == r
        assert all(m.object == r for m in o.modifiers if m.type == "ARMATURE")
        assert all(q.targets[0].id == r for c in o.animation_data.drivers for q in c.driver.variables)
        assert all(c.driver.is_valid for c in o.animation_data.drivers)
    cache = {}
    current = []
    for f in range(1, end + 1):
        active, row = frame(s, r, name, f)
        current.append(row)
        if name.startswith("Turn"):
            cache[f] = active
    if cache:
        for f in range(end, 0, -1):
            active = frame(s, r, name, f, False)
            assert set(active) == set(cache[f])
            err = max(norm(active[k][0] - cache[f][k][0]) for k in active)
            alpha = max(float(np.max(np.abs(active[k][2] - cache[f][k][2]))) for k in active)
            mx = max(float(np.max(np.abs(active[k][1] - cache[f][k][1]))) for k in active)
            assert err < 0.001 and alpha < 1e-6 and mx < 1e-7, (name, f, err, alpha, mx)
            current[f - 1].update(reverse_px=err, reverse_alpha=alpha)
    rows.extend(current)
    summary["clips"][name] = dict(
        frames=end,
        local_action=r.animation_data.action.name,
        library=bpy.data.libraries[0].filepath,
        channels=len(r.animation_data.action.layers[0].strips[0].channelbags[0].fcurves),
        geo_min=min(q["min_area_ratio"] for q in current),
        fx=[q["frame"] for q in current if q["fx"]],
        reverse_frames=len(cache),
    )
    print("VERIFIED", name, summary["clips"][name], flush=True)
assert len(rows) == 327
with (C / "几何逐帧.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
summary["max"] = {
    k: max(q[k] for q in rows if q[k] != "")
    for k in (
        "flips",
        "uv_error",
        "shoe_locked_error_px",
        "grip_error_px",
        "bag_error_px",
        "bone_length_error_BU",
        "reverse_px",
        "reverse_alpha",
    )
}
(C / "几何复核.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
print("MAX", summary["max"])
