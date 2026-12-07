import bpy,json,math
from mathutils import Vector
from pathlib import Path
o=Path(__file__).resolve().parent
r=o.parents[2]
assert Path(bpy.data.filepath)==o/"V042_胸部微调前.blend"
target=r/"live2d_reference_puppet_v043.blend"
assert not target.exists()
s=bpy.context.scene
assert s.frame_end==37 and s.render.fps==24
rig=next(o for o in s.objects if o.type=="ARMATURE")
b=rig.pose.bones["bust"]
ad=rig.animation_data
action=ad.action
bag=action.layers[0].strips[0].channelbag(ad.action_slot)
tracks={(prop,i):bag.fcurves.find(b.path_from_id(prop),index=i) for prop,i in (
    ("location",0),("location",1),("rotation_euler",2),("scale",0),("scale",1))}
assert all(tracks.values())
period=37
basis=b.bone.matrix_local.to_3x3()
inv=basis.inverted()
def eval_at(key,f):
    return tracks[key].evaluate(1+(f-1)%period)
def bump(f,center,rad):
    distance=abs((f-center+period/2)%period-period/2)/rad
    return .5+.5*math.cos(math.pi*distance) if distance<1 else 0
def translation(f):
    world=basis@Vector((eval_at(("location",0),f-1.25),eval_at(("location",1),f-1.25),0))
    # Most of the follow-through is vertical. After the body reaches its low
    # point, let the chest settle a little farther and return once.
    world.x*=1.12
    world.y=2.08*world.y-.025*bump(f,31.7,4.0)+.011*bump(f,35.95,2.65)
    return inv@world
func={
    ("location",0):lambda f:translation(f).x,
    ("location",1):lambda f:translation(f).y,
    ("rotation_euler",2):lambda f:1.62*eval_at(("rotation_euler",2),f-1.38),
    ("scale",0):lambda f:1+1.14*(eval_at(("scale",0),f-.85)-1),
    ("scale",1):lambda f:1+1.25*(eval_at(("scale",1),f-1.0)-1),
}
frames=sorted(set(range(1,38,2))|{38})
samples={key:[(f,f0(f),(f0(f+.004)-f0(f-.004))/.008) for f in frames]
         for key,f0 in func.items()}
for key,data in samples.items():
    c=tracks[key]
    c.keyframe_points.clear()
    c.keyframe_points.add(len(data))
    for idx,(f,x,d) in enumerate(data):
        p=c.keyframe_points[idx]
        lo=f-frames[idx-1] if idx else frames[-1]-frames[-2]
        hi=frames[idx+1]-f if idx<len(frames)-1 else frames[1]-frames[0]
        p.co=(f,x)
        p.interpolation="BEZIER"
        p.handle_left_type=p.handle_right_type="FREE"
        p.handle_left=(f-lo/3.,x-d*lo/3.)
        p.handle_right=(f+hi/3.,x+d*hi/3.)
    c.update()
s.name="02｜待机摆动（V043）"
action.name="待机｜胸部惯性与柔和回弹"
action.asset_data.description="在 V042 待机基础上增强胸部独立骨骼的上下余摆，伏低之后出现一次小幅回弹。"
s.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
print("Rekeyed",len(tracks),"bust curves")
