from pathlib import Path
import bpy,hashlib,json
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v010.blend"
assert s["褶骨数量"]==36 and s["前衬贴图模型"]=="gpt-image-2"
assert s["layer_manifest_sha256"]=="85d6653b38df8fbdb817b03470f92a0331ee5be2acd8c0c8ab40cbbf4c119449"
rig,=[o for o in s.objects if o.type=="ARMATURE"]
assert len(rig.data.bones)==83 and rig.animation_data.action.name==s["开枪动作"]
ob={o["layer_id"]:o for o in s.objects if "layer_id" in o}
def packed(layer):
    n,=[n for n in ob[layer].active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
    return hashlib.sha256(bytes(n.image.packed_file.data)).hexdigest()
assert len(ob)==27
assert packed("pelvis")=="d1feab8562d05fc555762d23323c98f2dec5a7374326cdb23937b58d7a51084b"
assert packed("skirt_lace")==s["前衬贴图指纹"]
s.frame_set(6)
print(json.dumps({"file":p.name,"frame":s.frame_current,"new_bones":s["褶骨数量"],"front_lining_model":s["前衬贴图模型"]}))
