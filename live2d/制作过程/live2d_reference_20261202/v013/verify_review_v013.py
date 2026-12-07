from pathlib import Path
import bpy,json,hashlib
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v013.blend"
assert s["layer_manifest_sha256"]=="58a09f65bf4469f2ec483ed830d708e00c623859ecbb4f24e7a034c8f756ffa2"
m=json.loads(Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v013/source/layers.json").read_text("utf8"))
parts={ob["layer_id"]:ob for ob in s.objects if "layer_id" in ob}
rows={r["id"]:r for r in m["layers"]}
for ident in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back"):
    image,=[n.image for n in parts[ident].active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
    assert hashlib.sha256(bytes(image.packed_file.data)).hexdigest()==rows[ident]["texture_sha256"]
s.frame_set(6)
print(json.dumps({"file":p.name,"frame":s.frame_current,"redrawn_layers":4}))
