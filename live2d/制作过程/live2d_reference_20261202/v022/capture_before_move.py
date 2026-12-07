from pathlib import Path
import bpy,json,hashlib
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v022.blend"
stage=Path(r"I:/工作项目/女仆射击/live2d/历史归档/迁移前")
stage.mkdir(exist_ok=True,parents=True)
state={"file":str(p),"frame":s.frame_current,"subframe":s.frame_subframe,"mode":bpy.context.mode,"dirty":bool(bpy.data.is_dirty)}
target=stage/"v022_迁移前现场.blend"
assert not target.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(target),copy=True,compress=True,relative_remap=False)
state["snapshot"]=str(target)
state["source_sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
(stage/"live_capture.json").write_text(json.dumps(state,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(state,ensure_ascii=True))

