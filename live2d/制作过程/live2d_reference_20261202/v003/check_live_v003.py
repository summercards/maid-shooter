import bpy
import json

scene = bpy.context.scene
assert scene.name == "Live2D｜双脚支撑待机 v003", scene.name
assert scene["layer_manifest_sha256"] == "b386ebb57a3f08ac81d5bd7b06fc43088c474a8e278eadef27890dd92640fdf4"
rig, = [o for o in scene.objects if o.type == "ARMATURE"]
assert len(rig.data.bones) == 38
assert "bust" in rig.pose.bones
assert all(rig.pose.bones[f"calf_{s}"].constraints[0].subtarget == f"foot_{s}" for s in ("left","right"))
print(json.dumps({"scene": scene.name, "frame":scene.frame_current,"end":scene.frame_end,"action":rig.animation_data.action.name},ensure_ascii=True))

