import bpy,json,math
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parent
root=out.parents[2]
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v037.blend"
dest=root/"live2d_reference_puppet_v040.blend"
assert not dest.exists()
s=bpy.context.scene
assert s.frame_end==37 and s.name.startswith("02")
rig=next(o for o in s.objects if o.type=="ARMATURE")
ad=rig.animation_data
bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
changes={}
def add(name,amp,peak):
    b=rig.pose.bones[name]
    path=b.path_from_id("location")
    weights=b.bone.matrix_local.to_3x3().inverted()@Vector((0,amp,0))
    for i in (0,1):
        fc=bag.fcurves.find(path,index=i)
        assert fc and all(key.interpolation=="BEZIER" for key in fc.keyframe_points)
        changes[(path,i)]=(fc,weights[i],peak)

# A single easing envelope over the descent and the rebound.
# Its value and velocity vanish before frame 22 and after frame 34.
def lift(frame,peak):
    if frame<=22 or frame>=34:
        return 0.,0.
    if frame<=peak:
        t=(frame-22)/(peak-22)
        speed=1/(peak-22)
    else:
        t=(34-frame)/(34-peak)
        speed=-1/(34-peak)
    value=t*t*t*(10+t*(-15+6*t))
    derivative=30*t*t*(1-t)*(1-t)*speed
    return value,derivative

for fabric, amount, peak, profile in (
        ("red_near",.091,28.4,(.73,1.,.97,.79,.57)),
        ("lace_near",.078,28.9,(.70,1.,.95,.79,.58)),
        ("red_far",.058,29.1,(.62,.94,.93,.64)),
        ("lace_far",.052,29.5,(.63,.94,.90,.65))):
    for i,factor in enumerate(profile,1):
        stem=f"cloth_{fabric}_{i:02d}"
        add(stem+"_fold",amount*factor*.31,peak)
        add(stem+"_hem",amount*factor*.69,peak)
for role,amount,peak in (("crest_red_near",.030,28.4),("crest_lace_near",.028,28.9),("crest_red_far",.018,29.1)):
    add(role,amount,peak)
for name,amount in (("top_edge",.048),("top_in",.041),("mid_edge",.032),
                    ("mid_in",.030),("low_edge",.017),("low_in",.017)):
    add("lace_return_"+name,amount,29.2)

for fc,amp,peak in changes.values():
    for p in fc.keyframe_points:
        x=p.co.x
        g,dg=lift(x,peak)
        if g==0 and dg==0:
            continue
        a=p.handle_left[:]
        b=p.handle_right[:]
        p.co.y+=amp*g
        p.handle_left.y=a[1]+amp*(g+(a[0]-x)*dg)
        p.handle_right.y=b[1]+amp*(g+(b[0]-x)*dg)
    fc.update()

s.name="02｜待机摆动（V040）"
ad.action.name="待机｜V037 原动作与下沉时裙摆轻扬"
ad.action.asset_data.description="V037 待机，22–34 帧局部增加少量外裙及衬裙上摆。"
s.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)=={"FINISHED"}
(out/"改动曲线.json").write_text(json.dumps([[path,i] for path,i in changes],ensure_ascii=False,indent=2),"utf-8")
