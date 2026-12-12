"""Run in a fresh background Blender process. Source is never saved by this script."""
import argparse
import json
import struct
import sys
from pathlib import Path
import bpy

def name_clip(path, name):
    data = path.read_bytes()
    count = struct.unpack_from('<I', data, 12)[0]
    document = json.loads(data[20:20 + count])
    animations = document.get('animations', [])
    if len(animations) != 1:
        raise RuntimeError(f'Expected one animation, got {len(animations)}')
    animations[0]['name'] = name
    body = json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode()
    body += b' ' * (-len(body) % 4)
    tail = data[20 + count:]
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, 20 + len(body) + len(tail))
                     + struct.pack('<I4s', len(body), b'JSON') + body + tail)

parser = argparse.ArgumentParser()
parser.add_argument('--clip', required=True, help='Action name, or Base')
parser.add_argument('--out', required=True, type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
scene = bpy.context.scene
rig = next(o for o in scene.objects if o.type == 'ARMATURE')
base = args.clip == 'Base'
if not base:
    track = rig.animation_data.nla_tracks.get(args.clip)
    if track is None:
        raise ValueError('Unknown clip: ' + args.clip)
    strip = track.strips[0]
    scene.frame_start = int(strip.frame_start)
    scene.frame_end = int(strip.frame_end)
scene.frame_set(scene.frame_start)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
for o in scene.objects:
    if o.type != 'MESH':
        continue
    for modifier in list(o.modifiers):
        if modifier.type == 'NODES' and modifier.name == 'Material coverage':
            o.modifiers.remove(modifier)
    o.select_set(True)
for material in bpy.data.materials:
    if not material.node_tree:
        continue
    tree = material.node_tree
    pbr = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    tree.links.new(pbr.outputs[0], output.inputs[0])
    material.surface_render_method = 'BLENDED'
args.out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(args.out), export_format='GLB',
    use_selection=True, export_extras=True, export_animations=not base,
    export_animation_mode='SCENE', export_anim_scene_split_object=False,
    export_frame_range=True, export_anim_slide_to_zero=True, export_force_sampling=True,
    export_skins=True, export_morph=True, export_morph_animation=True,
    export_yup=True, export_texcoords=True, export_normals=True)
if not base:
    name_clip(args.out, args.clip)
