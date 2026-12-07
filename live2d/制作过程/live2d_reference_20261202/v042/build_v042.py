import bpy,json,math
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parent
root=out.parents[2]
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v041.blend"
target=root/"live2d_reference_puppet_v042.blend"
assert not target.exists()
s=bpy.context.scene
assert s.frame_end==37 and s.render.fps==24
r=next(o for o in s.objects if o.type=="ARMATURE")
ad=r.animation_data
bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
p=r.pose.bones
drop=.105
def fcurve(n,i):
    return bag.fcurves.find(p[n].path_from_id("location"),index=i)
def ease(value):
    t=max(0.,min(1.,value))
    return t*t*(3-2*t)
def knee_drop(side,fr):
    f=1+(fr-1)%37
    ff=math.floor(f)
    s.frame_set(ff,subframe=f-ff)
    thigh=p[f"thigh_{side}"]
    ratio=thigh.length/thigh.bone.length
    # Keep some of the lowering in the knee when the thigh is already short.
    # Near the stretched pose, lower the pelvis more than the knee.
    return drop*(.21+.64*(1-ease((ratio-.932)/.132)))
pack=[]
for side in ("left","right"):
    name=f"knee_guide_{side}"
    basis=p[name].bone.matrix_local.to_3x3().inverted()@Vector((0,-1,0))
    for i in (0,1):
        fc=fcurve(name,i)
        assert fc is not None
        rows=[]
        for key in fc.keyframe_points:
            x=key.co.x
            v=knee_drop(side,x)
            speed=(knee_drop(side,x+.005)-knee_drop(side,x-.005))/.01
            rows.append((basis[i]*v,basis[i]*speed))
        pack.append((fc,rows))
pelvis=p["pelvis"]
d=pelvis.bone.matrix_local.to_3x3().inverted()@Vector((0,-drop,0))
assert abs(d.x)<1e-7 and abs(d.z)<1e-7
fc=fcurve("pelvis",1)
pack.append((fc,[(d.y,0.) for _ in fc.keyframe_points]))
for fc,rows in pack:
    for key,(v,speed) in zip(fc.keyframe_points,rows):
        a,b=key.handle_left[:],key.handle_right[:]
        x=key.co.x
        key.co.y+=v
        key.handle_left.y=a[1]+v+(a[0]-x)*speed
        key.handle_right.y=b[1]+v+(b[0]-x)*speed
    fc.update()
s.name="02｜待机摆动（V042）"
ad.action.name="待机｜V041 时序与上身整体下移"
ad.action.asset_data.description="膝上动作整体下移 10.5 像素。上下身原曲线节奏保留，独立微调膝导向以减少伸长。"
s.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
(out/"改动曲线.json").write_text(json.dumps([[fc.data_path,fc.array_index] for fc,rows in pack],ensure_ascii=False,indent=2),"utf-8")
