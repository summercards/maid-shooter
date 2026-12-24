"""Two passes of the same 240-key direct-light rig per view, using the registered first-frame idle rest poses."""

import csv
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))

out = Path(sys.argv[sys.argv.index("--") + 1])
out.mkdir(parents=True, exist_ok=True)
smoke = "smoke" in sys.argv
track = []
for v, clip, cx in [("L", "Left", 1052), ("B", "Back", 960), ("R", "Right", 908)]:
    bpy.ops.wm.open_mainfile(
        filepath=str(P / "Rosalia_Base.blend"), load_ui=False, use_scripts=False
    )
    s = bpy.context.scene
    s["CharacterRig"]["View"] = "LBR".index(v)
    s["CharacterRig"].update_tag()
    bpy.context.view_layer.update()
    r = s["CharacterRig"]
    s.frame_set(1)
    bpy.context.view_layer.update()
    pose = {b.name: b.matrix_basis.copy() for b in r.pose.bones}
    selector = r["View"]
    r.animation_data_clear()
    for b in r.pose.bones:
        b.matrix_basis = pose[b.name]
    r["View"] = selector
    r.update_tag()
    assert r["View"] == "LBR".index(v)
    for ob in list(s.objects):
        if ob.type == "LIGHT":
            ob.hide_render = True

    def lamp(n):
        d = bpy.data.lights.new("Audit · " + n, n)
        o = bpy.data.objects.new("Audit · " + n, d)
        s.collection.objects.link(o)
        d.use_shadow = False
        return o

    sun = lamp("SUN")
    point = lamp("POINT")
    point.data.shadow_soft_size = 0.09
    centre = Vector(((cx - 953.04) / 500, -0.04, 1.07))
    s.render.resolution_x = 650
    s.render.resolution_y = 680
    s.render.resolution_percentage = 100
    s.camera.location.x = centre.x
    s.camera.data.ortho_scale = 1.88
    s.render.film_transparent = False
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.quality = 96
    s.render.image_settings.compression = 12
    s.eevee.taa_render_samples = 4
    s.render.use_placeholder = False
    s.render.use_persistent_data = True
    s.render.use_overwrite = False
    s.frame_start = 1
    s.frame_end = 240
    s.frame_step = 1
    for f in range(1, 241):
        j = (f - 1) // 60
        u = (f - 1) % 60 / 59
        theta = math.pi * 2 * u
        warm = j in (0, 2)
        direct = j < 2
        rgb = (1.0, 0.74, 0.48) if warm else (0.48, 0.76, 1.0)
        direction = (
            Vector((1.65 * math.sin(theta), -1.0, 0.22 + 0.85 * math.sin(2 * theta)))
            if warm
            else Vector((0.8 * math.sin(2 * theta), -1.0, 1.55 * math.sin(theta)))
        )
        sun.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
        point.location = centre + Vector(
            (0.66 * math.sin(theta), -0.61, 0.54 * math.cos(theta))
        )
        for o, powr in [(sun, 4.25 if direct else 0), (point, 0 if direct else 19.0)]:
            o.data.energy = powr
            o.data.color = rgb
            for k in ["color", "energy"]:
                o.data.keyframe_insert(k, frame=f)
            for k in ["location", "rotation_euler"]:
                o.keyframe_insert(k, frame=f)
        track.append(
            [
                v,
                f,
                clip,
                1,
                s.view_settings.exposure,
                "SUN" if direct else "POINT",
                "暖" if warm else "冷",
                *rgb,
                *direction,
                *point.location,
                sun.data.energy,
                point.data.energy,
            ]
        )
    for mode, val in [("on", 0.95), ("off", 0.0)]:
        for m in ["M00_LeftBack", "M01_Right"]:
            t = bpy.data.materials[m].node_tree
            t.nodes["Rosalia · Normal"].inputs[0].default_value = val
            t.nodes["Ambient ink + direct light"].inputs[0].default_value = 0.48
            t.update_tag()
        s.frame_set(1)
        print(
            "LIGHT",
            v,
            mode,
            len(
                [
                    o
                    for o in s.objects
                    if o.type == "MESH"
                    and len(
                        o.evaluated_get(
                            bpy.context.evaluated_depsgraph_get()
                        ).data.vertices
                    )
                ]
            ),
            flush=True,
        )
        s.render.filepath = str(out / f"{v}_{mode}_###.jpg")
        if smoke:
            s.frame_set(16)
            s.render.filepath = str(out / f"{v}_{mode}_016.jpg")
            bpy.ops.render.render(write_still=True)
        else:
            bpy.ops.render.render(animation=True)
    if smoke:
        break
if not smoke:
    assert len(list(out.glob("*.jpg"))) == 1440
    with (P / "Review/Checks/同轨光照.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as h:
        w = csv.writer(h)
        w.writerow(
            [
                "视角",
                "灯轨帧",
                "待机",
                "定姿帧",
                "曝光",
                "光型",
                "色温",
                "R",
                "G",
                "B",
                "向光X",
                "向光Y",
                "向光Z",
                "点光X",
                "点光Y",
                "点光Z",
                "日光强度",
                "点光功率",
            ]
        )
        w.writerows(track)
    print("PASS", len(track))
