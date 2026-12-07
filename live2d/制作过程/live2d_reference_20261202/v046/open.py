from pathlib import Path
import bpy

root=Path(r"I:/工作项目/女仆射击/live2d")
v046=root/"live2d_reference_puppet_v046.blend"
assert v046.is_file()
assert Path(bpy.data.filepath).name in ("live2d_reference_puppet_v045.blend",v046.name)
if Path(bpy.data.filepath)!=v046:
    if bpy.data.is_dirty:
        backup=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v046")/"V045_切换前_有未保存编辑.blend"
        if not backup.exists():
            bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)
    def open_v046():
        bpy.ops.wm.open_mainfile(filepath=str(v046),load_ui=True)
        s=bpy.context.scene
        assert s.name.endswith("（V046）")
        s.frame_set(192)
        return None
    bpy.app.timers.register(open_v046,first_interval=.25)
print("V046")

