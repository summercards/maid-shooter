import bpy,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from math import cos,sin,pi,radians,sqrt,degrees
out=Path(__file__).resolve().parent
root=out.parents[2]
assert Path(bpy.data.filepath)==out/"V037_屈膝修整前.blend"
scene=bpy.context.scene
assert scene.frame_end==37
rig=next(o for o in scene.objects if o.type=="ARMATURE")
ad=rig.animation_data
action=ad.action
bag=action.layers[0].strips[0].channelbag(ad.action_slot)
pb=rig.pose.bones
pelvis=pb["pelvis"]
assert (pelvis.bone.matrix_local.to_3x3().col[1]-Vector((0,1,0))).length<1.e-5
sides={}
for side in ("left","right"):
    thigh,calf,foot,knee=(pb[f"{key}_{side}"] for key in ("thigh","calf","foot","knee_guide"))
    h0=thigh.bone.head_local.copy()
    a0=foot.bone.head_local.copy()
    p0=knee.bone.head_local.copy()
    line=(a0-h0).xy.normalized()
    cross=Vector((-line.y,line.x))
    branch=1 if cross.dot(p0.xy-h0.xy)>0 else -1
    offset=(cross*.6*branch).to_3d()
    sides[side]={"thigh":thigh,"calf":calf,"foot":foot,"knee":knee,"pole_offset":offset,
                 "l1":thigh.bone.length,"l2":calf.bone.length,"branch":branch}

