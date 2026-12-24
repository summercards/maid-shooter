"""Export authored actions, reopen an isolated copy of the final master, attach FBXs and measure every frame."""

import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from attach_action import attach_action
from export_action import export_action

STEPS = {
    "Idle_Left": 37,
    "Idle_Back": 37,
    "Idle_Right": 37,
    "Fire_Left": 12,
    "Fire_Back": 12,
    "Fire_Right": 12,
    "Turn_Left_Back": 55,
    "Turn_Back_Right": 55,
    "Settle_Left": 35,
    "Settle_Right": 35,
}
cache = Path(sys.argv[sys.argv.index("--") + 1])
cache.mkdir(exist_ok=True, parents=True)


def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    r = s["CharacterRig"]
    assert s.render.fps == 24
    return s, r


def sample(s, r, f):
    s.frame_set(f)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    objs = sorted(
        (o for o in s.objects if o.type == "MESH" and o.parent == r),
        key=lambda o: o.name,
    )
    geos = []
    counts = []
    keys = []
    for o in objs:
        e = o.evaluated_get(dg)
        n = len(e.data.vertices)
        counts.append(n)
        if not n:
            continue
        p = np.empty(n * 3, "f")
        e.data.vertices.foreach_get("co", p)
        m = np.array(e.matrix_world)
        geos.append(p.reshape(n, 3) @ m[:3, :3].T + m[:3, 3])
        if e.data.shape_keys:
            keys.extend(b.value for b in e.data.shape_keys.key_blocks[1:])
    mats = np.array([b.matrix for b in r.evaluated_get(dg).pose.bones])
    return (
        np.concatenate(geos),
        counts,
        int(r["View"]),
        mats,
        np.array(keys),
        [o.name for o in objs],
    )


def render(s, kind, name):
    if "--geometry-only" in sys.argv:
        return
    path = cache / kind
    path.mkdir(exist_ok=True)
    s.render.resolution_x = 1672
    s.render.resolution_y = 941
    s.render.resolution_percentage = 60
    s.eevee.taa_render_samples = 4
    s.render.use_persistent_data = True
    s.render.image_settings.media_type = "IMAGE"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.compression = 75
    s.render.film_transparent = True
    s.render.filepath = str(path / f"{name}_###.png")
    s.render.use_overwrite = True
    s.use_preview_range = False
    s.frame_step = 1
    bpy.ops.render.render(animation=True)


def prepare_source(name):
    dst = P / "Animations" / f"{name}.blend"
    if "--keep-clips" not in sys.argv:
        shutil.copyfile(P.parent / "Animations" / f"{name}.blend", dst)
    s, r = read(dst)
    libs = list(bpy.data.libraries)
    assert len(libs) == 1 and libs[0].filepath.startswith("//")
    if (
        Path(bpy.path.abspath(libs[0].filepath)).resolve()
        != (P / "Rosalia_Base.blend").resolve()
    ):
        libs[0].filepath = "//../Rosalia_Base.blend"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(dst), compress=True, relative_remap=False
        )
        s, r = read(dst)
    assert [
        Path(bpy.path.abspath(l.filepath)).resolve() for l in bpy.data.libraries
    ] == [(P / "Rosalia_Base.blend").resolve()]
    assert not r.data.library is None or r.data.override_library
    assert tuple(r.animation_data.action.frame_range) == (1, STEPS[name])
    return s, r


mirror = cache / "relocated"
mirror.mkdir(exist_ok=True)
shutil.copyfile(P / "Rosalia_Base.blend", mirror / "Rosalia_Base.blend")
names = [
    v for v in sys.argv[sys.argv.index("--") + 2 :] if not v.startswith("--")
] or list(STEPS)
for name in names:
    count = STEPS[name]
    s, r = prepare_source(name)
    assert (
        r.animation_data.action.name == name
        and len([a for a in bpy.data.actions if not a.library]) == 1
    )
    (P / "Export").mkdir(exist_ok=True)
    if "--render-only" not in sys.argv:
        export_action(P / "Export" / f"{name}.fbx")
    if "--export-only" in sys.argv:
        continue
    refs = [sample(s, r, f) for f in range(1, count + 1)]
    # Geometry is measured in source/native resolution. Rendering uses the same optical settings on both sides.
    render(s, "src", name)
    s, r = read(mirror / "Rosalia_Base.blend")
    assert (
        not bpy.data.actions
        and not bpy.data.libraries
        and all(i.packed_file for i in bpy.data.images if i.source == "FILE")
    )
    restored = attach_action(P / "Export" / f"{name}.fbx")
    assert tuple(restored.frame_range) == (1, count) and len(bpy.data.actions) == 1
    rows = []
    cover = []
    objnames = refs[0][5]
    events = []
    for f in range(1, count + 1):
        p, c, v, b, k, n = sample(s, r, f)
        rp, rc, rv, rb, rk, rn = refs[f - 1]
        assert n == rn and v == rv and c == rc, (
            name,
            f,
            v,
            rv,
            [(i, x, y) for i, x, y in zip(n, c, rc) if x != y],
        )
        e = float(np.linalg.norm(p - rp, axis=1).max())
        d = float(np.abs(b - rb).max())
        key = float(np.abs(k - rk).max()) if len(k) else 0.0
        assert max(e, d) < 2e-5 and key < 3e-5, (name, f, e, d, key)
        flash = float(r.pose.bones["FX.Flash"].location.y)
        case = float(r.pose.bones["FX.Case"].location.y)
        rows.append(
            (name, f, v, sum(bool(x) for x in c), len(p), e, d, key, flash, case)
        )
        cover.append([int(x > 0) for x in c])
    (P / "Review/Checks" / f"{name}.json").write_text(
        json.dumps(
            dict(
                columns=[
                    "clip",
                    "frame",
                    "view",
                    "visible_parts",
                    "vertices",
                    "max_vertex_error_BU",
                    "max_pose_matrix_error",
                    "max_shape_error",
                    "flash",
                    "case",
                ],
                values=rows,
                objects=objnames,
                coverage=cover,
            ),
            separators=(",", ":"),
        )
    )
    print("ROUNDTRIP", name, count, max(x[5] for x in rows), flush=True)
    render(s, "ret", name)
