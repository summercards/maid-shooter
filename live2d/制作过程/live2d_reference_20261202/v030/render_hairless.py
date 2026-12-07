import bpy
from pathlib import Path
o=Path(__file__).resolve().parent
s=bpy.context.scene
parts={x.get("layer_id",x.name):x for x in s.objects if x.type=="MESH"}
s.frame_set(1)
for name in ["hair_front","hair_back","hair_bow"]:parts[name].hide_render=True
s.render.filepath=str(o/"before/no_hair_01.png")
bpy.ops.render.render(write_still=True)
for obj in parts.values():obj.hide_render=(obj.get("layer_id") not in ("eye","brow"))
s.render.filepath=str(o/"before/eyes_01.png")
bpy.ops.render.render(write_still=True)

