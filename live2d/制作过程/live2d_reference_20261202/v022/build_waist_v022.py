from pathlib import Path
import bpy,json,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
base=json.loads((root/"action_v021.json").read_text("utf8"))
raw=json.loads((root/"v021_live_pose.json").read_text("utf8"))
assert abs(raw["frame"]-6)<1e-5
s=bpy.context.scene
r,=[o for o in s.objects if o.type=="ARMATURE"]
a=r.animation_data.action
assert raw["active"]==a.name==base["active"]
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
adjustments={}
for name,b in raw["bones"].items():
    intended=base["poses"]["6"][name]
    attrs={"loc":"location","scale":"scale","quat":"rotation_quaternion"}
    if b["mode"] not in ("QUATERNION","AXIS_ANGLE"):
        del attrs["quat"]
        attrs["rot"]="rotation_euler"
    for field,route in attrs.items():
        for index,(live,keyed) in enumerate(zip(b[field],intended[field])):
            if abs(live-keyed)>1.e-6:
                adjustments[name,field,route,index]=(float(live),float(live-keyed))
assert len(adjustments)>10 and all(k[0].startswith("cloth_") for k in adjustments),adjustments
profile={
    "red_near": {2:.00,3:.06,4:.27,5:.69,6:1.,7:.72,8:.36,9:.13,10:.025,11:0.},
    "lace_near":{2:.00,3:.04,4:.20,5:.61,6:1.,7:.80,8:.44,9:.19,10:.045,11:0.},
    "red_far":  {2:.00,3:.09,4:.36,5:.78,6:1.,7:.62,8:.29,9:.10,10:.02,11:0.},
    "lace_far": {2:.00,3:.05,4:.24,5:.64,6:1.,7:.72,8:.35,9:.13,10:.025,11:0.},
}
def points(curve):
    return {round(p.co.x,6): p for p in curve.keyframe_points}

for (bone,field,name,i),(live,diff) in adjustments.items():
    family="_".join(bone.split("_")[1:3])
    path=r.pose.bones[bone].path_from_id(name)
    curve=a.fcurves.find(path,index=i)
    if curve is None:
        curve=a.fcurves.new(path,index=i,action_group=bone)
        for f in (1,2,11,12,13):
            q=curve.keyframe_points.insert(f,base["poses"][str(f)][bone][field][i],options={"FAST"})
            q.interpolation="BEZIER"
            q.handle_left_type=q.handle_right_type="AUTO_CLAMPED"
    prior=points(curve)
    for f,w in profile[family].items():
        if w<=0: continue
        authored=base["poses"][str(f)][bone][field][i]
        final=live if f==6 else authored+w*diff
        q=prior.get(f)
        if q is None:
            q=curve.keyframe_points.insert(f,final,options={"FAST"})
        else:
            q.co.y=final
        q.interpolation="BEZIER"
        q.handle_left_type=q.handle_right_type="AUTO_CLAMPED"
    curve.update()
s.frame_set(6)
for (bone,field,route,i),(live,_) in adjustments.items():
    actual=getattr(r.pose.bones[bone],route)[i]
    assert abs(actual-live)<1.e-6,(bone,route,i,actual,live)

stage=root/"renders_v022"
stage.mkdir(exist_ok=True)
def shot(f,key):
    s.frame_set(f)
    s.render.filepath=str(stage/(key+".png"))
    bpy.ops.render.render(write_still=True)
shot(6,"v021_authored_06")
# Export a native checkpoint of the user pose before rebinding the attachments.
bpy.ops.wm.save_as_mainfile(filepath=str(root/"v021_pose_keyed_reference.blend"),copy=True,compress=True,relative_remap=False)

def smooth(x,u,v):
    t=min(1.,max(0.,(x-u)/(v-u)))
    return t*t*(3.-2.*t)
def screen(o,co):
    p=world_to_camera_view(s,s.camera,o.matrix_world@co)
    return (p.x*s.render.resolution_x,(1.-p.y)*s.render.resolution_y)

def anchor(o,v,strength):
    # Blend non-pelvis motion back into the body attachment without changing UV or vertices.
    if strength<=1e-6:
        return False
    root_group=o.vertex_groups.get("pelvis")
    if root_group is None:
        root_group=o.vertex_groups.new(name="pelvis")
    prior=[(q.group,q.weight) for q in v.groups]
    root_weight=next((w for g,w in prior if g==root_group.index),0.)
    dest=1.-(1.-root_weight)*(1.-strength)
    if abs(dest-root_weight)<=1.e-6:
        return False
    for i,w in prior:
        if i==root_group.index:
            continue
        remain=w*(1.-strength)
        group=o.vertex_groups[i]
        if remain<=1e-7:
            group.remove([v.index])
        else:
            group.add([v.index],remain,"REPLACE")
    root_group.add([v.index],dest,"REPLACE")
    return True

