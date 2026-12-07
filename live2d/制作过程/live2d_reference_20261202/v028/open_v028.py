import bpy,json,hashlib
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v028"
old=root/"live2d_reference_puppet_v027.blend"
new=root/"live2d_reference_puppet_v028.blend"
assert Path(bpy.data.filepath) in (old,new),bpy.data.filepath
assert json.loads((out/"native_v028_QA.json").read_text())["only_layer_uv_changed"]=="skirt_lace_back_join"
assert json.loads((out/"render_v028_QA.json").read_text())["gap_pixels"]==0
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        copy=out/"v027_切换前现场.blend"
        assert not copy.exists()
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(copy),copy=True,relative_remap=False,compress=True)
    def change():
        bpy.ops.wm.open_mainfile(filepath=str(new))
        return None
    bpy.app.timers.register(change,first_interval=.5)
print(json.dumps({"opening":new.name}))

