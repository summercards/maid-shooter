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
manifest_path = (ROOT.parent if smoke else ROOT) / "layers" / "layers.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
scene = bpy.context.scene
assert len(bpy.data.scenes) == 1 and len(bpy.data.libraries) == 0
assert scene.name == "Live2D｜整片蒙皮 v002"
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
print("REST_RESIDUAL_PX", rest_error)
faces = {name:[tuple(p.vertices) for p in obj.data.polygons] for name,obj in parts.items()}
peak = {}
max_grip_error = 0.0
minimum_area_ratio = float("inf")
max_z_drift = 0.0
folds = []
for frame in range(1,62):
    scene.frame_set(frame)
    sample = evaluated()
    max_grip_error = max(max_grip_error, (rig.pose.bones["hand_far"].head - rig.pose.bones["hold_far"].head).length * 100)
    max_z_drift = max(max_z_drift, max(abs(q.z-p.z) for key,coords in rest.items() for p,q in zip(coords, sample[key])))
    for key, polygons in faces.items():
        ratio = min(signed_area(sample[key], t) / signed_area(rest[key], t) for t in polygons)
        minimum_area_ratio = min(minimum_area_ratio, ratio)
        if ratio <= 0:
            folds.append((frame,key,round(ratio,4)))
    if frame in {16,31,46}:
        peak[frame] = {key: round(val*100,3) for key,val in deltas(rest, sample).items()}
end_error = max(deltas(rest, evaluated()).values()) * 100
print("DYNAMIC_CHECKS", json.dumps({"grip_px": max_grip_error, "planar_BU": max_z_drift, "return_px":end_error,
                                  "min_area_ratio": minimum_area_ratio, "folds":folds[:20]}, ensure_ascii=True))
assert rest_error < 0.08
assert end_error < 0.002
assert max_z_drift < 0.003
assert max_grip_error < 0.45
assert not folds
assert sum(value > 1 for value in peak[31].values()) >= len(parts)*0.75

# Evaluate control bone response independently from the action.
action = rig.animation_data.action
rig.animation_data.action = None
for bone in rig.pose.bones:
    bone.rotation_euler.z = 0
bpy.context.view_layer.update()
controlled = {}
driven = {"arm_fore_far", "arm_upper_far", "hand_far"}
for name in sorted(deform - driven):
    bone = rig.pose.bones[name]
    bone.rotation_euler.z = radians(4)
    bpy.context.view_layer.update()
    affected = {key:offset for key,offset in deltas(rest,evaluated()).items() if offset > 0.0012}
    assert affected, name
    controlled[name] = sorted(affected)
    bone.rotation_euler.z = 0
    bpy.context.view_layer.update()
grip = rig.pose.bones["hold_far"]
grip.location.x = 0.04
bpy.context.view_layer.update()
affected = {key:val for key,val in deltas(rest,evaluated()).items() if val > 0.0012}
assert "hand_far" in affected and "gun" not in affected and "hand_near" not in affected
controlled["hold_far"] = sorted(affected)
grip.location.x = 0
rig.animation_data.action = action
scene.frame_set(1)
bpy.context.view_layer.update()

width,height = manifest["canvas"]
report = {
    "blender": bpy.app.version_string, "parts":len(parts), "bones":len(rig.data.bones),
    "vertices":sum(c["vertex"] for c in counts.values()), "triangles":sum(c["triangle"] for c in counts.values()),
    "normalised_skin_weights": True, "connected_disks":len(parts), "packed_textures":len(parts),
    "frame_count": 61, "rest_displacement_px":rest_error, "loop_return_displacement_px":end_error,
    "max_grip_drift_px":max_grip_error, "z_drift_BU": max_z_drift, "min_triangle_area_ratio": minimum_area_ratio,
    "inverted_triangles": len(folds), "frame_offsets_px":peak, "control_probes":controlled,
    "canvas": manifest["canvas"], "parts_data":counts,
}
if not smoke:
    (ROOT / "blender_qa_v002.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

prefix = "smoke_" if smoke else ""
frames = {1:"rest", 16:"secondary_pose", 31:"joint_pose", 46:"return_pose"}
for frame, label in frames.items():
    scene.frame_set(frame)
    scene.render.filepath = str(ROOT / f"{prefix}blender_{label}.png")
    bpy.ops.render.render(write_still=True)

if render_animation and not smoke:
    timeline = ROOT / "flipbook"
    timeline.mkdir(exist_ok=True)
    scene.render.resolution_percentage = 76
    for frame in range(1,61,3):
        scene.frame_set(frame)
        scene.render.filepath = str(timeline / f"frame_{frame:03d}.png")
        bpy.ops.render.render(write_still=True)

if not smoke:
    scene.frame_set(1)
    mesh_coords = {key: [[round(v.x * 100,3), round(height-v.y*100,3)] for v in points] for key, points in evaluated().items()}
    (ROOT / "projected_mesh_v002.json").write_text(json.dumps(mesh_coords, ensure_ascii=False), encoding="utf-8")


