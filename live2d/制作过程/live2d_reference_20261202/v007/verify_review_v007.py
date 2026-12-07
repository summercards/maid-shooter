from pathlib import Path
import bpy,json
scene=bpy.context.scene
rig, = [o for o in scene.objects if o.type=="ARMATURE"]
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v007.blend"
assert scene.name=="Live2D｜背面射击循环 v007"
assert scene["layer_manifest_sha256"]=="af5eaa01578701740423f97519836d382d33281601fe907ebbe42622de98a5f1"
assert scene.frame_current==1 and scene.frame_end==12 and rig.pose.bones.get("skirt_gap_tab")
assert len(rig.data.bones)==47
assert rig.animation_data.action.name==scene["开枪动作"]
assert len([o for o in scene.objects if "layer_id" in o])==27
print(json.dumps({"file":Path(bpy.data.filepath).name,"frame":scene.frame_current,"range":[scene.frame_start,scene.frame_end],"action":rig.animation_data.action.name},ensure_ascii=True))
