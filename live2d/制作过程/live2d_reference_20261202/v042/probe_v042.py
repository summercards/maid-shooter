import bpy,json
from pathlib import Path
o=Path(__file__).resolve().parent
s=bpy.context.scene
r=next(x for x in s.objects if x.type=="ARMATURE")
p=r.pose.bones
a=r.animation_data
bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
def row(side):
    th,ca,fo,k=[p[f"{a}_{side}"] for a in ("thigh","calf","foot","knee_guide")]
    return {"hip":list(th.head),"knee":list(ca.head),"ankle":list(fo.head),"guide":list(k.head),
            "lengths":[th.bone.length,ca.bone.length],"rest":[tuple(th.bone.head_local),tuple(ca.bone.head_local)]}
print([(n,[tuple(v) for v in p[n].bone.matrix_local.to_3x3()],
       [(m.type,m.subtarget) for m in p[n].constraints if hasattr(m,"subtarget")],
       [c.array_index for c in bag.fcurves if c.data_path==p[n].path_from_id("location")])
       for n in ("pelvis","thigh_left","calf_left","knee_guide_left","knee_guide_right","foot_left")])
data=[]
for i in range(149):
    s.frame_set(1+i//4,subframe=(i%4)*.25)
    data.append({"frame":1+i/4,**{n:row(n) for n in ("left","right")}})
(o/"原膝部路径.json").write_text(json.dumps(data,indent=2),"utf-8")
