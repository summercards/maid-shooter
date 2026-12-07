import bpy,math,json
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parent
root=out.parents[2]
src=out/"V043_转视角前现场.blend"
assert Path(bpy.data.filepath)==src
target=root/"live2d_reference_puppet_v044.blend"
assert not target.exists()
idle=next(s for s in bpy.data.scenes if s.frame_end==37)
assert bpy.context.scene==idle
idle.frame_set(28)
assert bpy.ops.scene.new(type="FULL_COPY")=={"FINISHED"}
scene=bpy.context.scene
assert scene!=idle
scene.name="03｜镜头左移・右后到正背（V044）"
scene.frame_start=1
scene.frame_end=228
scene.frame_preview_start=1
scene.frame_preview_end=228
scene.use_preview_range=False
for m in list(scene.timeline_markers):
    scene.timeline_markers.remove(m)
for f,l in ((1,"右后视起点"),(76,"镜头持续左移"),(143,"接近正背"),(192,"正背到位"),(228,"待机继续")):
    scene.timeline_markers.new(l,frame=f)
scene.frame_set(28)
rig=next(o for o in scene.objects if o.type=="ARMATURE")
src_rig=next(o for o in idle.objects if o.type=="ARMATURE")
assert rig!=src_rig
a=rig.animation_data
bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
assert all(any(m.type=="CYCLES" for m in f.modifiers) for f in bag.fcurves)
cam=scene.camera
assert cam.data.type=="ORTHO" and Vector(cam.rotation_euler).length<1e-7
assert cam.data.ortho_scale==idle.camera.data.ortho_scale
X0=cam.location.x
Y0=cam.location.y
w,h=scene.render.resolution_x,scene.render.resolution_y
ppu=w/cam.data.ortho_scale

def ease(a,b,x):
    t=max(0.,min(1.,(x-a)/(b-a)))
    return t*t*(3-2*t)
def interpolate(x,anchors):
    for (x0,y0),(x1,y1) in zip(anchors[:-1],anchors[1:]):
        if x<=x1:return y0+(x-x0)*(y1-y0)/(x1-x0)
    x0,y0=anchors[-2];x1,y1=anchors[-1]
    return y1+(x-x1)*(y1-y0)/(x1-x0)
def clamp(x,amount=1):
    return max(-amount,min(amount,x))
def mix(a,b,n):
    return a+(b-a)*n
def screen(p):
    return Vector(((p.x-X0)*ppu+w*.5, h*.5-(p.y-Y0)*ppu))

def lower_field(x,y):
    upper=1-ease(350,552,y)
    knee=ease(365,527,y)*(1-ease(543,727,y))
    foot=ease(710,819,y)
    foot_center=541 if x<822 else 1104
    x_end=x-25*upper-.092*(x-809)*knee-.19*(x-foot_center)*foot
    side=clamp((805-x)/170)
    at_waist=1-ease(405,583,y)
    dy=side*mix(12.4,18.3,at_waist)
    shoe_shift=13.5 if x<822 else -16.0
    return Vector((x_end,y+mix(dy,shoe_shift,foot)))
def skirt_field(x,y):
    v=lower_field(x,y)
    # A shallow roll across both fabrics on the same surface keeps the red
    # hem and white lining registered at their scalloped border.
    under=ease(200,310,y)
    slope=clamp((800-x)/156)
    v.y+=slope*13.8*under
    v.x+=(x-802)*.026*under
    return v

upper_curve=(
    (840,815),(895,853),(945,881),(1000,918),(1048,958),(1095,990),
    (1145,1020),(1190,1045),(1230,1061),(1270,1074),(1310,1084),(1360,1108))
def upper_field(x,y):
    xend=interpolate(x,upper_curve)
    dy=3.5+6.8*ease(1050,1250,x)-8.5*(1-ease(140,285,y))*ease(915,1030,x)
    return Vector((xend,y+dy))
def torso_field(x,y):
    l=lower_field(x,y)
    a=ease(861,1000,x)
    return l.lerp(upper_field(x,y),a)
def head_field(x,y):
    p=upper_field(x,y)
    p.x+=(x-1056)*.115-6
    p.y-=5*(1-ease(120,240,y))
    return p
def props_field(x,y):
    return upper_field(x,y)

field_for={}
for role in ("leg_left","leg_right","sock_left","sock_right","shoe_left","shoe_right","pelvis"):
    field_for[role]=("腿与支撑",lower_field)
for role in ("skirt_back","skirt_lace","skirt_front","skirt_edge",
             "skirt_lace_back","skirt_lace_back_join"):
    field_for[role]=("里外裙",skirt_field)
field_for["skirt_bow"]=("腰结",lower_field)
for role in ("torso","head_occlusion_collar","neck"):
    field_for[role]=("躯干",torso_field)
for role in ("arm_far","arm_near","hand_far","hand_near"):
    field_for[role]=("双手与臂",upper_field)
for role in ("back","face","fringe","side","bow"):
    field_for["head_v032_"+role]=("头部",head_field)
