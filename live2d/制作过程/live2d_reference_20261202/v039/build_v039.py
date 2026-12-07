import bpy, math, json
from pathlib import Path
from mathutils import Vector
from math import pi,cos,sin,radians,sqrt
out=Path(__file__).resolve().parent
root=out.parents[2]
target=root/"live2d_reference_puppet_v039.blend"
assert not target.exists()
s=bpy.context.scene
assert Path(bpy.data.filepath)==out/"V038_动作调整前.blend"
assert s.frame_end==37 and s.render.fps==24
rig=next(o for o in s.objects if o.type=="ARMATURE")
p=rig.pose.bones
ad=rig.animation_data
action=ad.action
bag=action.layers[0].strips[0].channelbag(ad.action_slot)
period=37

def channel(name,field,index):
    return bag.fcurves.find(p[name].path_from_id(field),index=index)

def base(n,f,i,t):
    fc=channel(n,f,i)
    return fc.evaluate((t%period)+1) if fc else 0.

def smooth(a,b,x):
    z=min(1.,max(0.,(x-a)/(b-a)))
    return z*z*(3-2*z)

ys=[base("pelvis","location",1,j/16) for j in range(period*16)]
low,high=min(ys),max(ys)
def bend(t):
    return min(1.,max(0.,(high-base("pelvis","location",1,t))/(high-low)))

def scale(t,side):
    q=bend(t+(0 if side=="left" else -.55))
    return 1.+(.0062 if side=="left" else .0053)*q

s.frame_set(1)
pivot=p["pelvis"].bone.head_local.xy
angles={"left":(17.4,30.7),"right":(9.0,16.2)}
legs={}
for side in ("left","right"):
    a,b,f=[p[f"{k}_{side}"] for k in ("thigh","calf","foot")]
    b.bone.inherit_scale="NONE"
    c=next(c for c in b.constraints if c.type=="IK")
    assert not c.use_stretch
    legs[side]=(a.bone.head_local.xy-pivot,f.head.xy.copy(),a.bone.length,b.bone.length)

def pelv(t):
    q=bend(t)
    tilt=radians(1.0-10.05*bend(t-.65))
    sn,cs=sin(tilt),cos(tilt)
    centers=[]
    reach=[]
    for side,(offset,foot,l1,l2) in legs.items():
        start,stop=angles[side]
        f=bend(t-(.7 if side=="right" else 0))
        flex=radians(start+(stop-start)*f)
        reach.append(scale(t,side)*sqrt(l1*l1+l2*l2+2*l1*l2*cos(flex)))
        local=Vector((offset.x*cs-offset.y*sn,offset.x*sn+offset.y*cs))
        centers.append(foot-local)
    a,b=centers
    v=b-a
    d=v.length
    v.normalize()
    along=(reach[0]*reach[0]-reach[1]*reach[1]+d*d)/(2*d)
    up=sqrt(max(0.,reach[0]*reach[0]-along*along))
    pos=a+along*v+up*Vector((-v.y,v.x))
    return pos-pivot,tilt
defs={}
def add(n,field,i,curve,label):
    defs[(n,field,i)]=(curve,label)

def move2(n,curve,label):
    m=rig.data.bones[n].matrix_local.to_3x3().inverted()
    for i in (0,1):
        add(n,"location",i,lambda t,i=i:(m@Vector((*curve(t),0)))[i],label)

# This secondary hip bone tilts the rear contour, while the two leg sockets
# are still positioned by the planted feet and the authored knee angles.
view=bpy.context.view_layer
old=view.objects.active
selected=list(bpy.context.selected_objects)
view.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bone=rig.data.edit_bones.new("idle_rear_hip_lift")
bone.head=(7.53,6.88,0)
bone.tail=(7.53,7.38,0)
bone.parent=rig.data.edit_bones["pelvis"]
bone.align_roll(Vector((0,0,1)))
bpy.ops.object.mode_set(mode="OBJECT")
for o in list(bpy.context.selected_objects):
    o.select_set(False)
for o in selected:
    o.select_set(True)
view.objects.active=old
p=rig.pose.bones
group=rig.data.collections.new("V039｜骨盆与裙摆")
rd=rig.data.bones["idle_rear_hip_lift"]
for collection in tuple(rd.collections):
    collection.unassign(rd)
group.assign(rd)
rd.color.palette="THEME03"

meshes={o.get("layer_id"):o for o in s.objects if o.type=="MESH" and o.get("layer_id")}
pelvis_mesh=meshes["pelvis"]
mask=pelvis_mesh.vertex_groups.new(name=rd.name)
anchor=pelvis_mesh.vertex_groups["pelvis"]
for v in pelvis_mesh.data.vertices:
    x,y,z=pelvis_mesh.matrix_world@v.co
    amount=.79*smooth(6.31,7.01,y)*(1-smooth(7.57,8.6,x))
    if amount>.0001:
        anchor.add([v.index],1-amount,"REPLACE")
        mask.add([v.index],amount,"REPLACE")

