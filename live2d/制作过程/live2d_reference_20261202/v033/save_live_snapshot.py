import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v033"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v032.blend"
snapshot=out/"交付前现场.live"
assert not snapshot.exists()
print(json.dumps({"dirty":bpy.data.is_dirty,"frame":bpy.context.scene.frame_current,"view_mode":bpy.context.mode}))
assert bpy.ops.wm.save_as_mainfile(filepath=str(snapshot)+".blend",relative_remap=False,copy=True,compress=True)=={"FINISHED"}
