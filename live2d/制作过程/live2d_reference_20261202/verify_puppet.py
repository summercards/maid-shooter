import json
from collections import Counter
from math import radians
from pathlib import Path

import bpy

ROOT = Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202")
scene = bpy.context.scene
assert scene.name == "Live2D｜参考图面片", [s.name for s in bpy.data.scenes]
assert len(bpy.data.scenes) == 1
manifest = json.loads((ROOT / "layers" / "layers.json").read_text(encoding="utf-8-sig"))
objects = {o["layer_id"]: o for o in scene.objects if "layer_id" in o}
rig, = (obj for obj in scene.objects if obj.type == "ARMATURE")
assert set(objects) == {item["id"] for item in manifest["layers"]}
assert len(bpy.data.libraries) == 0, "External libraries remain"
expected_groups = {"腿部", "臀部", "裙摆", "身体", "手臂", "头发", "脸部", "枪械"}
assert expected_groups <= {o.users_collection[0].name for o in objects.values()}

for part in manifest["layers"]:
    obj = objects[part["id"]]
    assert obj.type == "MESH" and obj.data.uv_layers.active
    assert all(len(face.vertices) == 3 for face in obj.data.polygons)
    assert abs(obj.dimensions.z) < 1e-6
    assert obj.parent == rig and len(obj.modifiers) == 1 and obj.modifiers[0].object == rig
    assert obj["draw_order"] == part["order"]
    assert list(obj["source_bbox"]) == part["bbox"]
    assert obj["hidden_fill_px"] == int(part.get("hidden_fill_px", 0))
    group_names = [vg.name for vg in obj.vertex_groups]
    assert all(rig.data.bones[name].use_deform for name in group_names)
    for vertex in obj.data.vertices:
        assert abs(sum(vg.weight for vg in vertex.groups) - 1.0) < 1e-5
    image, = [node.image for node in obj.active_material.node_tree.nodes if node.type == "TEX_IMAGE"]
    assert image.packed_file and image.packed_file.size > 0
    assert tuple(image.size) == (part["bbox"][2] - part["bbox"][0], part["bbox"][3] - part["bbox"][1])

def coordinates_by_layer():
    dg = bpy.context.evaluated_depsgraph_get()
    points = {}
    for name, o in objects.items():
        evaluated = o.evaluated_get(dg)
        points[name] = [evaluated.matrix_world @ v.co for v in evaluated.data.vertices]
    return points

def deviations(baseline, actual):
    return {
        name: max((q-p).length for q, p in zip(actual[name], rest))
        for name, rest in baseline.items()
    }

scene.frame_set(1)
rest = coordinates_by_layer()
def baseline_error():
    base_world = {i: [o.matrix_world @ v.co for v in o.data.vertices] for i, o in objects.items()}
    return max(deviations(base_world, rest).values())
assert baseline_error() < 1e-5
scene.frame_set(25)
pose = coordinates_by_layer()
delta = deviations(rest, pose)
moved = {name: round(100 * d, 3) for name, d in delta.items() if d > 0.002}
assert len(moved) > (len(objects) * 0.70), moved
assert max(abs(v.z - baseline.z) for name, coords in pose.items() for v, baseline in zip(coords, rest[name])) < 1e-5
scene.frame_set(37)
return_error = max(deviations(rest, coordinates_by_layer()).values())
assert return_error < 1e-5

# Isolate each joint from the animation so that independent binding is measured directly.
animation = rig.animation_data.action
rig.animation_data.action = None
scene.frame_set(1)
tested = {}
weighted_bones = sorted({vg.name for obj in objects.values() for vg in obj.vertex_groups})
for name in weighted_bones:
    pb = rig.pose.bones[name]
    pb.rotation_euler.z = radians(5)
    bpy.context.view_layer.update()
    changed = deviations(rest, coordinates_by_layer())
    assert max(changed.values()) > 0.001, (name, changed)
    tested[name] = sorted(part for part, offset in changed.items() if offset > 0.001)
    pb.rotation_euler.z = 0.0
rig.animation_data.action = animation
scene.frame_set(1)
bpy.context.view_layer.update()

report = {
    "blender": bpy.app.version_string,
    "scene": scene.name,
    "parts": len(objects),
    "groups": dict(Counter(o.users_collection[0].name for o in objects.values())),
    "packed_images": len(objects),
    "bones": len(rig.data.bones),
    "vertices": sum(len(o.data.vertices) for o in objects.values()),
    "triangles": sum(len(o.data.polygons) for o in objects.values()),
    "painted_underlap_layer_pixels": sum(int(o["hidden_fill_px"]) for o in objects.values()),
    "rest_weight_error_bu": baseline_error(),
    "return_error_bu": return_error,
    "pose_moved_parts_px": moved,
    "isolated_bone_influence": tested,
    "render_engine": scene.render.engine,
}
(ROOT / "blender_qa.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("BLENDER_QA", json.dumps(report, ensure_ascii=True))
for frame, filename in [(1, "blender_rest.png"), (13, "blender_secondary_pose.png"), (25, "blender_joint_pose.png")]:
    scene.frame_set(frame)
    scene.render.filepath = str(ROOT / filename)
    bpy.ops.render.render(write_still=True)
    assert Path(scene.render.filepath).stat().st_size > 10000
scene.frame_set(1)

