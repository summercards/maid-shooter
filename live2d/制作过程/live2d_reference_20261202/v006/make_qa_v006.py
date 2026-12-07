from pathlib import Path
root=Path(__file__).resolve().parent
s=(root.parent/"v004/matched/verify_matched.py").read_text("utf-8-sig")
s=s.replace('(ROOT.parent.parent / "v003" if smoke else ROOT.parent / "wide_sway_trial") / "layers"',
            '(ROOT.parent / "v004/wide_sway_trial" if smoke else ROOT) / "layers"')
s=s.replace("背面开枪循环 v005","背面开枪循环 v006")
s=s.replace("blender_qa_v005.json","blender_qa_v006.json")
s=s.replace('from math import radians','from math import radians, sqrt')
s=s.replace('import bpy\n','import bpy\nfrom mathutils import Vector\n',1)
a=s.index('metrics={name:[]')
s=s[:a]+'''def attach_samples(points, mesh_indices, p):
    # Find barycentric coordinates of each garment point on the actual thigh
    # mesh, then compare the evaluated points throughout the animation.
    for ia,ib,ic in mesh_indices:
        a,b,c=(points[i] for i in (ia,ib,ic))
        u,v,w=b-a,c-a,p-a
        determinant=u.x*v.y-u.y*v.x
        if abs(determinant)<1e-11:
            continue
        b_weight=(w.x*v.y-w.y*v.x)/determinant
        c_weight=(u.x*w.y-u.y*w.x)/determinant
        weights=(1-b_weight-c_weight,b_weight,c_weight)
        if min(weights)>=-1e-7:
            return ((ia,ib,ic),weights)
    return None

contact=[]
for name in ("skirt_front","skirt_lace","skirt_edge"):
    for i,c in enumerate(parts[name]["right_contact_coefficients"]):
        if c < 0.87:
            continue
        sample=attach_samples(rest["leg_right"],faces["leg_right"],rest[name][i])
        if sample:
            contact.append((name,i,*sample))
assert len(contact)>=5,contact
contact_errors=[]
leg_area={side:[1.0,1.0] for side in ("left","right")}
segments={side:{segment:[1.,1.] for segment in ("thigh","calf")} for side in ("left","right")}
plane_join_error={side:0. for side in segments}
plane_drift={side:0. for side in segments}
for sample_i in range(49):
    scene.frame_set(1+sample_i//4,subframe=(sample_i%4)*.25)
    samples=evaluated()
    for side in segments:
        knee=rig.pose.bones[f"knee_guide_{side}"]
        thigh=rig.pose.bones[f"thigh_{side}"]
        calf=rig.pose.bones[f"calf_{side}"]
        foot=rig.pose.bones[f"foot_{side}"]
        plane_join_error[side]=max(plane_join_error[side],100*max((thigh.tail-knee.head).length,
                                                                 (calf.head-knee.head).length,
                                                                 (calf.tail-foot.head).length))
        for name,bone in (("thigh",thigh),("calf",calf)):
            ratio=(bone.tail-bone.head).length/bone.bone.length
            limits=segments[side][name]
            limits[:]=[min(limits[0],ratio),max(limits[1],ratio)]
            plane_drift[side]=max(plane_drift[side],abs(bone.head.z),abs(bone.tail.z))
        name=f"leg_{side}"
        areas=[signed_area(samples[name],f)/signed_area(rest[name],f) for f in faces[name]]
        leg_area[side][:]=[min(leg_area[side][0],min(areas)),max(leg_area[side][1],max(areas))]
    for name,i,joints,weights in contact:
        pos=sum((samples["leg_right"][j]*w for j,w in zip(joints,weights)),Vector((0,0,0)))
        error=(samples[name][i].xy-pos.xy).length*100
        contact_errors.append((error,round(1+sample_i/4,2),name,i))
    for name in faces:
        assert min(signed_area(samples[name],f)/signed_area(rest[name],f) for f in faces[name])>0,(sample_i,name)
contact_errors.sort(reverse=True)
print("CONTACT_STRAIN",json.dumps({"paired_samples":len(contact),"worst":contact_errors[:5],"leg_area":leg_area,
       "segment_range":segments,"knee_ankle_pin_px":plane_join_error,"plane_drift":plane_drift},ensure_ascii=True))
assert contact_errors[0][0]<4.0
assert all(value<.08 for value in plane_join_error.values())
assert all(value<.0001 for value in plane_drift.values())
assert all(lo>.50 and hi<1.6 for lo,hi in leg_area.values())
assert all(.82 < lim[0] <= 1. <=lim[1]<1.16 for side in segments.values() for lim in side.values())
assert all(.95<side["calf"][0] and side["calf"][1]<1.05 for side in segments.values())
assert parts["skirt_back"].location.z < parts["leg_right"].location.z < parts["skirt_lace"].location.z < parts["skirt_front"].location.z < parts["skirt_edge"].location.z

'''+s[a:]
s=s.replace('assert min(elbow)<-22 and min(stock)<-30','''assert min(elbow)<-22 and min(stock)<-30
assert support["right"]["knee_max_px"]<10
assert 22 < support["left"]["knee_max_px"] < 39''',1)
target='report={"scene":scene.name'
j=s.index(target)
s=s[:j]+'''# Prove the upper red panel and the free pale hem are separate controls.
rig.animation_data.action=None
for bone in rig.pose.bones:
    bone.location=(0,0,0)
    bone.rotation_euler=(0,0,0)
bpy.context.view_layer.update()
rig.pose.bones["skirt_yoke"].location.x=.06
bpy.context.view_layer.update()
yoke_movement=deltas(rest,evaluated())
assert yoke_movement["skirt_front"]>.025 and yoke_movement["leg_right"]<.00002
rig.pose.bones["skirt_yoke"].location.x=0
rig.pose.bones["petticoat_c"].rotation_euler.z=radians(5.)
bpy.context.view_layer.update()
inner_movement=deltas(rest,evaluated())
assert inner_movement["skirt_lace"]>.016 and inner_movement["skirt_front"]<.00002
rig.pose.bones["petticoat_c"].rotation_euler.z=0
rig.animation_data.action=firing
scene.frame_set(1)
'''+s[j:]
s=s.replace('"manifest_sha256":scene["layer_manifest_sha256"]}', '''"manifest_sha256":scene["layer_manifest_sha256"],
        "subframe_sample_count":49,"right_thigh_contact_probes":len(contact),
        "right_thigh_contact_max_slip_px":contact_errors[0][0],
        "right_thigh_contact_p95_slip_px":sorted(e[0] for e in contact_errors)[int(.95*(len(contact_errors)-1))],
        "projected_leg_triangle_area_range":leg_area,"outline_plane_drift":plane_drift,
        "leg_segment_length_ratio":segments,"joint_connection_max_error_px":plane_join_error,
        "upper_skirt_independent_test_px":yoke_movement["skirt_front"]*100,
        "white_hem_independent_test_px":inner_movement["skirt_lace"]*100,
        "layer_order":{"back":parts["skirt_back"].location.z,"right_leg":parts["leg_right"].location.z,"ivory":parts["skirt_lace"].location.z,
                       "burgundy":parts["skirt_front"].location.z,"piping":parts["skirt_edge"].location.z}}''',1)
(root/"verify_v006.py").write_text(s,encoding="utf8")

