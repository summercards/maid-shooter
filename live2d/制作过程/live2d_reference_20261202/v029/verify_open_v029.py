import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
t=p/"live2d_reference_puppet_v029.blend"
assert t==Path(bpy.data.filepath),bpy.data.filepath
assert bpy.context.scene.frame_current==5
j=next(o for o in bpy.context.scene.objects if o.get("layer_id")=="skirt_lace_back_join")
assert not j.hide_render and not j.hide_get()
expected=json.loads((p/"制作过程/live2d_reference_20261202/v029/uv_difference_from_disk.json").read_text("utf8"))["live_uv"]["skirt_lace_back_join"]
now=[[[l.vertex_index,list(s.uv)] for l,s in zip(j.data.loops,layer.data)] for layer in j.data.uv_layers]
assert expected==now
print(json.dumps({"open":t.name,"frame":bpy.context.scene.frame_current,"live_uv_preserved":True}))

