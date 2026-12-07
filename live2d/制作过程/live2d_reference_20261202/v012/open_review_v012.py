from pathlib import Path
import bpy,json
active=Path(bpy.data.filepath)
assert active.name=="live2d_reference_puppet_v011.blend"
archive=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v012/before_edits/blender_review_v011.blend")
archive.parent.mkdir(exist_ok=True,parents=True)
if not archive.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(archive),copy=True,compress=True)
target=active.with_name("live2d_reference_puppet_v012.blend")
assert target.is_file() and archive.is_file()
def show():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(show,first_interval=.7)
print(json.dumps({"opening":target.name,"backup":archive.is_file()}))
