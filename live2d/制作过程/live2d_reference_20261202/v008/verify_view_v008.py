from pathlib import Path
import bpy,json
scene=bpy.context.scene
rig, = [o for o in scene.objects if o.type=="ARMATURE"]
path=Path(bpy.data.filepath)
assert path.name=="live2d_reference_puppet_v008.blend"
assert scene["Image 2 内搭模型"]=="gpt-image-2"
assert scene["layer_manifest_sha256"]=="94eaf004e91bb703a667fd6c2ca0c2ff47816c864b39106678ff77b5bb45982b"
assert rig.animation_data.action.name==scene["开枪动作"] and scene.frame_end==12
scene.frame_set(6)
hips=next(o for o in scene.objects if o.get("layer_id")=="pelvis")
tex=hips.active_material.node_tree.nodes["抬摆时的大腿原色贴图"].image
assert tex.packed_file and "v008" in tex.name
print(json.dumps({"file":path.name,"frame":scene.frame_current,"layers":len([o for o in scene.objects if "layer_id" in o]),"image_model":scene["Image 2 内搭模型"]},ensure_ascii=True))
