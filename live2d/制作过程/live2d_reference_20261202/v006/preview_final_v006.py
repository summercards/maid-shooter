import bpy
import json
from pathlib import Path

scene = bpy.context.scene
rig, = [obj for obj in scene.objects if obj.type == "ARMATURE"]
assert Path(bpy.data.filepath).name == "live2d_reference_puppet_v006.blend"
assert scene.name == "Live2D｜背面开枪循环 v006"
assert rig.animation_data.action.name == scene["开枪动作"]
assert rig.pose.bones.get("bust")
assert scene["layer_manifest_sha256"] == "9a7eedf71087f518a3f25dc93fb03865a96380c0db3893d9bc9796a50a091631"
assert scene["待机动作对象"] and scene["高抬动作对象"]
rig.animation_data.action = scene["高抬动作对象"]
scene.frame_end = 49
scene.frame_set(21)
print(json.dumps({"file": Path(bpy.data.filepath).name, "action": rig.animation_data.action.name, "frame": scene.frame_current, "bones": len(rig.data.bones)}, ensure_ascii=True))

