import bpy
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v046")/"V045_修改前现场.blend"
s=bpy.context.scene
assert bpy.data.filepath.endswith("v045.blend") and s.name.endswith("（V045）")
assert not p.exists()
dirty=bpy.data.is_dirty
assert bpy.ops.wm.save_as_mainfile(filepath=str(p),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
print("V045 snapshot",s.frame_current,"unsaved changes",dirty)
