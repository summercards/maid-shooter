from pathlib import Path
import bpy,hashlib,json
from collections import Counter
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v017.blend"
assert s.name.endswith("v017") and s["裙装来源"]=="两张新附件直接拆分"
parts=[o for o in s.objects if o.type=="MESH"]
images=[n.image for o in parts for m in o.data.materials if m and m.node_tree
        for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
assert len(images)==32
image,=set(images)
sha=hashlib.sha256(bytes(image.packed_file.data)).hexdigest()
assert tuple(image.size)==(1024,1024)
assert sha==s["主贴图 SHA256"]==hashlib.sha256(p.with_name(s["主贴图"]).read_bytes()).hexdigest()
uv=hashlib.sha256(json.dumps({o.name:{m.name:[tuple(v.uv) for v in m.data] for m in o.data.uv_layers} for o in parts},sort_keys=True).encode()).hexdigest()
assert uv==s["原图集 UV SHA256"]
s.frame_set(s.frame_start)
print(json.dumps({"model":p.name,"atlas_samplers":len(images),"timeline":[s.frame_start,s.frame_end],
                  "current_frame":s.frame_current,"uv_checked":True}))

