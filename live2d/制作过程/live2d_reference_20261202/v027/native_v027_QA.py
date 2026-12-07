import bpy, json, hashlib
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
out=Path(__file__).resolve().parent
root=out.parents[2]
plan=json.loads((out/"seam_positions_v027.json").read_text("utf8"))
frames=plan["frames"]
join_id="skirt_lace_back_join"
def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def read(version):
    bpy.ops.wm.open_mainfile(filepath=str(root/f"live2d_reference_puppet_{version}.blend"))
    s=bpy.context.scene
    width,height=s.render.resolution_x,s.render.resolution_y
    parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
    rig=next(o for o in s.objects if o.type=="ARMATURE")
    ignored=("lace_back_join_", "lace_return_")
    arc={}
    for a in bpy.data.actions:
        arc[a.name]=fingerprint([(c.data_path,c.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in c.keyframe_points])
                                for c in a.fcurves if not any(f'["{prefix}' in c.data_path for prefix in ignored)])
    static={}
    poses={k:[] for k in parts}
    for k,o in parts.items():
        m=o.data
        mats=[(m.name,[(n.image.name,hashlib.sha256(bytes(n.image.packed_file.data)).hexdigest()) for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image])
              for m in m.materials]
        static[k]=fingerprint([[list(v.co) for v in m.vertices],[list(f.vertices) for f in m.polygons],
            [[list(uv.uv) for uv in layer.data] for layer in m.uv_layers], 
            [[(o.vertex_groups[g.group].name,g.weight) for g in v.groups if not o.vertex_groups[g.group].name.startswith(ignored)] for v in m.vertices],
            mats,list(o.location)])
    for f in frames:
        s.frame_set(int(f),subframe=f%1.)
        dg=bpy.context.evaluated_depsgraph_get()
        for k,o in parts.items():
            obj=o.evaluated_get(dg)
            vs=[world_to_camera_view(s,s.camera,obj.matrix_world@v.co) for v in obj.data.vertices]
            poses[k].append([(p.x*width,(1-p.y)*height,p.z) for p in vs])
    poses={k:np.array(a) for k,a in poses.items()}
    extra={}
    if join_id in parts:
        obj=parts[join_id]
        assert obj.data.shape_keys is None and obj.animation_data is None
        assert obj.modifiers[0].type=="ARMATURE" and obj.modifiers[0].object==rig
        assert parts["skirt_lace_back"].location.z<obj.location.z<parts["leg_left"].location.z<parts["skirt_lace"].location.z
        obj.data.calc_loop_triangles()
        uv=obj.data.uv_layers.active.data
        pairs={v:[uv[l].uv[0]*1024,(1-uv[l].uv[1])*1024] for t in obj.data.loop_triangles for l,v in zip(t.loops,t.vertices)}
        extra={"uv":[pairs[i] for i in range(len(obj.data.vertices))],
               "tri":[list(t.vertices) for t in obj.data.loop_triangles]}
    return arc,static,poses,extra
A,SA,a,_=read("v026")
B,SB,b,join=read("v027")
assert A==B
for name,value in b.items():
    if name in (join_id,"skirt_lace_back"):
        continue
    assert np.array_equal(a[name],value),name
    assert SA[name]==SB[name],name
z=b[join_id]
max_tracking_error=float(np.abs(z[:,[0,1,4,5,8,9],:2]-np.array(plan["positions"])).max())
assert max_tracking_error<1.8,max_tracking_error
pts=z[:,join["tri"],:2]
v,w=pts[:,:,1]-pts[:,:,0],pts[:,:,2]-pts[:,:,0]
areas=v[:,:,0]*w[:,:,1]-v[:,:,1]*w[:,:,0]
ratio=areas/areas[0]
assert np.min(ratio)>.25 and float(np.abs(z[0]-z[-1]).max())<.005
(out/"blend_projection_v027.json").write_text(json.dumps({**join,"poses":z.tolist()},indent=1),"utf8")
qa={"samples":len(frames),"existing_action_unchanged":True,"front_other_layers_match_v026":True,
    "join_bone_tracking_max_px":max_tracking_error,"min_tri_area_ratio":float(ratio.min()),"join_flips":0,
    "geometry_driven_by_skin":True}
(out/"native_v027_QA.json").write_text(json.dumps(qa,indent=2),"utf8")
print(json.dumps(qa))

