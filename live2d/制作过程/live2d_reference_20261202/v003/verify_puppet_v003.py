"""Audit the saved .blend through Blender's actual evaluated dependency graph."""
from collections import Counter, defaultdict
import hashlib
import json
from math import radians
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
smoke = "--smoke" in argv
render_animation = "--animate" in argv
manifest_path = (ROOT.parent / "v002" if smoke else ROOT) / "layers" / "layers.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
scene = bpy.context.scene
assert len(bpy.data.scenes) == 1 and len(bpy.data.libraries) == 0
assert scene.name == "Live2D｜双脚支撑待机 v003"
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

scene.frame_set(1)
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

prefix = "smoke_" if smoke else ""
frames = {1:"rest", 45:"outer_lift", 53:"inner_follow", 64:"settle"}
for frame, label in frames.items():
    scene.frame_set(frame)
    scene.render.filepath = str(ROOT / f"{prefix}blender_{label}.png")
    bpy.ops.render.render(write_still=True)

if render_animation and not smoke:
    timeline = ROOT / "flipbook"
    timeline.mkdir(exist_ok=True)
    scene.render.resolution_percentage = 76
    for frame in range(1,97,3):
        scene.frame_set(frame)
        scene.render.filepath = str(timeline / f"frame_{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

if not smoke:
    scene.frame_set(1)
    mesh_coords = {key: [[round(v.x * 100,3), round(height-v.y*100,3)] for v in points] for key, points in evaluated().items()}
    (ROOT / "projected_mesh_v003.json").write_text(json.dumps(mesh_coords, ensure_ascii=False), encoding="utf-8")


