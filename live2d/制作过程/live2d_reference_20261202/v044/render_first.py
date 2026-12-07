import bpy,json
from pathlib import Path
o=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.startswith("03")
out=o/"初步实渲";out.mkdir(exist_ok=True)
s.render.resolution_percentage=58
s.render.image_settings.file_format="PNG"
s.render.film_transparent=True
for f in (1,38,84,120,160,185,192,205,229):
    s.frame_set(f)
    s.render.filepath=str(out/f"frame_{f:03d}.png")
    bpy.ops.render.render(write_still=True)
