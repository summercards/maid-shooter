import bpy,json
from pathlib import Path
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v037.blend"
scene=bpy.context.scene
assert (scene.frame_current,scene.frame_start,scene.frame_end)==(1,1,37)
rig=next(o for o in scene.objects if o.type=="ARMATURE")
assert rig.animation_data.action.name.startswith("待机｜参考")
assert any(s.name.startswith("01｜射击") and s.frame_end==12 for s in bpy.data.scenes)
print(json.dumps({"file":bpy.data.filepath,"scene":scene.name,"range":[scene.frame_start,scene.frame_end],"frame":scene.frame_current},ensure_ascii=True))
