import bpy
from pathlib import Path
root=Path(__file__).resolve().parent
s=bpy.context.scene
s.frame_set(6)
s.render.filepath=str(root/"preview_provisional_f06.png")
bpy.ops.render.render(write_still=True)

