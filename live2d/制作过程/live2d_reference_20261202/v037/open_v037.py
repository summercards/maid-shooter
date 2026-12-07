import bpy
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v037"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v036.blend"
target=root/"live2d_reference_puppet_v037.blend"
assert target.is_file()
backup=out/"V036_交付前现场.blend"
if bpy.data.is_dirty and not backup.exists():
    assert bpy.ops.wm.save_as_mainfile(filepath=str(backup),compress=True,relative_remap=False,copy=True)=={"FINISHED"}
def load_idle():
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=True)
    return None
bpy.app.timers.register(load_idle,first_interval=.23)
print("Opening V037 idle")