# Reduce the hip lift according to the measured ankle reach. Keep the original
# rise/fall timing and leave a small amount of bend at the high point.
height_scale=.24
safe_height=float("inf")
margin=radians(10.)
for step in range(149):
    scene.frame_set(1+step//4,subframe=(step%4)/4)
    old_height=pelvis.location.y
    for limb in sides.values():
        hip=limb["thigh"].head
        ankle=limb["foot"].head
        a,b=limb["l1"],limb["l2"]
        reach_sq=a*a+b*b+2*a*b*cos(margin)
        limit_y=ankle.y+sqrt(reach_sq-(hip.x-ankle.x)**2)
        safe_height=min(safe_height,limit_y-hip.y+(1-height_scale)*old_height)
vertical_bias=safe_height-.009
hip_track=bag.fcurves.find(pelvis.path_from_id("location"),index=1)
for point in hip_track.keyframe_points:
    values=[point.co.y,point.handle_left.y,point.handle_right.y]
    point.co.y=height_scale*values[0]+vertical_bias
    point.handle_left.y=height_scale*values[1]+vertical_bias
    point.handle_right.y=height_scale*values[2]+vertical_bias
hip_track.update()
# The lower pelvis travel also needs less independent hem translation. This
# keeps the edge and its lining together during the smaller knee bend.
for fc in bag.fcurves:
    if not fc.data_path.endswith(".location"):
        continue
    if not any(token in fc.data_path for token in ('["cloth_', '["crest_', '["lace_return_')):
        continue
    for p in fc.keyframe_points:
        values=(p.co.y,p.handle_left.y,p.handle_right.y)
        p.co.y=values[0]*.57
        p.handle_left.y=values[1]*.57
        p.handle_right.y=values[2]*.57
    fc.update()

# Smooth the thigh-following weights locally on the narrow skirt trim. Its
# adjacent tiny triangles previously pulled by different amounts at the knee.
edge=next(o for o in scene.objects if o.get("layer_id")=="skirt_edge")
thigh_group=edge.vertex_groups["thigh_right"]
pelvis_group=edge.vertex_groups["pelvis"]
for vertex in edge.data.vertices:
    x,y,z=edge.matrix_world@vertex.co
    dist=math.hypot((x-9.557)/.26,(y-5.605)/.24)
    t=min(1,max(0,(dist-.42)/.58))
    fraction=1-t*t*(3-2*t)
    if fraction<=.001:
        continue
    weights={g.group:g.weight for g in vertex.groups}
    old=weights.get(thigh_group.index,0)
    new=old+(.047-old)*fraction
    parent=weights.get(pelvis_group.index,0)+old-new
    assert parent>0
    thigh_group.add([vertex.index],new,"REPLACE")
    pelvis_group.add([vertex.index],parent,"REPLACE")

for limb in sides.values():
    thigh,calf,foot,knee=(limb[n] for n in ("thigh","calf","foot","knee"))
    for owner in (thigh,calf,knee):
        path=owner.path_from_id()+"."
        for fc in list(bag.fcurves):
            if fc.data_path.startswith(path):
                bag.fcurves.remove(fc)
    for bone in (thigh,calf):
        for con in list(bone.constraints):
            if con.type=="STRETCH_TO":
                bone.constraints.remove(con)
        bone.matrix_basis=Matrix.Identity(4)
        bone.lock_ik_x=True
        bone.lock_ik_y=True
        bone.ik_stretch=0
    knee.matrix_basis=Matrix.Identity(4)
    knee.location=knee.bone.matrix_local.to_3x3().inverted()@limb["pole_offset"]
    # Both targets are existing armature controls. The animated pelvis moves
    # the top of the chain, while the foot owns the world-space ankle.
    con=calf.constraints.new("IK")
    con.name="待机｜固定骨长屈膝"
    con.target=rig
    con.subtarget=foot.name
    con.pole_target=rig
    con.pole_subtarget=knee.name
    con.chain_count=2
    con.use_stretch=False
    con.iterations=150
    limb["constraint"]=con

def desired(limb):
    h=limb["thigh"].head.xy
    a=limb["foot"].head.xy
    d=(a-h).length
    axis=(a-h).normalized()
    perp=Vector((-axis.y,axis.x))*limb["branch"]
    l1,l2=limb["l1"],limb["l2"]
    u=(l1*l1-l2*l2+d*d)/(2*d)
    return h+axis*u+perp*sqrt(max(0,l1*l1-u*u))

def geometry_error(limb):
    knee=limb["calf"].head
    a=limb["foot"].head
    return ((knee.xy-desired(limb)).length+(limb["calf"].tail-a).length+2*abs(knee.z))

pole_angle={}
for side,limb in sides.items():
    con=limb["constraint"]
    best=(float("inf"),None)
    for theta in (0.,pi/2,-pi/2,pi):
        con.pole_angle=theta
        score=0.
        for f in (1,11,19,28):
            scene.frame_set(f)
            score+=geometry_error(limb)
        if score<best[0]:best=score,theta
    con.pole_angle=best[1]
    pole_angle[side]=[best[0],best[1]]

metrics={side:{"error":[],"flex":[],"leg_scale":[]} for side in sides}
for i in range(149):
    scene.frame_set(1+i//4,subframe=(i%4)/4)
    for name,limb in sides.items():
        thigh,calf,foot=(limb[key] for key in ("thigh","calf","foot"))
        knee=calf.head
        flex=degrees((thigh.tail-thigh.head).angle(calf.tail-calf.head))
        lengths=[(thigh.tail-thigh.head).length/limb["l1"],(calf.tail-calf.head).length/limb["l2"]]
        metrics[name]["error"].append(geometry_error(limb)*100)
        metrics[name]["flex"].append(flex)
        metrics[name]["leg_scale"].extend(lengths)
record={name:{k:[min(v),max(v)] for k,v in r.items()} for name,r in metrics.items()}
print(json.dumps({"legs":record,"angle_choices":pole_angle,"pelvis_y_bias":vertical_bias},ensure_ascii=True))
(out/"固定腿长检查.json").write_text(json.dumps(record,ensure_ascii=False,indent=2),"utf-8")
assert all(max(v["error"])<.15 for v in metrics.values()),record
assert all(min(v["flex"])>=9. and max(v["flex"])<37. for v in metrics.values()),record
assert all(max(abs(a-1.) for a in v["leg_scale"])<1.e-5 for v in metrics.values()),record
scene.name="02｜待机摆动（V038）"
scene["腿部支撑"]="左右腿各用两段固定骨长 IK，保留脚部锚点。膝随骨盆起落做平面屈伸。"
action.name="待机｜固定腿长与屈膝 · 37 帧"
target=root/"live2d_reference_puppet_v038.blend"
assert not target.exists()
scene.frame_set(1)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
