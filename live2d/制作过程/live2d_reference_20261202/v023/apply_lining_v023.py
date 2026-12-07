from pathlib import Path
import bpy
import json
import math
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
root=out.parents[2]
source=root/"live2d_reference_puppet_v022.blend"
target=root/"live2d_reference_puppet_v023.blend"
assert Path(bpy.data.filepath)==source and not target.exists()
plan=json.loads((out/"alteration.json").read_text("utf8"))
scene=bpy.context.scene
scene.frame_set(1)
width,height=scene.render.resolution_x,scene.render.resolution_y
cam=scene.camera
assert cam.data.type=="ORTHO"
parts={o.get("layer_id",o.name):o for o in scene.objects if o.type=="MESH"}
old=bpy.data.images["live2d_reference_atlas_v018.png"]
new=bpy.data.images.load(str(root/"live2d_reference_atlas_v023.png"))
assert tuple(new.size)==(1024,1024)
new.colorspace_settings.name=old.colorspace_settings.name
new.alpha_mode=old.alpha_mode
new.filepath="//live2d_reference_atlas_v023.png"
new.pack()
for material in bpy.data.materials:
    if material.use_nodes:
        for node in material.node_tree.nodes:
            if node.type=="TEX_IMAGE" and node.image==old:
                node.image=new
for area in (a for screen in bpy.data.screens for a in screen.areas if a.type=="IMAGE_EDITOR"):
    if area.spaces.active.image==old:
        area.spaces.active.image=new

def screen(world_co):
    p=world_to_camera_view(scene,cam,world_co)
    return Vector((p.x*width,(1.-p.y)*height))

def screen_map(obj):
    origin=screen(obj.matrix_world@Vector((0.,0.,0.)))
    x=screen(obj.matrix_world@Vector((1.,0.,0.)))-origin
    y=screen(obj.matrix_world@Vector((0.,1.,0.)))-origin
    basis=Matrix((x,y)).transposed()
    return origin,basis,basis.inverted()

rear=parts["skirt_lace_back"]
assert parts["skirt_back"].location.z<rear.location.z<parts["pelvis"].location.z
origin,A,B=screen_map(rear)
pivot=Vector(plan["fit_pivot"])
offset=Vector(plan["fit_offset"])
def smoothstep(t):
    t=max(0.0,min(1.0,t))
    return t*t*(3-2*t)
for vert in rear.data.vertices:
    p=origin+A@vert.co.xy
    q=pivot+(p-pivot)*plan["fit_scale"]+offset
    # Avoid letting the far lining project out beyond the outside fold on the lift.
    taper=smoothstep((713.-p.x)/67.)*smoothstep((p.y-262.)/63.)
    q.x+=taper*plan["fit_inset_max"]
    vert.co.xy=B@(q-origin)
rear.data.update()
rear["后衬源图"]="skirt_parts_v017/white_back.png"
rear["后衬遮挡"]="红后摆 · 白后衬 · 胯和大腿 · 白前衬 · 红前摆"
rear["后衬定位"]="按背视重新对齐下摆和侧边，保持现有骨骼蒙皮"
parts["skirt_lace"]["前衬修补"]="原图集前衬左上搭口局部扩边，保留下摆和蒙皮"
leg=parts["leg_right"]
_,_,B=screen_map(leg)
seam={int(idx):value for idx,value in plan["right_hip_vertices"].items()}
g=B@Vector(plan["right_hip_xy_delta"])
du,dv=plan["right_hip_uv_delta_texels"]
for i,fac in seam.items():
    leg.data.vertices[i].co.xy+=g*fac
for layer in leg.data.uv_layers:
    for loop in leg.data.loops:
        strength=seam.get(loop.vertex_index,0.)
        if strength:
            layer.data[loop.index].uv+=Vector((du*strength/1024,-dv*strength/1024))
leg.data.update()
leg["腿根搭接"]="5 个画面右侧内缘顶点微调，同步两套 UV，接到内搭下面"
scene.name="Live2D｜背面射击循环 v023"
scene["衬裙修复"]="前后两白：前衬搭口加盖，后衬独立保留裙骨蒙皮"
scene.frame_set(1)
prefs=bpy.context.preferences.filepaths
keep=prefs.save_version
try:
    prefs.save_version=0
    assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
finally:
    prefs.save_version=keep

render=out/"renders"
render.mkdir(exist_ok=True)
def shot(frame,path):
    scene.frame_set(frame)
    scene.render.filepath=str(render/path)
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    shot(f,f"frame_{f:02d}.png")
old_hide={obj:obj.hide_render for obj in parts.values()}
for obj in parts.values():
    obj.hide_render=(obj!=rear)
for f in (1,6):
    shot(f,f"rear_lining_{f:02d}.png")
for obj,value in old_hide.items():
    obj.hide_render=value

