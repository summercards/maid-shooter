import bpy, json, math
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
source=out/"v029_更换头发前母版.blend"
target=root/"live2d_reference_puppet_v030.blend"
assert Path(bpy.data.filepath)==source and not target.exists()
s=bpy.context.scene
s.frame_set(1)
bpy.context.view_layer.update()
rig=next(o for o in s.objects if o.type=="ARMATURE")
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
front=parts["hair_front"]
rear=parts["hair_back"]
cam=s.camera
W,H=s.render.resolution_x,s.render.resolution_y
manifest=json.loads((out/"hair_fit_manifest.json").read_text("utf8"))["parts"]
source_image=bpy.data.images["live2d_reference_atlas_v023.png"]
atlas=bpy.data.images.load(str(root/"live2d_reference_atlas_v030.png"))
atlas.colorspace_settings.name=source_image.colorspace_settings.name
atlas.alpha_mode=source_image.alpha_mode
atlas.pack()
atlas.filepath="//live2d_reference_atlas_v030.png"
atlas.packed_files[0].filepath=atlas.filepath
assert tuple(atlas.size)==(1024,1024) and atlas.packed_file
for mat in bpy.data.materials:
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type=="TEX_IMAGE" and n.image==source_image:
                n.image=atlas
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="IMAGE_EDITOR" and area.spaces.active.image==source_image:
            area.spaces.active.image=atlas
def screen(coords):
    a=world_to_camera_view(s,cam,coords)
    return Vector((a.x*W,(1-a.y)*H))
def samples(obj):
    m=obj.data
    m.calc_loop_triangles()
    rest=[screen(obj.matrix_world@v.co) for v in m.vertices]
    refs=[Vector((xy.x,xy.y,0.)) for xy in rest]
    src=[{obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>0} for v in m.vertices]
    tris=[tuple(t.vertices) for t in m.loop_triangles]
    bvh=BVHTree.FromPolygons(refs,tris,all_triangles=True)
    def nearest(x,y):
        p,n,index,d=bvh.find_nearest(Vector((x,y,0.)))
        it=tris[index]
        u,v,w=[refs[i] for i in it]
        ax,ay=v-u,w-u
        b=Matrix(((ax.x,ay.x),(ax.y,ay.y))).inverted()@(p-u).xy
        weights={}
        for k,value in zip(it,(1.-b.x-b.y,b.x,b.y)):
            for g,wt in src[k].items():
                weights[g]=weights.get(g,0.)+wt*max(0.,value)
        merged={k:v for k,v in sorted(weights.items(),key=lambda z:-z[1])[:4] if v>=.0004}
        total=sum(merged.values())
        assert total>.99 or total>.85
        return {g:v/total for g,v in merged.items()}
    return nearest
sample_front=samples(front)
sample_back=samples(rear)
mat_front=front.data.materials[0]
mat_rear=rear.data.materials[0]
uv_front=front.data.uv_layers.active.name
uv_back=rear.data.uv_layers.active.name
def build(obj,asset,sample,material,uv_name):
    spec=manifest[asset]
    x,y,u,v=spec["screen_box"]
    i,j,k,l=spec["tile"]
    origin=screen(obj.matrix_world@Vector((0,0,0)))
    ex=screen(obj.matrix_world@Vector((1,0,0)))-origin
    ey=screen(obj.matrix_world@Vector((0,1,0)))-origin
    inv=Matrix((ex,ey)).transposed().inverted()
    cols=(0.,.20,.41,.63,.82,1.)
    rows=(0.,.23,.46,.69,.85,1.)
    verts=[];coords=[];weights=[];faces=[]
    for row,t in enumerate(rows):
        for col,q in enumerate(cols):
            px,py=x+(u-x)*q,y+(v-y)*t
            p=inv@(Vector((px,py))-origin)
            verts.append((p.x,p.y,0.))
            coords.append(((i+(k-i)*q)/1024,1-(j+(l-j)*t)/1024))
            weights.append(sample(px,py))
            if row and col:
                index=row*len(cols)+col
                a,b,c,d=index-len(cols)-1,index-1,index,index-len(cols)
                if (row+col)%2:
                    faces.extend(((a,b,c),(a,c,d)))
                else:
                    faces.extend(((a,b,d),(b,c,d)))
    mesh=bpy.data.meshes.new(f"{asset}｜拟合原头部轮廓")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    prior=obj.data
    obj.data=mesh
    mesh.materials.append(material)
    uv=mesh.uv_layers.new(name=uv_name,do_init=False)
    uv.data.foreach_set("uv",[f for t in mesh.loops for f in coords[t.vertex_index]])
    uv.active_render=True
    for index,row in enumerate(weights):
        for name,w in row.items():
            group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
            group.add([index],w,"REPLACE")
    if prior.users==0:
        bpy.data.meshes.remove(prior)
    obj["新发片"]=asset
    return {"vertices":len(mesh.vertices),"triangles":len(mesh.polygons),"groups":sorted({k for w in weights for k in w})}
mesh=bpy.data.meshes.new("前刘海载体")
fringe=bpy.data.objects.new("16b｜头发｜前刘海与耳侧",mesh)
front.users_collection[0].objects.link(fringe)
fringe.location.z=(front.location.z+parts["hair_bow"].location.z)*.5
fringe["layer_id"]="hair_fringe"
fringe["live2d_owner"]=front.get("live2d_owner")
m=fringe.modifiers.new("原头部骨骼蒙皮","ARMATURE")
m.object=rig
src_mod=next(q for q in front.modifiers if q.type=="ARMATURE")
m.use_deform_preserve_volume=src_mod.use_deform_preserve_volume
bpy.context.view_layer.update()
report={"crown":build(front,"crown",sample_front,mat_front,uv_front),
        "back":build(rear,"back",sample_back,mat_rear,uv_back),
        "fringe":build(fringe,"fringe",sample_front,mat_front,uv_front)}
front.name="16｜头发｜头顶"
assert fringe.location.z>front.location.z>parts["face"].location.z>rear.location.z
s.name="Live2D｜背面射击循环 v030"
s.frame_set(1)
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
(out/"hair_build.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
folder=out/"renders";folder.mkdir(exist_ok=True)
def render(f,n="frame"):
    s.frame_set(f)
    s.render.filepath=str(folder/f"{n}_{f:02d}.png")
    bpy.ops.render.render(write_still=True)
for i in range(1,14):
    render(i)
prev={ob:ob.hide_render for ob in s.objects if ob.type=="MESH"}
for key,obj in (("hair_crown",front),("hair_back",rear),("hair_fringe",fringe)):
    for ob in prev:
        ob.hide_render=(ob!=obj)
    render(1,key)
for ob,flag in prev.items():
    ob.hide_render=flag


