"""Validate the demonstrated high-lift action and render its actual cloth coverage."""
import json
from pathlib import Path

import bpy
from mathutils import Vector

root=Path(__file__).resolve().parent
scene=bpy.context.scene
assert scene.name=="Live2D｜背面开枪循环 v006"
rig,=[obj for obj in scene.objects if obj.type=="ARMATURE"]
parts={obj["layer_id"]:obj for obj in scene.objects if "layer_id" in obj}
name=scene["高抬动作"]
lift=bpy.data.actions[name]
active=rig.animation_data.action
assert active.name==scene["开枪动作"] and lift!=active
assert lift==scene["高抬动作对象"]
assert tuple(round(v) for v in lift.frame_range)==(1,49)
assert parts["leg_right"].location.z<parts["pelvis"].location.z<parts["skirt_lace"].location.z<parts["skirt_front"].location.z
for nm in ("skirt_front","skirt_lace","skirt_edge","skirt_back"):
    obj=parts[nm]
    assert obj.data.shape_keys.key_blocks.get("高抬版型")
    d,=obj.data.shape_keys.animation_data.drivers
    assert d.driver.variables[0].targets[0].bone_target==obj["lift_control"]
faces={nm:[tuple(poly.vertices) for poly in obj.data.polygons] for nm,obj in parts.items()}
def points():
    dg=bpy.context.evaluated_depsgraph_get()
    ret={}
    for nm,obj in parts.items():
        e=obj.evaluated_get(dg)
        ret[nm]=[e.matrix_world@v.co for v in e.data.vertices]
    return ret
def area(pts,f):
    a,b,c=(pts[i] for i in f)
    return (b-a).cross(c-a).z
def lift_values():
    return {nm:float(parts[nm].data.shape_keys.key_blocks["高抬版型"].value)
            for nm in ("skirt_front","skirt_lace")}
scene.frame_set(1)
rest=points()
rig.animation_data.action=lift
errors=[]
mins={}
shoes=0.
peak={}
track={}
seams=[(section,i) for section in ("skirt_front","skirt_lace","skirt_edge")
       for i, v in enumerate(parts[section]["right_contact_coefficients"]) if v>=.915]
assert len(seams)>=5
seam_worst=0.
for step in range(97):
    frame=1+step//2
    scene.frame_set(frame,subframe=(step%2)*.5)
    q=points()
    seam_worst=max(seam_worst,max((q[nm][i].xy-rest[nm][i].xy).length for nm,i in seams)*100)
    shoes=max(shoes,max((v-w).length for nm in ("shoe_left","shoe_right") for v,w in zip(rest[nm],q[nm]))*100)
    for nm,indices in faces.items():
        ratio=min(area(q[nm],f)/area(rest[nm],f) for f in indices)
        mins[nm]=min(mins.get(nm,1),ratio)
        if ratio<=0:
            errors.append((frame+(step%2)*.5,nm,ratio))
    if step%2==0 and frame in (1,16,21,39,49):
        data=lift_values()
        track[frame]=data
        peak[frame]={nm:max((p.y-r.y)*100 for p,r in zip(q[nm],rest[nm])) for nm in ("skirt_front","skirt_lace")}
end=max((p-r).length for nm in parts for p,r in zip(points()[nm],rest[nm]))*100
print("LIFT_DEF",json.dumps({"lift_values":track,"raised_px":peak,"min_area":{k:v for k,v in mins.items() if k.startswith("skirt")},
                             "inversions":errors[:12],"soles":shoes,"return":end,"contact":seam_worst},ensure_ascii=True))
assert track[16]["skirt_front"]>.999 and track[21]["skirt_lace"]>.999
assert track[16]["skirt_lace"]<.80 and track[16]["skirt_lace"]>.6
assert end<.002 and shoes<.001
assert not errors
assert seam_worst<3.0,seam_worst
assert peak[21]["skirt_front"]>44 and peak[21]["skirt_lace"]>40
pics=root/"high_lift_review"
pics.mkdir(exist_ok=True)
for frame in (1,11,16,21,32,39,49):
    scene.frame_set(frame)
    scene.render.filepath=str(pics/f"full_{frame:02}.png")
    bpy.ops.render.render(write_still=True)
def only(names,frame,file):
    all_visual=[o for o in scene.objects if o.type=='MESH']
    saved=[o.hide_render for o in all_visual]
    for o in all_visual:
        o.hide_render=o.get("layer_id") not in names
    scene.frame_set(frame)
    scene.render.filepath=str(pics/file)
    bpy.ops.render.render(write_still=True)
    for o,v in zip(all_visual,saved):
        o.hide_render=v
only({"skirt_front"},16,"outer_only_16.png")
only({"pelvis"},21,"underlayer_only_21.png")
only({"skirt_lace"},21,"inner_only_21.png")
report={"frames_with_subframes":97,"max_sole_displacement_px":shoes,"min_mesh_area_ratio":mins,"triangle_flips":len(errors),
        "keyframes":track,"peak_lift_px":peak,"loop_rejoin_error_px":end,"max_high_lift_contact_slip_px":seam_worst}
(root/"high_lift_qa_v006.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
rig.animation_data.action=active
scene.frame_set(1)

