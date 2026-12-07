from pathlib import Path
import hashlib,json
import bpy
root=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.endswith("v015")
raw_stats=(root/"repaint_stats_v016.json").read_bytes()
stats=json.loads(raw_stats)
texture=root/"live2d_reference_atlas_v016.png"
assert hashlib.sha256(texture.read_bytes()).hexdigest()==stats["atlas_sha256"]
parts=[o for o in s.objects if o.type=="MESH"]
def digest_uv():
    return hashlib.sha256(json.dumps({ob.name:{
        m.name:[tuple(v.uv) for v in m.data] for m in ob.data.uv_layers} for ob in parts},
        sort_keys=True).encode()).hexdigest()
old_uv=digest_uv()
nodes=[(mat,node) for ob in parts for mat in ob.data.materials if mat and mat.node_tree
       for node in mat.node_tree.nodes if node.type=="TEX_IMAGE" and node.image]
assert len(nodes)==32
previous,=set(node.image for mat,node in nodes)
assert hashlib.sha256(bytes(previous.packed_file.data)).hexdigest()==stats["source"]
new=bpy.data.images.load(str(texture),check_existing=False)
new.colorspace_settings.name=previous.colorspace_settings.name
new.alpha_mode=previous.alpha_mode
new.pack()
new.filepath="//"+texture.name
for mat,node in nodes:
    node.image=new
    mat["source_atlas"]=texture.name
assert old_uv==digest_uv()
if previous.users==0:
    bpy.data.images.remove(previous)
s["主贴图"]=texture.name
s["主贴图 SHA256"]=stats["atlas_sha256"]
s["图集贴图模型"]="gpt-image-2"
s["原图集 UV SHA256"]=old_uv
s.name="Live2D｜背面射击循环 v016"
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v016.blend"),compress=True)
print(json.dumps({"model":s["图集贴图模型"],"texture_samplers":len(nodes),"uv_sha256":old_uv},ensure_ascii=True))

