"""Inspect source-UV ownership at symptomatic pixels in the marked Blender frame."""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_cloth_strain import bpy, camera_projector, main_image, named_parts, np, project_mesh, triangle_matrices


SAMPLE_PIXELS = ((710, 261), (795, 276), (807, 281), (835, 286), (821, 297))
SELECTED_FRAME = 6


def hits_at_frame(scene, manifest):
    scene.frame_set(SELECTED_FRAME)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    projection, pixels = camera_projector(scene, depsgraph)
    layer_metadata = {entry["id"]: entry for entry in manifest["layers"]}
    points = np.array(SAMPLE_PIXELS, dtype=np.float64) + .5
    hits = {f"{x},{y}": [] for x, y in SAMPLE_PIXELS}
    for layer_id, objects in named_parts(scene).items():
        if layer_id not in layer_metadata or len(objects) != 1:
            continue
        obj = objects[0]
        image = main_image(obj)
        if image is None or image.channels != 4 or obj.hide_render:
            continue
        width, height = image.size
        values = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(values)
        pixels_rgba = values.reshape(height, width, 4)
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            xy = project_mesh(mesh, evaluated.matrix_world, projection, pixels)
            mesh_tris = np.array([tri.vertices[:] for tri in mesh.loop_triangles], dtype=np.int32)
            loop_tris = np.array([tri.loops[:] for tri in mesh.loop_triangles], dtype=np.int32)
            rig_uvs = np.array([loop.uv[:] for loop in mesh.uv_layers.active.data])
            triangles = xy[mesh_tris]
            matrices = triangle_matrices(triangles)
            invertible = abs(np.linalg.det(matrices)) > 1e-8
            identities = np.flatnonzero(invertible)
            inverse = np.linalg.inv(matrices[invertible])
            start_verts = triangles[invertible, 0]
            entry = layer_metadata[layer_id]
            left, top, _, _ = entry["bbox"]
            for sample, point in zip(SAMPLE_PIXELS, points):
                coeff = np.einsum("nij,nj->ni", inverse, point - start_verts)
                bary = np.column_stack((1 - coeff.sum(axis=1), coeff))
                inside = np.flatnonzero((bary >= -1e-6).all(axis=1))
                for selected in inside:
                    it = identities[selected]
                    u, v = bary[selected] @ rig_uvs[loop_tris[it]]
                    image_x = int(np.clip(np.floor(u * width), 0, width - 1))
                    image_y = int(np.clip(np.floor(v * height), 0, height - 1))
                    color = np.rint(pixels_rgba[image_y, image_x] * 255).astype(int)
                    if color[3] < 4:
                        continue
                    hits[f"{sample[0]},{sample[1]}"].append({
                        "id": layer_id,
                        "order": entry["order"],
                        "source_texel_xy": [left + image_x, top + height - 1 - image_y],
                        "texture_rgba_8bit": color.tolist(),
                    })
                    break
        finally:
            evaluated.to_mesh_clear()
    return {
        location: sorted(entries, key=lambda item: item["order"], reverse=True)
        for location, entries in hits.items()
    }


def main():
    manifest_path, output_path = map(Path, sys.argv[sys.argv.index("--") + 1:])
    scene = bpy.context.scene
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    previous = scene.frame_current
    try:
        owners = hits_at_frame(scene, manifest)
    finally:
        scene.frame_set(previous)
    payload = {"frame": SELECTED_FRAME, "sample_pixels_front_to_back": owners}
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload))


if __name__ == "__main__":
    main()
