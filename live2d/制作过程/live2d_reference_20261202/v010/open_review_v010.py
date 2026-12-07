from pathlib import Path
import bpy,json
here=Path(bpy.data.filepath)
assert here.name=="live2d_reference_puppet_v009.blend"
save=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v010/before_edits/review_v009_preopen.blend")
save.parent.mkdir(exist_ok=True,parents=True)
if not save.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(save),copy=True,compress=True)
target=here.with_name("live2d_reference_puppet_v010.blend")
assert target.is_file() and save.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.8)
print(json.dumps({"opening":target.name,"review_backup":save.is_file()}))
