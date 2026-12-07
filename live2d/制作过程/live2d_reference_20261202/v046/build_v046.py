import bpy
from pathlib import Path
from mathutils import Vector

folder=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.endswith("（V045）") and s.frame_end==228
s.name="03｜镜头左移・正背裙摆（V046）"
roles={o.get("layer_id"):o for o in s.objects if o.type=="MESH" and not o.hide_render}
view=next(o for o in s.objects if o.type=="ARMATURE" and o.name.startswith("转视角"))
cloth=next(o for o in s.objects if o.type=="ARMATURE" and o.name.startswith("白衬｜"))
face=roles["head_v032_face"]
for k in ("head_v045_face_inside","head_v045_inner_lock"):
    duplicate=roles.pop(k)
    assert tuple(duplicate.users_scene)==(s,)
    bpy.data.objects.remove(duplicate,do_unlink=True)
face.vertex_groups.remove(face.vertex_groups["脸部内收"])
face.vertex_groups.new(name="头部整体位移").add(list(range(len(face.data.vertices))),1.,"REPLACE")
face_tree=face.data.materials[0].node_tree
source=next(n for n in face_tree.nodes if n.type=="TEX_IMAGE")
previous=next(n for n in face_tree.nodes if n.label=="脸部进入发层遮挡")
for socket in [l.to_socket for l in previous.outputs[0].links]:
    face_tree.links.new(source.outputs["Alpha"],socket)
previous.inputs[1].keyframe_delete(data_path="default_value",frame=1)
face_tree.nodes.remove(previous)
face_tree.animation_data_clear()
assert abs(face.location.z-.154)<.000001

# Put the torso behind both thighs before the silhouettes overlap.
# The existing UV and chest weights remain usable in the idle.
torso=roles["torso"]
for f,z in ((1,.048),(64,.048),(96,.015),(228,.015)):
    torso.location.z=z
    torso.keyframe_insert(data_path="location",index=2,frame=f,group="背视躯干在腿后")

def channels(owner):
    a=owner.animation_data
    return a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves

def smooth_keys(fc):
    for k in fc.keyframe_points:
        k.handle_left_type=k.handle_right_type="AUTO_CLAMPED"
    fc.update()

for fc in channels(torso):
    smooth_keys(fc)

# Complete the occlusion at the outside edge of the thigh. Feather the
# portion of the chest atlas that moves out of view with the shot.
tree=torso.data.materials[0].node_tree
mix=next(n for n in tree.nodes if n.type=="MIX_SHADER")
fac=mix.inputs[0]
transparency=fac.links[0].from_socket
coord=tree.nodes.new("ShaderNodeTexCoord")
coord.location=(-580,-440)
split=tree.nodes.new("ShaderNodeSeparateXYZ")
split.location=(-410,-440)
ramp=tree.nodes.new("ShaderNodeMapRange")
ramp.label="背视胸部贴图羽化"
ramp.interpolation_type="SMOOTHERSTEP"
ramp.inputs["From Min"].default_value=.653
ramp.inputs["From Max"].default_value=.675
ramp.location=(-230,-440)
blend=tree.nodes.new("ShaderNodeMixRGB")
blend.label="转到背视时由大腿挡住胸部外缘"
blend.inputs[1].default_value=(1.,1.,1.,1.)
blend.location=(0,-440)
mul=tree.nodes.new("ShaderNodeMath")
mul.operation="MULTIPLY"
mul.location=(200,-340)
tree.links.new(coord.outputs["UV"],split.inputs[0])
tree.links.new(split.outputs["Y"],ramp.inputs["Value"])
tree.links.new(ramp.outputs["Result"],blend.inputs[2])
tree.links.new(transparency,mul.inputs[0])
tree.links.new(blend.outputs[0],mul.inputs[1])
tree.links.new(mul.outputs[0],fac)
for f,t in ((1,0.),(108,0.),(143,.58),(178,1.),(228,1.)):
    blend.inputs[0].default_value=t
    blend.inputs[0].keyframe_insert(data_path="default_value",frame=f)
for fc in channels(tree):
    smooth_keys(fc)

# Use the final viewing coordinates to choose gentle, overlapping cloth
# weights. The same field registers the red cloth, lining and right trim.
s.frame_set(228)
dg=bpy.context.evaluated_depsgraph_get()
front_roles=("skirt_front","skirt_lace","skirt_edge")
back_roles=("skirt_back","skirt_lace_back")
points={k:[e.matrix_world@v.co for v in e.data.vertices]
        for k in (*front_roles,*back_roles) for e in (roles[k].evaluated_get(dg),)}
active=bpy.context.view_layer.objects.active
selected=tuple(bpy.context.selected_objects)
for o in selected:
    o.select_set(False)
