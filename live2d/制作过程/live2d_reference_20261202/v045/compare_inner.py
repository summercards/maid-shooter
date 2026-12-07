import bpy
from pathlib import Path
p=Path(__file__).resolve().parent/"头部检查"
s=bpy.context.scene
s.render.resolution_percentage=100
s.render.film_transparent=True
face=next(o for o in s.objects if o.get("layer_id")=="head_v032_face")
for f in (137,173,192,218,228):
    s.frame_set(f)
    for z in (.154,.145):
        face.location.z=z
        bpy.context.view_layer.update()
        s.render.filepath=str(p/f"depth_{f}_{z}.png")
        bpy.ops.render.render(write_still=True)
