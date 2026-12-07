from pathlib import Path
import bpy

root=Path(r"I:/工作项目/女仆射击/live2d")
v045=root/"live2d_reference_puppet_v045.blend"
assert v045.is_file()
assert Path(bpy.data.filepath).name in ("live2d_reference_puppet_v044.blend",v045.name)
if Path(bpy.data.filepath)!=v045:
    if bpy.data.is_dirty:
        backup=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v045")/"V044_切换前_有未保存编辑.blend"
        if not backup.exists():
            bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)
    def open_v045():
        bpy.ops.wm.open_mainfile(filepath=str(v045),load_ui=True)
        s=bpy.context.scene
        assert s.name.endswith("（V045）")
        s.frame_set(192)
        return None
    bpy.app.timers.register(open_v045,first_interval=.25)
print("V045")
