"""Extract V110 packed atlases and keyed poses without saving the scene.

Run at the repository root with Blender 5.2 and ffmpeg (libwebp) in PATH:
blender -b live2d/V110_CoastalRun/Rosalia_R05_CoastalRun.blend \
    --python-exit-code 1 --python tools/horde/extract.py
"""
import json
from pathlib import Path
from subprocess import run

import bpy


def export_images(out):
    for atlas in [f'Motion{i}' for i in range(4)] + ['Stride']:
        png = bpy.data.images[atlas + '.png'].packed_file.data
        # Finer sampling for the larger brute and shared alternate strides.
        size = '1280:1600' if atlas in ('Motion2', 'Stride') else '1024:1280'
        run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', '-',
             '-vf', f'scale={size}:flags=lanczos', '-c:v', 'libwebp',
             '-quality', '89', '-frames:v', '1', str(out / (atlas + '.webp'))],
            input=png, check=True)
    (out / 'contact.png').write_bytes(bpy.data.images['contact.png.001'].packed_file.data)


def extract_poses(style):
    # Use the first actor with both a complete run cycle and the authored fall.
    actor = next(o for o in bpy.data.collections['03 • Pursuit'].objects
                 if o.get('Style') == style and o.parent['LungeStart'] > 16
                 and o.parent['FallStart'] == o.parent['LungeStart'] + 8)
    anim = actor.animation_data
    bag = anim.action.layers[0].strips[0].channelbag(anim.action_slot)
    curves = {(curve.data_path, curve.array_index): curve for curve in bag.fcurves}
    start = actor.parent['LungeStart']

    def sample(frame):
        def read(name, axis):
            return curves[name, axis].evaluate(frame)
        # V110 shader packs the atlas rectangle and stride switch in RGBA.
        u, v, flag, dv = (read('color', i) for i in range(4))
        atlas = 4 if flag > .5 else style - 1
        x, z = read('location', 0), read('location', 2)
        w, h = read('scale', 0), read('scale', 2)
        # Preserve the signed width to flip the leading leg in the second stride.
        return [atlas, *(round(n, 6) for n in (u, v, flag % .5, dv, x, z, w, h))]

    frames = [sample(f) for f in range(start - 16, start + 16)]
    assert all(abs(p[-2]) > .2 and p[-1] > .1 for p in frames)
    return frames


out = Path(__file__).resolve().parents[2] / 'public' / 'horde'
out.mkdir(parents=True, exist_ok=True)
poses = [extract_poses(style) for style in range(1, 5)]
(out / 'poses.json').write_text(json.dumps(poses, separators=(',', ':')) + '\n')
export_images(out)
