import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
d=p/"制作过程/live2d_reference_20261202/v026"
old=p/"live2d_reference_puppet_v025.blend"
new=p/"live2d_reference_puppet_v026.blend"
assert Path(bpy.data.filepath) in (old,new)
assert json.loads((d/"render_v026_QA.json").read_text())["remaining_gap_samples"]==0
assert json.loads((d/"native_v026_QA.json").read_text())["rear_flip_count"]==0
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        copy=d/"v025_切换前现场.blend"
        assert not copy.exists()
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(copy),copy=True,relative_remap=False,compress=True)
    def switch():
        bpy.ops.wm.open_mainfile(filepath=str(new))
        return None
    bpy.app.timers.register(switch,first_interval=.5)
print(json.dumps({"opening":new.name}))

