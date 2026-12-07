import bpy,json
from pathlib import Path
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v007.blend"
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v008/before_edits/review_v007_session.blend")
backup.parent.mkdir(exist_ok=True,parents=True)
if not backup.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
rig,=[o for o in s.objects if o.type=="ARMATURE"]
print(json.dumps({"session":p.name,"frame":s.frame_current,"action":rig.animation_data.action.name,"backup":backup.is_file()},ensure_ascii=True))
