from pathlib import Path
import json,bpy
s=bpy.context.scene
active=Path(bpy.data.filepath)
assert active.name=="live2d_reference_puppet_v018.blend"
assert s.name.endswith("v018")
out=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v019/before_edits/review_v018_at_start.blend")
out.parent.mkdir(parents=True,exist_ok=True)
assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out),copy=True,compress=True)
print(json.dumps({"snapshot":out.is_file(),"frame":s.frame_current,"mode":bpy.context.mode,
                  "dirty":bpy.data.is_dirty}))

