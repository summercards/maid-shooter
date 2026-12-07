import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector

p=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.frame_end == 228 and s.name.endswith("（V045）")
cam=s.camera
parts={o.get("layer_id"):o for o in s.objects if o.type=="MESH" and not o.hide_render}
base=json.loads((p.parent/"v044/初检.json").read_text("utf8"))
for f, old in base["samples"].items():
    s.frame_set(int(f))
    assert cam.location.x == old["cam"]
    dg=bpy.context.evaluated_depsgraph_get()
    for k,x in zip(("shoe_left","shoe_right"),old["feet"]):
        m=parts[k].evaluated_get(dg)
        center=sum((m.matrix_world@v.co for v in m.data.vertices),Vector())/len(m.data.vertices)
        assert tuple(center)==tuple(x),(f,k,center,x)
s.frame_set(1)
def meshes():
    dg=bpy.context.evaluated_depsgraph_get()
    return {k:[e.matrix_world@v.co for v in e.data.vertices]
            for k,o in parts.items() for e in (o.evaluated_get(dg),)}
first=meshes()
for k,legacy in base["selected"]["1"].items():
    delta=max((Vector(b)-a).length for a,b in zip(first[k],legacy))
    assert delta<.000002,(k,delta)
def area(v,indices):
    a,b,c=[v[i] for i in indices]
    return (b-a).cross(c-a).z
triangles={}
for k,o in parts.items():
    o.data.calc_loop_triangles()
    entries=[(t.vertices[:],area(first[k],t.vertices)) for t in o.data.loop_triangles]
    triangles[k]=[(i,a) for i,a in entries if abs(a)>.000035]
min_area_ratio=1.
for t in range(0,4*(s.frame_end-1)+1):
    s.frame_set(1+t//4,subframe=(t%4)/4)
    points=meshes()
    for k,ll in triangles.items():
        if ll:
            a=min(area(points[k],i)/d for i,d in ll)
            assert a>0.,(k,s.frame_current,s.frame_subframe,a)
            min_area_ratio=min(a,min_area_ratio)

s.frame_set(192)
mesh=meshes()
hair_dims={}
for k in ("head_v032_back","head_v032_fringe","head_v032_side","head_v032_bow"):
    o=parts[k]
    mod=next(m for m in o.modifiers if m.name.startswith("第二层"))
    mod.show_viewport=False
    unchanged=meshes()[k]
    mod.show_viewport=True
    diff=[a-b for a,b in zip(mesh[k],unchanged)]
    drift=max((x-diff[0]).length for x in diff)
    assert drift<.000004,(k,drift)
    hair_dims[k]={"relative_width_height_change_px":round(100*drift,5),"translation_px": [round(100*q,3) for q in diff[0][:2]]}

s.frame_set(217)
tracked=("skirt_lace","skirt_lace_back","skirt_lace_back_join")
before=meshes()
for k in tracked:
    parts[k].modifiers["白衬局部起伏蒙皮"].show_viewport=False
after=meshes()
def up(k,i):
    return round((before[k][i].y-after[k][i].y)*100,3)
front_lift={str(i):up("skirt_lace",i) for i in (18,19,35,36,48,51,52)}
rear_lift={str(i):up("skirt_lace_back_join",i) for i in (0,1,2,3,8,9)}
assert 10.<front_lift["51"]<16. and front_lift["48"]==0.
assert rear_lift["0"]>front_lift["51"] and rear_lift["9"]==0.
for k in tracked:
    parts[k].modifiers["白衬局部起伏蒙皮"].show_viewport=True

s.frame_set(192)
start=meshes()
s.frame_set(229)
hold=meshes()
for k in tracked:
    assert max((v-u).length for u,v in zip(start[k],hold[k]))<.000004
relative={}
for k in ("skirt_front","skirt_lace","skirt_back","skirt_lace_back"):
    import statistics
    legacy=base["selected"]["192"][k]
    measured=mesh[k]
    center_right=[100*(a.y-b[1]) for a,b in zip(measured,legacy) if b[0]>8.35 and b[1]<6.96]
    relative[k]=round(statistics.median(center_right),2)
def assets():
    return {i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.packed_file}
def unchanged_scenes():
    sig={}
    for other in bpy.data.scenes:
        if other.name.startswith("03"):
            continue
        bpy.context.window.scene=other
        sig[other.name]=[]
        for f in range(other.frame_start,other.frame_end+1):
            other.frame_set(f)
            dg=bpy.context.evaluated_depsgraph_get()
            sig[other.name].append({
                o.get("layer_id"): tuple(tuple(ev.matrix_world@v.co) for v in ev.data.vertices)
                for o in other.objects if o.type=="MESH" and not o.hide_render
                for ev in (o.evaluated_get(dg),)
            })
    return sig
current=unchanged_scenes()
textures=assets()
bpy.ops.wm.open_mainfile(filepath=str(p/"V044_细调前现场.blend"),load_ui=False)
assert unchanged_scenes()==current
assert assets()==textures
report={"quarter_frame_samples":909,
        "min_projected_area_ratio":round(min_area_ratio,4),
        "same_camera_and_feet":True,"first_pose_same":True,"other_scenes_same":list(current),
        "head":hair_dims,
        "extra_upper_lining_px":front_lift,"rear_overlap_lift_px":rear_lift,
        "skirt_mid_right_extra_lift_px":relative,
        "lining_cycle_closes":True}
(p/"V045_验收.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(report,ensure_ascii=True))

