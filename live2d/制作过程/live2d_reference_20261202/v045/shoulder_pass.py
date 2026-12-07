from pathlib import Path
import bpy
p=Path(__file__).resolve().parent/"肩部验收"
p.mkdir(exist_ok=True)
s=bpy.context.scene
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format="PNG"
objs={n.get("layer_id"):n for n in s.objects if n.type=="MESH" and not n.hide_render}
s.frame_set(228)
cam=s.camera
scale=s.render.resolution_x/cam.data.ortho_scale
for title,parts in (("全体",list(objs)),("颈",["neck"]),("身体",["torso"]),("肩遮挡面",["head_occlusion_collar"]),("手臂",["arm_near"])):
    for k,obj in objs.items():
        obj.hide_render=k not in parts
    s.render.filepath=str(p/f"{title}.png")
    bpy.ops.render.render(write_still=True)
