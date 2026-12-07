import bpy,json,hashlib
import numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
joint="skirt_lace_back_join"
keys={"lace_return_top_edge","lace_return_top_in"}
def hash_row(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=True,sort_keys=True).encode()).hexdigest()
def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s=bpy.context.scene
    s.frame_set(1)
    parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
    rig=next(o for o in s.objects if o.type=="ARMATURE")
    static={}
    for name,o in parts.items():
        m=o.data
        materials=[(mat.name,[(node.name,node.type,node.image.name if node.type=="TEX_IMAGE" and node.image else None)
                        for node in mat.node_tree.nodes]) for mat in m.materials]
        static[name]=hash_row({"transform":[list(row) for row in o.matrix_world],
            "positions":[list(v.co) for v in m.vertices],"faces":[list(f.vertices) for f in m.polygons],
            "uv":[(uv.name,[list(p.uv) for p in uv.data]) for uv in m.uv_layers],
            "weights":[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices],
            "mat":materials,"modifiers":[mod.type for mod in o.modifiers]})
    curves={}
    for a in bpy.data.actions:
        curves[a.name]={f"{c.data_path}#{c.array_index}":hash_row([(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in c.keyframe_points])
                         for c in a.fcurves}
    bones={b.name:[b.parent.name if b.parent else None, [list(row) for row in b.matrix_local]] for b in rig.data.bones}
    textures={a.name:hashlib.sha256(bytes(a.packed_file.data)).hexdigest() for a in bpy.data.images if a.users and a.packed_file}
    posed={k:[] for k in parts}
    width,height=s.render.resolution_x,s.render.resolution_y
    projection=[]
    frames=np.linspace(1.,13.,49)
    for f in frames:
        s.frame_set(int(f),subframe=float(f%1.))
        dg=bpy.context.evaluated_depsgraph_get()
        for k,o in parts.items():
            ev=o.evaluated_get(dg)
            pts=[ev.matrix_world@v.co for v in ev.data.vertices]
            posed[k].append([list(p) for p in pts])
            if k==joint:
                q=[world_to_camera_view(s,s.camera,v) for v in pts]
                projection.append([[p.x*width,(1-p.y)*height,p.z] for p in q])
    d=parts[joint].data
    d.calc_loop_triangles()
    tri=np.array([list(t.vertices) for t in d.loop_triangles])
    return static,curves,bones,textures,posed,np.array(projection),tri
original=out/"v028_调整前现场.blend"
current=root/"live2d_reference_puppet_v029.blend"
A,C,D,E,P,q,tri=read(original)
a,c,d,e,p,z,new_tri=read(current)
assert A==a and D==d and E==e,({k for k in A if A[k]!=a[k]},D==d,{k for k in set(E)|set(e) if E.get(k)!=e.get(k)})
assert np.array_equal(tri,new_tri)
changed=[(act,path) for act,curves in C.items() for path,stamp in curves.items() if stamp!=c[act][path]]
assert len(changed)==4,changed
assert all(any(f'["{name}"].location#' in path for name in keys) for act,path in changed)
for name,positions in P.items():
    if name!=joint:
        assert p[name]==positions,name
assert np.array_equal(q[:,4:],z[:,4:])
assert np.array_equal(z[0],z[-1])
def measure(coords):
    t=coords[:,tri,:2]
    x,y=t[:,:,1]-t[:,:,0],t[:,:,2]-t[:,:,0]
    return x[...,0]*y[...,1]-x[...,1]*y[...,0]
ratio=measure(z)/measure(q)
assert np.all(ratio>0) and ratio.min()>.85
f=json.loads((out/"upper_stitch_v029.json").read_text("utf8"))
lift=np.asarray(f["lift_px"])
actual=q[:,:2,1]-z[:,:2,1]
error=float(np.max(np.abs(actual-lift[:,None])))
assert error<.005
(out/"actual_pose_v029.json").write_text(json.dumps({"old":q.tolist(),"new":z.tolist()}),"utf8")
qa={"native_pose_samples":49,"lower_vertices_match_live_source":6,"only_upper_channels_changed":changed,
    "mesh_uv_skin_atlas_identical":True,"lower_motion_identical":True,"largest_upper_lift_px":float(actual.max()),
    "local_area_ratio_min":float(ratio.min()),"endpoints_identical":True}
(out/"native_v029_QA.json").write_text(json.dumps(qa,indent=2,ensure_ascii=True),"utf8")
print(json.dumps(qa))




