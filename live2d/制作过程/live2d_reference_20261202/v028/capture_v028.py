import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
work=p/"制作过程/live2d_reference_20261202/v028"
assert Path(bpy.data.filepath)==p/"live2d_reference_puppet_v027.blend",bpy.data.filepath
s=bpy.context.scene
j=next(o for o in s.objects if o.get("layer_id")=="skirt_lace_back_join")
assert len(j.data.vertices)==10
snap=work/"v027_调整前现场.blend"
assert not snap.exists()
state={"dirty":bpy.data.is_dirty,"frame":s.frame_current,"mode":bpy.context.mode}
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(snap),copy=True,relative_remap=False,compress=True)
(work/"live_capture.json").write_text(json.dumps(state),"utf8")
print(json.dumps(state))

