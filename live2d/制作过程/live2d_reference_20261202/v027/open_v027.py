import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
work=root/"制作过程/live2d_reference_20261202/v027"
old=root/"live2d_reference_puppet_v026.blend"
new=root/"live2d_reference_puppet_v027.blend"
assert Path(bpy.data.filepath) in (old,new),bpy.data.filepath
assert json.loads((work/"render_v027_QA.json").read_text())["seam_hole_pixels"]==0
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        save=work/"v026_切换前现场.blend"
        assert not save.exists()
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(save),copy=True,relative_remap=False,compress=True)
    def take():
        bpy.ops.wm.open_mainfile(filepath=str(new))
        return None
    bpy.app.timers.register(take,first_interval=.5)
print(json.dumps({"opening":new.name}))

