import bpy,json
from pathlib import Path
out=Path(__file__).resolve().parent
d={}
for ob in bpy.context.scene.objects:
    if ob.type!="MESH":continue
    m=ob.data
    m.calc_loop_triangles()
    for slot in ob.material_slots:
        if not slot.material or not slot.material.use_nodes:continue
        tree=slot.material.node_tree
        wanted=set()
        for n in tree.nodes:
            if n.type!="TEX_IMAGE" or not n.image or n.image.name!="live2d_reference_atlas_v023.png":continue
            n_uv=next((l.from_node for l in n.inputs["Vector"].links if l.from_node.type=="UVMAP"),None)
            wanted.add(n_uv.uv_map if n_uv else m.uv_layers.active.name)
        for uv in wanted:
            layer=m.uv_layers[uv].data
            label=(ob.get("layer_id",ob.name)+"@"+uv)
            d[label]=[[[layer[i].uv[0]*1024.,(1-layer[i].uv[1])*1024.] for i in tri.loops] for tri in m.loop_triangles]
(out/"atlas_used_triangles.json").write_text(json.dumps(d,ensure_ascii=False),"utf8")
print("active atlas uv carriers", list(d))

