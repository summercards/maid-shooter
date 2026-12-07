from pathlib import Path
import bpy,hashlib,json
root=Path(__file__).resolve().parent
weights=root/"source/layers.json"
data=json.loads(weights.read_text("utf8"))
rows={r["id"]:r for r in data["layers"]}
s=bpy.context.scene
assert s.name.endswith("v011")
parts={o["layer_id"]:o for o in s.objects if "layer_id" in o}

def substitute(node,key,field="file",h="texture_sha256"):
    row=rows[key]
    file=weights.parent/row[field]
    old=node.image
    assert hashlib.sha256(file.read_bytes()).hexdigest()==row[h]
    image=bpy.data.images.load(str(file),check_existing=False)
    assert tuple(image.size)==tuple(old.size)
    image.name=f"{key}｜附件直拆" if field=="file" else f"{key}｜接边遮罩"
    image.alpha_mode="STRAIGHT"
    image.colorspace_settings.name="sRGB"
    image.pack()
    node.image=image
    if old.users==0:bpy.data.images.remove(old)

hip=parts["pelvis"]
nt=hip.active_material.node_tree
assert not nt.animation_data
substitute(nt.nodes["左胯｜独立贴图"],"pelvis_left")
substitute(nt.nodes["右胯｜独立贴图"],"pelvis_right")
hip["胯部说明"]="按完整露出原画提取两块固定 RGBA，原中缝重叠，分别贴合大腿。"
for k in ("leg_left","leg_right"):
    ob=parts[k]
    nodes=ob.active_material.node_tree.nodes
    aux=nodes["抬摆时的大腿原色贴图"]
    src=next(n for n in nodes if n.type=="TEX_IMAGE" and n!=aux)
    substitute(src,k)
    substitute(aux,k,"v010_lift_alpha","v010_lift_alpha_sha256")
s["胯部来源"]="最新完整露出附件"
s["胯部原图_SHA256"]=data["hip_art_sha256"]
s["内搭说明"]="用户最新附件的左右胯直拆贴图，共用原骨盆面片与 UV。"
s["layer_manifest_sha256"]=hashlib.sha256(weights.read_bytes()).hexdigest()
s.name="Live2D｜背面射击循环 v012"
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v012.blend"),compress=True)
