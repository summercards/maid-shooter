import bpy, json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
out=p/"制作过程/live2d_reference_20261202/v024"
assert Path(bpy.data.filepath)==p/"live2d_reference_puppet_v024.blend", bpy.data.filepath
s=bpy.context.scene
assert s.frame_current==1
assert (s.frame_start,s.frame_end)==(1,12)
rig=next(o for o in s.objects if o.type=="ARMATURE")
obj={o.get("layer_id"):o for o in s.objects if o.type=="MESH"}
assert all(not obj[k].hide_get() and not obj[k].hide_render and obj[k].modifiers[0].object==rig
           for k in ("skirt_lace","skirt_lace_back","torso"))
act=rig.animation_data.action
bust=rig.pose.bones["bust"]
assert act.fcurves.find(bust.path_from_id("location"),index=1).evaluate(10.7)>.028
assert bpy.data.images["live2d_reference_atlas_v023.png"].packed_file
data={"frame":s.frame_current,"mode":bpy.context.mode,"version":Path(bpy.data.filepath).name,
     "atlas":"live2d_reference_atlas_v023.png","front_depth":obj["skirt_lace"].location.z,"rear_depth":obj["skirt_lace_back"].location.z}
(out/"open_verified_v024.json").write_text(json.dumps(data,indent=2),"utf8")
print(json.dumps(data))

