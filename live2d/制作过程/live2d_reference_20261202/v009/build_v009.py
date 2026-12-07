from pathlib import Path
import hashlib
import json
import bpy

root=Path(__file__).resolve().parent
scene=bpy.context.scene
assert scene.name=="Live2D｜背面射击循环 v008"
row=next(r for r in json.loads((root/"source/layers.json").read_text("utf8"))["layers"] if r["id"]=="pelvis")
hips,=[o for o in scene.objects if o.get("layer_id")=="pelvis"]
material=hips.active_material.node_tree
images=[n for n in material.nodes if n.type=="TEX_IMAGE"]
assert len(images)==2
atlas=material.nodes["抬摆时的大腿原色贴图"]
digest=hashlib.sha256(bytes(atlas.image.packed_file.data)).hexdigest()
assert digest==row["static_image_sha256"]
emission=next(n for n in material.nodes if n.type=="EMISSION")
opacity=next(n for n in material.nodes if n.type=="MIX_SHADER")
existing=set(material.nodes)
used={atlas,emission,opacity}
used.update(n for n in material.nodes if n.type in {"BSDF_TRANSPARENT","OUTPUT_MATERIAL"})
material.animation_data_clear()
unused_image=next(n.image for n in images if n!=atlas)
for n in existing-used:
    material.nodes.remove(n)
if unused_image.users==0:
    bpy.data.images.remove(unused_image)
atlas.name="Image 2｜固定内搭贴图"
atlas.label=atlas.name
atlas.location=(-520,75)
material.links.new(atlas.outputs["Color"],emission.inputs["Color"])
material.links.new(atlas.outputs["Alpha"],opacity.inputs[0])
hips.name=f'{row["order"]+1:02d}｜{row["name"]}'
assert not material.animation_data
scene["layer_manifest_sha256"]=hashlib.sha256((root/"source/layers.json").read_bytes()).hexdigest()
scene["Image 2 内搭贴图指纹"]=digest
if "抬摆内搭贴图指纹" in scene:
    del scene["抬摆内搭贴图指纹"]
scene["内搭说明"]="单张固定 Image 2 贴图与透明通道。随骨盆蒙皮与裙层遮挡显露。"
scene.name="Live2D｜背面射击循环 v009"
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/"live2d_reference_puppet_v009.blend"),compress=True)
