import bpy
from pathlib import Path
r=Path(r"I:/工作项目/女仆射击/live2d")
assert Path(bpy.data.filepath)==r/"live2d_reference_puppet_v041.blend"
d=r/"live2d_reference_puppet_v042.blend"
assert d.is_file()
if bpy.data.is_dirty:
    p=r/"制作过程/live2d_reference_20261202/v042/V041_切换前现场.blend"
    if not p.exists():
        assert bpy.ops.wm.save_as_mainfile(filepath=str(p),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
def start():
    bpy.ops.wm.open_mainfile(filepath=str(d),load_ui=True)
    bpy.context.scene.frame_set(11)
    return None
bpy.app.timers.register(start,first_interval=.25)
print("Opening V042")
