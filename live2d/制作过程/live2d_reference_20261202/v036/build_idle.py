import bpy, json, math
from pathlib import Path
from mathutils import Vector
from math import pi,sin,cos,radians

out=Path(__file__).resolve().parent
root=out.parents[2]
assert Path(bpy.data.filepath)==out/"V035_待机制作前.blend"
target=root/"live2d_reference_puppet_v036.blend"
assert not target.exists()
shoot=bpy.context.scene
shoot.frame_set(1)
shoot.name="01｜射击循环（V035）"
source=next(o for o in shoot.objects if o.type=="ARMATURE")
old_action=source.animation_data.action
old_action.use_fake_user=True
assert bpy.ops.scene.new(type="FULL_COPY")=={"FINISHED"}
idle=bpy.context.scene
idle.name="02｜待机呼吸（V036）"
rig=next(o for o in idle.objects if o.type=="ARMATURE")
assert rig!=source and rig.data!=source.data
mesh={o.get("layer_id",o.name):o for o in idle.objects if o.type=="MESH"}
for o in mesh.values():
    for mod in o.modifiers:
        if mod.type=="ARMATURE":
            assert mod.object==rig, (o.name,mod.object)
for c in (c for b in rig.pose.bones for c in b.constraints):
    assert c.target!=source, (c,c.target)
bursts=[o for o in idle.objects if o.type=="MESH" and o.name.startswith("flash_")]
assert len(bursts)==2
for o in bursts:
    o.hide_render=True
    o.hide_viewport=True
idle.frame_start=1
idle.frame_end=96
idle.frame_preview_start=1
idle.frame_preview_end=96
idle.use_preview_range=False

idle.frame_set(1)
bpy.context.view_layer.update()
p=rig.pose.bones
at_rest={b.name:b.matrix_basis.copy() for b in p}
animation=rig.animation_data
animation.action=None
for b in p:
    b.matrix_basis=at_rest[b.name]
animation.action=bpy.data.actions.new("待机｜缓慢呼吸与余摆 · 4 秒")
action=animation.action
action.use_fake_user=True
action.asset_mark()
action.asset_data.description="24 fps，96 帧循环，肩背呼吸带动发束、腰结和裙摆，双脚保持支撑。第 97 帧为相同的闭合姿势。"
for tag in ("Live2D","Idle","Loop","V036"):
    action.asset_data.tags.new(tag)

duration=96.0
def breath(t):
    phase=2*pi*t/duration
    phase+=.68*(1-cos(phase))/2-.10*sin(2*phase)
    return .5-.5*cos(phase)
def inhale(t,delay=0):
    return breath(t-delay)-breath(-delay)
def sway(t,period_phase=0):
    t=2*pi*t/duration
    return sin(t+period_phase)-sin(period_phase)
def follow(t,delay=0):
    # Cloth follows both the breathing displacement and its velocity.
    ph=2*pi*(t-delay)/duration
    bias=-2*pi*delay/duration
    return .68*(sin(ph)-sin(bias))+.15*(sin(2*ph+.16)-sin(2*bias+.16))
channels={}

def prop(bone,path,index,curve,group):
    assert bone in p
    key=(bone,path,index)
    assert key not in channels
    channels[key]=(curve,group)

def rotate(bone,curve,group):
    assert p[bone].rotation_mode=="XYZ", (bone,p[bone].rotation_mode)
    local_z=rig.data.bones[bone].matrix_local.to_3x3()@Vector((0,0,1))
    assert local_z.z>.997,(bone,local_z)
    prop(bone,"rotation_euler",2,lambda t:radians(curve(t)),group)

def translate(bone,curve,group):
    # Convert drawing-plane offsets into the axes of the existing pose bone.
    transform=rig.data.bones[bone].matrix_local.to_3x3().inverted()
    def offset(t):
        return transform@Vector((*curve(t),0))
    for i in (0,1):
        prop(bone,"location",i,lambda t,i=i:offset(t)[i],group)

