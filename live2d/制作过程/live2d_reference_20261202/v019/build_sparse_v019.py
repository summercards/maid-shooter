from pathlib import Path
import hashlib,json,math
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
setup=json.loads((root/"skirt_targets_v019.json").read_text("utf8"))
atlas_layout=json.loads((root.parent/"v018/live2d_reference_atlas_v018.json").read_text("utf8"))
s=bpy.context.scene
assert s.name.endswith("v018")
rig,=[o for o in s.objects if o.type=="ARMATURE"]
s.frame_set(1)
deps=bpy.context.evaluated_depsgraph_get()
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
res=Vector((s.render.resolution_x,s.render.resolution_y))
camera=s.camera
assert camera.data.type=="ORTHO"
def screen(p):
    q=world_to_camera_view(s,camera,p)
    return Vector((q.x*res.x,(1-q.y)*res.y))
def skin_sampler(ob):
    old=ob.data
    old.calc_loop_triangles()
    coords=[Vector((*(screen(ob.matrix_world@vt.co)),0)) for vt in old.vertices]
    tris=[tuple(el.vertices) for el in old.loop_triangles]
    tree=BVHTree.FromPolygons(coords,tris,all_triangles=True)
    source=[{g.group:g.weight for g in v.groups if g.weight>0.} for v in old.vertices]
    def sample(x,y):
        closest,_,index,_=tree.find_nearest(Vector((x,y,0.)))
        tri=tris[index]
        a,b,c=[coords[i] for i in tri]
        b,c=b-a,c-a
        p=closest-a
        dd=b.dot(b)*c.dot(c)-b.dot(c)**2
        t=(c.dot(c)*p.dot(b)-b.dot(c)*p.dot(c))/dd if dd>1e-12 else 0.
        u=(b.dot(b)*p.dot(c)-b.dot(c)*p.dot(b))/dd if dd>1e-12 else 0.
        merged={}
        for vertex,w in zip(tri,(1-t-u,t,u)):
            for key,value in source[vertex].items():
                merged[key]=merged.get(key,0.)+max(w,0.)*value
        picked={k:v for k,v in sorted(merged.items(),key=lambda kv:-kv[1])[:4] if v>.0001}
        assert sum(picked.values())>0
        return picked
    return sample

def pose_matrix(info):
    k=info["scale"]
    delta=math.radians(info["angle_deg"])
    sn,cs=math.sin(delta),math.cos(delta)
    pivot=Vector(info["pivot_uv"])
    base=Vector((info["alpha_left"],info["alpha_top"]))
    rot=Matrix(((cs,-sn),(sn,cs)))
    origin=Vector((info["left"],info["top"]))
    def solve(u,v):
        return origin+k*((rot@(Vector((u,v))-pivot))+pivot-base)
    return solve

report={}
for key,info in setup.items():
    ob=parts[key]
    old=ob.data
    assert old.shape_keys is None
    assert len(ob.modifiers)==1 and ob.modifiers[0].type=="ARMATURE" and ob.modifiers[0].object==rig
    evaluated=ob.evaluated_get(deps)
    deviation=max((screen(ob.matrix_world@v.co)-screen(evaluated.matrix_world@w.co)).length for v,w in zip(old.vertices,evaluated.data.vertices))
    assert deviation<.03,(key,deviation)
    modify=pose_matrix(info)
    point=screen(ob.matrix_world@Vector((0.,0.,0.)))
    ex=screen(ob.matrix_world@Vector((1.,0.,0.)))-point
    ey=screen(ob.matrix_world@Vector((0.,1.,0.)))-point
    inv=Matrix((ex,ey)).transposed().inverted()
    samples=skin_sampler(ob)
    group_names=[(g.name,g.lock_weight) for g in ob.vertex_groups]
    width=len(info["columns_uv"])
    rows=info["rows"]
    coords,uv,faces,weights=[],[],[],[]
    for rid,p in enumerate(rows):
        for i,(u,top,base) in enumerate(info["columns_uv"]):
            v=top+(base-top)*p
            x,y=modify(u,v)
            a,b=inv@(Vector((x,y))-point)
            coords.append((a,b,0.))
            uv.append((u/1024,1-v/1024))
            weights.append(samples(x,y))
            if rid and i:
                cell=rid*width+i
                a,b,c,d=cell-width-1,cell-1,cell,cell-width
                if (rid+i)%2:
                    faces.extend(((a,b,c),(a,c,d)))
                else:
                    faces.extend(((a,b,d),(b,c,d)))
    # Lightly smooth lower binding across neighboring pleats without losing the root weights.
    source_weights=weights
    weights=[]
    for idx,source in enumerate(source_weights):
        column,r=idx%width,idx//width
        mixed={k:v for k,v in source.items()}
        if r and 0<column<width-1:
            for nearby in (source_weights[idx-1],source_weights[idx+1]):
                for name,value in nearby.items():
                    mixed[name]=mixed.get(name,0.)+.16*value
        trimmed={g:w for g,w in sorted(mixed.items(),key=lambda kv:-kv[1])[:4] if w>1e-4}
        mass=sum(trimmed.values())
        weights.append({g:w/mass for g,w in trimmed.items()})
    sparse=bpy.data.meshes.new(key+"｜低密度裙片")
    sparse.from_pydata(coords,[],faces)
    sparse.update()
    for material in old.materials:
        sparse.materials.append(material)
    old_count=len(old.vertices)
    ob.data=sparse
    for group,lock in group_names:
        ob.vertex_groups.new(name=group).lock_weight=lock
    for i,w in enumerate(weights):
        for no,value in w.items():
            ob.vertex_groups[no].add([i],value,"REPLACE")
    layer=ob.data.uv_layers.new(name="Atlas UV",do_init=False)
    layer.data.foreach_set("uv",[c for loop in ob.data.loops for c in uv[loop.vertex_index]])
    layer.active_render=True
    if old.users==0:
        bpy.data.meshes.remove(old)
    ob["裙片方式"]="原图集等比 UV｜裙骨蒙皮"
    ob["首帧缩放"]=info["scale"]
    ob["首帧平面旋转"]=info["angle_deg"]
    report[key]={"old_vertices":old_count,"vertices":len(sparse.vertices),"faces":len(sparse.polygons),
         "maximum_bone_weights":max(len(w) for w in weights),"uv_similarity_scale":info["scale"]}
s.name="Live2D｜背面射击循环 v019"
s["裙片UV策略"]="四片均为 PNG 等比映射"
s["裙装定位帧"]=1
s["裙装变形"]="现有裙骨蒙皮"
for key in ("原图集 UV SHA256",):
    if key in s:del s[key]
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v019.blend"),compress=True)
(root/"skin_build_v019.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")

stage=root/"render_v019"
stage.mkdir(exist_ok=True)
def shot(name):
    s.render.filepath=str(stage/(name+".png"))
    bpy.ops.render.render(write_still=True)
shot("frame_01")
for tile in setup:
    ob=parts[tile]
    before={o.name:o.hide_render for o in parts.values()}
    ob.hide_render=True
    shot("without_"+tile+"_01")
    ob.hide_render=False
    for o in parts.values():
        if o!=ob:o.hide_render=True
    shot(tile+"_01")
    for o in parts.values():o.hide_render=before[o.name]

