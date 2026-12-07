import bpy
from pathlib import Path
o=Path(__file__).resolve().parent/"遮挡检查"
o.mkdir(exist_ok=True)
s=bpy.context.scene
s.frame_set(192)
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format="PNG"
s.render.image_settings.color_mode="RGBA"
items={ob.get("layer_id"):ob for ob in s.objects if ob.type=="MESH" and not ob.hide_render}
for k,ob in items.items():
    print("layer-depth",k,ob.matrix_world.translation.z)
groups=[
    ("全部", list(items)), ("近臂原深度",list(items)),
    ("近臂",["arm_near"]), ("躯干",["torso"]),
    ("遮挡条",["neck","head_occlusion_collar"]), ("腰结",["skirt_bow"]),
    ("头部",[k for k in items if k.startswith("head_v032")]),
]
for title,roles in groups:
    for k,ob in items.items(): ob.hide_render=k not in roles
    if title=="近臂原深度":
        items["arm_near"].location.z=.24
        bpy.context.view_layer.update()
    s.render.filepath=str(o/f"{title}.png")
    bpy.ops.render.render(write_still=True)
