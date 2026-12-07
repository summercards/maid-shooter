import bpy
from pathlib import Path
r=Path(r"I:/工作项目/女仆射击/live2d")
assert Path(bpy.data.filepath)==r/"live2d_reference_puppet_v037.blend"
target=r/"live2d_reference_puppet_v038.blend"
assert target.is_file()
if bpy.data.is_dirty:
    spare=r/"制作过程/live2d_reference_20261202/v038/V037_交付前现场.blend"
    if not spare.exists():
        assert bpy.ops.wm.save_as_mainfile(filepath=str(spare),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
def load():
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=True)
    return None
bpy.app.timers.register(load,first_interval=.26)
print("Opening V038")
