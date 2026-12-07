from pathlib import Path
import re,sys,math,json,hashlib
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
s=bpy.context.scene
baseline="--baseline" in sys.argv
r,=[o for o in s.objects if o.type=="ARMATURE"]
active=r.animation_data.action
keys=("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_edge","skirt_bow")
p={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
cam=s.camera
def md(a):
    return hashlib.sha256(json.dumps(a,sort_keys=True,ensure_ascii=False).encode("utf8")).hexdigest()
def proj(o,deps):
    ee=o.evaluated_get(deps)
    vv=[world_to_camera_view(s,cam,ee.matrix_world@w.co) for w in ee.data.vertices]
    return np.array([[v.x*s.render.resolution_x,(1-v.y)*s.render.resolution_y,v.z] for v in vv])
bones={b.name:[list(k) for k in b.matrix_local] for b in r.data.bones if not b.name.startswith("crest_")}
rig_actions={}
for f in active.fcurves:
    match=re.match(r'pose.bones\["([^"]+)"\]',f.data_path)
    if match and match[1].startswith(("cloth_","crest_")):
        continue
    rig_actions[f.data_path+"@"+str(f.array_index)]=[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation) for k in f.keyframe_points]
definition={}
for k,o in p.items():
    definition[k]={
       "xy_uv":md([[list(v.co) for v in o.data.vertices],
                 [list(t.vertices) for t in o.data.polygons],
                 {u.name:[list(v.uv) for v in u.data] for u in o.data.uv_layers}]),
       "position":list(o.location),
       "vertex_count":len(o.data.vertices),
    }
atlas,=set(n.image for o in p.values() for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image)
state={"bones":md(bones),"noncloth_channels":md(rig_actions),"meshes":definition,
       "atlas":hashlib.sha256(bytes(atlas.packed_file.data)).hexdigest()}
frames=[]
projections={}
still_body={}
for index in range(49):
    f=1+index/4
    s.frame_set(int(f),subframe=f-int(f))
    dg=bpy.context.evaluated_depsgraph_get()
    pts={k:proj(p[k],dg) for k in keys}
    frames.append(f)
    for k in keys:
        projections.setdefault(k,[]).append(pts[k])
    other=np.vstack([proj(o,dg) for k,o in p.items() if k not in keys])
    still_body[int(index)]=other
state["body_points"]= {int(i):md(np.round(m,5).tolist()) for i,m in still_body.items()}
if baseline:
    (root/"native_base_v020.json").write_text(json.dumps(state,ensure_ascii=False),"utf8")
    np.savez_compressed(root/"native_base_motion_v020.npz",**{n:np.array(q) for n,q in projections.items()})
    raise SystemExit(0)
previous=json.loads((root/"native_base_v020.json").read_text("utf8"))
assert previous==json.loads(json.dumps(state,ensure_ascii=False)),{
 k:state[k]!=previous[k] for k in state}
prior=np.load(root/"native_base_motion_v020.npz")
at=frames.index(6.)
report={}
focus=[]
for k in keys:
    o=p[k]
    assert o.animation_data is None and o.data.animation_data is None and o.data.shape_keys is None
    mod,=o.modifiers
    assert mod.type=="ARMATURE" and mod.object==r and mod.use_vertex_groups
    data=np.array(projections[k])
    unchanged=[0,4,8,32,36,40,44,48]
    border=float(np.max(np.abs(data[unchanged]-prior[k][unchanged])))
    assert border<.004,(k,border)
    if k in ("skirt_edge","skirt_bow"):continue
    assert all(abs(sum(g.weight for g in v.groups)-1)<2e-6 for v in o.data.vertices)
    o.data.calc_loop_triangles()
    ix=np.array([tuple(f.vertices) for f in o.data.loop_triangles])
    def plane(pos):
        return np.stack((pos[ix[:,1],:2]-pos[ix[:,0],:2],pos[ix[:,2],:2]-pos[ix[:,0],:2]),axis=2)
    inv=np.linalg.inv(plane(data[0]))
    m=np.array([plane(frame)@inv for frame in data])
    det=np.linalg.det(m)
    singular=np.linalg.svd(m,compute_uv=False)
    lowest=float(det.min())
    stretch_max=float(singular[...,0].max())
    stretch_p95=float(np.percentile(singular[...,0],95))
    compression=float(singular[...,1].min())
    start_x=data[0,:,0]
    last_row=np.arange(data.shape[1])>=int(data.shape[1]*.75)
    mask=last_row&(start_x>=647)&(start_x<=879)
    lift=float(np.median(prior[k][at,mask,1]-data[at,mask,1]))
    pin=last_row&(start_x>=927)
    tip=(float(np.median(prior[k][at,pin,1]-data[at,pin,1])) if pin.any() else None)
    focus.append(np.median(data[0,mask,1]-data[:,mask,1],axis=1))
    report[k]={"extra_lift_left_center_px":round(lift,3),
       "right_tip_extra_lift_px":None if tip is None else round(tip,3),
       "max_stretch":round(stretch_max,4),"p95_stretch":round(stretch_p95,4),
       "min_scale":round(compression,4),"minimum_signed_triangle_ratio":round(lowest,4),
       "flips":int(np.count_nonzero(det<=0)),"opening_and_settle_max_px_delta":border,
       "bone_influences":max(len(v.groups) for v in o.data.vertices)}
    assert np.count_nonzero(det<=0)==0,(k,lowest)
order=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge","skirt_bow")
depth=[p[k].location.z for k in order]
assert depth==sorted(set(depth)) and abs(p["skirt_front"].location.z-.204)<1e-5
s.frame_set(6)
over=r.pose.bones["crest_red_near"].location.length
assert over>.05
alt_tests={}
for desc in ("待机动作对象","高抬动作对象"):
    r.animation_data.action=s[desc]
    s.frame_set(6)
    alt_tests[desc]={m.name:round(m.location.length,5) for m in r.pose.bones if m.name.startswith("crest_")}
r.animation_data.action=active
s.frame_set(6)
focus=np.mean(focus,axis=0)
best=frames[int(focus.argmax())]
record={"skirt":report,"bone_total":len(r.data.bones),"original_rig_transforms_unchanged":True,
    "body_model_and_action_unchanged":True,"skin_pose_samples":len(frames),"peak_measured_frame":best,
    "peak_pose_to_open":6,"bone_overlay":r.show_in_front,"z_restored":float(p["skirt_front"].location.z),
    "other_actions_neutral_probe":alt_tests}
(root/"native_peak_qa_v020.json").write_text(json.dumps(record,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(record,ensure_ascii=True))

