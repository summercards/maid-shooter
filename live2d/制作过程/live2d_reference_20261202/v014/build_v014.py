from pathlib import Path
import bpy,hashlib,json
root=Path(__file__).resolve().parent
m=root/"source/layers.json"
rows={x["id"]:x for x in json.loads(m.read_text("utf8"))["layers"]}
s=bpy.context.scene
assert s.name.endswith("v013")
parts={o["layer_id"]:o for o in s.objects if "layer_id" in o}
depth=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge")
assert list(parts[n].location.z for n in depth)==sorted(set(parts[n].location.z for n in depth))
for ident,row in rows.items():
    if not row.get("v014_texture"):continue
    ob=parts[ident]
    material=ob.active_material
    nodes=material.node_tree.nodes
    alt=nodes.get("抬摆时的大腿原色贴图")
    base=next(n for n in nodes if n.type=="TEX_IMAGE" and n!=alt)
    todo=[(base,row["file"],row["texture_sha256"])]
    if alt: todo.append((alt,row["v010_lift_alpha"],row["v010_lift_alpha_sha256"]))
    for node,name,expected in todo:
        source=m.parent/name
        assert hashlib.sha256(source.read_bytes()).hexdigest()==expected
        image=bpy.data.images.load(str(source),check_existing=False)
        old=node.image
        assert tuple(image.size)==tuple(old.size)
        image.alpha_mode="STRAIGHT"
        image.colorspace_settings.name="sRGB"
        image.pack()
        node.image=image
        if old.users==0:bpy.data.images.remove(old)
    if ident=="leg_right":ob["根部清理"]="移除旧内搭及看不见的悬浮碎片，维持原有蒙皮。"
    elif ident.startswith("skirt"):ob["布料轮廓"]="整面重绘，原前后深度与骨骼层独立。"
s["裙摆说明"]="白衬裙前后两张整片与红外裙前后整片独立。深色里层与圆顺裙边分开。"
s["前衬贴图指纹"]=rows["skirt_lace"]["texture_sha256"]
s["前衬贴图模型"]="gpt-image-2"
s["layer_manifest_sha256"]=hashlib.sha256(m.read_bytes()).hexdigest()
s.name="Live2D｜背面射击循环 v014"
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v014.blend"),compress=True)
