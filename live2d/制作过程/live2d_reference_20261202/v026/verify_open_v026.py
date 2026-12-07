import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
t=p/"live2d_reference_puppet_v026.blend"
assert Path(bpy.data.filepath)==t,bpy.data.filepath
s=bpy.context.scene
assert s.frame_current==6 and (s.frame_start,s.frame_end)==(1,12)
rig=next(o for o in s.objects if o.type=="ARMATURE")
parts={o.get("layer_id"):o for o in s.objects if o.type=="MESH"}
assert all(not parts[k].hide_get() and not parts[k].hide_render for k in ("skirt_lace","skirt_lace_back"))
c=rig.pose.bones["lace_back_join_fold"]
assert c.location.length>.60
assert "lace_back_join_fold" in parts["skirt_lace_back"].vertex_groups
assert "lace_back_join_fold" not in parts["skirt_lace"].vertex_groups
print(json.dumps({"file":t.name,"frame":6,"mode":bpy.context.mode,"rear_seam_bone_offset":c.location.length}))

