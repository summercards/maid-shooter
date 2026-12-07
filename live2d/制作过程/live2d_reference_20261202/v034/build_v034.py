import bpy,json,math
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
target=root/"live2d_reference_puppet_v034.blend"
assert Path(bpy.data.filepath)==out/"V033_迭代前现场.blend"
assert not target.exists()
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=="ARMATURE")
action=rig.animation_data.action
bag=action.layers[0].strips[0].channelbag(rig.animation_data.action_slot)
w=scene.render.resolution_x
h=scene.render.resolution_y
scene.frame_set(1)
bpy.context.view_layer.update()
objects={o.get("layer_id"):o for o in scene.objects if o.type=="MESH" and o.get("layer_id")}
layout=json.loads((out/"layout_v034.json").read_text("utf-8"))
atlas=bpy.data.images.load(str(out/"live2d_parts_atlas_v034.png"))
atlas.pack()
atlas.filepath="//制作过程/live2d_reference_20261202/v034/live2d_parts_atlas_v034.png"
atlas.packed_files[0].filepath=atlas.filepath
assert tuple(atlas.size)==(1024,1024)
rgba=np.empty(1024*1024*4,np.float32)
atlas.pixels.foreach_get(rgba)
alpha=rgba.reshape(1024,1024,4)[::-1,:,3]
def pixel(v):
    uv=world_to_camera_view(scene,scene.camera,v)
    return Vector((uv.x*w,(1-uv.y)*h))
def dst_uv(x,y,role):
    x0,y0,x1,y1=layout[role]["screen"]
    u0,v0,u1,v1=layout[role]["tile"]
    return ((u0+(u1-u0)*(x-x0)/(x1-x0))/1024,
            1.-(v0+(v1-v0)*(y-y0)/(y1-y0))/1024)
def unproject(mat,x,y):
    origin=pixel(mat@Vector((0,0,0)))
    ex=pixel(mat@Vector((1,0,0)))-origin
    ey=pixel(mat@Vector((0,1,0)))-origin
    v=Matrix((ex,ey)).transposed().inverted()@(Vector((x,y))-origin)
    return (v.x,v.y,0)
def assign_uv(obj,role,positions):
    layer=obj.data.uv_layers.new(name="V034 部件图集",do_init=False)
    layer.data.foreach_set("uv",[c for loop in obj.data.loops for c in dst_uv(*positions[loop.vertex_index],role)])
    layer.active_render=True
    obj.data.uv_layers.active=layer
    return layer.name
def wrap_material(origin,layer_name,role):
    m=origin.copy()
    m.name=f"V034｜{role}"
    nodes=m.node_tree.nodes
    images=[n for n in nodes if n.type=="TEX_IMAGE"]
    assert len(images)==1
    images[0].image=atlas
    uv=next(n for n in nodes if n.type=="UVMAP")
    uv.uv_map=layer_name
    return m

arm=objects["arm_near"]
mat=arm.data.materials[0]
arm.data.materials[0]=wrap_material(mat,assign_uv(arm,"arm_near",[pixel(arm.matrix_world@v.co) for v in arm.data.vertices]),"手臂精修")
arm["V034"]="沿原手臂色稿重修肩顶、外缘和内侧边线"


for role,label in (("torso","腋下清边"),("hand_far","远手握持边缘")):
    obj=objects[role]
    original=obj.data.uv_layers.active
    uu,vv=layout[role]["source_origin"]
    ii,jj,_,_=layout[role]["tile"]
    shift=Vector(((ii-uu)/1024,(vv-jj)/1024))
    uvs=[(p.uv+shift)[:] for p in original.data]
    cleaned=obj.data.uv_layers.new(name="V034 原位清边",do_init=False)
    cleaned.data.foreach_set("uv",[c for uv in uvs for c in uv])
    cleaned.active_render=True
    obj.data.uv_layers.active=cleaned
    obj.data.materials[0]=wrap_material(obj.data.materials[0],cleaned.name,label)

def build_sheet(role,vertices,polys,weights):
    obj=objects[role]
    prior=obj.data
    mat=prior.materials[0]
    mesh=bpy.data.meshes.new(f"V034｜{role} 面片")
    verts=[unproject(obj.matrix_world,x,y) for x,y in vertices]
    mesh.from_pydata(verts,[],polys)
    mesh.update()
    obj.data=mesh
    uv=assign_uv(obj,role,vertices)
    mesh.materials.append(wrap_material(mat,uv,role))
    obj.vertex_groups.clear()
    for i,(x,y) in enumerate(vertices):
        values=weights(x,y)
        tot=sum(v for v in values.values() if v>.00001)
        assert tot>.99
        for bone,value in values.items():
            if value>.00001:
                assert rig.data.bones[bone].use_deform
                g=obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
                g.add([i],value/tot,"REPLACE")
    if prior.users==0:
        bpy.data.meshes.remove(prior)

x0,y0,x1,y1=layout["gun"]["screen"]
build_sheet("gun",[(x0,y0),(x0,y1),(x1,y1),(x1,y0)],[(0,1,2,3)],lambda x,y:{"gun":1.0})
objects["gun"]["V034"]="完整侧视纹理，沿用 gun 与手部绑定"

