from pathlib import Path
import bpy,hashlib,json
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v018.blend" and s.frame_current==1
assert s["裙装定位帧"]==1
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
keys=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
assert all(parts[k].get("裙片来源")=="新附件完整透明轮廓" for k in keys)
images=[n.image for k in keys for m in parts[k].data.materials for n in m.node_tree.nodes
        if n.type=="TEX_IMAGE" and n.image]
img,=set(images)
assert tuple(img.size)==(1024,1024)
sha=hashlib.sha256(bytes(img.packed_file.data)).hexdigest()
assert sha==s["主贴图 SHA256"]==hashlib.sha256(p.with_name(s["主贴图"]).read_bytes()).hexdigest()
print(json.dumps({"model":p.name,"current_frame":s.frame_current,"direct_panels":len(images),"atlas_hash":sha}))

