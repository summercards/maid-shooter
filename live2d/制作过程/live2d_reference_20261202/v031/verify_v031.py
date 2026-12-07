import bpy,json,hashlib
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[2]
def inspect(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    parts={}
    for ob in bpy.context.scene.objects:
        if ob.type!="MESH":continue
        m=ob.data
        parts[ob.get("layer_id",ob.name)]=[[tuple(v.co) for v in m.vertices],[tuple(f.vertices) for f in m.polygons],
            [(uv.name,[tuple(d.uv) for d in uv.data]) for uv in m.uv_layers],
            [[(ob.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices]]
    actions={a.name:[(c.data_path,c.array_index,[[tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation] for p in c.keyframe_points]) for c in a.fcurves] for a in bpy.data.actions}
    return parts,actions
old,_=inspect(out.parent/"v030/v029_更换头发前母版.blend")
base,old_actions=inspect(out/"v030_还原UV前现场.blend")
new,new_actions=inspect(root/"live2d_reference_puppet_v031.blend")
restore={"hair_front","hair_back"}
assert all(new[k]==old[k] for k in restore)
assert all(new[k]==base[k] for k in base if k not in restore)
assert old_actions==new_actions
tex=bpy.data.images["live2d_reference_atlas_v030.png"]
assert hashlib.sha256(bytes(tex.packed_file.data)).digest()==hashlib.sha256((root/tex.name).read_bytes()).digest()
(out/"confirmed_v031.json").write_text(json.dumps({"restored":sorted(restore),"remaining_uv_same":True,"atlas_same":True}),"utf8")
print("Verified restored UVs, other layers, action and atlas")

