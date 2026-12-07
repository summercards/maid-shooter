from pathlib import Path
import hashlib
import json
from bisect import bisect_right

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
data=json.loads((root/"first_frame_fit_v018.json").read_text("utf8"))
old_map=json.loads((root.parent/"v017/live2d_reference_atlas_v017.json").read_text("utf8"))
layout=json.loads((root/"live2d_reference_atlas_v018.json").read_text("utf8"))
s=bpy.context.scene
assert s.name.endswith("v017")
s.frame_set(1)
res=Vector((s.render.resolution_x, s.render.resolution_y))
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
new_file=root/"live2d_reference_atlas_v018.png"
assert hashlib.sha256(new_file.read_bytes()).hexdigest()==layout["atlas_sha256"]
def screen(world):
    p=world_to_camera_view(s,s.camera,world)
    return Vector((p.x*res.x,(1-p.y)*res.y))

def pick(x, seq):
    i=min(len(seq)-2,max(0,int(x)))
    fraction=min(1,max(0,x-i))
    return seq[i]*(1-fraction)+seq[i+1]*fraction

def lerp_knots(x,seq):
    j=bisect_right([a[0] for a in seq],x)-1
    j=max(0,min(len(seq)-2,j))
    (a,b),(c,d)=seq[j:j+2]
    return b+(d-b)*(x-a)/(c-a)

def soft(x,lo,hi):
    t=min(1,max(0,(x-lo)/(hi-lo)))
    return t*t*(3-2*t)

def fitted_camera(u,v,info):
    x0,y0,x1,y1=info["box"]
    a,b,c,d=info["alpha_atlas_box"]
    tx=(u-a)/(c-a)
    ty=(v-b)/(d-b)
    sx=x0+(x1-x0)*tx
    if "x_anchors" in info:
        native=info["source_sample_box"][0]+(u-info["atlas_rect"][0])/info["atlas_scale"]
        sx=lerp_knots(native,info["x_anchors"])
    base=y0+(y1-y0)*ty
    typ=info["profile"]
    if typ=="affine":
        return sx,base
    low=max(.17,pick(u-info["atlas_rect"][0]-.5,info["hem_v"]))
    t=max(0,min(1.1,ty/low))
    if typ=="far_liner":
        target=lerp_knots(sx,info["floor"])
        return sx,y0+(target-y0)*ty/low
    low,high,drop,stop=info["hold_at"]
    strength=soft(sx,low,high)*(1-soft(sx,drop,stop))*info["source_blend"]
    expected=pick(sx,info["source_frame1_hem"])
    base_end=y0+(y1-y0)*pick(u-info["atlas_rect"][0]-.5,info["hem_v"])
    delta=max(-29,min(29,expected-base_end))
    added=pick(sx,info["refit_screen_y"])*t if "refit_screen_y" in info else 0.0
    return sx,base+delta*strength*t*t+added

def transfer_weights(coords,faces,reports):
    vertices=[Vector((p.x,p.y,0.)) for p in coords]
    tree=BVHTree.FromPolygons(vertices,faces,all_triangles=True)
    def find(x,y):
        pos,_,ind,_=tree.find_nearest(Vector((x,y,0.)))
        i,j,k=faces[ind]
        a,b,c=vertices[i],vertices[j],vertices[k]
        e1,e2,p=b-a,c-a,pos-a
        d00,d01,d11=e1.dot(e1),e1.dot(e2),e2.dot(e2)
        d20,d21=p.dot(e1),p.dot(e2)
        denom=d00*d11-d01*d01
        if abs(denom)<1e-10:
            weights=[1.,0.,0.]
        else:
            w1=(d11*d20-d01*d21)/denom
            w2=(d00*d21-d01*d20)/denom
            weights=[max(0,1-w1-w2),max(0,w1),max(0,w2)]
        mixes={}
        for a,w in zip((i,j,k),weights):
            for g,influence in reports[a]:
                mixes[g]=mixes.get(g,0.)+w*influence
        mixes={g:v for g,v in mixes.items() if v>0.00002}
        total=sum(mixes.values())
        assert total>0
        return {g:v/total for g,v in mixes.items()}
    return find

