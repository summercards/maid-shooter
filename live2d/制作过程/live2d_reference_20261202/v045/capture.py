import bpy
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v045")/"V044_细调前现场.blend"
s=bpy.context.scene
assert s.name.startswith("03") and Path(bpy.data.filepath).name.endswith("v044.blend"), (bpy.data.filepath,s.name)
assert not p.exists()
dirty=bpy.data.is_dirty
assert bpy.ops.wm.save_as_mainfile(filepath=str(p),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
print("V044 snapshot",s.frame_current,"unsaved changes",dirty)
