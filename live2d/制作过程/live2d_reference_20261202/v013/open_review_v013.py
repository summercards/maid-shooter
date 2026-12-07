from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v012.blend"
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v013/before_edits/review_v012_before_open.blend")
backup.parent.mkdir(exist_ok=True,parents=True)
if not backup.exists(): bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
target=p.with_name("live2d_reference_puppet_v013.blend")
assert target.exists()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.75)
print(json.dumps({"opening":target.name,"backup":backup.is_file()}))