cloth.hide_set(False)
cloth.select_set(True)
bpy.context.view_layer.objects.active=cloth
bpy.ops.object.mode_set(mode="EDIT")
data=cloth.data
def bone(name,x,y):
    b=data.edit_bones.new(name)
    b.head=(x,y,0.)
    b.tail=(x,y+.25,0.)
    return b.name
upper=bone("外裙上褶摆动",8.03,7.24)
right=bone("右侧裙边摆动",8.91,6.83)
flat=bone("后裙下缘找平",7.92,5.48)
bpy.ops.object.mode_set(mode="OBJECT")
group=data.collections.new("外裙均衡摆动与后裙下缘")
for name in (upper,right,flat):
    b=data.bones[name]
    for old in tuple(b.collections):
        old.unassign(b)
    group.assign(b)

def ease(a,b,v):
    t=min(1.,max(0.,(v-a)/(b-a)))
    return t*t*(3.-2.*t)

anchors="衬裙未加摆幅"
pinned=("前白衬左上褶","后白衬搭口随动")
for role, coords in points.items():
    ob=roles[role]
    groups=ob.vertex_groups
    existing=groups.get(anchors)
    active_names=pinned if existing else ()
    ids={groups[n].index for n in active_names if groups.get(n)}
    fixed=[sum(slot.weight for slot in v.groups if slot.group in ids) for v in ob.data.vertices]
    anchor=existing or groups.new(name=anchors)
    control={n:groups.new(name=n) for n in ((upper,right) if role in front_roles else (flat,))}
    for i,point in enumerate(coords):
        x=point.x
        y=941.-100.*point.y
        if role in front_roles:
            u=.86*ease(7.03,7.60,x)*(1.-ease(8.52,8.97,x))
            u*=ease(181.,220.,y)*(1.-.49*ease(245.,313.,y))
            r=.90*ease(8.16,8.92,x)*ease(189.,245.,y)*(1.-.22*ease(302.,362.,y))
            spring=1. if role=="skirt_front" else .79
            weights={upper:u*spring,right:r*spring}
        else:
            rows=(0.,.06,.42,1.)
            cols=(15 if role=="skirt_back" else 13)
            w=rows[i//cols]*ease(7.39,8.15,x)*(1.-.90*ease(8.50,9.20,x))
            weights={flat:w*(1. if role=="skirt_back" else .67)}
        gain=min(1.,1./max(1e-5,sum(weights.values()))) * (1.-fixed[i])
        for n,w in weights.items():
            if w>0.:
                control[n].add([i],w*gain,"REPLACE")
        rem=max(0.,1.-fixed[i]-sum(weights.values())*gain)
        if rem>1e-8:
            anchor.add([i],rem,"REPLACE")
        elif existing:
            anchor.remove([i])
    if not existing:
        m=ob.modifiers.new("外裙摆动与内侧下缘蒙皮","ARMATURE")
        m.object=cloth
cloth["绑定说明"]="前白衬左上褶与后接缝沿用 V045。补足红裙上褶和右侧的待机幅度，同时随镜头压平后下摆。"
cycles=(
    (upper,.110,-.018,((1,0.),(6,-.08),(13,.29),(20,.02),(25,.35),(29,.91),(31,1.),(34,.53),(37,.05),(38,0.))),
    (right,.109,.035,((1,0.),(7,-.13),(15,.16),(21,.06),(26,.41),(30,.78),(33,1.),(35,.62),(38,0.))),
)
for n,a,b,phases in cycles:
    for f,q in phases:
        p=cloth.pose.bones[n]
        p.location=(b*q,a*q,0.)
        p.keyframe_insert(data_path="location",frame=f,group=n)
for f,w in ((1,0.),(45,.025),(88,.19),(129,.56),(158,.86),(185,.995),(192,1.),(228,1.)):
    p=cloth.pose.bones[flat]
    p.location.y=-.276*w
    p.keyframe_insert(data_path="location",index=1,frame=f,group=flat)
for fc in channels(cloth):
    if fc.group.name in (upper,right):
        fc.modifiers.new("CYCLES")
        smooth_keys(fc)
    if fc.group.name==flat:
        smooth_keys(fc)

cloth.hide_set(True)
for ob in bpy.context.selected_objects:
    ob.select_set(False)
for ob in selected:
    if not ob.hide_get():
        ob.select_set(True)
if active and active.name in s.objects:
    bpy.context.view_layer.objects.active=active
s["交付状态"]="镜头第192帧到正背。脸部跟随整头，胸部在大腿后方，上缘和右裙继续待机，后下摆找平。"
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
target=folder.parents[2]/"live2d_reference_puppet_v046.blend"
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
print("V046 saved",len(data.bones))
