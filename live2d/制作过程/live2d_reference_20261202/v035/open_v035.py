import bpy
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
target=root/"live2d_reference_puppet_v035.blend"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v034.blend"
assert target.is_file()
def start():
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=True)
    return None
bpy.app.timers.register(start,first_interval=.27)
print("V035 scheduled")
