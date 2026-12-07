import bpy,json
from pathlib import Path
active=Path(bpy.data.filepath)
assert active.name=="live2d_reference_puppet_v014.blend",active.name
p=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v015/before_edits/review_v014_before_open.blend")
assert not p.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(p),copy=True,compress=True)
target=active.with_name("live2d_reference_puppet_v015.blend")
assert target.is_file() and p.is_file()
def reopen():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(reopen,first_interval=.6)
print(json.dumps({"opening":target.name,"backup":p.is_file()}))

