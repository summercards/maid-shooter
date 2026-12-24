"""Render actual scene frames from the reopened shot with the saved camera and DOF."""

import sys, bpy
from pathlib import Path

out, *parts = sys.argv[sys.argv.index("--") + 1 :]
out = Path(out)
out.mkdir(exist_ok=True, parents=True)
s = bpy.context.scene
s.render.image_settings.media_type = "IMAGE"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 15
s.render.filepath = str(out / "####") + ".png"
s.render.use_file_extension = True
s.render.use_overwrite = False
s.render.use_placeholder = False
for part in parts:
    first, *end = map(int, part.split("-"))
    s.frame_start = first
    s.frame_end = end[0] if end else first
    s.frame_step = 1
    s.frame_set(first)
    print("INTERVAL", s.frame_start, s.frame_end, flush=True)
    bpy.ops.render.render(animation=True)
