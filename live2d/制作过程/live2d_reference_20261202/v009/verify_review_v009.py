from pathlib import Path
import bpy,hashlib,json
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v009.blend"
part,=[o for o in s.objects if o.get("layer_id")=="pelvis"]
t=part.active_material.node_tree
image,=[n.image for n in t.nodes if n.type=="TEX_IMAGE"]
assert not t.animation_data
assert hashlib.sha256(bytes(image.packed_file.data)).hexdigest()==s["Image 2 内搭贴图指纹"]
rig,=[o for o in s.objects if o.type=="ARMATURE"]
def signature(action):
    data={}
    for c in action.fcurves:
        data[c.data_path+"/"+str(c.array_index)]=[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.easing)
                                                  for k in c.keyframe_points]
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
new={"fire":signature(rig.animation_data.action),"idle":signature(s["待机动作对象"]),
     "lift_review":signature(s["高抬动作对象"])}
prior=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v008/final_native.json")
assert json.loads(prior.read_text("utf8"))["curves"]==new
s.frame_set(1)
print(json.dumps({"file":p.name,"frame":s.frame_current,"single_atlas":True,"curves_match_v008":True}))
