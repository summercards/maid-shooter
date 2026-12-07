from pathlib import Path
import bpy, json, math
from mathutils import Vector
root=Path(__file__).resolve().parent
fit=json.loads((root/"motion_fit_v020.json").read_text("utf8"))
s=bpy.context.scene
assert s.name.endswith("v019")
rig,=[o for o in s.objects if o.type=="ARMATURE"]
skel=rig.animation_data.action
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
assert abs(parts["skirt_front"].location.z-.204)<=1e-6
frames=list(range(1,14))
peaks={
 "red_near":{4:.11,5:.55,6:1.,7:.63,8:.20},
 "lace_near":{4:.08,5:.49,6:1.,7:.71,8:.23},
 "red_far":{4:.15,5:.63,6:1.,7:.56,8:.17},
 "lace_far":{4:.11,5:.56,6:1.,7:.61,8:.21},
}
controls={}
for row in fit["channels"]:
    bone=row["bone"]
    k=(bone,row["path"])
    for i,a in enumerate(row["unit"]) if row["path"]=="location" else [(row["index"],row["unit"])]:
        if abs(a)>1e-7:
            controls.setdefault(k,{}).setdefault(i,0.)
            controls[k][i]+=float(a)*row["amount"]
base={}
for f in frames:
    s.frame_set(f)
    base[f]={k:tuple(getattr(rig.pose.bones[k[0]],k[1])) for k in controls}

strength=float(fit.get("key_strength",1.0))
for (bone,path),updates in controls.items():
    item=rig.pose.bones[bone]
    family="_".join(bone.split("_")[1:3])
    for i,amount in updates.items():
        if abs(amount)<1e-6:
            continue
        literal=item.path_from_id(path)
        curve=skel.fcurves.find(literal,index=i)
        if curve is None:
            # Independent scale channels have explicit endpoints and reset.
            curve=skel.fcurves.new(literal,index=i,action_group=bone)
            for f in (1,3,9,12,13):
                p=curve.keyframe_points.insert(f,base[f][(bone,path)][i],options={"FAST"})
                p.interpolation="BEZIER"
                p.handle_left_type=p.handle_right_type="AUTO_CLAMPED"
        for f,m in sorted(peaks[family].items()):
            result=base[f][(bone,path)][i]+m*amount*strength
            point=next((q for q in curve.keyframe_points if abs(q.co.x-f)<1e-6),None)
            if point is None:
                point=curve.keyframe_points.insert(f,result,options={"FAST"})
            else:
                point.co.y=result
            point.interpolation="BEZIER"
            point.handle_left_type=point.handle_right_type="AUTO_CLAMPED"
        curve.update()

s.name="Live2D｜背面射击循环 v020"
s["裙摆峰值帧"]=6
s["裙摆峰值驱动"]="裙骨平移、摆角与小幅长度变化"
s["正面外裙 Z"]=parts["skirt_front"].location.z
rig.show_in_front=True
rig.data.display_type="STICK"
# Keep the working view on garment controls. Other bone collections stay accessible.
for c in rig.data.collections:
    c.is_visible=c.name.startswith(("裙摆","布料"))
for b in rig.data.bones:
    if b.name.startswith("cloth_"):
        b.hide=False
        b.hide_select=False
    b.select=False
rig.hide_set(False)
rig.hide_viewport=False
for o in s.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
if bpy.context.mode!="POSE":
    bpy.ops.object.mode_set(mode="POSE")
for window in bpy.context.window_manager.windows:
    for a in window.screen.areas:
        if a.type=="VIEW_3D":
            ov=a.spaces.active.overlay
            ov.show_overlays=True
            ov.show_bones=True
            ov.show_floor=False
            ov.show_axis_x=False
            ov.show_axis_y=False
s.frame_set(6)
for m in s.timeline_markers:
    if m.frame==6:
        m.name="裙摆峰值｜参考姿势"
name=root/"live2d_reference_puppet_v020.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(name),compress=True,relative_remap=False)

stage=root/"peak_candidate"
stage.mkdir(exist_ok=True)
def shot(f,n):
    s.frame_set(f)
    s.render.filepath=str(stage/(n+".png"))
    bpy.ops.render.render(write_still=True)
for f in (1,4,5,6,7,8,12,13):
    shot(f,f"frame_{f:02}")
old={o.name:o.hide_render for o in parts.values()}
keys=("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_edge","pelvis")
for k in keys:
    for o in parts.values():
        o.hide_render=o!=parts[k]
    shot(6,k+"_06")
for o in parts.values():
    o.hide_render=old[o.name]
for k in keys[:4]:
    parts[k].hide_render=True
    shot(6,"without_"+k+"_06")
    parts[k].hide_render=False
print(json.dumps({"saved":name.name,"frame":s.frame_current,"channel_slots":sum(map(len,controls.values()))},ensure_ascii=True))

