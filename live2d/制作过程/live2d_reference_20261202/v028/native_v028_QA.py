import bpy,json,hashlib
import numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
joint="skirt_lace_back_join"
def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=True).encode()).hexdigest()
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s=bpy.context.scene
    meshes={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
    rig=next(o for o in s.objects if o.type=="ARMATURE")
    file_fields=[s.frame_start,s.frame_end,s.frame_current,s.frame_subframe,s.name,s.render.filepath,s.render.fps,s.render.fps_base]
    desc={}
    uv={}
    sampled={}
    peak=[]
    for k,o in meshes.items():
        mat=[[(n.name,n.type,n.image.name if n.type=="TEX_IMAGE" and n.image else None) for n in mat.node_tree.nodes] for mat in o.data.materials]
        d=o.data
        desc[k]=fingerprint([list(o.location),list(o.rotation_euler),list(o.scale),o.hide_render,
                    [list(x.co) for x in d.vertices],[list(x.vertices) for x in d.polygons],
                    [(m.type,m.object.name if m.type=="ARMATURE" else None) for m in o.modifiers],
                    [[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in d.vertices],mat])
        uv[k]=[[(l.vertex_index,list(x.uv)) for l,x in zip(d.loops,layer.data)] for layer in d.uv_layers]
        sampled[k]=[]
    for i in range(4,53):
        s.frame_set(i//4,subframe=i%4/4.)
        dg=bpy.context.evaluated_depsgraph_get()
        for k,o in meshes.items():
            oe=o.evaluated_get(dg)
            pts=[tuple(oe.matrix_world @ v.co) for v in oe.data.vertices]
            sampled[k].append(pts)
            if k==joint and i==24:
                n=[world_to_camera_view(s,s.camera,p) for p in (oe.matrix_world @ v.co for v in oe.data.vertices)]
                peak=[[u.x*s.render.resolution_x,(1-u.y)*s.render.resolution_y] for u in n]
    akc={a.name:fingerprint([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points])
            for f in a.fcurves]) for a in bpy.data.actions}
    bones=[(b.name,b.parent.name if b.parent else None,[list(row) for row in b.matrix_local]) for b in rig.data.bones]
    tex={i.name:(i.filepath,hashlib.sha256(bytes(i.packed_file.data)).hexdigest()) for i in bpy.data.images if i.packed_file}
    o=meshes[joint]
    m=o.data
    m.calc_loop_triangles()
    tris=[list(t.vertices) for t in m.loop_triangles]
    return {"scene":file_fields,"mesh":desc,"pose":fingerprint(sampled),"uv":uv,"action":akc,"bones":bones,"tex":tex,"peak":peak,"triangles":tris}
a=load(out/"v027_调整前现场.blend")
b=load(root/"live2d_reference_puppet_v028.blend")
for k in a:
    if k!="uv":
        assert a[k]==b[k],k
assert list(k for k in b["uv"] if a["uv"][k]!=b["uv"][k])==[joint]
converted={v:[x*1024.,(1.-y)*1024.] for v,(x,y) in b["uv"][joint][0]}
after=np.array([converted[i] for i in range(len(converted))])
before_list={v:[x*1024.,(1.-y)*1024.] for v,(x,y) in a["uv"][joint][0]}
before=np.array([before_list[i] for i in range(len(before_list))])
expected=np.array(json.loads((out/"chosen_uv_v028.json").read_text())["uv"])
assert np.abs(after-expected).max()<.00012
tri=np.array(b["triangles"])
def shape(p):
    v=p[tri]
    return np.stack([v[:,1]-v[:,0],v[:,2]-v[:,0]],axis=-1)
T=shape(after)
S=shape(np.array(b["peak"]))
J=T@np.linalg.inv(S)
det=np.linalg.det(J)
assert np.all(det>0.)
sv=np.linalg.svd(J,compute_uv=False)
qa={"only_layer_uv_changed":joint,"model_animation_and_atlas_verified":True,
    "pose_samples":49,"uv_vertices":len(after),"uv_faces":len(tri),"uv_flips":int((det<=0.).sum()),
    "peak_uv_texels_per_screen_px_median":float(np.median(sv)),
    "peak_uv_stretch_ratio_max":float(np.max(sv[:,0]/sv[:,1])),
    "before":before.tolist(),"after":after.tolist()}
(out/"native_v028_QA.json").write_text(json.dumps(qa,indent=2),"utf8")
print(json.dumps({k:v for k,v in qa.items() if k not in ("before","after")}))
