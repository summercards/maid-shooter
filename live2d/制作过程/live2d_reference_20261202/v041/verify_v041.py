import bpy,json,hashlib
from pathlib import Path
out=Path(__file__).resolve().parent
version=Path(bpy.data.filepath).stem[-3:]
assert version in ("040","041")
scene=bpy.context.scene
assert scene.frame_end==37 and scene.render.fps==24
marked={(p,i) for p,i in json.loads((out/"改动曲线.json").read_text("utf-8"))}
target={"skirt_back","skirt_lace","skirt_front","skirt_edge","skirt_lace_back","skirt_lace_back_join"}
def digest(data):
    return hashlib.sha256(repr(data).encode()).hexdigest()
def rig_curves(s):
    r=next(x for x in s.objects if x.type=="ARMATURE")
    da=r.animation_data
    bag=da.action.layers[0].strips[0].channelbag(da.action_slot)
    ret={}
    for c in bag.fcurves:
        ident=(c.data_path,c.array_index)
        ret[str(ident)]=digest((c.extrapolation,[m.type for m in c.modifiers],
                  [(p.co[:],p.handle_left[:],p.handle_right[:],p.interpolation) for p in c.keyframe_points]))
    return ret
sigs=rig_curves(scene)
shoot=next(s for s in bpy.data.scenes if s.frame_end==12)
shoot_sig=rig_curves(shoot)
objs={o.get("layer_id",o.name):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
shape={}
for name,o in objs.items():
    d=o.data
    d.calc_loop_triangles()
    shape[name]=digest(([v.co[:] for v in d.vertices],[(s.name,[p.uv[:] for p in s.data]) for s in d.uv_layers],
            [[(g.group,g.weight) for g in v.groups] for v in d.vertices],[g.name for g in o.vertex_groups],
            [tuple(p.vertices) for p in d.polygons],[m.name for m in d.materials]))
poses={}
fixed={}
phase={}
rig=next(o for o in scene.objects if o.type=="ARMATURE")
p=rig.pose.bones
no_flip=True
scene.frame_set(1)
def sample():
    dg=bpy.context.evaluated_depsgraph_get()
    ret={}
    for key,ob in objs.items():
        d=ob.evaluated_get(dg)
        ret[key]=[d.matrix_world@v.co for v in d.data.vertices]
    return ret
base=sample()
def area(vertices,t):
    a,b,c=[vertices[i] for i in t]
    return (b-a).cross(c-a).z
guard={}
for k in target:
    guard[k]=[]
    for t in objs[k].data.loop_triangles:
        tri=tuple(t.vertices)
        ar=area(base[k],tri)
        if abs(ar)>.00003:guard[k].append((tri,ar))
min_area=1.
for index in range(149):
    f=1+index//4
    scene.frame_set(f,subframe=(index%4)*.25)
    v=sample()
    poses[index]={k:[vv[:] for vv in v[k]] for k in target}
    phase[index]={name:941.-100*(rig.matrix_world@(getattr(p[bone],attr))).y for name,bone,attr in (
        ("shoulder","arm_upper_near","head"),("pelvis","waist_bow_knot","head"),
        ("red_near","cloth_red_near_01_hem","tail"),("lace_near","cloth_lace_near_01_hem","tail"),
        ("red_near2","cloth_red_near_02_hem","tail"),("lace_near2","cloth_lace_near_02_hem","tail"),
    )}
    fixed[index]=digest({k:[p[:] for p in v[k]] for k in objs if k not in target})
    min_area=min(min_area,min(area(v[k],t)/ar for k in guard for t,ar in guard[k]))
assert min_area>0,min_area
data={"fixed":fixed,"poses":poses,"meshes":shape,"curves":sigs,"allowed":[str(a) for a in sorted(marked)],
      "shoot_curves":shoot_sig,"phase":phase,"min_area_ratio":min_area,"fps":scene.render.fps}
(out/f"qa_{version}.json").write_text(json.dumps(data,ensure_ascii=False),"utf-8")
if version=="041":
    folder=out/"实渲"
    folder.mkdir(exist_ok=True)
    scene.render.resolution_percentage=66
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    for f in range(1,39):
        scene.frame_set(f)
        scene.render.filepath=str(folder/f"frame_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
