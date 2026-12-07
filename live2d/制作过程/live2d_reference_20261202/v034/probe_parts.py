import bpy,json
from hashlib import sha256
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
s=bpy.context.scene
s.frame_set(1)
arm=next(o for o in s.objects if o.type=="ARMATURE")
bpy.context.view_layer.update()
objects={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
roles=("arm_near","arm_far","gun","skirt_bow","hand_near","hand_far","torso","neck","skirt_front")
width,height=s.render.resolution_x,s.render.resolution_y
s.render.resolution_percentage=100
def pixel(world):
    p=world_to_camera_view(s,s.camera,world)
    return [p.x*width,(1-p.y)*height,world.z]
a=arm.animation_data
bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
data={"root_file":bpy.data.filepath,"resolution":[width,height],"fps":s.render.fps/s.render.fps_base,
      "objects":{},"bones":{},"hidden":[[k,v.hide_render,v.hide_get(),[c.name for c in v.users_collection]] for k,v in objects.items()]}
for k in roles:
    o=objects[k]; mesh=o.data
    mesh.calc_loop_triangles()
    uvs=mesh.uv_layers.active
    mats=[[(n.type,n.name,getattr(n,"uv_map",""),n.image.name if n.type=="TEX_IMAGE" and n.image else "") for n in m.node_tree.nodes] for m in mesh.materials if m.use_nodes]
    verts=[]
    for v in mesh.vertices:
        world=o.matrix_world@v.co
        verts.append(dict(local=list(v.co),screen=pixel(world),weights={o.vertex_groups[g.group].name:g.weight for g in v.groups}))
    data["objects"][k]={"name":o.name,"xyz":[list(row) for row in o.matrix_world],"uv_name":uvs.name,
                        "mats":mats,"mods":[(m.name,m.type,getattr(m,"use_deform_preserve_volume",False)) for m in o.modifiers],
                        "faces":[(tuple(t.vertices),[tuple(uvs.data[i].uv) for i in t.loops]) for t in mesh.loop_triangles],"vertices":verts}
for b in arm.data.bones:
    if "bow" in b.name or b.name in ("gun","pelvis","skirt_yoke","hand_near","hold_far","arm_upper_near","arm_fore_near","head"):
        dat=data["bones"][b.name]={"head":pixel(arm.matrix_world@b.head_local),"tail":pixel(arm.matrix_world@b.tail_local),"parent":b.parent.name if b.parent else "",
                                  "matrix":[list(row) for row in b.matrix_local]}
        path=arm.pose.bones[b.name].path_from_id()
        dat["curves"]=[[(fc.data_path,fc.array_index),[(p.co.x,p.co.y) for p in fc.keyframe_points]] for fc in bag.fcurves if fc.data_path.startswith(path+".")]
for im in bpy.data.images:
    if im.name.startswith("live2d_reference_atlas") and im.packed_file:
        (out/im.name).write_bytes(im.packed_file.data)
data["curves_count"]=len(bag.fcurves)
(out/"V033_组件投影.json").write_text(json.dumps(data,ensure_ascii=False),"utf-8")
render=out/"原始单层";render.mkdir(exist_ok=True)
s.render.image_settings.file_format="PNG"
s.render.film_transparent=True
vis={o:o.hide_render for o in objects.values()}
for k in roles:
    for o in vis:o.hide_render=o!=objects[k]
    s.render.filepath=str(render/f"{k}.png")
    bpy.ops.render.render(write_still=True)
for o,flag in vis.items():o.hide_render=flag
for f in (1,3,6,9,13):
    s.frame_set(f)
    s.render.filepath=str(render/f"whole_{f:02}.png")
    bpy.ops.render.render(write_still=True)
