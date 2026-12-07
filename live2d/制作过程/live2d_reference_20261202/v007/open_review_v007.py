from pathlib import Path
import bpy,json
scene=bpy.context.scene
active=Path(bpy.data.filepath)
assert active.name == "live2d_reference_puppet_v006.blend"
assert scene.name == "Live2D｜背面开枪循环 v006"
target = active.with_name("live2d_reference_puppet_v007.blend")
assert target.is_file()
safe=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v007/before_edits/review_v006_before_switch.blend")
safe.parent.mkdir(parents=True,exist_ok=True)
if not safe.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(safe),copy=True,compress=True)
def open_new():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(open_new, first_interval=.7)
print(json.dumps({"opening":target.name,"backup":safe.is_file()}))