s.frame_set(1)
changed={}
pinned={}
for key in ("skirt_front","skirt_lace","skirt_back","skirt_lace_back"):
    obj=parts[key]
    assert len(obj.data.vertices)%4==0
    width=len(obj.data.vertices)//4
    changed[key]=[]
    pinned[key]=[]
    for vt in obj.data.vertices:
        row=vt.index//width
        if row>=2:continue
        x,y=screen(obj,vt.co)
        belt_span=smooth(x,642,710)*(1.-smooth(x,903,961))
        if row==0:
            strength=.24+.76*belt_span
        else:
            strength=.08+.38*belt_span
        if anchor(obj,vt,strength):
            changed[key].append(vt.index)
        pelvis=obj.vertex_groups["pelvis"]
        for w in vt.groups:
            if w.group==pelvis.index and w.weight>=.999998:
                pinned[key].append(vt.index)
    assert len(pinned[key])>=5,(key,pinned[key])
    obj["裙腰挂点"]="顶行靠近腰口的权重归胯部，向下一行过渡"

trim=parts["skirt_edge"]
changed["skirt_edge"]=[]
pinned["skirt_edge"]=[]
for v in trim.data.vertices:
    x,y=screen(trim,v.co)
    strength=1.-smooth(y,222,275)
    if anchor(trim,v,strength):
        changed["skirt_edge"].append(v.index)
    if strength>.999999:pinned["skirt_edge"].append(v.index)
trim["滚边跟随"]="上端随胯部，滚边下端沿用裙骨"

assert r.data.bones["skirt_bow"].parent.name=="pelvis"
bow=parts["skirt_bow"]
changed["skirt_bow"]=[]
pinned["skirt_bow"]=[]
for v in bow.data.vertices:
    x,y=screen(bow,v.co)
    core=smooth(x,786,820)*smooth(y,162,182)
    right=1.-.39*smooth(y,218,248)
    # The knot and lobes are carried by the pelvis. Narrow projecting tails retain some independent movement.
    weight=core*right
    if anchor(bow,v,weight):
        changed["skirt_bow"].append(v.index)
    if weight>.999999:
        pinned["skirt_bow"].append(v.index)
assert len(pinned["skirt_bow"])>=4
bow["蝴蝶结跟随"]="结心与结翼随胯部，远端飘带保留骨骼余摆"
s["裙腰跟随骨骼"]="pelvis"
s["峰值来源"]="v021 视口手调第 6 帧"
s["中间帧"]="原动作上补齐各裙层的抬起、滞后与回落"
s.name="Live2D｜背面射击循环 v022"
s.frame_set(6)
r.show_in_front=True
r.data.display_type="STICK"
for w in bpy.context.window_manager.windows:
    for area in w.screen.areas:
        if area.type!="VIEW_3D":continue
        view=area.spaces.active
        view.overlay.show_overlays=True
        view.overlay.show_bones=True
        view.overlay.show_relationship_lines=False
        view.shading.type="MATERIAL"
        view.region_3d.view_perspective="CAMERA"
if bpy.context.mode!="POSE":
    bpy.context.view_layer.objects.active=r
    r.select_set(True)
    bpy.ops.object.mode_set(mode="POSE")
for b in r.data.bones:
    b.select=b.name=="cloth_red_near_04_fold"
r.data.bones.active=r.data.bones["cloth_red_near_04_fold"]
tex,=set(n.image for m in parts["skirt_front"].data.materials for n in m.node_tree.nodes if n.type=="TEX_IMAGE")
tex.filepath="//live2d_reference_atlas_v018.png"
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v022.blend"),compress=True,relative_remap=False)
for f in range(1,14):
    shot(f,f"frame_{f:02}")
visible={o.name:o.hide_render for o in parts.values()}
for key in ("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_bow"):
    for o in parts.values():o.hide_render=o!=parts[key]
    for f in (1,6,8): shot(f,key+f"_{f:02}")
for o in parts.values():o.hide_render=visible[o.name]
(root/"v022_edit_receipt.json").write_text(json.dumps(
    {"user_pose_channels":[{"bone":k[0],"channel":k[2],"axis":k[3],"key_at_6":pair[0],"manual_delta":pair[1]} for k,pair in adjustments.items()],
     "number_of_user_channels":len(adjustments),"intermediate_keyframes":list(range(3,11)),
     "changed_weights":changed,"fully_attached_vertices":pinned},ensure_ascii=False,indent=2),"utf8")
print(json.dumps({"keyed_user_channels":len(adjustments),"weights":{t:len(q) for t,q in changed.items()},"pins":{k:len(q) for k,q in pinned.items()}}))

