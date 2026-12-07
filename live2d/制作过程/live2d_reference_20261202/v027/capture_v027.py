import bpy,json
from pathlib import Path
base=Path(r"I:/工作项目/女仆射击/live2d")
d=base/"制作过程/live2d_reference_20261202/v027"
model=base/"live2d_reference_puppet_v026.blend"
assert Path(bpy.data.filepath)==model,bpy.data.filepath
copy=d/"v026_调整前现场.blend"
assert not copy.exists()
s=bpy.context.scene
capture={"frame":s.frame_current,"subframe":s.frame_subframe,"dirty":bpy.data.is_dirty}
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(copy),copy=True,relative_remap=False,compress=True)
(d/"capture.json").write_text(json.dumps(capture),"utf8")
print(capture)

