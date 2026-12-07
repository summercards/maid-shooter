import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v025"
old=root/"live2d_reference_puppet_v024.blend"
assert Path(bpy.data.filepath)==old,bpy.data.filepath
snap=out/"v024_修改前现场.blend"
assert not snap.exists()
data={"file":bpy.data.filepath,"frame":bpy.context.scene.frame_current,"dirty":bpy.data.is_dirty}
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(snap),copy=True,relative_remap=False,compress=True)
(out/"live_capture.json").write_text(json.dumps(data,ensure_ascii=False),"utf8")
print(json.dumps(data,ensure_ascii=True))

