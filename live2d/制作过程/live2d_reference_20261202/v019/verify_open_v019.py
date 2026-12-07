from pathlib import Path
import bpy,json,hashlib
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v019.blend" and s.frame_current==1
pieces={o.get("layer_id"):o for o in s.objects if o.type=="MESH"}
keys=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
found={k:len(pieces[k].data.vertices) for k in keys}
assert list(found.values())==[64,60,64,52]
images=[n.image for k in keys for m in pieces[k].data.materials for n in m.node_tree.nodes if n.type=="TEX_IMAGE"]
image,=set(images)
fp=hashlib.sha256(bytes(image.packed_file.data)).hexdigest()
assert fp==s["主贴图 SHA256"]
external=Path(bpy.path.abspath(image.filepath))
assert external.is_file() and fp==hashlib.sha256(external.read_bytes()).hexdigest()
print(json.dumps({"frame":s.frame_current,"file":p.name,"vertices":found,"current_atlas":external.name}))

