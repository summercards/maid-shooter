import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v029"
source=root/"live2d_reference_puppet_v028.blend"
assert Path(bpy.data.filepath)==source,bpy.data.filepath
s=bpy.context.scene
copy=out/"v028_调整前现场.blend"
assert not copy.exists()
info={"frame":s.frame_current,"subframe":s.frame_subframe,"dirty":bpy.data.is_dirty,"mode":bpy.context.mode}
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(copy),copy=True,relative_remap=False,compress=True)
(out/"capture.json").write_text(json.dumps(info),"utf8")
print(info)

