import bpy,json
from mathutils import Vector
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[2]
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v037.blend"
target=root/"live2d_reference_puppet_v041.blend"
assert not target.exists()
s=bpy.context.scene
assert s.frame_end==37 and s.render.fps==24
r=next(o for o in s.objects if o.type=="ARMATURE")
a=r.animation_data
bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
data={}
def add(name,amp,start_hold,end_hold,carry):
    bone=r.pose.bones[name]
    path=bone.path_from_id("location")
    mapped=bone.bone.matrix_local.to_3x3().inverted()@Vector((0,amp,0))
    for i in (0,1):
        track=bag.fcurves.find(path,index=i)
        assert track is not None
        data[(path,i)]=(track,mapped[i],start_hold,end_hold,carry)

def ease(t):
    t=min(1.,max(0.,t))
    return t*t*t*(10+t*(-15+6*t))

def allowance(f,h0,h1,carry):
    rise=ease((f-22)/(h0-22))
    hold=1+carry*ease((f-h0)/(h1-h0))
    fall=ease((38-f)/(38-h1))
    return rise*hold*fall

# Outer cloth leads the lining by about one frame. While the waist starts to
# recover, the extra lift builds slightly to compensate for the original fall.
for fabric,amp,h0,h1,carry,profile in (
    ("red_near",.079,30.0,33.20,.34,(.83,1.,.97,.79,.57)),
    ("lace_near",.073,30.75,33.8,.27,(.80,1.,.95,.79,.58)),
    ("red_far",.050,30.45,33.6,.30,(.62,.94,.93,.64)),
    ("lace_far",.045,31.1,34.0,.25,(.63,.94,.90,.65))):
    for i,factor in enumerate(profile,1):
        stem=f"cloth_{fabric}_{i:02}"
        add(stem+"_fold",amp*factor*.30,h0,h1,carry)
        add(stem+"_hem",amp*factor*.70,h0,h1,carry)
for name,amp,st,en in (("crest_red_near",.031,30.,33.25),("crest_lace_near",.027,30.75,33.8),
                       ("crest_red_far",.018,30.45,33.6)):
    add(name,amp,st,en,.25)
for name,amp in (("top_edge",.049),("top_in",.042),("mid_edge",.034),("mid_in",.032),
                 ("low_edge",.016),("low_in",.017)):
    add("lace_return_"+name,amp,30.9,33.7,.25)

frames=list(range(22,39))
for track,amp,h0,h1,carry in data.values():
    record={}
    previous={int(k.co.x):k for k in track.keyframe_points}
    for f in frames:
        k=previous.get(f)
        if k and f==22:
            slope=(k.handle_right.y-k.co.y)/(k.handle_right.x-k.co.x)
        elif k and f==38:
            slope=(k.co.y-k.handle_left.y)/(k.co.x-k.handle_left.x)
        else:
            slope=(track.evaluate(f+.003)-track.evaluate(f-.003))/.006
        v=allowance(f,h0,h1,carry)
        derivative=(allowance(f+.003,h0,h1,carry)-allowance(f-.003,h0,h1,carry))/.006
        record[f]=(track.evaluate(f)+amp*v,slope+amp*derivative)
    for k in list(track.keyframe_points):
        if 22<k.co.x<38:
            track.keyframe_points.remove(k,fast=True)
    for f in frames[1:-1]:
        track.keyframe_points.insert(frame=f,value=record[f][0],options={"FAST"})
    for p in track.keyframe_points:
        f=int(p.co.x)
        if f not in record:
            continue
        y,m=record[f]
        left=p.handle_left[:]
        right=p.handle_right[:]
        p.co.y=y
        p.interpolation="BEZIER"
        p.handle_left_type=p.handle_right_type="FREE"
        p.handle_left=left if f==22 else (f-1/3,y-m/3)
        p.handle_right=right if f==38 else (f+1/3,y+m/3)
    track.update()
s.name="02｜待机摆动（V041）"
a.action.name="待机｜V037 原动作与裙摆高位余摆"
a.action.asset_data.description="身体在第 28 帧伏低，里外裙摆在约第 31–34 帧维持高位，再于循环前回落。"
s.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
(out/"改动曲线.json").write_text(json.dumps([[p,i] for p,i in data],ensure_ascii=False,indent=2),"utf-8")
