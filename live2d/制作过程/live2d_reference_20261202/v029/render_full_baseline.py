import bpy
from pathlib import Path
out=Path(__file__).resolve().parent
s=bpy.context.scene
directory=out/"before"
directory.mkdir(exist_ok=True)
for i in range(2,27):
    f=i/2
    s.frame_set(int(f),subframe=f%1.)
    s.render.filepath=str(directory/f"base_{i:02d}.png")
    bpy.ops.render.render(write_still=True)


