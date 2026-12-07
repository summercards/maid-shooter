import bpy
from pathlib import Path
backup = Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-02_live2d_reference_v002/before_edits/blender_open_session.blend")
backup.parent.mkdir(parents=True, exist_ok=True)
assert bpy.context.mode == 'OBJECT', bpy.context.mode
if not backup.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(backup), copy=True)
print("backup", backup.exists(), backup.stat().st_size, "scene", bpy.context.scene.name, "unsaved", bpy.data.is_dirty)

