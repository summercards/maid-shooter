from pathlib import Path
import bpy
import json
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v015.blend"
assert s.name.endswith("v015")
out=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v016/before_edits/review_v015_at_start.blend")
out.parent.mkdir(exist_ok=True,parents=True)
assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out),copy=True,compress=True)
print(json.dumps({"snapshot":out.is_file(),"frame":s.frame_current,"file":p.name}))

