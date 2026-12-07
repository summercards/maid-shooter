from pathlib import Path
import bpy
s=bpy.context.scene
where=Path(__file__).resolve().parent/"seam_probe"
where.mkdir(exist_ok=True)
items=[o for o in s.objects if o.type=="MESH"]
parts={o["layer_id"]: o for o in items if "layer_id" in o}
for label in ("torso","no_edge","no_torso"):
    for o in items:
        o.hide_render=(o!=parts["torso"]) if label=="torso" else (o==parts["torso" if label=="no_torso" else "skirt_edge"])
    for n in (1,5,6):
        s.frame_set(n)
        s.render.filepath=str(where/f"{label}_{n:02}.png")
        bpy.ops.render.render(write_still=True)
