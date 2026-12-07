import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
work=root/"制作过程/live2d_reference_20261202/v035"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v034.blend",bpy.data.filepath
mb=work/"V034_交付前现场.blend"
if not mb.is_file():
    assert bpy.ops.wm.save_as_mainfile(filepath=str(mb),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
print(json.dumps({"current":bpy.data.filepath,"frame":bpy.context.scene.frame_current,"dirty":bpy.data.is_dirty},ensure_ascii=True))
