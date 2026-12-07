import bpy,json,hashlib
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
win=bpy.context.window
scene=bpy.context.scene
period=scene.frame_end
assert period in (37,96),period
new=period==37
rig=next(o for o in scene.objects if o.type=="ARMATURE")
shoot=next(s for s in bpy.data.scenes if s.frame_end==12)
w,h=scene.render.resolution_x,scene.render.resolution_y
assert scene.render.fps/scene.render.fps_base==24
def scene_sig(s):
    win.scene=s
    rr=next(o for o in s.objects if o.type=="ARMATURE")
    a=rr.animation_data
    bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
    sig=[]
    objs=[o for o in s.objects if o.type=="MESH" and not o.hide_render]
    for f in range(1,14):
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        for o in objs:
            e=o.evaluated_get(dg)
            sig.append((o.name,[tuple(e.matrix_world@v.co) for v in e.data.vertices]))
    payload=(sig,[(c.data_path,c.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right)) for k in c.keyframe_points])
                  for c in bag.fcurves])
    win.scene=scene
    return hashlib.sha256(repr(payload).encode()).hexdigest()
def mesh_signature(scene):
    return hashlib.sha256(repr([(o.name,[tuple(v.co) for v in o.data.vertices],
        [(p.name,[tuple(l.uv) for l in p.data]) for p in o.data.uv_layers],
        [(g.name) for g in o.vertex_groups]) for o in scene.objects if o.type=="MESH"]).encode()).hexdigest()
another=scene_sig(shoot)
assert len([o for o in scene.objects if o.name.startswith("flash_") and o.hide_render and o.hide_viewport])==2
static=mesh_signature(scene)
g=rig.pose.bones
gb={"waist":("waist_bow_knot","head"),"shoulder":("arm_upper_near","head"),"head":("head","head"),
    "elbow":("arm_upper_near","tail"),"knee_left":("knee_guide_left","head"),"knee_right":("knee_guide_right","head"),
    "waist_tail":("waist_bow_drop_tip","tail"),"hem_near_left":("cloth_red_near_01_hem","tail"),
    "hem_near_right":("cloth_red_near_05_hem","tail")}
def xy(v):
    a=world_to_camera_view(scene,scene.camera,v)
    return (a.x*w,(1-a.y)*h)
objs={o.get("layer_id",o.name):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
for o in objs.values():
    o.data.calc_loop_triangles()
def take():
    graph=bpy.context.evaluated_depsgraph_get()
    result={}
    for k,o in objs.items():
        ev=o.evaluated_get(graph)
        result[k]=[ev.matrix_world@p.co for p in ev.data.vertices]
    return result
def area(v,id):
    a,b,c=[v[i] for i in id]
    return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)
scene.frame_set(1)
ref=take()
tri={}
for k,o in objs.items():
    tt=[tuple(t.vertices) for t in o.data.loop_triangles]
    tri[k]=[(t,area(ref[k],t)) for t in tt if abs(area(ref[k],t))>.00003]
plan=[{} for _ in range(2*period+1)]
minimum={}
maximum={}
inversions=[]
foot=0.
grip=0.
margin=1.
stray=0.
for i,snap in enumerate(plan):
    f=1+i//2
    scene.frame_set(f,subframe=(i%2)*.5)
    data=take()
    snap.update({k:xy(rig.matrix_world@getattr(g[n],attr)) for k,(n,attr) in gb.items()})
    foot=max(foot,max((v-u).length for k in ("shoe_left","shoe_right") for u,v in zip(ref[k],data[k]))*100)
    grip=max(grip,(g["arm_fore_far"].tail-g["hold_far"].head).length*100)
    z_lower=min(v.z for k in ("head_occlusion_collar","arm_near") for v in data[k])
    z_upper=max(v.z for k in data if k.startswith("head_v032_") for v in data[k])
    margin=min(margin,z_lower-z_upper)
    for k,verts in data.items():
        if not tri[k]:continue
        factors=[area(verts,t)/depth for t,depth in tri[k]]
        minimum[k]=min(min(factors),minimum.get(k,1.))
        maximum[k]=max(max(factors),maximum.get(k,1.))
        if min(factors)<=0:inversions.append((f,i%2,k,min(factors)))
    if i==len(plan)-1:
        stray=max((v-u).length for k in ref for u,v in zip(ref[k],data[k]))*100
ranges={k:[max(s[k][i] for s in plan)-min(s[k][i] for s in plan) for i in (0,1)] for k in gb}
a=rig.animation_data
bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
jump=0.
for fc in bag.fcurves:
    q,r=fc.keyframe_points[0],fc.keyframe_points[-1]
    jump=max(jump,abs(q.co.y-r.co.y),
                  abs((q.handle_right.y-q.co.y)/(q.handle_right.x-q.co.x)-(r.co.y-r.handle_left.y)/(r.co.x-r.handle_left.x)))
qa={"period":period,"fps":24,"shoot_digest":another,"idle_mesh_digest":static,"sample_count":len(plan),
    "topology_areas_min_max":{k:[minimum[k],maximum[k]] for k in minimum},
    "flips":inversions,"shoe_delta_px":foot,"grip_error_px":grip,"head_depth_clearance":margin,
    "loop_delta_px":stray,"loop_slope_difference":jump,"motion_ranges_px":ranges,"tracks":plan}
(out/f"qa_{period:02d}.json").write_text(json.dumps(qa,indent=2),"utf-8")
print(json.dumps({k:v for k,v in qa.items() if k not in ("tracks","topology_areas_min_max")}))
if new:
    assert not inversions
    assert foot<.001 and grip<.01 and margin>0 and stray<.001 and jump<.000002
    render=out/"实渲";render.mkdir(exist_ok=True)
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=True
    scene.render.resolution_percentage=66
    for f in range(1,period+2):
        scene.frame_set(f)
        scene.render.filepath=str(render/f"frame_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
