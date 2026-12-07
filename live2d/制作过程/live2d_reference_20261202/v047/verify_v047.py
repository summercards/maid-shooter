import bpy, hashlib, struct, json, statistics
from pathlib import Path
p=Path(__file__).resolve().parent
SAMPLES=909

def world(group):
    d=bpy.context.evaluated_depsgraph_get()
    return {k:[e.matrix_world@v.co for v in e.data.vertices] for k,o in group.items() for e in (o.evaluated_get(d),)}

def area(vertices,indices):
    a,b,c=[vertices[i] for i in indices]
    return (b-a).cross(c-a).z

def check(edit):
    shot=next(s for s in bpy.data.scenes if s.name.startswith("03"))
    assert bpy.context.scene==shot
    parts={o.get("layer_id"):o for o in shot.objects if o.type=="MESH" and not o.hide_render}
    arm=parts.pop("arm_near")
    arm.data.calc_loop_triangles()
    shot.frame_set(1)
    start=world({"arm":arm})["arm"]
    triangles=[(t.vertices[:],area(start,t.vertices)) for t in arm.data.loop_triangles]
    triangles=[(i,d) for i,d in triangles if abs(d)>.000035]
    same=hashlib.sha256()
    grip=hashlib.sha256()
    tested=1.
    hand_weights=arm.vertex_groups["hand_near"].index
    anchored=[v.index for v in arm.data.vertices if any(g.group==hand_weights and g.weight>=.999999 for g in v.groups)]
    assert len(anchored)==3
    samples={}
    all_parts={**parts,"arm":arm}
    for tick in range(SAMPLES):
        shot.frame_set(1+tick//4,subframe=(tick%4)/4)
        coords=world(all_parts)
        for k,vv in sorted(coords.items()):
            if k!="arm":
                for v in vv:
                    same.update(struct.pack("<fff",*v))
        cam=shot.camera
        same.update(struct.pack("<17f",*(v for row in cam.matrix_world for v in row),cam.data.ortho_scale))
        vv=coords["arm"]
        for i in anchored:
            grip.update(struct.pack("<iii",*(round(10000*v) for v in vv[i])))
        if tick%4==0:
            samples[str(shot.frame_current)]=[[float(x) for x in v] for v in vv]
        tested=min(tested,min(area(vv,inds)/a for inds,a in triangles))
    assert tested>0.
    render=shot.render
    assets={i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.packed_file}
    return (same.hexdigest(),grip.hexdigest(),assets),samples,tested

current,now,n=check(True)
bpy.ops.wm.open_mainfile(filepath=str(p/"V046_修改前现场.blend"),load_ui=False)
baseline,old,_=check(False)
assert baseline[0]==current[0],"Other mesh or camera changed"
assert baseline[2]==current[2],"Packed image changed"
from mathutils import Vector
diff=lambda a,b:(Vector(a)-Vector(b)).length*100.
assert max(diff(a,b) for a,b in zip(now["1"],old["1"])) < .0003
shot=bpy.context.scene
arm=next(o for o in shot.objects if o.get("layer_id")=="arm_near")
i=arm.vertex_groups["hand_near"].index
pins=[v.index for v in arm.data.vertices if any(g.group==i and g.weight>.999999 for g in v.groups)]
pin_max=max(diff(pts[j],old[f][j]) for f,pts in now.items() for j in pins)
assert pin_max < .0003
r={"time_samples":SAMPLES,"same_camera_and_every_other_part":True,"anchored_arm_vertices":pins,
   "wrist_tip_max_drift_px":round(pin_max,6),"arm_min_signed_area_ratio":round(n,6),
   "equivalent_start_pose":True,"packed_images_unchanged":len(current[2])}
(p/"V047_验收.json").write_text(json.dumps(r,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(r))
