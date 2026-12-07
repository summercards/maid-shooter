from pathlib import Path
import hashlib,json
import bpy
root=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.endswith("v016")
old_doc=json.loads((root.parent/"v016/live2d_reference_atlas_v016.json").read_text("utf8"))
new_doc=json.loads((root/"live2d_reference_atlas_v017.json").read_text("utf8"))
atlas_file=root/"live2d_reference_atlas_v017.png"
assert old_doc["rectangles"]==new_doc["rectangles"]
assert hashlib.sha256(atlas_file.read_bytes()).hexdigest()==new_doc["atlas_sha256"]
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
depth=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge")
depths=[parts[n].location.z for n in depth]
assert depths==sorted(set(depths)),depths
def uvprint():
    return hashlib.sha256(json.dumps({o.name:{m.name:[tuple(v.uv) for v in m.data] for m in o.data.uv_layers}
        for o in parts.values()},sort_keys=True).encode()).hexdigest()
uv0=uvprint()
uses=[(m,n) for o in parts.values() for m in o.data.materials if m and m.node_tree
        for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
assert len(uses)==32
old,=set(n.image for _,n in uses)
assert hashlib.sha256(bytes(old.packed_file.data)).hexdigest()==old_doc["atlas_sha256"]
atlas=bpy.data.images.load(str(atlas_file),check_existing=False)
atlas.colorspace_settings.name=old.colorspace_settings.name
atlas.alpha_mode=old.alpha_mode
atlas.pack()
atlas.filepath="//"+atlas_file.name
for m,n in uses:
    n.image=atlas
    m["source_atlas"]=atlas_file.name
assert uvprint()==uv0
if old.users==0:bpy.data.images.remove(old)
s["主贴图"]=atlas_file.name
s["主贴图 SHA256"]=new_doc["atlas_sha256"]
s["原图集 UV SHA256"]=uv0
s["裙装来源"]="两张新附件直接拆分"
s["裙装附件 SHA256"]=", ".join(new_doc["skirt_source_attachments"])
s["裙装分层"]="酒红外裙及白色衬裙各分前片和后片"
s.name="Live2D｜背面射击循环 v017"
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v017.blend"),compress=True)
print(json.dumps({"asset":bpy.data.filepath,"uv":uv0,"updated_sources":len(new_doc["updated_rectangles"])},ensure_ascii=True))

