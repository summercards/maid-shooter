import bpy, json, math
from pathlib import Path
from mathutils import Vector
from math import pi,sin,cos,radians,degrees
out=Path(__file__).resolve().parent
root=out.parents[2]
assert Path(bpy.data.filepath)==out/"V036_优化前现场.blend"
target=root/"live2d_reference_puppet_v037.blend"
assert not target.exists()
shoot=next(s for s in bpy.data.scenes if s.frame_end==12)
scene=next(s for s in bpy.data.scenes if s.frame_end==96)
assert bpy.context.scene==scene
rig=next(o for o in scene.objects if o.type=="ARMATURE")
scene.frame_set(1)
poses=rig.pose.bones
neutral={b.name:b.matrix_basis.copy() for b in poses}
animation=rig.animation_data
animation.action=None
for b in poses:
    b.matrix_basis=neutral[b.name]
action=bpy.data.actions.new("待机｜参考摆动与呼吸 · 37 帧")
action.use_fake_user=True
action.asset_mark()
action.asset_data.description="背视待机，192 帧参考的开头稳定镜头中取一轮。骨盆和肩背起落，双脚固定，裙摆和垂带有迟滞。"
for tag in ("Idle","Live2D","V037"):
    action.asset_data.tags.new(tag)
animation.action=action
cfg=json.loads((out/"参考周期拟合.json").read_text("utf-8"))
data=cfg["coefficients"]
period=cfg["period"]
phase_offset=8.0
scale=cfg["ratio"]/100
def phase(t):
    return 2*pi*(t+phase_offset)/period
def ref(name,t,delay=0):
    angle=phase(t-delay)
    h=[1.,sin(angle),cos(angle),sin(angle*2),cos(angle*2),sin(angle*3),cos(angle*3)]
    values=[sum(w*coeff[j] for w,coeff in zip(h,data[name])) for j in (0,1)]
    return Vector((values[0]*scale,-values[1]*scale))
def weight(t,delay=0):
    a=phase(t-delay)
    return cos(a)+.19*sin(2*a-.3)
def sway(t,delay=0):
    a=phase(t-delay)
    return sin(a)+.12*sin(2*a+.35)
def clamp(x,c):
    return max(-c,min(x,c))
def hip(t):
    v=ref("waist",t)
    return (.87*v.x+.025*sway(t),.89*v.y)
def hip_angle(t):
    return .48*weight(t,2)-.59*sway(t,1)
def torso_amount(t):
    pelvis=hip(t)
    sh=ref("shoulder",t)
    return (.69*sh.x-pelvis[0]*.63,.92*sh.y-pelvis[1])
def chest_angle(t):
    return degrees(clamp(torso_amount(t)[1]/2.38,.15))-hip_angle(t)
def head_rel(t):
    return ref("head",t,1)-ref("shoulder",t)
def elbow_rel(t):
    return ref("elbow",t)-ref("shoulder",t)

channels={}
def prop(n,path,i,curve,grp):
    assert n in poses and (n,path,i) not in channels
    channels[(n,path,i)]=(curve,grp)
def rotate(n,c,grp):
    b=rig.data.bones[n]
    axis=b.matrix_local.to_3x3() @ Vector((0,0,1))
    assert axis.z>.99,(n,axis)
    prop(n,"rotation_euler",2,lambda t:radians(c(t)),grp)
def translate(n,c,grp):
    world_to_bone=rig.data.bones[n].matrix_local.to_3x3().inverted()
    def vec(t):
        x,y=c(t)
        return world_to_bone@Vector((x,y,0))
    for i in (0,1):
        prop(n,"location",i,lambda t,i=i:vec(t)[i],grp)

center="待机｜骨盆、胸背与头部"
translate("pelvis",hip,center)
rotate("pelvis",hip_angle,center)
translate("chest",lambda t:(.34*torso_amount(t)[0],.06*torso_amount(t)[1]),center)
rotate("chest",chest_angle,center)
translate("neck",lambda t:(clamp(.34*head_rel(t).x,.035),clamp(.31*head_rel(t).y,.044)),center)
rotate("neck",lambda t:-.34*chest_angle(t)+.29*sway(t,2),center)
rotate("head",lambda t:-.39*chest_angle(t-1)-.43*sway(t,2),center)
translate("bust",lambda t:(.021*sway(t,3),-.014*sway(t,3)+.016*weight(t,4)),center)
rotate("bust",lambda t:-.95*sway(t,3)+.67*weight(t,4),center)
prop("bust","scale",0,lambda t:-.020*weight(t,2),center)
prop("bust","scale",1,lambda t:-.013*weight(t,3),center)

support="待机｜双脚支撑、膝肘"
for n,ph in (("left",1),("right",-1)):
    def knee(t,n=n,sign=ph):
        v=ref("knee_"+n,t)
        return (.79*v.x+.014*sign*weight(t,1),.64*v.y)
    translate("knee_guide_"+n,knee,support)
rotate("arm_upper_near",lambda t:1.16*sway(t,1)+degrees(clamp(.34*elbow_rel(t).y/1.01,.074))-.22*chest_angle(t),support)
rotate("arm_fore_near",lambda t:-1.43*sway(t,2)-.43*chest_angle(t),support)
rotate("hand_near",lambda t:-.18*chest_angle(t)+.80*sway(t,1),support)

hair="待机｜发束与头饰"
for n,d,k in (("hair_back",3,-1.9),("hair_front",2,1.2),("hair_fringe_bend",3,1.0),
              ("hair_fringe_tips",5,2.55),("hair_side_bend",3,-1.1),("hair_side_tips",6,-2.85),
              ("hair_bow",3,-.86),("hair_bow_loop_L",4,.8),("hair_bow_loop_R",4,-.75),
              ("hair_bow_tail_L",6,2.),("hair_bow_tail_R",7,2.4)):
    rotate(n,lambda t,d=d,k=k:k*sway(t,d),hair)

