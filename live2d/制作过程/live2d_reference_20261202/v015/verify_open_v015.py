import bpy,json,hashlib
from pathlib import Path
from collections import Counter
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v015.blend" and s.name.endswith("v015")
nodes=[node for obj in s.objects if obj.type=="MESH" for mat in obj.data.materials if mat and mat.node_tree
       for node in mat.node_tree.nodes if node.type=="TEX_IMAGE"]
assert len(nodes)==32
atlas,=set(node.image for node in nodes)
sha=hashlib.sha256(bytes(atlas.packed_file.data)).hexdigest()
assert tuple(atlas.size)==(1024,1024) and sha==s["主贴图 SHA256"]
external=p.with_name(s["主贴图"])
assert hashlib.sha256(external.read_bytes()).hexdigest()==sha
counts=Counter()
for n in nodes:
    link,=n.inputs["Vector"].links
    v=link.from_node.uv_map
    counts[v]+=1
assert counts=={"Atlas UV":29,"Atlas UV B":3},counts
s.frame_set(4)
print(json.dumps({"open":p.name,"frame":s.frame_current,"images":1,"active_samplers":len(nodes),"uv_maps":counts}))

