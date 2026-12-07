from pathlib import Path
root = Path(__file__).resolve().parent
s = (root.parent / "v002/verify_puppet_v002.py").read_text("utf-8-sig")
s = s.replace('(ROOT.parent if smoke else ROOT) / "layers"', '(ROOT.parent / "v002" if smoke else ROOT) / "layers"')
s = s.replace("Live2D｜整片蒙皮 v002","Live2D｜双脚支撑待机 v003")
s = s.replace("blender_qa_v002.json", "blender_qa_v003.json")
s = s.replace("projected_mesh_v002.json", "projected_mesh_v003.json")
a = s.index("scene.frame_set(1)\nrest =")
b = s.index('prefix = "smoke_',a)
s = s[:a]+'''scene.frame_set(1)
rest = evaluated()
original = {k:[o.matrix_world @ v.co for v in o.data.vertices] for k,o in parts.items()}
rest_error = max(deltas(rest, original).values()) * 100
faces = {name:[tuple(p.vertices) for p in obj.data.polygons] for name,obj in parts.items()}
peak = {}
pelvis_bone = rig.pose.bones["pelvis"]
pelvis_rest = pelvis_bone.bone.matrix_local.copy()
max_grip_error = 0.
max_z_drift = 0.
support = {side: {"foot":0., "ankle":0., "knee":0.} for side in ("left","right")}
knee_rest = {side: rig.pose.bones[f"calf_{side}"].head.copy() for side in support}
minimum_area_ratio = float("inf")
cloth_names = ("skirt_front", "skirt_lace", "skirt_back")
cloth = {name: {"travel_px":0.,"peak_frame":1} for name in cloth_names}
folds = []
end = scene.frame_end
assert end == 97
for frame in range(1,end+1):
    scene.frame_set(frame)
    sample = evaluated()
    offsets = deltas(rest, sample)
    for side, metric in support.items():
        foot = rig.pose.bones[f"foot_{side}"]
        calf = rig.pose.bones[f"calf_{side}"]
        metric["foot"] = max(metric["foot"], offsets[f"shoe_{side}"]*100)
        metric["ankle"] = max(metric["ankle"], (foot.head - calf.tail).length*100)
        metric["knee"] = max(metric["knee"], (calf.head - knee_rest[side]).length*100)
    max_grip_error = max(max_grip_error, (rig.pose.bones["hand_far"].head-rig.pose.bones["hold_far"].head).length*100)
    inverse_pelvis = (pelvis_bone.matrix @ pelvis_rest.inverted()).inverted()
    for name, measure in cloth.items():
        local = max((inverse_pelvis @ pos - initial).length for pos,initial in zip(sample[name],rest[name]))*100
        if local > measure["travel_px"]:
            measure["travel_px"], measure["peak_frame"] = local,frame
    max_z_drift = max(max_z_drift, max(abs(q.z-p.z) for key,coords in rest.items() for p,q in zip(coords,sample[key])))
    for key, polygons in faces.items():
        ratio = min(signed_area(sample[key], t) / signed_area(rest[key], t) for t in polygons)
        minimum_area_ratio = min(minimum_area_ratio, ratio)
        if ratio <= 0:
            folds.append((frame,key,round(ratio,4)))
    if frame in {45,53,64}:
        peak[frame] = {key: round(val*100,3) for key,val in offsets.items()}
end_error = max(deltas(rest, evaluated()).values()) * 100
print("DYNAMIC_CHECKS", json.dumps({"grip_px": max_grip_error, "planar_BU": max_z_drift, "return_px":end_error,
                                  "min_area_ratio": minimum_area_ratio, "folds":folds[:20], "support":support,
                                  "cloth":cloth, "rest_px":rest_error}, ensure_ascii=True))
assert rest_error < 0.12
assert end_error < 0.002
assert max_z_drift < 0.003
assert max_grip_error < 0.45
assert not folds
assert all(m["foot"] < 0.001 and m["ankle"] < 0.04 and m["knee"] > 2.5 for m in support.values()), support
assert cloth["skirt_front"]["travel_px"] > 8, cloth
assert cloth["skirt_lace"]["travel_px"] > 5, cloth
assert cloth["skirt_front"]["peak_frame"] != cloth["skirt_lace"]["peak_frame"], cloth

# Independent deformation probes. IK-driven bones are tested through their targets.
action = rig.animation_data.action
rig.animation_data.action = None
for bone in rig.pose.bones:
    bone.rotation_euler.z = 0
    bone.location = (0,0,0)
scene.frame_set(1)
bpy.context.view_layer.update()
controlled = {}
driven = {"arm_fore_far", "arm_upper_far", "hand_far", "thigh_left", "calf_left", "thigh_right", "calf_right"}
for name in sorted(deform - driven):
    bone = rig.pose.bones[name]
    bone.rotation_euler.z = radians(4)
    bpy.context.view_layer.update()
    affected = {key:offset for key,offset in deltas(rest,evaluated()).items() if offset > 0.0012}
    assert affected, name
    controlled[name] = sorted(affected)
    bone.rotation_euler.z = 0
    bpy.context.view_layer.update()
assert controlled["bust"] == ["torso"], controlled["bust"]
for side in ("left","right"):
    assert "skirt_front" in controlled[f"skirt_front_{side[0]}"]
    assert "skirt_lace" in controlled[f"petticoat_{side[0]}"]
assert "skirt_front" in controlled["skirt_front_c"] and "skirt_lace" in controlled["petticoat_c"]
bust = rig.pose.bones["bust"]
bust.location.y = 0.03
bpy.context.view_layer.update()
bust_offsets = deltas(rest,evaluated())
assert bust_offsets["torso"] > 0.014
assert all(val < 0.0001 for key,val in bust_offsets.items() if key != "torso")
bust.location.y = 0.
for side in support:
    foot = rig.pose.bones[f"foot_{side}"]
    foot.location.y = 0.032
    bpy.context.view_layer.update()
    offsets = deltas(rest,evaluated())
    assert offsets[f"shoe_{side}"] > 0.03 and offsets[f"leg_{side}"] > 0.005
    assert offsets[f"shoe_{'right' if side=='left' else 'left'}"] < 0.00001
    foot.location.y = 0.
rig.animation_data.action = action
scene.frame_set(1)
bpy.context.view_layer.update()

width,height = manifest["canvas"]
report = {
    "blender": bpy.app.version_string, "parts":len(parts), "bones":len(rig.data.bones),
    "vertices":sum(c["vertex"] for c in counts.values()), "triangles":sum(c["triangle"] for c in counts.values()),
    "normalised_skin_weights": True, "connected_disks":len(parts), "packed_textures":len(parts),
    "frame_count": end, "rest_displacement_px":rest_error, "loop_return_displacement_px":end_error,
    "max_grip_drift_px":max_grip_error, "z_drift_BU": max_z_drift, "min_triangle_area_ratio": minimum_area_ratio,
    "inverted_triangles": len(folds), "frame_offsets_px":peak, "control_probes":controlled,
    "support_px": support, "individual_cloth_motion":cloth,
    "independent_bust_probe_px": round(bust_offsets["torso"]*100,5),
    "canvas": manifest["canvas"], "parts_data":counts,
}
if not smoke:
    (ROOT / "blender_qa_v003.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

'''+s[b:]
s=s.replace('frames = {1:"rest", 16:"secondary_pose", 31:"joint_pose", 46:"return_pose"}',
            'frames = {1:"rest", 45:"outer_lift", 53:"inner_follow", 64:"settle"}')
s=s.replace("range(1,61,3)", "range(1,97,3)")
(root/"verify_puppet_v003.py").write_text(s,encoding="utf8")
(root/"pack_puppet_v003.py").write_text((root.parent/"v002/pack_puppet_v002.py").read_text("utf-8-sig"),encoding="utf8")

