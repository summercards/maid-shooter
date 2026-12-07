from pathlib import Path
import bpy,json
source=Path(bpy.data.filepath)
assert source.name=="live2d_reference_puppet_v010.blend"
spare=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v011/before_edits/review_v010_session.blend")
spare.parent.mkdir(exist_ok=True,parents=True)
if not spare.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(spare),copy=True,compress=True)
obj=next(o for o in bpy.context.scene.objects if o.get("layer_id")=="pelvis")
print(json.dumps({"previous_backup":spare.is_file(),"frame":bpy.context.scene.frame_current,"pelvis_v":len(obj.data.vertices),"draw_order":obj["draw_order"],"z":obj.location.z}))
