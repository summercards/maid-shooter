"""Read V109 without saving. Output material batches for pack.mjs and WebP maps."""
import gzip
import json
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

work = Path(sys.argv[sys.argv.index('--') + 1])
work.mkdir(exist_ok=True)
images = {
    'Pacific': ('Pacific.jpg', 2656, 88),
    'Town': ('02_Diner_Street.png', 1024, 79),
    'Buildings': ('Facades.png', 2048, 89),
    'Palms': ('03_Palms.png', 2048, 87),
    'Asphalt': ('Pavement.jpg', 1024, 79),
    'Retired': ('Salvage.jpg', 1248, 82),
    'Glass': ('window.png.001', 648, 86),
    'Contact': ('contact.png.001', 160, 93),
    'Top': ('Lark_Top_BaseColor.jpg', 1824, 91),
    'Side': ('Lark_Side_BaseColor.jpg', 1824, 91),
    'TopNormal': ('Lark_Top_Normal.png', 896, 93),
    'SideNormal': ('Lark_Side_Normal.png', 896, 93),
}

for key, (image, size, quality) in images.items():
    dest = work / (key + '.webp')
    if not dest.exists():
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', 'pipe:0',
                        '-vf', f'scale={size}:-2:flags=lanczos', '-c:v', 'libwebp',
                        '-quality', str(quality), '-threads', '2', '-y', str(dest)],
                       input=bpy.data.images[image].packed_file.data, check=True)

scene = bpy.context.scene
scene.frame_set(1)
graph = bpy.context.evaluated_depsgraph_get()
origin = bpy.data.objects['Truck • suspension'].matrix_world.inverted()
groups = {}
batches = {}
# Diner through Cinema. The yellow stripe and curbs span the whole camera
# frustum, so only props and dashed markings need to wrap.
start, end = 3, 249

def material(m):
    name = m.name
    if name == 'Lark 103 | Smoked glass':
        return 'Tint'
    if name.endswith(('Brake LED', 'Brake lens')):
        return 'Brake'
    if name.startswith('Lantern'):
        return 'Lantern'
    for node in m.node_tree.nodes:
        if node.type == 'TEX_IMAGE':
            for key, (image, _, _) in images.items():
                if node.image.name == image and 'Normal' not in key:
                    return key
    if name.startswith('Lark'):
        return 'Trim'
    return 'Paint'

def batch(group, name):
    key = group + '_' + name
    if key not in batches:
        batches[key] = dict(group=group, name=name, index=[], vertices={}, pos=[],
                            uv=[], norm=[], color=[])
    return batches[key]

def section(y):
    return f'Strip{int((y - start) // ((end - start) / 4))}'

def add_object(o, collection):
    pickup = collection == '01'
    road = o.name.startswith(('Ocean Drive • road', 'Breakwater •'))
    panorama = o.name.startswith(('Pacific curve', 'Old Town'))
    center = o.matrix_world @ (sum((Vector(p) for p in o.bound_box), Vector()) / 8)
    if panorama:
        group = 'Horizon'
    elif pickup:
        group = 'Pickup'
    elif not road:
        if not start <= center.y < end:
            return
        group = section(center.y)

    # Keep the evaluated bevels on the near vehicle, omit them on distant wrecks.
    obj = o.evaluated_get(graph) if pickup else o
    matrix = origin @ obj.matrix_world if pickup else obj.matrix_world.copy()
    if o.name.startswith('Axle tire'):
        pivot = origin @ center
        group = 'Wheel' + ('L' if pivot.x < 0 else 'R') + ('Rear' if pivot.y < 0 else 'Front')
        groups[group] = (pivot.x, pivot.z, -pivot.y)
        matrix.translation -= pivot
    normal_matrix = matrix.to_3x3().inverted().transposed()
    mesh = obj.data
    mesh.calc_loop_triangles()
    tex = mesh.uv_layers.active.data if mesh.uv_layers.active else None
    materials = [(material(m), m.name, tuple(m.diffuse_color[:3])) for m in mesh.materials]
    for tri in mesh.loop_triangles:
        name, source, color = materials[tri.material_index]
        poly = mesh.polygons[tri.polygon_index]
        if road:
            # Longitudinal surfaces have open end caps outside the play area.
            if not start <= poly.center.y < end:
                continue
            through = any(abs(mesh.vertices[v].co.y - poly.center.y) > 100 for v in poly.vertices)
            group = 'Highway' if through else section(poly.center.y)
        has_color = name in ['Buildings', 'Paint', 'Trim', 'Lantern', 'Brake']
        has_normals = name in ['Side', 'Top', 'Trim', 'Paint', 'Tint', 'Retired']
        has_uv = name in images or name == 'Tint'
        if name == 'Top' and (matrix @ poly.center).z < 1.0:
            name = 'Bed'
        if name == 'Side' and group.startswith('Wheel'):
            name = 'Hub'
        if name == 'Buildings':
            brightness = .52 if 'shade' in source else .82 if 'hillside' in source else 1.
            color = (brightness,) * 3
        if source in ('Aged lane paint','Safety yellow'):
            color = tuple(channel * .80 for channel in color)
        if name == 'Trim' and color[0] > .4 and color[1] < .1:
            color = (min(1., color[0]*1.24), color[1]*.52, color[2]*1.12)
        b = batch(group, name)
        for i in tri.loops:
            p = matrix @ mesh.vertices[mesh.loops[i].vertex_index].co
            if road and through:
                p.y = -20 if p.y < 0 else 246
            if name == 'Pacific' and abs(p.z) > 80:
                p.z *= 3
            if name == 'Asphalt':
                uv = (p.x * .137, -p.y * .137)
            elif name == 'Tint':
                uv = (.5 + (p.x if abs(poly.normal.x) < .5 else p.y - 1) * .48, (1.68 - p.z) / .5)
            elif has_uv:
                u, v = tex[i].uv
                uv = (u, 1 - v)
            else:
                uv = ()
            n = (normal_matrix @ mesh.corner_normals[i].vector).normalized() if has_normals else None
            normal = (n.x, n.z, -n.y) if n is not None else ()
            rgba = color if has_color else ()
            pos = (p.x, p.z, -p.y)
            vertex = pos + normal + uv + rgba
            if vertex not in b['vertices']:
                b['vertices'][vertex] = len(b['vertices'])
                b['pos'].extend(pos)
                b['norm'].extend(normal)
                b['uv'].extend(uv)
                b['color'].extend(rgba)
            b['index'].append(b['vertices'][vertex])

for c in bpy.data.collections:
    if c.name[:2] not in ('01', '02', '06', '07', '08', '09'):
        continue
    for o in c.objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith(('V104', 'Boot contact')):
            continue
        add_object(o, c.name[:2])

for b in batches.values():
    b.pop('vertices')
    print(b['group'], b['name'], len(b['index'])//3)
with gzip.open(work / 'meshes.json.gz', 'wt', compresslevel=1) as stream:
    json.dump(dict(groups=groups, batches=list(batches.values())), stream, separators=(',', ':'))
