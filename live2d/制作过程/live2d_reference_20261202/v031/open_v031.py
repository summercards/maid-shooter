import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
old=p/"live2d_reference_puppet_v030.blend"
target=p/"live2d_reference_puppet_v031.blend"
out=p/"制作过程/live2d_reference_20261202/v031"
assert Path(bpy.data.filepath) in (old,target)
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        plan=out/"v030_切换前现场.blend"
        assert not plan.exists()
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(plan),copy=True,relative_remap=False,compress=True)
    def switch():
        bpy.ops.wm.open_mainfile(filepath=str(target))
        return None
    bpy.app.timers.register(switch,first_interval=.35)
print(json.dumps({"opening":target.name}))

