"""Measure the approved R03 joint envelope in memory. The source remains read-only."""

import bpy, math, numpy as np, sys, csv, hashlib
from pathlib import Path

P = Path(__file__).resolve().parents[1]
C = P / "Review/Checks"
s = bpy.context.scene
r = s["CharacterRig"]
output = Path(sys.argv[sys.argv.index("--") + 1])
output.mkdir(exist_ok=True, parents=True)
assert (
    hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    == "0f1229ebbd11025b39a13de704853c359af5aef41ae3465716667d1213093595"
)


def verts(m):
    x = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", x)
    return x.reshape(-1, 3)


def shape(m):
    idx = np.empty(len(m.loops), "i")
    m.loops.foreach_get("vertex_index", idx)
    p = verts(m)[idx.reshape(-1, 3)][:, :, [0, 2]]
    u = p[:, 1] - p[:, 0]
    v = p[:, 2] - p[:, 0]
    return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]


def pose(v, f):
    r["View"] = "LBR".index(v)
    h = -1 if v == "R" else 1
    for b in r.pose.bones:
        if not b.constraints:
            b.location = (0, 0, 0)
            b.rotation_euler = (0, 0, 0)

    def key(n, x=0, y=0, a=0):
        b = r.pose.bones[n]
        b.location = (x / 500, -y / 500, 0)
        b.rotation_euler.z = math.radians(a)

    def pulse(peak, w=7):
        return math.cos((f - peak) * math.pi / (2 * w)) ** 2 if abs(f - peak) < w else 0

    u = pulse(7, 6)
    k = pulse(19, 6)
    p = pulse(31, 6)
    d = pulse(43, 6)
    j = pulse(55, 6)
    l = pulse(67, 6)
    key("Hips", -16 * h * p, 9 * k)
    key("Chest", 4 * h * p, -2 * k)
    for side, m in zip("LR", [-1, 1]):
        key("Knee." + side, m * 9 * k - h * p * 5, 4 * k)
        key("Shoulder." + side, -h * 2 * u, -4 * u, -h * 1.6 * u)
        key("Elbow." + side, -h * 3 * u, -11 * u)
        key("Bag." + side, 0, 0, -m * 9 * j)
        key("Hair.Edge." + side, m * 2 * l, -2 * l, -m * 5 * l)
    key("Grip", -3 * h * u, -11 * u, h * 1.5 * u)
    key("Head", 2 * h * d, -2 * d, 3.5 * h * d)
    key("Hem", 0, -7 * j, 1 * h * j)
    key("Hair", -2 * h * l, -3 * l, -4 * h * l)
    key("Hair.Bangs", 1.5 * h * l, -l, 4 * h * l)
    key("Hair.Side", -2 * h * l, 0, -3.9 * h * l)
    r.update_tag()
    bpy.context.view_layer.update()


org = {o.name: (shape(o.data), verts(o.data)) for o in s.objects if o.type == "MESH"}
err = max(
    abs(sum(g.weight for g in vv.groups) - 1)
    for o in s.objects
    if o.type == "MESH"
    for vv in o.data.vertices
)
assert err < 1e-6 and not bpy.data.actions
s.render.image_settings.compression = 15
with (C / "绑定复核.csv").open("w", encoding="utf-8-sig", newline="") as file:
    w = csv.writer(file)
    w.writerow(
        [
            "view",
            "frame",
            "probe",
            "max_weight_error",
            "min_area_ratio",
            "shoe_error_px",
            "max_motion_px",
            "flip_count",
        ]
    )
    for v in "LBR":
        for f in range(1, 74):
            pose(v, f)
            dg = bpy.context.evaluated_depsgraph_get()
            mini = 1
            feet = dist = flip = 0
            for o in s.objects:
                if o.type != "MESH" or o["view"] != v:
                    continue
                m = o.evaluated_get(dg).data
                a, p = org[o.name]
                area = shape(m) / a
                mini = min(mini, float(area.min()))
                flip += int(sum(area <= 0))
                dev = float(np.linalg.norm(verts(m) - p, axis=1).max() * 500)
                dist = max(dist, dev)
                if "Shoe." in o.name:
                    feet = max(feet, dev)
            w.writerow(
                [
                    v,
                    f,
                    ["arms", "knee", "pelvis", "head", "hem_bags", "hair"][min(5, (f - 1) // 12)],
                    err,
                    mini,
                    feet,
                    dist,
                    flip,
                ]
            )
            file.flush()
            assert mini > 0 and feet < 0.001 and (f not in (1, 13, 25, 37, 49, 61, 73) or dist < 0.001), (
                v,
                f,
                mini,
                feet,
                dist,
            )
            path = output / f"{v}{f:03}.png"
            s.render.filepath = str(path)
            if not path.exists():
                bpy.ops.render.render(write_still=True)
print("R03 | PASS | 219 probes")
