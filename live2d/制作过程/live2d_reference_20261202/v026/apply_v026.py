import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector,Quaternion
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
source=root/"live2d_reference_puppet_v025.blend"
target=root/"live2d_reference_puppet_v026.blend"
assert Path(bpy.data.filepath)==source and not target.exists()
s=bpy.context.scene
s.frame_set(1)
rig=next(o for o in s.objects if o.type=="ARMATURE")
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
rear=parts["skirt_lace_back"]
front=parts["skirt_lace"]
assert rear.location.z < parts["leg_left"].location.z < front.location.z
profile={0:.70,1:.08,13:1.,14:.92,15:.29,16:.03,26:.28*.4,27:.30*.4,28:.14*.4,29:.03*.4}
controls={"pelvis":"lace_back_join_waist","cloth_lace_far_01_fold":"lace_back_join_fold"}
old_active=bpy.context.view_layer.objects.active
startup_mode=bpy.context.mode
if startup_mode!="OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for base,name in controls.items():
    b=rig.data.edit_bones[base]
    e=rig.data.edit_bones.new(name)
    e.head=b.head.copy()
    e.tail=e.head+(b.tail-b.head).normalized()*.21
    e.roll=b.roll
    e.parent=b
    e.use_connect=False
    e.use_deform=True
bpy.ops.object.mode_set(mode="OBJECT")
collection=rig.data.collections.get("后衬搭口") or rig.data.collections.new("后衬搭口")
rig_collections=rig.data.collections
for name in controls.values():
    bone=rig.data.bones[name]
    collection.assign(bone)
    bone.color.palette="THEME04"
    p=rig.pose.bones[name]
    p.rotation_mode="XYZ"
    p.lock_rotation=(True,True,True)
    p.lock_scale=(True,True,True)
    p.lock_location=(False,False,True)
    p["用途"]="只蒙皮白后衬左侧接边；抬裙时搭入前衬后方"
for src,dst in controls.items():
    source_group=rear.vertex_groups[src]
    new_group=rear.vertex_groups.new(name=dst)
    for index,amount in profile.items():
        v=rear.data.vertices[index]
        old=next((g.weight for g in v.groups if g.group==source_group.index),0.)
        if old<=0.:continue
        remain=old*(1.-amount)
        if remain>0.:
            source_group.add([index],remain,"REPLACE")
        else:
            source_group.remove([index])
        new_group.add([index],old*amount,"REPLACE")
for i in profile:
    assert abs(sum(g.weight for g in rear.data.vertices[i].groups)-1.)<1.e-5
for k,o in parts.items():
    if k!="skirt_lace_back":
        assert all(n not in o.vertex_groups for n in controls.values()),k

w,h=s.render.resolution_x,s.render.resolution_y
world=rig.matrix_world.copy()
camera=s.camera
def in_plane_delta(dx,dy):
    projected=world_to_camera_view(s,camera,world.translation)
    x=world_to_camera_view(s,camera,world.translation+Vector((1,0,0)))
    y=world_to_camera_view(s,camera,world.translation+Vector((0,1,0)))
    from mathutils import Matrix
    m=Matrix((((x.x-projected.x)*w,(y.x-projected.x)*w),
              ((projected.y-x.y)*h,(projected.y-y.y)*h)))
    a,b=m.inverted()@Vector((dx,dy))
    return world.to_3x3().inverted()@Vector((a,b,0))
delta=in_plane_delta(-63.,-13.)
envelope={1:0.,2:0.,3:.06,4:.31,5:.74,6:1.,7:.80,8:.36,9:.085,10:0.,11:0.,12:0.,13:0.}
values={name:{} for name in controls.values()}
for f,fac in envelope.items():
    s.frame_set(f)
    bpy.context.view_layer.update()
    for name in controls.values():
        p=rig.pose.bones[name]
        vec=p.matrix.to_3x3().inverted()@(delta*fac)
        assert abs(vec.z)<.0001,(name,vec)
        values[name][f]=vec.copy()
for name,positions in values.items():
    p=rig.pose.bones[name]
    for f,val in positions.items():
        p.location=val
        p.keyframe_insert(data_path="location",index=0,frame=f,group=name)
        p.keyframe_insert(data_path="location",index=1,frame=f,group=name)
    for index in (0,1):
        curve=rig.animation_data.action.fcurves.find(p.path_from_id("location"),index=index)
        for pt in curve.keyframe_points:
            pt.interpolation="BEZIER"
            pt.handle_left_type=pt.handle_right_type="AUTO_CLAMPED"
        curve.update()
rear["后衬搭口"]="左侧局部双骨蒙皮，第 6 帧补齐前后片搭接，首尾收回"
s["衬裙搭接"]="前衬与 v025 一致，抬裙时后衬接边局部向左贴合"
s.name="Live2D｜背面射击循环 v026"
s.frame_set(6)
if startup_mode=="POSE":
    bpy.ops.object.mode_set(mode="POSE")
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
receipt={"rear_profile":profile,"bones":controls,"peak_screen_px":[-63,-13],"key_amount":envelope}
(out/"seam_setup_v026.json").write_text(json.dumps(receipt,ensure_ascii=True,indent=2),"utf8")
render=out/"renders"
render.mkdir(exist_ok=True)
def shot(f,name):
    s.frame_set(f)
    s.render.filepath=str(render/(name+f"_{f:02d}.png"))
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    shot(f,"frame")
rear.hide_render=True
for f in range(3,10):
    shot(f,"without_rear")
rear.hide_render=False


