from pathlib import Path
import bpy,json
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v009.blend"
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v010/before_edits/review_v009_session.blend")
backup.parent.mkdir(exist_ok=True,parents=True)
if not backup.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
print(json.dumps({"backup":backup.is_file(),"frame":bpy.context.scene.frame_current,"session":p.name}))
