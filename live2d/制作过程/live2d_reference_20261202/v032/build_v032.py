import bpy
import hashlib
import json
import math
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
root=out.parents[2]
source=root/"live2d_reference_puppet_v029.blend"
target=root/"live2d_reference_puppet_v032.blend"
assert Path(bpy.data.filepath)==source

manifest=json.loads((out/"head_atlas_v032_layout.json").read_text("utf-8"))
scene=bpy.context.scene
scene.frame_set(1)
bpy.context.view_layer.update()
camera=scene.camera
assert camera.data.type=="ORTHO"
width,height=scene.render.resolution_x,scene.render.resolution_y
rig=next(obj for obj in scene.objects if obj.type=="ARMATURE")
parts={obj.get("layer_id"):obj for obj in scene.objects if obj.get("layer_id")}
original_ids=("hair_back","hair_front","hair_bow","face","eye","brow","mouth")

body_atlas=bpy.data.images["live2d_reference_atlas_v023.png"]
assert hashlib.sha256(body_atlas.packed_file.data).hexdigest()==manifest["body_atlas_sha256"]
atlas=bpy.data.images.load(str(root/manifest["image"]),check_existing=False)
atlas.colorspace_settings.name=body_atlas.colorspace_settings.name
atlas.alpha_mode=body_atlas.alpha_mode
atlas.pack()
atlas.filepath="//"+manifest["image"]
atlas.packed_files[0].filepath=atlas.filepath
side_length=manifest["size"]
assert tuple(atlas.size)==(side_length,side_length)
atlas_rgba=np.empty(side_length*side_length*4,dtype=np.float32)
atlas.pixels.foreach_get(atlas_rgba)
atlas_alpha=atlas_rgba.reshape(side_length,side_length,4)[::-1,:,3]
material=parts["hair_front"].data.materials[0].copy()
material.name="V032｜头部独立图集"
texture_nodes=[node for node in material.node_tree.nodes if node.type=="TEX_IMAGE"]
assert len(texture_nodes)==1
texture_nodes[0].image=atlas
for node in material.node_tree.nodes:
    if node.type=="UVMAP":
        node.uv_map="Head atlas UV"

def camera_pixel(world):
    co=world_to_camera_view(scene,camera,world)
    return Vector((co.x*width,(1-co.y)*height))

