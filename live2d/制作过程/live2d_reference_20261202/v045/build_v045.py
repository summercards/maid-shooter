from collections import defaultdict
from pathlib import Path
import bpy
from mathutils import Vector

out = Path(__file__).resolve().parent
target = out.parents[2] / "live2d_reference_puppet_v045.blend"
s = bpy.context.scene
assert s.name.startswith("03") and s.frame_end == 228
s.name = "03｜镜头左移・正背透视（V045）"
objects = {obj.get("layer_id"): obj for obj in s.objects
           if obj.type == "MESH" and not obj.hide_render}
view = next(obj for obj in s.objects if obj.type == "ARMATURE" and obj.name.startswith("转视角"))
view_bones = set(view.data.bones.keys())
view_pose = ((1,0.0), (33,.043), (74,.228), (114,.48), (152,.79), (179,.955), (192,1.0), (228,1.0))
skirt = ("skirt_front", "skirt_lace", "skirt_edge", "skirt_back", "skirt_lace_back", "skirt_lace_back_join")
neckline = ("torso", "neck", "head_occlusion_collar", "arm_near", "arm_far", "hand_near", "hand_far", "gun")
hair = tuple(k for k in objects if k.startswith("head_v032"))
roles = (*skirt, *neckline, *hair)
scene_width = s.render.resolution_x
pixels = scene_width / s.camera.data.ortho_scale

def position(keys):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return {
        role: [obj.matrix_world @ v.co for v in obj.data.vertices]
        for role in keys for obj in (objects[role].evaluated_get(dg),)
    }

def ease(start, end, x):
    t = max(0., min(1., (x-start)/(end-start)))
    return t*t*(3.-2.*t)

def get_view_modifier(role):
    return next(m for m in objects[role].modifiers if m.type=="ARMATURE" and m.object==view)

s.frame_set(192)
legacy = position(roles)
for role in roles:
    get_view_modifier(role).show_viewport=False
idle = position(roles)
for role in roles:
    get_view_modifier(role).show_viewport=True

def adjustment(role, v):
    x = v.x*pixels
    y = s.render.resolution_y - v.y*pixels
    if role in skirt:
        right = ease(700.,814.,x)
        contour = ease(202.,302.,y)
        height = 34.0 + 6.0 * ease(814.,944.,x)
        if role in ("skirt_back","skirt_lace_back","skirt_lace_back_join"):
            height *= .74
        return Vector((0.,right*contour*height/pixels,0.))
    if role in ("arm_near","arm_far","hand_near","hand_far","gun"):
        return Vector((-.37,.052,0.))
    shoulder = min(1.,max(0.,(x-876.)/182.)) * (1.-.50*ease(231.,366.,y))
    dx,dy = -42.*shoulder,7.*shoulder
    if role=="neck":
        at_head = 1.-ease(154.,232.,y)
        dx -= 21. + 62.*at_head
        dy += 7. + 9.*at_head
    return Vector((dx/pixels,dy/pixels,0.))

banks = {
    "裙摆背视弧线": {k:[legacy_v - p + adjustment(k,p) for p,legacy_v in zip(idle[k],legacy[k])]
                     for k in skirt},
    "肩颈背视位移": {k:[legacy_v - p + adjustment(k,p) for p,legacy_v in zip(idle[k],legacy[k])]
                     for k in neckline},
}
rigs = {}
active = bpy.context.view_layer.objects.active
selected = tuple(bpy.context.selected_objects)

def start_bones(arm):
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    arm.hide_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode="EDIT")

def add_bone(arm,name,x,y,length=.20):
    bone=arm.data.edit_bones.new(name)
    bone.head=(x,y,0.)
    bone.tail=(x,y+length,0.)
    return bone.name

def assign(arm, title, names):
    c=arm.data.collections.new(title)
    for name in names:
        bone=arm.data.bones[name]
        for old in tuple(bone.collections):
            old.unassign(bone)
        c.assign(bone)

def channels(obj):
    ad=obj.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves

