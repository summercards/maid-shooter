from pathlib import Path
import bpy,json,hashlib
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v011.blend"
assert s["胯部来源"]=="附带原画"
assert s["layer_manifest_sha256"]=="ae713aeefde5e32062a49213d5ef21eb087d56ef8876dbb71b2df5dd5e4d7591"
rig,=[o for o in s.objects if o.type=="ARMATURE"]
hip,=[o for o in s.objects if o.get("layer_id")=="pelvis"]
nodes=hip.active_material.node_tree.nodes
ids={n.name:hashlib.sha256(bytes(n.image.packed_file.data)).hexdigest() for n in nodes if n.type=="TEX_IMAGE"}
e=json.loads(Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v011/native_qa_v011.json").read_text("utf8"))
assert ids==e["independent_image_hashes"]
assert len(ids)==2 and len(rig.data.bones)==83 and rig.animation_data.action.name==s["开枪动作"]
s.frame_set(6)
print(json.dumps({"file":p.name,"frame":s.frame_current,"independent_hip_layers":len(ids)},ensure_ascii=False))
