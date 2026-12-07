import bpy,math,json,hashlib
from pathlib import Path
o=Path(__file__).resolve().parent
v=Path(bpy.data.filepath).stem[-3:]
assert v in ("042","043")
s=bpy.context.scene
r=next(o for o in s.objects if o.type=="ARMATURE")
shoot=next(c for c in bpy.data.scenes if c.frame_end==12)
def hash(x):
    return hashlib.sha256(repr(x).encode()).hexdigest()
def source(scene):
    rig=next(o for o in scene.objects if o.type=="ARMATURE")
    a=rig.animation_data
    bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
    return {f"{fc.data_path}|{fc.array_index}":hash([(k.co[:],k.handle_left[:],k.handle_right[:],k.interpolation)
            for k in fc.keyframe_points]) for fc in bag.fcurves}
objs={ob.get("layer_id",ob.name):ob for ob in s.objects if ob.type=="MESH" and not ob.hide_render}
assert set(ob.get("layer_id") for ob in objs.values() if ob.vertex_groups.get("bust"))=={"torso","head_occlusion_collar"}
def points(dep,o):
    e=o.evaluated_get(dep)
    return [e.matrix_world@p.co for p in e.data.vertices]
def area(verts,t):
    a,b,c=[verts[i] for i in t]
    return (b-a).cross(c-a).z
s.frame_set(1)
torso=objs["torso"]
torso.data.calc_loop_triangles()
rest=points(bpy.context.evaluated_depsgraph_get(),torso)
tris=[(tuple(t.vertices),area(rest,t.vertices)) for t in torso.data.loop_triangles if abs(area(rest,t.vertices))>.00003]
min_area=1.
checks=[]
for i in range(149):
    s.frame_set(1+i//4,subframe=(i%4)*.25)
    dep=bpy.context.evaluated_depsgraph_get()
    arr=points(dep,torso)
    min_area=min(min_area,min(area(arr,t)/d for t,d in tris))
    chest_bind=r.pose.bones["chest"].bone.matrix_local
    chest_pose=r.pose.bones["chest"].matrix
    localized=chest_bind @ chest_pose.inverted() @ r.matrix_world.inverted()
    checks.append({"fixed":hash({k:[p[:] for p in points(dep,o)] for k,o in objs.items() if k not in ("torso","head_occlusion_collar")}),
                    "chest_points":[(localized @ arr[j])[:] for j in (22,23,24,25,54,56,57)]})
assert min_area>.55
data={"curves":source(s),"shoot":source(shoot),"checks":checks,"min_area":min_area,
      "tex":{p.name:hashlib.sha256(p.packed_file.data).hexdigest() for p in bpy.data.images if p.packed_file}}
(o/f"qa_{v}.json").write_text(json.dumps(data,ensure_ascii=False),"utf-8")
if v=="043":
    out=o/"实渲";out.mkdir(exist_ok=True)
    s.render.resolution_percentage=66
    s.render.film_transparent=True
    s.render.image_settings.file_format="PNG"
    for j in range(1,39):
        s.frame_set(j)
        s.render.filepath=str(out/f"frame_{j:03d}.png")
        bpy.ops.render.render(write_still=True)
