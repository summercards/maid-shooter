from pathlib import Path
import bpy,json
cur=Path(bpy.data.filepath)
assert cur.name=="live2d_reference_puppet_v017.blend"
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v018/before_edits/review_v017_before_open.blend")
assert not backup.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
target=cur.with_name("live2d_reference_puppet_v018.blend")
assert backup.is_file() and target.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.55)
print(json.dumps({"opening":target.name,"backup":backup.is_file()}))

