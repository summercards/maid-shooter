from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v013.blend"
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v014/before_edits/review_v013_preopen.blend")
backup.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
target=p.with_name("live2d_reference_puppet_v014.blend")
assert target.is_file() and backup.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.75)
print(json.dumps({"opening":target.name,"backup":backup.is_file()}))

