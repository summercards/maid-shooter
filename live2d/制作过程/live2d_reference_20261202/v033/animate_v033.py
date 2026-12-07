import bpy
import json
from math import radians
from pathlib import Path
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
root=out.parents[2]
target=root/"live2d_reference_puppet_v033.blend"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v032.blend"
assert not target.exists(), target
scene=bpy.context.scene
camera=scene.camera
rig=next(o for o in scene.objects if o.type=="ARMATURE")
scene.frame_set(1)
bpy.context.view_layer.update()
width,height=scene.render.resolution_x,scene.render.resolution_y

def screen(world):
    p=world_to_camera_view(scene,camera,world)
    return Vector((p.x*width,(1-p.y)*height))

world_origin=screen(Vector((0,0,0)))
dx=screen(Vector((1,0,0)))-world_origin
dy=screen(Vector((0,1,0)))-world_origin
inverse_xy=Matrix((dx,dy)).transposed().inverted()
rig_inverse=rig.matrix_world.inverted()

def pixel_to_bone(x,y):
    local=inverse_xy@(Vector((x,y))-world_origin)
    return rig_inverse@Vector((local.x,local.y,0))

# The new joints carry only the swing. The parent curves from V032 still
# move the cap, bow knot, and the rest of the head with the recoil.
bones=[
    ("hair_fringe_bend","hair_front",(1119,122),(1137,172),"刘海｜中段",
        [0,.65,2.8,5.8,4.6,1.35,-2.6,-3.65,-1.55,.45,.27,0,0]),
    ("hair_fringe_tips","hair_fringe_bend",(1139,171),(1140,207),"刘海｜发尾",
        [0,.2,1.1,4.45,6.4,3.25,-.85,-4.5,-3,-.35,.6,0,0]),
    ("hair_side_bend","hair_front",(1100,135),(1085,184),"耳侧发束｜中段",
        [0,.12,.8,2.75,4.65,4.25,1.55,-1.7,-2.9,-1.35,.28,0,0]),
    ("hair_side_tips","hair_side_bend",(1085,180),(1069,224),"耳侧发束｜发尾",
        [0,0,.1,1.1,3.8,5.2,3.25,-1.1,-4.05,-2.65,.1,0,0]),
    ("hair_bow_loop_L","hair_bow",(1001,123),(974,120),"蝴蝶结｜左结耳",
        [0,-.45,-2.2,-3.75,-2.45,.6,2.3,1.65,-.18,-.48,-.14,0,0]),
    ("hair_bow_loop_R","hair_bow",(1001,123),(1036,148),"蝴蝶结｜右结耳",
        [0,.4,1.45,3.55,3.2,.8,-1.9,-2.7,-.95,.45,.24,0,0]),
    ("hair_bow_tail_L","hair_bow",(995,128),(976,176),"蝴蝶结｜左垂带",
        [0,-.1,-.9,-3.45,-5.6,-5.2,-1.85,2.2,3.6,1.5,-.25,0,0]),
    ("hair_bow_tail_R","hair_bow",(1003,131),(993,199),"蝴蝶结｜右垂带",
        [0,0,-.45,-2.2,-4.65,-6.2,-4,1.15,4.1,2.45,-.15,0,0]),
]
old_select=[o for o in bpy.context.selected_objects]
old_active=bpy.context.view_layer.objects.active
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for name,parent,head,tail,*_ in bones:
    bone=rig.data.edit_bones.new(name)
    bone.head=pixel_to_bone(*head)
    bone.tail=pixel_to_bone(*tail)
    bone.parent=rig.data.edit_bones[parent]
    bone.align_roll(Vector((0,0,1)))
    bone.use_connect=False
    bone.use_deform=True
bpy.ops.object.mode_set(mode="OBJECT")
control_collection=rig.data.collections.new("V033｜刘海、耳侧发束、蝴蝶结")
for name,*_ in bones:
    bone=rig.data.bones[name]
    for bc in tuple(bone.collections):
        bc.unassign(bone)
    control_collection.assign(bone)
    bone.color.palette=("THEME04" if name.startswith("hair_fringe") else
                        "THEME03" if name.startswith("hair_side") else "THEME02")
    assert (bone.matrix_local.to_3x3()@Vector((0,0,1))).z>.9999

def ease(x0,x1,value):
    t=min(1,max(0,(value-x0)/(x1-x0)))
    return t*t*(3-2*t)

