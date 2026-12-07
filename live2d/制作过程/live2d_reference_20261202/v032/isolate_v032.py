import bpy
from pathlib import Path
o=Path(__file__).resolve().parent/"renders"
s=bpy.context.scene
s.frame_set(1)
meshes=[obj for obj in s.objects if obj.type=="MESH"]
for name in ("torso","neck","arm_far","arm_near","gun","head_v032_face"):
    for obj in meshes:
        obj.hide_render=obj.get("layer_id")!=name
    s.render.filepath=str(o/f"isolate_{name}.png")
    bpy.ops.render.render(write_still=True)
