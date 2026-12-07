from pathlib import Path
import bpy
root=Path(__file__).resolve().parent
scene=bpy.context.scene
for obj in scene.objects:
    if obj.type=="MESH" and not str(obj.get("layer_id","")).startswith("skirt"):
        obj.hide_render=True
for f in (scene.frame_start,scene.frame_end,scene.frame_end+1):
    scene.frame_set(f)
    scene.render.filepath=str(root/f"skirt_endpoint_{f:02}.png")
    bpy.ops.render.render(write_still=True)

