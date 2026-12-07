import bpy,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
root=out.parents[2]
source=root/"live2d_reference_puppet_v025.blend"
dest=root/"live2d_reference_puppet_v027.blend"
assert Path(bpy.data.filepath)==source and not dest.exists()
s=bpy.context.scene
s.frame_set(1)
rig=next(o for o in s.objects if o.type=="ARMATURE")
rear=next(o for o in s.objects if o.get("layer_id")=="skirt_lace_back")
front=next(o for o in s.objects if o.get("layer_id")=="skirt_lace")
leg=next(o for o in s.objects if o.get("layer_id")=="leg_left")
assert rear.location.z<leg.location.z<front.location.z
tool=json.loads((out/"seam_positions_v027.json").read_text("utf8"))
reference=tool["positions"][0]
w,h=s.render.resolution_x,s.render.resolution_y
cam=s.camera
def px(point):
    p=world_to_camera_view(s,cam,point)
    return Vector((p.x*w,(1.-p.y)*h))
depth=rear.matrix_world.translation.z+.0010
origin=Vector((0.,0.,depth))
projection_origin=px(origin)
basis=Matrix((px(origin+Vector((1,0,0)))-projection_origin,px(origin+Vector((0,1,0)))-projection_origin)).transposed().inverted()
def world_at(point):
    v=basis@(Vector(point)-projection_origin)
    return Vector((v.x,v.y,depth))
bind=[world_at(j) for j in reference]
old_mode=bpy.context.mode
if old_mode!="OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
parent=rig.data.edit_bones["pelvis"]
names=("lace_return_top_edge","lace_return_top_in","lace_return_mid_edge",
       "lace_return_mid_in","lace_return_low_edge","lace_return_low_in")
inv_rig=rig.matrix_world.inverted()
for name,at in zip(names,bind):
    b=rig.data.edit_bones.new(name)
    b.head=inv_rig@at
    b.tail=b.head+Vector((.089,-.030,0.))
    b.parent=parent
    b.use_deform=True
    b.use_connect=False
bpy.ops.object.mode_set(mode="OBJECT")
bc=rig.data.collections.get("白后衬搭口") or rig.data.collections.new("白后衬搭口")
for name in names:
    bc.assign(rig.data.bones[name])
    p=rig.pose.bones[name]
    p.rotation_mode="XYZ"
    p.lock_rotation=(True,True,True)
    p.lock_scale=(True,True,True)
    p.lock_location=(False,False,True)
    p.bone.color.palette="THEME04"
    p["用途"]="白色后衬折返接边；按前衬末端与腿侧轮廓配合"

# Use a small curved strip of the same rear lining material. Its inboard edge
# sits over the existing rear panel and remains covered by the left leg.
tex=tool["uv"]
verts=[]
uv=[]
links=[]
def lerp(a,b,t):
    return Vector(a).lerp(Vector(b),t)
for seg,row_t in ((0,0.),(0,.5),(0,1.),(1,.5),(1,1.)):
    for side in (0,1):
        a,b=seg*2+side,(seg+1)*2+side
        q=lerp(reference[a],reference[b],row_t)
        if side==0:
            q.x-=math.sin(math.pi*row_t)*(0.85 if seg==0 else 1.2)
        pt=world_at(q)
        verts.append((pt.x,pt.y,0.))
        tu=lerp(tex[a],tex[b],row_t)
        uv.append((tu.x/1024,1-tu.y/1024))
        links.append([(a,1.-row_t),(b,row_t)])
faces=[]
for row in range(4):
    a,b=row*2,row*2+2
    faces.extend(((a,b,a+1),(a+1,b,b+1)))
m=bpy.data.meshes.new("白色后衬左侧接边")
m.from_pydata(verts,[],faces)
m.update()
o=bpy.data.objects.new("02b｜裙摆｜白色后衬左搭口",m)
assert rear.users_collection
rear.users_collection[0].objects.link(o)
o.location=(0.,0.,depth)
o["layer_id"]="skirt_lace_back_join"
o["live2d_owner"]=rear.get("live2d_owner")
o["源贴图部件"]="skirt_lace_back"
o["搭口原则"]="上缘搭接前衬，内缘隐入大腿后方；既有后衬材质"
m.materials.append(rear.data.materials[0])
uvs=m.uv_layers.new(name=rear.data.uv_layers.active.name,do_init=False)
uvs.data.foreach_set("uv",[coord for loop in m.loops for coord in uv[loop.vertex_index]])
for i,name in enumerate(names):
    group=o.vertex_groups.new(name=name)
    for index,pairs in enumerate(links):
        for k,v in pairs:
            if i==k and v>0.:
                group.add([index],v,"REPLACE")
mod=o.modifiers.new(name="白后衬接边蒙皮",type="ARMATURE")
mod.object=rig
mod.use_vertex_groups=True

# Fit on the full sampled loop using the original front and leg evaluation.
# Store the fit on deform bones, so the resulting action stays editable.
schedule=range(len(tool["frames"]))
values={name:{} for name in names}
for i in schedule:
    f=tool["frames"][i]
    s.frame_set(int(f),subframe=f%1.)
    bpy.context.view_layer.update()
    for name,loc in zip(names,tool["positions"][i]):
        p=rig.pose.bones[name]
        q=rig.matrix_world@p.matrix
        dest_world=world_at(loc)
        offset=q.to_3x3().inverted()@(dest_world-q.translation)
        assert abs(offset.z)<1.e-4,(name,offset)
        values[name][f]=offset.copy()
for name,trajectory in values.items():
    p=rig.pose.bones[name]
    for f,loc in trajectory.items():
        p.location=loc
        p.keyframe_insert(data_path="location",index=0,frame=f,group=name)
        p.keyframe_insert(data_path="location",index=1,frame=f,group=name)
    for axis in (0,1):
        c=rig.animation_data.action.fcurves.find(p.path_from_id("location"),index=axis)
        for kp in c.keyframe_points:
            kp.interpolation="BEZIER"
            kp.handle_left_type=kp.handle_right_type="AUTO_CLAMPED"
        c.update()
rear["衬裙接边"]="白后衬前后搭接由独立蒙皮接边承载"
s["衬裙搭接"]="白色后衬左边顺着前衬末端和腿侧走，内侧保留足够搭接"
s.name="Live2D｜背面射击循环 v027"
s.frame_set(5)
if old_mode=="POSE":
    bpy.ops.object.mode_set(mode="POSE")
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
(out/"seam_rig_v027.json").write_text(json.dumps({"bones":names,"vertices":len(m.vertices),"triangles":len(m.polygons),"key_samples":len(schedule)}),"utf8")
dir=out/"renders"
dir.mkdir(exist_ok=True)
def render(frame,stem):
    s.frame_set(int(frame),subframe=frame%1)
    idx=int(round(frame*2))
    s.render.filepath=str(dir/f"{stem}_{idx:02d}.png")
    bpy.ops.render.render(write_still=True)
for frame in [i/2 for i in range(2,27)]:
    render(frame,"frame")
o.hide_render=True
for f in range(1,13):
    render(f,"unjoined")
o.hide_render=False



