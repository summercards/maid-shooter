from pathlib import Path
import json,bpy
root=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v018")
b=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v018/before_edits/review_v017_at_start.blend")
b.parent.mkdir(exist_ok=True,parents=True)
assert not b.exists()
s=bpy.context.scene
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v017.blend"
assert s.name.endswith("v017")
bpy.ops.wm.save_as_mainfile(filepath=str(b),copy=True,compress=True)
print(json.dumps({"saved":b.is_file(),"frame":s.frame_current}))

