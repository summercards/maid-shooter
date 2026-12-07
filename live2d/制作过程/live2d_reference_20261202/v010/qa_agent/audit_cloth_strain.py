"""Read-only Blender probe for projected 2-D triangle strain near a marked garment seam."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np


DEFAULT_LAYERS = ("skirt_lace", "skirt_lace_back", "skirt_front", "skirt_back", "skirt_edge")
AREA_EPSILON = 1e-6


def read_args():
    user_args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regions", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--scene")
    parser.add_argument("--layer", action="append")
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=49)
    parser.add_argument("--rest-frame", type=int, default=1)
    parser.add_argument("--selection-frame", type=int)
    return parser.parse_args(user_args)


def named_parts(scene):
    by_id = {}
    for obj in scene.objects:
        if obj.type == "MESH" and obj.get("layer_id"):
            part_id = str(obj["layer_id"])
            by_id.setdefault(part_id, []).append(obj)
    return by_id


def choose_scene(requested, layer_ids):
    if requested:
        scene = bpy.data.scenes.get(requested)
        if scene is None:
            raise ValueError(f"Unknown scene: {requested}")
        return scene
    for scene in (bpy.context.scene, *bpy.data.scenes):
        if scene is not None and scene.camera is not None and set(layer_ids) <= set(named_parts(scene)):
            return scene
    raise ValueError(f"No camera scene contains all requested semantic layers: {layer_ids}")


def camera_projector(scene, depsgraph):
    width = scene.render.resolution_x
    height = scene.render.resolution_y
    camera = scene.camera.evaluated_get(depsgraph)
    view = camera.matrix_world.normalized().inverted()
    projection = camera.calc_matrix_camera(
        depsgraph,
        x=width, y=height,
        scale_x=scene.render.pixel_aspect_x,
        scale_y=scene.render.pixel_aspect_y,
    )
    return np.array(projection @ view, dtype=np.float64), np.array([width, height])


def project_mesh(mesh, matrix_world, camera_matrix, pixels):
    xyz = np.empty(3 * len(mesh.vertices), dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz)
    homogeneous = np.column_stack((xyz.reshape(-1, 3), np.ones(len(mesh.vertices))))
    combined = camera_matrix @ np.asarray(matrix_world, dtype=np.float64)
    clip = homogeneous @ combined.T
    ndc = clip[:, :2] / clip[:, 3:4]
    return (ndc * [0.5, -0.5] + 0.5) * pixels


def main_image(obj):
    images = {}
    for slot in obj.material_slots:
        material = slot.material
        if material and material.use_nodes and material.node_tree:
            for node in material.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image:
                    images[node.image.name_full] = node.image
    return next(iter(images.values())) if len(images) == 1 else None


def triangle_sample_alpha(obj, mesh, triangle_loops):
    image = main_image(obj)
    active = mesh.uv_layers.active
    if image is None or active is None or image.channels != 4 or min(image.size) == 0:
        return np.ones(len(triangle_loops)), "geometry_only"
    width, height = image.size
    rgba = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(rgba)
    alpha = rgba.reshape(height, width, 4)[..., 3]
    vertex_uv = np.empty(len(active.data) * 2, dtype=np.float32)
    active.data.foreach_get("uv", vertex_uv)
    triangle_corners = vertex_uv.reshape(-1, 2)[triangle_loops]
    barycentric = np.array([
        [1/3, 1/3, 1/3], [.66, .17, .17], [.17, .66, .17], [.17, .17, .66],
        [.45, .45, .1], [.45, .1, .45], [.1, .45, .45],
    ])
    samples = np.einsum("bi,tij->tbj", barycentric, triangle_corners)
    x = np.clip(np.floor(samples[..., 0] * width).astype(int), 0, width - 1)
    y = np.clip(np.floor(samples[..., 1] * height).astype(int), 0, height - 1)
    return alpha[y, x].mean(axis=1), "seven_uv_alpha_samples"


def snapshot(object_map, scene, frame, build_metadata=False):
    scene.frame_set(frame)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    camera_matrix, pixels = camera_projector(scene, depsgraph)
    result = {}
    for part_id, obj in object_map.items():
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            scene_xy = project_mesh(mesh, evaluated.matrix_world, camera_matrix, pixels)
            entry = {"positions": scene_xy}
            if build_metadata:
                mesh.calc_loop_triangles()
                triangles = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
                loops = triangles.copy()
                mesh.loop_triangles.foreach_get("vertices", triangles)
                mesh.loop_triangles.foreach_get("loops", loops)
                triangles = triangles.reshape(-1, 3)
                loops = loops.reshape(-1, 3)
                alpha, alpha_mode = triangle_sample_alpha(obj, mesh, loops)
                entry.update(triangles=triangles, triangle_alpha=alpha, alpha_mode=alpha_mode)
            result[part_id] = entry
        finally:
            evaluated.to_mesh_clear()
    return result


def determinant(matrix):
    return matrix[:, 0, 0] * matrix[:, 1, 1] - matrix[:, 0, 1] * matrix[:, 1, 0]


def triangle_matrices(triangles):
    return np.swapaxes(triangles[:, 1:] - triangles[:, :1], 1, 2)


def edge_lengths(triangles):
    return np.linalg.norm(np.roll(triangles, -1, axis=1) - triangles, axis=2)


def clip_half_plane(vertices, axis, edge, direction):
    if not vertices:
        return vertices
    output = []
    previous = vertices[-1]
    prev_in = (previous[axis] - edge) * direction >= 0
    for point in vertices:
        inside = (point[axis] - edge) * direction >= 0
        if inside != prev_in:
            scale = (edge - previous[axis]) / (point[axis] - previous[axis])
            output.append(previous + scale * (point - previous))
        if inside:
            output.append(point)
        previous, prev_in = point, inside
    return output


def clipped_triangle_area(triangle, box):
    polygon = list(triangle)
    left, top, right, bottom = box
    for axis, cutoff, direction in ((0, left, 1), (0, right, -1), (1, top, 1), (1, bottom, -1)):
        polygon = clip_half_plane(polygon, axis, cutoff, direction)
        if len(polygon) < 3:
            return 0.0
    xy = np.array(polygon) - polygon[0]
    cross = xy[:, 0] * np.roll(xy[:, 1], -1) - xy[:, 1] * np.roll(xy[:, 0], -1)
    return abs(cross.sum()) / 2


def region_weights(picked_triangles, rest_areas, alpha, box):
    left, top, right, bottom = box
    lower = picked_triangles.min(axis=1)
    upper = picked_triangles.max(axis=1)
    in_roi = ((upper[:, 0] > left) & (lower[:, 0] < right)
              & (upper[:, 1] > top) & (lower[:, 1] < bottom))
    inside = ((lower[:, 0] >= left) & (upper[:, 0] <= right)
              & (lower[:, 1] >= top) & (upper[:, 1] <= bottom))
    weights = np.zeros(len(rest_areas), dtype=np.float64)
    weights[inside] = (rest_areas * alpha)[inside]
    picked_areas = abs(determinant(triangle_matrices(picked_triangles))) / 2
    partial = in_roi & ~inside & (picked_areas > AREA_EPSILON) & (alpha > 0)
    for vertex_index in np.flatnonzero(partial):
        clipped = clipped_triangle_area(picked_triangles[vertex_index], box)
        share = min(1.0, clipped / picked_areas[vertex_index])
        weights[vertex_index] = rest_areas[vertex_index] * share * alpha[vertex_index]
    return weights


def statistical_ranges(values, weights):
    order = np.argsort(values)
    ordered = values[order]
    sample_weights = weights[order]
    percentiles = (np.cumsum(sample_weights) - sample_weights / 2) / sample_weights.sum()
    p05, p50, p95, p99 = np.interp([.05, .5, .95, .99], percentiles, ordered)
    return {key: round(float(value), 6) for key, value in
            zip(("min", "p05", "p50", "p95", "p99", "max"),
                (ordered[0], p05, p50, p95, p99, ordered[-1]))}


def analyze_frame(statistics, triangles, positions, frame_number):
    posed = positions[triangles]
    F = triangle_matrices(posed) @ statistics["rest_inverse"]
    signed_area_ratio = determinant(F)
    trace = np.sum(F * F, axis=(1, 2))
    sigma_high = np.sqrt(np.maximum(0, (trace + np.sqrt(np.maximum(0, trace**2 - 4 * signed_area_ratio**2))) / 2))
    sigma_low = abs(signed_area_ratio) / np.maximum(sigma_high, 1e-12)
    edges = edge_lengths(posed) / statistics["rest_edges"]
    results = {}
    for name, weights in statistics["regions"].items():
        selected = weights > AREA_EPSILON
        if not selected.any():
            continue
        mass = weights[selected]
        flip = signed_area_ratio[selected] < -1e-6
        results[name] = {
            "frame": frame_number,
            "singular_max": statistical_ranges(sigma_high[selected], mass),
            "singular_min": statistical_ranges(sigma_low[selected], mass),
            "edge_max": statistical_ranges(edges.max(axis=1)[selected], mass),
            "edge_min": statistical_ranges(edges.min(axis=1)[selected], mass),
            "signed_area_ratio": statistical_ranges(signed_area_ratio[selected], mass),
            "area_share_flipped": round(float(mass[flip].sum() / mass.sum()), 8),
            "flipped_triangles": int(flip.sum()),
        }
    return results


def summarize(values):
    p95 = max(values, key=lambda item: item["singular_max"]["p95"])
    p05 = min(values, key=lambda item: item["singular_min"]["p05"])
    edge = max(values, key=lambda item: item["edge_max"]["p95"])
    local = max(values, key=lambda item: item["singular_max"]["max"])
    flips = max(values, key=lambda item: item["area_share_flipped"])
    return {
        "peak_sigma_max_p95": p95["singular_max"]["p95"], "peak_sigma_max_p95_frame": p95["frame"],
        "lowest_sigma_min_p05": p05["singular_min"]["p05"], "lowest_sigma_min_p05_frame": p05["frame"],
        "peak_edge_stretch_p95": edge["edge_max"]["p95"], "peak_edge_stretch_p95_frame": edge["frame"],
        "worst_single_triangle_sigma_max": local["singular_max"]["max"], "worst_single_triangle_frame": local["frame"],
        "max_flipped_area_share": flips["area_share_flipped"], "max_flipped_area_share_frame": flips["frame"],
    }


def prepare(rest, selections, region_definitions, part_id):
    triangle_ids = rest["triangles"]
    rest_triangles = rest["positions"][triangle_ids]
    rest_area = abs(determinant(triangle_matrices(rest_triangles))) / 2
    valid = rest_area > AREA_EPSILON
    triangles = triangle_ids[valid]
    literal_regions = {}
    for region in region_definitions:
        select = selections[region["selection_frame"]][part_id]
        literal_regions[region["name"]] = region_weights(
            select["positions"][triangles], rest_area[valid], rest["triangle_alpha"][valid], region["box"]
        )
    return triangles, {
        "rest_inverse": np.linalg.inv(triangle_matrices(rest_triangles[valid])),
        "rest_edges": edge_lengths(rest_triangles[valid]),
        "regions": literal_regions,
        "excluded_degenerate": int((~valid).sum()),
    }


def main():
    args = read_args()
    region_info = json.loads(args.regions.read_text(encoding="utf-8"))
    layer_ids = args.layer or DEFAULT_LAYERS
    scene = choose_scene(args.scene, layer_ids)
    objects_by_id = named_parts(scene)
    if any(len(objects_by_id.get(layer_id, ())) != 1 for layer_id in layer_ids):
        raise ValueError("Each requested layer ID must occur exactly once in the chosen scene")
    objects = {layer_id: objects_by_id[layer_id][0] for layer_id in layer_ids}
    selected_frame = args.selection_frame if args.selection_frame is not None else region_info["selection_frame"]
    regions = [{
        **region,
        "selection_frame": args.selection_frame if args.selection_frame is not None else region.get(
            "selection_frame", selected_frame
        ),
    } for region in region_info["regions"]]
    selected_frames = sorted({region["selection_frame"] for region in regions})
    source = {
        "file": bpy.data.filepath,
        "scene": scene.name,
        "camera": scene.camera.name,
        "screen_canvas": [scene.render.resolution_x, scene.render.resolution_y],
        "rest_frame": args.rest_frame,
        "selection_frame": selected_frame,
        "selection_frames": selected_frames,
        "frame_interval_inclusive": [args.start, args.end],
        "roi_config": region_info,
        "weighting": "per-triangle rest projected area × intersection fraction in selected pose × seven-point UV alpha where available",
        "scope": "Projected local mesh strain. Draw-order occlusion and appearance are not classified.",
        "layers": {},
    }
    original_frame = scene.frame_current
    view_layer = scene.view_layers[0]
    with bpy.context.temp_override(scene=scene, view_layer=view_layer):
        rest = snapshot(objects, scene, args.rest_frame, build_metadata=True)
        selections = {frame: snapshot(objects, scene, frame) for frame in selected_frames}
        static = {key: prepare(rest[key], selections, regions, key) for key in layer_ids}
        for key in layer_ids:
            item = rest[key]
            stats = static[key][1]
            source["layers"][key] = {
                "object": objects[key].name,
                "vertices": len(item["positions"]),
                "triangles": len(item["triangles"]),
                "excluded_rest_degenerate_triangles": stats["excluded_degenerate"],
                "texture_weighting": item["alpha_mode"],
                "regions": {
                    name: {"triangle_count": int((w > AREA_EPSILON).sum()),
                           "weighted_rest_area_px2": round(float(w.sum()), 6),
                           "frames": []}
                    for name, w in stats["regions"].items()
                },
            }
        try:
            for frame in range(args.start, args.end + 1):
                sample = snapshot(objects, scene, frame)
                for key in layer_ids:
                    positions = sample[key]["positions"]
                    if len(positions) != len(rest[key]["positions"]):
                        raise ValueError(f"{key} evaluated vertex topology changed at frame {frame}")
                    triangles, stats = static[key]
                    analyzed = analyze_frame(stats, triangles, positions, frame)
                    for name, result in analyzed.items():
                        source["layers"][key]["regions"][name]["frames"].append(result)
        finally:
            scene.frame_set(original_frame)
    for part in source["layers"].values():
        for region in part["regions"].values():
            if region["frames"]:
                region["summary"] = summarize(region["frames"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Cloth strain audit: {len(layer_ids)} layers, frames {args.start}–{args.end}, wrote {args.output}")


if __name__ == "__main__":
    main()
