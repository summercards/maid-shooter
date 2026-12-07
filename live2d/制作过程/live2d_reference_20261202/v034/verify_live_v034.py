import bpy,hashlib,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v034"
s=bpy.context.scene
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v034.blend"
im=bpy.data.images["live2d_parts_atlas_v034.png"]
assert hashlib.sha256(im.packed_file.data).digest()==hashlib.sha256((out/im.name).read_bytes()).digest()
rig=next(o for o in s.objects if o.type=="ARMATURE")
bow=rig.data.collections["V034｜腰后蝴蝶结"]
assert len(bow.bones)==6 and "waist_bow_drop_tip" in bow.bones
targets={}
for o in s.objects:
    if o.get("layer_id") in ("arm_near","gun","skirt_bow","torso","hand_far"):
        m=o.data.materials[0]
        assert any(n.type=="TEX_IMAGE" and n.image==im for n in m.node_tree.nodes)
        targets[o.get("layer_id")]=len(o.data.vertices)
assert len(targets)==5
print(json.dumps({"file":bpy.data.filepath,"frame":s.frame_current,"targets":targets,"atlas":im.name,
       "right_panel":any(a.type=="IMAGE_EDITOR" and a.spaces.active.image==im for w in bpy.context.window_manager.windows for a in w.screen.areas),
       "bow_bones":[b.name for b in bow.bones]},ensure_ascii=True))
