import bpy, json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v024"
old=root/"live2d_reference_puppet_v023.blend"
new=root/"live2d_reference_puppet_v024.blend"
assert Path(bpy.data.filepath) in (old,new),bpy.data.filepath
qa=json.loads((out/"native_qa_v024.json").read_text("utf8"))
assert qa["samples"]==49 and all(m["flips"]==0 for m in qa["stats"].values())
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        live=out/"v023_切换前现场.blend"
        assert not live.exists()
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(live),copy=True,relative_remap=False,compress=True)
    def open_new():
        bpy.ops.wm.open_mainfile(filepath=str(new))
        return None
    bpy.app.timers.register(open_new,first_interval=.5)
print(json.dumps({"opening":new.name}))