bow="待机｜腰结缎带"
for n,d,k in (("waist_bow_left",3,-3.6),("waist_bow_left_tip",5,-6.4),("waist_bow_right",3,2.7)):
    rotate(n,lambda t,d=d,k=k:k*sway(t,d),bow)
rotate("waist_bow_drop",lambda t:-1.8-1.46*sway(t,4),bow)
rotate("waist_bow_drop_tip",lambda t:-2.5-1.9*sway(t,6),bow)

cloth="待机｜裙摆与衬裙"
# Allow a small independent hem drift in the idle rig. The rest transforms
# remain identical and the firing scene keeps its original connected chain.
view_layer=bpy.context.view_layer
original_active=view_layer.objects.active
selected=[o for o in bpy.context.selected_objects]
rig.select_set(True)
view_layer.objects.active=rig
bpy.ops.object.mode_set(mode="EDIT")
for edit_bone in rig.data.edit_bones:
    if edit_bone.name.startswith(("cloth_red_","cloth_lace_")) and edit_bone.name.endswith("_hem"):
        edit_bone.use_connect=False
bpy.ops.object.mode_set(mode="OBJECT")
for o in bpy.context.selected_objects:
    o.select_set(False)
for o in selected:
    o.select_set(True)
view_layer.objects.active=original_active
poses=rig.pose.bones
def falling(t,k,idx,count):
    # When the waist drops, the left hem is carried up by inertia and then
    # settles. The part at the right thigh mostly moves with the body.
    side=(idx-1)/(count-1)
    d=(0.65 if k.startswith("red") else 1.15)+(1.2 if k.endswith("far") else 0)
    left=ref("hem_near_left",t,d).y-hip(t)[1]
    right=ref("hem_near_right",t,d).y-hip(t)[1]
    return ((1-side)**1.58*left+side**1.15*right)*(.92 if k.endswith("near") else .36)
for k,count in (("red_near",5),("lace_near",5),("red_far",4),("lace_far",4)):
    for i in range(1,count+1):
        b=f"cloth_{k}_{i:02}"
        side=(i-1)/(count-1)
        translate(b+"_fold",lambda t,k=k,i=i,n=count,s=side:
                             (.032*(s-.5)*sway(t,3), (.45-.17*s)*falling(t,k,i,n)),cloth)
        translate(b+"_hem",lambda t,k=k,i=i,n=count,s=side:
                             (.036*(s-.5)*sway(t,5), (.47+.06*s)*falling(t,k,i,n)),cloth)
        rotate(b+"_fold",lambda t,s=side:(.52+1.23*s)*sway(t,2),cloth)
        rotate(b+"_hem",lambda t,s=side:-(.8+1.45*s)*sway(t,4),cloth)
for role,power in (("crest_red_near",.29),("crest_lace_near",.30),("crest_red_far",.21)):
    translate(role,lambda t,k=power:(.002*sway(t,3),k*falling(t,"red_near",2,5)),cloth)
for n in ("top_edge","top_in","mid_edge","mid_in","low_edge","low_in"):
    influence=.29 if n.startswith("top") else (.23 if n.startswith("mid") else .10)
    translate("lace_return_"+n,lambda t,v=influence:(-.014*v*sway(t,4),v*falling(t,"lace_near",1,5)),cloth)

frames=sorted(set(range(1,period+1,3)) | {period+1})
for (bone,path,i),(curve,group) in channels.items():
    pb=poses[bone]
    initial=getattr(pb,path)[i]
    for fx in frames:
        getattr(pb,path)[i]=initial+curve((fx-1)%period)
        pb.keyframe_insert(data_path=path,index=i,frame=fx,group=group)
bag=action.layers[0].strips[0].channelbag(animation.action_slot)
for (bone,path,i),(curve,group) in channels.items():
    fc=bag.fcurves.find(poses[bone].path_from_id(path),index=i)
    for n,p in enumerate(fc.keyframe_points):
        t=(p.co.x-1)%period
        velocity=(curve(t+.003)-curve(t-.003))/.006
        gaps=(frames[n]-frames[n-1] if n else frames[-1]-frames[-2],
              frames[n+1]-frames[n] if n<len(frames)-1 else frames[1]-frames[0])
        x,y=p.co
        p.interpolation="BEZIER"
        p.handle_left_type=p.handle_right_type="FREE"
        p.handle_left=(x-gaps[0]/3,y-velocity*gaps[0]/3)
        p.handle_right=(x+gaps[1]/3,y+velocity*gaps[1]/3)
    fc.modifiers.new("CYCLES")
    fc.update()
scene.frame_start=1
scene.frame_end=period
scene.frame_preview_start=1
scene.frame_preview_end=period
scene.use_preview_range=False
for marker in list(scene.timeline_markers):
    scene.timeline_markers.remove(marker)
for f,label in ((1,"抬升开始"),(11,"肩背高点"),(19,"裙摆余摆"),(28,"屈膝低点"),(38,"循环闭合")):
    scene.timeline_markers.new(label,frame=f)
scene.name="02｜待机摆动（V037）"
scene["循环范围"]="1–37 帧，24 fps，第 38 帧为闭合姿势。"
scene["动画说明"]="依据参考视频背视稳定段的 37 帧周期，以脚底为支撑，重做重心、肩背和裙摆。"
scene.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
print("new curves",len(bag.fcurves),"frame range",scene.frame_start,scene.frame_end)
