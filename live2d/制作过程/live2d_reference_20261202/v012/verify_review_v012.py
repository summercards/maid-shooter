from pathlib import Path
import bpy,hashlib,json
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v012.blend"
assert s["胯部原图_SHA256"]=="bdc7c0bdebfdb5bd2e95ba0bd041e602c4b0fffed05901a8b89c93e7638363c5"
assert s["layer_manifest_sha256"]=="353c4e91f431fea2db2abbf19cd40131cd6acd667fe6a80c7d5ff7ae7c8cdcd6"
parts={o["layer_id"]:o for o in s.objects if "layer_id" in o}
images={n.name:hashlib.sha256(bytes(n.image.packed_file.data)).hexdigest()
        for n in parts["pelvis"].active_material.node_tree.nodes if n.type=="TEX_IMAGE"}
audit=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v012/native_qa_v012.json")
assert images==json.loads(audit.read_text("utf8"))["independent_image_hashes"]
s.frame_set(6)
print(json.dumps({"file":p.name,"independent_cutouts":len(images),"frame":s.frame_current}))
