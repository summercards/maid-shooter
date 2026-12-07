"""Audit the saved .blend through Blender's actual evaluated dependency graph."""
from collections import Counter, defaultdict
import hashlib
import json
from math import radians, sqrt
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
smoke = "--smoke" in argv
render_animation = "--animate" in argv
manifest_path = (ROOT.parent / "v004/wide_sway_trial" if smoke else ROOT / "final_layers") / "layers" / "layers.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
scene = bpy.context.scene
assert len(bpy.data.scenes) == 1 and len(bpy.data.libraries) == 0
assert scene.name == "Live2D｜背面开枪循环 v006"
if not smoke:
    assert scene["layer_manifest_sha256"] == hashlib.sha256(manifest_path.read_bytes()).hexdigest()
rig, = [obj for obj in scene.objects if obj.type == "ARMATURE"]
parts = {obj["layer_id"]: obj for obj in scene.objects if "layer_id" in obj}
assert set(parts) == {item["id"] for item in manifest["layers"]}
assert all(len(area.collections) for area in (rig.data,))
assert not any(part.animation_data for part in parts.values())
deform = {bone.name for bone in rig.data.bones if bone.use_deform}

def visit(links):
    opened = {next(iter(links))}
    stack = list(opened)
    while stack:
        for other in links[stack.pop()] - opened:
            opened.add(other)
            stack.append(other)
    return len(opened)

counts = {}
for item in manifest["layers"]:
    name = item["id"]
    obj = parts[name]
    mesh = obj.data
    assert obj.type == "MESH" and mesh.uv_layers.active
    assert obj.parent == rig and len(obj.modifiers) == 1 and obj.modifiers[0].object == rig
    assert obj.modifiers[0].use_vertex_groups and not obj.modifiers[0].use_bone_envelopes
    assert obj["draw_order"] == item["order"]
    assert list(obj["source_bbox"]) == item["bbox"]
    assert abs(obj.dimensions.z) < 1e-6
    assert all(abs(sum(w.weight for w in v.groups)-1) < 1e-5 for v in mesh.vertices)
    assert {vg.name for vg in obj.vertex_groups} <= deform
    tex, = (n.image for n in obj.active_material.node_tree.nodes if n.type == "TEX_IMAGE")
    assert tex.packed_file and tex.packed_file.size > 0
    x0, y0, x1, y1 = item["bbox"]
    assert tuple(tex.size) == (x1-x0, y1-y0)
    subdivision = Counter()
    links = defaultdict(set)
    for face in mesh.polygons:
        assert len(face.vertices) == 3 and face.area > 1e-8 and face.normal.z > 0.99, (name, face.index)
        subdivision.update(tuple(sorted(key)) for key in face.edge_keys)
    assert set(subdivision.values()) <= {1,2}
    for a,b in subdivision:
        links[a].add(b)
        links[b].add(a)
    assert visit(links) == len(mesh.vertices) == len(links), (name, "disconnected geometry")
    boundary = defaultdict(set)
    for (a,b), count in subdivision.items():
        if count == 1:
            boundary[a].add(b)
            boundary[b].add(a)
    assert all(len(n) == 2 for n in boundary.values())
    assert visit(boundary) == len(boundary), (name, "multiple boundary loops")
    assert len(mesh.vertices) - len(subdivision) + len(mesh.polygons) == 1
    counts[name] = {"vertex": len(mesh.vertices), "triangle": len(mesh.polygons), "boundary": len(boundary),
                    "groups": [vg.name for vg in obj.vertex_groups], "edges": list(subdivision)}

if not smoke:
    continuous = {
        "leg_left": {"thigh_left", "calf_left"},
        "leg_right": {"thigh_right", "calf_right"},
        "arm_near": {"arm_upper_near", "arm_fore_near"},
        "arm_far": {"arm_upper_far", "arm_fore_far"},
    }
    for name, expected in continuous.items():
        assert name in counts and expected <= set(counts[name]["groups"]), (name, counts.get(name))
    assert not {"thigh_left", "calf_left", "arm_fore_near", "arm_upper_near"} & set(parts)

