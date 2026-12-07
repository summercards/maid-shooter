import bpy,json,math
from pathlib import Path
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v038.blend"
s=bpy.context.scene
assert s.frame_end==37
r=next(o for o in s.objects if o.type=="ARMATURE")
data={}
for side in ("left","right"):
    thigh,calf,foot=[r.pose.bones[f"{k}_{side}"] for k in ("thigh","calf","foot")]
    assert next(c for c in calf.constraints if c.type=="IK").use_stretch==False
    assert not any(c.type=="STRETCH_TO" for b in (thigh,calf) for c in b.constraints)
    end=0.
    scale_error=0.
    bend=[]
    for i in range(149):
        s.frame_set(1+i//4,subframe=(i%4)*.25)
        end=max(end,(calf.tail-foot.head).length*100)
        scale_error=max(scale_error,*[abs((b.tail-b.head).length/b.bone.length-1) for b in (thigh,calf)])
        bend.append(math.degrees((thigh.tail-thigh.head).angle(calf.tail-calf.head)))
    assert end<.065 and scale_error<.000002
    data[side]={"ankle_error_px":end,"bone_scale_error":scale_error,"bend_range":[min(bend),max(bend)]}
print(json.dumps(data))
