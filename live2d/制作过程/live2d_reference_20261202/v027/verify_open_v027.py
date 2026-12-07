import bpy,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
want=root/"live2d_reference_puppet_v027.blend"
assert Path(bpy.data.filepath)==want,bpy.data.filepath
s=bpy.context.scene
assert (s.frame_start,s.frame_end,s.frame_current)==(1,12,5)
parts={o.get("layer_id"):o for o in s.objects if o.type=="MESH"}
joint=parts["skirt_lace_back_join"]
assert not joint.hide_get() and not joint.hide_render and len(joint.data.vertices)==10
mat=joint.data.materials[0]
assert mat==parts["skirt_lace_back"].data.materials[0]
assert all(n.uv_map in joint.data.uv_layers for n in mat.node_tree.nodes if n.type=="UVMAP")
assert joint.modifiers[0].type=="ARMATURE"
print(json.dumps({"path":want.name,"frame":s.frame_current,"pose":bpy.context.mode,"new_rear_join_vertices":len(joint.data.vertices)}))