loc="待机｜屈膝与骨盆翘起"
for i in (0,1):
    add("pelvis","location",i,lambda t,i=i:pelv(t)[0][i],loc)
add("pelvis","rotation_euler",2,lambda t:pelv(t)[1],loc)
move2(rd.name,lambda t:(-.012*bend(t-1),.148*bend(t-.8)),loc)
for side in legs:
    for part in ("thigh","calf"):
        add(f"{part}_{side}","scale",1,lambda t,side=side:scale(t,side),loc)

add("chest","rotation_euler",2,
    lambda t:base("chest","rotation_euler",2,t)-.55*(pelv(t)[1]-base("pelvis","rotation_euler",2,t)),loc)

cloth="待机｜先翘胯，再抬裙"
def lift(t,delay):
    return bend(t-delay)
for kind,n in (("red_near",5),("lace_near",5),("red_far",4),("lace_far",4)):
    near=kind.endswith("near")
    outer=kind.startswith("red")
    lag=(2.25 if near else 3.05)+(0.65 if not outer else 0.)
    for i in range(1,n+1):
        u=(i-1)/(n-1)
        # Let the left hem swing highest. Shorter travel on the right retains
        # overlap with the forward-facing contour of the right thigh.
        w=(.199-.025*u)*(1.0 if near else .66)* (1.0 if outer else .92)
        for piece,share,dt in (("fold",.41,0.),("hem",.59,.55)):
            name=f"cloth_{kind}_{i:02}_{piece}"
            into_local=rig.data.bones[name].matrix_local.to_3x3().inverted()
            for j in (0,1):
                def value(t,name=name,m=into_local,j=j,w=w,lag=lag,dt=dt,u=u,share=share,near=near,outer=outer):
                    q=lift(t,lag+dt)
                    slide=.18*u**2.1*(1. if near else .16)*(1. if outer else .94)
                    v=m@Vector(((-.076+.087*u-.48*slide)*share*q,(w+.88*slide)*share*q,0.))
                    return v[j]+.25*base(name,"location",j,t)
                add(name,"location",j,value,cloth)
            add(name,"rotation_euler",2,lambda t,n=name,u=u,part=piece,lag=lag:
                .51*base(n,"rotation_euler",2,t)+radians((.35 if part=="fold" else 1.8)*(1-.65*u))*lift(t,lag+.65),cloth)
for n,coef,delay in (("crest_red_near",.115,2.4),("crest_lace_near",.103,3.1),("crest_red_far",.061,3.6)):
    move2(n,lambda t,v=coef,d=delay:(-.019*lift(t,d),v*lift(t,d)),cloth)
for n,coef in (("top_edge",.111),("top_in",.092),("mid_edge",.081),("mid_in",.072),
              ("low_edge",.044),("low_in",.041)):
    move2("lace_return_"+n,lambda t,v=coef:(-.025*lift(t,3.5),v*lift(t,3.5)),cloth)

# Use the same curve timing for hip transforms and the small leg extension.
frames=sorted(set(range(1,period+1,2))|{period+1})
samples={}
for key,(curve,label) in defs.items():
    samples[key]=[(curve((f-1)%period), (curve((f-1)%period+.003)-curve((f-1)%period-.003))/.006) for f in frames]
for key,poses in samples.items():
    n,field,i=key
    label=defs[key][1]
    fc=channel(*key)
    if fc is None:
        p[n].keyframe_insert(data_path=field,index=i,frame=1,group=label)
        fc=channel(*key)
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(frames))
    for j,(f,(value,v)) in enumerate(zip(frames,poses)):
        x,y=float(f),value
        a=frames[j]-frames[j-1] if j else frames[-1]-frames[-2]
        b=frames[j+1]-frames[j] if j<len(frames)-1 else frames[1]-frames[0]
        pt=fc.keyframe_points[j]
        pt.co=(x,y)
        pt.interpolation="BEZIER"
        pt.handle_left_type=pt.handle_right_type="FREE"
        pt.handle_left=(x-a/3,y-v*a/3)
        pt.handle_right=(x+b/3,y+v*b/3)
    if not any(m.type=="CYCLES" for m in fc.modifiers):
        fc.modifiers.new("CYCLES")
    fc.update()

for m in list(s.timeline_markers):
    s.timeline_markers.remove(m)
for f,label in ((1,"起身"),(11,"伸腿、落裙"),(27,"屈膝与翘胯"),(32,"裙摆峰值"),(38,"闭合")):
    s.timeline_markers.new(label,frame=f)
s.name="02｜待机翘胯与裙摆（V039）"
s["联动说明"]="画面右腿屈伸较小。骨盆后侧随屈膝上翘，外裙与衬裙延后抬起。腿骨纵向最大补偿 0.62%。"
action.name="待机｜不等幅屈膝与裙摆 · 37 帧"
action.asset_data.description="左右屈膝幅度不同。固定双足，小幅腿长补偿、骨盆上翘与裙摆迟滞。"
s.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
print("keyed",len(samples),"channels")
