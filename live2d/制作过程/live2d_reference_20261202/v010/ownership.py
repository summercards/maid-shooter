from pathlib import Path
import bpy, json
root=Path(__file__).resolve().parent
out=root/"final_renders/ownership"
out.mkdir(exist_ok=True)
s=bpy.context.scene
meshes=[o for o in s.objects if o.type=="MESH"]
for n in ("leg_left","leg_right","pelvis","torso","skirt_lace","skirt_back","skirt_lace_back","skirt_edge"):
    for obj in meshes:obj.hide_render=obj.get("layer_id")!=n
    for frame in (1,5,6,8,10):
        s.frame_set(frame)
        s.render.filepath=str(out/f"{n}_{frame:02}.png")
        bpy.ops.render.render(write_still=True)