def key_view(arm, name, offset, group):
    bone=arm.pose.bones[name]
    for f,q in view_pose:
        bone.location=offset*q
        bone.keyframe_insert(data_path="location",frame=f,group=group)

start_bones(view)
for family, parts in banks.items():
    flat = [d for v in parts.values() for d in v]
    minx, maxx = min(v.x for v in flat)-.001, max(v.x for v in flat)+.001
    miny, maxy = min(v.y for v in flat)-.001, max(v.y for v in flat)+.001
    offsets = [Vector((x,y,0.)) for x,y in ((minx,miny),(maxx,miny),(minx,maxy),(maxx,maxy))]
    cx,cy=(7.88,6.95) if family.startswith("裙") else (10.17,7.52)
    names = [add_bone(view, f"{family}.{i+1}", cx+(i%2-.5)*.36,cy+(i//2-.5)*.28)
             for i in range(4)]
    rigs[family]=(names,offsets,(minx,maxx,miny,maxy))

head_group = "头部背视透视"
head_bone = add_bone(view,"头部整体位移",10.15,8.50,.35)
face_bone = add_bone(view,"脸部内收",11.06,7.72,.24)
fill_bone = add_bone(view,"发内侧补层",11.14,7.81,.25)
bpy.ops.object.mode_set(mode="OBJECT")
for k in roles:
    groups=objects[k].vertex_groups
    for g in tuple(groups):
        if g.name in view_bones:
            groups.remove(g)

for family,(names,offsets,bounds) in rigs.items():
    assign(view,family,names)
    for n,d in zip(names,offsets):
        key_view(view,n,d,family)
    x0,x1,y0,y1=bounds
    for k,offsets in banks[family].items():
        groups=[objects[k].vertex_groups.new(name=n) for n in names]
        for i,offset in enumerate(offsets):
            x=(offset.x-x0)/(x1-x0)
            y=(offset.y-y0)/(y1-y0)
            for vg,w in zip(groups,((1.-x)*(1.-y),x*(1.-y),(1.-x)*y,x*y)):
                if w>0.:
                    vg.add([i],w,"REPLACE")

assign(view,head_group,(head_bone,face_bone,fill_bone))
key_view(view,head_bone,Vector((-2.18,.25,0.)),head_group)
key_view(view,face_bone,Vector((-2.52,.25,0.)),head_group)
for k in hair:
    n=face_bone if k=="head_v032_face" else head_bone
    objects[k].vertex_groups.new(name=n).add(list(range(len(objects[k].data.vertices))),1.,"REPLACE")
# Sample the existing ear-side strand behind the bangs to close the opening
# that becomes visible when the face slides inward.
template = objects["head_v032_side"]
fill = template.copy()
fill.data = template.data.copy()
fill.name = "正背｜刘海内侧发束"
fill["layer_id"] = "head_v045_inner_lock"
template.users_collection[0].objects.link(fill)
fill.location.z = .151
fill.vertex_groups.remove(fill.vertex_groups[head_bone])
fill.vertex_groups.new(name=fill_bone).add(list(range(len(fill.data.vertices))),1.,"REPLACE")
material=template.data.materials[0].copy()
material.name="发层｜背视补缝"
fill.data.materials[0]=material
tree=material.node_tree
alpha=tree.nodes.new("ShaderNodeMath")
alpha.operation="MULTIPLY"
alpha.label="转到背视时逐渐补齐刘海下方"
alpha.location=(100,-165)
source=next(n for n in tree.nodes if n.type=="TEX_IMAGE")
for link in tuple(source.outputs["Alpha"].links):
    socket=link.to_socket
    tree.links.remove(link)
    tree.links.new(alpha.outputs[0],socket)
tree.links.new(source.outputs["Alpha"],alpha.inputs[0])
# Keep the lower side-lock texture. Its original attachment tip is already
# present in the foreground hair and would otherwise double the silhouette.
coord = tree.nodes.new("ShaderNodeTexCoord")
split = tree.nodes.new("ShaderNodeSeparateXYZ")
trim = tree.nodes.new("ShaderNodeMapRange")
trim.interpolation_type="SMOOTHERSTEP"
trim.clamp=True
trim.inputs["From Min"].default_value=.455
trim.inputs["From Max"].default_value=.493
trim.inputs["To Min"].default_value=1.
trim.inputs["To Max"].default_value=0.
gate = tree.nodes.new("ShaderNodeMath")
gate.operation="MULTIPLY"
tree.links.new(coord.outputs["UV"],split.inputs[0])
tree.links.new(split.outputs["Y"],trim.inputs["Value"])
tree.links.new(source.outputs["Alpha"],gate.inputs[0])
tree.links.new(trim.outputs["Result"],gate.inputs[1])
tree.links.new(gate.outputs[0],alpha.inputs[0])
for f,v in ((1,0.),(88,0.),(130,.28),(161,1.),(228,1.)):
    alpha.inputs[1].default_value=v
    alpha.inputs[1].keyframe_insert(data_path="default_value",frame=f)
key_view(view,fill_bone,Vector((-1.85,.31,0.)),head_group)
def anim_layer_alpha(obj, name, keys):
    material = obj.data.materials[0].copy()
    material.name=name
    obj.data.materials[0]=material
    tree=material.node_tree
    source=next(n for n in tree.nodes if n.type=="TEX_IMAGE")
    alpha=tree.nodes.new("ShaderNodeMath")
    alpha.operation="MULTIPLY"
    alpha.label="脸部进入发层遮挡"
    alpha.location=(120,-170)
    for link in tuple(source.outputs["Alpha"].links):
        socket=link.to_socket
        tree.links.remove(link)
        tree.links.new(alpha.outputs[0],socket)
    tree.links.new(source.outputs["Alpha"],alpha.inputs[0])
    for f,val in keys:
        alpha.inputs[1].default_value=val
        alpha.inputs[1].keyframe_insert(data_path="default_value",frame=f)

face=objects["head_v032_face"]
inside=face.copy()
inside.data=face.data.copy()
inside.name="正背｜内收脸层"
inside["layer_id"]="head_v045_face_inside"
inside.location.z=.145
face.users_collection[0].objects.link(inside)
anim_layer_alpha(inside,"脸部｜后发下面",((1,0.),(88,0.),(125,1.),(228,1.)))
anim_layer_alpha(face,"脸部｜原侧角",((1,1.),(110,1.),(159,0.),(228,0.)))
# As the head moves, a painted underlay that previously sat behind it can
# project past the shoulder. Feather just that corner of the torso atlas.
torso=objects["torso"]
material=torso.data.materials[0].copy()
material.name="躯干｜背视肩线遮挡"
torso.data.materials[0]=material
tree=material.node_tree
source=next(n for n in tree.nodes if n.type=="TEX_IMAGE")
alpha_sockets=[link.to_socket for link in source.outputs["Alpha"].links]
coord=tree.nodes.new("ShaderNodeTexCoord")
split=tree.nodes.new("ShaderNodeSeparateXYZ")
tree.links.new(coord.outputs["UV"],split.inputs[0])

def smooth_range(input_node,low,high):
    ramp=tree.nodes.new("ShaderNodeMapRange")
    ramp.interpolation_type="SMOOTHERSTEP"
    ramp.inputs["From Min"].default_value=low
    ramp.inputs["From Max"].default_value=high
    tree.links.new(input_node,ramp.inputs["Value"])
    return ramp.outputs["Result"]

def formula(operation,a,b):
    node=tree.nodes.new("ShaderNodeMath")
    node.operation=operation
    for target,value in zip(node.inputs,(a,b)):
        if isinstance(value,(int,float)):
            target.default_value=value
        else:
            tree.links.new(value,target)
    return node.outputs[0]

tilt=formula("MULTIPLY",formula("SUBTRACT",split.outputs["X"],.6),.10)
upper= smooth_range(formula("ADD",split.outputs["Y"],tilt),.718,.726)
right= smooth_range(split.outputs["X"],.582,.613)
amount=tree.nodes.new("ShaderNodeValue")
amount.label="正背露出的原躯干贴图遮挡"
for f,val in ((1,0.),(101,0.),(151,.82),(180,1.),(228,1.)):
    amount.outputs[0].default_value=val
    amount.outputs[0].keyframe_insert(data_path="default_value",frame=f)
cut=formula("MULTIPLY",formula("MULTIPLY",upper,right),amount.outputs[0])
out_alpha=formula("MULTIPLY",source.outputs["Alpha"],formula("SUBTRACT",1.,cut))
for destination in alpha_sockets:
    tree.links.new(out_alpha,destination)
for curve in channels(view):
    if curve.group.name not in (*banks,head_group):
        continue
    for key in curve.keyframe_points:
        key.handle_left_type=key.handle_right_type="AUTO_CLAMPED"
    curve.update()
view.hide_set(True)

# The additional skinned movement follows the existing breathing rhythm.
# Restrict its influence to the upper scallop and the hidden rear overlap.
cloth_data=bpy.data.armatures.new("白衬左上褶蒙皮")
cloth=bpy.data.objects.new("白衬｜左上褶与后衬搭口",cloth_data)
view.users_collection[0].objects.link(cloth)
cloth.hide_render=True
cloth.display_type="WIRE"
start_bones(cloth)
rest=add_bone(cloth,"衬裙未加摆幅",7.00,6.73)
front=add_bone(cloth,"前白衬左上褶",7.09,6.82,.27)
back=add_bone(cloth,"后白衬搭口随动",6.92,6.51,.27)
bpy.ops.object.mode_set(mode="OBJECT")
assign(cloth,"白衬局部随动",(rest,front,back))
front_weights={1:.10,2:.16,3:.13,4:.06,17:.08,18:.30,19:.23,20:.11,21:.035,
               35:.78,36:.80,37:.42,38:.11,51:1.,52:1.,53:.53,54:.20}
rear_join_weights={0:1.,1:.92,2:.56,3:.52,4:.13,5:.11}
rear_weights={}
for i,v in enumerate(idle["skirt_lace_back"]):
    x=v.x*pixels
    y=s.render.resolution_y-v.y*pixels
    w=.32*ease(664,693,x)*(1.-ease(734,775,x))*ease(205,236,y)*(1.-ease(290,338,y))
    if w>.0001:
        rear_weights[i]=w
for role,n,weights in (("skirt_lace",front,front_weights),("skirt_lace_back_join",back,rear_join_weights),
                       ("skirt_lace_back",back,rear_weights)):
    obj=objects[role]
    moved=obj.vertex_groups.new(name=n)
    hinge=obj.vertex_groups.new(name=rest)
    for i in range(len(obj.data.vertices)):
        w=weights.get(i,0.)
        if w>0.:
            moved.add([i],w,"REPLACE")
        if w<1.:
            hinge.add([i],1.-w,"REPLACE")
    mod=obj.modifiers.new("白衬局部起伏蒙皮","ARMATURE")
    mod.object=cloth

cycle=((1,0.),(6,0.),(13,.11),(19,0.),(23,.09),(27,.51),(30,.88),
       (32,1.),(34,.68),(36,.18),(38,0.))
for name,amplitude in ((front,.147),(back,.191)):
    bone=cloth.pose.bones[name]
    for f,w in cycle:
        bone.location.y=w*amplitude
        bone.keyframe_insert(data_path="location", index=1,frame=f,group=name)
for curve in channels(cloth):
    for key in curve.keyframe_points:
        key.handle_left_type=key.handle_right_type="AUTO_CLAMPED"
    curve.modifiers.new("CYCLES")
    curve.update()
cloth.animation_data.action.name="待机｜左上白衬跟摆与搭接"
cloth.hide_set(True)
s["交付状态"]="第192帧进入正背位。头发整体随头，不做透视压缩。白衬局部骨骼跟随37帧待机。"
for obj in bpy.context.selected_objects:
    obj.select_set(False)
for obj in selected:
    if not obj.hide_get():
        obj.select_set(True)
bpy.context.view_layer.objects.active=active
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)
print("V045 saved",len(view.data.bones),len(cloth.data.bones))




