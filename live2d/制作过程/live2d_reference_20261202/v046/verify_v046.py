import bpy,json,hashlib,statistics
from pathlib import Path
from mathutils import Vector

p=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.endswith("（V046）")
objects={o.get("layer_id"):o for o in s.objects if o.type=="MESH" and not o.hide_render}
assert all(k not in objects for k in ("head_v045_inner_lock","head_v045_face_inside"))
view_rig=next(o for o in s.objects if o.type=="ARMATURE" and o.name.startswith("转视角"))
cloth=next(o for o in s.objects if o.type=="ARMATURE" and o.name.startswith("白衬｜"))
legacy=json.loads((p.parent/"v045/初检.json").read_text("utf8"))

def verts(keys):
    d=bpy.context.evaluated_depsgraph_get()
    return {k:[o.matrix_world@v.co for v in o.data.vertices]
            for k in keys for o in (objects[k].evaluated_get(d),)}

for f,old in legacy["samples"].items():
    s.frame_set(int(f))
    assert s.camera.location.x==old["cam"]
    for k, coords in verts(("shoe_left","shoe_right")).items():
        center=sum(coords,Vector())/len(coords)
        assert tuple(center)==tuple(old["feet"][0 if k.endswith("left") else 1])
    if int(f)>=96:
        assert objects["torso"].matrix_world.translation.z<min(objects[n].matrix_world.translation.z for n in ("leg_left","leg_right","pelvis"))

s.frame_set(1)
reference=verts(objects)
for k,points in reference.items():
    drift=max((v-Vector(u)).length for u,v in zip(legacy["selected"]["1"][k],points))
    assert drift<.000004,(k,drift)

def area(points,indices):
    a,b,c=[points[i] for i in indices]
    return (b-a).cross(c-a).z

tri={}
for k,o in objects.items():
    o.data.calc_loop_triangles()
    data=[(t.vertices[:],area(reference[k],t.vertices)) for t in o.data.loop_triangles]
    tri[k]=[(i,d) for i,d in data if abs(d)>.000035]

min_ratio=1.
samples=4*(s.frame_end-1)+1
for tick in range(samples):
    s.frame_set(1+tick//4,subframe=tick%4/4)
    pts=verts(objects)
    for k,data in tri.items():
        if data:
            ratio=min(area(pts[k],ids)/a for ids,a in data)
            assert ratio>0,(s.frame_current,s.frame_subframe,k,ratio)
            min_ratio=min(min_ratio,ratio)

for k in ("head_v032_face","head_v032_back","head_v032_fringe","head_v032_side","head_v032_bow"):
    o=objects[k]
    vids={g.index for g in o.vertex_groups if view_rig.data.bones.get(g.name)}
    same=o.vertex_groups["头部整体位移"].index
    assert all([(g.group,g.weight) for g in v.groups if g.group in vids]==[(same,1.)] for v in o.data.vertices)
for f in (191,192,206,217,228):
    s.frame_set(f)
    for k in ("head_v032_face","head_v032_back"):
        ob=objects[k]
        m=next(m for m in ob.modifiers if m.type=="ARMATURE" and m.object==view_rig)
        st=verts((k,))[k]
        m.show_viewport=False
        ed=verts((k,))[k]
        m.show_viewport=True
        shift=view_rig.pose.bones["头部整体位移"].location
        assert max(((a-b)-shift).length for a,b in zip(st,ed))<.000004
s.frame_set(192)
closure_a=verts(objects)
s.frame_set(229)
closure_b=verts(objects)
assert max((b-a).length for k,pts in closure_a.items() for a,b in zip(pts,closure_b[k]))<.000005

s.frame_set(217)
red=objects["skirt_front"]
mod=next(m for m in red.modifiers if m.type=="ARMATURE" and m.object==cloth)
raised=verts(("skirt_front",))["skirt_front"]
mod.show_viewport=False
base=verts(("skirt_front",))["skirt_front"]
mod.show_viewport=True
extra=lambda i:100*(raised[i].y-base[i].y)
mid=round(statistics.median([extra(i) for i in (22,23,24,25,26,27,39,40,41)]),2)
right=round(statistics.median([extra(i) for i in (44,45,46,59,60,61,62)]),2)
assert 5.<mid<12. and 5.<right<12.,(mid,right)
assert red.data.shape_keys is None or not red.data.shape_keys.animation_data

def old_scenes():
    report={}
    for scene in bpy.data.scenes:
        if scene.name.startswith("03"):
            continue
        bpy.context.window.scene=scene
        states=[]
        for f in range(scene.frame_start,scene.frame_end+1):
            scene.frame_set(f)
            d=bpy.context.evaluated_depsgraph_get()
            states.append({o.name:[tuple(e.matrix_world@v.co) for v in e.data.vertices]
                           for o in scene.objects if o.type=="MESH" and not o.hide_render
                           for e in (o.evaluated_get(d),)})
        report[scene.name]=states
    return report

def textures():
    return {i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.packed_file}
retained=old_scenes()
images=textures()
bpy.ops.wm.open_mainfile(filepath=str(p/"V045_修改前现场.blend"),load_ui=False)
assert old_scenes()==retained
assert textures()==images
output={"quarter_frame_samples":samples,"min_projected_area_ratio":round(min_ratio,4),
        "same_camera_and_feet":True,"first_pose_same":True,"loop_closes":True,
        "same_view_bone_for_face_and_hair":True,"torso_behind_thighs_from":96,
        "extra_red_upper_lift_px":mid,"extra_red_right_lift_px":right,
        "same_existing_scenes":list(retained),"packed_textures_unchanged":len(images)}
(p/"V046_验收.json").write_text(json.dumps(output,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(output,ensure_ascii=True))