def evaluated():
    dg = bpy.context.evaluated_depsgraph_get()
    points = {}
    for key, obj in parts.items():
        actual = obj.evaluated_get(dg)
        points[key] = [actual.matrix_world @ v.co for v in actual.data.vertices]
    return points

def deltas(a, b):
    return {key: max((p-q).length for p,q in zip(a[key], b[key])) for key in a}

def signed_area(points, tri):
    a,b,c = (points[i] for i in tri)
    return (b-a).cross(c-a).z

firing = rig.animation_data.action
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
def attach_samples(points, mesh_indices, p):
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
pelvis_origin=pelvis.head.copy()
hip_x=[]
hip_y=[]
hem_vertical={name:[] for name in cloth_motion}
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
    hip_x.append(round((pelvis.head.x-pelvis_origin.x)*100,3))
    hip_y.append(round((pelvis.head.y-pelvis_origin.y)*100,3))
    for name, heights in hem_vertical.items():
        offsets=[(pelvis_undo@point).y - base.y for point,base in zip(sample[name],rest[name])]
        heights.append([round(min(offsets)*100,3),round(max(offsets)*100,3)])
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
assert min(elbow)<-22 and min(stock)<-30
assert support["right"]["knee_max_px"]<10
assert 22 < support["left"]["knee_max_px"] < 39
assert max(cloth_motion["skirt_front"]) > 29 and max(cloth_motion["skirt_lace"]) > 17
assert min(bust)<-3.5 and max(bust)>3.5
assert min(hip_x)<-20 and min(hip_y)<-21
assert max(v[1] for v in hem_vertical["skirt_front"]) > 18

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

# Prove the upper red panel and the free pale hem are separate controls.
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
report={"scene":scene.name,"bones":len(rig.data.bones),"parts":len(parts),
        "vertices":sum(c["vertex"] for c in counts.values()),"triangles":sum(c["triangle"] for c in counts.values()),
        "support_px":support,"idle_support_max_px":idle_foot,"repeat_frames":12,"checked_frame_count":13,
        "source_flash_zero_based_frames":[20,21,32], "seam_px":end_error,"far_grip_px":max_grip,
        "inverted_triangles":len(folds),"min_triangle_area_ratio":min_area_ratio,"flash_curves":flash,
        "world_bust_y_px":bust,"world_elbow_y_px":elbow,"world_gun_x_px":stock,
        "body_offsets_px":metrics,"cloth_offsets_relative_to_pelvis_px":cloth_motion,
        "waist_x_px":hip_x,"waist_y_px":hip_y,"hem_y_relative_to_waist_px":hem_vertical,
        "manifest_sha256":scene["layer_manifest_sha256"],
        "subframe_sample_count":49,"right_thigh_contact_probes":len(contact),
        "right_thigh_contact_max_slip_px":contact_errors[0][0],
        "right_thigh_contact_p95_slip_px":sorted(e[0] for e in contact_errors)[int(.95*(len(contact_errors)-1))],
        "projected_leg_triangle_area_range":leg_area,"outline_plane_drift":plane_drift,
        "leg_segment_length_ratio":segments,"joint_connection_max_error_px":plane_join_error,
        "upper_skirt_independent_test_px":yoke_movement["skirt_front"]*100,
        "white_hem_independent_test_px":inner_movement["skirt_lace"]*100,
        "layer_order":{"back":parts["skirt_back"].location.z,"right_leg":parts["leg_right"].location.z,"ivory":parts["skirt_lace"].location.z,
                       "burgundy":parts["skirt_front"].location.z,"piping":parts["skirt_edge"].location.z}}
if not smoke:
    (ROOT/"blender_qa_v006.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")

prefix="smoke_" if smoke else ""
out=ROOT/(prefix+"sequence")
out.mkdir(exist_ok=True)
frames=range(1,14) if render_animation or smoke else (1,2,3,5,6,7,12,13)
for frame in frames:
    scene.frame_set(frame)
    scene.render.filepath=str(out/f"frame_{frame:02}.png")
    bpy.ops.render.render(write_still=True)
scene.frame_set(1)
