from pathlib import Path
import bpy,hashlib,json
active=Path(bpy.data.filepath)
s=bpy.context.scene
assert active.name=="live2d_reference_puppet_v016.blend"
assert s["图集贴图模型"]=="gpt-image-2"
parts=[o for o in s.objects if o.type=="MESH"]
images=[n.image for o in parts for m in o.data.materials for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
assert len(images)==32
tex,=set(images)
sha=hashlib.sha256(bytes(tex.packed_file.data)).hexdigest()
assert sha==s["主贴图 SHA256"]
assert hashlib.sha256(active.with_name(s["主贴图"]).read_bytes()).hexdigest()==sha
assert hashlib.sha256(json.dumps({o.name:{m.name:[tuple(v.uv) for v in m.data] for m in o.data.uv_layers} for o in parts},sort_keys=True).encode()).hexdigest()==s["原图集 UV SHA256"]
s.frame_set(6)
print(json.dumps({"opened":active.name,"texture_nodes":len(images),"frame":s.frame_current}))

