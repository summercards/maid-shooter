from pathlib import Path
import bpy,json
root=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.endswith("v022")
r,=[o for o in s.objects if o.type=="ARMATURE"]
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
file=root/"local_skin_stabilization_v022.json"
stabilize=json.loads(file.read_text("utf8"))
for name,res in stabilize.items():
    o=parts[name]
    fixed=o.vertex_groups.get("pelvis")
    if fixed is None:
        fixed=o.vertex_groups.new(name="pelvis")
    for item,count in res.items():
        i=int(item)
        w=o.data.vertices[i]
        groups=[(g.group,g.weight) for g in w.groups]
        base=next((weight for group,weight in groups if group==fixed.index),0.)
        keep=(1.-float(count))
        for group,weight in groups:
            if group==fixed.index:
                continue
            o.vertex_groups[group].add([i],weight*keep,"REPLACE")
        fixed.add([i],1.-(1.-base)*keep,"REPLACE")
r.data.collections["裙摆｜上层"].assign(r.data.bones["pelvis"])
s["局部防折"]="用胯部混合权重消除大幅飘起时的网格翻面"
s.frame_set(6)
p=root/"live2d_reference_puppet_v022.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
out=root/"renders_v022"
def shot(f,key):
    s.frame_set(f)
    s.render.filepath=str(out/(key+".png"))
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    shot(f,f"frame_{f:02}")
visible={o.name:o.hide_render for o in parts.values()}
for key in ("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_bow","skirt_edge"):
    for o in parts.values():o.hide_render=o!=parts[key]
    for f in (1,6,8):shot(f,key+f"_{f:02}")
for o in parts.values():o.hide_render=visible[o.name]
print(json.dumps({k:len(t) for k,t in stabilize.items()}))

