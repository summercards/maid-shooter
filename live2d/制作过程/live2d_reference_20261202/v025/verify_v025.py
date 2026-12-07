from pathlib import Path
from collections import Counter
import json, hashlib
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
root=out.parents[2]
frames=np.linspace(1,13,49)
def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=True,sort_keys=True).encode()).hexdigest()

def read(version):
    bpy.ops.wm.open_mainfile(filepath=str(root/f"live2d_reference_puppet_{version}.blend"))
    sc=bpy.context.scene
    assert (sc.frame_start,sc.frame_end)==(1,12)
    w,h=sc.render.resolution_x,sc.render.resolution_y
    rig=next(o for o in sc.objects if o.type=="ARMATURE")
    data={"mesh":{},"motion":{},"tri":{},"actions":{},"positions":{}}
    meshes={o.get("layer_id",o.name):o for o in sc.objects if o.type=="MESH"}
    for k,o in meshes.items():
        m=o.data
        m.calc_loop_triangles()
        imgs=[[n.image for n in material.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
              for material in m.materials]
        data["tri"][k]=np.array([list(t.vertices) for t in m.loop_triangles])
        data["mesh"][k]=digest({"name":o.name,"mesh":m.name,"trans":[list(r) for r in o.matrix_world],
            "vertices":[list(v.co) for v in m.vertices],"faces":[list(f.vertices) for f in m.polygons],
            "weights":[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices],
            "uv":[(u.name,[list(v.uv) for v in u.data]) for u in m.uv_layers],
            "material":[(material.name,[(n.name,n.type) for n in material.node_tree.nodes]) for material in m.materials],
            "images":[[(i.name,hashlib.sha256(bytes(i.packed_file.data)).hexdigest()) for i in src] for src in imgs],
            "driver":[(m.type,m.object.name if m.type=="ARMATURE" else None) for m in o.modifiers]})
        data["positions"][k]=[]
    for a in bpy.data.actions:
        data["actions"][a.name]=digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points])
                                  for f in a.fcurves])
    for f in frames:
        sc.frame_set(int(f),subframe=float(f%1.))
        deps=bpy.context.evaluated_depsgraph_get()
        for k,o in meshes.items():
            live=o.evaluated_get(deps)
            px=[world_to_camera_view(sc,sc.camera,live.matrix_world@v.co) for v in live.data.vertices]
            data["positions"][k].append([(p.x*w,(1-p.y)*h,p.z) for p in px])
    front=meshes["skirt_lace"]
    rear=meshes["skirt_lace_back"]
    assert meshes["skirt_back"].location.z<rear.location.z<meshes["leg_left"].location.z<front.location.z
    assert all(o.data.shape_keys is None and o.animation_data is None and o.modifiers[0].object==rig for o in (front,rear))
    data["motion"]={k:digest(poses) for k,poses in data["positions"].items()}
    return data

a=read("v023")
b=read("v024")
c=read("v025")
front="skirt_lace"
rear="skirt_lace_back"
assert c["actions"]==b["actions"]
for category in ("mesh","motion"):
    assert c[category][front]==a[category][front],category
    assert c[category][front]!=b[category][front],category
    assert all(v==b[category][k] for k,v in c[category].items() if k!=front),(category,"non-front v024")
tri=c["tri"][rear]
q=np.asarray(c["positions"][rear])[:,tri,:2]
e1=q[:,:,1]-q[:,:,0]
e2=q[:,:,2]-q[:,:,0]
area=(e1[...,0]*e2[...,1]-e1[...,1]*e2[...,0])
ratio=area/area[0]
assert np.all(ratio>0)
assert np.array_equal(q[0],q[-1])
report={"frames":len(frames),"front_mesh_and_motion_identical_to_v023":True,"all_other_meshes_and_actions_identical_to_v024":True,
        "rear_flipped_triangles":0,"rear_min_area_ratio":float(ratio.min()),"rear_bone_skinning":True}
(out/"native_qa_v025.json").write_text(json.dumps(report,indent=2),"utf8")
print(json.dumps(report))

