import bpy
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
v44=p/"live2d_reference_puppet_v044.blend"
assert v44.is_file()
if Path(bpy.data.filepath)!=v44:
    assert Path(bpy.data.filepath)==p/"live2d_reference_puppet_v043.blend", bpy.data.filepath
    if bpy.data.is_dirty:
        b=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v044")/"V043_切换前现场.blend"
        if not b.exists():
            assert bpy.ops.wm.save_as_mainfile(filepath=str(b),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
    def open_shot():
        bpy.ops.wm.open_mainfile(filepath=str(v44),load_ui=True)
        assert bpy.context.scene.name.startswith("03")
        bpy.context.scene.frame_set(1)
        return None
    bpy.app.timers.register(open_shot,first_interval=.25)
print("V044 右后到正背")
