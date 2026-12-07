from pathlib import Path
import bpy,json
base=Path(bpy.data.filepath)
assert base.name=="live2d_reference_puppet_v015.blend",base.name
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v016/before_edits/review_v015_before_open.blend")
assert not backup.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
target=base.with_name("live2d_reference_puppet_v016.blend")
assert target.is_file() and backup.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.65)
print(json.dumps({"opening":target.name,"backup":backup.is_file()}))

