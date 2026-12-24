"""Check glTF buffers, then cold-import and compare world-space vertices of the visible starting pose."""

from pathlib import Path
import bpy, numpy as np, sys, struct, json
from mathutils.kdtree import KDTree
from mathutils import Matrix, Vector, Quaternion

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from cab import co

s = bpy.context.scene
s.frame_set(1)
dg = bpy.context.evaluated_depsgraph_get()


def verts(o):
    m = np.array(o.matrix_world)
    return co(o.data) @ m[:3, :3].T + m[:3, 3]


before = {
    o.name: verts(o.evaluated_get(dg))
    for o in s.objects
    if o.type == "MESH" and len(o.evaluated_get(dg).data.vertices)
}
bones = s["CharacterRig"].data.bones
parents = {b.name: (b.parent.name if b.parent else None) for b in bones}
path = P / "Export/Amber_Base.glb"
blob = path.read_bytes()
magic, version, length, size = struct.unpack_from("<4sIII", blob, 0)
assert (magic, version, length) == (b"glTF", 2, len(blob))
d = json.loads(blob[20 : 20 + size])
binary = memoryview(blob)[28 + size :]


def values(index):
    a = d["accessors"][index]
    ty = {5126: "<f4", 5123: "<u2", 5121: "u1", 5125: "<u4"}[a["componentType"]]
    n = dict(VEC4=4, VEC3=3, VEC2=2, SCALAR=1, MAT4=16)[a["type"]]

    def stream(row, fmt, num):
        view = d["bufferViews"][row["bufferView"]]
        return np.frombuffer(
            binary, dtype=fmt, offset=view.get("byteOffset", 0) + row.get("byteOffset", 0), count=num
        )

    ar = (
        stream(a, ty, n * a["count"]).reshape(-1, n)
        if "bufferView" in a
        else np.zeros((a["count"], n), ty)
    )
    if "sparse" in a:
        sp = a["sparse"]
        ix = sp["indices"]
        ids = stream(ix, {5123: "<u2", 5121: "u1", 5125: "<u4"}[ix["componentType"]], sp["count"])
        ar = ar.copy()
        ar[ids] = stream(sp["values"], ty, n * sp["count"]).reshape(-1, n)
    if a.get("normalized"):
        ar = ar.astype(float) / np.iinfo(ty).max
    assert np.isfinite(ar).all()
    return ar


assert not d.get("animations") and len(d["meshes"]) == 86 and len(d["skins"]) == 1
assert len(d["images"]) == 4 and all("bufferView" in i for i in d["images"])
for i, n in enumerate(["M00_LeftBack", "M01_Right", "M02_Flash"]):
    m = d["materials"][i]
    assert m["name"] == n and m["extras"]["MaterialID"] == i and m["alphaMode"] == "BLEND"
    if i != 2:
        assert m["normalTexture"]["texCoord"] == 1
skin = d["skins"][0]
joint = skin["joints"]
assert len(joint) == 99 and {d["nodes"][i]["name"] for i in joint} == set(parents)
nodes = d["nodes"]
par = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}


def world(i):
    n = nodes[i]
    x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    q = Quaternion((w, x, y, z))
    m = Matrix.LocRotScale(Vector(n.get("translation", [0] * 3)), q, Vector(n.get("scale", [1] * 3)))
    if "matrix" in n:
        m = Matrix(np.array(n["matrix"]).reshape(4, 4).T.tolist())
    return world(par[i]) @ m if i in par else m


inv = values(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
err = max(np.max(np.abs(np.array(world(j)) @ a - np.eye(4))) for j, a in zip(joint, inv))
assert err < 2e-5, err
hidden = []
count = 0
wv = 0.0
nv = 0.0
uv = 0.0
for node in nodes:
    if "mesh" not in node:
        continue
    assert node["skin"] == 0
    m = d["meshes"][node["mesh"]]
    for p in m["primitives"]:
        a = p["attributes"]
        q = values(a["POSITION"])
        w = sum(values(a[k]).sum(1) for k in a if k.startswith("WEIGHTS_"))
        wv = max(wv, float(abs(w - 1).max()))
        assert wv < 1e-5 and all(values(a[k]).max() < 99 for k in a if k.startswith("JOINTS_"))
        visible = bool(values(a["COLOR_0"])[:, 3].max() > 0.01)
        if not visible:
            hidden.append(node["name"])
        assert visible == (node["name"] in before)
        if p["material"] != 2:
            u = values(a["TEXCOORD_0"])
            v = values(a["TEXCOORD_1"])
            u2 = u.copy()
            u2[:, 0] = (u2[:, 0] + p["material"]) * 0.5
            uv = max(uv, float(np.abs(u2 - v).max()))
            assert uv < 1e-6 and "_SWEEP" in a and "_COVERAGE" in a
            for t in p["targets"]:
                delta = values(t["POSITION"])
                assert delta.shape == q.shape and np.any(delta)
                count += 1
print("BUFFERS", len(before), len(hidden), count, err, wv, uv, flush=True)
assert (len(before), len(hidden), count) == (30, 56, 275)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False, disable_bone_shape=True)
s = bpy.context.scene
r = next(o for o in s.objects if o.type == "ARMATURE")
assert (
    len(r.data.bones) == 99
    and {b.name: (b.parent.name if b.parent else None) for b in r.data.bones} == parents
)
objects = [o for o in s.objects if o.type == "MESH"]
print(
    "OTHER",
    [
        (o.name, o.hide_render, o.hide_viewport, o.data.name)
        for o in objects
        if o.name not in {n["name"] for n in nodes if "mesh" in n}
    ],
)
print("IMPORT", len(objects), [(m.name, m.users) for m in bpy.data.materials])
assert len(objects) == 86 and {m.name for o in objects for m in o.data.materials} == {
    m["name"] for m in d["materials"]
}
actual = sum(len(o.data.shape_keys.key_blocks) - 1 for o in objects if o.data.shape_keys)
assert actual == count
dg = bpy.context.evaluated_depsgraph_get()
for name, pts in before.items():
    o = s.objects[name].evaluated_get(dg)
    after = verts(o)
    tree = KDTree(len(after))
    for i, x in enumerate(after):
        tree.insert(x, i)
    tree.balance()
    dist = max(tree.find(x)[2] for x in pts)
    nv = max(nv, dist)
    assert dist < 2e-5, (name, dist)
report = dict(
    meshes=len(objects),
    visible=len(before),
    hidden=len(hidden),
    joints=len(joint),
    morphs=count,
    images=len(d["images"]),
    materials=[m["name"] for m in d["materials"]],
    inverse_bind_residual=float(err),
    weight_sum_error=wv,
    normal_uv_error=uv,
    max_imported_initial_position_error_BU=nv,
)
(P / "Review/Checks/GLB回读.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
print("PASS", report)
