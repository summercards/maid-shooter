"""Reskin the four continuous skirt sheets with fixed-length fold chains."""
from pathlib import Path
from math import radians, sin, pi
import argparse
import hashlib
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--manifest",type=Path)
parser.add_argument("--draft",action="store_true")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
scene=bpy.context.scene
assert scene.name=="Live2D｜背面射击循环 v009"
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
objects={o["layer_id"]:o for o in scene.objects if "layer_id" in o}
fire=rig.animation_data.action
idle=scene["待机动作对象"]
high=scene["高抬动作对象"]
scene.frame_set(1)
curve_data=root/"fold_parameters.json"
settings={
    "skirt_front": {"tag":"red_near","group":"布料｜红前裙","x":[655,716,778,843,913],
                    "lift":[19,33,38,32,15],"side":[-7,-10,-7,-4,0],
                    "root_angle":[-15,-8,2,7,7],"tip_angle":[-12,-11,6,13,8]},
    "skirt_lace": {"tag":"lace_near","group":"布料｜浅前衬","x":[658,713,770,834,902],
                    "lift":[12,27,34,32,14],"side":[5,0,-6,-4,0],
                    "root_angle":[-10,-4,2,8,9],"tip_angle":[-13,-9,8,14,10]},
    "skirt_back": {"tag":"red_far","group":"布料｜红后裙","x":[655,727,809,896],
                    "lift":[13,18,18,12],"side":[-11,-6,0,2],
                    "root_angle":[-12,-4,2,6],"tip_angle":[-7,-6,8,9]},
    "skirt_lace_back": {"tag":"lace_far","group":"布料｜浅后衬","x":[668,730,800,885],
                    "lift":[6,14,16,11],"side":[-5,-5,-3,1],
                    "root_angle":[-7,-4,4,6],"tip_angle":[-9,-5,7,10]},
}
if curve_data.is_file():
    patch=json.loads(curve_data.read_text("utf8"))
    for n,values in patch.items():
        settings[n].update(values)

def smooth(value,lo,hi):
    t=min(1,max(0,(value-lo)/(hi-lo)))
    return t*t*(3-2*t)

def image_node(obj):
    return next(n for n in obj.active_material.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.name!="抬摆时的大腿原色贴图")

def replace(node,path):
    old=node.image
    path=Path(path)
    img=bpy.data.images.load(str(path),check_existing=False)
    assert tuple(img.size)==tuple(old.size), (path,tuple(img.size),tuple(old.size))
    img.alpha_mode="STRAIGHT"
    img.colorspace_settings.name="sRGB"
    img.name=path.stem
    img.pack()
    node.image=img
    if old.users==0:
        bpy.data.images.remove(old)

if args.manifest:
    manifest=json.loads(args.manifest.read_text("utf-8-sig"))
    rows={row["id"]:row for row in manifest["layers"]}
    for name,row in rows.items():
        tx=row.get("v010_texture")
        if not tx: continue
        obj=objects[name]
        assert tuple(obj["source_bbox"])==tuple(row["bbox"])
        replace(image_node(obj),args.manifest.parent/row["file"])
        obj.name=f'{row["order"]+1:02d}｜{row["name"]}' 
        if "v010_lift_alpha" in row:
            nt=obj.active_material.node_tree
            replace(nt.nodes["抬摆时的大腿原色贴图"],args.manifest.parent/row["v010_lift_alpha"])
            source=image_node(obj)
            emission=next(n for n in nt.nodes if n.type=="EMISSION")
            for node in list(nt.nodes):
                if node.type=="MIX_RGB":
                    nt.nodes.remove(node)
            nt.links.new(source.outputs["Color"],emission.inputs["Color"])
    scene["layer_manifest_sha256"]=hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if rows["skirt_lace"].get("model"):
        scene["前衬贴图模型"]=rows["skirt_lace"]["model"]
        scene["前衬贴图指纹"]=hashlib.sha256(
            (args.manifest.parent/rows["skirt_lace"]["file"]).read_bytes()).hexdigest()

    if rows["pelvis"].get("v010_texture"):
        scene["内搭说明"]="最早版本的原画内搭，单张固定 RGBA。"
        for key in ("Image 2 内搭模型","Image 2 内搭贴图指纹"):
            if key in scene: del scene[key]

def sheet_profile(obj):
    tex=image_node(obj).image
    w,h=tex.size
    values=np.zeros(4*w*h,dtype=np.float32)
    tex.pixels.foreach_get(values)
    pixels=values.reshape(h,w,4)[::-1,:,3]
    left,top,*_=obj["source_bbox"]
    result=[]
    for col in range(w):
        a=np.flatnonzero(pixels[:,col]>.32)
        if a.size>=3: result.append((left+col,top+a[0],top+a[-1]))
    return np.asarray(result)
