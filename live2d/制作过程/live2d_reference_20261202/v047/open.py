from pathlib import Path
import bpy

root=Path(r"I:/工作项目/女仆射击/live2d")
v047=root/"live2d_reference_puppet_v047.blend"
assert v047.is_file()
assert Path(bpy.data.filepath).name in ("live2d_reference_puppet_v046.blend",v047.name)
if Path(bpy.data.filepath)!=v047:
    if bpy.data.is_dirty:
        backup=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v047")/"V046_切换前_有未保存编辑.blend"
        if not backup.exists():
            bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)
    def open_v047():
        bpy.ops.wm.open_mainfile(filepath=str(v047),load_ui=True)
        s=bpy.context.scene
        assert s.name.endswith("（V047）")
        s.frame_set(192)
        return None
    bpy.app.timers.register(open_v047,first_interval=.25)
print("V047")


