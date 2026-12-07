import bpy
from pathlib import Path
import json

scene=bpy.context.scene
assert scene.name=="Live2D｜背面开枪循环 v004",scene.name
assert len(bpy.data.scenes)==1
assert Path(bpy.data.filepath).name=="puppet_candidate.blend",bpy.data.filepath
assert scene["layer_manifest_sha256"]=="6c00487ef9bdf7a56511ced0bb25185e2d1812ababcdc99836c32b03172e2292"
rig, = [obj for obj in scene.objects if obj.type=='ARMATURE']
assert rig.animation_data.action.name==scene["开枪动作"]
assert bpy.data.actions.get(scene["待机动作"]) is not None
for sprite in scene.objects:
    if "flash_key" in sprite:
        sprite.location.x=12.87
scene.frame_set(1)
scene.blendermcp_server_running=False
bpy.context.preferences.filepaths.save_version=0
target=Path(r"I:/工作项目/shellstrom2/ShellStorm2/art_source/characters/live2d_reference_study/live2d_reference_puppet_v004.blend")
assert not target.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,check_existing=False)
scene.blendermcp_server_running=True
print(json.dumps({"saved":str(target),"scene":scene.name,"active_action":rig.animation_data.action.name,
                  "idle_action":scene["待机动作"],"file_exists":target.is_file()},ensure_ascii=True))

