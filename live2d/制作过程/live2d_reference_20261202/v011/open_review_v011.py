from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v010.blend"
target=p.with_name("live2d_reference_puppet_v011.blend")
save=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v011/before_edits/review_v010_preopen.blend")
save.parent.mkdir(exist_ok=True,parents=True)
if not save.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(save),copy=True,compress=True)
assert target.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.8)
print(json.dumps({"opening":target.name,"backed_up":save.is_file()}))
