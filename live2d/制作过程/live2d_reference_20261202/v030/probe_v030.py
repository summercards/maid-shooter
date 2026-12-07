import bpy,json,hashlib
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
o=Path(__file__).resolve().parent
p=o.parents[2]
scene=bpy.context.scene
def pix(ob,co):
    q=world_to_camera_view(scene,scene.camera,ob.matrix_world@co)
    return [q.x*scene.render.resolution_x,(1-q.y)*scene.render.resolution_y,q.z]
parts={a.get("layer_id",a.name):a for a in scene.objects if a.type=="MESH"}
keys=("hair_back","hair_front","hair_bow","face","eye","brow","mouth","neck","torso")
desc={}
for k in keys:
    ob=parts[k]
    m=ob.data
    m.calc_loop_triangles()
    uv=m.uv_layers.active.data
    desc[k]={"z":ob.location.z,"matrix":[list(v) for v in ob.matrix_world],
       "verts":[pix(ob,v.co) for v in m.vertices],
       "tri":[list(tr.vertices) for tr in m.loop_triangles],"uv":[[int(t.vertex_index),[uv[t.index].uv[0]*1024,(1-uv[t.index].uv[1])*1024]] for t in m.loops],
       "groups":[{ob.vertex_groups[g.group].name:g.weight for g in v.groups} for v in m.vertices],
       "material":[[m.name,[(n.name,n.type,n.image.name if n.type=="TEX_IMAGE" and n.image else None)
                       for n in m.node_tree.nodes]] for m in ob.data.materials],"frames":{}}
for f in (1,3,5,6,8,10,12,13):
    scene.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for k in keys:
        ob=parts[k].evaluated_get(dg)
        desc[k]["frames"][str(f)]=[pix(ob,v.co) for v in ob.data.vertices]
a=[a for a in bpy.data.images if a.name=="live2d_reference_atlas_v023.png"][0]
assert a.packed_file
(o/"source_packed.png").write_bytes(bytes(a.packed_file.data))
(o/"hair_geometry.json").write_text(json.dumps(desc,ensure_ascii=False),"utf8")
print(json.dumps({k:{"z":v["z"],"bbox":[[round(f(z[i] for z in v["verts"]),2) for i in range(2)] for f in (min,max)],
 "uv_bbox":[[round(f(t[1][i] for t in v["uv"]),2) for i in range(2)] for f in (min,max)]} for k,v in desc.items()}))

