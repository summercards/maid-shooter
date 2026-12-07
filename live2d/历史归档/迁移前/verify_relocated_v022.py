import bpy, hashlib, json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
expect=p/"live2d_reference_puppet_v022.blend"
assert Path(bpy.data.filepath)==expect, bpy.data.filepath
s=bpy.context.scene
rigs=[obj for obj in s.objects if obj.type=="ARMATURE"]
active_images={node.image for material in bpy.data.materials if material.users and material.use_nodes
               for node in material.node_tree.nodes if node.type=="TEX_IMAGE" and node.image}
atlas_path=p/"live2d_reference_atlas_v018.png"
atlas=[img for img in active_images if Path(img.filepath).name==atlas_path.name]
assert len(atlas)==1 and tuple(atlas[0].size)==(1024,1024),sorted((img.name,img.filepath) for img in active_images)
assert atlas[0].packed_file,atlas[0].name
digest=lambda b: hashlib.sha256(b).hexdigest()
assert digest(atlas_path.read_bytes())==digest(bytes(atlas[0].packed_file.data))
assert len(rigs)==1 and rigs[0].animation_data.action,rigs
result={"path":bpy.data.filepath,"frame":s.frame_current,"frame_range":[s.frame_start,s.frame_end],
        "mode":bpy.context.mode,"rig":rigs[0].name,"bones":len(rigs[0].data.bones),"action":rigs[0].animation_data.action.name,
        "atlas":atlas[0].filepath,"atlas_sha256":digest(atlas_path.read_bytes()),"render_path":s.render.filepath,
        "dirty":bpy.data.is_dirty, "all_paths":list(bpy.utils.blend_paths(absolute=False,packed=True)), 
        "external_paths":list(bpy.utils.blend_paths(absolute=True,packed=False))}
(p/"历史归档/迁移前/relocated_readonly.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(result,ensure_ascii=True))

