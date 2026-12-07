from collections import Counter
import bpy,json
from pathlib import Path
s=bpy.context.scene
r=next(o for o in s.objects if o.type=="ARMATURE" and not o.name.startswith(("转视角","白衬｜")))
view=next(o for o in s.objects if o.type=="ARMATURE" and o.name.startswith("转视角"))
ob={o.get("layer_id"):o for o in s.objects if o.type=="MESH" and not o.hide_render}
a=ob["arm_near"]
report={}
for f in (1,7,85,137,173,191,192,217,228):
    s.frame_set(f)
    d=bpy.context.evaluated_depsgraph_get()
    parts={}
    for k in ("arm_near","hand_near","torso","neck","head_occlusion_collar","gun"):
        e=ob[k].evaluated_get(d)
        parts[k]=[(100*(e.matrix_world@v.co).x,941-100*(e.matrix_world@v.co).y) for v in e.data.vertices]
    m=next(m for m in a.modifiers if m.type=="ARMATURE" and m.object==view)
    m.show_viewport=False
    d=bpy.context.evaluated_depsgraph_get()
    e=a.evaluated_get(d)
    parts["near_no_view"]=[(100*(e.matrix_world@v.co).x,941-100*(e.matrix_world@v.co).y) for v in e.data.vertices]
    m.show_viewport=True
    report[f]=parts
print("RIG",r.name,[(b.name,tuple(round(v,3) for v in b.head),tuple(round(v,3) for v in b.tail)) for b in r.pose.bones if any(q in b.name for q in ("arm","hand","shoulder","elbow","wrist"))])
print("GROUPS",Counter(a.vertex_groups[g.group].name for v in a.data.vertices for g in v.groups))
print("MOD",[(m.name,m.type) for m in a.modifiers])
print("CURVES",view.animation_data.action.name)
for v in a.data.vertices:
    print("V",v.index,*[tuple(round(x,1) for x in key[v.index]) for key in (report[192]["near_no_view"],report[192]["arm_near"])],[(a.vertex_groups[g.group].name,round(g.weight,2)) for g in v.groups if r.data.bones.get(a.vertex_groups[g.group].name)])
Path(__file__).with_name("pose_probe.json").write_text(json.dumps(report),"utf8")
