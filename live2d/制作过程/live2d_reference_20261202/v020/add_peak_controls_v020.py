from pathlib import Path
import bpy,json,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
s=bpy.context.scene
rig,=[o for o in s.objects if o.type=="ARMATURE"]
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
s.frame_set(1)
settings={
 "skirt_front":("crest_red_near",(735,222),(775,279),20.,0.0),
 "skirt_lace":("crest_lace_near",(746,244),(794,302),22.,0.0),
 "skirt_back":("crest_red_far",(766,295),(782,376),30.,0.0),
}
scl=100.
camera=s.camera
sX,sY=s.render.resolution_x,s.render.resolution_y
def screen(o,co):
    p=world_to_camera_view(s,camera,o.matrix_world@co)
    return p.x*sX,(1-p.y)*sY
def chart(xy):
    return rig.matrix_world.inverted()@Vector((xy[0]/scl,(sY-xy[1])/scl,0))
def smooth(x,u,v):
    x=min(1,max(0,(x-u)/(v-u)))
    return x*x*(3-2*x)
samples={}
for tile in settings:
    o=parts[tile]
    pel=o.vertex_groups["pelvis"].index
    rows=int(len(o.data.vertices)/4)
    result=[]
    for vertex in o.data.vertices:
        x,y=screen(o,vertex.co)
        i=vertex.index
        t=[0.,.33,.68,1.][i//rows]
        mass=next((g.weight for g in vertex.groups if g.group==pel),0.)
        if tile=="skirt_back":
            influences=smooth(x,689,759)*(1.-smooth(x,812,881))
            take=mass*influences*smooth(t,.19,1.)*.91
        else:
            influences=smooth(x,624,690)*(1.-smooth(x,841,922))
            take=mass*influences*smooth(t,.12,1.)*.86
        if take<=.0008:continue
        result.append((i,mass,take))
    samples[tile]=result
if bpy.context.mode=="POSE":bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for tile,(tag,head,tail,dx,dy) in settings.items():
    bone=rig.data.edit_bones.new(tag)
    bone.head=chart(head)
    bone.tail=chart(tail)
    bone.parent=rig.data.edit_bones["pelvis"]
    bone.use_deform=True
bpy.ops.object.mode_set(mode="OBJECT")
show=rig.data.collections.new("布料｜峰值微调")
for tile,(tag,head,tail,pixelup,pixright) in settings.items():
    ob=parts[tile]
    keep=ob.vertex_groups["pelvis"]
    control=ob.vertex_groups.new(name=tag)
    for i,mass,take in samples[tile]:
        keep.add([i],mass-take,"REPLACE")
        control.add([i],take,"REPLACE")
    b=rig.data.bones[tag]
    show.assign(b)
    pb=rig.pose.bones[tag]
    pb.rotation_mode="XYZ"
    pb.lock_rotation=(True,True,True)
    pb.lock_scale=(True,True,True)
    pb.lock_location[2]=True
    plane=(rig.matrix_world.to_3x3()@b.matrix_local.to_3x3()).inverted()
    vec=plane@Vector((pixright*.01,pixelup*.01,0.))
    wave=(0,0,0,.11,.52,1.,.67,.19,0,0,0,0,0)
    for f,k in enumerate(wave,1):
        s.frame_set(f)
        pb.location=k*vec
        for ix in (0,1):
            pb.keyframe_insert("location",index=ix,frame=f,group=tag)
for c in rig.animation_data.action.fcurves:
    if 'pose.bones["crest_' in c.data_path:
        for p in c.keyframe_points:
            p.interpolation="BEZIER"
            p.handle_left_type=p.handle_right_type="AUTO_CLAMPED"
        c.update()
s["裙摆峰值微调"]="前红、前白和后红中部的三个附加裙骨"
s.frame_set(6)
bpy.ops.object.mode_set(mode="POSE")
for b in rig.data.bones:
    b.select=b.name.startswith("crest_")
rig.data.bones.active=rig.data.bones["crest_red_near"]
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v020.blend"),compress=True,relative_remap=False)
out=root/"peak_candidate"
def shot(f,n):
    s.frame_set(f)
    s.render.filepath=str(out/(n+".png"))
    bpy.ops.render.render(write_still=True)
for f in (1,4,5,6,7,8,12,13):shot(f,f"frame_{f:02}")
old={o.name:o.hide_render for o in parts.values()}
keys=("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_edge","pelvis")
for k in keys:
    for o in parts.values():o.hide_render=o!=parts[k]
    shot(6,k+"_06")
for o in parts.values():o.hide_render=old[o.name]
for k in keys[:4]:
    parts[k].hide_render=True
    shot(6,"without_"+k+"_06")
    parts[k].hide_render=False
print(json.dumps({k:len(v) for k,v in samples.items()}))

