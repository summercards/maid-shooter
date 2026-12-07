from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v008.blend"
dst=p.with_name("live2d_reference_puppet_v009.blend")
assert dst.is_file()
archive=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v009/before_edits/review_v008.blend")
archive.parent.mkdir(exist_ok=True,parents=True)
if not archive.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(archive),copy=True,compress=True)
def open_review():
    bpy.ops.wm.open_mainfile(filepath=str(dst))
    return None
bpy.app.timers.register(open_review,first_interval=.7)
print(json.dumps({"target":dst.name,"backup":archive.is_file()}))