body="待机｜躯干呼吸与重心"
translate("pelvis",lambda t:(.017*sway(t,-.19),.010*inhale(t,3)),body)
rotate("pelvis",lambda t:.29*sway(t,-.45),body)
translate("chest",lambda t:(-.018*inhale(t)+.009*sway(t,.3),.026*inhale(t)),body)
rotate("chest",lambda t:1.46*inhale(t)-.24*sway(t,.25),body)
translate("bust",lambda t:(.014*inhale(t,4),-.019*inhale(t,4)+.005*follow(t,8)),body)
rotate("bust",lambda t:-.62*inhale(t,4)+.32*follow(t,7),body)
prop("bust","scale",0,lambda t:.028*inhale(t,3),body)
prop("bust","scale",1,lambda t:.016*inhale(t,4),body)
rotate("neck",lambda t:-.44*inhale(t,2)+.29*sway(t,-.08),body)
rotate("head",lambda t:-.70*inhale(t,4)-.28*sway(t,-.45),body)
support="待机｜肩肘放松"
rotate("arm_upper_near",lambda t:-.22*inhale(t,4)+.27*sway(t,-.4),support)
rotate("arm_fore_near",lambda t:.35*inhale(t,5)-.22*sway(t,-.33),support)

hair="待机｜刘海与耳侧发束"
for bone,delay,amplitude in (
    ("hair_back",12,-1.08),("hair_front",8,.55),
    ("hair_fringe_bend",10,.56),("hair_fringe_tips",14,1.22),
    ("hair_side_bend",12,-.62),("hair_side_tips",17,-1.48),
):
    rotate(bone,lambda t,d=delay,k=amplitude:k*follow(t,d),hair)
ribbons="待机｜蝴蝶结与垂带"
for bone,delay,amplitude in (
    ("hair_bow",11,-.46),("hair_bow_loop_L",13,.55),("hair_bow_loop_R",13,-.46),
    ("hair_bow_tail_L",17,1.3),("hair_bow_tail_R",19,1.55),
    ("waist_bow_left",12,-1.45),("waist_bow_left_tip",17,-2.65),
    ("waist_bow_right",14,1.05),("waist_bow_drop",16,-.88),("waist_bow_drop_tip",20,-1.7),
):
    rotate(bone,lambda t,d=delay,k=amplitude:k*follow(t,d),ribbons)
fabric="待机｜外裙与衬裙"
for k,n,delay in (("red_near",5,10),("lace_near",5,13),("red_far",4,14),("lace_far",4,17)):
    for idx in range(1,n+1):
        panel=f"cloth_{k}_{idx:02}"
        mid=(n+1)/2
        # The left lining return is calibrated to a small shared motion.
        weight=.44 if idx==1 else (.85 if idx==n else 1.)
        direction=1 if idx>=mid else -1
        lift=(.38 if k.startswith("lace") else .52)*weight
        hem=(.95 if k.startswith("lace") else 1.24)*weight
        rotate(panel+"_fold",lambda t,d=delay+abs(idx-mid)*1.3,g=lift,h=direction:
                          h*g*follow(t,d),fabric)
        rotate(panel+"_hem",lambda t,d=delay+5+abs(idx-mid),g=hem,h=direction:
                          h*g*follow(t,d),fabric)

rest={}
for (bone,path,index),(curve,group) in channels.items():
    pb=p[bone]
    rest[(bone,path,index)]=getattr(pb,path)[index]
    for frame in range(1,98,4):
        getattr(pb,path)[index]=rest[(bone,path,index)]+curve((frame-1)%96)
        pb.keyframe_insert(data_path=path,index=index,frame=frame,group=group)

bag=action.layers[0].strips[0].channelbag(animation.action_slot)
for (bone,path,index),(curve,group) in channels.items():
    fc=bag.fcurves.find(p[bone].path_from_id(path),index=index)
    assert fc is not None
    for key in fc.keyframe_points:
        x,y=key.co
        t=(x-1)%96
        speed=(curve(t+.005)-curve(t-.005))/.01
        key.interpolation="BEZIER"
        key.handle_left_type=key.handle_right_type="FREE"
        key.handle_left=(x-4/3,y-speed*4/3)
        key.handle_right=(x+4/3,y+speed*4/3)
    fc.modifiers.new("CYCLES")
    fc.update()

for marker in list(idle.timeline_markers):
    idle.timeline_markers.remove(marker)
for f,label in ((1,"呼吸起点"),(37,"吸气顶点"),(61,"缓慢呼气"),(97,"闭合姿势")):
    idle.timeline_markers.new(label,frame=f)
idle["动画说明"]="待机｜4 秒慢呼吸。胸背和肩肘起伏，发梢及衣料迟半拍。鞋底保持固定。"
idle["循环范围"]="1–96 帧，24 fps。第 97 帧是闭合姿势。"
idle.frame_set(1)
assert source.animation_data.action==old_action
assert shoot.frame_start==1 and shoot.frame_end==12
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
print(json.dumps({"scene":idle.name,"action":action.name,"paths":len(bag.fcurves),"period_frames":96,
                  "fps":idle.render.fps,"source_action":old_action.name},ensure_ascii=True))
