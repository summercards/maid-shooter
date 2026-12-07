from pathlib import Path
import sys,json,hashlib,re
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parent
s=bpy.context.scene
baseline="--baseline" in sys.argv
r,=[o for o in s.objects if o.type=="ARMATURE"]
keys=("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_edge","skirt_bow")
p={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
frames=np.arange(1,13.01,.25)
edit=json.loads((root/"v022_edit_receipt.json").read_text("utf8"))
def sha(payload):
    return hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode("utf8")).hexdigest()
def project(ee,deps,three=False):
    obj=ee.evaluated_get(deps)
    q=[world_to_camera_view(s,s.camera,obj.matrix_world@v.co) for v in obj.data.vertices]
    return np.array([[h.x*s.render.resolution_x,(1.-h.y)*s.render.resolution_y] for h in q])
def layout(o):
    return [[list(g.co) for g in o.data.vertices],[list(f.vertices) for f in o.data.polygons],
        {u.name:[list(g.uv) for g in u.data] for u in o.data.uv_layers},list(o.location)]
a=r.animation_data.action
arc={}
for action in bpy.data.actions:
    arc[action.name]=sha([[c.data_path,c.array_index,[[list(q.co),list(q.handle_left),list(q.handle_right),q.interpolation] for q in c.keyframe_points]]
                   for c in action.fcurves])
state={"actions":arc,"parts":{k:sha(layout(o)) for k,o in p.items()},
       "bones":sha({b.name:[b.parent.name if b.parent else None,[list(c) for c in b.matrix_local]] for b in r.data.bones})}
delta={k:[] for k in keys}
pelvis_refs={k:[] for k in keys}
body={}
for f in frames:
    frame=int(f)
    s.frame_set(frame,subframe=float(f)-frame)
    dg=bpy.context.evaluated_depsgraph_get()
    for name in keys:
        delta[name].append(project(p[name],dg))
        o=p[name]
        pb=r.pose.bones["pelvis"]
        t=r.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@r.matrix_world.inverted()
        coords=[world_to_camera_view(s,s.camera,t@o.matrix_world@v.co) for v in o.data.vertices]
        pelvis_refs[name].append([[q.x*s.render.resolution_x,(1.-q.y)*s.render.resolution_y] for q in coords])
    body[str(f)]=sha({k:np.round(project(o,dg),4).tolist() for k,o in p.items() if k not in keys})
state["body_pose"]=body
delta={k:np.array(q) for k,q in delta.items()}
if baseline:
    (root/"native_reference_v022.json").write_text(json.dumps(state,ensure_ascii=False),"utf8")
    np.savez_compressed(root/"native_reference_v022.npz",**delta)
    raise SystemExit(0)

assert state==json.loads((root/"native_reference_v022.json").read_text("utf8"))
orig=np.load(root/"native_reference_v022.npz")
at=int(np.flatnonzero(frames==6)[0])
s.frame_set(6)
assert not any(o.animation_data or o.data.shape_keys or o.data.animation_data for k,o in p.items() if k in keys)
assert all(o.modifiers[0].object==r and o.modifiers[0].type=="ARMATURE" for k,o in p.items() if k in keys)
errors=[]
for row in edit["user_pose_channels"]:
    raw=getattr(r.pose.bones[row["bone"]],row["channel"])[row["axis"]]
    errors.append(abs(raw-row["key_at_6"]))
assert max(errors)<1e-6
def anchor_probe():
    s.frame_set(6)
    pb=r.pose.bones["pelvis"]
    old=pb.rotation_euler.copy()
    oldloc=pb.location.copy()
    pb.rotation_euler.z+=.142
    pb.location+=Vector((.11,.07,0.))
    bpy.context.view_layer.update()
    dd=bpy.context.evaluated_depsgraph_get()
    transform=r.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@r.matrix_world.inverted()
    max_error=0.
    for ident,idxs in edit["fully_attached_vertices"].items():
        obj=p[ident]
        ee=obj.evaluated_get(dd)
        for i in idxs:
            expected=transform@obj.matrix_world@obj.data.vertices[i].co
            actual=ee.matrix_world@ee.data.vertices[i].co
            max_error=max(max_error,float((expected-actual).length)*100)
    pb.rotation_euler=old
    pb.location=oldloc
    s.frame_set(6)
    return max_error

probe=anchor_probe()
assert probe<.002,probe
np.savez_compressed(root/"native_candidate_v022.npz",**delta)
np.savez_compressed(root/"native_pelvis_v022.npz",**{k:np.array(v) for k,v in pelvis_refs.items()})
connect={q:[list(tr.vertices) for tr in p[q].data.loop_triangles] for q in keys}
for name in keys:
    p[name].data.calc_loop_triangles()
    connect[name]=[list(tr.vertices) for tr in p[name].data.loop_triangles]
(root/"topology_v022.json").write_text(json.dumps(connect),"utf8")
metrics={}
for k in keys:
    d=delta[k]
    o=p[k]
    o.data.calc_loop_triangles()
    face=np.array([list(f.vertices) for f in o.data.loop_triangles])
    def E(ps):
        return np.stack([ps[face[:,1]]-ps[face[:,0]],ps[face[:,2]]-ps[face[:,0]]],axis=-1)
    e=np.array([E(t) for t in d])@np.linalg.inv(E(d[0]))
    det=np.linalg.det(e)
    sg=np.linalg.svd(e,compute_uv=False)
    maxstep=float(np.linalg.norm(np.diff(d,axis=0),axis=-1).max())
    v={"flips":int((det<=0).sum()),"signed_area_ratio_min":float(det.min()),
       "max_stretch":float(sg[...,0].max()),"p95_stretch":float(np.percentile(sg[...,0],95)),
       "worst_slot":[int(n) for n in np.unravel_index(np.argmax(sg[...,0]),sg[...,0].shape)],
       "min_scale":float(sg[...,1].min()),"max_step_px_per_quarter":maxstep,
       "endpoint_xy_delta_px":float(np.abs(d[[0,-1]]-orig[k][[0,-1]]).max())}
    if k in keys[:4]:
        tail=range(len(o.data.vertices)//2,len(o.data.vertices))
        v["authored_06_lower_half_delta_px"]=float(np.abs(d[at,list(tail)]-orig[k][at,list(tail)]).max())
    metrics[k]=v
record={"hand_pose_channels":len(errors),"hand_pose_max_key_error":max(errors),
 "non_garment_model_and_motion_unchanged":True,"full_pelvis_probe_max_error_px":probe,"quarter_frame_count":len(frames),
 "fixed_attachment_counts":{k:len(t) for k,t in edit["fully_attached_vertices"].items()},
 "parts":metrics}
(root/"native_animation_qa_v022.json").write_text(json.dumps(record,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(record,ensure_ascii=True))



