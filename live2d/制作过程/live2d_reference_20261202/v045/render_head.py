from pathlib import Path
import bpy
p=Path(__file__).resolve().parent
o=p/"头部检查"
o.mkdir(exist_ok=True)
s=bpy.context.scene
k={n.get("layer_id"):n for n in s.objects if n.type=="MESH" and not n.hide_render}
head=[n for n in k if n.startswith("head_v03") or n.startswith("head_v045")]
s.frame_set(228)
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format="PNG"
for title, roles in [
    ("头部合成",head),("全体",list(k)),("脖颈",["neck","head_occlusion_collar","arm_near","torso"]),
    *[(n,[n]) for n in head],
]:
    for t,obj in k.items():
        obj.hide_render=t not in roles
    s.render.filepath=str(o/f"{title}.png")
    bpy.ops.render.render(write_still=True)
for part in head:
    ob=k[part]
    for m in ob.data.materials:
        for n in m.node_tree.nodes:
            if n.type=="TEX_IMAGE":
                print("UV image",part,n.image.name,n.image.size[:])
    u=ob.data.uv_layers.active.data
    print("UV bounds",part,[min(l.uv[i] for l in u) for i in (0,1)],[max(l.uv[i] for l in u) for i in (0,1)])

