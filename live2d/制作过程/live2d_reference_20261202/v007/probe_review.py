from pathlib import Path
import bpy,json

path=Path(bpy.data.filepath)
scene=bpy.context.scene
assert path.name=="live2d_reference_puppet_v006.blend"
assert scene["layer_manifest_sha256"]=="9a7eedf71087f518a3f25dc93fb03865a96380c0db3893d9bc9796a50a091631"
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v007/before_edits/blender_review_v006_session.blend")
backup.parent.mkdir(parents=True,exist_ok=True)
if not backup.exists():
    bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
print(json.dumps(dict(file=path.name, action=rig.animation_data.action.name, frame=scene.frame_current, backup=backup.is_file()),ensure_ascii=True))
