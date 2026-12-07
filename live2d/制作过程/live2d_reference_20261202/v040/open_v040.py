import bpy
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
assert Path(bpy.data.filepath).name in ("live2d_reference_puppet_v039.blend","live2d_reference_puppet_v037.blend")
out=root/"制作过程/live2d_reference_20261202/v040"
target=root/"live2d_reference_puppet_v040.blend"
assert target.is_file()
if bpy.data.is_dirty:
    p=out/"切换前现场.blend"
    if not p.exists():
        assert bpy.ops.wm.save_as_mainfile(filepath=str(p),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
def open_v040():
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=True)
    bpy.context.scene.frame_set(28)
    return None
bpy.app.timers.register(open_v040,first_interval=.25)
print("Opening V040")
