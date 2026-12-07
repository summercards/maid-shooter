import bpy
from pathlib import Path
r=Path(r"I:/工作项目/女仆射击/live2d")
assert Path(bpy.data.filepath)==r/"live2d_reference_puppet_v038.blend"
d=r/"live2d_reference_puppet_v039.blend"
assert d.is_file()
if bpy.data.is_dirty:
    backup=r/"制作过程/live2d_reference_20261202/v039/V038_交付前现场.blend"
    if not backup.exists():
        assert bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
def load_pose():
    bpy.ops.wm.open_mainfile(filepath=str(d),load_ui=True)
    return None
bpy.app.timers.register(load_pose,first_interval=.25)
print("Opening V039")
