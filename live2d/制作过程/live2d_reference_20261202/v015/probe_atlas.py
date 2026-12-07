import json
from pathlib import Path
import bpy
root=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v015")
scene=bpy.context.scene
assert scene.name.endswith("v014")
rows=[]
def port(p):
    return [p.node.name,p.name]
for o in scene.objects:
    if o.type!="MESH":
        continue
    uv=o.data.uv_layers
    meshes={u.name:[min(y.uv[i] for y in u.data) for i in (0,1)]+[max(y.uv[i] for y in u.data) for i in (0,1)] for u in uv}
    for m in o.data.materials:
        if not m or not m.node_tree:
            continue
        nt=m.node_tree
        nodes=[]
        for n in nt.nodes:
            if n.type=="TEX_IMAGE" and n.image:
                nodes.append({"name":n.name,"image":n.image.name,"size":list(n.image.size),"space":n.image.colorspace_settings.name,
                    "alpha_mode":n.image.alpha_mode,"extension":n.extension,"interpolation":n.interpolation,
                    "input":[port(l.from_socket) for l in n.inputs["Vector"].links]})
        rows.append({"id":o.get("layer_id",o.name),"uv":meshes,"active_uv":uv.active.name if uv.active else None,
                     "nodes":nodes,"nt_animation":bool(nt.animation_data),
                     "other_coord_nodes":[(n.name,n.type) for n in nt.nodes if n.type in {"UVMAP","MAPPING","TEX_COORD"}]})
(root/"live_probe.json").write_text(json.dumps({"frame":scene.frame_current,"objects":rows},ensure_ascii=False,indent=2),encoding="utf8")
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v015/before_edits/review_v014_at_start.blend")
backup.parent.mkdir(exist_ok=True,parents=True)
assert not backup.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,compress=True)
print(json.dumps({"snapshot":backup.is_file(),"objects":len(rows)},ensure_ascii=True))