field_for["gun"]=("道具",props_field)
objs={o.get("layer_id"):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
assert set(objs)==set(field_for),tuple(sorted(set(objs)^set(field_for)))
dep=bpy.context.evaluated_depsgraph_get()
weights={}
blocks={}
calibration={}
for role,ob in objs.items():
    family,field=field_for[role]
    e=ob.evaluated_get(dep)
    assert len(ob.data.vertices)==len(e.data.vertices)
    pairs=[(screen(e.matrix_world@v.co),v.index) for v in e.data.vertices]
    keys=[]
    for p,i in pairs:
        target_pos=field(*p)
        diff=(target_pos.x-p.x, p.y-target_pos.y)
        keys.append((i,Vector((diff[0]/ppu,diff[1]/ppu,0))))
    weights[role]=keys
    blocks.setdefault(family,[]).extend(d for _,d in keys)
    calibration[role]=[len(keys),[min(d.x for _,d in keys),max(d.x for _,d in keys)],
                        [min(d.y for _,d in keys),max(d.y for _,d in keys)]]

# A second set of skin weights drives only view-dependent relative offsets.
# The first armature still evaluates the original looping pose underneath.
layer=rig.users_collection[0]
data=bpy.data.armatures.new("转视角｜平面错位骨架")
view_rig=bpy.data.objects.new("转视角｜平面错位控制",data)
layer.objects.link(view_rig)
view_rig.show_in_front=False
view_rig.hide_render=True
view_rig.display_type="WIRE"
active=bpy.context.view_layer.objects.active
sel=list(bpy.context.selected_objects)
for ob in sel:
    ob.select_set(False)
bpy.context.view_layer.objects.active=view_rig
view_rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
names={}
corners={}
for k,(family,offsets) in enumerate(blocks.items(),1):
    lo_x=min(v.x for v in offsets)-.001; hi_x=max(v.x for v in offsets)+.001
    lo_y=min(v.y for v in offsets)-.001; hi_y=max(v.y for v in offsets)+.001
    corners[family]=(lo_x,lo_y,hi_x,hi_y)
    group=[]
    for j,(x,y) in enumerate(((lo_x,lo_y),(hi_x,lo_y),(lo_x,hi_y),(hi_x,hi_y)),1):
        b=data.edit_bones.new(f"View{k:02}_{j}")
        b.head=(.3+k*.22,.3+j*.16,0)
        b.tail=(b.head.x,b.head.y+.105,0)
        b.use_deform=True
        group.append((b.name,x,y))
    names[family]=group
bpy.ops.object.mode_set(mode="OBJECT")
for family,groups in names.items():
    col=data.collections.new(family)
    for name,x,y in groups:
        cb=data.bones[name]
        for other in tuple(cb.collections):
            other.unassign(cb)
        col.assign(cb)
view_rig["层次错位"]="第二套蒙皮偏移。骨架关键帧控制视角转换，原角色骨架持续播放待机。"
for role,ob in objs.items():
    family=field_for[role][0]
    x0,y0,x1,y1=corners[family]
    target_groups=[ob.vertex_groups.new(name=n) for n,_,_ in names[family]]
    for i,v in weights[role]:
        x=(v.x-x0)/(x1-x0); y=(v.y-y0)/(y1-y0)
        for group,weight in zip(target_groups,((1-x)*(1-y),x*(1-y),(1-x)*y,x*y)):
            if weight>0:group.add([i],weight,"REPLACE")
    m=ob.modifiers.new("第二层蒙皮｜镜头对应错位","ARMATURE")
    m.object=view_rig
    m.use_deform_preserve_volume=False
    ob["错位控制组"]=family

pose_phases=((1,0.),(33,.043),(74,.228),(114,.48),(152,.79),(179,.955),(192,1.),(228,1.))
cam_phases=((1,0.),(33,.063),(74,.253),(114,.504),(152,.79),(179,.952),(192,1.),(228,1.))
for family,groups in names.items():
    for n,x,y in groups:
        bone=view_rig.pose.bones[n]
        for f,q in pose_phases:
            bone.location=(x*q,y*q,0.)
            bone.keyframe_insert(data_path="location",frame=f,group=family)
for f,q in cam_phases:
    cam.location.x=X0-1.531*q
    cam.keyframe_insert(data_path="location",index=0,frame=f,group="右向左平移")
cam["路线说明"]="沿世界 X 向左平移，达到正背后摄影机停住，角色保持原待机。"

# Change the composite ordering before the forward arm begins to overlap the
# near skirt in screen space. The hands remain in front of the prop.
for role,z in (("arm_near",.201),("hand_near",.211),("hand_far",.193)):
    ob=objs[role]
    start=ob.location.z
    for f,q in ((1,0.),(32,0.),(68,1.),(228,1.)):
        ob.location.z=mix(start,z,q)
        ob.keyframe_insert(data_path="location",index=2,frame=f,group="前后遮挡过渡")
def quiet(owner):
    ad=owner.animation_data
    if not ad or not ad.action:return
    slot=ad.action_slot
    cb=ad.action.layers[0].strips[0].channelbag(slot)
    for fc in cb.fcurves:
        for key in fc.keyframe_points:
            key.interpolation="BEZIER"
            key.handle_left_type=key.handle_right_type="AUTO_CLAMPED"
        fc.update()
for ob in (view_rig,cam,objs["arm_near"],objs["hand_far"],objs["hand_near"]):
    quiet(ob)
view_rig.animation_data.action.name="镜头错位｜右后到正背"
cam.animation_data.action.name="摄影机｜从右向左"
scene["交付状态"]="第 192 帧正背面到位，之后停镜头并持续待机。"
for ob in bpy.context.selected_objects:ob.select_set(False)
for ob in sel:ob.select_set(True)
bpy.context.view_layer.objects.active=active
view_rig.hide_set(True)
scene.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
(out/"转视角配置.json").write_text(json.dumps({"roles":calibration,"pan_world_units":1.531,"end_frame":192,
    "view_keyframes":pose_phases,"camera_keyframes":cam_phases},ensure_ascii=False,indent=2),"utf-8")
print("camera, layer view rig and looping idle:",scene.name, len(objs),len(data.bones))

