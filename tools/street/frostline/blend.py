"""Blender 5.2: -b --factory-startup --python-exit-code 1 -P blend.py -- Assets/city.json

Build a clean environment (white.json or city.json) and its linked 12 s drive.
Run from the repository with Node 24 and the game's dependencies installed.
"""
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys

import bmesh
import bpy
import numpy as np


def relative(filename, output):
    return '//' + Path(os.path.relpath(filename, output.parent)).as_posix()


def linear(hex_rgb):
    # Three.Color(hex) and Blender shader sockets use linear RGB.
    return tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
                 for v in (c/255 for c in bytes.fromhex(hex_rgb)))


def scene_for(output, route, white):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = output.stem
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = route['fps']
    scene.frame_start, scene.frame_end = 1, len(route['frames'])
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('Frostline')
    scene.world.color = linear('d8e0e5' if white else 'bbc8d1')
    return scene


def save(output):
    # Both image paths and library paths are already relative to this file.
    bpy.context.scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.clip_end = 600
            view.region_3d.view_perspective = 'CAMERA'
            view.overlay.show_overlays = False
            view.shading.type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=False, compress=True)


def collection(parent, name):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def add(group, name, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.parent = parent
    if data is None:
        obj.empty_display_size = .2
    return obj


def camera(scene, name, parent=None):
    data = bpy.data.cameras.new(name)
    data.sensor_fit, data.sensor_width = 'HORIZONTAL', 36
    data.clip_start, data.clip_end = .1, 600
    scene.camera = add(scene.collection, name, data, parent)
    return scene.camera


def contact_map():
    # Match pack.mjs by reusing the small embedded road shadow from the game.
    # Keep this one packed so the scene does not depend on the game's folder.
    coast = Path(__file__).resolve().parents[3] / 'public/street/coast.glb'
    with coast.open('rb') as source:
        header = source.read(20)
        doc = json.loads(source.read(struct.unpack_from('<I', header, 12)[0]))
        entry = next(image for image in doc['images'] if image['name'] == 'Contact')
        view = doc['bufferViews'][entry['bufferView']]
        source.seek(8 + view['byteOffset'], os.SEEK_CUR)  # Skip the GLB BIN chunk header.
        data = source.read(view['byteLength'])
    image = bpy.data.images.new('Contact.webp', width=1, height=1, alpha=True)
    image.source = 'FILE'
    image.filepath_raw = '//Contact.webp'
    image.pack(data=data, data_len=len(data))
    return image


def atmosphere(node, wire, color, name, white):
    # src/street.ts, chapter 1. Grade before the fog mix in working space.
    if not white:
        palette = {'Pacific':'f4faff', 'Town':'e8f2fc', 'Buildings':'f1f7ff',
                   'Palms':'d5e4ec', 'Asphalt':'f2f7fc', 'Paint':'f2f7fc','Drape':'f1f7ff'}
        if name in palette or name == 'Lantern':
            rgb = (1.55, 1.23, .98) if name == 'Lantern' else linear(palette[name])
            grade = node('MixRGB', -275, 120)
            grade.label = 'Chapter 1'
            grade.blend_type = 'MULTIPLY'
            grade.inputs[0].default_value = 1
            grade.inputs[2].default_value = (*rgb, 1)
            wire(color, grade.inputs[1])
            color = grade.outputs[0]
    if name == 'Pacific' and white:
        return color

    # Mix from fog to surface using the fraction of light transmitted.
    haze = node('MixRGB', -60, 120)
    haze.inputs[1].default_value = (*linear('c5ced3' if white else 'adbcc5'), 1)
    wire(color, haze.inputs[2])
    if name == 'Pacific':
        # 1 - smoothstep(.54, .90, Vgltf) = smoothstep(.10, .46, Vblender)
        split = node('SeparateXYZ', -540, -240)
        wire(node('TexCoord', -760, -240).outputs['UV'], split.inputs[0])
        sky = node('MapRange', -310, -240)
        sky.interpolation_type = 'SMOOTHSTEP'
        sky.inputs['From Min'].default_value = .10
        sky.inputs['From Max'].default_value = .46
        wire(split.outputs['Y'], sky.inputs['Value'])
        wire(sky.outputs['Result'], haze.inputs[0])
    else:
        depth = node('CameraData', -975, -230).outputs['View Z Depth']
        square = node('Math', -750, -230)
        square.operation = 'MULTIPLY'
        wire(depth, square.inputs[0])
        wire(depth, square.inputs[1])
        density = .009 if white else .0105
        coefficient = node('Math', -535, -230)
        coefficient.operation = 'MULTIPLY'
        coefficient.inputs[1].default_value = -density**2
        wire(square.outputs[0], coefficient.inputs[0])
        transmittance = node('Math', -315, -230)
        transmittance.operation = 'EXPONENT'
        wire(coefficient.outputs[0], transmittance.inputs[0])
        wire(transmittance.outputs[0], haze.inputs[0])
    return haze.outputs[0]


def unlit(name, image, white):
    # glTF baseColor = sRGB map decoded to linear RGB × linear COLOR_0.
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    wire = tree.links.new

    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode' + kind)
        n.location = x, y
        return n

    vertex = node('VertexColor', -710, 60)
    vertex.layer_name = 'COLOR_0'
    color = vertex.outputs['Color']
    if image:
        texture = node('TexImage', -840, 400)
        texture.image = image
        if name == 'Asphalt':
            texture.extension = 'MIRROR'
        tint = node('MixRGB', -490, 120)
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1
        wire(color, tint.inputs[1])
        wire(texture.outputs['Color'], tint.inputs[2])
        color = tint.outputs[0]
    color = atmosphere(node, wire, color, name, white)
    emission = node('Emission', 150, 120)
    wire(color, emission.inputs['Color'])
    surface = emission.outputs[0]
    mask = name in ('Buildings', 'Palms', 'Town', 'Drape')
    if image and (mask or name in ('Contact', 'Soft')):
        alpha = texture.outputs['Alpha']
        if mask:
            cutoff = node('Math', -470, 430)
            cutoff.operation = 'GREATER_THAN'
            cutoff.inputs[1].default_value = .4
            wire(alpha, cutoff.inputs[0])
            alpha = cutoff.outputs[0]
        mix = node('MixShader', 370, 220)
        wire(alpha, mix.inputs[0])
        wire(node('BsdfTransparent', 150, 290).outputs[0], mix.inputs[1])
        wire(surface, mix.inputs[2])
        surface = mix.outputs[0]
    wire(surface, node('OutputMaterial', 580, 180).inputs['Surface'])
    return mat


def wind(obj, xyz, cloth, route, shared):
    # Expand the two sin(t + phase) waves in src/street.ts onto four shape
    # keys. Every tree and awning can then share a single editable action.
    x, y, z = xyz.T
    low, high = (5.6, 8.2) if cloth else (1.7, 7.3)
    u = np.clip((z - low) / (high - low), 0, 1)
    smooth = u*u*(3 - 2*u)
    gain = .15*(1 - smooth) if cloth else .087*smooth
    if not np.any(gain):  # Stationary sandbags also use the tree atlas.
        return shared
    obj.shape_key_add(name='Basis')
    for rate, phase, weight in [(1.7, -.39*y + .08*x, gain), (3.3, -.81*y, .34*gain)]:
        for fn, coefficient in [(math.sin, np.cos(phase)), (math.cos, np.sin(phase))]:
            key = obj.shape_key_add(name=f'Wind {rate} {fn.__name__}', from_mix=False)
            key.slider_min = -1
            target = xyz.copy()
            target[:, 0] += weight*coefficient
            key.data.foreach_set('co', target.ravel())
            if not shared:
                for frame, sample in enumerate(route['frames'], 1):
                    key.value = fn(rate * sample['road'][1] / route['speed'])
                    key.keyframe_insert('value', frame=frame)
    animation = obj.data.shape_keys.animation_data_create()
    if shared:
        animation.action, animation.action_slot = shared
    return animation.action, animation.action_slot


def geometry(group, item, material, route, shared):
    label = item.get('label') or group.name + '_' + item['name']
    # Three (x, z, -y) -> Blender (x, y, z), preserving triangle winding.
    xyz = np.asarray(item['pos'], np.float32).reshape(-1, 3)[:, [0, 2, 1]]
    xyz[:, 1] *= -1
    faces = np.asarray(item['index'], np.int32).reshape(-1, 3)
    if not len(faces) or faces.min() < 0 or faces.max() >= len(xyz):
        raise ValueError(f'Invalid triangle indices for {label}')
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(xyz.tolist(), [], faces.tolist())
    rgba = np.ones((len(xyz), 4), np.float32)
    if item.get('color'):
        rgba[:, :3] = np.asarray(item['color'], np.float32).reshape(len(xyz), 3)
    colors = mesh.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT')
    colors.data.foreach_set('color', rgba.ravel())
    if item.get('uv'):
        uv = np.asarray(item['uv'], np.float32).reshape(len(xyz), 2)
        uv[:, 1] = 1 - uv[:, 1]
        layer = mesh.uv_layers.new(name='UVMap', do_init=False)
        layer.uv.foreach_set('vector', uv[faces].ravel())
    mesh.materials.append(material)
    mesh.update()
    obj = add(group, label, mesh)
    obj['source_label'] = label
    if item['name'] in ('Drape', 'Palms') and 'TEX_IMAGE' in {n.type for n in material.node_tree.nodes}:
        return wind(obj, xyz, item['name'] == 'Drape', route, shared)
    return shared


def build(source, data, output, route):
    scene = scene_for(output, route, data['white'])
    groups, materials, images = {}, {}, {}
    wind_action = None
    for item in data.get('objects') or data['batches']:
        group, name = item['group'], item['name']
        if group not in groups:
            groups[group] = collection(scene.collection, group)
        if name not in materials:
            tile = data.get('tiles', {}).get(name)
            if tile and tile not in images:
                path = (source.parent / tile).resolve(strict=True)
                images[tile] = bpy.data.images.load(str(path))
                images[tile].filepath_raw = relative(path, output)
            image = contact_map() if name == 'Contact' and not tile else images.get(tile)
            materials[name] = unlit(name, image, data['white'])
        wind_action = geometry(groups[group], item, materials[name], route, wind_action)
    concept = camera(scene, 'Camera • concept')
    concept.location = (0, 0, 2.62)
    concept.rotation_euler = (math.pi/2, 0, 0)
    concept.data.lens = 26
    concept.data.shift_x = concept.data.shift_y = 0
    save(output)
    return list(groups)


def proxies(scene, road, scale):
    # Visibility and scale probes only. The game supplies the actual models.
    group = collection(scene.collection, 'Review • placeholders')
    truck = add(group, 'Truck • suspension', parent=road)
    rider = add(group, 'Rider • attachment', parent=road)
    rider.scale = (scale,) * 3
    light = bpy.data.lights.new('Proxy light', 'SUN')
    light.energy = 2
    add(group, light.name, light).rotation_euler = (.65, -.6, .2)

    def block(name, parent, position, size, rgb, sphere=False):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        if sphere:
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.5)
        else:
            bmesh.ops.create_cube(bm, size=1)
        bm.to_mesh(mesh)
        bm.free()
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*rgb, 1)
        mesh.materials.append(material)
        obj = add(group, name, mesh, parent)
        obj.location, obj.scale = position, size

    steel = (.12, .17, .21)
    block('Proxy • chassis', truck, (0, -.03125, .4145), (2.31, 4.5175, .807), steel)
    block('Proxy • cab', truck, (0, 1.01, 1.314), (2.09, 1.61, .992), (.19, .26, .30))
    block('Proxy • mirror span', truck, (0, 1.24, 1.19), (2.73, .15, .16), steel)
    block('Proxy • rider', rider, (0, 0, .66), (.44, .28, 1.32), (.44, .26, .11))
    block('Proxy • head', rider, (0, 0, 1.46), (.27, .26, .28), (.74, .52, .27), True)
    return truck, rider


