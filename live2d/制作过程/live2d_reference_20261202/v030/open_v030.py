import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
w=root/"制作过程/live2d_reference_20261202/v030"
old=root/"live2d_reference_puppet_v029.blend"
new=root/"live2d_reference_puppet_v030.blend"
assert Path(bpy.data.filepath) in (old,new),bpy.data.filepath
assert json.loads((w/"native_v030_QA.json").read_text())["motion_same"]
assert json.loads((w/"render_v030_QA.json").read_text())["new_tile_clear_of_old_footprints"]
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        copy=w/"v029_切换前现场.blend"
        assert not copy.exists()
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(copy),copy=True,relative_remap=False,compress=True)
    def open_v030():
        bpy.ops.wm.open_mainfile(filepath=str(new))
        return None
    bpy.app.timers.register(open_v030,first_interval=.45)
print(json.dumps({"opening":new.name}))

