import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
work=root/"制作过程/live2d_reference_20261202/v026"
source=root/"live2d_reference_puppet_v025.blend"
assert Path(bpy.data.filepath)==source,bpy.data.filepath
initial={"frame":bpy.context.scene.frame_current,"dirty":bpy.data.is_dirty}
save=work/"v025_修改前现场.blend"
assert not save.exists()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(save),copy=True,relative_remap=False,compress=True)
(work/"live_start.json").write_text(json.dumps(initial),"utf8")
print(initial)

