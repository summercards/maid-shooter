"""Place the new left and right textures on the existing pelvis UV surface."""
from pathlib import Path
import hashlib
import json
import bpy

root=Path(__file__).resolve().parent
src=root/"source"
m=json.loads((src/"layers.json").read_text("utf8"))
rows={r["id"]:r for r in m["layers"]}
scene=bpy.context.scene
assert scene.name.endswith("v010")
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
parts={o["layer_id"]:o for o in scene.objects if "layer_id" in o}
obj=parts["pelvis"]
mat=obj.active_material
nt=mat.node_tree
assert not nt.animation_data
old=next(n.image for n in nt.nodes if n.type=="TEX_IMAGE")
nt.nodes.clear()

def packed(name):
    r=rows[name]
    file=src/r["file"]
    assert hashlib.sha256(file.read_bytes()).hexdigest()==r["texture_sha256"]
    image=bpy.data.images.load(str(file),check_existing=False)
    image.alpha_mode="STRAIGHT"
    image.colorspace_settings.name="sRGB"
    image.pack()
    return image

def make(typ,name,pos):
    n=nt.nodes.new(typ)
    n.name=n.label=name
    n.location=pos
    return n
link=nt.links.new
a=make("ShaderNodeTexImage","左胯｜独立贴图",(-935,205))
b=make("ShaderNodeTexImage","右胯｜独立贴图",(-935,-235))
for node,name in ((a,"pelvis_left"),(b,"pelvis_right")):
    assert tuple(rows[name]["bbox"])==tuple(obj["source_bbox"])
    node.image=packed(name)
    node.interpolation="Linear"
    node.extension="CLIP"
v0=make("ShaderNodeValue","左胯显示",(-935,340))
v1=make("ShaderNodeValue","右胯显示",(-935,-100))
v0.outputs[0].default_value=v1.outputs[0].default_value=1.
def math(op,name,pos):
    n=make("ShaderNodeMath",name,pos)
    n.operation=op
    return n
al=math("MULTIPLY","左胯透明度",(-620,225))
ar=math("MULTIPLY","右胯透明度",(-620,-70))
for image,gain,n in ((a,v0,al),(b,v1,ar)):
    link(image.outputs["Alpha"],n.inputs[0])
    link(gain.outputs[0],n.inputs[1])
inverse=math("SUBTRACT","右胯剩余覆盖",(-415,-115))
inverse.inputs[0].default_value=1.
link(ar.outputs[0],inverse.inputs[1])
remaining=math("MULTIPLY","左胯可见覆盖",(-220,100))
link(al.outputs[0],remaining.inputs[0])
link(inverse.outputs[0],remaining.inputs[1])
union=math("ADD","合成透明度",(3,-60))
link(remaining.outputs[0],union.inputs[0])
link(ar.outputs[0],union.inputs[1])
weight=math("DIVIDE","右胯颜色比例",(1,135))
link(ar.outputs[0],weight.inputs[0])
link(union.outputs[0],weight.inputs[1])
rgb=make("ShaderNodeMixRGB","左右胯合成颜色",(206,280))
link(weight.outputs[0],rgb.inputs[0])
link(a.outputs["Color"],rgb.inputs[1])
link(b.outputs["Color"],rgb.inputs[2])
emission=make("ShaderNodeEmission","原画颜色",(430,210))
transparent=make("ShaderNodeBsdfTransparent","透明边缘",(430,-100))
mix=make("ShaderNodeMixShader","合成罩",(650,80))
output=make("ShaderNodeOutputMaterial","材质输出",(840,80))
link(rgb.outputs[0],emission.inputs[0])
link(union.outputs[0],mix.inputs[0])
link(transparent.outputs[0],mix.inputs[1])
link(emission.outputs[0],mix.inputs[2])
link(mix.outputs[0],output.inputs[0])
if old.users==0:bpy.data.images.remove(old)
obj["独立源图层"]="pelvis_left / pelvis_right"
obj["胯部说明"]="两侧贴图与显隐独立，使用原骨盆面片及 UV。对应大腿在裤口下保有覆盖。"
for name in ("leg_left","leg_right"):
    leg=parts[name]
    row=rows[name]
    assert tuple(leg["source_bbox"])==tuple(row["bbox"])
    nodes=leg.active_material.node_tree.nodes
    main=next(n for n in nodes if n.type=="TEX_IMAGE" and n.name!="抬摆时的大腿原色贴图")
    aux=nodes["抬摆时的大腿原色贴图"]
    for n,fn,key in ((main,row["file"],"texture_sha256"),(aux,row["v010_lift_alpha"],"v010_lift_alpha_sha256")):
        old=n.image
        p=src/fn
        assert hashlib.sha256(p.read_bytes()).hexdigest()==row[key]
        img=bpy.data.images.load(str(p),check_existing=False)
        assert tuple(img.size)==tuple(old.size)
        img.alpha_mode="STRAIGHT"
        img.colorspace_settings.name="sRGB"
        img.pack()
        n.image=img
        if old.users==0:bpy.data.images.remove(old)
scene["胯部来源"]="附带原画"
scene["胯部图层数"]=2
scene["内搭说明"]="左右两张固定独立贴图，共用原有骨盆蒙皮面片和深度。"
scene["layer_manifest_sha256"]=hashlib.sha256((src/"layers.json").read_bytes()).hexdigest()
scene.name="Live2D｜背面射击循环 v011"
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v011.blend"),compress=True)

