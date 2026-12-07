from pathlib import Path
root = Path(__file__).resolve().parent
s = (root.parent/"v003/verify_puppet_v003.py").read_text("utf-8-sig")
s = s.replace('ROOT.parent / "v002" if smoke', 'ROOT.parent / "v003" if smoke')
s = s.replace("Live2D｜双脚支撑待机 v003", "Live2D｜背面开枪循环 v004")
a=s.index('scene.frame_set(1)\nrest = ')
s=s[:a]+'''firing = rig.animation_data.action
idle = bpy.data.actions[scene["待机动作"]]
assert firing.name == scene["开枪动作"] and firing != idle
assert tuple(round(v) for v in firing.frame_range) == (1,13)
assert tuple(round(v) for v in idle.frame_range) == (1,97)
assert all("foot_" not in fc.data_path for action in (idle,firing) for fc in action.fcurves)
assert all("bust" in " ".join(fc.data_path for fc in action.fcurves) for action in (idle,firing))
assert (scene.frame_start,scene.frame_end)==(1,12)

sprites = {obj["flash_key"]:obj for obj in scene.objects if "flash_key" in obj}
assert len(sprites)==2
for sprite in sprites.values():
    assert sprite.parent==rig and sprite.modifiers[0].object==rig
    assert list(sprite.vertex_groups)[0].name == "gun"
    assert all(abs(v.groups[0].weight-1) < 1e-5 for v in sprite.data.vertices)
    tex, = [node.image for node in sprite.active_material.node_tree.nodes if node.type=="TEX_IMAGE"]
    assert tex.packed_file and tex.packed_file.size
    assert sprite.active_material.node_tree.animation_data.drivers

scene.frame_set(1)
rest=evaluated()
original={k:[o.matrix_world @ v.co for v in o.data.vertices] for k,o in parts.items()}
rest_error=max(deltas(rest,original).values())*100
assert rest_error < 0.12
faces={name:[tuple(p.vertices) for p in obj.data.polygons] for name,obj in parts.items()}
metrics={name:[] for name in ("gun","arm_near","skirt_front","skirt_lace","skirt_back","torso")}
support={side:{"shoe_px":0.,"ankle_max_px":0.,"knee_max_px":0.} for side in ("left","right")}
knee_rest={side:rig.pose.bones[f"calf_{side}"].head.copy() for side in support}
folds=[]
max_grip=0.
min_area_ratio=1.
max_z_drift=0.
flash=[]
bust=[]
elbow=[]
elbow_rest=rig.pose.bones["arm_fore_near"].head.copy()
stock=[]
cloth_motion={name:[] for name in ("skirt_front","skirt_lace","skirt_back")}
pelvis=rig.pose.bones["pelvis"]
pelvis_rest=pelvis.bone.matrix_local.copy()
for frame in range(1,14):
    scene.frame_set(frame)
    sample=evaluated()
    delta=deltas(rest,sample)
    for name, vals in metrics.items():
        vals.append(round(delta[name]*100,3))
    for side,m in support.items():
        m["shoe_px"]=max(m["shoe_px"],delta[f"shoe_{side}"]*100)
        target=rig.pose.bones[f"foot_{side}"]
        calf=rig.pose.bones[f"calf_{side}"]
        m["ankle_max_px"]=max(m["ankle_max_px"],(target.head-calf.tail).length*100)
        m["knee_max_px"]=max(m["knee_max_px"],(calf.head-knee_rest[side]).length*100)
    grip=(rig.pose.bones["hand_far"].head-rig.pose.bones["hold_far"].head).length*100
    max_grip=max(max_grip,grip)
    max_z_drift=max(max_z_drift,max(abs(p.z-q.z) for key,points in rest.items() for p,q in zip(points,sample[key])))
    for name,polygons in faces.items():
        ratio=min(signed_area(sample[name], t)/signed_area(rest[name], t) for t in polygons)
        min_area_ratio=min(min_area_ratio,ratio)
        if ratio <= 0:
            folds.append((frame,name,round(ratio,4)))
    pelvis_undo=(pelvis.matrix @ pelvis_rest.inverted()).inverted()
    for name,vals in cloth_motion.items():
        vals.append(max((pelvis_undo@point - base).length for point,base in zip(sample[name],rest[name]))*100)
    bust_bone=rig.pose.bones["bust"]
    bust.append(round((bust_bone.bone.matrix_local.to_3x3()@bust_bone.location).y*100,3))
    elbow.append(round((rig.pose.bones["arm_fore_near"].head.y-elbow_rest.y)*100,3))
    stock.append(round((sum(p.x-q.x for p,q in zip(sample["gun"],rest["gun"]))/len(sample["gun"]))*100,3))
    flash.append([round(float(rig[key]),3) for key in ("flash_impact","flash_bloom")])
end_error=max(deltas(rest,evaluated()).values())*100
print("FIRE_DYNAMICS",json.dumps({"support":support,"far_grip_px":max_grip,"seam_px":end_error,
                              "min_area_ratio":min_area_ratio,"z_drift":max_z_drift,
                              "folds":folds[:25],"flash":flash,"elbow_px":elbow,"stock_px":stock,
                              "peaks_px":{k:round(max(v),4) for k,v in cloth_motion.items()}},ensure_ascii=True))
assert not folds and max_z_drift < 0.003
assert end_error < 0.002 and max_grip < 0.5
assert all(m["shoe_px"] < 0.001 and m["ankle_max_px"] < 0.1 and m["knee_max_px"] > 2.5 for m in support.values())
assert min(elbow)<-11 and min(stock)<-15
assert max(cloth_motion["skirt_front"]) > 11 and max(cloth_motion["skirt_lace"]) > 7
assert min(bust)<-2 and max(bust)>2
assert flash == [[0.0,0.0],[0.82,0.0],[0.0,1.0],[0.0,0.18]] + [[0.0,0.0]]*9

# Choose idle while the firing pose is visibly displaced, then check that
# all firing-only channels reset and both sole points remain anchored.
scene.frame_set(5)
rig.animation_data.action=idle
idle_foot=0.
for frame in range(1,98):
    scene.frame_set(frame)
    d=deltas(rest,evaluated())
    idle_foot=max(idle_foot,d["shoe_left"]*100,d["shoe_right"]*100)
    assert rig["flash_impact"]==0 and rig["flash_bloom"]==0
    assert rig.pose.bones["chest"].location.length < 1e-5
assert idle_foot < 0.001
assert max(deltas(rest,evaluated()).values())*100 < 0.002
rig.animation_data.action=firing
scene.frame_set(1)
assert max(deltas(rest,evaluated()).values())*100 < 0.002

report={"scene":scene.name,"bones":len(rig.data.bones),"parts":len(parts),
        "vertices":sum(c["vertex"] for c in counts.values()),"triangles":sum(c["triangle"] for c in counts.values()),
        "support_px":support,"idle_support_max_px":idle_foot,"repeat_frames":12,"checked_frame_count":13,
        "source_flash_zero_based_frames":[20,21,32], "seam_px":end_error,"far_grip_px":max_grip,
        "inverted_triangles":len(folds),"min_triangle_area_ratio":min_area_ratio,"flash_curves":flash,
        "world_bust_y_px":bust,"world_elbow_y_px":elbow,"world_gun_x_px":stock,
        "body_offsets_px":metrics,"cloth_offsets_relative_to_pelvis_px":cloth_motion,
        "manifest_sha256":scene["layer_manifest_sha256"]}
if not smoke:
    (ROOT/"blender_qa_v004.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")

prefix="smoke_" if smoke else ""
out=ROOT/(prefix+"sequence")
out.mkdir(exist_ok=True)
frames=range(1,14) if render_animation or smoke else (1,2,3,5,6,7,12,13)
for frame in frames:
    scene.frame_set(frame)
    scene.render.filepath=str(out/f"frame_{frame:02}.png")
    bpy.ops.render.render(write_still=True)
scene.frame_set(1)
'''
(root/"verify_puppet_v004.py").write_text(s,encoding="utf8")

