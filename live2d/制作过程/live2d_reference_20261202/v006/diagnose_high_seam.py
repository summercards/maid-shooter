from pathlib import Path
import bpy
s=bpy.context.scene
r,=[o for o in s.objects if o.type=="ARMATURE"]
r.animation_data.action=s["高抬动作对象"]
s.frame_set(21)
p=Path(__file__).resolve().parent/"high_lift_review"
objs=[o for o in s.objects if o.type=="MESH"]
for current in [o for o in objs if o.get("layer_id") in {"skirt_back","skirt_edge","skirt_bow","skirt_front","torso"}]:
    for obj in objs:
        obj.hide_render=obj!=current
    s.render.filepath=str(p/f'{current["layer_id"]}_only_21.png')
    bpy.ops.render.render(write_still=True)
