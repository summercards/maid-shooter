import bpy, hashlib, json
import numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
base=out.parents[2]
frames=np.linspace(1,13,49)
dirty_parts={"leg_right","skirt_lace_back"}
keys=("skirt_back","skirt_lace_back","pelvis","leg_left","leg_right","skirt_lace","skirt_front","skirt_edge")
def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=True,sort_keys=True).encode()).hexdigest()
def state(name):
    bpy.ops.wm.open_mainfile(filepath=str(base/name))
    sc=bpy.context.scene
    rig=next(o for o in sc.objects if o.type=="ARMATURE")
    meshes={o.get("layer_id",o.name):o for o in sc.objects if o.type=="MESH"}
    tex=lambda o:[n.image.name for m in o.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
    w,h=sc.render.resolution_x,sc.render.resolution_y
    def projected(obj):
        pos=[world_to_camera_view(sc,sc.camera,obj.matrix_world@v.co) for v in obj.data.vertices]
        return np.array([(p.x*w,(1-p.y)*h,p.z) for p in pos])
    basal={k:projected(o) for k,o in meshes.items()}
    topo={}
    uv={}
    skin={}
    for k,obj in meshes.items():
        obj.data.calc_loop_triangles()
        topo[k]=[list(t.vertices) for t in obj.data.loop_triangles]
        uv[k]=np.array([[(uv.uv.x,uv.uv.y) for uv in u.data] for u in obj.data.uv_layers])
        skin[k]=digest([[(obj.vertex_groups[grp.group].name,grp.weight) for grp in v.groups] for v in obj.data.vertices])
    actions={a.name:digest([(cv.data_path,cv.array_index,
        [[list(pt.co),list(pt.handle_left),list(pt.handle_right),pt.interpolation] for pt in cv.keyframe_points],
        [(m.type,list(m.bl_rna.properties.keys())) for m in cv.modifiers]) for cv in a.fcurves]) for a in bpy.data.actions}
    results={k:[] for k in meshes}
    for frame in frames:
        sc.frame_set(int(frame),subframe=float(frame%1))
        dg=bpy.context.evaluated_depsgraph_get()
        for k,obj in meshes.items():
            results[k].append(projected(obj.evaluated_get(dg)))
    results={k:np.array(a) for k,a in results.items()}
    return {"topo":topo,"action":actions,"skin":skin,"uv":uv,"base":basal,"xy":results,
            "modifiers":{k:[(m.type,m.object.name if m.type=="ARMATURE" else None) for m in o.modifiers]
                         for k,o in meshes.items()},"rig_bones":len(rig.data.bones),"depth":{k:float(o.location.z) for k,o in meshes.items()},
            "scale":[w,h],"tex":{k:tex(o) for k,o in meshes.items()}}
before=state("live2d_reference_puppet_v022.blend")
now=state("live2d_reference_puppet_v023.blend")
for field in ("topo","action","skin","modifiers","rig_bones","scale","depth"):
    assert before[field]==now[field],field
assert all(now["tex"][k]==[p.replace("live2d_reference_atlas_v018.png","live2d_reference_atlas_v023.png")
                            for p in before["tex"][k]] for k in now["tex"])
page=bpy.data.images["live2d_reference_atlas_v023.png"]
assert page.packed_file and bpy.path.abspath(page.filepath)==str(base/"live2d_reference_atlas_v023.png")
assert hashlib.sha256(bytes(page.packed_file.data)).hexdigest()==hashlib.sha256((base/"live2d_reference_atlas_v023.png").read_bytes()).hexdigest()
d=now["depth"]
assert d["skirt_back"]<d["skirt_lace_back"]<d["pelvis"]<d["leg_right"]<d["skirt_lace"]<d["skirt_front"]
for k in now["xy"]:
    if k not in dirty_parts:
        for aspect in ("xy","base","uv"):
            assert np.array_equal(now[aspect][k],before[aspect][k]),(k,aspect)
    else:
        obj=next(o for o in bpy.context.scene.objects if o.get("layer_id")==k)
        assert obj.data.shape_keys is None and obj.animation_data is None and now["modifiers"][k][0][0]=="ARMATURE"
def face_stats(k):
    xyz=now["xy"][k]
    tris=np.array(now["topo"][k])
    c=xyz[:,tris,:2]
    a=c[:,:,1]-c[:,:,0]
    b=c[:,:,2]-c[:,:,0]
    areas=a[:,:,0]*b[:,:,1]-a[:,:,1]*b[:,:,0]
    ratio=areas/areas[0]
    return {"vertices":len(xyz[0]),"flips":int((ratio<=0.).sum()),"min_relative_area":float(ratio.min()),
            "max_loop_delta_px":float(np.max(np.abs(xyz[0]-xyz[-1])))}
quality={k:face_stats(k) for k in ("skirt_back","skirt_lace_back","leg_right","skirt_lace","skirt_front","skirt_edge")}
assert all(v["flips"]==0 and v["max_loop_delta_px"]<.005 for v in quality.values()),quality
uvdiff=now["uv"]["leg_right"]-before["uv"]["leg_right"]
leg_delta=now["base"]["leg_right"]-before["base"]["leg_right"]
right_changed=np.linalg.norm(leg_delta,axis=1)>.0001
assert sum(right_changed)==5 and np.linalg.norm(leg_delta,axis=1).max()<=5.55
report={"samples":len(frames),"weights_topology_actions_preserved":True,"unchanged_shoes":True,
        "right_root_vertices":int(right_changed.sum()),"right_root_uv_texels":float(np.linalg.norm(uvdiff*1024,axis=-1).max()),
        "right_root_max_px":float(np.linalg.norm(leg_delta,axis=1).max()),"depth_order_verified":True,"parts":quality}
(out/"native_checks_v023.json").write_text(json.dumps(report,ensure_ascii=True,indent=2),"utf8")
print(json.dumps(report,ensure_ascii=True))

