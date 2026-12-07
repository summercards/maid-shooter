import bpy
from pathlib import Path
p=Path(__file__).resolve().parent/"阶段检查"
p.mkdir(exist_ok=True)
s=bpy.context.scene
s.render.resolution_percentage=65
s.render.image_settings.file_format="PNG"
s.render.film_transparent=True
for f in (1,85,137,173,191,192,197,202,210,215,218,223,228):
    s.frame_set(f)
    s.render.filepath=str(p/f"frame_{f:03d}.png")
    bpy.ops.render.render(write_still=True)
