import bpy, json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v023"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v023.blend",bpy.data.filepath
s=bpy.context.scene
assert s.frame_current==1 and s.frame_start==1 and s.frame_end==12
rig=next(o for o in s.objects if o.type=="ARMATURE")
assert len(rig.data.bones)==86
pieces={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
for key in ("skirt_lace_back","skirt_lace","leg_right"):
    ob=pieces[key]
    assert not ob.hide_render and not ob.hide_get()
    images={n.image.name for mat in ob.data.materials for n in mat.node_tree.nodes if n.type=="TEX_IMAGE"}
    assert images=={"live2d_reference_atlas_v023.png"}
    assert ob.modifiers[0].object==rig
data={"path":bpy.data.filepath,"frame":s.frame_current,"mode":bpy.context.mode,
      "action":rig.animation_data.action.name,"packed":bool(bpy.data.images["live2d_reference_atlas_v023.png"].packed_file)}
(out/"blender_live_v023.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(data,ensure_ascii=True))