def drive(master, groups, output, route, white):
    scene = scene_for(output, route, white)
    # Only link the environment collections. The concept camera stays in the master.
    with bpy.data.libraries.load(str(master), link=True) as (_, library):
        library.collections = groups
    environment = collection(scene.collection, 'Frostline • linked street')
    sections = {}
    for group in library.collections:
        instance = add(environment, group.name)
        instance.instance_type = 'COLLECTION'
        instance.instance_collection = group
        sections[group.name] = instance
    library.collections[0].library.filepath = relative(master, output)
    road = add(scene.collection, 'Truck • road position')
    road['speed_m_s'] = route['speed']
    truck, rider = proxies(scene, road, route['frames'][0]['scale'])
    eye = camera(scene, 'Camera • chase springs', road)
    for obj in (eye, truck, rider):
        obj.rotation_mode = 'QUATERNION'
    for frame, label in [(1, 'Center'), (57, 'Left'), (141, 'Right'), (229, 'Close'), (288, 'Return')]:
        scene.timeline_markers.new(label, frame=frame)

    for frame, sample in enumerate(route['frames'], 1):
        road.location = sample['road']
        road.keyframe_insert('location', frame=frame)
        for obj, position, rotation in [(eye, 'eye', 'rotation'), (truck, 'truck', 'suspension'),
                                        (rider, 'mount', 'orientation')]:
            obj.location = sample[position]
            obj.rotation_quaternion = sample[rotation]
            obj.keyframe_insert('location', frame=frame)
            obj.keyframe_insert('rotation_quaternion', frame=frame)
        for prop in ('lens', 'shift_x', 'shift_y'):
            setattr(eye.data, prop, sample[prop])
            eye.data.keyframe_insert(prop, frame=frame)
        # The truck advances here. Three instead moves the road towards a fixed truck.
        distance = sample['road'][1]
        for name, section in sections.items():
            if name == 'Horizon':
                section.location.y = distance
            elif name in ('Strip0', 'Strip1', 'Strip2', 'Strip3'):
                trigger = 3 + (int(name[-1]) + 1)*61.5 + 14
                section.location.y = 246 * math.ceil((distance - trigger)/246)
            else:
                continue
            section.keyframe_insert('location', index=1, frame=frame)
    for obj in [road, eye, eye.data, truck, rider, *sections.values()]:
        anim = obj.animation_data
        if anim:
            bag = anim.action.layers[0].strips[0].channelbag(anim.action_slot)
            for curve in bag.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation = 'CONSTANT' if obj.name.startswith('Strip') else 'LINEAR'
    save(output)


if __name__ == '__main__':
    source = Path(sys.argv[sys.argv.index('--') + 1]).resolve(strict=True)
    root = source.parent.parent
    review = root / 'Review'
    review.mkdir(exist_ok=True)
    data = json.loads(source.read_text(encoding='utf8'))
    master = review / 'Frostline_White.blend' if data['white'] else root / 'Frostline_Base.blend'
    test = review / ('Frostline_White_Drive.blend' if data['white'] else 'Frostline_Drive.blend')
    route = json.loads(subprocess.check_output(['node', Path(__file__).with_name('camera.mjs')]))
    groups = build(source, data, master, route)
    drive(master, groups, test, route, data['white'])
    print(f'Frostline: {master} and {test} ({len(groups)} groups, {len(route["frames"])} frames)')
