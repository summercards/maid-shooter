from pathlib import Path
import bpy,json
cur=Path(bpy.data.filepath)
assert cur.name=="live2d_reference_puppet_v016.blend"
old=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v017/before_edits/review_v016_before_open.blend")
assert not old.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(old),copy=True,compress=True)
new=cur.with_name("live2d_reference_puppet_v017.blend")
assert old.is_file() and new.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(new))
    return None
bpy.app.timers.register(show,first_interval=.65)
print(json.dumps({"opening":new.name,"backup":old.is_file()}))

