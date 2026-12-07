import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v025"
source=root/"live2d_reference_puppet_v024.blend"
target=root/"live2d_reference_puppet_v025.blend"
assert Path(bpy.data.filepath) in (source,target)
assert (out/"native_qa_v025.json").is_file() and (out/"render_qa_v025.json").is_file()
if Path(bpy.data.filepath)==source:
    if bpy.data.is_dirty:
        recent=out/"v024_切换前现场.blend"
        assert not recent.exists()
        bpy.ops.wm.save_as_mainfile(filepath=str(recent),copy=True,relative_remap=False,compress=True)
    def open_v025():
        bpy.ops.wm.open_mainfile(filepath=str(target))
        return None
    bpy.app.timers.register(open_v025,first_interval=.45)
print(json.dumps({"opening":target.name}))

