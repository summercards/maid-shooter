import bpy
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v036.blend"
out=root/"制作过程/live2d_reference_20261202/v037"
out.mkdir(exist_ok=True)
p=out/"V036_优化前现场.blend"
if not p.exists():
    assert bpy.ops.wm.save_as_mainfile(filepath=str(p),relative_remap=False,copy=True,compress=True)=={"FINISHED"}
print(bpy.context.scene.name)
