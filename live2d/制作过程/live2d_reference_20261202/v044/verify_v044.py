import bpy
import hashlib
import json
from pathlib import Path
from mathutils import Vector

p = Path(__file__).resolve().parent
window = bpy.context.window
data = {}

def bind_state(arm):
    anim = arm.animation_data
    bag = anim.action.layers[0].strips[0].channelbag(anim.action_slot)
    return sorted(
        (c.data_path, c.array_index, c.extrapolation,
         tuple((tuple(k.co), tuple(k.handle_left), tuple(k.handle_right),
                k.interpolation, k.handle_left_type, k.handle_right_type)
               for k in c.keyframe_points),
         tuple((m.type, getattr(m, "mode_before", None), getattr(m, "mode_after", None))
               for m in c.modifiers))
        for c in bag.fcurves
    )

def object_rank(scene):
    return {o.get("layer_id"):o for o in scene.objects if o.type == "MESH" and not o.hide_render}

def scene_signature(scene):
    window.scene = scene
    objects = object_rank(scene)
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    visible = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        visible.append({
            k: [tuple(e.matrix_world @ v.co) for v in e.data.vertices]
            for k, ob in objects.items()
            for e in [ob.evaluated_get(dg)]
        })
    return {
        "range": (scene.frame_start, scene.frame_end),
        "animation": bind_state(rig),
        "visible_poses": visible,
    }

def textures():
    return {i.name:hashlib.sha256(i.packed_file.data).hexdigest()
            for i in bpy.data.images if i.packed_file}
def original_scenes():
    return {s.name:scene_signature(s) for s in bpy.data.scenes if not s.name.startswith("03")}

shot = bpy.context.scene
assert shot.name.startswith("03")
assert (shot.frame_start, shot.frame_end, shot.render.fps, shot.render.fps_base) == (1,228,24,1)
cam = shot.camera
roles = object_rank(shot)
shot_rig = next(o for o in shot.objects if o.type == "ARMATURE" and not o.name.startswith("转视角"))
idle = next(s for s in bpy.data.scenes if s.frame_end == 37)
assert bind_state(shot_rig) == bind_state(next(o for o in idle.objects if o.type == "ARMATURE"))
shot.frame_set(1)
ranges = [tuple(cam.location), tuple(cam.rotation_euler), cam.data.ortho_scale]
depth_clearance = {}
for i in range(1, 228*4+1):
    frame, sub = divmod(i+3, 4)
    shot.frame_set(frame, subframe=sub/4)
    assert tuple(cam.location)[1:] == ranges[0][1:] and tuple(cam.rotation_euler) == ranges[1]
    assert cam.data.ortho_scale == ranges[2]
    for closer, further in (("arm_near","head_occlusion_collar"),
                            ("head_occlusion_collar","head_v032_bow"),
                            ("hand_near","arm_near"),("hand_far","gun"),
                            ("skirt_front","skirt_lace"),("skirt_lace_back","skirt_back")):
        z = roles[closer].matrix_world.translation.z - roles[further].matrix_world.translation.z
        depth_clearance[(closer,further)] = min(z,depth_clearance.get((closer,further),z))
        assert z > 0.002, (closer, further, frame, z)
assert len(roles) == 27 and all(len(ob.modifiers) >= 2 for ob in roles.values())
next_state = original_scenes()
next_textures = textures()

bpy.ops.wm.open_mainfile(filepath=str(p/"V043_转视角前现场.blend"), load_ui=False)
window = bpy.context.window
prev_state = original_scenes()
assert prev_state == next_state
assert textures() == next_textures

report={
    "frame_count":228,
    "arrival":192,
    "camera_changes_x_only":True,
    "minimum_depth_clearance":{" / ".join(pair):v for pair,v in depth_clearance.items()},
    "original_scenes_same":{k:v["range"] for k,v in next_state.items()},
    "packed_textures_same":len(next_textures),
    "idle_action_same":True,
}
(p/"V044_源场景和图层验收.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf-8")
print(json.dumps(report, ensure_ascii=True))
