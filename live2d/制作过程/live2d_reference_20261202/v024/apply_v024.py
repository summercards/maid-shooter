from pathlib import Path
from mathutils import Matrix, Vector
from math import radians
from bpy_extras.object_utils import world_to_camera_view
import bpy, json

out=Path(__file__).resolve().parent
root=out.parents[2]
source=root/"live2d_reference_puppet_v023.blend"
target=root/"live2d_reference_puppet_v024.blend"
assert Path(bpy.data.filepath)==source and not target.exists()
s=bpy.context.scene
s.frame_set(1)
cam=s.camera
w,h=s.render.resolution_x,s.render.resolution_y
obj={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
rig=next(o for o in s.objects if o.type=="ARMATURE")
assert obj["skirt_back"].location.z < obj["skirt_lace_back"].location.z < obj["leg_left"].location.z < obj["skirt_lace"].location.z
def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)
def project(pt):
    p=world_to_camera_view(s,cam,pt)
    return Vector((p.x*w,(1-p.y)*h))
def offset_points(o,deltas):
    A=project(o.matrix_world@Vector((0,0,0)))
    x=project(o.matrix_world@Vector((1,0,0)))-A
    y=project(o.matrix_world@Vector((0,1,0)))-A
    basis=Matrix((x,y)).transposed()
    inv=basis.inverted()
    edited=0
    for v in o.data.vertices:
        span=Vector(deltas[v.index])
        if span.length>1.e-5:
            v.co.xy+=inv@span
            edited+=1
    o.data.update()
    return edited
rear=obj["skirt_lace_back"]
front=obj["skirt_lace"]
fitted=json.loads((out/"fitted_cloth_offsets.json").read_text("utf8"))
edited={o.get("layer_id"):offset_points(o,fitted[o.get("layer_id")]) for o in (rear,front)}
rear["后衬转折"]="画面左侧内收至前衬后方，中心褶边仍接后摆"
front["前衬转折"]="画面左侧下缘向大腿方向收回，形成连续的折返外轮廓"

action=rig.animation_data.action
bone=rig.pose.bones["bust"]
assert bone.parent.name=="chest" and bone.rotation_mode=="XYZ"
assert len(bone.constraints)==0
frames=[1.,2.,3.,4.5,5.45,6.35,7.95,8.8,9.65,10.7,11.5,12.3,13.]
x=[0.,.001,.008,.025,.027,.011,-.026,-.022,-.006,.009,.004,0.,0.]
y=[0.,.006,.032,.080,.071,.014,-.105,-.090,-.021,.029,.014,0.,0.]
z=[radians(a) for a in [0.,-.34,-2.,-6.15,-5.5,-2.1,6.3,6.75,2.3,-2.05,-.50,0.,0.]]
# Piecewise cubic interpolation with a zero slope at directional reversals and at the loop join.
def slopes(xs,ys):
    seg=[right-left for left,right in zip(xs,xs[1:])]
    d=[(right-left)/step for left,right,step in zip(ys,ys[1:],seg)]
    slopes=[0.]
    for h0,h1,d0,d1 in zip(seg,seg[1:],d,d[1:]):
        if d0*d1<=0:
            slopes.append(0.)
        else:
            a,b=2*h1+h0,h1+2*h0
            slopes.append((a+b)/(a/d0+b/d1))
    return slopes+[0.]
def set_curve(kind,axis,values):
    fc=action.fcurves.find(bone.path_from_id(kind),index=axis)
    assert fc is not None and not fc.modifiers
    for key in reversed(list(fc.keyframe_points)):
        fc.keyframe_points.remove(key,fast=True)
    fc.keyframe_points.add(len(frames))
    derivative=slopes(frames,values)
    for i,pt in enumerate(fc.keyframe_points):
        f,value,d=frames[i],values[i],derivative[i]
        left=((f-frames[i-1])/3.) if i else (frames[1]-f)/3.
        right=((frames[i+1]-f)/3.) if i+1<len(frames) else (f-frames[i-1])/3.
        pt.co=(f,value)
        pt.interpolation="BEZIER"
        pt.handle_left_type=pt.handle_right_type="FREE"
        pt.handle_left=(f-left,value-d*left)
        pt.handle_right=(f+right,value+d*right)
    fc.update()
set_curve("location",0,x)
set_curve("location",1,y)
set_curve("rotation_euler",2,z)
s["衬裙搭接"]="后衬左边收进，前衬末端回折，保留前后裙骨蒙皮"
s["胸部回弹"]="沿用 bust 独立蒙皮骨，位移与旋转错拍，主回弹后有一次幅度较小的回摆"
s.name="Live2D｜背面射击循环 v024"
s.frame_set(1)
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
(out/"edits_v024.json").write_text(json.dumps({"mesh_vertices_edited":edited,"bust_keys":dict(x=x,y=y,z=z,frames=frames)},indent=2),"utf8")

render=out/"renders"
render.mkdir(exist_ok=True)
def draw(f,name):
    s.frame_set(f)
    s.render.filepath=str(render/name)
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    draw(f,f"frame_{f:02d}.png")
rear.hide_render=True
for f in (1,5,6,8,9,12):
    draw(f,f"without_rear_{f:02d}.png")
rear.hide_render=False