def distribution(role,x,y):
    if role=="fringe":
        base=ease(119,177,y)*.96
        distal=ease(158,205,y)*.95*ease(1106,1138,x)
        return "hair_front",{"hair_fringe_bend":base*(1-distal),"hair_fringe_tips":base*distal},.31
    if role=="side":
        base=ease(141,201,y)*.97
        distal=ease(177,225,y)*.96
        return "hair_front",{"hair_side_bend":base*(1-distal),"hair_side_tips":base*distal},.24
    distance=((x-1001)**2+(y-123)**2)**.5
    mobile=ease(12,37,distance)*.96
    tail=ease(138,163,y)*(1-ease(1010,1022,x))
    right_loop=ease(997,1016,x)
    right_tail=ease(982,995,x)
    blends={"hair_bow_loop_L":mobile*(1-tail)*(1-right_loop),
            "hair_bow_loop_R":mobile*(1-tail)*right_loop,
            "hair_bow_tail_L":mobile*tail*(1-right_tail),
            "hair_bow_tail_R":mobile*tail*right_tail}
    return "hair_bow",blends,.17

for role in ("fringe","side","bow"):
    obj=next(o for o in scene.objects if o.get("layer_id")==f"head_v032_{role}")
    for vertex in obj.data.vertices:
        x,y=screen(obj.matrix_world@vertex.co)
        previous={obj.vertex_groups[g.group].name:g.weight for g in vertex.groups}
        parent,shapes,head_flex=distribution(role,x,y)
        available=previous.get(parent,0)+head_flex*previous.get("head",0)
        portion=sum(shapes.values())
        result=previous.copy()
        result["head"]=previous.get("head",0)*(1-head_flex*portion)
        result[parent]=previous.get(parent,0)*(1-portion)
        result.update({name:available*fraction for name,fraction in shapes.items()})
        for name,weight in result.items():
            group=obj.vertex_groups.get(name)
            if weight>1e-6:
                group=group or obj.vertex_groups.new(name=name)
                group.add([vertex.index],weight,"REPLACE")
            elif name in previous and group is not None:
                group.remove([vertex.index])
        assert abs(sum(g.weight for g in vertex.groups)-1)<1e-5,(role,vertex.index)

animation=rig.animation_data
action=animation.action
assert action
for name,parent,head,tail,label,values in bones:
    pb=rig.pose.bones[name]
    pb.rotation_mode="XYZ"
    for frame,degrees in enumerate(values,1):
        pb.rotation_euler.z=radians(degrees*(.83 if name.startswith("hair_bow_") else 1.))
        pb.keyframe_insert(data_path="rotation_euler",index=2,frame=frame,group=label)
    pb.rotation_euler.z=0
bag=action.layers[0].strips[0].channelbag(animation.action_slot)
for name,*_ in bones:
    p=rig.pose.bones[name].path_from_id("rotation_euler")
    fc=bag.fcurves.find(p,index=2)
    assert fc is not None
    for key in fc.keyframe_points:
        key.interpolation="BEZIER"
        key.handle_left_type="AUTO_CLAMPED"
        key.handle_right_type="AUTO_CLAMPED"
    fc.update()
for obj in bpy.context.selected_objects:
    obj.select_set(False)
for obj in old_select:
    obj.select_set(True)
bpy.context.view_layer.objects.active=old_active
# Use the V032 atlas layout. Only rear-hair color under the ribbon is repaired.
atlas=bpy.data.images.load(str(out/"live2d_head_atlas_v033.png"))
old_atlas=bpy.data.images["live2d_head_atlas_v032.png"]
atlas.colorspace_settings.name=old_atlas.colorspace_settings.name
atlas.alpha_mode=old_atlas.alpha_mode
atlas.pack()
atlas.filepath="//制作过程/live2d_reference_20261202/v033/live2d_head_atlas_v033.png"
atlas.packed_files[0].filepath=atlas.filepath
for mat in bpy.data.materials:
    if mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type=="TEX_IMAGE" and node.image==old_atlas:
                node.image=atlas
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=="IMAGE_EDITOR" and a.spaces.active.image==old_atlas:
            a.spaces.active.image=atlas
old_atlas.use_fake_user=True
action.name="背面射击｜V033 发饰随动循环"
scene.name="Live2D｜背面射击循环 v033"
scene.frame_set(1)
bpy.context.view_layer.update()
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)=={"FINISHED"}
print(json.dumps({"fps":scene.render.fps/scene.render.fps_base,"frames":list(scene.frame_preview_range if hasattr(scene,"frame_preview_range") else (scene.frame_start,scene.frame_end)),"new_bones":len(bones),"action_channels":len(bag.fcurves)},ensure_ascii=True))
