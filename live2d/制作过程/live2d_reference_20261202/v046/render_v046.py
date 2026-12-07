import bpy
from pathlib import Path
o=Path(__file__).resolve().parent/"实渲"
o.mkdir(exist_ok=True)
s=bpy.context.scene
assert s.name.startswith("03") and s.frame_end==228
s.render.resolution_percentage=50
s.render.image_settings.file_format="PNG"
s.render.image_settings.color_mode="RGBA"
s.render.image_settings.compression=22
s.render.film_transparent=True
s.render.filepath=str(o/"frame_")
bpy.ops.render.render(animation=True)
