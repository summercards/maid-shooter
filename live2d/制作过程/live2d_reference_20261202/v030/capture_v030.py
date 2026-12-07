import bpy, json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
p=Path(r"I:/工作项目/女仆射击/live2d")
out=p/"制作过程/live2d_reference_20261202/v030"
assert Path(bpy.data.filepath)==p/"live2d_reference_puppet_v029.blend",bpy.data.filepath
s=bpy.context.scene
save=out/"v029_更换头发前母版.blend"
assert not save.exists()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(save),copy=True,relative_remap=False,compress=True)
print(json.dumps({"frame":s.frame_current,"mode":bpy.context.mode,"areas":[[a.type,a.width] for a in bpy.context.window_manager.windows[0].screen.areas]}))