# A stable knot follows the pelvis. The ribbon and loops are skinned
# independently within one continuous texture.
new_bones=[
 ("waist_bow_knot","pelvis",(854,194),(856,181),"腰结｜结心",[0]*13),
 ("waist_bow_left","waist_bow_knot",(851,194),(800,172),"腰结｜左结耳",
  [0,-1.3,-3.8,-6.3,-3.7,1.1,3.15,2.75,.5,-.5,-.25,0,0]),
 ("waist_bow_left_tip","waist_bow_left",(792,172),(744,181),"腰结｜左缎带",
  [0,-.2,-1.2,-3.9,-6.5,-4.4,1.3,4.3,2.15,-.6,-.6,0,0]),
 ("waist_bow_right","waist_bow_knot",(858,196),(918,216),"腰结｜右结耳",
  [0,.3,1.4,2.75,5.25,3.15,.5,-2.75,-2.1,.15,.3,0,0]),
 ("waist_bow_drop","waist_bow_knot",(858,197),(878,216),"腰结｜下垂带中段",
  [0,0,-.5,-1.5,-2.9,-3.7,-3.15,-2.0,-.7,-.25,-.1,0,0]),
 ("waist_bow_drop_tip","waist_bow_drop",(879,217),(902,231),"腰结｜下垂带末梢",
  [0,0,-.1,-.45,-1.5,-2.8,-3.3,-2.25,-1.0,-.4,-.1,0,0]),
]
original_active=bpy.context.view_layer.objects.active
original_selection=bpy.context.selected_objects[:]
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for name,parent,head,tail,label,keys in new_bones:
    b=rig.data.edit_bones.new(name)
    b.head=unproject(rig.matrix_world,*head)
    b.tail=unproject(rig.matrix_world,*tail)
    b.parent=rig.data.edit_bones[parent]
    b.align_roll(Vector((0,0,1)))
bpy.ops.object.mode_set(mode="OBJECT")
collection=rig.data.collections.new("V034｜腰后蝴蝶结")
for name,parent,head,tail,label,keys in new_bones:
    b=rig.data.bones[name]
    for c in tuple(b.collections):
        c.unassign(b)
    collection.assign(b)
    b.color.palette="THEME02"
    if name=="waist_bow_knot":
        continue
    pb=rig.pose.bones[name]
    pb.rotation_mode="XYZ"
    for f,v in enumerate(keys,1):
        pb.rotation_euler.z=math.radians(v)
        pb.keyframe_insert(data_path="rotation_euler",index=2,frame=f,group=label)
    curve=bag.fcurves.find(pb.path_from_id("rotation_euler"),index=2)
    for key in curve.keyframe_points:
        key.interpolation="BEZIER"
        key.handle_left_type=key.handle_right_type="AUTO_CLAMPED"
    curve.update()
for obj in bpy.context.selected_objects:
    obj.select_set(False)
for obj in original_selection:
    obj.select_set(True)
bpy.context.view_layer.objects.active=original_active

def ease(low,high,value):
    t=max(0,min(1,(value-low)/(high-low)))
    return t*t*(3-2*t)
def bow_weights(x,y):
    guide=196.0+max(0,x-858.)*.57
    drop=ease(855,874,x)*(1-ease(903,920,x))*ease(guide-1.,guide+10.,y)
    left=1-ease(814,853,x)
    tip=1-ease(755,813,x)
    right=ease(862,921,x)*(1-drop)
    distal=ease(872,902,x)*.94
    values={"waist_bow_left":left*(1-tip),"waist_bow_left_tip":left*tip,
            "waist_bow_right":right,
            "waist_bow_drop":drop*(1-distal),"waist_bow_drop_tip":drop*distal}
    values["waist_bow_knot"]=1-sum(values.values())
    return values
xs=(719.5,740,764,789,809,828,842,852,861,873,887,906,923,940.5)
ys=(132.5,146,156,168,179,187,195,206,219,232,243.5)
vertices=[]
triangles=[]
indices={}
def corner(x,y):
    if (x,y) not in indices:
        indices[x,y]=len(vertices)
        vertices.append((xs[x],ys[y]))
    return indices[x,y]
for j in range(len(ys)-1):
    for i in range(len(xs)-1):
        p,q=dst_uv(xs[i],ys[j],"skirt_bow")
        r,s=dst_uv(xs[i+1],ys[j+1],"skirt_bow")
        xa,xb=math.floor(p*1024)-1,math.ceil(r*1024)+1
        ya,yb=math.floor((1-q)*1024)-1,math.ceil((1-s)*1024)+1
        if alpha[ya:yb,xa:xb].max()<=0:
            continue
        a,b,c,d=corner(i,j),corner(i,j+1),corner(i+1,j+1),corner(i+1,j)
        triangles.extend(((a,b,c),(a,c,d)) if (i+j)%2 else ((a,b,d),(b,c,d)))
build_sheet("skirt_bow",vertices,triangles,bow_weights)
objects["skirt_bow"]["V034"]="腰结结心绑定骨盆，左右结耳和右下垂带保留独立惯性"
scene.name="Live2D｜背面射击循环 v034"
action.name="背面射击｜V034 腰结与发束随动"
scene.frame_set(1)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="IMAGE_EDITOR":
            area.spaces.active.image=atlas
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
print(json.dumps({"bow_vertices":len(vertices),"bow_triangles":len(triangles),"waist_bow_bones":len(new_bones),"action_tracks":len(bag.fcurves)},ensure_ascii=True))
