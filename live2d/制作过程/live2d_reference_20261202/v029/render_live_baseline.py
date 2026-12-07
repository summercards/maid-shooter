import bpy
from pathlib import Path
out=Path(__file__).resolve().parent
s=bpy.context.scene
directory=out/"before"
directory.mkdir(exist_ok=True)
for f in (1,4,5,6,7,8,9,12,13):
    s.frame_set(f)
    s.render.filepath=str(directory/f"frame_{f:02d}.png")
    bpy.ops.render.render(write_still=True)