profiles={layer:sheet_profile(objects[layer]) for layer in settings}

def profile(layer,x):
    p=profiles[layer]
    v=np.interp(np.arange(x-5,x+6,2),p[:,0],p[:,1])
    b=np.interp(np.arange(x-5,x+6,2),p[:,0],p[:,2])
    return np.median(v),np.median(b)

def point(x,y):
    return Vector((x*.01,(941-y)*.01,0))

bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bones={}
for layer,s in settings.items():
    items=[]
    for i,x in enumerate(s["x"]):
        y0,y1=profile(layer,x)
        spread=max(39,y1-y0)
        base_x=x+5 if i==0 else x-5 if i==len(s["x"])-1 else x
        tip_x=x-8 if i==0 else x+8 if i==len(s["x"])-1 else x+1
        first=f'cloth_{s["tag"]}_{i+1:02d}_fold'
        last=f'cloth_{s["tag"]}_{i+1:02d}_hem'
        a=rig.data.edit_bones.new(first)
        a.head=point(base_x,y0+.12*spread)
        a.tail=point(x,y0+.53*spread)
        a.parent=rig.data.edit_bones["pelvis"]
        b=rig.data.edit_bones.new(last)
        b.head=a.tail
        b.tail=point(tip_x,y0+.96*spread)
        b.parent=a
        b.use_connect=True
        a.use_deform=b.use_deform=True
        items.append((first,last))
    bones[layer]=items
bpy.ops.object.mode_set(mode="OBJECT")
for layer,items in bones.items():
    coll=rig.data.collections.new(settings[layer]["group"])
    for names in items:
        for name in names:
            coll.assign(rig.data.bones[name])
            rig.pose.bones[name].rotation_mode="XYZ"
            rig.pose.bones[name].lock_scale=(True,True,True)

def interpolate(a,b):
    return {name:.5*(a.get(name,0)+b.get(name,0)) for name in a.keys()|b.keys()}

def reskin(sheet,control):
    obj=objects[sheet]
    old=obj.data
    v=[ve.co.copy() for ve in old.vertices]
    gv={g.index:g.name for g in obj.vertex_groups}
    w=[{gv[g.group]:g.weight for g in ve.groups} for ve in old.vertices]
    contact=list(obj.get("right_contact_coefficients",[0.]*len(v)))
    midpoint={}
    tris=[]
    def mid(a,b):
        key=tuple(sorted((a,b)))
        if key not in midpoint:
            midpoint[key]=len(v)
            v.append((v[a]+v[b])*.5)
            w.append(interpolate(w[a],w[b]))
            contact.append(.5*(contact[a]+contact[b]))
        return midpoint[key]
    for f in old.polygons:
        a,b,c=f.vertices
        ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
        tris.extend(((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)))
    mesh=bpy.data.meshes.new(sheet+"｜连续褶面")
    mesh.from_pydata(v,[],tris)
    mesh.update()
    for material in old.materials:
        mesh.materials.append(material)
    uv=mesh.uv_layers.new(name="Source pixels")
    l,t,r,b=obj["source_bbox"]
    px,py=obj["source_pivot"]
    for lp in mesh.loops:
        co=v[lp.vertex_index]
        x,y=px+100*co.x,py-100*co.y
        uv.data[lp.index].uv=((x-l)/(r-l),1-(y-t)/(b-t))
    obj.data=mesh
    if old.users==0: bpy.data.meshes.remove(old)
    obj.vertex_groups.clear()
    assigned={}
    s=settings[control]
    centers=s["x"]
    for i,co in enumerate(v):
        x,y=px+co.x*100,py-co.y*100
        y0,y1=profile(control,x)
        # A shared baseline gives adjacent panels the same weight gradient.
        # The cutoff never follows individual pixel nicks of the lace contour.
        upper_y=211+.0028*(x-786)**2
        if control in {"skirt_back","skirt_lace_back"}: upper_y-=4
        d=min(1,max(0,(y-upper_y)/126))
        pin=smooth(contact[i],.07,.80)
        if control in {"skirt_front","skirt_lace"}:
            pin=max(pin,.68*smooth(x,864,947)*smooth(y,244,337))
        gap=w[i].get("skirt_gap_tab",0)
        keep_legacy=max(pin,.91*gap,.16)
        influence=(.44+.43*d)*(1-keep_legacy)
        if sheet=="skirt_edge":
            keep_legacy=max(keep_legacy,.42)
        if sheet=="skirt_edge": influence*=.72
        folded=smooth(d,.24,1.)
        total={name:q*keep_legacy for name,q in w[i].items()}
        total["pelvis"]=total.get("pelvis",0)+(1-influence-keep_legacy)
        h=max(0,min(len(centers)-2,int(np.searchsorted(centers,x))-1))
        blend=smooth(x,centers[h],centers[h+1])
        for col,amount in ((h,1-blend),(h+1,blend)):
            fold,hem=bones[control][col]
            total[fold]=influence*amount*(1-folded*.83)
            total[hem]=influence*amount*folded*.83
        total={n:ww for n,ww in total.items() if ww>1e-5}
        scale=sum(total.values())
        for n,ww in sorted(total.items()):
            if n not in assigned: assigned[n]=obj.vertex_groups.new(name=n)
            assigned[n].add([i],ww/scale,"REPLACE")
    if "right_contact_coefficients" in obj:
        obj["right_contact_coefficients"]=contact
    obj["褶骨分段"]=len(centers)
    obj["面片弯曲"]="骨盆挂接、主褶、下摆独立蒙皮。"
    obj.modifiers[0].use_deform_preserve_volume=True

