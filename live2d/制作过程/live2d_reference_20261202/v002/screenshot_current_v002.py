import bpy
from pathlib import Path
import json

scene = bpy.context.scene
assert scene.name == "Live2D｜整片蒙皮 v002"

assert scene["layer_manifest_sha256"] == "85b7ddc07781aaff95910cde2eb5fea0db9b001fdd161d94d46500f5bd256dac"
meshes = [ob for ob in scene.objects if "layer_id" in ob]
assert len(meshes) == 26 and sum(len(obj.data.vertices) for obj in meshes) == 941
area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(area=area):
    bpy.ops.screen.screenshot_area(filepath=r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v002/blender_viewport_v002.png")
print(json.dumps({"scene": scene.name, "frame": scene.frame_current, "objects":len(scene.objects),
                  "open_scenes": [s.name for s in bpy.data.scenes]}, ensure_ascii=True))


