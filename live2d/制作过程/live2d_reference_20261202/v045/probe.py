import bpy, json
from pathlib import Path
p=Path(__file__).resolve().parent
s=bpy.context.scene
ob={o.get("layer_id"):o for o in s.objects if o.type=="MESH" and not o.hide_render}
rig=next(o for o in s.objects if o.type=="ARMATURE" and not o.name.startswith("转视角"))
aux=next(o for o in s.objects if o.type=="ARMATURE" and o!=rig)
s.frame_set(7)
d=bpy.context.evaluated_depsgraph_get()
groups={}
for k in ("skirt_front","skirt_lace","skirt_lace_back","skirt_lace_back_join","neck","head_occlusion_collar","arm_near","head_v032_back","head_v032_face","head_v032_fringe","head_v032_side","head_v032_bow"):
    o=ob[k]
    e=o.evaluated_get(d)
    v=[e.matrix_world@p.co for p in e.data.vertices]
    print(k, len(v),*[tuple(round(f,3) for f in (min(p[i] for p in v),max(p[i] for p in v))) for i in range(2)])
    if k.startswith("skirt_lace"):
        groups[k]=[[n.index,round(100*c.x,2),round(941-100*c.y,2), [[o.vertex_groups[g.group].name,round(g.weight,4)] for g in o.data.vertices[n.index].groups if not o.vertex_groups[g.group].name.startswith("View")]] for n,c in zip(e.data.vertices,v)]
for b in rig.pose.bones:
    if "lace" in b.name or "skirt" in b.name or b.name in ("head","neck","spine","clavicle_near"):
        print(b.name, round(100*b.head.x,2),round(941-100*b.head.y,2),b.parent.name if b.parent else "-")
print("view rig",aux.name,[(b.group.name if b.group else None,b.data_path) for b in tuple(aux.animation_data.action.layers[0].strips[0].channelbag(aux.animation_data.action_slot).fcurves)[::12]])
(p/"mesh_probe.json").write_text(json.dumps(groups,ensure_ascii=False),"utf8")