geometry={}
for key,info in data.items():
    ob=parts[key]
    assert ob.type=="MESH" and len(ob.modifiers)==1 and ob.modifiers[0].type=="ARMATURE"
    old=ob.data
    assert not old.shape_keys
    old.calc_loop_triangles()
    coords=[screen(ob.matrix_world@v.co) for v in old.vertices]
    group_names=[(g.name,g.lock_weight) for g in ob.vertex_groups]
    source_weights=[[(g.group,g.weight) for g in v.groups] for v in old.vertices]
    tris=[tuple(f.vertices) for f in old.loop_triangles]
    weights_for=transfer_weights(coords,tris,source_weights)
    origin=screen(ob.matrix_world@Vector((0,0,0)))
    axis1=screen(ob.matrix_world@Vector((1,0,0)))-origin
    axis2=screen(ob.matrix_world@Vector((0,1,0)))-origin
    inverse=Matrix((axis1,axis2)).transposed().inverted()
    l,t,r,b=info["atlas_rect"]
    assert layout["rectangles"][key]["rect"]==[l,t,r,b]
    columns,rows=47,19
    coords,weights,uvs,faces=[],[],[],[]
    last_y={}
    for j in range(rows):
        v=t+.01+(b-t-.02)*j/(rows-1)
        for i in range(columns):
            u=l+.01+(r-l-.02)*i/(columns-1)
            x,y=fitted_camera(u,v,info)
            if j: assert y>last_y[i]+.03,(key,i,j,y,last_y[i])
            last_y[i]=y
            delta=inverse@(Vector((x,y))-origin)
            coords.append((delta.x,delta.y,0.))
            weights.append(weights_for(x,y))
            uvs.append((u/1024,1-v/1024))
            if j and i:
                k=j*columns+i
                faces.append((k-columns-1,k-1,k,k-columns))
    rebuilt=bpy.data.meshes.new(f"{key}｜新原画整片")
    rebuilt.from_pydata(coords,[],faces)
    rebuilt.update()
    for material in old.materials:
        rebuilt.materials.append(material)
    ob.data=rebuilt
    for group_name,locked in group_names:
        ob.vertex_groups.new(name=group_name).lock_weight=locked
    uv=rebuilt.uv_layers.new(name="Atlas UV",do_init=False)
    uv.data.foreach_set("uv",[coord for loop in rebuilt.loops for coord in uvs[loop.vertex_index]])
    uv.active_render=True
    check=sum(len(w)>0 for w in weights)
    assert check==len(rebuilt.vertices)
    for i,weight in enumerate(weights):
        for g,val in weight.items():
            ob.vertex_groups[g].add([i],val,"REPLACE")
    ob["裙片来源"]="新附件完整透明轮廓"
    ob["首帧贴合"]="用整片面片对齐，UV 指向等比直放的裙片"
    geometry[key]={"new_vertices":len(rebuilt.vertices),"source_atlas_rect":info["atlas_rect"],
                   "max_influences":max(len(w) for w in weights)}
    if old.users==0:
        bpy.data.meshes.remove(old)

images=[(m,n) for ob in parts.values() for m in ob.data.materials if m and m.node_tree
        for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
assert len(images)==32
old_image,=set(n.image for _,n in images)
assert hashlib.sha256(bytes(old_image.packed_file.data)).hexdigest()==old_map["atlas_sha256"]
atlas=bpy.data.images.load(str(new_file),check_existing=False)
atlas.alpha_mode=old_image.alpha_mode
atlas.colorspace_settings.name=old_image.colorspace_settings.name
atlas.pack()
atlas.filepath="//"+new_file.name
for m,n in images:
    n.image=atlas
    m["source_atlas"]=new_file.name
if old_image.users==0:
    bpy.data.images.remove(old_image)
s["主贴图"]=new_file.name
s["主贴图 SHA256"]=layout["atlas_sha256"]
s["裙装来源"]="将新附件拆分后的四张透明 PNG 直接放入图集，使用新裙片轮廓"
s["裙装定位帧"]=1
s.name="Live2D｜背面射击循环 v018"
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v018.blend"),compress=True)
(root/"first_frame_carriers_v018.json").write_text(json.dumps(geometry,ensure_ascii=False,indent=2),encoding="utf8")
out=root/"frame1_candidate"
out.mkdir(exist_ok=True)
def shot(name):
    s.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
shot("frame_01")
for tile in data:
    ob=parts[tile]
    state={o.name:o.hide_render for o in parts.values()}
    ob.hide_render=True
    shot("without_"+tile)
    ob.hide_render=False
    for o in parts.values():
        if o!=ob:o.hide_render=True
    shot(tile)
    for o in parts.values():o.hide_render=state[o.name]





