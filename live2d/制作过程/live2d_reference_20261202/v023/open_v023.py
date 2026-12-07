import bpy, json
from pathlib import Path
out=Path(r"I:/工作项目/女仆射击/live2d/制作过程/live2d_reference_20261202/v023")
root=out.parents[2]
old=root/"live2d_reference_puppet_v022.blend"
new=root/"live2d_reference_puppet_v023.blend"
assert Path(bpy.data.filepath) in (old,new)
assert (out/"native_checks_v023.json").exists()
assert new.exists()
if Path(bpy.data.filepath)==old:
    if bpy.data.is_dirty:
        save=out/"v022_live_before_open_v023.blend"
        assert not save.exists(),save
        assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(save),copy=True,relative_remap=False,compress=True)
    def open_new():
        bpy.ops.wm.open_mainfile(filepath=str(new))
        return None
    bpy.app.timers.register(open_new,first_interval=.5)
print(json.dumps({"opening":str(new)},ensure_ascii=True))

