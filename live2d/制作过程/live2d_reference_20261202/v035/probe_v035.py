import bpy,json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
s=bpy.context.scene
w,h=s.render.resolution_x,s.render.resolution_y
s.frame_set(6)
rig=next(o for o in s.objects if o.type=="ARMATURE")
s.render.film_transparent=True
s.render.image_settings.file_format="PNG"
def coords(point):
    p=world_to_camera_view(s,s.camera,point)
    return [p.x*w,(1-p.y)*h,point.z]
vis={o:o.hide_render for o in s.objects if o.type=="MESH"}
data={}
deps=bpy.context.evaluated_depsgraph_get()
for o,hidden in vis.items():
    if hidden:continue
    ev=o.evaluated_get(deps)
    screen=[coords(ev.matrix_world@v.co) for v in ev.data.vertices]
    if not(min(p[0] for p in screen)<927 and max(p[0] for p in screen)>910
           and min(p[1] for p in screen)<194 and max(p[1] for p in screen)>184):
        continue
    key=o.get("layer_id",o.name)
    o.data.calc_loop_triangles()
    uv=o.data.uv_layers.active
    mat=o.active_material
    img=next((n.image for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image),None)
    if not img:continue
    data[key]={"object":o.name,"uv":uv.name,"image":img.name,
               "screen":screen,"triangles":[[tuple(t.vertices),[list(uv.data[i].uv) for i in t.loops]]
                                         for t in o.data.loop_triangles]}
    if img.packed_file:
        (out/img.name).write_bytes(img.packed_file.data)
(out/"投影.json").write_text(json.dumps(data,ensure_ascii=False),"utf-8")
for f in range(1,14):
    s.frame_set(f)
    s.render.filepath=str(out/f"base_{f:02d}.png")
    bpy.ops.render.render(write_still=True)
s.frame_set(6)
for key,d in data.items():
    for o in vis:o.hide_render=o.name!=d["object"]
    s.render.filepath=str(out/f"solo_{key}.png")
    bpy.ops.render.render(write_still=True)
for o,a in vis.items():o.hide_render=a
print(list(data))
