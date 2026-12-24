"""Native EEVEE source/FBX renders and per-frame comparison of the evaluated scene."""

import bpy, sys, numpy as np, json, csv, hashlib
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from motion import clips
from attach_action import attach_action
from cab import co

cache = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
data = json.load(open(P / "Source/Timeline.json"))
parts = data["parts"]


def sample(s, f):
    s.frame_set(f)
    g = bpy.context.evaluated_depsgraph_get()
    items = sorted((o for o in s.objects if o.type == "MESH"), key=lambda o: o.name)
    pos = []
    mask = []
    gates = []
    for ob in items:
        o = ob.evaluated_get(g)
        mask.append(len(o.data.vertices))
        if ob.get("slot"):
            gates.append([o.color[0], o.color[3]])
        if not len(o.data.vertices):
            continue
        mat = np.array(o.matrix_world)
        pos.append(co(o.data) @ mat[:3, :3].T + mat[:3, 3])
    return (
        np.concatenate(pos),
        mask,
        np.array(gates),
        int(s["CharacterRig"]["View"]),
        np.array(s.camera.matrix_world),
    )


def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    assert s.render.fps == 24 and s.view_settings.view_transform == "Standard"
    assert all(i.packed_file for i in bpy.data.images if i.source == "FILE")
    assert all(
        fc.driver.is_valid for o in s.objects if o.animation_data for fc in o.animation_data.drivers
    )
    return s


def render(s, name, mode, end):
    if "--geometry-only" in sys.argv:
        return
    s.render.filepath = str(cache / mode / (name + "_###.png"))
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.compression = 12
    s.render.film_transparent = True
    s.render.use_placeholder = False
    s.render.use_overwrite = False
    s.use_preview_range = False
    s.frame_start = 1
    s.frame_end = end
    s.frame_step = 1
    s.frame_set(1)
    bpy.ops.render.render(animation=True)
    assert all((cache / mode / f"{name}_{j:03d}.png").exists() for j in range(1, end + 1))


rows = []
for name, end in clips.items():
    s = read(P / "Animations" / (name + ".blend"))
    assert len(bpy.data.actions) == 1 and s.frame_end == end and s.frame_start == 1
    ref = [sample(s, f) for f in range(1, end + 1)]
    render(s, name, "src", end)
    s = read(P / "Amber_Base.blend")
    assert not bpy.data.actions
    a = attach_action(P / "Export" / (name + ".fbx"))
    assert (
        a.name == name
        and tuple(a.frame_range) == (1, end)
        and s.frame_end == end
        and s.frame_start == 1
        and s.render.fps == 24
    )
    for f, (points, mask, colors, v, cam) in enumerate(ref, 1):
        p, m, c, z, ca = sample(s, f)
        assert m == mask and v == z and np.max(np.abs(ca - cam)) < 1e-6, (name, f)
        distance = np.linalg.norm(p - points, axis=1)
        assert distance.max() < 2e-5 and abs(c - colors).max() < 1e-4, (
            name,
            f,
            distance.max(),
            abs(c - colors).max(),
        )
        rows.append(
            [
                name,
                f,
                v,
                len(p),
                sum(n > 0 for n in m),
                float(distance.max()),
                float(abs(c - colors).max()),
                s["CharacterRig"].pose.bones["Flash"].location.x,
            ]
        )
    print("SAME", name, end, max(q[-3] for q in rows), flush=True)
    render(s, name, "ret", end)
table = (
    (cache / "交付件逐帧.csv") if "--geometry-only" in sys.argv else (P / "Review/Checks/交付件逐帧.csv")
)
table.parent.mkdir(parents=True, exist_ok=True)
with table.open("w", encoding="utf-8-sig", newline="") as h:
    w = csv.writer(h)
    w.writerow(["动作", "帧", "视角", "顶点数", "可见面片", "最大顶点差BU", "遮挡系数差", "事件值"])
    w.writerows(rows)
print("PASS", len(rows))