for layer in settings: reskin(layer,layer)
reskin("skirt_edge","skirt_front")

timing={
    "skirt_front": (0,.08,.31,.73,1,.90,.66,.40,.16,-.06,-.045,0,0),
    "skirt_lace": (0,.02,.17,.54,.87,1,.90,.63,.34,.08,-.045,0,0),
    "skirt_back": (0,.085,.36,.82,1,.87,.59,.37,.14,-.085,-.02,0,0),
    "skirt_lace_back": (0,.02,.17,.52,.84,1,.94,.65,.31,.07,-.04,0,0),
}
def sample(values,frame):
    x=frame-1
    if not 0<x<12:return 0.
    i=int(x)
    t=x-i
    return values[i]*(1-t)+values[i+1]*t

def animate(action,frames,mode):
    rig.animation_data.action=action
    for layer,s in settings.items():
        for j,(lead,tip) in enumerate(bones[layer]):
            pb=rig.pose.bones[lead]
            hem=rig.pose.bones[tip]
            base=pb.bone.matrix_local.to_3x3().inverted()
            phase=j*.19
            for f in frames:
                if mode=="fire":
                    primary=sample(timing[layer],f-phase)
                    trailing=sample(timing[layer],f-phase-.46)
                    if f>=12:primary=trailing=0
                elif mode=="idle":
                    t=(f-1)/96
                    primary=.16*sin(2*pi*t+phase)*(sin(pi*t)**2)
                    trailing=.18*sin(2*pi*t+phase-.45)*(sin(pi*t)**2)
                else:
                    amounts={1:0,6:.12,11:.58,16:.99,21:1.15,25:1.10,32:.79,39:.37,45:.09,49:0}
                    primary=amounts[f]
                    trailing=primary*.86
                if layer=="skirt_lace" and mode=="lift":
                    primary*=.85
                    trailing*=.85
                if layer=="skirt_back":
                    scale=.84 if mode=="fire" else .72 if mode=="lift" else 1.
                    primary*=scale
                    trailing*=scale
                shift=(s["side"][j]*primary,s["lift"][j]*primary,0.)
                pb.location=base@Vector(shift)*.01
                pb.rotation_euler.z=radians(s["root_angle"][j]*primary*.56)
                hem.rotation_euler.z=radians(s["tip_angle"][j]*trailing*.65)
                pb.keyframe_insert(data_path="location",index=0,frame=f,group=lead)
                pb.keyframe_insert(data_path="location",index=1,frame=f,group=lead)
                pb.keyframe_insert(data_path="rotation_euler",index=2,frame=f,group=lead)
                hem.keyframe_insert(data_path="rotation_euler",index=2,frame=f,group=tip)
    for c in action.fcurves:
        if not c.data_path.startswith('pose.bones["cloth_'): continue
        for k in c.keyframe_points:
            k.handle_left_type=k.handle_right_type="AUTO_CLAMPED"

animate(fire,range(1,14),"fire")
animate(idle,range(1,98,8),"idle")
animate(high,(1,6,11,16,21,25,32,39,45,49),"lift")
rig.animation_data.action=fire
scene.name="Live2D｜背面射击循环 v010"
scene["裙摆说明"]="红裙与浅衬前后四层独立分段。每组由主褶与下摆两根骨骼带动，尖端相对主褶滞后。"
scene["褶骨数量"]=sum(len(chain)*2 for chain in bones.values())
scene["褶骨分组"]=json.dumps(bones,ensure_ascii=False)
scene.frame_set(1)
out=root/("draft_v010.blend" if args.draft else "live2d_reference_puppet_v010.blend")
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print(json.dumps({"bones":len(rig.data.bones),"new_fold_bones":scene["褶骨数量"],
                  "triangles":{n:len(objects[n].data.polygons) for n in settings}}))
