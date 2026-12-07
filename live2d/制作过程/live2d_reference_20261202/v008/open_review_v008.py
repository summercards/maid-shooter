from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v007.blend"
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v008/before_edits/review_v007_immediate.blend")
if not backup.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
target=p.with_name("live2d_reference_puppet_v008.blend")
assert target.is_file() and backup.is_file()
def open_release():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(open_release,first_interval=.7)
print(json.dumps({"opening":target.name,"review_backup":backup.is_file()}))
