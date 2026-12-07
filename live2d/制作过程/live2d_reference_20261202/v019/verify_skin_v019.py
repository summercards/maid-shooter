from pathlib import Path
import hashlib,json,math,sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix,Vector

root=Path(__file__).resolve().parent
s=bpy.context.scene
s.frame_set(1)
rig,=[o for o in s.objects if o.type=="ARMATURE"]
keys=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
out={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
def digest(ds):
    return hashlib.sha256(json.dumps(ds,sort_keys=True).encode()).hexdigest()
data={}
data["outside_skirt"]={k:digest([list(o.location),[tuple(v.co) for v in o.data.vertices],
    [tuple(p.vertices) for p in o.data.polygons],{m.name:[tuple(i.uv) for i in m.data] for m in o.data.uv_layers}])
    for k,o in out.items() if k not in keys}
data["actions"]={a.name:digest([(f.data_path,f.array_index,
    [(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation) for p in f.keyframe_points])
    for f in a.fcurves]) for a in bpy.data.actions}
data["bones"]=digest({b.name:[tuple(r) for r in b.matrix_local] for b in rig.data.bones})
if "--baseline" in sys.argv:
    (root/"rest_structure_baseline.json").write_text(json.dumps(data,ensure_ascii=False),encoding="utf8")
    raise SystemExit(0)
assert json.loads((root/"rest_structure_baseline.json").read_text("utf8"))==data
setup=json.loads((root/"skirt_targets_v019.json").read_text("utf8"))
expected_atlas=json.loads((root.parent/"v018/live2d_reference_atlas_v018.json").read_text("utf8"))
nodes=[n.image for o in out.values() for m in o.data.materials if m and m.node_tree
        for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
image,=set(nodes)
assert len(nodes)==32 and hashlib.sha256(bytes(image.packed_file.data)).hexdigest()==expected_atlas["atlas_sha256"]
assert s.name.endswith("v019")
def screen(o):
    deps=bpy.context.evaluated_depsgraph_get()
    ob=o.evaluated_get(deps)
    p=[world_to_camera_view(s,s.camera,ob.matrix_world@v.co) for v in ob.data.vertices]
    return [Vector((x.x*s.render.resolution_x,(1-x.y)*s.render.resolution_y)) for x in p]
def xform(i):
    rad=math.radians(i["angle_deg"])
    M=Matrix(((math.cos(rad),-math.sin(rad)),(math.sin(rad),math.cos(rad))))
    pv=Vector(i["pivot_uv"])
    trans=Vector((i["left"],i["top"]))
    ref=Vector((i["alpha_left"],i["alpha_top"]))
    return lambda a:trans+i["scale"]*(M@(a-pv)+pv-ref)
rest={}
mats={}
report={}
for tile in keys:
    obj=out[tile]
    assert obj.data.shape_keys is None and obj.data.animation_data is None and obj.animation_data is None
    mod,=obj.modifiers
    assert mod.type=="ARMATURE" and mod.object==rig and mod.use_vertex_groups
    assert len(obj.data.vertices)<=64 and len(obj.data.uv_layers)==1
    assert all(0<len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<2e-6 for v in obj.data.vertices)
    for vertex in obj.data.vertices:
        assert all(rig.data.bones.get(obj.vertex_groups[g.group].name) is not None for g in vertex.groups)
    proj=screen(obj)
    rest[tile]=proj
    uv=obj.data.uv_layers.active
    source=setup[tile]
    predict=xform(source)
    area=source["atlas_rect"]
    mismatch=[]
    for l,a in zip(obj.data.loops,uv.data):
        u,v=a.uv.x*1024,(1-a.uv.y)*1024
        assert area[0]<=u<=area[2] and area[1]<=v<=area[3]
        mismatch.append((proj[l.vertex_index]-predict(Vector((u,v)))).length)
    assert max(mismatch)<=.002,(tile,max(mismatch))
    obj.data.calc_loop_triangles()
    st=[]
    for ff in obj.data.loop_triangles:
        a,b,c=ff.vertices
        inv=Matrix((proj[b]-proj[a],proj[c]-proj[a])).transposed().inverted()
        st.append(((a,b,c),inv))
    mats[tile]=st
    report[tile]={"count":len(proj),"frame1_uv_rest_error_px":max(mismatch),"max_skin_pixel_movement":0.,
         "min_signed_area_ratio":1.,"max_principal_stretch":1.,"reversed_triangles":0}
for frame in [1,2,3,4,5,6,7,8,9,10,11,12]:
    s.frame_set(frame)
    for tile in keys:
        proj=screen(out[tile])
        q=report[tile]
        q["max_skin_pixel_movement"]=max(q["max_skin_pixel_movement"],max((a-b).length for a,b in zip(rest[tile],proj)))
        for (a,b,c),reference in mats[tile]:
            M=Matrix((proj[b]-proj[a],proj[c]-proj[a])).transposed()@reference
            det=M.determinant()
            q["min_signed_area_ratio"]=min(q["min_signed_area_ratio"],det)
            q["reversed_triangles"]+=int(det<=0)
            jt=M.transposed()@M
            trace=jt[0][0]+jt[1][1]
            stretch=math.sqrt(max(0,(trace+math.sqrt(max(0,trace*trace-4*jt.determinant())))/2))
            q["max_principal_stretch"]=max(q["max_principal_stretch"],stretch)
assert all(v["max_skin_pixel_movement"]>2 for v in report.values()),report
(root/"native_qa_v019.json").write_text(json.dumps({"mesh_keyframes":0,"mesh_shape_keys":0,
     "rig_base_unchanged":True,"action_curves_unchanged":len(data["actions"]),"parts":report},indent=2),encoding="utf8")
s.frame_set(6)
stage=root/"render_v019"
stage.mkdir(exist_ok=True)
def shot(name):
    s.render.filepath=str(stage/(name+".png"))
    bpy.ops.render.render(write_still=True)
shot("frame_06")
s.frame_set(1)
print(json.dumps(report,ensure_ascii=True))

