import bpy, math, hashlib, json
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
scene=bpy.context.scene
fresh=Path(bpy.data.filepath).stem.endswith("v036")
shoot=next(s for s in bpy.data.scenes if s.frame_end==12)
idle=next((s for s in bpy.data.scenes if s.frame_end==96),None)
width,height=shoot.render.resolution_x,shoot.render.resolution_y
def stable(data):
    return hashlib.sha256(repr(data).encode()).hexdigest()
def action(scene):
    rig=next(o for o in scene.objects if o.type=="ARMATURE")
    anim=rig.animation_data
    return rig,anim.action.layers[0].strips[0].channelbag(anim.action_slot)
def values(curves):
    return [(c.data_path,c.array_index,c.extrapolation,[(f.co[:],f.handle_left[:],f.handle_right[:],f.interpolation)
            for f in c.keyframe_points]) for c in curves]
def meshes(scene):
    return {o.get("layer_id",o.name.split(".")[0]):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
def samples(objects,graph):
    points={}
    for key,o in objects.items():
        ev=o.evaluated_get(graph)
        points[key]=[ev.matrix_world@p.co for p in ev.data.vertices]
    return points

def world_pose(scene,frame,sub=0.):
    assert bpy.context.scene==scene
    scene.frame_set(frame,subframe=sub)
    return samples(meshes(scene),bpy.context.evaluated_depsgraph_get())
def signature(points):
    return stable({key:[tuple(round(component,6) for component in v) for v in pts] for key,pts in points.items()})
def native(scene,file,percent):
    scene.render.resolution_percentage=percent
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=True
    scene.render.filepath=str(file)
    assert bpy.ops.render.render(write_still=True)=={"FINISHED"}
window=bpy.context.window
window.scene=shoot
rig,bag=action(shoot)
shoot_poses=[]
for i in range(49):
    shoot_poses.append(signature(world_pose(shoot,1+i//4,(i%4)*.25)))
(out/("shoot_v036.json" if fresh else "shoot_v035.json")).write_text(
    json.dumps({"curve_digest":stable(values(bag.fcurves)),"shoot_poses":shoot_poses,"duration":[shoot.frame_start,shoot.frame_end]}),"utf-8")
if not fresh:
    raise SystemExit(0)

assert idle is not None and bpy.data.scenes.get(idle.name) is not None
assert all(not o.hide_render for o in shoot.objects if o.name.startswith("flash_") and o.type=="MESH")
assert all(o.hide_render and o.hide_viewport for o in idle.objects if o.name.startswith("flash_") and o.type=="MESH")
shoot_rest=world_pose(shoot,1)
native(shoot,out/"射击回归_01.png",70)
shoot.frame_set(3)
native(shoot,out/"射击回归_03.png",70)
window.scene=idle
irig,ibag=action(idle)
assert irig!=rig and {o.name for o in shoots if False}==set() if False else irig!=rig 
assert not any(c.target==rig for o in irig.pose.bones for c in o.constraints)
rest=world_pose(idle,1)
objects=meshes(idle)
assert {k for k in shoot_rest if not k.startswith("flash_")}==rest.keys()
assert idle.render.fps/idle.render.fps_base==24
loop_delta=0.
def distance(first,second):
    return max((a-b).length for a,b in zip(first,second))

def area(verts,tri):
    a,b,c=[verts[index] for index in tri]
    return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)
tri={}
for k,o in objects.items():
    o.data.calc_loop_triangles()
    ts=[tuple(t.vertices) for t in o.data.loop_triangles]
    tri[k]=[(t,area(rest[k],t)) for t in ts if abs(area(rest[k],t))>.000025]
groups={"shoes":["shoe_left","shoe_right"],"socks":["sock_left","sock_right"],"hips":["pelvis"],
        "head":["head_v032_face","head_v032_back"],"breath":["torso","neck"],
        "cloth":["skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_lace_back_join"],"ribbons":["skirt_bow","head_v032_bow"]}
motion={key:0. for key in groups}
area_min={}
area_max={}
grip=0.
grip_origin=(irig.pose.bones["arm_fore_far"].tail-irig.pose.bones["hold_far"].head).length*100
z_clear=1.0
start_offset=max(distance(value,shoot_rest[key]) for key,value in rest.items())*100
reversals=[]
for i in range(193):
    f=1+i//2
    pair=world_pose(idle,f,(i%2)*.50)
    for key,group in groups.items():
        motion[key]=max(motion[key],max(distance(rest[k],pair[k]) for k in group)*100)
    for k,pts in pair.items():
        if not tri[k]:
            continue
        factors=[area(pts,t)/a for t,a in tri[k]]
        area_min[k]=min(min(factors),area_min.get(k,1.))
        area_max[k]=max(max(factors),area_max.get(k,1.))
        if min(factors)<=0:reversals.append([f,(i%2)*.50,k,min(factors)])
    grip=max(grip,(irig.pose.bones["arm_fore_far"].tail-irig.pose.bones["hold_far"].head).length*100)
    z_clear=min(z_clear,min(v.z for k in ("head_occlusion_collar","arm_near") for v in pair[k])
                         -max(v.z for k in groups["head"]+["head_v032_side","head_v032_bow","head_v032_fringe"] for v in pair[k]))
    if i==192:
        loop_delta=max(distance(rest[k],pair[k]) for k in rest)*100

curve_seam=0.
for fc in ibag.fcurves:
    first,last=fc.keyframe_points[0],fc.keyframe_points[-1]
    dleft=(last.co.y-last.handle_left.y)/(last.co.x-last.handle_left.x)
    dright=(first.handle_right.y-first.co.y)/(first.handle_right.x-first.co.x)
    curve_seam=max(curve_seam,abs(dleft-dright),abs(first.co.y-last.co.y))

report={"idle_frames":[idle.frame_start,idle.frame_end],"fps":idle.render.fps,"sample_count":193,
        "shoot_pose_offset_px":start_offset,"displacement_px":motion,
        "maximum_grip_error_px":grip,"initial_grip_error_px":grip_origin,
        "loop_delta_px":loop_delta,"curve_seam":curve_seam,"occlusion_clearance":z_clear,
        "area_min":area_min,"area_max":area_max,"triangle_reversals":reversals}
(out/"待机数值验收.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf-8")
print(json.dumps(report,ensure_ascii=True))
assert motion["shoes"]<.001
assert start_offset<.15
assert loop_delta<.001 and curve_seam<1.e-6
assert not reversals
assert z_clear>0
assert grip<max(.4,grip_origin+.12),grip
assert 5<motion["breath"]<18
renders=out/"待机实渲";renders.mkdir(exist_ok=True)
for frame in range(1,98):
    idle.frame_set(frame)
    native(idle,renders/f"frame_{frame:03d}.png",70)
