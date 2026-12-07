from pathlib import Path
import bpy,json,hashlib
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v014.blend"
source=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v014/source/layers.json")
assert hashlib.sha256(source.read_bytes()).hexdigest()==s["layer_manifest_sha256"]
rows={r["id"]:r for r in json.loads(source.read_text("utf8"))["layers"]}
parts={o["layer_id"]:o for o in s.objects if "layer_id" in o}
fabric=("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge")
def fingerprint(node):
    return hashlib.sha256(bytes(node.image.packed_file.data)).hexdigest()
for ident in fabric:
    tex,=[n for n in parts[ident].active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
    assert fingerprint(tex)==rows[ident]["texture_sha256"],ident
texes=parts["leg_right"].active_material.node_tree.nodes
lift=texes["抬摆时的大腿原色贴图"]
leg=next(n for n in texes if n.type=="TEX_IMAGE" and n!=lift)
assert fingerprint(leg)==rows["leg_right"]["texture_sha256"]
assert fingerprint(lift)==rows["leg_right"]["v010_lift_alpha_sha256"]
s.frame_set(4)
print(json.dumps({"file":p.name,"frame":s.frame_current,"packed_materials_verified":7}))

