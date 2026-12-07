from pathlib import Path
import bpy,hashlib,json
scene=bpy.context.scene
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v008.blend"
parts={o.get("layer_id"):o for o in scene.objects}
material=parts["pelvis"].active_material.node_tree
lift=material.nodes["抬摆时的大腿原色贴图"].image.packed_file
proof={
    "generated_atlas_packed_sha256":hashlib.sha256(bytes(lift.data)).hexdigest(),
    "retopologized_rear_lining_sha256":None,
    "opacity_by_frame":{}
}
assert proof["generated_atlas_packed_sha256"]==scene["抬摆内搭贴图指纹"]
rear=next(n for n in parts["skirt_lace_back"].active_material.node_tree.nodes if n.type=="TEX_IMAGE")
proof["retopologized_rear_lining_sha256"]=hashlib.sha256(bytes(rear.image.packed_file.data)).hexdigest()
assert proof["retopologized_rear_lining_sha256"]=="3157aac45fcbd99335f0288aa5896b62133cda88b13e18e609ff3950321291e2"
for f in (1,3,4,5,6,7,8,9,12,13):
    scene.frame_set(f)
    proof["opacity_by_frame"][str(f)]=round(material.nodes["提摆渐显"].outputs[0].default_value,6)
scene.frame_set(6)
g=proof["opacity_by_frame"]
assert g["1"]==g["12"]==g["13"]==0 and g["5"]==g["6"]==g["7"]==1
assert 0<g["3"]<g["4"]<g["5"] and g["7"]>g["8"]>g["9"]
print(json.dumps(proof))
