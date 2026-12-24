"""Validate packed GLB and cold-import the sole pose, including all hidden views."""

import json
import struct
from pathlib import Path

import bpy
import numpy as np
from mathutils.kdtree import KDTree

P = Path(__file__).resolve().parents[1]
s = bpy.context.scene
r = s["CharacterRig"]
hier = {b.name: (b.parent.name if b.parent else None) for b in r.data.bones}
objects = {o.name: o for o in s.objects if o.type == "MESH" and o.parent == r}


def verts(o):
    a = np.empty(3 * len(o.data.vertices), "f")
    o.data.vertices.foreach_get("co", a)
    m = np.array(o.matrix_world)
    return a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


dg = bpy.context.evaluated_depsgraph_get()
orig = {n: verts(o.evaluated_get(dg)) for n, o in objects.items()}
f = P / "Export/Rosalia_Base.glb"
raw = f.read_bytes()
d = json.loads(raw[20 : 20 + struct.unpack_from("<I", raw, 12)[0]])
assert (
    not d.get("animations") and len(d["meshes"]) == len(orig) and len(d["skins"]) == 1
)
assert all("bufferView" in i for i in d["images"])
assert [m["name"] for m in d["materials"]] == ["M00_LeftBack", "M01_Right", "M02_Flash"]
assert all(m["normalTexture"]["texCoord"] == 1 for m in d["materials"][:2])
assert len(d["skins"][0]["joints"]) == len(hier)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(
    filepath=str(f), merge_vertices=False, disable_bone_shape=True
)
s = bpy.context.scene
r = next(o for o in s.objects if o.type == "ARMATURE")
assert {b.name: (b.parent.name if b.parent else None) for b in r.data.bones} == hier
dg = bpy.context.evaluated_depsgraph_get()
maximum = 0
weight_error = 0
uv_delta = 0
for n, arr in orig.items():
    o = s.objects[n]
    valid = bool(len(arr))
    assert bool(o["initial_visible"]) == valid
    color = o.data.color_attributes[0]
    rgba = np.empty(len(color.data) * 4, "f")
    color.data.foreach_get("color", rgba)
    assert (rgba[3::4].max() > 0.01) == valid
    if o.active_material["material_ID"] < 2:
        uv1, uv2 = o.data.uv_layers[:2]
        a = np.empty(len(uv1.data) * 2, "f")
        b = a.copy()
        uv1.data.foreach_get("uv", a)
        uv2.data.foreach_get("uv", b)
        a[0::2] = (a[0::2] + o.active_material["material_ID"]) / 2
        uv_delta = max(uv_delta, float(abs(a - b).max()))
    weight_error = max(
        weight_error,
        max(abs(sum(g.weight for g in v.groups) - 1) for v in o.data.vertices),
    )
    if valid:
        pts = verts(o.evaluated_get(dg))
        tree = KDTree(len(pts))
        for i, p in enumerate(pts):
            tree.insert(p, i)
        tree.balance()
        maximum = max(maximum, max(tree.find(x)[2] for x in arr))
assert maximum < 2e-5 and uv_delta < 2e-6 and weight_error < 1e-5, (
    maximum,
    uv_delta,
    weight_error,
)
out = dict(
    meshes=len(orig),
    visible=sum(bool(len(a)) for a in orig.values()),
    bones=len(hier),
    images=len(d["images"]),
    materials=[m["name"] for m in d["materials"]],
    shape_targets=sum(
        len(p.get("targets", [])) for m in d["meshes"] for p in m["primitives"]
    ),
    initial_pose_max_BU=maximum,
    weight_error=weight_error,
    normal_uv_error=uv_delta,
)
(P / "Review/Checks/GLB回读.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2)
)
print(out)
