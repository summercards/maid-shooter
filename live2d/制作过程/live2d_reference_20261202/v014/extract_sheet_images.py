import bpy,hashlib,json
from pathlib import Path

scene=bpy.context.scene
assert scene.name.endswith("v014"),scene.name
destination=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v014/texture_sheet_sources")
destination.mkdir(exist_ok=True)
records={}
for obj in scene.objects:
    ident=obj.get("layer_id", obj.name if obj.name in {"flash_impact","flash_bloom"} else None)
    if not ident or obj.type!="MESH":
        continue
    nodes=[n for material in obj.data.materials if material and material.node_tree
           for n in material.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
    for index,node in enumerate(nodes):
        key=ident
        if ident=="pelvis":
            key={"左胯｜独立贴图":"pelvis_left","右胯｜独立贴图":"pelvis_right"}[node.name]
        elif ident in {"leg_left","leg_right"} and node.name=="抬摆时的大腿原色贴图":
            key=ident+"_lift"
        assert key not in records,key
        file=node.image.packed_file
        assert file is not None,node.image.name
        data=bytes(file.data)
        assert data.startswith(b"\x89PNG\r\n\x1a\n"),node.image.name
        (destination/(key+".png")).write_bytes(data)
        records[key]={"from":node.image.name,"sha256":hashlib.sha256(data).hexdigest(),"size":tuple(node.image.size)}
assert len(records)==32,sorted(records)
(destination/"index.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps({"included":len(records),"scene":bpy.data.filepath,"source":"packed PNGs"},ensure_ascii=True))