def sample_weights(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    pixels=[camera_pixel(obj.matrix_world@vert.co).to_3d() for vert in mesh.vertices]
    weights=[{obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>.00001}
             for v in mesh.vertices]
    triangles=[tuple(tri.vertices) for tri in mesh.loop_triangles]
    tree=BVHTree.FromPolygons(pixels,triangles,all_triangles=True)
    def nearest(x,y):
        point,normal,index,distance=tree.find_nearest(Vector((x,y,0)))
        triangle=triangles[index]
        a,b,c=(pixels[i] for i in triangle)
        ab,ac=b-a,c-a
        u,v=Matrix(((ab.x,ac.x),(ab.y,ac.y))).inverted()@(point-a).xy
        result={}
        for vertex,ratio in zip(triangle,(1-u-v,u,v)):
            for name,weight in weights[vertex].items():
                result[name]=result.get(name,0)+weight*max(0,ratio)
        return result
    return nearest

rear_weights=sample_weights(parts["hair_back"])
front_weights=sample_weights(parts["hair_front"])
bow_weights=sample_weights(parts["hair_bow"])

def smooth(a,b,param):
    t=max(0,min(1,(param-a)/(b-a)))
    return t*t*(3-2*t)

def plate_weights(role,x,y):
    if role=="face":
        return {"head":1.0}
    if role=="back":
        source=rear_weights(x,y)
        motion=smooth(110,189,y)*(1-.8*smooth(1030,1101,x))
        flex=max(motion*.78,source.get("hair_back",0)*smooth(118,196,y))
        neck=source.get("neck",0)*smooth(197,225,y)*.32
        return {"head":1-flex-neck,"hair_back":flex,"neck":neck}
    if role=="bow":
        source=bow_weights(x,y)
        # Keep the knot set into the crown. Tips carry the original swing.
        radius=math.hypot(x-1004,y-125)
        tail=smooth(15,68,radius)*(.54+.46*smooth(128,178,y))
        flex=max(tail,source.get("hair_bow",0)*smooth(14,55,radius)*.77)
        return {"head":1-flex,"hair_bow":flex}
    if role in ("fringe","side"):
        source=front_weights(x,y)
        base=smooth(112,185,y)
        motion=max(.67,source.get("hair_front",0))
        flex=base*motion*(.88 if role=="side" else 1.)
        return {"head":1-flex,"hair_front":flex}
    raise KeyError(role)

names={"back":"01｜后发与头顶","face":"02｜侧脸与耳朵","fringe":"03｜前刘海",
       "side":"04｜耳侧发束","bow":"05｜酒红蝴蝶结"}
new_collection=bpy.data.collections.new("V032｜独立头部")
scene.collection.children.link(new_collection)
replaced=bpy.data.collections.new("V029｜原头部备份")
scene.collection.children.link(replaced)
replaced.hide_render=True
replaced.hide_viewport=True
for layer_id in original_ids:
    obj=parts[layer_id]
    for container in tuple(obj.users_collection):
        container.objects.unlink(obj)
    replaced.objects.link(obj)
    obj.hide_render=True
    obj["layer_id"]="v029_"+layer_id
    obj.name="V029｜"+obj.name

# Project the head into camera XY. The fitted head is in front of the
# hidden neck completion and behind the drawn upper back and near shoulder.
depths={"back":.148,"face":.154,"fringe":.160,"side":.166,"bow":.172}
cell_counts={"back":(9,7),"face":(6,5),"fringe":(4,7),"side":(4,7),"bow":(6,6)}
created={}
for role,depth in depths.items():
    pos=Vector((0,0,depth))
    pixel_origin=camera_pixel(pos)
    ex=camera_pixel(pos+Vector((1,0,0)))-pixel_origin
    ey=camera_pixel(pos+Vector((0,1,0)))-pixel_origin
    screen_to_local=Matrix((ex,ey)).transposed().inverted()
    fit=manifest["parts"][role]
    l,t,r,b=fit["tile"]
    x0,y0,x1,y1=fit["screen_box"]
    nx,ny=cell_counts[role]
    uv_by_vertex=[]
    vertices=[]
    faces=[]
    weights=[]
    indices={}
    def corner(i,j):
        key=(i,j)
        if key not in indices:
            u,v=i/nx,j/ny
            px,py=x0+(x1-x0)*u,y0+(y1-y0)*v
            p=screen_to_local@(Vector((px,py))-pixel_origin)
            indices[key]=len(vertices)
            vertices.append((p.x,p.y,0))
            uv_by_vertex.append(((l+(r-l)*u)/side_length,1-(t+(b-t)*v)/side_length))
            weights.append(plate_weights(role,px,py))
        return indices[key]
    for j in range(ny):
        for i in range(nx):
            ax=max(l,math.floor(l+(r-l)*i/nx)-2)
            bx=min(r,math.ceil(l+(r-l)*(i+1)/nx)+2)
            ay=max(t,math.floor(t+(b-t)*j/ny)-2)
            by=min(b,math.ceil(t+(b-t)*(j+1)/ny)+2)
            if atlas_alpha[ay:by,ax:bx].max()<=0:
                continue
            a,d,c,e=corner(i,j),corner(i,j+1),corner(i+1,j+1),corner(i+1,j)
            if (i+j)%2:
                faces.extend(((a,d,e),(d,c,e)))
            else:
                faces.extend(((a,d,c),(a,c,e)))
    mesh=bpy.data.meshes.new("V032｜"+names[role]+"｜蒙皮面片")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    uv=mesh.uv_layers.new(name="Head atlas UV",do_init=False)
    uv.data.foreach_set("uv",[v for loop in mesh.loops for v in uv_by_vertex[loop.vertex_index]])
    uv.active_render=True
    mesh.materials.append(material)
    obj=bpy.data.objects.new("V032｜"+names[role],mesh)
    obj.location=pos
    obj["layer_id"]="head_v032_"+role
    new_collection.objects.link(obj)
    for i,row in enumerate(weights):
        norm=sum(w for w in row.values() if w>1e-5)
        for bone,w in row.items():
            if w>1e-5:
                assert rig.data.bones.get(bone) and rig.data.bones[bone].use_deform
                group=obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
                group.add([i],w/norm,"REPLACE")
    deform=obj.modifiers.new("原头部骨骼蒙皮","ARMATURE")
    deform.object=rig
    deform.use_deform_preserve_volume=True
    assert len(obj.vertex_groups)>0 and len(obj.modifiers)==1 and obj.data.shape_keys is None
    created[role]=obj
    assert all(abs(sum(g.weight for g in v.groups)-1)<1e-6 for v in mesh.vertices)


# The V029 torso includes extra painted area under the original head.
# Keep that original torso layer as backing and bring forward only the visible
# upper back/collar that should cover low hair tips.
torso=parts["torso"]
collar=torso.copy()
collar.name="07b｜身体｜肩背领口前景"
collar.data=torso.data.copy()
collar.data.name="肩背原片｜领口遮挡"
collar["layer_id"]="head_occlusion_collar"
torso.users_collection[0].objects.link(collar)
collar.location.z=.195
mapped=collar.data.uv_layers.new(name="领口投影",do_init=False)
cut_pixels=[camera_pixel(torso.matrix_world@v.co) for v in torso.data.vertices]
mapped.data.foreach_set("uv",[float(c) for loop in collar.data.loops for c in cut_pixels[loop.vertex_index]])
collar_mat=torso.data.materials[0].copy()
collar_mat.name="V032｜肩背领口原图遮挡"
collar.data.materials[0]=collar_mat
nodes=collar_mat.node_tree.nodes
links=collar_mat.node_tree.links

def set_input(socket,value):
    if isinstance(value,bpy.types.NodeSocket):
        links.new(value,socket)
    else:
        socket.default_value=value

def scalar(operation,first,second):
    node=nodes.new("ShaderNodeMath")
    node.operation=operation
    set_input(node.inputs[0],first)
    set_input(node.inputs[1],second)
    return node.outputs[0]

def smooth_mask(value,lower,upper,low=0,high=1):
    node=nodes.new("ShaderNodeMapRange")
    node.interpolation_type="SMOOTHSTEP"
    node.clamp=True
    for socket,val in zip(node.inputs,(value,lower,upper,low,high)):
        set_input(socket,val)
    return node.outputs[0]

coordinates=nodes.new("ShaderNodeUVMap")
coordinates.uv_map=mapped.name
coordinate_components=nodes.new("ShaderNodeSeparateXYZ")
links.new(coordinates.outputs["UV"],coordinate_components.inputs["Vector"])
px,py=coordinate_components.outputs["X"],coordinate_components.outputs["Y"]
segments=((947.,199.5),(963.,199.0),(979.,203.0),(995.,208.7),(1009.,208.5),
          (1021.,209.0),(1033.,217.0),(1046.,228.0))
y_boundary=segments[0][1]
for (x0,y0),(x1,y1) in zip(segments[:-1],segments[1:]):
    ramp=nodes.new("ShaderNodeMapRange")
    ramp.clamp=True
    for sck,val in zip(ramp.inputs,(px,x0,x1,0,y1-y0)):
        set_input(sck,val)
    y_boundary=scalar("ADD",y_boundary,ramp.outputs[0])
across=scalar("SUBTRACT",py,y_boundary)
upper=smooth_mask(across,-.5,1.2)
left=smooth_mask(px,946,958)
right=smooth_mask(px,1033,1051,1,0)
bottom=smooth_mask(py,236,242,1,0)
mask=scalar("MULTIPLY",scalar("MULTIPLY",upper,left),scalar("MULTIPLY",right,bottom))
mix=next(node for node in nodes if node.type=="MIX_SHADER")
original_alpha=mix.inputs[0].links[0].from_socket
gate=scalar("MULTIPLY",original_alpha,mask)
links.new(gate,mix.inputs[0])
collar["用途"]="只用原躯干贴图绘制领口和肩背的前景，后发从领口后方经过。"

scene.name="Live2D｜背面射击循环 v032"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="IMAGE_EDITOR" and area.spaces.active.image==body_atlas:
            area.spaces.active.image=atlas
bpy.ops.object.select_all(action="DESELECT")
created["back"].select_set(True)
bpy.context.view_layer.objects.active=created["back"]
scene.frame_set(1)
bpy.context.view_layer.update()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
print(json.dumps({role:{"vertices":len(obj.data.vertices),"faces":len(obj.data.polygons),
                        "weights":list(obj.vertex_groups.keys()),"layer":obj.location.z}
                  for role,obj in created.items()},ensure_ascii=True))
