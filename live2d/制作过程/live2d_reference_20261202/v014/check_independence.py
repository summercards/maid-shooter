import bpy,json
s=bpy.context.scene
assert s.name.endswith("v014"),s.name
parts=[]
for o in s.objects:
    if o.type!="MESH":continue
    materials=[]
    for m in o.data.materials:
        if not m or not m.node_tree:continue
        materials.append({"material":m.name,"images":[{"name":n.image.name,"packed":bool(n.image.packed_file)} for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]})
    parts.append({"part":o.get("layer_id",o.name),"materials":materials})
print(json.dumps(parts,ensure_ascii=True))

