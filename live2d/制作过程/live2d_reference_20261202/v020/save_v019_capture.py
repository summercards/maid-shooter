from pathlib import Path
import bpy,json
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v019.blend"
old=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-04_live2d_reference_v020/before_edits/active_v019_before_depth_fix.blend")
old.parent.mkdir(parents=True,exist_ok=True)
assert not old.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(old),copy=True,compress=True)
print(json.dumps({"copy":old.is_file(),"frame":s.frame_current,"mode":bpy.context.mode,
"selected":[o.name for o in bpy.context.selected_objects],"dirty":bpy.data.is_dirty},ensure_ascii=True))

