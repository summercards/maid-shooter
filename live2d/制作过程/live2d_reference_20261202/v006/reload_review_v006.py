from pathlib import Path
import bpy
import json

target = Path(bpy.data.filepath)
assert target.name == "live2d_reference_puppet_v006.blend"
assert bpy.context.scene.name == "Live2D｜背面开枪循环 v006"
assert bpy.context.scene["layer_manifest_sha256"] == "5650d752e4c1dd12c09d3aba08e909138547bb66a769af55608a0d3b15789f1f"
if bpy.data.is_dirty:
    backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-02_live2d_reference_v006/before_edits/review_provisional_before_reload.blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
def load():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(load,first_interval=.75)
print(json.dumps({"reloading":target.name}))
