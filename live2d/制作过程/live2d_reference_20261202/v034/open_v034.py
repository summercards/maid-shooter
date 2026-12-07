import bpy,hashlib,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
work=root/"制作过程/live2d_reference_20261202/v034"
base=root/"live2d_reference_puppet_v033.blend"
dest=root/"live2d_reference_puppet_v034.blend"
assert Path(bpy.data.filepath)==base,bpy.data.filepath
assert dest.is_file()
if bpy.data.is_dirty:
    safe=work/"V033_切换前现场.blend"
    if not safe.is_file():
        assert bpy.ops.wm.save_as_mainfile(filepath=str(safe),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
def run():
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=True)
    return None
bpy.app.timers.register(run,first_interval=.3)
print("Opening V034 in Blender")
