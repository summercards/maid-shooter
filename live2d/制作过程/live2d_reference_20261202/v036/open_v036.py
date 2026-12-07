import bpy
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v036"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v035.blend",bpy.data.filepath
target=root/"live2d_reference_puppet_v036.blend"
assert target.is_file()
if bpy.data.is_dirty:
    backup=out/"V035_交付前现场.blend"
    if not backup.exists():
        assert bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
def open_idle():
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=True)
    return None
bpy.app.timers.register(open_idle,first_interval=.25)
print("Opening idle scene in V036")
