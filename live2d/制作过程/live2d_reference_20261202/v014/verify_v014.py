from pathlib import Path
import hashlib
import json
import sys
import bpy

root=Path(__file__).resolve().parent
baseline="--baseline" in sys.argv
scene=bpy.context.scene
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
parts={o["layer_id"]:o for o in scene.objects if "layer_id" in o}
assert len(parts)==27 and len(rig.data.bones)==83
def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
def curves(action):
    return digest({(c.data_path+"/"+str(c.array_index)): [
        (tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.easing)
        for k in c.keyframe_points] for c in action.fcurves})
active=rig.animation_data.action
actions=(active,scene["待机动作对象"],scene["高抬动作对象"])
record={"meshes":{},"bones":{},"actions":[curves(a) for a in actions],"poses":{}}
scene.frame_set(1)
for n,o in parts.items():
    record["meshes"][n]=digest({
        "parent":o.parent.name if o.parent else None,"position":tuple(o.location),
        "vertices":[tuple(v.co) for v in o.data.vertices],
        "faces":[tuple(f.vertices) for f in o.data.polygons],
        "weights":[tuple((o.vertex_groups[g.group].name,g.weight) for g in v.groups) for v in o.data.vertices],
        "uv":[tuple(l.uv) for l in o.data.uv_layers.active.data],
        "draw_order":o["draw_order"],
        "rig":[(m.type,m.name) for m in o.modifiers]})
for b in rig.data.bones:
    record["bones"][b.name]=digest((b.parent.name if b.parent else None,[tuple(row) for row in b.matrix_local]))
for action,end,step in zip(actions,(13,97,49),(.25,.5,.5)):
    rig.animation_data.action=action
    samples=[]
    for k in range(round((end-1)/step)+1):
        f=1+k*step
        scene.frame_set(int(f),subframe=f-int(f))
        deps=bpy.context.evaluated_depsgraph_get()
        values=[]
        for n,ob in sorted(parts.items()):
            e=ob.evaluated_get(deps)
            values.append((n,[tuple(e.matrix_world@v.co) for v in e.data.vertices]))
        samples.append(digest(values))
    record["poses"][action.name]=samples
rig.animation_data.action=active
scene.frame_set(1)
if baseline:
    (root/"baseline_v013.json").write_text(json.dumps(record),encoding="utf8")
    raise SystemExit(0)
reference=json.loads((root/"baseline_v013.json").read_text("utf8"))
assert record==reference
assert scene["胯部图层数"]==2 and scene["胯部来源"]=="最新完整露出附件"
hips=parts["pelvis"]
nt=hips.active_material.node_tree
images={n.name:n.image for n in nt.nodes if n.type=="TEX_IMAGE"}
assert set(images)=={"左胯｜独立贴图","右胯｜独立贴图"}
assert not nt.animation_data
scene_meshes=[o for o in scene.objects if o.type=="MESH"]
paths=root/"renders"
paths.mkdir(exist_ok=True)
def render(name,frame):
    scene.frame_set(frame)
    scene.render.filepath=str(paths/f"{name}.png")
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    render(f"frame_{f:02}",f)
saved={o.name:o.hide_render for o in scene_meshes}
for name in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge","leg_right"):
    for o in scene_meshes:o.hide_render=o!=parts[name]
    for f in (1,3,4,6,8,10):
        render(f"{name}_{f:02}",f)
for o in scene_meshes:o.hide_render=o!=hips
l=nt.nodes["左胯显示"].outputs[0]
r=nt.nodes["右胯显示"].outputs[0]
l.default_value=1.
r.default_value=0.
render("left_only",6)
l.default_value=0.
r.default_value=1.
render("right_only",6)
l.default_value=r.default_value=1.
for o in scene_meshes:o.hide_render=saved[o.name]
for f in (1,6):
    replace=hips.hide_render
    hips.hide_render=True
    render(f"no_hips_{f:02}",f)
    hips.hide_render=replace
for o in scene_meshes:
    if str(o.get("layer_id","")).startswith("skirt"):
        o.hide_render=True
render("join_under_skirts_01",1)
render("join_under_skirts_06",6)
for o in scene_meshes:
    o.hide_render=saved[o.name]
order=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge")
depths=[parts[k].location.z for k in order]
assert depths==sorted(set(depths))
for name in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back"):
    ob=parts[name]
    image,=[n.image for n in ob.active_material.node_tree.nodes if n.type=="TEX_IMAGE"]
    assert image.packed_file and not ob.data.shape_keys and ob.modifiers[0].type=="ARMATURE"
for layer in ("skirt_lace","skirt_lace_back","skirt_front","skirt_back"):
    obj=parts[layer]
    obj.hide_render=True
    for f in (3,4,6):
        render(f"without_{layer}_{f:02}",f)
    obj.hide_render=False
report={"structural_identity_with_v013":True,"same_pose_samples":sum(len(k) for k in record["poses"].values()),
        "logical_meshes":len(parts),"bones":len(rig.data.bones),
        "independent_image_hashes":{n:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for n,i in images.items()}}
(root/"native_qa_v014.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(report,ensure_ascii=False))


