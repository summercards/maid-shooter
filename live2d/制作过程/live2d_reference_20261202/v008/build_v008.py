"""Revise the folded left skirt volume without editing any animation channel."""
from pathlib import Path
import argparse
import hashlib
import json
import sys

import bpy
from mathutils import Vector

root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--manifest",type=Path)
parser.add_argument("--topology",type=Path)
parser.add_argument("--lift-image",type=Path)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
scene=bpy.context.scene
assert scene.name=="Live2D｜背面射击循环 v007"
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
parts={o["layer_id"]:o for o in scene.objects if "layer_id" in o}
assert (scene.frame_start,scene.frame_end)==(1,12)
scene.frame_set(1)

def smooth(value,low,high):
    t=max(0,min(1,(value-low)/(high-low)))
    return t*t*(3-2*t)

def make_lining(row,topology):
    old=parts["skirt_lace_back"]
    where=old.users_collection[0]
    space={}
    base=root.parent/"v006/build_high_v006.py"
    prefix=base.read_text("utf8").split('source = json.loads',maxsplit=1)[0]
    exec(compile(prefix,str(base),"exec"),space)
    space["MANIFEST"]=args.manifest
    space["WARNING_IDS"]=set()
    space["add_lift_shape"]=lambda *unused: None

    def skin(_layer,x,y):
        tip=smooth(y,238,337)
        left=(1-smooth(x,746,810))*tip
        right=smooth(x,821,884)*tip
        center=(1-left-right)*smooth(y,218,265)
        return (("petticoat_back_l",left),("petticoat_back_r",right),
                ("petticoat_back",center),("pelvis",1-left-right-center))

    space["skin"]=skin
    name=old.name
    z=old.location.z
    src=list(old["source_pivot"])
    bpy.data.objects.remove(old,do_unlink=True)
    obj=space["make_piece"](row,where,rig,941,z,topology)
    parts["skirt_lace_back"]=obj
    obj.name=name
    assert list(obj["source_pivot"])==list(src)

def replace_texture(obj,path,socket):
    nodes=obj.active_material.node_tree.nodes
    target=next(n for n in nodes if n.type=="TEX_IMAGE" and n.name!= "抬摆时的大腿原色贴图") if socket=="base" else nodes.get("抬摆时的大腿原色贴图")
    assert target and target.image, (obj.name,socket)
    old=target.image
    image=bpy.data.images.load(str(path),check_existing=False)
    assert tuple(image.size)==tuple(old.size),(obj.name,tuple(image.size),tuple(old.size))
    image.name=f'{obj["layer_id"]}｜v008 {socket}'
    image.alpha_mode="STRAIGHT"
    image.colorspace_settings.name="sRGB"
    image.pack()
    target.image=image
    if old.users==0:
        bpy.data.images.remove(old)

new_lining=False
if args.manifest:
    manifest=json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    rows={row["id"]:row for row in manifest["layers"]}
    assert set(rows)==set(parts)
    for obj in parts.values():
        row=rows[obj["layer_id"]]
        obj.name=f'{row["order"]+1:02d}｜{row["name"]}'
        assert obj["draw_order"]==row["order"]
    if rows["skirt_lace_back"].get("use_revised_rear_lining"):
        assert args.topology is not None
        shapes=json.loads(args.topology.read_text("utf8"))
        make_lining(rows["skirt_lace_back"],shapes["skirt_lace_back"])
        new_lining=True
    if rows["pelvis"].get("image2_panel"):
        replace_texture(parts["pelvis"],args.manifest.parent/rows["pelvis"]["file"],"base")
        assert args.lift_image
        replace_texture(parts["pelvis"],args.lift_image,"lift")
        nt=parts["pelvis"].active_material.node_tree
        result=next(c for c in nt.animation_data.drivers if "提摆渐显" in c.data_path)
        result.driver.expression="min(1.0,max(0.0,(lift-0.025)/0.15))"
        scene["Image 2 内搭模型"]=rows["pelvis"]["image2_panel"]
        scene["抬摆内搭贴图指纹"]=hashlib.sha256(args.lift_image.read_bytes()).hexdigest()
    scene["layer_manifest_sha256"]=hashlib.sha256(args.manifest.read_bytes()).hexdigest()

settings={
    # Positive x rolls the needle-like free tips inward. Negative y opens
    # the dark rim and the underside without compressing the waist seam.
    "skirt_front": (29.0,-4.0,659,728,226,284),
    "skirt_lace": (58.0,8.0,652,768,222,290),
    "skirt_back": (9.0,-9.0,661,758,231,328),
    "skirt_lace_back": (-6.0,-35.0,667,765,220,301),
}
def new_key(obj):
    obj.shape_key_add(name="Basis",from_mix=False)
    key=obj.shape_key_add(name="后摆内收版型",from_mix=False)
    driver=key.driver_add("value").driver
    driver.expression="min(1.0,max(0.0,height/0.30))"
    variable=driver.variables.new()
    variable.name="height"
    variable.type="TRANSFORMS"
    target=variable.targets[0]
    target.id=rig
    target.bone_target="skirt_lift_inner"
    target.transform_type="LOC_Y"
    target.transform_space="LOCAL_SPACE"
    obj["lift_control"]="skirt_lift_inner"
    return key

for layer,(width,depth,left,right,top,edge) in settings.items():
    obj=parts[layer]
    px,py=obj["source_pivot"]
    if layer=="skirt_lace_back" and new_lining:
        key=new_key(obj)
    else:
        key=obj.data.shape_keys.key_blocks[1]
    for v in obj.data.vertices:
        x=px+v.co.x*100
        y=py-v.co.y*100
        unfold=(1-smooth(x,left,right))*smooth(y,top,edge)
        if layer=="skirt_lace_back" and new_lining:
            prior_y=max(0,y-228)*(.29*(1-smooth(x,711,792))+.10*smooth(x,711,792))
            prior_y*= (1-smooth(x,891,923))*(1-smooth(y,404,431))
            key.data[v.index].co.y += .01*prior_y
        corrected=key.data[v.index].co
        corrected.x += .01*width*unfold
        corrected.y += .01*depth*unfold
    obj["左侧回卷修正"]=list(settings[layer][:2])

# Maintain existing keyframe data, layer depth and supported poses.
scene.name="Live2D｜背面射击循环 v008"
scene["裙摆说明"]="左侧前摆与前衬卷回，后衬随外裙展开，近远层保留稳定接边。腿间垂片保持独立骨骼控制。"
scene.frame_set(1)
out=root/("live2d_reference_puppet_v008.blend" if args.manifest else "draft_fold_v008.blend")
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print(json.dumps({"out":out.name,"bones":len(rig.data.bones),"layers":len(parts),"new_lining":new_lining}))
