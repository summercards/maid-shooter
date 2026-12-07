import bpy,json
from pathlib import Path
want=Path(r"I:/工作项目/女仆射击/live2d/live2d_reference_puppet_v031.blend")
assert Path(bpy.data.filepath)==want
parts={o.get("layer_id"):o for o in bpy.context.scene.objects if o.type=="MESH"}
assert len(parts["hair_front"].data.vertices)==45 and len(parts["hair_back"].data.vertices)==40 and "hair_fringe" in parts
print(json.dumps({"open":want.name,"frame":bpy.context.scene.frame_current}))

