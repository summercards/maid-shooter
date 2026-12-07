import bpy,hashlib,json
import numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
root=out.parents[2]
keys=("lace_back_join_waist","lace_back_join_fold")
frames=np.linspace(1,13,49)
def hash_value(a):
    return hashlib.sha256(json.dumps(a,ensure_ascii=True,sort_keys=True).encode()).hexdigest()
def measure(version):
    bpy.ops.wm.open_mainfile(filepath=str(root/f"live2d_reference_puppet_{version}.blend"))
    s=bpy.context.scene
    assert (s.frame_start,s.frame_end)==(1,12)
    rig=next(o for o in s.objects if o.type=="ARMATURE")
    width,height=s.render.resolution_x,s.render.resolution_y
    meshes={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
    rear=meshes["skirt_lace_back"]
    front=meshes["skirt_lace"]
    assert meshes["skirt_back"].location.z < rear.location.z < meshes["leg_left"].location.z < front.location.z
    assert all(o.data.shape_keys is None and o.animation_data is None and o.modifiers[0].object==rig for o in (front,rear))
    paths={rig.pose.bones[n].path_from_id("location") for n in keys if n in rig.pose.bones}
    data={"mesh":{},"curve":{},"action_additions":{},"weights":{},"depth":{},"rig":{},"poses":{}}
    for a in bpy.data.actions:
        data["curve"][a.name]=hash_value([(c.data_path,c.array_index,
           [(list(p.co),list(p.handle_left),list(p.handle_right),p.interpolation) for p in c.keyframe_points])
           for c in a.fcurves if c.data_path not in paths])
        if a==rig.animation_data.action:
            data["action_additions"]={(c.data_path+"#"+str(c.array_index)) for c in a.fcurves if c.data_path in paths}
    for b in rig.data.bones:
        if b.name not in keys:
            data["rig"][b.name]=(b.parent.name if b.parent else None,[list(row) for row in b.matrix_local])
    for k,o in meshes.items():
        m=o.data
        data["mesh"][k]=hash_value([[list(v.co) for v in m.vertices],[list(p.vertices) for p in m.polygons],
                [(u.name,[list(v.uv) for v in u.data]) for u in m.uv_layers],
                [(n.image.name,hashlib.sha256(bytes(n.image.packed_file.data)).hexdigest()) 
                 for ma in m.materials for n in ma.node_tree.nodes if n.type=="TEX_IMAGE" and n.image],
                [(mod.type,mod.object.name if mod.type=="ARMATURE" else None) for mod in o.modifiers]])
        data["weights"][k]=hash_value([[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices])
        data["depth"][k]=o.location.z
        data["poses"][k]=[]
        if k!="skirt_lace_back":
            assert not (set(g.name for g in o.vertex_groups)&set(keys))
    for f in frames:
        s.frame_set(int(f),subframe=float(f%1))
        dg=bpy.context.evaluated_depsgraph_get()
        for k,o in meshes.items():
            live=o.evaluated_get(dg)
            pts=[world_to_camera_view(s,s.camera,live.matrix_world@v.co) for v in live.data.vertices]
            data["poses"][k].append([(v.x*width,(1-v.y)*height,v.z) for v in pts])
    rear.data.calc_loop_triangles()
    data["rear_tri"]=np.array([list(t.vertices) for t in rear.data.loop_triangles])
    data["poses"]={k:np.asarray(v) for k,v in data["poses"].items()}
    return data
prev=measure("v025")
cur=measure("v026")
rear="skirt_lace_back"
for k in ("mesh","rig","curve","depth"):
    assert cur[k]==prev[k],k
assert len(cur["action_additions"])==4
for k in cur["poses"]:
    if k!=rear:
        assert np.array_equal(prev["poses"][k],cur["poses"][k]) and prev["weights"][k]==cur["weights"][k],k
    assert np.max(np.abs(cur["poses"][k][0]-cur["poses"][k][-1]))<.001,k
assert np.array_equal(cur["rear_tri"],prev["rear_tri"])
tris=cur["rear_tri"]
def areas(poses):
    p=poses[:,tris,:2]
    a=p[:,:,1]-p[:,:,0]
    b=p[:,:,2]-p[:,:,0]
    return a[:,:,0]*b[:,:,1]-a[:,:,1]*b[:,:,0]
ratio=areas(cur["poses"][rear])/areas(prev["poses"][rear])
print("Min area ratio",float(ratio.min()),np.unravel_index(ratio.argmin(),ratio.shape),flush=True)
np.savez_compressed(out/"evaluated_join.npz",old=prev["poses"][rear],new=cur["poses"][rear],tris=tris)
assert ratio.min()>.15
qa={"frame_count":len(frames),"original_tracks_match_v025":True,"front_and_body_match_v025":True,
    "rear_flip_count":int((ratio<=0).sum()),"rear_min_area_ratio":float(ratio.min()),"rear_only_new_bone_curves":len(cur["action_additions"]),
    "first_frame_delta_px":float(np.max(np.abs(cur["poses"][rear][0]-prev["poses"][rear][0])))}
(out/"native_v026_QA.json").write_text(json.dumps(qa,indent=2),"utf8")
print(json.dumps(qa))

