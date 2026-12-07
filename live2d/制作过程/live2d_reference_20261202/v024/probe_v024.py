import bpy,json,hashlib
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
w=Path(__file__).resolve().parent
base=w.parents[2]
keys=("skirt_back","skirt_lace_back","pelvis","leg_left","leg_right","skirt_lace","skirt_front","skirt_edge","torso")
def gather(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s=bpy.context.scene
    rig=next(o for o in s.objects if o.type=="ARMATURE")
    obs={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
    width,height=s.render.resolution_x,s.render.resolution_y
    def project(o,v):
        q=world_to_camera_view(s,s.camera,o.matrix_world@v.co)
        return [q.x*width,(1-q.y)*height,q.z]
    def fingerprint(d):
        return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
    def state(ob):
        m=ob.data
        m.calc_loop_triangles()
        uv=m.uv_layers.active.data
        st={vt:[uv[l].uv[0]*1024,(1-uv[l].uv[1])*1024]
            for t in m.loop_triangles for vt,l in zip(t.vertices,t.loops)}
        return {"xy":[project(ob,v) for v in m.vertices],"uv":[st[i] for i in range(len(m.vertices))],"triangles":[list(t.vertices) for t in m.loop_triangles],
                "weights":[{ob.vertex_groups[g.group].name:g.weight for g in v.groups} for v in m.vertices],"depth":float(ob.location.z)}
    parts={k:state(obs[k]) for k in keys}
    frames=range(1,14)
    curve_signature={a.name:fingerprint([(c.data_path,c.array_index,
                    [(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in c.keyframe_points]) for c in a.fcurves]) for a in bpy.data.actions}
    motion={}
    allposes={}
    for f in frames:
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        evalobs={k:o.evaluated_get(dg) for k,o in obs.items()}
        pp={k:[project(o,v) for v in o.data.vertices] for k,o in evalobs.items()}
        motion[str(f)]={k:pp[k] for k in keys}
        allposes[str(f)]=fingerprint(pp)
    return {"parts":parts,"motion":motion,"allposes":allposes,"actions":curve_signature}
disk=gather(base/"live2d_reference_puppet_v023.blend")
live=gather(w/"v023_调整前现场.blend")
print({k:disk[k]==live[k] for k in disk})
assert disk==live,"live changes differ from disk"
(w/"projection.json").write_text(json.dumps(live),"utf8")

