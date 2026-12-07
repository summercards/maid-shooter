"""Update the keyed cloth crest and breast follow-through on the current rig."""
from pathlib import Path
from math import radians
import hashlib
import json
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parent
m=root/"source/layers.json"
data=json.loads(m.read_text("utf8"))
rows={entry["id"]:entry for entry in data["layers"]}
s=bpy.context.scene
assert s.name.endswith("v012")
parts={o["layer_id"]:o for o in s.objects if "layer_id" in o}
rig,=[o for o in s.objects if o.type=="ARMATURE"]
assert rig.animation_data.action.name==s["开枪动作"]
fire=rig.animation_data.action
assert s.frame_end==12 and len(rig.data.bones)==83 and len(parts)==27
for ident,row in rows.items():
    if not row.get("v013_texture"):continue
    ob=parts[ident]
    nodes=ob.active_material.node_tree.nodes
    alt=nodes.get("抬摆时的大腿原色贴图")
    base=next(a for a in nodes if a.type=="TEX_IMAGE" and a!=alt)
    layers=[(base,row["file"],row["texture_sha256"])]
    if alt:
        layers.append((alt,row["v010_lift_alpha"],row["v010_lift_alpha_sha256"]))
    for node,name,digest in layers:
        source=m.parent/name
        assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
        image=bpy.data.images.load(str(source),check_existing=False)
        previous=node.image
        assert tuple(image.size)==tuple(previous.size)
        image.alpha_mode="STRAIGHT"
        image.colorspace_settings.name="sRGB"
        image.pack()
        node.image=image
        if previous.users==0:bpy.data.images.remove(previous)

crest=(0,0,0,.16,.52,1.00,.78,.42,.17,0,0,0,0)
shift_sequences={
    "red_near":(4.0,9.0,10.0,7.0,1.4),
    "lace_near":(3.5,7.5,8.5,5.8,1.0),
    "red_far":(2.0,3.6,4.2,1.8),
    "lace_far":(1.2,2.8,3.4,1.4),
}
controls={}
for label,steps in shift_sequences.items():
    for ind,height in enumerate(steps,1):
        name=f"cloth_{label}_{ind:02d}_fold"
        controls[name]=height
before={}
for f in range(1,14):
    s.frame_set(f)
    before[f]={name:rig.pose.bones[name].location.copy() for name in controls}
for f in range(1,14):
    s.frame_set(f)
    weight=crest[f-1]
    for name,height in controls.items():
        pb=rig.pose.bones[name]
        inv=pb.bone.matrix_local.to_3x3().inverted()
        pb.location=before[f][name]+inv@Vector((0,.014*height*weight,0))
        for axis in (0,1):
            pb.keyframe_insert(data_path="location",index=axis,frame=f,group=name)

b=rig.pose.bones["bust"]
inv=b.bone.matrix_local.to_3x3().inverted()
pitch=(0.,-.4,-2.4,-4.9,-4.5,-1.4,3.7,5.5,3.8,.9,-.35,0.,0.)
wave=(0.,-.95,-3.35,-6.6,-6.2,-1.9,4.3,8.2,6.05,2.15,-.32,0,0)
sway=(0.,.5,1.15,1.65,1.35,.22,-1.12,-2.46,-1.74,-.48,.14,0,0)
for f,(x,y,z) in enumerate(zip(sway,wave,pitch),1):
    s.frame_set(f)
    b.location=inv@Vector((x*.01,y*.01,0))
    for axis in (0,1):
        b.keyframe_insert(data_path="location",index=axis,frame=f,group=b.name)
    b.rotation_euler.z=radians(z)
    b.keyframe_insert(data_path="rotation_euler",index=2,frame=f,group=b.name)
for curve in fire.fcurves:
    if curve.data_path.startswith('pose.bones["bust"]') or any(curve.data_path.startswith('pose.bones["'+bone+'"]') for bone in controls):
        for key in curve.keyframe_points:
            key.handle_left_type=key.handle_right_type="AUTO_CLAMPED"
s["裙摆说明"]="第 6 帧主褶增加提摆，右侧连续修边。外裙与浅衬仍为前后四层。"
s["前衬贴图指纹"]=rows["skirt_lace"]["texture_sha256"]
s["前衬贴图模型"]="gpt-image-2"
s["重绘裙装图层"]="skirt_front, skirt_back, skirt_lace, skirt_lace_back"
s["layer_manifest_sha256"]=hashlib.sha256(m.read_bytes()).hexdigest()
s.name="Live2D｜背面射击循环 v013"
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v013.blend"),compress=True)
