"""Build one original local Action per linked override. No data is written to the library."""

import bpy, sys, math, json
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from motion import clips, prepare, angle

db = bpy.data


def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    s.name = name
    dest = P / "Animations" / (name + ".blend")
    with db.libraries.load(str(P / "Amber_Base.blend"), link=True, relative=False) as (src, out):
        out.collections = ["Amber_Character", "Amber_Review"]
    link, study = out.collections
    s.collection.children.link(link)
    s.collection.children.link(study)
    bpy.context.view_layer.update()
    ch = link.override_hierarchy_create(s, bpy.context.view_layer, do_fully_editable=True)
    if link in list(s.collection.children):
        s.collection.children.unlink(link)
    r = next(x for x in ch.all_objects if x.type == "ARMATURE")
    s["CharacterRig"] = r
    s.camera = next(x for x in study.all_objects if x.type == "CAMERA")
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x = 1672
    s.render.resolution_y = 941
    s.render.resolution_percentage = 100
    s.render.fps = 24
    s.render.fps_base = 1.0
    s.render.filter_size = 0.67
    s.eevee.taa_render_samples = 8
    s.eevee.taa_samples = 12
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.compression = 18
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 1
    s.render.filepath = "//../Review/Renders/" + name + "/"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.world = db.worlds.new("Studio")
    s.world.color = (0.055, 0.061, 0.078)
    s.frame_start = 1
    s.frame_end = clips[name]
    s.sync_mode = "FRAME_DROP"
    action = db.actions.new(name)
    r.animation_data_create()
    r.animation_data.action = action
    poses, markers = prepare(name)
    assert poses
    v = angle(name)
    for f in (1, clips[name]):
        r["View"] = (
            1
            if (name == "Turn_Left_Back" and f == 55) or (name == "Turn_Back_Right" and f == 1)
            else "LBR".index(v)
        )
        r.keyframe_insert(data_path='["View"]', frame=f, group="Angle")
    if name.startswith("Turn"):
        if v == "R":
            r["View"] = 2
            r.keyframe_insert(data_path='["View"]', frame=2, group="Angle")
    for bone, track in poses.items():
        pb = r.pose.bones[bone]
        for i in range(3):
            if not any(abs(q[i]) > 1.0e-9 for q in track.values()):
                continue
            for f, q in sorted(track.items()):
                if i == 2:
                    pb.rotation_euler.z = q[i]
                    pb.keyframe_insert("rotation_euler", index=2, frame=f, group=bone)
                else:
                    pb.location[i] = q[i]
                    pb.keyframe_insert("location", index=i, frame=f, group=bone)
    curves = action.layers[0].strips[0].channelbags[0].fcurves
    for curve in curves:
        for p in curve.keyframe_points:
            p.interpolation = (
                "CONSTANT" if curve.data_path == '["View"]' or "Flash" in curve.data_path else "BEZIER"
            )
            p.handle_left_type = p.handle_right_type = "AUTO_CLAMPED"
        curve.update()
    for f, n in markers:
        s.timeline_markers.new(n, frame=f)
    s["Timing"] = "24 fps • 1–" + str(clips[name])
    s["Revision"] = "Amber / 02 • R03"
    s["Mode"] = "LOOP" if name.startswith(("Idle", "Fire")) else "ONCE"
    if name.startswith("Fire"):
        s["FX"] = "Flash • F03 / F04"
        action["fx_frames"] = [3, 4]
    s.frame_set(1)
    bpy.context.view_layer.update()
    r.select_set(True)
    bpy.context.view_layer.objects.active = r
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 9
            space.overlay.show_overlays = False
            space.shading.type = "MATERIAL"
            space.shading.studiolight_background_alpha = 0
        if area.type == "PROPERTIES":
            area.spaces.active.context = "OBJECT"
    assert len(db.libraries) == 1 and list(action.frame_range) == [1, clips[name]]
    db.libraries[0].filepath = "//../Amber_Base.blend"
    print(
        "LOCAL",
        name,
        r.name,
        len(curves),
        len(list(ch.all_objects)),
        db.libraries[0].filepath,
        flush=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)


for n in sys.argv[sys.argv.index("--") + 1 :] or clips:
    build(n)
