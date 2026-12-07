import bpy, json
from pathlib import Path
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v036.blend"
assert bpy.context.scene.frame_end==96
assert bpy.context.scene.frame_current==1
scenes=[]
for scene in bpy.data.scenes:
    rig=next(o for o in scene.objects if o.type=="ARMATURE")
    scenes.append([scene.name,scene.frame_start,scene.frame_end,rig.animation_data.action.name])
assert len(scenes)==2
print(json.dumps({"loaded":bpy.data.filepath,"current_scene":bpy.context.scene.name,"frame":bpy.context.scene.frame_current,"scenes":scenes},ensure_ascii=True))
