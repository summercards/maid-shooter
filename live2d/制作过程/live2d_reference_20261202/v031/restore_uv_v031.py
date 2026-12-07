import bpy,json
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[2]
baseline=out.parent/"v030/v029_更换头发前母版.blend"
current=out/"v030_还原UV前现场.blend"
target=root/"live2d_reference_puppet_v031.blend"
assert not target.exists()
keys=("hair_front","hair_back")
def parts():
    return {o.get("layer_id",o.name):o for o in bpy.context.scene.objects if o.type=="MESH"}
def data(obj):
    m=obj.data
    return {"vertices":[tuple(v.co) for v in m.vertices],"edges":[tuple(e.vertices) for e in m.edges],
            "faces":[tuple(f.vertices) for f in m.polygons],"smooth":[f.use_smooth for f in m.polygons],
            "uv":{u.name:([tuple(x.uv) for x in u.data],u.active_render) for u in m.uv_layers},
            "active_uv":m.uv_layers.active.name,
            "weights":[[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices],
            "group_names":[(g.name,g.lock_weight) for g in obj.vertex_groups],
            "world":[list(row) for row in obj.matrix_world]}
bpy.ops.wm.open_mainfile(filepath=str(baseline))
s=bpy.context.scene
s.frame_set(1)
original={k:data(parts()[k]) for k in keys}
bpy.ops.wm.open_mainfile(filepath=str(current))
s=bpy.context.scene
frame=s.frame_current
s.frame_set(1)
for key in keys:
    obj=parts()[key]
    src=original[key]
    assert [list(row) for row in obj.matrix_world]==src["world"],key
    old_current=obj.data
    mats=list(old_current.materials)
    mesh=bpy.data.meshes.new(obj.name+"｜原UV")
    mesh.from_pydata(src["vertices"],src["edges"],src["faces"])
    mesh.update()
    obj.data=mesh
    for g in list(obj.vertex_groups):
        obj.vertex_groups.remove(g)
    for name,lock in src["group_names"]:
        obj.vertex_groups.new(name=name).lock_weight=lock
    for idx,row in enumerate(src["weights"]):
        for name,weight in row:
            obj.vertex_groups[name].add([idx],weight,"REPLACE")
    for f,smooth in zip(mesh.polygons,src["smooth"]):
        f.use_smooth=smooth
    for name,(coords,render) in src["uv"].items():
        uv=mesh.uv_layers.new(name=name,do_init=False)
        assert len(uv.data)==len(coords)
        uv.data.foreach_set("uv",[q for p in coords for q in p])
        uv.active_render=render
    mesh.uv_layers.active=mesh.uv_layers[src["active_uv"]]
    for mat in mats:
        mesh.materials.append(mat)
    assert data(obj)==src,key
    if old_current.users==0:
        bpy.data.meshes.remove(old_current)
s.frame_set(frame)
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
print(json.dumps({key:{"vertices":len(original[key]["vertices"]),
    "uv_loops":sum(len(uv[0]) for uv in original[key]["uv"].values())} for key in keys}))
s.frame_set(1)
s.render.filepath=str(out/"frame_01.png")
bpy.ops.render.render(write_still=True)

