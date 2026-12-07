import bpy,json
from pathlib import Path
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v039.blend"
scene=bpy.context.scene
arm=next(o for o in scene.objects if o.type=="ARMATURE")
assert scene.frame_end==37 and arm.pose.bones.get("idle_rear_hip_lift")
assert all(not next(c for c in arm.pose.bones[f"calf_{side}"].constraints if c.type=="IK").use_stretch for side in ("left","right"))
print(json.dumps({"path":bpy.data.filepath,"frame":scene.frame_current,"scene":scene.name},ensure_ascii=True))
