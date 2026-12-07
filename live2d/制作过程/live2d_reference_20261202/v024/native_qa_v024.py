import bpy, hashlib, json
from pathlib import Path
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
root=out.parents[2]
samples=np.linspace(1,13,49)
allowed={"skirt_lace","skirt_lace_back"}
animated={"torso",*allowed}
bust_names=set()
def hash_data(d):
    return hashlib.sha256(json.dumps(d,ensure_ascii=True,sort_keys=True).encode()).hexdigest()
def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc=bpy.context.scene
    width,height=sc.render.resolution_x,sc.render.resolution_y
    rig=next(o for o in sc.objects if o.type=="ARMATURE")
    bust=rig.pose.bones["bust"]
    col=bust.path_from_id("location")
    rot=bust.path_from_id("rotation_euler")
    targets={(col,0),(col,1),(rot,2)}
    objects={o.get("layer_id",o.name):o for o in sc.objects if o.type=="MESH"}
    def screen(obj):
        pts=[world_to_camera_view(sc,sc.camera,obj.matrix_world@v.co) for v in obj.data.vertices]
        return np.array([(p.x*width,(1-p.y)*height,p.z) for p in pts])
    data={"mesh":{},"mat":{},"rest":{}, "layout":{},"curve":{},"rig":{},"poses":{},"bust":[],"bone_values":[]}
    active=rig.animation_data.action
    assert (sc.frame_start,sc.frame_end)==(1,12)
    assert bust.parent.name=="chest"
    data["rig"]={b.name:(b.parent.name if b.parent else None,[list(r) for r in b.bone.matrix_local]) for b in rig.pose.bones}
    curves=active.fcurves
    assert sum((c.data_path,c.array_index) in targets for c in curves)==3
    for a in bpy.data.actions:
        data["curve"][a.name]={f"{f.data_path}#{f.array_index}":hash_data(
              [[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,
                 k.handle_left_type,k.handle_right_type] for k in f.keyframe_points])
              for f in a.fcurves if not (a==active and (f.data_path,f.array_index) in targets)}
    for key,o in objects.items():
        m=o.data
        m.calc_loop_triangles()
        data["rest"][key]=screen(o)
        data["mesh"][key]=np.array([list(t.vertices) for t in m.loop_triangles])
        data["layout"][key]=hash_data({
            "faces":[list(p.vertices) for p in m.polygons],
            "uv":[(u.name,[list(s.uv) for s in u.data]) for u in m.uv_layers],
            "weights":[sorted((o.vertex_groups[g.group].name,g.weight) for g in v.groups) for v in m.vertices],
            "modifiers":[(v.type,v.object.name if v.type=="ARMATURE" else None) for v in o.modifiers],
            "depth":o.location.z})
        if key in animated:
            assert m.shape_keys is None and o.animation_data is None
            assert o.modifiers[0].object==rig
        data["mat"][key]=[[(n.image.name,hashlib.sha256(bytes(n.image.packed_file.data)).hexdigest()) for n in ma.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
                          for ma in m.materials]
        data["poses"][key]=[]
    torso=objects["torso"]
    gidx=torso.vertex_groups["bust"].index
    soft_ids=np.array([v.index for v in torso.data.vertices if any(g.group==gidx and g.weight>.5 for g in v.groups)])
    assert len(soft_ids)>0
    for f in samples:
        sc.frame_set(int(f),subframe=float(f%1.))
        deps=bpy.context.evaluated_depsgraph_get()
        for key,obj in objects.items():
            data["poses"][key].append(screen(obj.evaluated_get(deps)))
        data["bone_values"].append([bust.location.x,bust.location.y,bust.rotation_euler.z])
        on=data["poses"]["torso"][-1]
        old=bust.matrix_basis.copy()
        bust.location=(0,0,0)
        bust.rotation_euler.z=0
        bpy.context.view_layer.update()
        off=screen(torso.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        data["bust"].append(np.mean((on-off)[soft_ids,:2],axis=0))
        bust.matrix_basis=old
        bpy.context.view_layer.update()
    data["poses"]={k:np.array(v) for k,v in data["poses"].items()}
    data["bust"]=np.array(data["bust"])
    return data

a=read(root/"live2d_reference_puppet_v023.blend")
b=read(root/"live2d_reference_puppet_v024.blend")
for field in ("curve","layout","rig","mat"):
    assert a[field]==b[field],field
for k in b["poses"]:
    assert np.array_equal(a["mesh"][k],b["mesh"][k])
    if k not in allowed:
        assert np.array_equal(a["rest"][k],b["rest"][k]),k
    if k not in animated:
        assert np.array_equal(a["poses"][k],b["poses"][k]),k
    assert np.max(np.abs(b["poses"][k][-1]-b["poses"][k][0]))<.005,k
stats={}
def face_measure(tri,xy):
    c=xy[:,tri,:2]
    p,q=c[:,:,1]-c[:,:,0],c[:,:,2]-c[:,:,0]
    return p[:,:,0]*q[:,:,1]-p[:,:,1]*q[:,:,0]
for k in sorted(animated):
    # Detect flipped triangles versus the existing artwork, not just against a rewritten rest shape.
    ref=face_measure(a["mesh"][k],a["poses"][k][:1])
    ratio=face_measure(b["mesh"][k],b["poses"][k])/ref
    stats[k]={"flips":int((ratio<=0).sum()),"minimum_area_ratio":float(ratio.min())}
    assert stats[k]["flips"]==0,(k,stats[k])
def metrics(info):
    dy=info["bust"][:,1]
    mi=int(np.argmin(dy))
    ma=int(np.argmax(dy))
    later=dy[(samples>9.75)&(samples<12.0)]
    return {"effective_vertical_travel_px":float(np.ptp(dy)),
            "peak_down_f":float(samples[ma]),"peak_up_f":float(samples[mi]),
            "small_return_px":float(later.max()),"min_y_px":float(dy[mi]),"max_y_px":float(dy[ma])}
previous,current=metrics(a),metrics(b)
assert current["effective_vertical_travel_px"]>previous["effective_vertical_travel_px"]*1.13,(previous,current)
assert 10.<current["peak_up_f"]+4.0 and current["small_return_px"]>2.0,(previous,current)
qa={"samples":len(samples),"stats":stats,"bust_v023":previous,"bust_v024":current,"static_mesh_uv_skin_kept":True,
    "other_actions_identical":True,"leg_and_foot_motion_identical":True}
(out/"native_qa_v024.json").write_text(json.dumps(qa,ensure_ascii=True,indent=2),"utf8")
print(json.dumps(qa,ensure_ascii=True))

