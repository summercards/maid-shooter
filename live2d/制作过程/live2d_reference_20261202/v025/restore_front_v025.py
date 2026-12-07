import bpy, hashlib, json
from pathlib import Path

out=Path(__file__).resolve().parent
root=out.parents[2]
source=root/"live2d_reference_puppet_v024.blend"
reference=root/"live2d_reference_puppet_v023.blend"
target=root/"live2d_reference_puppet_v025.blend"
assert Path(bpy.data.filepath)==source and not target.exists()
def find_front():
    return next(o for o in bpy.context.scene.objects if o.get("layer_id")=="skirt_lace").data
def fixed_mesh_state(m):
    return {
        "faces":[tuple(f.vertices) for f in m.polygons],
        "uvs":[(l.name,[tuple(v.uv) for v in l.data]) for l in m.uv_layers],
        "weights":[[(g.group,g.weight) for g in v.groups] for v in m.vertices],
    }
bpy.ops.wm.open_mainfile(filepath=str(reference))
original=find_front()
shape=[tuple(v.co) for v in original.vertices]
static=fixed_mesh_state(original)
bpy.ops.wm.open_mainfile(filepath=str(source))
s=bpy.context.scene
objects={o.get("layer_id"):o for o in s.objects if o.type=="MESH"}
front=objects["skirt_lace"]
rear=objects["skirt_lace_back"]
assert front.location.z>objects["leg_left"].location.z>rear.location.z>objects["skirt_back"].location.z
mesh=front.data
assert fixed_mesh_state(mesh)==static
assert len(shape)==len(mesh.vertices)
for current_v,old_pos in zip(mesh.vertices,shape):
    current_v.co=old_pos
mesh.update()
if "前衬转折" in front:
    del front["前衬转折"]

def action_fingerprint():
    return hashlib.sha256(json.dumps({a.name:[(c.data_path,c.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in c.keyframe_points])
            for c in a.fcurves] for a in bpy.data.actions},sort_keys=True).encode()).hexdigest()
s.name="Live2D｜背面射击循环 v025"
s["衬裙搭接"]="v023 前衬原样；后衬左侧内收，由后衬匹配搭口遮挡"
s.frame_set(1)
# Only the v023 source append created transient IDs. Discard the temporary material and textures if unreferenced.
assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
report={"front_vertices":len(front.data.vertices),"rear_vertices":len(rear.data.vertices),
        "actions_sha256":action_fingerprint(),"texture":"live2d_reference_atlas_v023.png"}
(out/"restore_v025.json").write_text(json.dumps(report,indent=2),"utf8")
render=out/"renders"
render.mkdir(exist_ok=True)
def shot(f,stem):
    s.frame_set(f)
    s.render.filepath=str(render/(stem+f"_{f:02d}.png"))
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    shot(f,"frame")
rear.hide_render=True
for f in range(1,13):
    shot(f,"without_rear")
rear.hide_render=False


