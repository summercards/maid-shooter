import bpy
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v033"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v032.blend",bpy.data.filepath
assert (out/"交付前现场.live.blend").is_file()
assert bpy.context.mode=="OBJECT"
target=root/"live2d_reference_puppet_v033.blend"
def open_new():
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=True)
    return None
bpy.app.timers.register(open_new,first_interval=.3)
print("V033 scheduled for opening")
