from pathlib import Path
import bpy
import json

target = Path(r"I:/工作项目/shellstrom2/ShellStorm2/art_source/characters/live2d_reference_study/live2d_reference_puppet_v006.blend")
backup = Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-02_live2d_reference_v006/before_edits/blender_review_v005_session.blend")
assert bpy.context.scene.name == "Live2D｜背面开枪循环 v005"
assert Path(bpy.data.filepath).name == "live2d_reference_puppet_v005.blend"
assert bpy.context.mode == 'OBJECT'
assert target.is_file()
backup.parent.mkdir(parents=True, exist_ok=True)
if not backup.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(backup), copy=True, compress=True)
assert backup.is_file()
def open_review():
    bpy.ops.wm.open_mainfile(filepath=str(target))
    return None
bpy.app.timers.register(open_review, first_interval=.75)
print(json.dumps({"backup": backup.is_file(), "opening": str(target)}, ensure_ascii=True))
