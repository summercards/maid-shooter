import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
out=p/"制作过程/live2d_reference_20261202/v031"
assert Path(bpy.data.filepath)==p/"live2d_reference_puppet_v030.blend",bpy.data.filepath
bp=out/"v030_还原UV前现场.blend"
assert not bp.exists()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(bp),copy=True,relative_remap=False,compress=True)
print(json.dumps({"frame":bpy.context.scene.frame_current,"dirty":bpy.data.is_dirty}))

