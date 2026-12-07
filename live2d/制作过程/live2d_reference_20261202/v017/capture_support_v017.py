from pathlib import Path
import bpy,json,hashlib
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v016.blend"
targets=("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge","leg_right","pelvis")
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
data={"frame":s.frame_current,"s":s.name,"source_image_sha":s["主贴图 SHA256"],"objects":{}}
for key,o in parts.items():
    nt=o.active_material.node_tree
    imgs=[n.image for n in nt.nodes if n.type=="TEX_IMAGE" and n.image]
    data["objects"][key]={"loc":list(o.location),"hidden":o.hide_get(),"hide_viewport":o.hide_viewport,
       "hide_render":o.hide_render,"materials":[n.name for n in imgs],"polys":len(o.data.polygons),
       "modifiers":[(m.name,m.type,m.show_render) for m in o.modifiers]}
    if key in targets:
        o.data.calc_loop_triangles()
        uv=o.data.uv_layers["Atlas UV"]
        data["objects"][key]["uv_triangles"]=[[list(uv.data[i].uv) for i in t.loops] for t in o.data.loop_triangles]
root=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v017")
(root/"blender_support_v017.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
bak=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v017/before_edits/review_v016_at_start.blend")
bak.parent.mkdir(parents=True,exist_ok=True)
assert not bak.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(bak),copy=True,compress=True)
print(json.dumps({"saved":str(bak),"frame":s.frame_current,
                   "dirty":bpy.data.is_dirty,"hidden_objects":[k for k,g in data["objects"].items() if g["hidden"] or g["hide_render"]]},ensure_ascii=True))

