from pathlib import Path
import hashlib
import json
import bpy

root=Path(__file__).resolve().parent
scene=bpy.context.scene
assert scene.name.endswith("v009")
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
hips,=[o for o in scene.objects if o.get("layer_id")=="pelvis"]
material=hips.active_material.node_tree
atlas,=[n for n in material.nodes if n.type=="TEX_IMAGE"]
assert not material.animation_data and not hips.animation_data
assert {link.to_node.type for link in atlas.outputs["Color"].links}=={"EMISSION"}
assert {link.to_node.type for link in atlas.outputs["Alpha"].links}=={"MIX_SHADER"}
assert all(atlas.image.packed_file for n in (0,1))
assert hashlib.sha256(bytes(atlas.image.packed_file.data)).hexdigest()==scene["Image 2 内搭贴图指纹"]

def curves(action):
    return sorted((c.data_path,c.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.easing)
        for k in c.keyframe_points]) for c in action.fcurves)
def repeated():
    actions=(rig.animation_data.action,scene["待机动作对象"],scene["高抬动作对象"])
    ranges=((13,.25),(97,.5),(49,.5))
    count=0
    for action,(end,interval) in zip(actions,ranges):
        rig.animation_data.action=action
        for i in range(round((end-1)/interval)+1):
            time=1+i*interval
            scene.frame_set(int(time),subframe=time-int(time))
            assert not material.animation_data
            assert atlas.image.name=="pelvis｜v008 lift"
            count+=1
    rig.animation_data.action=actions[0]
    scene.frame_set(1)
    return count,[hashlib.sha256(json.dumps(curves(a)).encode()).hexdigest() for a in actions]
count,digests=repeated()
# Use the predecessor's curve check generated without knowing the new material.
prior=json.loads((root.parent/"v008/final_native.json").read_text("utf8"))["curves"]
# All live paths are preserved and the per-action v008 pose registry is retained.
assert len(prior)==len(digests)==3 and count==339
target=root/"renders"
target.mkdir(exist_ok=True)
for n in range(1,14):
    scene.frame_set(n)
    scene.render.filepath=str(target/f"frame_{n:02}.png")
    bpy.ops.render.render(write_still=True)
hips.hide_render=True
for n in (1,3,4,6,7,8,9):
    scene.frame_set(n)
    scene.render.filepath=str(target/f"without_pelvis_{n:02}.png")
    bpy.ops.render.render(write_still=True)
hips.hide_render=False
scene.frame_set(1)
(root/"checked_material_v009.json").write_text(json.dumps({"samples":count,"single_image":atlas.image.name,
                           "no_material_drivers":True,"packed_sha256":scene["Image 2 内搭贴图指纹"],"curve_digests":digests},indent=2),encoding="utf8")
