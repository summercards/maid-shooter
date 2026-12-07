import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
w=root/"制作过程/live2d_reference_20261202/v032"
base=root/"live2d_reference_puppet_v029.blend"
assert Path(bpy.data.filepath)==base,bpy.data.filepath
a=bpy.data.images["live2d_reference_atlas_v023.png"]
assert tuple(a.size)==(1024,1024) and a.packed_file
backup=w/"V029_新头部前母版.blend"
assert not backup.exists()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)
print(json.dumps({"frame":bpy.context.scene.frame_current,"mode":bpy.context.mode,"dirty":bpy.data.is_dirty,
                  "atlas":a.name,"head_bones":[(b.name,b.parent.name if b.parent else "") for b in next(o for o in bpy.context.scene.objects if o.type=="ARMATURE").pose.bones if any(x in b.name for x in ("head","hair","neck","eye","jaw"))]},ensure_ascii=True))
